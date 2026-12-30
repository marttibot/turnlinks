#!/usr/bin/env python3
"""src/eval/how_far.py on an artificial roll: windings on the detected sheets, 40 um beside them, half-way between two, and where none was detected."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]
import tifxyz

APART, UNIT, UM = 9.0, 8.0, 19.2  # voxels of the run from sheet to sheet; voxels of the scan in one of the run; its size
ABOUT = {"core": [[0, 400, 400], [500, 400, 400]], "chirality": 1, "cut": 0, "ct": "x-2.400um-y.zarr", "surface": "s-L2-x", "level": 1, "z0": 0, "z1": 260, "chunks": ["c00000", "c00004"]}
TOP = 150.0  # above this plane no sheet is detected


def spiral(turn, z, out=0.0):
    a, r = 2 * np.pi * turn, APART * turn + out
    return np.broadcast_arrays(z, 400 + r * np.sin(a), 400 + r * np.cos(a))


def steps(n, apart):
    return n + np.arange(0, 1.0001, 1 / np.ceil(2 * np.pi * APART * n / apart))


def write_run(folder):
    turn = np.concatenate([steps(n, 9.0) for n in range(5, 17)])
    turn, z = (v.ravel() for v in np.meshgrid(turn, np.arange(4.0, TOP, 8.0)))
    s = np.zeros((len(turn), 14), np.float32)
    s[:, 0], s[:, 2:5] = z // 24, np.stack(spiral(turn, z), -1)
    s[:, 6], s[:, 7] = np.sin(2 * np.pi * turn), np.cos(2 * np.pi * turn)
    s[::2, 5:8] *= -1  # the normals point either way
    for chunk, low, high in (("c00000", 0, 4), ("c00004", 4, 99)):
        s[(s[:, 0] >= low) & (s[:, 0] <= high)].tofile(f"{folder}/{chunk}.sl")
    with open(folder + "/run.json", "w") as f:
        json.dump(ABOUT, f)


def windings(folder, out, high):
    for n in range(6, 15):
        z, y, x = spiral(steps(n, 5.0), np.arange(20, high, 10.0)[:, None], out)
        tifxyz.save(f"{folder}/w{n:+04d}", *((v + 0.5) * UNIT - 0.5 for v in (x, y, z)), np.full(x.shape, 2, np.uint8), {2: "detected"}, 5 * UNIT, 2.4, {})


def main():
    failed = []

    def check(what, value, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}: {value}", flush=True)
        failed.extend([] if ok else [what])

    names = {"on": (0, 140), "beside": (40 / UM, 140), "between": (APART / 2, 140), "above": (0, 250)}
    with tempfile.TemporaryDirectory() as tmp:
        write_run(tmp)
        for name, (out, high) in names.items():
            windings(f"{tmp}/{name}", out, high)
        call = [sys.executable, HERE + "/../src/eval/how_far.py", tmp, *(f"{k}={tmp}/{k}" for k in names), "--share", "0.5", "--threads", "2", "--json", tmp + "/far.json"]
        done = subprocess.run(call, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        if done.returncode:
            sys.exit(done.stdout)
        with open(tmp + "/far.json") as f:
            got = json.load(f)["unrollings"]
    on, beside, between, above = (got[k] for k in names)
    check("on the detected sheets, um", round(on["median_um"], 1), on["median_um"] < 3 and on["within"] > 0.99 and on["none_near"] < 0.01)
    check("40 um beside them", round(beside["median_um"], 1), abs(beside["median_um"] - 40) < 3 and beside["within"] > 0.99)
    check("half-way between two, 86 um from both", round(between["median_um"], 1), abs(between["median_um"] - 86.4) < 3 and between["within"] < 0.01)
    check("none near above the last detected sheet", round(above["none_near"], 3), abs(above["none_near"] - (240 - TOP - 14) / 230) < 0.06)
    chance = 2 * 63 / (APART * UM)  # a surface that runs as the sheets do, 173 um apart, comes within 63 um of one on this share of its way
    check("by chance", round(on["within_by_chance"], 3), abs(on["within_by_chance"] - chance) < 0.12)
    sys.exit(f"{len(failed)} failed" if failed else 0)


if __name__ == "__main__":
    main()
