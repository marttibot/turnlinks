#!/usr/bin/env python3
"""What does the count between neighbours say where two sheets touch?  It gives RHO, a setting of the configuration.
Part of TurnLinks, MIT licence.

    python3 touching.py RUN [--json OUT.json]

RUN is a run whose evidence stage is done, of a whole scroll or of a slab; 9 mm are enough. It need not be numbered yet.

From one piece of sheet to the next one of its window the evidence stage counts the sheets, with the public spacing field
or by mass (<chunk>.den). Where the centres of two detected sheets are only 86 to 144 um apart, the two touch, and there
is no room for a third one. So the count has to be 1 there, and what it says instead is what it gives for one sheet in
this scan. The solver takes sheets for hidden where the count gives more than RHO for one sheet, 1.05 if the configuration
does not say otherwise. In a scan where the field gives 1.2 it finds hidden sheets that are not there, and puts windings
in for them. So RHO should be 1.05 times the value that is measured here:

    "settings": {"RHO": 1.24}

Only the scan and our own pieces of sheet are asked, no mark, no patch and no other unrolling. If the run is numbered, the
last line says how the numbers of these pairs differ. They should differ by one.
"""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vesdata

NEAR, FAR, GOOD = 86.4, 144.0, 0.3  # um between the centres of two sheets that touch; least support of both (tl_weigh.py)
RHO = 1.05  # the default of tl_label, for a count that gives 1 for one sheet


def pairs(run, chunk, unit):
    """The touching pairs of one chunk: what the count says, and by how much the number rises (nan: no numbers yet)"""
    s = np.fromfile(f"{run}/{chunk}.sl", np.float32).reshape(-1, 14)
    count = np.fromfile(f"{run}/{chunk}.den", np.float32) if os.path.exists(f"{run}/{chunk}.den") else np.full(len(s), -1.0)
    n = s[1:, 5:8] / np.linalg.norm(s[1:, 5:8], axis=1, keepdims=True) + s[:-1, 5:8] / np.linalg.norm(s[:-1, 5:8], axis=1, keepdims=True)
    size = np.linalg.norm(n, axis=1)  # 2 if both sheets run the same way
    apart = ((s[1:, 2:5] - s[:-1, 2:5]) * n).sum(1) / size.clip(1e-9) * unit
    ok = (s[1:, :2] == s[:-1, :2]).all(1) & (size > 1.9) & (apart > NEAR) & (apart < FAR) & (np.minimum(s[1:, 9], s[:-1, 9]) > GOOD)
    rise = np.full(len(s) - 1, np.nan)
    if os.path.exists(f"{run}/{chunk}.lab"):
        number, side = np.fromfile(f"{run}/{chunk}.lab", np.int32).reshape(-1, 4)[:, :2].T
        rise = np.where(side[1:] == side[:-1], (number[1:] - number[:-1]) * side[:-1], np.nan)
    return count[:-1][ok], rise[ok]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.run + "/run.json") as f:
        about = json.load(f)
    unit = vesdata.voxel_um(about) * 2 ** vesdata.ct_level(about)
    counts, rises = [], []
    for c in about["chunks"]:
        if os.path.getsize(f"{a.run}/{c}.sl") < 2 * 56:
            continue
        count, rise = pairs(a.run, c, unit)
        counts.append(count[count >= 0])
        rises.append(rise[np.abs(rise) < 20])  # further apart: over the numbering cut, or at the core
        if len(about["chunks"]) > 1 and len(counts[-1]) >= 1000:
            print(f"  planes {24 * int(c[1:])} to {24 * (int(c[1:]) + about.get('chunk_layers', 8))}: {counts[-1].mean():.3f}, {len(counts[-1]):,} pairs")
    count, rise = np.concatenate(counts), np.concatenate(rises)
    out = dict(scroll=about["scroll"], pairs=len(count), counted="mass" if "sheet_mass" in about else "field")
    if len(count) < 1000:
        print(f"{about['scroll']}: nothing is counted between the neighbours of this run (no spacing field for this scan, no sheet_mass), so RHO does nothing")
    else:
        mean = float(count.mean())
        out.update(count=round(mean, 3), rho=round(RHO * max(mean, 1), 2), has=about.get("settings", {}).get("RHO", RHO))
        print(f"{about['scroll']}: where two sheets touch, the {out['counted']} counts {mean:.3f} sheets from one to the next (median {np.median(count):.3f}, {len(count):,} pairs)")
        if out["counted"] == "field":
            print(f'  "settings": {{"RHO": {out["rho"]}}}   (this run has {out["has"]})')
        else:
            print('  By mass this should be 1. If it is not, measure "sheet_mass" with src/tl_weigh.py')
    if len(rise):
        out.update(one=float((rise == 1).mean()), same=float((rise == 0).mean()), more=float((rise >= 2).mean()))
        print(f"  their numbers: one apart {out['one']:.1%}, the same {out['same']:.1%}, two or more apart {out['more']:.1%}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
