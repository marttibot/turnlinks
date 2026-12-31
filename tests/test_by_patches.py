#!/usr/bin/env python3
"""src/eval/by_patches.py on a made-up roll: patches of single sheets that touch each other, and three unrollings. One follows every sheet.
One slips to the next sheet at half of the way round. One has a single surface between two sheets, and counts a winding that is not there."""

import json
import os
import sys
import tempfile
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "src", "eval")]
import by_patches  # noqa: E402
import tifxyz  # noqa: E402
import windings  # noqa: E402

APART, UNIT, FIRST, LAST = 6.0, 8.0, 60, 75  # voxels of the run from sheet to sheet (115 um); voxels of the scan in one of the run; sheets
ABOUT = dict(core=[[0, 500, 500], [300, 500, 500]], chirality=1, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=20, z1=220)


def sheet(folder, turns, further=0.0):
    """A surface at these turns from the core, or further out by a part of the way to the next sheet, 3 mm high"""
    x, y = (500 + APART * (turns + further) * f(2 * np.pi * turns) for f in (np.cos, np.sin))
    x, y, z = np.broadcast_arrays(x, y, np.arange(40, 200, 10.0)[:, None])
    tifxyz.save(folder, *((v + 0.5) * UNIT - 0.5 for v in (x, y, z)), np.full(x.shape, 2, np.uint8), {2: "detected"}, 10 * UNIT, 2.4, {})


def main():
    way = np.linspace(0, 1, 260)
    with tempfile.TemporaryDirectory() as t:
        for n in range(FIRST, LAST):
            sheet(f"{t}/right/w{n:+04d}", n + way)
            sheet(f"{t}/slips/w{n:+04d}", n + way + (way >= 0.5))
            if n != 67:  # sheets 66 and 67 share the surface between them; from sheet 70 on every number is one too high
                sheet(f"{t}/odd/w{n - (n > 67) + (n >= 70):+04d}", n + way, 0.5 * (n == 66))
        for n in range(62, 72):  # each sheet in three patches, 0.3 turns long: the second one lies across the slip
            for k, begin in enumerate((0.01, 0.35, 0.69)):
                sheet(f"{t}/patches/p{n}_{k}", n + np.linspace(begin, begin + 0.3, 80))
        with zipfile.ZipFile(t + "/patches.zip", "w") as box:
            for folder, _, files in os.walk(t + "/patches"):
                for f in files:
                    box.write(f"{folder}/{f}", os.path.relpath(f"{folder}/{f}", t))
        with open(t + "/run.json", "w") as f:
            json.dump(ABOUT, f)
        sheet(f"{t}/far/w+005", 5 + way)
        got, two = windings.turns_at(windings.Windings(t + "/far", ABOUT), np.array([[100.0, 500 + APART * 65, 500]]), 3.0)
        assert np.isnan(got).all() and not two.any(), "an unrolling that has nothing near a place has no winding there"
        said = []
        three = [f"{k}={t}/{k}" for k in ("odd", "slips", "right")]
        for what in (["patches.zip", *three, "--chance", "--interval"], ["patches", *three, "--chance", "--interval"], ["patches", three[2], "--within", "130"]):
            sys.argv = ["by_patches.py", t, f"{t}/{what[0]}", *what[1:], "--json", t + "/out.json"]
            by_patches.main()
            with open(t + "/out.json") as f:
                said.append(json.load(f))
    out, folder, wide = said
    assert out == folder, "an archive and a folder must say the same"
    assert wide["unrollings"]["right"]["second_winding_within"] > 0.9 and wide["unrollings"]["right"]["one_winding"][0] > 0.999, wide
    right, slips, odd = (out["unrollings"][k] for k in ("right", "slips", "odd"))
    assert out["patches"] == 30 and out["all_have_a_surface"] > 0.98, out
    assert right["second_winding_within"] == 0 and right["one_winding"][0] > 0.999 and right["touching"]["one_apart"] > 0.999 and right["far"]["same"] > 0.999, right
    assert right["chance"] < 0.95 and slips["touching"]["one_apart"] > 0.97, (right, slips)
    assert abs(slips["one_winding"][0] - 5 / 6) < 0.02 and slips["one_winding"][1] < 5 / 6 < slips["one_winding"][2] and slips["far"]["same"] < 0.9, slips
    assert slips["more_than_right"][2] < 0 and abs(odd["one_winding"][0] - 1) < 0.001, (slips, odd)
    assert abs(odd["touching"]["same"] - 1 / 9) < 0.03 and abs(odd["touching"]["more"] - 1 / 9) < 0.03, odd
    print("patches of single sheets: ok")


if __name__ == "__main__":
    main()
