#!/usr/bin/env python3
"""Cross-section of a labelled run: a CT plane with every detected sheet in the colour of its turn number.
Part of TurnLinks, MIT licence.

usage: section.py RUN Z OUT.jpg [--level L] [--box y0 y1 x0 x1] [--scale 1] [--numbers 40] [--gradient] [--dim 1]

Z and the box are voxels of the surface level; --level is the pyramid level of the CT that is shown (default: one
coarser than the surface level). Eight colours repeat, so neighbouring turns always differ. With --gradient the colours
run from the core outward, and neighbours differ in brightness. A number is written about every --numbers pixels
(0 = none).
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata as V

LAYER = 24  # voxels per window layer
COLOURS = [(80, 80, 255), (90, 220, 90), (255, 150, 60), (60, 210, 255)]  # blue, green, red
COLOURS += [(255, 90, 220), (230, 230, 80), (150, 120, 255), (120, 255, 200)]


def points_in_plane(run, z):
    """Surface points of a finished run within 1.6 voxels of a plane: positions y, x and turn numbers."""
    with open(run + "/run.json") as f:
        info = json.load(f)
    positions, numbers = [], []
    for c in info["chunks"]:
        first, layers = int(c[1:]), info["chunk_layers"] + 1
        if not first * LAYER - 30 <= z <= (first + layers) * LAYER + 30:
            continue
        if not os.path.getsize(f"{run}/{c}.nd"):  # no sheet in this chunk
            continue
        points = np.memmap(f"{run}/{c}.nd", np.float32, "r").reshape(-1, 8)  # z y x nz ny nx sheetlet coherence
        labels = np.fromfile(f"{run}/{c}.lab", np.int32).reshape(-1, 4)[:, 0]
        for i in range(0, len(points), 4_000_000):
            block = np.array(points[i : i + 4_000_000])
            block = block[np.abs(block[:, 0] - z) < 1.6]
            positions.append(block[:, 1:3])
            numbers.append(labels[block[:, 6].astype(int)])
    if not positions:
        sys.exit("this run has no points in that plane")
    return info, np.concatenate(positions), np.concatenate(numbers)


def gradient(lowest, highest):
    """One colour per number, running from the core outward; even numbers are brighter."""
    k = np.arange(lowest, highest + 1)
    place = np.uint8((k - lowest) / max(1, highest - lowest) * 235 + 12)
    colours = cv2.applyColorMap(place[None], cv2.COLORMAP_TURBO)[0].astype(np.float32)
    return np.where((k % 2 == 0)[:, None], 0.35 * colours + 0.65 * 255, colours * 0.8).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("z", type=float)
    ap.add_argument("out")
    ap.add_argument("--level", type=int)
    ap.add_argument("--box", type=int, nargs=4)
    ap.add_argument("--scale", type=float, default=1, help="enlarge the CT by this factor")
    ap.add_argument("--numbers", type=int, default=40, help="one number per this many pixels")
    ap.add_argument("--width", type=int, default=0, help="shrink the finished picture to this width")
    ap.add_argument("--thick", type=int, default=1, help="size of a point, pixels")
    ap.add_argument("--gradient", action="store_true", help="colours from the core outward instead of eight in turn")
    ap.add_argument("--dim", type=float, default=1, help="brightness of the CT")
    ap.add_argument("--ct", default="", help="Zarr group to use instead of the lossy mirror")
    a = ap.parse_args()
    info, p, number = points_in_plane(a.run, a.z)
    if not len(p):
        sys.exit("this run has no points in that plane")
    around = [int(v) for lo, hi in zip(p.min(0), p.max(0)) for v in (int(lo) - 30, int(hi) + 30)]
    y0, y1, x0, x1 = a.box or around
    own = V.ct_level(info)  # the CT level with the voxels of the surface level
    a.level = own + 1 if a.level is None else a.level
    f = 2.0 ** (own - a.level)  # pixels of the CT level per voxel of the surface level

    ct = V.level(a.ct or V.sources(info)[0], a.level, threads=12)
    z = int(a.z * f)
    plane = ct[z : z + 1, max(0, int(y0 * f)) : int(y1 * f), max(0, int(x0 * f)) : int(x1 * f)][0].astype(np.float32)
    dark, bright = np.percentile(plane[plane > 0], [3, 99.5])
    grey = np.clip((plane - dark) / (bright - dark) * 170 * a.dim, 0, 200).astype(np.uint8)
    grey = cv2.resize(grey, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_CUBIC)
    image = cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)
    h, w = image.shape[:2]

    s = f * a.scale
    q = np.rint(np.c_[(p[:, 1] - max(0, x0)) * s, (p[:, 0] - max(0, y0)) * s]).astype(int)  # x, y in the picture
    inside = (q >= 0).all(1) & (q[:, 0] < w) & (q[:, 1] < h)
    q, number = q[inside], number[inside]
    if a.gradient:
        colour = gradient(number.min(), number.max())[number - number.min()]
    else:
        colour = np.array(COLOURS, np.uint8)[number % len(COLOURS)]
    spread = range(-a.thick // 2 + 1, a.thick // 2 + 1)
    for dy in spread:
        for dx in spread:
            image[np.clip(q[:, 1] + dy, 0, h - 1), np.clip(q[:, 0] + dx, 0, w - 1)] = colour
    if a.numbers:
        used = np.zeros((h // a.numbers + 1, w // a.numbers + 1), bool)
        for i in np.random.default_rng(0).permutation(len(q)):
            x, y = (int(v) for v in q[i])
            if not used[y // a.numbers, x // a.numbers]:
                used[y // a.numbers, x // a.numbers] = True
                at, font = (x + 2, y - 2), cv2.FONT_HERSHEY_SIMPLEX
                cv2.putText(image, str(number[i]), at, font, 0.32, (255, 255, 255), 1, cv2.LINE_AA)
    if a.width and w > a.width:
        image = cv2.resize(image, None, fx=a.width / w, fy=a.width / w, interpolation=cv2.INTER_AREA)
    cv2.imwrite(a.out, image, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(a.out, image.shape, "numbers", number.min(), "to", number.max())


if __name__ == "__main__":
    main()
