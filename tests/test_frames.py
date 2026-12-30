#!/usr/bin/env python3
"""src/eval/frames.py on a made-up scroll that leans and has waves, drawn twice: the second time shifted and a little longer, with other holes, and with
one sheet too many in between"""

import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
SHIFT, MORE = np.array([1.2, -0.7, 2.5]), np.array([0.6, 0.0, -1.0])


def main():
    rng, turn, z = np.random.default_rng(0), np.linspace(0, 1, 180), np.arange(200, 4200, 20.0)[:, None]
    with tempfile.TemporaryDirectory() as t:
        for name in ("first", "second"):
            for k in range(12):
                n = k + turn + (0.45 if name == "second" and k == 7 else 0)
                r = (300 + 17 * n) * (1 + 0.12 * np.sin(z / 300 + 4 * turn) + z / 20000)
                p = np.stack([1500 + r * np.cos(2 * np.pi * turn), 1500 + r * np.sin(2 * np.pi * turn), np.broadcast_to(z, r.shape)], -1)
                if name == "second":
                    p = p + SHIFT + MORE * (p[..., 2:] - 2190) / 1990 + rng.normal(0, 0.5, p.shape)
                p[rng.random(p.shape[:2]) < 0.1] = -1
                os.makedirs(f"{t}/{name}/w{k:03d}")
                for i, c in enumerate("xyz"):
                    tifffile.imwrite(f"{t}/{name}/w{k:03d}/{c}.tif", p[..., i].astype(np.float32))
        said = subprocess.run([sys.executable, HERE + "/../src/eval/frames.py", t + "/first", t + "/second"], capture_output=True, text=True, check=True).stdout
        print(said.strip())
        words = said.split("voxels: ")[1].split(",")
        for got, want in zip(words, (SHIFT, SHIFT - MORE, SHIFT + MORE)):
            assert np.abs(np.array([float(v) for v in got.split()[:3] if v[0] in "+-"] or [float(v) for v in got.split() if v[0] in "+-"][:3]) - want).max() < 0.35, (got, want)
        assert float(said.split("then ")[1].split()[0]) > 85, said
    print("frames: ok")


if __name__ == "__main__":
    main()
