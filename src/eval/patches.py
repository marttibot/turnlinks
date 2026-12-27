#!/usr/bin/env python3
"""Reference surfaces from public sources: ATLAS-15k and ATLAS-30K patches and the official segments of a scroll.

    python3 patches.py CONFIG_OR_LABELS.json [--z Z0 Z1] [--sources atlas15k,atlas30k,official]
           fetches everything once

Every source yields (name, grid) with grid = (rows, cols, 3) z, y, x in level-0 voxels, NaN where a node is missing.
Patches are kept thinned to one node per 8 scan voxels (70 um), about 20 kB each, under TL_PATCH_CACHE. ATLAS-30K needs
pyarrow and reads only the rows and columns it wants from the public files.
"""

import argparse
import io
import json
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

CACHE = os.environ.get("TL_PATCH_CACHE", os.path.join(C.STORE, "patches"))
DL = "https://dl.ash2txt.org/datasets/surfaces/ATLAS-15k_surfaces_cleaned/"
HF = "https://huggingface.co/datasets/Qualzz20/ATLAS-30K/resolve/main/"
SHARDS, STRIDE = 59, 4  # nodes of both sets lie 2 scan voxels apart
REACH = 320  # a patch is looked at when its centre lies within this many level-0 planes of the band
COARSER = dict(PHerc0332=4)  # ATLAS-30K gives this scroll in voxels of level 2 (9.6 um) of the scan


def _save(path, grid):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ok = np.isfinite(grid).all(-1)
    lo = np.floor(np.nanmin(grid.reshape(-1, 3), 0)) if ok.any() else np.zeros(3)
    q = np.where(ok[..., None], np.round((np.nan_to_num(grid) - lo) * 16), 65535).astype(np.uint16)  # 1/16 voxel
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.npz"
    np.savez_compressed(tmp, q=q, lo=lo)
    os.replace(tmp, path)


def _load(path):
    with np.load(path) as f:
        q, lo = f["q"], f["lo"]
    return np.where(q == 65535, np.nan, q / 16.0 + lo).astype(np.float32)


class _Http(io.RawIOBase):
    """Read-only remote file by range requests."""

    def __init__(self, url):
        import requests

        self.s, self.n = requests.Session(), None
        r = self._get(url, "bytes=0-0")
        self.url, self.n, self.p = r.url, int(r.headers["Content-Range"].split("/")[-1]), 0

    def _get(self, url, span):
        for i in range(9):
            r = self.s.get(url, headers={"Range": span}, timeout=120)
            if r.status_code == 206:
                return r
            told = r.headers.get("Retry-After", "")  # 429 = too many requests: the server says how long to wait
            wait = min(int(told), 300) if told.isdigit() else 60 if r.status_code == 429 else 2 ** min(i, 6)
            C.time.sleep(wait)
        raise IOError(f"{r.status_code} for {url}")

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, o, w=0):
        self.p = {0: o, 1: self.p + o, 2: (self.n or 0) + o}[w]
        return self.p

    def readinto(self, b):
        n = min(len(b), self.n - self.p)
        if n <= 0:
            return 0
        raw = self._get(self.url, f"bytes={self.p}-{self.p + n - 1}").content
        b[: len(raw)] = raw
        self.p += len(raw)
        return len(raw)


def _parquet(path):
    import pyarrow.parquet as pq

    return pq.ParquetFile(io.BufferedReader(_Http(HF + path), 1 << 16))


def atlas30_index():
    """(shard, row, id, scroll, centre x y z) of all 29,359 patches; made once from the public files."""
    path = f"{CACHE}/atlas30k_index.npz"
    if not os.path.exists(path):

        def one(i):
            t = (
                _parquet(f"surfaces/train-{i:05d}-of-{SHARDS:05d}.parquet")
                .read(columns=["id", "scroll", "centre_xyz"])
                .to_pydict()
            )
            return [(i, r, a, s, *c) for r, (a, s, c) in enumerate(zip(t["id"], t["scroll"], t["centre_xyz"]))]

        with ThreadPoolExecutor(6) as ex:
            rows = [r for q in ex.map(one, range(SHARDS)) for r in q]
        os.makedirs(CACHE, exist_ok=True)
        np.savez_compressed(
            path + ".part.npz",
            where=np.array([[r[0], r[1], *r[4:]] for r in rows], np.int32),
            id=np.array([r[2] for r in rows]),
            scroll=np.array([r[3] for r in rows]),
        )
        os.replace(path + ".part.npz", path)
    with np.load(path) as f:
        return f["where"], f["id"], f["scroll"]


