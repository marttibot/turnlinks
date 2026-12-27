#!/usr/bin/env python3
"""Turn numbers for surface patches of any origin: on which numbered sheet does each patch lie?
Part of TurnLinks, MIT licence.

usage: patch_turns.py RUN OUT.csv [--atlas] [--folder DIR ...] [--z Z0 Z1]

RUN        folder of a finished run (or an exported label file)
--atlas    all ATLAS-15k and ATLAS-30K patches of this scroll; they are fetched once and kept in $TL_PATCH_CACHE
--folder   tifxyz folders, or folders that hold them (VC3D segments, GrowPatch or winding-model output), coordinates in
           voxels of the full-size scan
--z        planes of the surface level

One row per connected part of a patch:
  cm2, covered   area, and the share of it with a numbered sheet within half a sheet spacing
  turn           number of the sheet at the centre of the patch; +1 = one turn further outward
  winding        the same as a running value: turn + way around the core since the numbering cut (0..1). Neighbours on
                 one sheet differ only by the angle between them
  share          share of the covered area that agrees on this number; a patch that passes over the numbering cut counts
                 as one
  on_sheet       share of the covered area within 0.2 sheet spacings of a detected sheet (a surface laid at random: 0.4)
  good           1 if covered >= 0.5, on_sheet >= 0.55 and share >= 0.9
  z, y, x        centre in voxels of the full-size scan
Patches on the same turn belong side by side on the unrolled sheet; patches whose numbers differ by n lie n turns apart.
Numbers of different scrolls, and of different runs of one scroll, are not aligned with each other.
"""

import argparse
import csv
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/eval")
import common as C
import patches as P
import refs as R


def tifxyz(folder):
    """(name, grid of z y x) of every tifxyz folder in or below a folder. Missing vertices are NaN."""
    import tifffile

    folder = folder.rstrip("/")
    for f in sorted({os.path.dirname(x) for x in glob.glob(folder + "/**/x.tif", recursive=True)}):
        grid = np.stack([tifffile.imread(f"{f}/{c}.tif").astype(np.float32) for c in "zyx"], -1)
        grid[(grid <= 0).any(-1) | ~np.isfinite(grid).all(-1)] = np.nan
        yield os.path.relpath(f, os.path.dirname(folder)) if f != folder else os.path.basename(folder), grid


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--atlas", action="store_true")
    ap.add_argument("--folder", nargs="*", default=[])
    ap.add_argument("--z", type=float, nargs=2)
    a = ap.parse_args()
    labels = C.open_labels(a.run)
    f, cut = 2**labels.scan_level, labels.cut
    if a.z:
        labels.z0, labels.z1 = max(labels.z0, a.z[0]), min(labels.z1, a.z[1])
    z0, z1 = labels.z0, labels.z1

    refs = R.Refs(cut, labels.voxel_um, 1.0 / f, 8.0 if z1 - z0 > 400 else 4.0)
    if a.atlas:
        for source, name, grid in P.load(labels.scroll, labels.volume_name, z0 * f, z1 * f, ["atlas15k", "atlas30k"]):
            refs.add(source, name, grid, z0, z1)
    for d in a.folder:
        for name, grid in tifxyz(d):
            refs.add(os.path.basename(d.rstrip("/")), name, grid, z0, z1)
    if not refs.pieces:
        sys.exit("no patches in these planes")
    refs.finish().lay(labels, stack=False, log=lambda text: print(text, file=sys.stderr, flush=True))
    number, share, judged, cm2 = refs.main_numbers()
    area = refs.mm2.astype(float) / 100
    near = np.bincount(refs.piece[refs.on], weights=area[refs.on], minlength=len(cm2)) / np.maximum(judged, 1e-9)

    rows = []
    for k, p in enumerate(refs.pieces):
        centre = np.array(p["centre"])
        covered, turn, winding = judged[k] / max(cm2[k], 1e-9), "", ""
        if judged[k] > 0:
            turn = int(number[k] + cut.chirality * p["centre_turns"])
            winding = round(turn + cut.chirality * (float(cut.turn(*centre)) % 1.0), 3)
        row = dict(scroll=labels.scroll, source=p["source"], name=p["name"], part=p["part"])
        row.update(cm2=round(float(p["cm2"]), 3), covered=round(float(covered), 3), turn=turn, winding=winding)
        row.update(share=round(float(share[k]), 3), on_sheet=round(float(min(near[k], 1)), 3))
        row["good"] = int(covered >= 0.5 and near[k] >= 0.55 and share[k] >= 0.9)
        row.update({x: round(float(v) * f + (f - 1) / 2, 1) for x, v in zip("zyx", centre)})
        rows.append(row)
    rows.sort(key=lambda r: (r["turn"] == "", r["winding"] or 0))
    with open(a.out, "w", newline="") as h:
        table = csv.DictWriter(h, rows[0].keys())
        table.writeheader()
        table.writerows(rows)

    good = [r for r in rows if r["good"]]
    if not good:
        print(f"{len(rows)} patches, none with a clear turn -> {a.out}")
        return
    clear, total = sum(r["cm2"] for r in good), sum(r["cm2"] for r in rows)
    lowest, highest = min(r["turn"] for r in good), max(r["turn"] for r in good)
    print(f"{len(rows)} patches, {len(good)} with a clear turn ({clear:.1f} of {total:.1f} cm2)", end="")
    print(f", turns {lowest} to {highest} -> {a.out}")


if __name__ == "__main__":
    main()
