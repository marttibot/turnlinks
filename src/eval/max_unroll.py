#!/usr/bin/env python3
"""max-unroll's strips of a scroll, as patches and as windings, for by_patches.py and find_switches.py.  Part of TurnLinks, MIT licence.

    python3 src/eval/max_unroll.py CONFIG.json STRIPS OUT [--tile 20] [--every 3] [--least 2]

STRIPS: the address of a folder of max-unroll in the scan of CONFIG (https://dl.ash2txt.org/community-uploads/forrest/volcomp/SCROLL/segments/
max-unroll-...), or a folder of this computer with its strip-NNN. SuperOptimizer lays a whole scroll flat as one strip and cuts it into
pieces of 50 cm, as tifxyz with a point every 8 voxels, and grade.png beside it: 3 trusted, 2 most likely, 1 bridged (no papyrus was followed).

OUT/patches    every connected piece of the strip that is graded --least or better, in tiles of 20 x 20 mm: each is a piece of one sheet as
               max-unroll sees it. It comes from a network of its own (the Winding Surface Model v3), not from the detected sheets that sheetwalk
               and TurnLinks start from. So these patches are a second opinion on both
OUT/windings   the same places of the strip, cut into turns and numbered from the innermost one outward, to compare max-unroll itself, or as a
               witness for tl_witness.py

Its windings may be used, but not passed on, so nothing of this is in our repositories. The strips of one scroll are about 1 GB."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

import numpy as np
import tifffile
from scipy import ndimage as ndi

STEP, SHARED = 8, 133  # voxels between two points; columns that a strip shares with the one before


def strips(source, folder):
    """Of every strip, from the outer end inwards: its name, its positions x y z, and its grades"""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    web = "://" in source
    if web:
        with urllib.request.urlopen(source.rstrip("/") + "/strips.tsv") as r:
            names = [q.split("\t")[0] for q in r.read().decode().strip().split("\n")[1:]]
    else:
        names = sorted(q for q in os.listdir(source) if q.startswith("strip-") and os.path.isdir(f"{source}/{q}"))
    for name in names:
        at = f"{folder if web else source}/{name}"
        if web:
            subprocess.run(["curl", "-sSf", "--retry", "8", "-o", at + ".tar.zst", f"{source.rstrip('/')}/{name}.tar.zst"], check=True)
            subprocess.run(["tar", "--zstd", "-xf", at + ".tar.zst", "-C", folder], check=True)
            os.remove(at + ".tar.zst")
        x = np.stack([tifffile.imread(f"{at}/{c}.tif") for c in "xyz"], -1)
        yield name, x, np.asarray(Image.open(at + "/grade.png"))
        if web:
            subprocess.run(["rm", "-r", at], check=True)


class Count:
    """How many times the strip has gone round the axis, at every point: column after column, each row for itself. Where a row has nothing, it is carried
    on with the rows beside it"""

    def __init__(self, core):
        self.core, self.last = core, None  # core: z x y of the axis, in voxels of the scan

    def of(self, x, there):
        at = np.where(there, x[..., 2], np.nan)
        angle = np.arctan2(x[..., 1] - np.interp(at, self.core[:, 0], self.core[:, 2]), x[..., 0] - np.interp(at, self.core[:, 0], self.core[:, 1])) / (2 * np.pi)
        out = np.full(there.shape, np.nan)
        for c in range(there.shape[1]):
            a = angle[:, c]
            ok = np.isfinite(a)
            if ok.sum() < 5:
                continue
            if self.last is None:
                self.last = np.full(len(a), np.median(np.unwrap(a[ok], period=1)))
            n = a + np.round(self.last - a)
            step = np.where(ok, n - self.last, np.nan)
            usual = np.nanmedian(step)
            step = np.where(np.abs(step - usual) < 0.25, step, np.nan)  # a row that lost its way comes back to the others
            near = ndi.uniform_filter1d(np.nan_to_num(step), 101, mode="nearest") / np.maximum(ndi.uniform_filter1d(np.isfinite(step).astype(float), 101, mode="nearest"), 1e-9)
            self.last = np.where(np.isfinite(step), self.last + step, self.last + np.where(near != 0, near, usual))
            out[ok, c] = (a + np.round(self.last - a))[ok]
        return out


def write(folder, x, there, step, um):
    os.makedirs(folder)
    for k, c in enumerate("xyz"):
        tifffile.imwrite(f"{folder}/{c}.tif", np.where(there, x[..., k], -1).astype(np.float32), compression="zlib")
    with open(folder + "/meta.json", "w") as f:
        json.dump(dict(format="tifxyz", type="seg", scale=[1 / step, 1 / step], voxel_size_um=um), f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("strips")
    ap.add_argument("out")
    ap.add_argument("--tile", type=float, default=20, metavar="MM")
    ap.add_argument("--every", type=int, default=3, metavar="N")
    ap.add_argument("--least", type=int, default=2, metavar="GRADE")
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import vesdata

    with open(a.config) as f:
        about = json.load(f)
    um, per = vesdata.voxel_um(about), 2 ** vesdata.ct_level(about)
    core = (np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float) + 0.5) * per - 0.5
    count, step, turns, patches, cm2 = Count(core), a.every * STEP, {}, 0, 0.0
    tile, least = int(round(a.tile * 1000 / um / step)), 0.25 * (1e4 / um / step) ** 2
    with tempfile.TemporaryDirectory(dir=".") as folder:
        for name, x, grade in strips(a.strips, folder):
            x, grade = x[:: a.every, :: a.every].astype(float), grade[:: a.every, :: a.every]
            there, first = (x > 0).all(-1), 0 if name.endswith("000") else SHARED // a.every
            n = count.of(x[:, first:], there[:, first:])
            if not np.isfinite(n).any():
                print(f"{name}: nothing in it", flush=True)
                continue
            good = there & (grade >= a.least)
            for r in range(0, good.shape[0], tile):
                for c in range(first, good.shape[1], tile):
                    label, many = ndi.label(good[r : r + tile, c : c + tile])
                    for k, box in enumerate(ndi.find_objects(label)):
                        one = label[box] == k + 1
                        if one.sum() >= least and min(one.shape) > 2:
                            write(f"{a.out}/patches/{name}_{r}_{c}_{k}", x[r : r + tile, c : c + tile][box], one, step, um)
                            patches, cm2 = patches + 1, cm2 + float(one.sum()) * (step * um / 1e4) ** 2
            good, x = good[:, first:] & np.isfinite(n), x[:, first:]
            for k in np.unique(np.floor(n[good])).astype(int):
                one = good & (np.floor(n) == k)
                rows, cols = np.flatnonzero(one.any(1)), np.flatnonzero(one.any(0))
                turns.setdefault(k, []).append((rows[0], np.where(one[..., None], x, np.nan)[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1].astype(np.float32)))
            print(f"{name}: turns {np.nanmin(n):.1f} to {np.nanmax(n):.1f}, in a column they lie within {np.nanmedian(np.nanpercentile(n, 95, axis=0) - np.nanpercentile(n, 5, axis=0)):.2f}; {patches} patches with {cm2:,.0f} cm2 so far", flush=True)
    keys = sorted(turns)
    radius = [np.nanmedian(np.hypot(*(np.concatenate([q[..., :2].reshape(-1, 2) for _, q in turns[k]]) - core[:, 1:].mean(0)).T)) for k in keys]
    outward = 1 if np.corrcoef(keys, radius)[0, 1] > 0 else -1
    for i, k in enumerate(keys if outward > 0 else keys[::-1]):
        parts = turns[k]
        low, high = min(r for r, _ in parts), max(r + len(q) for r, q in parts)
        whole = np.concatenate([np.pad(q, ((r - low, high - r - len(q)), (0, 0), (0, 0)), constant_values=np.nan) for r, q in parts], 1)
        there = np.isfinite(whole[..., 0])
        if there.sum() * (step * um / 1e4) ** 2 >= 0.5:
            write(f"{a.out}/windings/w{i + 1:03d}", np.nan_to_num(whole), there, step, um)
    print(f"{patches} patches with {cm2:,.0f} cm2, {len(os.listdir(a.out + '/windings'))} windings")


if __name__ == "__main__":
    main()
