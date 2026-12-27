#!/usr/bin/env python3
"""Run configuration from a core line.  Part of TurnLinks, MIT licence.

usage: mkcfg.py CORE.json SURFACE.zarr CT.zarr OUT.json [--air 65] [--level 1]
       mkcfg.py configs/core/PHerc1447.json PHerc1447/representations/.../X.zarr PHerc1447/volumes/Y.zarr my.json

CORE.json, all positions in level-0 voxels:
  scroll
  core                       rows [z, x1, y1, x2, y2, ...] along the flat core, the same number of points in every row
  cut_deg, cut_from          angle of the numbering cut, and the point of the row where it starts: first, middle or last
  winding_direction_outward  cw or ccw: how the sheet turns on its way outward, seen with y pointing down; may be left
                             out, then the run finds it from the data (tl_sense.py)
  interpolation_breaks       [[z0, z1], ...]: between these planes the nearer row is used instead of a blend
The numbering cut always starts at the last point of a row in OUT.json. For "first" the row is turned round, for
"middle" it runs back from its end to the middle point.
"""

import argparse
import json
import os

import vesdata


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("core")
    ap.add_argument("surface")
    ap.add_argument("ct")
    ap.add_argument("out")
    ap.add_argument("--air", type=float, default=65, help="grey value between air and papyrus")
    ap.add_argument("--level", type=int, default=1, help="pyramid level of the surface prediction to use")
    a = ap.parse_args()
    with open(a.core) as f:
        d = json.load(f)
    made = vesdata.ct_level(dict(surface=os.path.basename(a.surface), level=a.level))  # level of the scan with these voxels
    q, mask = 2**made, max(4, min(5, made + 2))
    scale = lambda v: round((v - (q - 1) / 2) / q, 2)  # level-0 voxel -> voxel of the level
    start = d.get("cut_from", "last")
    rows = []
    for r in sorted(d["core"]):
        p = [(r[i], r[i + 1]) for i in range(1, len(r), 2)]
        if start == "first":
            p = p[::-1]
        if start == "middle":
            m = len(p) // 2
            if len(p) % 2:
                p = p + p[-2 : m - 1 : -1]
            else:
                middle = (p[m - 1][0] + p[m][0]) / 2, (p[m - 1][1] + p[m][1]) / 2
                p = p + p[-2 : m - 1 : -1] + [middle]
        rows.append([scale(r[0])] + [scale(v) for c in p for v in c])
    core = []
    for i, r in enumerate(rows):
        core.append(r)
        if i + 1 < len(rows):
            n = rows[i + 1]
            za, zb = r[0] * q, n[0] * q
            if any(min(b) < zb - 1 and max(b) > za + 1 for b in d.get("interpolation_breaks", [])):
                m = (r[0] + n[0]) / 2  # two rows close together, so that nothing is blended
                core += [[m - 0.01] + r[1:], [m + 0.01] + n[1:]]
    chirality = {"cw": 1, "ccw": -1, None: None}[d.get("winding_direction_outward")]
    cfg = dict(scroll=d["scroll"], surface=a.surface, ct=a.ct, level=a.level, ct_mask_level=mask, ct_mask_ratio=2 ** (mask - made))
    cfg.update(air=a.air, chirality=chirality, cut=d["cut_deg"], core=core)
    if chirality is None:
        del cfg["chirality"]
    with open(a.out, "w") as f:
        json.dump(cfg, f)
    print(a.out, len(core), "core rows, chirality", chirality or "not given", "cut", d["cut_deg"])


if __name__ == "__main__":
    main()
