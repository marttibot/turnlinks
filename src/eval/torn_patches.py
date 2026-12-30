#!/usr/bin/env python3
"""Patches of single sheets that change the sheet themselves: where several unrollings see the same step.  Part of TurnLinks, MIT licence.

    python3 src/eval/torn_patches.py RUN PATCHES [...] NAME=WINDINGS NAME=WINDINGS [...] [--least 0.05] [--planes A:B] [--csv OUT.csv]

RUN, PATCHES, WINDINGS and --planes are those of by_patches.py. A patch should lie on one winding. Where one unrolling has it on two, the
patch or the unrolling is wrong. Where all of them have it on two, and part it at the same places and by the same number of windings, it is most
likely the patch, all the more if one of them comes from another surface prediction. OUT.csv has a line for each such patch: its name and cm2,
the cm2 that lie on the other winding (--least: at least so many), by how many windings, the place of the step (x y z in voxels of the full
scan, for VC3D's focus), and how wide the strip between the two sides is that not all unrollings have or agree on."""

import argparse
import csv
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import by_patches as P
import handmade as H
import vesdata
from windings import HIGH, Windings, turns_at, unit_of


def steps(part, levels, cm2, points, unit, least):
    """Of every part of a patch on which all have numbers: the places on its commonest numbers, and those where all are off by the same step"""
    both = np.flatnonzero(np.isfinite(levels).all(1))
    order = both[np.argsort(part[both], kind="stable")]
    for some in np.split(order, np.flatnonzero(np.diff(part[order])) + 1):
        if len(some) < 10:
            continue
        kinds, which = np.unique(levels[some], axis=0, return_inverse=True)
        which = which.ravel()
        area = np.bincount(which, cm2[some], len(kinds))
        most = area.argmax()
        off = kinds - kinds[most]
        for k in np.flatnonzero((off == off[:, :1]).all(1) & (off[:, 0] != 0) & (area >= least)):
            here, there = some[which == most], some[which == k]
            d, near = cKDTree(points[here]).query(points[there])
            edge = np.flatnonzero(d <= max(np.percentile(d, 5), d.min() * 1.5))
            middle = (points[there[edge]] + points[here[near[edge]]]) / 2
            one = edge[np.linalg.norm(middle - np.median(middle, 0), axis=1).argmin()]
            yield some, here, there, int(off[k, 0]), (points[there[one]] + points[here[near[one]]]) / 2, float(np.median(d[edge])) * unit / 1000


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("what", nargs="+", metavar="PATCHES or NAME=WINDINGS")
    ap.add_argument("--planes", metavar="A:B")
    ap.add_argument("--within", type=float, default=HIGH, metavar="UM")
    ap.add_argument("--least", type=float, default=0.05, metavar="CM2")
    ap.add_argument("--csv")
    a = ap.parse_args()
    unrollings, sources = [q.split("=", 1) for q in a.what if "=" in q], [q for q in a.what if "=" not in q]
    if len(unrollings) < 2 or not sources:
        ap.error("name one or more archives or folders of patches, and two or more unrollings as NAME=WINDINGS")
    with open(a.run + "/run.json" if os.path.isdir(a.run) else a.run) as f:
        about = json.load(f)
    low, high = map(int, a.planes.split(":")) if a.planes else (about.get("z0", 0) + P.END, about.get("z1", 10**6) - P.END)
    unit, per, core, names = unit_of(about), 2 ** vesdata.ct_level(about), np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float), []
    points, _, patch, row, column, cm2 = P.vertices(sources, about, low, high, names)
    part, angle = H.follow(patch, row, column, about["chirality"] * H.turns_round(core, points), 1)
    part, levels = np.unique(part, return_inverse=True)[1], []
    for name, folder in unrollings:
        w = Windings(folder, about, (low, high))
        levels.append(np.round(turns_at(w, points, a.within / unit)[0] - angle + w.u.seam))
        del w
    levels = np.stack(levels, 1)
    asked = np.isfinite(levels).all(1)
    off = [1 - (lambda s, n, area: (s * area).sum() / area.sum())(*H.shares(part, cm2, np.where(asked, v, np.nan))) for v in levels.T]
    out, torn = [], 0.0
    for some, here, there, by, at, wide in steps(part, levels, cm2, points, unit, a.least):
        x, y, z = ((at[::-1] + 0.5) * per - 0.5).round().astype(int)
        out.append([names[patch[some[0]]], round(float(cm2[some].sum()), 2), round(float(cm2[there].sum()), 3), by, x, y, z, round(wide, 2)])
        torn += float(cm2[there].sum())
    out.sort(key=lambda q: -q[2])
    print(f"{len(names):,} patches, {cm2.sum():,.0f} cm2 between the planes {low} and {high}; all have a surface at {100 * cm2[asked].sum() / cm2.sum():.1f} % of this")
    print("off the commonest winding of its patch: " + ", ".join(f"{name} {100 * v:.1f} %" for (name, _), v in zip(unrollings, off)))
    print(f"all together off by the same step: {100 * torn / cm2[asked].sum():.1f} % of the area, in {len({q[0] for q in out}):,} patches")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["patch", "cm2", "cm2_on_the_other_winding", "windings", "x", "y", "z", "mm_between"])
            w.writerows(out)


if __name__ == "__main__":
    main()
