#!/usr/bin/env python3
"""How well does a sheet that tl_segment.py makes at once agree with the closed windings of the same numbers?  Part of TurnLinks, MIT licence.

usage: segments.py RUN SURFACES [--places 40] [--seed 5] [--keep FOLDER] [--json FILE]

At random pieces of sheet of a finished numbering (RUN) the sheet around is made into a surface, 12 cm wide and 2.4 cm high.
Every vertex of it that rests on a detected sheet is compared with the closed windings (SURFACES/windings, tl_surfaces.py): how
far is it from them along their normal, and is the nearest one the winding with its number? Only one winding is in memory at a
time.
"""

import argparse
import glob
import json
import os
import sys
import tempfile
import time
import warnings

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
import tifxyz
import tl_live
import tl_segment
import tl_strip

MARGIN = 60  # voxels of the run around a sheet: closed windings further away are not looked at


def random_places(run, many, seed, folder):
    """Surfaces of the sheets through random pieces: their vertices on a detected sheet, and the turn of each"""
    about, rng, out = json.load(open(run + "/run.json")), np.random.default_rng(seed), []
    unit = tl_live.Numbered(run, (-1e9, 0)).unit
    edge = 12000 / unit + tl_live.LAYER
    while len(out) < many:
        z = float(rng.uniform(about["z0"] + edge, about["z1"] - edge))
        live = tl_live.Numbered(run, (z, 12))
        c = live.near(z)
        q = live.chunk(c)
        some = np.flatnonzero((q["layer"] == int(z // tl_live.LAYER)) & (q["support"] > 0.3))
        if not len(some):
            continue
        r = tl_segment.make(tl_strip.Strips(live), c, int(rng.choice(some)), z, f"{folder}/{len(out):03d}")
        if not r:
            continue
        p, support, meta = tifxyz.load(r["folder"])
        on = support == 2
        turn = np.interp(np.nonzero(on)[1], [0, p.shape[1] - 1], r["turns"])
        out.append(dict(r, z=z, points=p[on], turn=turn, near=np.full(on.sum(), np.inf), off=np.zeros(on.sum()), sheet=np.zeros(on.sum(), bool), winding_there=np.zeros(on.sum(), int)))
        print(f"  {len(out)} of {many}: winding {r['winding']:+d}, {r['area_cm2']:.1f} cm2, {r['detected_cm2']:.1f} on a detected sheet, {r['seconds']:.1f} s", flush=True)
    return out


def compare(places, folder):
    """Fills in, for every vertex, the nearest vertex of all closed windings: its distance along the normal in um, whether it lies on
    a detected sheet, and its winding"""
    for f in sorted(glob.glob(folder + "/windings/w*")):
        p, support, meta = tifxyz.load(f)
        height, far, um = np.nanmean(p[..., 0], axis=1), MARGIN / meta["scale"][0] / 10, meta["voxel_size_um"]
        for q in places:
            low, high = q["points"].min(0) - far, q["points"].max(0) + far
            rows = np.flatnonzero((height > low[0]) & (height < high[0]))
            if len(rows) < 3:
                continue
            some, rest = p[rows[0] : rows[-1] + 1], support[rows[0] : rows[-1] + 1]
            normal = np.cross(np.gradient(some, axis=1), np.gradient(some, axis=0))
            normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
            there = np.isfinite(normal).all(-1) & (some > low).all(-1) & (some < high).all(-1)
            if there.sum() < 10:
                continue
            d, i = cKDTree(some[there]).query(q["points"], distance_upper_bound=far / 3)
            new = d < q["near"]
            i = i[new]
            q["near"][new], q["sheet"][new], q["winding_there"][new] = d[new], rest[there][i] == 2, int(os.path.basename(f)[1:])
            q["off"][new] = np.abs(((q["points"][new] - some[there][i]) * normal[there][i]).sum(1)) * um


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("surfaces")
    ap.add_argument("--places", type=int, default=40)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--keep", help="folder for the surfaces")
    ap.add_argument("--json")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice")
    t = time.time()
    with tempfile.TemporaryDirectory() as folder:
        places = random_places(a.run, a.places, a.seed, a.keep or folder)
        compare(places, a.surfaces)
    off, same, vertices = [], [], 0
    for q in places:
        found, part = np.isfinite(q["near"]) & q["sheet"], q["turn"] % 1
        step = np.floor(q["turn"]).astype(int) - q["winding_there"]  # the two may begin to count at another winding
        kinds, many = np.unique(step[found], return_counts=True)
        step = step - (kinds[many.argmax()] if len(kinds) else 0)
        off.append(q["off"][found])
        same.append(((step == 0) | (np.abs(step) == 1) & (np.abs(part - 0.5) > 0.35))[found])  # near the numbering cut either is right
        vertices += len(found)
    off, same = np.concatenate(off), np.concatenate(same)
    area = {k: float(sum(q[k] for q in places)) for k in ("area_cm2", "detected_cm2")}
    out = dict(places=len(places), vertices=vertices, compared=len(off), median_um=float(np.median(off)), within={str(d): float((off < d).mean()) for d in (20, 40, 100)})
    out.update(same_winding=float(same.mean()), seconds_median=float(np.median([q["seconds"] for q in places])), seconds_max=max(q["seconds"] for q in places), **area)
    print(
        f"{len(places)} sheets, {area['area_cm2']:.0f} cm2, {area['detected_cm2']:.0f} on a detected sheet, {out['seconds_median']:.1f} s each in the median. "
        f"Where the closed windings lie on a detected sheet, too ({100 * len(off) / vertices:.0f} % of the vertices), they are {out['median_um']:.1f} um away in the median, "
        + ", ".join(f"{100 * v:.1f} % within {k} um" for k, v in out["within"].items()) + f", {100 * out['same_winding']:.1f} % on the winding with the same number; {time.time() - t:.0f} s"
    )  # fmt: skip
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
