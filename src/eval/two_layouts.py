#!/usr/bin/env python3
"""Do two unrollings lay the same papyrus flat in the same way?  Part of TurnLinks, MIT licence.

    python3 src/eval/two_layouts.py MINE OTHER [--window 40x20] [--near 63]

MINE, OTHER: folders with tifxyz surfaces in the same scan, one for every winding (.../windings). On flat paper a step of the grid is a
length on the papyrus. So a point has a place on the paper of MINE and one on that of OTHER, and between two good layouts there is only
a turn and a shift. For every surface of MINE:

- each of its vertices looks for the nearest place on a surface of OTHER; within --near um along the normal it is the same sheet
- in every window of 40 mm along the winding and 20 mm of height on the paper of OTHER one turn and one shift are fitted
- what is left says by how much the one layout is bent against the other, across the lines of writing (up and down) and along them

Printed are the medians over all windows, in mm: of the root mean square (single places count at most 3 mm) and of the usual (median)
distance. It does not say which of the two is right."""

import argparse
import glob
import json
import os
import sys

import numpy as np
import tifffile
from scipy.spatial import cKDTree


def surface(folder):
    x = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(np.float64) for c in "xyz"], -1)
    there = (x > 0).all(-1)
    if os.path.exists(folder + "/support.tif"):
        there &= tifffile.imread(folder + "/support.tif") > 0
    with open(folder + "/meta.json") as f:
        meta = json.load(f)
    return x, there, 1 / meta["scale"][0], meta.get("voxel_size_um")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mine")
    ap.add_argument("other")
    ap.add_argument("--window", default="40x20", metavar="MMxMM")
    ap.add_argument("--near", type=float, default=63, metavar="UM")
    ap.add_argument("--um", type=float, help="size of a voxel of the scan, if the files do not say it (else 9.362)")
    a = ap.parse_args()
    wide, high = map(float, a.window.split("x"))
    at, normal, right, down, place, sheet = [], [], [], [], [], []
    others = sorted(os.path.dirname(f) for f in glob.glob(a.other + "/*/meta.json"))
    mines = sorted(os.path.dirname(f) for f in glob.glob(a.mine + "/*/meta.json"))
    um = a.um or next((q for q in (surface(f[0])[3] for f in (mines, others) if f) if q), 9.362)
    mm = um / 1000
    for k, folder in enumerate(others):
        x, there, step, _ = surface(folder)
        x = np.where(there[..., None], x, np.nan)
        dv, du = np.gradient(x, axis=0), np.gradient(x, axis=1)
        n = np.cross(dv, du)
        n /= np.maximum(np.linalg.norm(n, axis=-1), 1e-9)[..., None]
        ok = there & np.isfinite(n).all(-1)
        r, c = np.nonzero(ok)
        for q, v in zip((at, normal, right, down, place, sheet), (x[ok], n[ok], du[ok], dv[ok], np.stack([c, r], 1) * step * mm, np.full(len(r), k))):
            q.append(v)
    at, normal, right, down, place, sheet = map(np.concatenate, (at, normal, right, down, place, sheet))
    tree, all_, step2 = cKDTree(at), [], step
    for folder in mines:
        x, there, step, _ = surface(folder)
        r, c = np.nonzero(there)
        far, i = tree.query(x[there], distance_upper_bound=step2)
        ok = np.isfinite(far)
        mine, p, i = np.stack([c, r], 1)[ok] * step * mm, x[there][ok], i[ok]
        off = ((p - at[i]) * normal[i]).sum(-1)
        rest, u, v = p - at[i] - off[:, None] * normal[i], right[i], down[i]  # what is left lies in the sheet: in steps of its grid
        uu, uv, vv, ru, rv = ((s * t).sum(-1) for s, t in ((u, u), (u, v), (v, v), (rest, u), (rest, v)))
        det = np.maximum(uu * vv - uv**2, 1e-9)
        to = place[i] + np.stack([(vv * ru - uv * rv) / det, (uu * rv - uv * ru) / det], 1) * (step2 * mm)
        same, found = np.abs(off) * um < a.near, []
        for k in np.unique(sheet[i[same]]):
            here = same & (sheet[i] == k)
            m, q = mine[here], to[here]
            cell = np.floor((q - q.min(0)) / (wide, high)).astype(int)
            for w in np.unique(cell, axis=0):
                one = (cell == w).all(1)
                if one.sum() < 0.25 * wide * high / (step * mm) ** 2:
                    continue
                s, t = m[one] - np.median(m[one], 0), q[one] - np.median(q[one], 0)
                left, _, back = np.linalg.svd(s.T @ t)
                e = s @ (left @ back) - t
                e = np.abs(e - np.median(e, 0))
                found.append([*np.sqrt((np.minimum(e, 3) ** 2).mean(0)), *np.median(e, 0)])
        if found:
            all_ += found
            q = np.median(found, 0)
            print(f"{os.path.basename(folder)}: {same.sum() / len(r):.0%} on a sheet of the other, {len(found)} windows; across the lines {q[1]:.2f} mm ({q[3]:.2f}), along them {q[0]:.2f} ({q[2]:.2f})", flush=True)
    if not all_:
        sys.exit("they share no sheet over a whole window. Do they lie in the same scan?")
    q = np.median(all_, 0)
    print(f"{len(all_)} windows of {wide:.0f} x {high:.0f} mm: across the lines {q[1]:.2f} mm root mean square, {q[3]:.2f} at the usual place; along them {q[0]:.2f} and {q[2]:.2f}")


if __name__ == "__main__":
    main()
