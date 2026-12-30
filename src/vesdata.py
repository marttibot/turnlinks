"""Reader for Zarr arrays over plain HTTPS range requests or from a local mirror folder.
Part of TurnLinks, MIT licence.

Handles Zarr v3 with sharding and the volcomp codec (the lossy CT mirror and the spacing fields on dl.ash2txt.org), and
Zarr v2 (the original scans in the open-data bucket). Array order is z, y, x.

    a = level(url_of_a_volume, 1);  a.shape;  a[z0:z1, y0:y1, x0:x1]
    a = Array(url_of_one_array)

The volcomp decoder is libvolcomp.so beside this file; `make` builds it from third_party/volcomp.
"""

import ctypes
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

VOLCOMP = "https://dl.ash2txt.org/community-uploads/forrest/volcomp"  # lossy mirror of all volumes, and spacing fields
ABSENT = 0xFFFFFFFFFFFFFFFF


# ---------------------------------------------------------------- transport
_local = threading.local()


def fetch(url, start=None, stop=None, tries=6):
    """Bytes of a URL or local path ([start, stop) if given); None when it does not exist."""
    if not url.startswith("http"):
        if not os.path.exists(url):
            return None
        with open(url, "rb") as f:
            if start is None:
                return f.read()
            f.seek(start if start >= 0 else os.path.getsize(url) + start)
            return f.read(None if stop is None else stop - start)
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
    headers = {}
    if start is not None:
        headers["Range"] = f"bytes={start}" if start < 0 else f"bytes={start}-{'' if stop is None else stop - 1}"
    for i in range(tries):
        try:
            r = _local.session.get(url, headers=headers, timeout=60)
            if r.status_code in (200, 206):
                return r.content
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(0.4 * 2**i)
    raise IOError(f"cannot read {url}")


# ---------------------------------------------------------------- codecs
_volcomp_lib = None


def _volcomp(raw):
    global _volcomp_lib
    if _volcomp_lib is None:
        file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libvolcomp.so")
        if not os.path.exists(file):
            raise FileNotFoundError(f"{file} is missing: run make first")
        lib = ctypes.CDLL(file)
        lib.volcomp_lib_decode.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        _volcomp_lib = lib  # last, because other threads are waiting for it
    out = np.empty((128, 128, 128), np.uint8)
    status = _volcomp_lib.volcomp_lib_decode(raw, len(raw), out.ctypes.data, out.nbytes)
    if status:
        raise ValueError(f"volcomp status {status}")
    return out


def _decoder(name, chunks, dtype):
    if name in (None, "bytes"):
        return lambda b: np.frombuffer(b, dtype).reshape(chunks)
    if name == "volcomp":
        return _volcomp
    if name in ("blosc", "zstd"):
        import numcodecs

        codec = numcodecs.Blosc() if name == "blosc" else numcodecs.Zstd()
        return lambda b: np.frombuffer(codec.decode(b), dtype).reshape(chunks)
    if name == "vc-delta3d":  # the team's own, in its reconstructions since 23 December 2026
        try:
            import vc_delta3d
        except ImportError:
            raise SystemExit('this scan is packed with a codec of the team: pip install "vc-delta3d>=0.3" (Python 3.12 or newer)') from None
        packed = vc_delta3d.Delta3D()
        return lambda b: np.frombuffer(packed.decode(b), dtype).reshape(chunks)
    raise ValueError(f"codec {name}")


