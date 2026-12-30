#!/usr/bin/env python3
"""src/eval/torn_patches.py on a made-up roll: two of 22 patches change the sheet themselves. One unrolling follows every sheet, another counts from
elsewhere, a third slips to the next sheet at half of the way round. Only the two patches may be named, and the place where they do it."""

import csv
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), HERE]
from test_by_patches import ABOUT, APART, FIRST, LAST, UNIT, sheet  # noqa: E402


def main():
    way = np.linspace(0, 1, 260)
    with tempfile.TemporaryDirectory() as t:
        for n in range(FIRST, LAST):
            sheet(f"{t}/right/w{n:+04d}", n + way)
            sheet(f"{t}/elsewhere/w{n - 50:+04d}", n + way)
            sheet(f"{t}/slips/w{n:+04d}", n + way + (way >= 0.5))
        for n in range(62, 72):  # two patches a sheet, the second one across the slip
            for k, begin in enumerate((0.01, 0.35)):
                sheet(f"{t}/patches/p{n}_{k}", n + np.linspace(begin, begin + 0.3, 80))
        torn = np.linspace(0.69, 0.99, 80)
        sheet(t + "/patches/torn_out", 64 + torn + (torn > 0.9))  # a third of it is on the next sheet
        sheet(t + "/patches/torn_in", 69 + torn - (torn < 0.79))
        with open(t + "/run.json", "w") as f:
            json.dump(ABOUT, f)
        for others, extra in (("elsewhere",), 0), (("elsewhere", "slips"), 0), (("slips",), 0):
            print(subprocess.run([sys.executable, HERE + "/../src/eval/torn_patches.py", t, t + "/patches", f"right={t}/right", *(f"{k}={t}/{k}" for k in others), "--csv", t + "/out.csv"], capture_output=True, text=True, check=True).stdout.strip().split("\n")[-1])
            with open(t + "/out.csv") as f:
                out = {q["patch"]: q for q in csv.DictReader(f)}
            assert set(out) == {"torn_out", "torn_in"}, out
            for name, by, at, radius, part in ("torn_out", 1, 0.9, 65.4, 0.3), ("torn_in", -1, 0.79, 69.29, 1 / 3):
                q = out[name]
                x, y = ((float(q[k]) + 0.5) / UNIT - 0.5 - 500 for k in "xy")
                assert int(q["windings"]) == by and abs((np.arctan2(y, x) / (2 * np.pi)) % 1 - at) < 0.01, q
                assert abs(np.hypot(x, y) / APART - radius) < 0.6 and abs(float(q["cm2_on_the_other_winding"]) / float(q["cm2"]) - part) < 0.05, q
    print("torn patches: ok")


if __name__ == "__main__":
    main()
