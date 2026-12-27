#!/usr/bin/env python3
"""Are turns lost or counted twice?  Two checks of a finished run that need no reference.  Part of TurnLinks, MIT licence.

    python3 count_check.py RUN [--bin 15] [--heights 4] [--json OUT.json]

1. Papyrus per turn. The mass of papyrus between two neighbouring sheetlets, in sheets (tl_mass, <chunk>.mas), divided by
   the rise of their numbers. One turn of the roll adds one sheet, so the value should be the same everywhere. Where it
   is 1.5, every second turn is missing in the numbers.
2. Touching sheets. Two detected sheets of which the centres are 4.5 to 7.5 voxels apart (of about 19 um: 90 to 145 um)
   touch each other: there is no room for a third one between them. Their numbers must differ by one. "Merged" = both
   have the same number, "skipped" = they are two apart. A hole in a sheet lets its two neighbours touch, so a few
   skips are right. Many merged pairs mean that turns are lost.

Both are given by turn, from the core outward, and by height.
"""

import argparse
import glob
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

NEAR, FAR, BESIDE = 4.5, 7.5, 4.0  # voxels: distance of two touching sheets, and how far beside each other


def touching(centres, normals, number):
    """Pairs of sheets that touch: number of the inner one, and by how much the number rises to the outer one."""
    pairs = cKDTree(centres).query_pairs(np.hypot(FAR, BESIDE), output_type="ndarray")
    i, j = pairs[:, 0], pairs[:, 1]
    way, n = centres[j] - centres[i], normals[i] + normals[j]
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    apart = (way * n).sum(1)
    beside = np.sqrt(np.maximum((way * way).sum(1) - apart**2, 0))
    ok = (beside < BESIDE) & (np.abs(apart) > NEAR) & (np.abs(apart) < FAR) & ((normals[i] * normals[j]).sum(1) > 0.85)
    i, j = np.where(apart > 0, i, j)[ok], np.where(apart > 0, j, i)[ok]
    return number[i], number[j] - number[i]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--bin", type=int, default=15, help="turns per column")
    ap.add_argument("--heights", type=int, default=4, help="number of height ranges")
    ap.add_argument("--json")
    a = ap.parse_args()
    chunks = [os.path.basename(p)[:-4] for p in sorted(glob.glob(a.run + "/c*.lab"))]
    if not chunks:
        sys.exit("no numbers in " + a.run)
    parts = [list(p) for p in np.array_split(chunks, min(a.heights, len(chunks)))]
    number = np.concatenate([np.fromfile(f"{a.run}/{c}.lab", np.int32)[::4] for c in chunks[:: max(1, len(chunks) // 20)]])
    lo, hi = np.percentile(number, [0.2, 99.8])
    edges = np.arange(np.floor(lo / a.bin) * a.bin, hi + a.bin, a.bin).astype(int)
    result = dict(run=a.run, turns=edges.tolist(), heights=[], papyrus=[], merged=[], right=[], skipped=[], pairs=[])
    total = np.zeros((5, len(edges) - 1))
    for part in parts:
        mass, turns, pairs, z = np.zeros((2, len(edges) - 1)), np.zeros(len(edges) - 1), np.zeros((3, len(edges) - 1)), []
        for c in part:
            s = np.fromfile(f"{a.run}/{c}.sl", np.float32).reshape(-1, 14)
            lab = np.fromfile(f"{a.run}/{c}.lab", np.int32).reshape(-1, 4)
            if not len(s):
                continue
            z += [s[:, 2].min(), s[:, 2].max()]
            if os.path.exists(f"{a.run}/{c}.mas"):
                m = np.fromfile(f"{a.run}/{c}.mas", np.float32)
                k = np.nonzero(np.r_[(s[1:, :2] == s[:-1, :2]).all(1), False] & (m >= 0))[0]
                rise = (lab[k + 1, 0] - lab[k, 0]) * lab[k, 1]
                k, rise = k[np.abs(rise) < 6], rise[np.abs(rise) < 6]
                mass[0] += np.histogram(lab[k, 0], edges, weights=m[k])[0]
                turns += np.histogram(lab[k, 0], edges, weights=rise)[0]
            middle = np.median(s[:, 0])
            q = s[:, 0] == middle  # one layer of windows of every chunk
            n = s[q, 5:8] * lab[q, 1:2]
            inner, rise = touching(s[q, 2:5].astype(float), n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9), lab[q, 0])
            for r in range(3):
                pairs[r] += np.histogram(inner[rise == r], edges)[0]
        total += np.vstack([mass[:1], turns, pairs])
        result["heights"].append([round(float(min(z))), round(float(max(z)))])
        report(result, mass[0], turns, pairs)
    result["heights"].append("all")
    report(result, total[0], total[1], total[2:])
    print("turns              " + " ".join(f"{p:4d}..{q - 1:<4d}" for p, q in zip(edges, edges[1:])))
    for name, key, form in (
        ("sheets of papyrus per turn", "papyrus", "{:.2f}"),
        ("touching sheets with one number, %", "merged", "{:.0f}"),
        ("touching sheets one turn apart, %", "right", "{:.0f}"),
        ("touching sheets two turns apart, %", "skipped", "{:.0f}"),
    ):
        print(name)
        for h, row in zip(result["heights"], result[key]):
            where = h if h == "all" else f"planes {h[0]}-{h[1]}"
            print(f"  {where:17s}" + " ".join(f"{'-' if v is None else form.format(v):^10s}" for v in row))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(result, f, indent=1)


def report(result, mass, turns, pairs):
    n = pairs.sum(0)
    result["papyrus"].append([round(m / t, 3) if t > 300 and m > 0 else None for m, t in zip(mass, turns)])
    for key, p in zip(("merged", "right", "skipped"), pairs):
        result[key].append([round(100 * v / k, 1) if k > 100 else None for v, k in zip(p, n)])
    result["pairs"].append(n.astype(int).tolist())


if __name__ == "__main__":
    main()
