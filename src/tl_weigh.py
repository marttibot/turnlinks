#!/usr/bin/env python3
"""What do the gaps and one sheet weigh in this scan?  The two numbers that the count by mass needs (tl_mass.cpp,
"air_level" and "sheet_mass" of a configuration).  Part of TurnLinks, MIT licence.

usage: tl_weigh.py RUN [--ct URL --ct-level N] [--chunks 6] [--threads N]

RUN is a run whose sheets are done (.sl, run.json). The CT is read around the sheetlets of a few chunks, spread over the
height, from the same place as in the evidence stage, or from --ct.
- Air: the commonest CT value in the gaps between the sheets. It belongs to the scan, not to a place: where all sheets
  are pressed together there are no gaps, so the chunks with the lowest values count.
- One sheet: two sheets of which the centres are only 4.5 to 7.5 voxels apart (of about 19 um: 90 to 145 um) touch each
  other. There is no room for a third one between them. So the papyrus from the centre of one to the centre of the
  other is the mass of one sheet: half of the one and half of the other. The mean over all such pairs is taken.
  Sheets that lie so close are rather thin, and the mass is not quite the same everywhere in a scan: PHerc0139 is counted
  with 1.12 times this value (docs/CHOICES.md), and "sheet_by_place" can take it at every place of the roll (tl_place.py).
"""

import argparse
import glob
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata as V
from tl_evidence import save_box, sheet_counts
from tl_sense import spread

NEAR, FAR, GOOD = 4.5, 7.5, 0.3  # distance of touching sheets, voxels; least support of both


def air_level(ct, low, centres, normals):
    """The commonest value of the darkest place within 12 voxels on either side of a sheet, if it is a gap."""
    side = np.cross(normals, [1.0, 0, 0])
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    up, size, lines = np.cross(normals, side), np.array(ct.shape) - 1, []
    for s in np.arange(-12, 12.1, 1.0):
        total = np.zeros(len(centres), np.float32)
        for u in (-3, 0, 3):
            for v in (-3, 0, 3):
                p = np.clip(np.rint(centres + u * side + v * up + s * normals - low).astype(np.int64), 0, size)
                total += ct[p[:, 0], p[:, 1], p[:, 2]]
        lines.append(total / 9)
    lines = np.array(lines)
    dark = np.concatenate([lines[:9].min(0), lines[-9:].min(0)])
    dark = dark[(dark > 0) & (dark < np.percentile(lines[12], 20))]  # darker than nearly all sheets
    n = np.convolve(np.bincount(np.rint(dark).astype(int), minlength=256), np.ones(3), "same")
    return float(np.argmax(n))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--ct")
    ap.add_argument("--ct-level", type=int, default=1)
    ap.add_argument("--chunks", type=int, default=6)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads))
    files = sorted(glob.glob(a.run + "/c*.sl"))
    files = [f for f in files if os.path.getsize(f) > 56 * 20000] or files
    if not a.ct:
        with open(a.run + "/run.json") as f:
            a.ct, a.ct_level, _ = V.sources(json.load(f))
    ct = V.level(a.ct, a.ct_level, threads=16)
    rows = []
    for f in spread(files, a.chunks):
        s = np.fromfile(f, np.float32).reshape(-1, 14)
        s = s[s[:, 0] == np.median(s[:, 0])]  # one layer of windows
        centres, normals = s[:, 2:5], s[:, 5:8] / np.linalg.norm(s[:, 5:8], axis=1, keepdims=True)
        lo, hi = np.floor(centres.min(0) - 24).astype(int), np.ceil(centres.max(0) + 24).astype(int)
        with tempfile.TemporaryDirectory(dir=a.run) as tmp:
            save_box(ct, [int(v) for q in zip(lo, hi) for v in q], tmp + "/ct.raw", centres, 24)
            box = np.memmap(tmp + "/ct.raw", np.uint8, "r", shape=tuple(hi - lo))
            few = np.random.default_rng(0).permutation(len(s))[:60000]
            air = air_level(box, lo, centres[few], normals[few])
            del box
            s.tofile(tmp + "/c.sl")
            mass, _ = sheet_counts(tmp + "/c", "tl_mass", tmp + "/ct.raw", *map(str, (*(hi - lo), *lo)), str(air), "1", env=env)
        n = normals[1:] + normals[:-1]
        apart = ((centres[1:] - centres[:-1]) * n).sum(1) / np.linalg.norm(n, axis=1).clip(1e-9)
        ok = (apart > NEAR) & (apart < FAR) & np.isfinite(mass[:-1]) & (s[1:, 9] > GOOD) & (s[:-1, 9] > GOOD)
        name = f"{os.path.basename(f)[:-3]}: planes {s[:, 2].min():.0f}-{s[:, 2].max():.0f}"
        rows.append((name, air, mass[:-1][ok].mean(), apart[ok].mean(), ok.sum()))
        print(f"{name}, darkest places between sheets {air:.0f}", flush=True)
    airs = np.array([r[1] for r in rows])
    air = np.median(airs[airs < airs.min() + 8])
    sheet = [mass + (own - air) * way for _, own, mass, way, _ in rows]  # with one air level for all
    for r, m in zip(rows, sheet):
        print(f"{r[0]}: {r[4]} pairs of touching sheets, one sheet {m:.0f}")
    print(f'"air_level": {air:.0f}, "sheet_mass": {np.median(sheet):.0f}')


if __name__ == "__main__":
    main()
