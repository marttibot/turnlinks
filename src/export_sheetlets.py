#!/usr/bin/env python3
"""All numbered pieces of sheet of a finished run in one compact file.  Part of TurnLinks, MIT licence.

usage: export_sheetlets.py RUN OUT.npz [--min-confidence 0]

Arrays with one entry per sheetlet (a piece of one sheet; neighbours lie about 0.25 mm apart):
  zyx         uint16 x 3   centre in half voxels of the surface level: divide by 2. Level-0 voxel = value / 2 * ratio +
                           (ratio - 1) / 2, with ratio = level-0 voxels per voxel of the surface level
  normal      int8 x 3     unit normal z, y, x times 127, pointing away from the core
  turn        int16        number of the turn, +1 per turn outward; it changes by the chirality where the sheet passes
                           the numbering cut
  confidence  uint8        per cent of the links along the sheet that agree with the number
  meta        json text    scroll, volumes, core line, cut, chirality, and how to turn numbers into running windings
"""

import argparse
import json
import os
import sys

import numpy as np

WINDING = (
    "turn + chirality * angle / 360, angle = direction from the last core point (degrees, atan2(y, x)) minus cut,"
    " taken from 0 to 360"
)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--min-confidence", type=int, default=0, help="per cent")
    a = ap.parse_args()
    a.out += "" if a.out.endswith(".npz") else ".npz"
    with open(a.run + "/run.json") as f:
        info = json.load(f)
    with open(a.run + "/solve.json") as f:
        summary = json.load(f)
    parts, last_top = [], -1
    for c in info["chunks"]:
        s = np.fromfile(f"{a.run}/{c}.sl", np.float32).reshape(-1, 14)
        labels = np.fromfile(f"{a.run}/{c}.lab", np.int32).reshape(-1, 4)
        if len(s) != len(labels):
            sys.exit(f"{c}: the labels do not fit the sheetlets")
        if not len(s):
            continue
        layer, turn, orientation, confidence = s[:, 0], labels[:, 0], labels[:, 1:2], labels[:, 2]
        # the window layer that is shared with the chunk before is there already
        k = (layer != last_top) & (confidence >= 10 * a.min_confidence)
        last_top = layer.max()
        centre = np.rint(np.clip(s[k, 2:5], 0, 32767) * 2).astype(np.uint16)
        normal = np.rint(s[k, 5:8] * orientation[k] * 127).astype(np.int8)
        parts.append((centre, normal, turn[k].astype(np.int16), (confidence[k] / 10).round().astype(np.uint8)))
    centre, normal, turn, confidence = map(np.concatenate, zip(*parts))
    meta = {k: info.get(k) for k in ("scroll", "surface", "ct", "level", "chirality", "cut", "core")}
    meta.update(core_columns="z x1 y1 [x2 y2 ..] in voxels of the surface level", winding=WINDING)
    meta.update(cost=summary.get("cost"), proven_minimum=summary.get("proven_minimum"))
    np.savez_compressed(a.out, zyx=centre, normal=normal, turn=turn, confidence=confidence, meta=json.dumps(meta))
    size = os.path.getsize(a.out) / 1e6
    print(f"{len(turn)} sheetlets, turns {turn.min()}..{turn.max()}, mean confidence {confidence.mean():.1f} %", end="")
    print(f", {size:.1f} MB -> {a.out}")


if __name__ == "__main__":
    main()
