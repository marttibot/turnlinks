#!/usr/bin/env python3
"""max-unroll's strips of a scroll, as patches and as windings, for by_patches.py and find_switches.py.  Part of TurnLinks, MIT licence.

    python3 src/eval/max_unroll.py CONFIG.json STRIPS OUT [--tile 20] [--every 3] [--least 2]

STRIPS: the address of a folder of max-unroll in the scan of CONFIG (https://dl.ash2txt.org/community-uploads/forrest/volcomp/SCROLL/segments/
max-unroll-...), or a folder of this computer with its strip-NNN. SuperOptimizer lays a whole scroll flat as one strip and cuts it into
pieces of 50 cm, as tifxyz with a point every 8 voxels, and grade.png beside it: 3 trusted, 2 most likely, 1 bridged (no papyrus was followed).

OUT/patches    every connected piece of the strip that is graded --least or better, in tiles of 20 x 20 mm: each is a piece of one sheet as
               max-unroll sees it. It comes from another network (the team's Winding Surface Model v3), not from the detected sheets that sheetwalk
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

import numba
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


@numba.njit
def pieces(a, there, whole, part):
    """a: where round the axis every point of the strip lies, in turns. Every connected piece of the strip is followed from point to point, along the
    strip and across it: whole gets the full turns to be added, part the number of the piece. Returns how many points each has"""
    rows, cols = a.shape
    queue, sizes = np.empty(rows * cols, np.int64), []
    for start in range(rows * cols):
        if not there.flat[start] or part.flat[start] >= 0:
            continue
        name, head, end = len(sizes), 0, 1
        part.flat[start], queue[0] = name, start
        while head < end:
            i = queue[head]
            head += 1
            r, c = i // cols, i % cols
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                p, q = r + dr, c + dc
                if 0 <= p < rows and 0 <= q < cols and there[p, q] and part[p, q] < 0:
                    d = a[p, q] - a[r, c]
                    k = np.round(d)
                    if abs(d - k) < 0.2:
                        whole[p, q], part[p, q] = whole[r, c] - int(k), name
                        queue[end] = p * cols + q
                        end += 1
        sizes.append(end)
    return np.array(sizes)


@numba.njit
def beside(turn, r, c):
    """The turn of the nearest point in the same column that has one, or not a number"""
    for d in range(1, turn.shape[0]):
        for q in (r - d, r + d):
            if 0 <= q < turn.shape[0] and not np.isnan(turn[q, c]):
                return turn[q, c]
    return np.nan


def turns_of(a, there, least=30):
    """How many times the strip has gone round the axis at every point. max-unroll has laid it flat, so what is connected in it is one sheet, and what lies
    in one column belongs to one turn, also across a gap. The largest piece comes first, then those that share the most columns with what has its turns
    already; where there is nothing beside a piece, near the torn outer end, the strip goes on turning as it does next to it"""
    whole, part = np.zeros(a.shape, np.int16), np.full(a.shape, -1, np.int32)
    sizes = pieces(a, there, whole, part)
    turn = np.full(a.shape, np.nan, np.float32)
    if not len(sizes):
        return turn
    boxes, open_ = ndi.find_objects(part + 1), [int(k) for k in np.argsort(-sizes) if sizes[k] >= least]
    column = np.full(a.shape[1], np.nan)
    rng = np.random.default_rng(0)

    def put(k, by):
        box = boxes[k]
        turn[box] = np.where(part[box] == k, a[box] + whole[box] + by, turn[box])
        some = turn[:, box[1]]
        with np.errstate(all="ignore"):
            column[box[1]] = [np.median(v[np.isfinite(v)]) if np.isfinite(v).any() else np.nan for v in some.T[:: 1]]

    put(open_.pop(0), 0)
    while open_:
        rest = []
        for k in open_:
            box = boxes[k]
            r, c = np.nonzero(part[box] == k)
            r, c = r + box[0].start, c + box[1].start
            some = rng.choice(len(r), min(len(r), 400), replace=False)
            some = some[np.isfinite(column[c[some]])]
            if len(some) < 0.2 * min(len(r), 400):
                rest.append(k)
                continue
            off = [beside(turn, r[i], c[i]) - a[r[i], c[i]] - whole[r[i], c[i]] for i in some]
            put(k, int(np.round(np.nanmedian(off))))
        if len(rest) == len(open_):  # nothing lies beside them: the one that is nearest along the strip
            known = np.flatnonzero(np.isfinite(column))
            gap = lambda k: max(boxes[k][1].start - known[known < boxes[k][1].stop].max(initial=-(10**9)), 0) if (known < boxes[k][1].start).any() and not (known >= boxes[k][1].stop).any() else np.abs(known - (boxes[k][1].start + boxes[k][1].stop) / 2).min()
            k = min(rest, key=gap)
            box = boxes[k]
            at = known[np.abs(known - (box[1].start + box[1].stop) / 2).argmin()]
            near = known[np.abs(known - at) < 200]
            rate = np.polyfit(near, column[near], 1)[0] if len(near) > 20 else 0.0
            r, c = np.nonzero(part[box] == k)
            r, c = r + box[0].start, c + box[1].start
            put(k, int(np.round(np.median(column[at] + rate * (c - at) - a[r, c] - whole[r, c]))))
            rest.remove(k)
        open_ = rest
    return turn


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
    step, turns, patches, cm2, all_ = a.every * STEP, {}, 0, 0.0, []
    tile, least = int(round(a.tile * 1000 / um / step)), 0.25 * (1e4 / um / step) ** 2
    with tempfile.TemporaryDirectory(dir=".") as folder:
        for name, x, grade in strips(a.strips, folder):
            x, grade = x[:: a.every, :: a.every].astype(np.float32), grade[:: a.every, :: a.every]
            there, first = (x > 0).all(-1), 0 if name.endswith("000") else SHARED // a.every
            if not there.any():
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
            all_.append((name, x[:, first:], there[:, first:], good[:, first:]))
            print(f"{name}: {patches} patches with {cm2:,.0f} cm2 so far", flush=True)
    names, xs, theres, goods = zip(*all_)
    del all_
    there = np.concatenate(theres, 1)
    angle = []
    for x in xs:
        at = np.where(x[..., 2] > 0, x[..., 2], np.nan)
        angle.append((np.arctan2(x[..., 1] - np.interp(at, core[:, 0], core[:, 2]), x[..., 0] - np.interp(at, core[:, 0], core[:, 1])) / (2 * np.pi)).astype(np.float32))
    turn, begin = turns_of(np.concatenate(angle, 1), there), 0
    for name, x, good in zip(names, xs, goods):
        n = turn[:, begin : begin + x.shape[1]]
        begin += x.shape[1]
        if not np.isfinite(n).any():
            continue
        good = good & np.isfinite(n)
        for k in np.unique(np.floor(n[good])).astype(int):
            one = good & (np.floor(n) == k)
            rows, cols = np.flatnonzero(one.any(1)), np.flatnonzero(one.any(0))
            turns.setdefault(k, []).append((rows[0], np.where(one[..., None], x, np.nan)[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1].astype(np.float32)))
        with np.errstate(all="ignore"):
            print(f"{name}: turns {np.nanmin(n):.1f} to {np.nanmax(n):.1f}, in a column they lie within {np.nanmedian(np.nanpercentile(n, 95, axis=0) - np.nanpercentile(n, 5, axis=0)):.2f}", flush=True)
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
