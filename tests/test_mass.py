#!/usr/bin/env python3
"""tl_mass on an artificial pack of sheets: free ones, two pressed into one block, one that has split into two layers, and
a leaning pack. The counts must be the numbers of sheets that were put in. Also the check of a finished run
(src/eval/count_check.py) on numbers with a known mistake, and the places near the core where nothing is counted."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
AIR, SHEET = 43, 250.0  # CT value of air; mass of a sheet: 50 above air x 5 voxels


def pack(places, tilt=0.0, size=96):
    """CT box with one sheet of the given (place along x, thickness, value above air) after the other."""
    z, y, x = np.meshgrid(*[np.arange(size, dtype=np.float32)] * 3, indexing="ij")
    c, s = np.cos(tilt), np.sin(tilt)
    along = (x - size / 2) * c + (y - size / 2) * s
    ct = np.full((size,) * 3, float(AIR), np.float32)
    for place, thick, value in places:
        ct += value * np.clip(thick / 2 + 0.5 - np.abs(along - place), 0, 1)  # soft edges, right mass
    return np.clip(np.rint(ct), 1, 255).astype(np.uint8), np.array([0, s, c], np.float32)


def sheetlets(places, normal, size=96):
    """One window with a sheetlet at every place, in the layout of a .sl file (src/tl_common.h)."""
    s = np.zeros((len(places), 14), np.float32)
    s[:, 0], s[:, 1] = 4, 4096 * 3 + 3
    s[:, 2:5] = size / 2 + np.outer(places, normal)
    s[:, 5:8], s[:, 8], s[:, 9], s[:, 10] = normal, places, 0.6, 100
    return s


def count(folder, ct, s, sheet=str(SHEET)):
    s.tofile(folder + "/c00004.sl")
    ct.tofile(folder + "/ct.raw")
    sides = [str(n) for n in ct.shape]
    args = [SRC + "/tl_mass", folder + "/c00004", folder + "/ct.raw", *sides, "0", "0", "0", str(AIR), sheet]
    subprocess.run(args, check=True, stderr=subprocess.DEVNULL)
    return np.fromfile(folder + "/c00004.den", np.float32)


def main():
    with tempfile.TemporaryDirectory() as t:
        # sheets at -30, -20, then 3 pressed together (-5, 0, 5), of which only the outer two were detected, then 14,
        # and one at 26 that has split into two layers of half its mass
        solid = [(-30, 5, 50), (-20, 5, 50), (-5, 5, 50), (0, 5, 50), (5, 5, 50), (14, 5, 50), (24, 2.5, 50), (30, 2.5, 50)]
        seen, want = [-30, -20, -5, 5, 14, 24, 30], [1, 1, 2, 1, 0.75, 0.5]
        for tilt in (0.0, 0.5):
            ct, normal = pack(solid, tilt)
            got = count(t, ct, sheetlets(seen, normal))
            assert got[-1] == -1, "the last sheetlet has nothing behind it"
            assert np.abs(got[:-1] - want).max() < 0.06, (tilt, got)
        # the mass of a sheet may depend on the height
        ct, normal = pack(solid)
        got = count(t, ct, sheetlets(seen, normal), "0:125,96:375")
        assert np.abs(got[:-1] - want).max() < 0.06, got
        # a hole of the scan (value 0) weighs nothing, two windows are not mixed
        ct[:, :, 60:] = 0
        s = sheetlets(seen, normal)
        s[2:, 1] += 1
        got = count(t, ct, s)
        assert got[1] == -1 and abs(got[2] - 2) < 0.06 and got[4] < 0.05, got

        # the check of a finished run: 40 sheets, 6 voxels apart, numbers that lose a turn at every second step
        n, rows = 40, []
        for w in range(60):
            q = sheetlets(np.arange(n) * 6.0, np.array([0, 0, 1], np.float32), size=0)
            q[:, 1], q[:, 3] = w, w * 20
            rows.append(q)
        np.concatenate(rows).tofile(t + "/c00004.sl")
        for lost, number in ((False, np.arange(n)), (True, np.arange(n) // 2)):
            lab = np.zeros((n * 60, 4), np.int32)
            lab[:, 0], lab[:, 1] = np.tile(number, 60), 1
            lab.tofile(t + "/c00004.lab")
            np.where(np.arange(n * 60) % n == n - 1, -1, 1).astype(np.float32).tofile(t + "/c00004.mas")
            out = subprocess.run(
                [sys.executable, SRC + "/eval/count_check.py", t, "--bin", "100", "--heights", "1", "--json", t + "/o.json"],
                check=True, capture_output=True, text=True,
            ).stdout  # fmt: skip
            r = json.load(open(t + "/o.json"))
            mass, merged = r["papyrus"][-1][0], r["merged"][-1][0]
            assert abs(mass - (39 / 19 if lost else 1)) < 0.01, (mass, out)
            assert abs(merged - (100 * 20 / 39 if lost else 0)) < 0.5, (merged, out)

        # "count_beyond": nothing is counted near the core line, which leans here by 10 voxels over 100 planes
        sys.path.insert(0, SRC)
        from tl_evidence import beyond_core

        s = np.zeros((4, 14), np.float32)
        s[:, 2:5] = [[0, 50, 69], [0, 50, 71], [100, 50, 79], [100, 50, 81]]
        got = beyond_core(np.ones(4), s, dict(core=[[0, 50, 50], [100, 60, 50]], count_beyond=20))
        assert (np.isnan(got) == [True, False, True, False]).all(), got
    print("test_mass: ok")


if __name__ == "__main__":
    main()
