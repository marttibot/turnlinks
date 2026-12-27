#!/usr/bin/env python3
"""Cuts closed turns into patches: only the places where a sheet was detected, as separate small surfaces.
Part of TurnLinks, MIT licence.

usage: tl_patches.py SURFACES OUT [--size 24] [--least 0.2] [--share 0.7] [--trust 85] [--turns=-10:20]

SURFACES  the folder of the surfaces stage, or its windings/
OUT       gets one tifxyz folder per patch, w+012_0001 ... (x.tif y.tif z.tif meta.json, voxels of the full scan)

A closed turn also goes through places where no sheet was detected, and through crushed ones. For the spiral fit of the
Vesuvius Challenge team only the sure places are of use: it takes patches, and believes that all points of a patch lie on one
winding. A vertex goes into a patch if, in a window of 1.5 mm around it, a sheet with the number of this turn was detected at
--share of the vertices, and the mean of trust.tif is --trust percent or more. A patch is at most --size millimetres wide and
high. It shares a strip of 1.5 mm with the next one, so that the overlap detector of the object store can link the two. Patches
below --least cm2 are left out.
"""

import argparse
import glob
import os
import re
import shutil
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

import tifxyz

AROUND, LAP = 9, 8  # vertices: the window that must be sure, and what neighbouring patches share


def cut(support, trust, side, least, share, lowest):
    """(rows, columns, mask) of every patch in the grid of one turn. support: 2 = a sheet with this number, 3 = with another
    one, 1 = no sheet; trust: percent; side and least in vertices"""
    there = support > 0
    around = lambda m: ndi.uniform_filter(m.astype(np.float32), AROUND, mode="constant")  # noqa: E731
    sure = there & (support != 3) & (around(support == 2) >= share * around(there)) & (around(trust * there) >= lowest * around(there))
    sure = ndi.binary_opening(sure, np.ones((3, 3)))  # no thin bridges
    for r in range(0, sure.shape[0], side):
        for c in range(0, sure.shape[1], side):
            part, _ = ndi.label(sure[r : r + side + LAP, c : c + side + LAP])
            for k, box in enumerate(ndi.find_objects(part), 1):
                there = part[box] == k
                if there.sum() >= least:
                    yield slice(r + box[0].start, r + box[0].stop), slice(c + box[1].start, c + box[1].stop), there


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surfaces")
    ap.add_argument("out")
    ap.add_argument("--size", type=float, default=24, help="greatest width and height of a patch, mm")
    ap.add_argument("--least", type=float, default=0.2, help="smallest patch, cm2")
    ap.add_argument("--share", type=float, default=0.7, help="part of the vertices around that must lie on a detected sheet")
    ap.add_argument("--trust", type=float, default=85, help="least mean of trust.tif, percent")
    ap.add_argument("--turns", help="FIRST:LAST, only these")
    a = ap.parse_args()
    folder = a.surfaces + "/windings" if os.path.isdir(a.surfaces + "/windings") else a.surfaces
    turns = sorted(glob.glob(folder + "/w[+-]*"), key=lambda f: int(os.path.basename(f)[1:]))
    if a.turns:
        first, last = (int(v) for v in a.turns.split(":"))
        turns = [f for f in turns if first <= int(os.path.basename(f)[1:]) <= last]
    if not turns:
        sys.exit(f"no turns w+... in {folder}")
    old = os.listdir(a.out) if os.path.isdir(a.out) else []
    if any(not re.fullmatch(r"w[+-]\d+_\d{4,}", n) for n in old):
        sys.exit(f"{a.out} holds something else than patches of TurnLinks. Choose another folder.")
    for n in old:
        shutil.rmtree(f"{a.out}/{n}")
    areas = []
    for f in turns:
        grid, support, meta = tifxyz.load(f)
        name, step = os.path.basename(f), 1 / meta["scale"][0]
        mm = step * meta["voxel_size_um"] / 1000  # between two vertices
        keep = {k: meta[k] for k in ("source", "scroll", "winding", "layout", "normal_outward_sign") if k in meta}
        keep["numbering"] = {k: v for k, v in meta.get("numbering", {}).items() if k in ("cut_deg", "chirality")}
        for i, (r, c, there) in enumerate(cut(support, tifffile.imread(f + "/trust.tif"), round(a.size / mm), a.least * 100 / mm**2, a.share, a.trust), 1):
            z, y, x = np.moveaxis(np.nan_to_num(grid[r, c]), -1, 0)
            m = tifxyz.save(f"{a.out}/{name}_{i:04d}", x, y, z, there.astype(np.uint8), {1: "surface"}, step, meta["voxel_size_um"], keep)
            areas.append(m["area_cm2"])
    if not areas:
        sys.exit("no place is sure enough for a patch")
    print(f"{len(areas):,} patches on {len(turns)} turns, {sum(areas):,.0f} cm2 (the largest {max(areas):.1f} cm2)")


if __name__ == "__main__":
    main()
