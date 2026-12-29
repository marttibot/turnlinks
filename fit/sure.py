#!/usr/bin/env python3
"""Arm S: of the numbers of arm T only those of which TurnLinks is sure.  Part of TurnLinks, MIT licence.

    python3 sure.py AFTER OUT

AFTER  the corrected windings that arms.py was given. Their trust.tif says how likely it is, in percent, that the winding has kept to its sheet
OUT    the folder that arms.py has made. It gets after/numbers_sure.json: the points of after/numbers.json for which the nearest vertex of the
       windings has a trust of 80 % or more"""

import glob
import json
import sys

import numpy as np
import tifffile
from scipy.spatial import cKDTree

SURE, NEAR = 80, 5.0  # percent; a vertex farther away than this says nothing about a point (voxels of 19.2 um)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    windings, out = sys.argv[1:]
    vertices, trust = [], []
    for d in sorted(glob.glob(windings + "/w*/")):
        x, there = np.stack([tifffile.imread(f"{d}{c}.tif") for c in "zyx"], -1), tifffile.imread(d + "support.tif") > 0
        there &= (x > 0).all(-1)
        vertices.append((x[there] + 0.5) / 8 - 0.5)  # voxels of the scan to voxels of 19.2 um
        trust.append(tifffile.imread(d + "trust.tif")[there])
    q = np.load(out + "/points.npz")
    far, i = cKDTree(np.concatenate(vertices)).query(q["p"], workers=-1)
    sure = np.where(far < NEAR, np.concatenate(trust)[i], 0) >= SURE
    sure = iter(sure[q["ok"] & (q["after"] > 0)])  # the points of numbers.json, in the same order
    with open(out + "/after/numbers.json") as f:
        document = json.load(f)
    groups, n = {}, 0
    for name, group in document["collections"].items():
        some = [p for p in group["points"].values() if next(sure)]
        if some:
            groups[name] = {**group, "points": {str(n + k): p for k, p in enumerate(some, 1)}}
            n += len(some)
    with open(out + "/after/numbers_sure.json", "w") as f:
        json.dump({**document, "collections": groups}, f)
    print(n, "points in", len(groups), "collections")


if __name__ == "__main__":
    main()
