"""two_layouts.py on one sheet, half a cylinder with some waves, laid flat twice: once exactly, and once turned, moved and bent by a known amount"""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
UM, STEP, RADIUS = 9.362, 20.0, 1500.0


def sheet(u, v):
    """The place in the scan (x y z) of a place on the paper, both in voxels"""
    return np.stack([4000 + RADIUS * np.cos(u / RADIUS), 4000 + RADIUS * np.sin(u / RADIUS), 1000 + v], -1)


def write(folder, points, there):
    os.makedirs(folder)
    for k, c in enumerate("xyz"):
        tifffile.imwrite(f"{folder}/{c}.tif", np.where(there, points[..., k], -1).astype(np.float32))
    with open(folder + "/meta.json", "w") as f:
        json.dump(dict(scale=[1 / STEP, 1 / STEP]), f)


def main():
    rows, cols = np.mgrid[0:260, 0:230] * STEP
    with tempfile.TemporaryDirectory() as d:
        write(d + "/one/w001", sheet(cols, rows), np.ones(cols.shape, bool))
        for name, bend in (("same", 0), ("bent", 0.4)):  # mm, up and down, a wave of 30 mm along the winding
            turn = np.radians(3)
            u = 60 + cols * np.cos(turn) - rows * np.sin(turn) + 250
            v = cols * np.sin(turn) + rows * np.cos(turn) - 200 + bend * 1000 / UM * np.sin(2 * np.pi * u * UM / 30000)
            write(f"{d}/{name}/w001", sheet(u, v), (u > 0) & (v > 0) & (u < 4500) & (v < 5100))
            out = subprocess.run([sys.executable, HERE + "/../src/eval/two_layouts.py", f"{d}/{name}", d + "/one"], capture_output=True, text=True, check=True).stdout.strip().split("\n")[-1]
            print(name + ":", out)
            across, along = (float(out.split(w)[1].split()[0]) for w in ("across the lines ", "along them "))
            assert along < 0.05 and (across < 0.03 if not bend else 0.2 < across < 0.32), (across, along)  # 0.4 / sqrt(2), less what a turn takes away
    print("two_layouts: ok")


if __name__ == "__main__":
    main()
