#!/usr/bin/env python3
"""How far do the closed windings of any unrolling lie from the sheets that were detected in the scan?  Part of TurnLinks, MIT licence.

    python3 how_far.py RUN NAME=WINDINGS[@UM] [...] [--within 63] [--share 0.1] [--threads 8] [--json OUT.json]

RUN: a finished run of the scroll; its pieces of sheet (c*.sl) come from the team's surface prediction, the numbers in the run are not used.
WINDINGS: a folder with one tifxyz folder per winding; @UM gives the voxel size of the positions, where the files do not say it.

For a tenth of the vertices (--share), drawn at random: the distance to the nearest detected piece of sheet, at right angles to that piece. The piece
must lie at most 0.27 mm beside the place and be turned by less than 45 degrees against the surface; a step beside counts half as much as one across, so
that the sheet below is asked and not a nearer piece of the next one. Said are the median of these distances, the share of all vertices with a detected
sheet within 63 um (--within), and the share that has none near.

The sheets lie close together, so any surface that runs about as they do has one near it. "By chance" says how much of it that is: the same vertices,
moved by 0.1 to 0.6 mm towards the core or away from it."""

import argparse
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from windings import Windings, unit_of

SIDE, REACH, LEVEL, MOVE = 0.27, 0.6, 0.7, (0.1, 0.6)  # mm, mm, cosine, mm


def detected(run, about):
    """Place and normal of all detected pieces of sheet, each once"""
    starts, place, normal = [int(c[1:]) for c in about["chunks"]], [], []
    for c in about["chunks"]:
        s = np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)
        s = s[s[:, 0] < min((n for n in starts if n > int(c[1:])), default=np.inf)]
        place.append(s[:, 2:5])
        normal.append(s[:, 5:8])
    return np.concatenate(place), np.concatenate(normal)


def far(tree, place, normal, p, n, unit, threads):
    """Distance of every place to the nearest detected piece, in um; infinite: there is none"""
    side, reach = SIDE * 1000 / unit, REACH * 1000 / unit
    out = np.full(len(p), np.inf)
    for i in range(0, len(p), 400000):
        q, m = p[i : i + 400000], n[i : i + 400000]
        d, k = tree.query(q, k=24, distance_upper_bound=reach, workers=threads)
        ok, k = np.isfinite(d), np.where(np.isfinite(d), k, 0)
        to = q[:, None] - place[k]
        h = np.abs((to * normal[k]).sum(2))
        beside2 = np.maximum((to * to).sum(2) - h * h, 0)
        ok &= (beside2 < side**2) & (np.abs((normal[k] * m[:, None]).sum(2)) > LEVEL)
        cost = np.where(ok, h * h + beside2 / 4, np.inf)
        h = np.take_along_axis(h, cost.argmin(1)[:, None], 1)[:, 0]
        out[i : i + 400000] = np.where(np.isfinite(cost.min(1)), h, np.inf) * unit
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("unrollings", nargs="+", metavar="NAME=WINDINGS[@UM]")
    ap.add_argument("--within", type=float, default=63.0)
    ap.add_argument("--share", type=float, default=0.1)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.run + "/run.json") as f:
        about = json.load(f)
    unit = unit_of(about)
    place, normal = detected(a.run, about)
    tree = cKDTree(place)
    print(f"{len(place):,} detected pieces of sheet, voxel {unit:.2f} um", flush=True)
    said = {}
    for text in a.unrollings:
        name, _, folder = text.partition("=")
        rng = np.random.default_rng(0)
        u = Windings(folder, about).u
        got, every = [], u.windings
        for one in every:  # winding by winding: a whole scroll has 14 million vertices
            u.windings = [one]
            v = u.vertices(about["z0"], about["z1"])
            if v is not None:
                some = rng.random(len(v[0])) < a.share
                got.append((v[0][some], v[1][some]))
        p, n = (np.concatenate(x) for x in zip(*got))
        h = far(tree, place, normal, p, n, unit, a.threads)
        move = rng.uniform(*MOVE, len(p)) * rng.choice([-1, 1], len(p)) * 1000 / unit
        chance = far(tree, place, normal, p + n * move[:, None], n, unit, a.threads)
        said[name] = s = {
            "vertices": len(p),
            "median_um": float(np.median(h[np.isfinite(h)])),
            "within": float((h <= a.within).mean()),
            "none_near": float((~np.isfinite(h)).mean()),
            "median_um_by_chance": float(np.median(chance[np.isfinite(chance)])),
            "within_by_chance": float((chance <= a.within).mean()),
        }
        print(
            f"{name:12s} {len(p):,} vertices: median {s['median_um']:.0f} um from the nearest detected sheet, {100 * s['within']:.1f} % within {a.within:.0f} um, "
            f"{100 * s['none_near']:.1f} % have none near (by chance: {s['median_um_by_chance']:.0f} um, {100 * s['within_by_chance']:.1f} %)",
            flush=True,
        )
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"run": os.path.basename(os.path.abspath(a.run)), "within_um": a.within, "share": a.share, "unrollings": said}, f, indent=1)


if __name__ == "__main__":
    main()
