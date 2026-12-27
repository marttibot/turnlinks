#!/usr/bin/env python3
"""left_out.py on five flat sheets, one of which another unrolling jumps over: the list must hold this sheet and nothing else, and the outline on
the flattened strip must go round it."""

import csv
import json
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import roll  # noqa: E402

TOOL = os.path.join(HERE, "..", "src", "left_out.py")
UM, STEP, PITCH, N = 10.0, 20, 14, 40  # um per voxel, voxels per step of the grid, voxels from sheet to sheet, steps


def surface(folder, x, ids, support=None):
    os.makedirs(folder)
    z, y = np.meshgrid(100 + STEP * np.arange(N), 100 + STEP * np.arange(N), indexing="ij")
    for a, v in zip("xyz", (np.full(z.shape, x), y, z)):
        tifffile.imwrite(f"{folder}/{a}.tif", v.astype(np.float32))
    if support is not None:
        tifffile.imwrite(folder + "/support.tif", support)
    with open(folder + "/meta.json", "w") as f:
        json.dump(dict(voxel_size_um=UM, scale=[1 / STEP, 1 / STEP], normal_outward_sign=1, component_winding_ids=ids, winding=ids[0]), f)


def main():
    seen = np.full((N, N), 2, np.uint8)
    seen[:, :10] = 1  # no sheet was detected there
    with tempfile.TemporaryDirectory() as t:
        for k in range(5):
            surface(f"{t}/ours/w{k:+04d}", 200 + PITCH * k, [k], seen)
        for n, k in enumerate((0, 1, 3, 4)):  # sheet 2 is missing
            surface(f"{t}/theirs/w{n + 10:+04d}", 201 + PITCH * k, [n + 10])
            surface(f"{t}/more/w{n + 20:+04d}", 201 + PITCH * (k if n < 2 else k - 1), [n + 20])  # and here it is there
        surface(f"{t}/strips/w+002_w+002", 200 + PITCH * 2, [2], seen)
        with open(t + "/config.json", "w") as f:
            json.dump(dict(scroll="artificial", ct="scan-10.0um.zarr", surface="surface.zarr", level=0, core=[]), f)
        said = subprocess.run([sys.executable, TOOL, t + "/config.json", t + "/ours", f"theirs={t}/theirs", f"more={t}/more", "--csv", t + "/a.csv",
                               "--json", t + "/a.json", "--strips", t + "/strips", "--outline", t + "/lines.json", "--least", "0.1",
                               "--constraints", t + "/points.json"], capture_output=True, text=True)  # fmt: skip
        assert said.returncode == 0, said.stdout + said.stderr
        with open(t + "/a.csv") as f:
            rows = list(csv.DictReader(f))
        with open(t + "/a.json") as f:
            total = json.load(f)
        with open(t + "/points.json") as f:
            points = [[(q["p"][0], q["wind_a"]) for q in c["points"].values()] for c in json.load(f)["collections"].values()]
        with open(t + "/lines.json") as f:
            lines = json.load(f)["strips"]["w+002_w+002"]
    area = N * (N - 10) * (UM * STEP / 1e4) ** 2
    assert len(rows) == 1 and int(rows[0]["winding"]) == 2, rows
    assert abs(float(rows[0]["cm2"]) - area) < 0.01 and int(rows[0]["x"]) == 200 + 2 * PITCH, rows
    assert (rows[0]["theirs_inside"], rows[0]["theirs_outside"], rows[0]["more_leaves_out_percent"]) == ("11", "12", "0"), rows
    assert abs(total["left_out_by_theirs_cm2"] - area) < 0.1 and total["left_out_by_more_cm2"] == 0, total
    assert len(points) > 1 and all(c == [(200 + k * PITCH, k) for k in (1, 2, 3)] for c in points), points
    inside = abs(sum(cv2.contourArea(np.array(c, np.float32)) for c in lines)) / (N * (N - 10))
    assert len(lines) == 1 and 0.85 < inside < 1.1, (len(lines), inside)
    square = [[0, 0], [3, 0], [3, 2]]  # column, row
    assert roll.lines_on_page([square], (10, 20), 2, False, False) == "M1 1L7 1L7 5Z"
    assert roll.lines_on_page([square], (10, 20), 2, True, True) == "M39 19L33 19L33 15Z"
    print("left_out: ok")


if __name__ == "__main__":
    main()
