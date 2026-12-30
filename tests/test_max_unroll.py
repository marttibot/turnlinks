"""max_unroll.py on a scroll of six turns that is laid flat as one strip and cut into pieces, as max-unroll publishes it: are its turns single windings,
from the core outward, and are its patches pieces of what was followed, without what was only bridged?"""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
UM, STEP, SHARED = 9.362, 8, 133
TURNS, INNER, PITCH, ROWS = 6, 260.0, 60.0, 240  # voxels; the strip is 240 * 8 of them high


def axis(z):
    return 900 + 0.05 * z, 1100 - 0.03 * z


def main():
    for way in (1, -1):
        turn = np.arange(0, TURNS, 0.0005)  # from the outer end inwards
        length = np.cumsum(2 * np.pi * (INNER + PITCH * (TURNS - turn)) * 0.0005)
        turn = np.interp(np.arange(0, length[-1], STEP), length, turn)
        z = 500.0 + STEP * np.arange(ROWS)
        lean = 0.1 * np.sin(z / 400)  # the outer end is not cut along one plane
        t = turn[None] + lean[:, None]
        r = INNER + PITCH * (TURNS - t)
        x, y = axis(z[:, None])
        points = np.stack([x + r * np.cos(2 * np.pi * way * t), y + r * np.sin(2 * np.pi * way * t), np.broadcast_to(z[:, None], t.shape)], -1)
        grade = np.full(t.shape, 3, np.uint8)
        grade[:, 300:420] = 1  # bridged
        points[60:90, 700:760] = -1  # a hole
        with tempfile.TemporaryDirectory() as d:
            begin, n = 0, 0
            while begin < t.shape[1] - SHARED:
                piece = slice(begin, begin + 500 + SHARED)
                os.makedirs(f"{d}/strips/strip-{n:03d}")
                for k, c in enumerate("xyz"):
                    tifffile.imwrite(f"{d}/strips/strip-{n:03d}/{c}.tif", points[:, piece, k].astype(np.float32))
                Image.fromarray(grade[:, piece]).save(f"{d}/strips/strip-{n:03d}/grade.png")
                begin, n = begin + 500, n + 1
            subprocess.run(["cp", "-r", f"{d}/strips/strip-000", f"{d}/strips/strip-{n:03d}"], check=True)
            for c in "xyz":  # and one in which nothing is
                tifffile.imwrite(f"{d}/strips/strip-{n:03d}/{c}.tif", np.full((ROWS, 500 + SHARED), -1, np.float32))
            with open(d + "/one.json", "w") as f:
                json.dump(dict(scroll="T", surface="1-L0-1.zarr", ct="20250821151648-9.362um.zarr", level=0, core=[[q, *axis(q)] for q in (0.0, 1500.0, 3000.0)]), f)
            print(subprocess.run([sys.executable, HERE + "/../src/eval/max_unroll.py", d + "/one.json", d + "/strips", d + "/out"], capture_output=True, text=True, check=True, cwd=d).stdout.strip().split("\n")[-1])
            last = 0
            names = sorted(os.listdir(d + "/out/windings"))
            numbers = [int(q[1:]) for q in names]
            assert TURNS <= len(names) <= TURNS + 1 and numbers == list(range(numbers[0], numbers[0] + len(names))), names
            area = 0
            for name in names:
                p = np.stack([tifffile.imread(f"{d}/out/windings/{name}/{c}.tif") for c in "xyz"], -1).astype(float)
                there = p[..., 2] > 0
                ax, ay = axis(p[..., 2])
                radius = np.hypot(p[..., 0] - ax, p[..., 1] - ay)[there]
                assert np.ptp(radius) < PITCH + 1 and radius.min() > last - 1.5, (name, radius.min(), radius.max(), last)  # one turn, just outside the one before
                last, area = radius.max(), area + there.sum()
            whole = ((points[..., 2] > 0) & (grade > 1))[::3, ::3].sum()
            assert abs(area / whole - 1) < 0.03, (area, whole)
            there = 0
            for name in os.listdir(d + "/out/patches"):
                p = np.stack([tifffile.imread(f"{d}/out/patches/{name}/{c}.tif") for c in "xyz"], -1).astype(float)
                ok = p[..., 2] > 0
                at = np.linalg.norm(p[ok][:, None] - points[::3, ::3][grade[::3, ::3] == 1][None, ::7], axis=-1).min() if ok.any() else 9
                assert at > 1, (name, at)  # nothing of what was only bridged
                there += ok.sum()
            assert 0.9 < there / whole < 1.03, (there, whole)
    print("max_unroll: ok")


if __name__ == "__main__":
    main()
