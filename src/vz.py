"""Small reader for public Zarr v2 arrays (CT scans, surface predictions) of the Vesuvius open-data bucket.
Part of TurnLinks, MIT licence.

    a = Z("PHerc1447/volumes/<name>.zarr", level)
    a.shape, a.chunks, a.read((z0, z1), (y0, y1), (x0, x1))

A path is looked up in the bucket, a full URL is used as it is. Chunks are kept on disk in $VZ_CACHE (default: the
folder cache/zarr of this project) unless cache=False; then only the small .zarray files are kept.
"""

import hashlib
import itertools
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numcodecs import get_codec

BUCKET = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
CACHE = os.environ.get("VZ_CACHE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache", "zarr")


def _get(url, tries=5):
    """Bytes behind a URL or of a file, None when it does not exist."""
    if not url.startswith("http"):
        if not os.path.exists(url):
            return None
        with open(url, "rb") as f:
            return f.read()
    for t in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if t == tries - 1:
                raise
        except Exception:
            if t == tries - 1:
                raise
        time.sleep(0.5 * 2**t)


def address(path):
    """A URL or a folder of this computer as it is; everything else lies in the bucket."""
    return path if path.startswith("http") else os.path.abspath(path) if os.path.isdir(path) else BUCKET + path


class Z:
    """One pyramid level of a Zarr v2 volume."""

    def __init__(self, path, level=0, cache=True, workers=16):
        self.url = address(path).rstrip("/") + f"/{level}"
        self.cache, self.workers = cache, workers
        self.dir = os.path.join(CACHE, hashlib.sha1(self.url.encode()).hexdigest()[:16])
        os.makedirs(self.dir, exist_ok=True)
        header = os.path.join(self.dir, ".zarray")
        if os.path.exists(header) and self.url.startswith("http"):  # a folder of this computer may have changed
            with open(header, "rb") as f:
                raw = f.read()
        else:
            raw = _get(self.url + "/.zarray")
            if raw is None:
                raise FileNotFoundError(self.url)
            part = f"{header}.{os.getpid()}.{threading.get_ident()}.tmp"
            with open(part, "wb") as f:
                f.write(raw)
            os.replace(part, header)
            with open(os.path.join(self.dir, "url"), "w") as f:
                f.write(self.url)
        self.meta = m = json.loads(raw)
        self.shape, self.chunks, self.dtype = tuple(m["shape"]), tuple(m["chunks"]), np.dtype(m["dtype"])
        self.sep, self.fill, self.order = m.get("dimension_separator", "."), m["fill_value"] or 0, m.get("order", "C")
        self.codec = get_codec(m["compressor"]) if m["compressor"] else None

    def raw(self, index):
        """Compressed bytes of a chunk, None when it is absent. Never cached on disk."""
        return _get(self.url + "/" + self.sep.join(map(str, index)))

    def decode(self, raw):
        """Voxels of a compressed chunk, None for an absent one."""
        if not raw:
            return None
        d = self.codec.decode(raw) if self.codec else raw
        return np.frombuffer(d, self.dtype).reshape(self.chunks, order=self.order)

    def chunk(self, index):
        """Voxels of a chunk, None when it is absent."""
        file = os.path.join(self.dir, self.sep.join(map(str, index)).replace("/", "_"))
        if self.cache and os.path.exists(file):
            with open(file, "rb") as f:
                raw = f.read()
        else:
            raw = self.raw(index)
            if self.cache:
                part = file + f".{threading.get_ident()}.tmp"
                with open(part, "wb") as f:
                    f.write(raw or b"")
                os.replace(part, file)
        return self.decode(raw)

    def read(self, *ranges, chunk=None):
        """Voxels of a box, given as one (from, to) per axis. chunk: another way to get a chunk by its index."""
        lo = [max(0, a) for a, b in ranges]
        hi = [min(n, b) for (a, b), n in zip(ranges, self.shape)]
        out = np.full([h - l for l, h in zip(lo, hi)], self.fill, self.dtype)

        def copy(index):
            d = (chunk or self.chunk)(index)
            if d is None:
                return
            start = [max(l, i * c) for l, i, c in zip(lo, index, self.chunks)]
            end = [min(h, (i + 1) * c) for h, i, c in zip(hi, index, self.chunks)]
            there = tuple(slice(s - l, e - l) for s, e, l in zip(start, end, lo))
            here = tuple(slice(s - i * c, e - i * c) for s, e, i, c in zip(start, end, index, self.chunks))
            out[there] = d[here]

        with ThreadPoolExecutor(self.workers) as ex:
            touched = [range(l // c, (h - 1) // c + 1) for l, h, c in zip(lo, hi, self.chunks)]
            list(ex.map(copy, itertools.product(*touched)))
        return out
