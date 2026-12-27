"""Small reader for the public Zarr v2 arrays (scans and surface predictions) over plain HTTPS.

    a = Array("PHerc0139/volumes/<name>.zarr", level); a.shape; a[z0:z1, y0:y1, x0:x1]

Nothing is written to disk. The compressed bytes of recently used chunks stay in memory (`keep_mb`), so that reading an
array slab by slab does not fetch a chunk twice.
"""

import itertools
import json
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import common as C


class Array:
    def __init__(self, path, level, threads=8, keep_mb=200):
        path = path.rstrip("/")
        self.url = (path if path.startswith("http") else C.S3 + path) + f"/{level}/"
        raw = C.fetch(self.url + ".zarray")
        if raw is None:
            raise FileNotFoundError(self.url)
        m = json.loads(raw)
        self.shape, self.chunks, self.dtype = tuple(m["shape"]), tuple(m["chunks"]), np.dtype(m["dtype"])
        self.fill, self.sep, self.order = m["fill_value"] or 0, m.get("dimension_separator", "."), m.get("order", "C")
        self.codec = None
        if m["compressor"]:
            from numcodecs import get_codec

            self.codec = get_codec(m["compressor"])
        self.threads, self.room, self.used = threads, keep_mb * 2**20, 0
        self.kept, self.lock = OrderedDict(), threading.Lock()

    def _bytes(self, i):
        with self.lock:
            if i in self.kept:
                self.kept.move_to_end(i)
                return self.kept[i]
        raw = C.fetch(self.url + self.sep.join(map(str, i))) or b""
        with self.lock:
            if i not in self.kept:
                self.kept[i] = raw
                self.used += len(raw)
            while self.used > self.room:
                self.used -= len(self.kept.popitem(last=False)[1])
        return raw

    def __getitem__(self, key):
        key = key if isinstance(key, tuple) else (key,)
        key = key + (slice(None),) * (len(self.shape) - len(key))
        lo, hi, flat = [], [], []
        for d, (s, n) in enumerate(zip(key, self.shape)):
            if isinstance(s, (int, np.integer)):
                s = slice(int(s), int(s) + 1)
                flat.append(d)
            a, b, _ = s.indices(n)
            lo.append(a), hi.append(max(a, b))
        out = np.full([b - a for a, b in zip(lo, hi)], self.fill, self.dtype)

        def put(i):
            raw = self._bytes(i)
            if not raw:
                return
            c = np.frombuffer(self.codec.decode(raw) if self.codec else raw, self.dtype).reshape(
                self.chunks, order=self.order
            )
            a = [max(l, k * n) for l, k, n in zip(lo, i, self.chunks)]
            b = [min(h, (k + 1) * n) for h, k, n in zip(hi, i, self.chunks)]
            out[tuple(slice(p - l, q - l) for p, q, l in zip(a, b, lo))] = c[
                tuple(slice(p - k * n, q - k * n) for p, q, k, n in zip(a, b, i, self.chunks))
            ]

        if all(b > a for a, b in zip(lo, hi)):
            with ThreadPoolExecutor(self.threads) as ex:
                list(
                    ex.map(
                        put,
                        itertools.product(*[range(a // n, (b - 1) // n + 1) for a, b, n in zip(lo, hi, self.chunks)]),
                    )
                )
        return np.squeeze(out, tuple(flat)) if flat else out