def atlas30(scroll, z0, z1):
    """ATLAS-30K patches of a scroll near z0 <= z < z1 (level-0 voxels)."""
    where, name, sc = atlas30_index()
    k = COARSER.get(scroll, 1)
    q = np.flatnonzero((sc == scroll) & (where[:, 4] * k >= z0 - REACH) & (where[:, 4] * k < z1 + REACH))
    path = lambda a: f"{CACHE}/atlas30k/{scroll}/{os.path.basename(a)}.npz"
    todo = [i for i in q if not os.path.exists(path(name[i]))]

    def shard(s):
        f = _parquet(f"surfaces/train-{s:05d}-of-{SHARDS:05d}.parquet")
        first = np.cumsum([0] + [f.metadata.row_group(k).num_rows for k in range(f.metadata.num_row_groups)])
        mine = {int(where[i, 1]): str(name[i]) for i in todo if where[i, 0] == s}
        for k in sorted({int(np.searchsorted(first, r, "right") - 1) for r in mine}):
            t = f.read_row_group(k, columns=["id", "x", "y", "z"])
            for j in range(t.num_rows):
                a = mine.get(int(first[k]) + j)
                if a is not None:
                    if t["id"][j].as_py() != a:
                        raise ValueError("the public file no longer matches the index; delete atlas30k_index.npz")
                    g = np.stack(
                        [
                            np.stack(t[c][j].values.to_numpy(zero_copy_only=False)[::STRIDE])[:, ::STRIDE].astype(
                                np.float32
                            )
                            for c in "zyx"
                        ],
                        -1,
                    )
                    g[(g < 0).any(-1)] = np.nan
                    _save(path(a), g)

    with ThreadPoolExecutor(2) as ex:  # a row group takes up to 100 MB
        list(ex.map(shard, sorted({int(where[i, 0]) for i in todo})))
    for i in q:
        yield str(name[i]), (_load(path(name[i])) + 0.5) * k - 0.5


def atlas30_pairs(scroll):
    """[(patch, patch, distance along their common surface in mm)] of one scroll."""
    import pyarrow.parquet as pq

    t = pq.read_table(C.cached(HF + "pairs/train-00000-of-00001.parquet", f"{CACHE}/atlas30k_pairs.parquet"))
    a, b, d = (t[c].to_numpy(zero_copy_only=False) for c in ("surface_a", "surface_b", "distance_mm"))
    q = [i for i, s in enumerate(a) if s.startswith(scroll + "-")]
    return [(a[i], b[i], float(d[i])) for i in q]


def atlas15(scroll, volume_name, z0, z1):
    """ATLAS-15k patches (the team's cleaned copy) near a band."""
    import tifffile

    base = f"{DL}{scroll}/{volume_name}/"
    lst = f"{CACHE}/atlas15k/{scroll}_{volume_name}.json"
    if not os.path.exists(lst):
        page = C.fetch(base)
        names = sorted(set(re.findall(r'href="([^"?/][^"]*)/"', page.decode()))) if page else []
        os.makedirs(os.path.dirname(lst), exist_ok=True)
        with open(lst + ".part", "w") as f:
            json.dump(names, f)
        os.replace(lst + ".part", lst)
    with open(lst) as f:
        names = [
            a for a in json.load(f) if (m := re.search(r"z(\d+)", a)) and z0 - REACH <= int(m.group(1)) < z1 + REACH
        ]

    def get(a):
        p = f"{CACHE}/atlas15k/{scroll}/{os.path.basename(a)}.npz"
        if not os.path.exists(p):
            raw = [C.fetch(f"{base}{a}/{c}.tif") for c in "zyx"]
            if any(r is None for r in raw):
                return None
            g = np.stack([tifffile.imread(io.BytesIO(r)).astype(np.float32)[::STRIDE, ::STRIDE] for r in raw], -1)
            g[(g < 0).any(-1)] = np.nan
            _save(p, g)
        return p

    with ThreadPoolExecutor(12) as ex:
        paths = list(ex.map(get, names))
    for a, p in zip(names, paths):
        if p:
            yield a, _load(p)


def official(scroll, volume, z0=-np.inf, z1=np.inf):
    """Published segments of a scroll that exist on this very volume (or were transformed to it by the team)."""
    for k, s in sorted(C.catalogue()[scroll]["segments"].items()):
        paths = [
            o["path"]
            for d in s["data"]
            if "tifxyz" in (d.get("type") or "")
            for o in d["origins"][:1]
            if f"-on-{volume}-" in o["path"]
        ]
        name = f"{k} {s.get('suffix') or ''}".strip()
        if not paths:
            yield name, None
            continue
        g = C.tifxyz(paths[0])
        if np.nanmax(g[..., 0]) >= z0 and np.nanmin(g[..., 0]) < z1:
            yield name, g


def load(scroll, volume_name, z0, z1, sources):
    """Yields (source, name, grid)."""
    read = dict(
        atlas15k=lambda: atlas15(scroll, volume_name, z0, z1),
        atlas30k=lambda: atlas30(scroll, z0, z1),
        official=lambda: official(scroll, volume_name.split("-")[0], z0, z1),
    )
    for s in sources:
        for name, g in read[s]():
            if g is not None:
                yield s, name, g


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("config"), a.add_argument("--z", type=float, nargs=2, help="label voxels")
    a.add_argument("--sources", default="atlas15k,atlas30k,official")
    o = a.parse_args()
    F = C.Frame(o.config)
    f = 2**F.scan_level
    z0, z1 = [v * f for v in o.z] if o.z else (-np.inf, np.inf)
    for s in o.sources.split(","):
        n = sum(1 for _ in load(F.scroll, F.volume_name, z0, z1, [s]))
        print(f"{F.scroll} {s}: {n} surfaces", flush=True)