# ---------------------------------------------------------------- arrays
class Array:
    """a[z0:z1, y0:y1, x0:x1] for one Zarr array (v2, or v3 with or without sharding). Absent chunks = fill value."""

    def __init__(self, url, threads=16):
        self.url, self.threads, self._index = url.rstrip("/"), threads, {}
        m = fetch(self.url + "/zarr.json")
        if m is not None:
            self._open_v3(json.loads(m))
        else:
            m = fetch(self.url + "/.zarray")
            if m is None:
                raise FileNotFoundError(self.url)
            self._open_v2(json.loads(m))

    def _open_v3(self, j):
        if j["node_type"] != "array":
            raise ValueError("this is a group: append a level, e.g. url + '/3'")
        self.shape, self.fill, self.dtype = tuple(j["shape"]), j["fill_value"], np.dtype(j["data_type"])
        self.outer = tuple(j["chunk_grid"]["configuration"]["chunk_shape"])
        self.sep = j["chunk_key_encoding"]["configuration"]["separator"]
        first = j["codecs"][0]
        self.sharded = first["name"] == "sharding_indexed"
        if self.sharded:
            self.chunks = tuple(first["configuration"]["chunk_shape"])
            codecs = [k["name"] for k in first["configuration"]["codecs"] if k["name"] != "bytes"]
        else:
            self.chunks, codecs = self.outer, [k["name"] for k in j["codecs"] if k["name"] != "bytes"]
        self._decode = _decoder(codecs[0] if codecs else None, self.chunks, self.dtype)
        self.key = lambda i: f"{self.url}/c{self.sep}" + self.sep.join(map(str, i))

    def _open_v2(self, j):
        self.shape, self.fill, self.dtype = tuple(j["shape"]), j["fill_value"] or 0, np.dtype(j["dtype"])
        self.chunks = self.outer = tuple(j["chunks"])
        self.sharded, compressor = False, j["compressor"]
        self._decode = _decoder(compressor and compressor["id"], self.chunks, self.dtype)
        sep = j.get("dimension_separator", ".")
        self.key = lambda i: f"{self.url}/" + sep.join(map(str, i))

    def shard_index(self, s):
        """Offset and length of every chunk of shard s (None: no such shard). Kept after the first call."""
        if s not in self._index:
            n = int(np.prod([o // c for o, c in zip(self.outer, self.chunks)]))
            b = fetch(self.key(s), -(16 * n + 4))
            self._index[s] = None if b is None else np.frombuffer(b[: 16 * n], "<u8").reshape(n, 2)
        return self._index[s]

    def _place(self, i):
        """Shard of chunk i, and its offset and length there (None: absent). Needs the index of the shard."""
        r = [o // c for o, c in zip(self.outer, self.chunks)]
        s, k = tuple(a // n for a, n in zip(i, r)), [a % n for a, n in zip(i, r)]
        index = self.shard_index(s)
        if index is None:
            return s, None
        offset, length = (int(v) for v in index[(k[0] * r[1] + k[1]) * r[2] + k[2]])
        return s, None if offset == ABSENT else (offset, length)

    def chunk(self, i):
        """Decoded chunk by its index, or None when it is absent."""
        if not self.sharded:
            b = fetch(self.key(i))
            return None if b is None else self._decode(b)
        s, place = self._place(i)
        return None if place is None else self._decode(fetch(self.key(s), place[0], sum(place)))

    def __getitem__(self, slices):
        slices = slices if isinstance(slices, tuple) else (slices,)
        slices = slices + (slice(None),) * (3 - len(slices))
        lo, hi, squeeze = [], [], []
        for d, (s, n) in enumerate(zip(slices, self.shape)):
            if isinstance(s, (int, np.integer)):
                s = slice(int(s), int(s) + 1)
                squeeze.append(d)
            a, b, _ = s.indices(n)
            lo.append(a)
            hi.append(b)
        out = np.full([h - l for l, h in zip(lo, hi)], self.fill, self.dtype)
        c = self.chunks
        (z0, z1), (y0, y1), (x0, x1) = [(l // n, (h - 1) // n + 1) for l, h, n in zip(lo, hi, c)]
        wanted = [(z, y, x) for z in range(z0, z1) for y in range(y0, y1) for x in range(x0, x1)]

        def put(i, voxels):
            a = [max(l, k * n) for l, k, n in zip(lo, i, c)]
            b = [min(h, (k + 1) * n) for h, k, n in zip(hi, i, c)]
            there = tuple(slice(p - l, q - l) for p, q, l in zip(a, b, lo))
            out[there] = voxels[tuple(slice(p - k * n, q - k * n) for p, q, k, n in zip(a, b, i, c))]

        def one(i):
            voxels = self.chunk(i)
            if voxels is not None:
                put(i, voxels)

        def run(job):  # one byte range of one shard that holds several chunks
            url, a, b, parts = job
            raw = fetch(url, a, b)
            for i, offset, length in parts:
                put(i, self._decode(raw[offset - a : offset - a + length]))

        with ThreadPoolExecutor(self.threads) as ex:
            if not self.sharded:
                list(ex.map(one, wanted))
            else:
                r = [o // n for o, n in zip(self.outer, c)]  # first the shard indexes, once each
                list(ex.map(self.shard_index, {tuple(a // n for a, n in zip(i, r)) for i in wanted}))
                in_shard = {}
                for i in wanted:
                    s, place = self._place(i)
                    if place is not None:
                        in_shard.setdefault(s, []).append((*place, i))
                jobs = []  # neighbouring chunks are read in one request, up to 8 MB
                for s, parts in in_shard.items():
                    parts.sort()
                    url = self.key(s)
                    for offset, length, i in parts:
                        last = jobs[-1] if jobs else None
                        if last and last[0] == url and offset - last[2] < 1 << 17 and offset - last[1] < 1 << 23:
                            last[2] = max(last[2], offset + length)
                            last[3].append((i, offset, length))
                        else:
                            jobs.append([url, offset, offset + length, [(i, offset, length)]])
                list(ex.map(run, jobs))
        return out.squeeze(tuple(squeeze)) if squeeze else out


def level(group_url, n, **options):
    """Array for the 2^n downsample of an OME-Zarr group, whatever its levels are called (some stores name them by voxel
    size instead of 0, 1, 2)."""
    group = group_url.rstrip("/")
    m = fetch(group + "/zarr.json")
    if m is None:
        return Array(f"{group}/{n}", **options)
    sets = json.loads(m)["attributes"]["ome"]["multiscales"][0]["datasets"]
    scales = [d["coordinateTransformations"][0]["scale"][0] for d in sets]
    base = 1.0 if sets[0]["path"].isdigit() and scales[0] == 2 ** int(sets[0]["path"]) else scales[0] / 2 ** (int(sets[0]["path"]) if sets[0]["path"].isdigit() else 0)
    best = min(zip(scales, sets), key=lambda t: abs(np.log2(t[0] / base) - n))[1]
    return Array(group + "/" + best["path"], **options)


def ct_level(cfg):
    """Pyramid level of the scan that has the voxels of the surface level."""
    made_on = re.search(r"-L(\d+)-", cfg["surface"])  # level of the scan that the surface prediction was made on
    return cfg["level"] + (int(made_on.group(1)) if made_on else 0)


def voxel_um(cfg):
    """Size of a voxel of the scan in um: "voxel_um" of the configuration, or what the name of the scan says."""
    name = os.path.basename(cfg["ct"].rstrip("/"))
    found = re.search(r"([\d.]+)um", name)
    if cfg.get("voxel_um") or found:
        return float(cfg.get("voxel_um") or found.group(1))
    raise SystemExit(f'the name {name} does not hold the size of a voxel: add "voxel_um" to the configuration')


def frame(scan, per_voxel=1):
    """The scan in which positions are given, in the words of VC3D's object store: the id of the volume, which is the first part of
    its name, and how many units of the positions make one of its voxels. Nothing, if the name says no id. scan: any text with the
    name in it"""
    found = re.search(r"(?:^|/)(\d{14})[-.]", scan or "")
    return dict(coordinates=dict(volume_uuid=found.group(1), scale_factor=per_voxel)) if found else {}


def about(folder):
    """meta.json of a surface. Surfaces of other programs often lack what our tools need."""
    with open(folder + "/meta.json") as f:
        meta = json.load(f)
    need = {"voxel_size_um": "size of a level-0 voxel of the scan", "scale": "grid steps per level-0 voxel"}
    lacks = [f'"{k}" ({text})' for k, text in need.items() if k not in meta]
    if lacks:
        raise SystemExit(f"{folder}/meta.json lacks {', '.join(lacks)}. Please add it.")
    turn = re.search(r"-?\d+", os.path.basename(folder.rstrip("/")))
    meta.setdefault("winding", int(turn.group()) if turn else 0)
    meta.setdefault("label_voxel_in_level0_voxels", 2 ** max(0, round(np.log2(18.5 / meta["voxel_size_um"]))))  # about 18 um
    return meta


def sources(cfg):
    """Where the evidence stage reads from: (CT group, its pyramid level, spacing array or None).

    The CT is the lossy community mirror (small downloads), or the original scan where the mirror has no copy. The level
    is the one with the voxel grid of the surface level. The spacing field is used only where one exists on this grid.
    """
    from vz import Z, address

    scan = cfg["ct"].rstrip("/")
    if os.path.isdir(scan):  # a scan on this computer: there is no mirror of it, and no spacing field
        return scan, ct_level(cfg), None
    volume = os.path.basename(scan)
    ct = f"{VOLCOMP}/{cfg['scroll']}/volumes/{volume}"
    if fetch(ct + "/zarr.json") is None:
        ct = address(scan)
    fields = f"{VOLCOMP}/{cfg['scroll']}/representations/predictions/fit-fields"
    spacing = f"{fields}/{volume.split('-')[0]}-fitfields-20261016-ufsm-prod96-h2.zarr/sp"
    grid = Z(cfg["surface"], cfg["level"], cache=False).shape
    if fetch(spacing + "/zarr.json") is None or Array(spacing).shape != grid:
        spacing = None
    return ct, ct_level(cfg), spacing
