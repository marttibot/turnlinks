#!/usr/bin/env python3
"""src/eval/handmade.py on an artificial roll: right numbers, a lost turn, and a turn that begins at another angle."""

import os
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "eval"))
import handmade as H

CORE = np.array([[-100.0, 400.0, 420.0], [400.0, 400.0, 420.0]])  # z, x, y
PITCH, FIRST, TURNS, HEIGHT = 6.0, 60.0, 14, 120


def place(turn, z):
    """Point of the spiral after `turn` revolutions outward, counted from +x, and its outward normal."""
    a, r = 2 * np.pi * turn, FIRST + PITCH * turn
    n = np.stack([np.zeros_like(a), np.sin(a), np.cos(a)], -1)
    return np.stack([z, 420 + r * np.sin(a), 400 + r * np.cos(a)], -1), n


def write(folder, number, begin=0.0, guess=(), long=1.0):
    """One tifxyz per turn; `begin`: where the turns begin, in turns from +x; `guess`: turns without a detected sheet; `long`: how far
    each of them runs."""
    for w in range(TURNS):
        t, z = np.meshgrid(w + begin + np.linspace(0, long, 160), np.arange(-20.0, HEIGHT + 21, 10))
        p, _ = place(t, z + 100)
        name = f"{folder}/w{number(w):+04d}"
        while os.path.exists(name):
            name += "b"  # two sheets with one number: both are written
        os.makedirs(name)
        for k, c in enumerate("zyx"):
            tifffile.imwrite(f"{name}/{c}.tif", (p[..., k] * 8 + 3.5).astype(np.float32))
        for channel, value in ("support", (2, 1)), ("trust", (99, 50)):
            tifffile.imwrite(f"{name}/{channel}.tif", np.full(t.shape, value[w in guess], np.uint8))


class Both(H.Surfaces):
    """Reads two folders with one number."""

    def __init__(self, folder, cut):
        self.cut, names = cut, sorted(os.listdir(folder))
        self.files = {f"{folder}/{n}": int(n.rstrip("b")[1:]) for n in names}


def marks():
    lines = []
    for angle in (0.13, 0.4, 0.62, 0.93):
        w = np.arange(1, TURNS - 1)
        p, _ = place(w + angle, np.full(len(w), 150.0))
        lines.append((f"line {angle}", p, w.astype(float)))
    points, normals, patch, row, column = [], [], [], [], []
    k = 0
    for w in range(1, TURNS - 2):
        for start in (0.05, 0.55, 0.8):  # the last one runs across the angle where the turns begin
            t, z = np.meshgrid(w + start + np.arange(0, 0.42, 0.004), np.arange(105.0, 200, 4))
            r, c = np.indices(t.shape)
            p, n = place(t.ravel(), z.ravel())
            points.append(p), normals.append(n), row.append(r.ravel()), column.append(c.ravel())
            patch.append(np.full(t.size, k))
            k += 1
    return lines, [np.concatenate(v) for v in (points, normals, patch, row, column)]


def score(source, lines, patches):
    points, normals, patch, row, column = patches
    part, angle = H.follow(patch, row, column, H.turns_round(CORE, points), 6)
    _, part = np.unique(part, return_inverse=True)
    number, _ = source.at(points)
    support = source.support
    ends = H.next_sheet(CORE, points, normals, patch)
    cm2 = np.full(len(points), 1e-3)
    a = H.test_lines(lines, CORE, 1, source.cut, source.at(np.concatenate([p for _, p, _ in lines]))[0], support=source.support)
    b = H.test_patches(part, cm2, np.zeros(len(points), bool), H.sheet_number(number, angle, source.cut, 1), support)
    return a, b, H.test_pairs(*ends, number)


def main():
    lines, patches = marks()
    with tempfile.TemporaryDirectory() as tmp:
        for name, number, begin in (("right", lambda w: w - 4, 0.0), ("begins elsewhere", lambda w: w + 3, 0.5)):
            os.makedirs(f"{tmp}/{name}")
            write(f"{tmp}/{name}", number, begin)
            a, b, c = score(Both(f"{tmp}/{name}", 360 * begin), lines, patches)
            assert a["with_number"] == a["points"] and a["right"] == 1 and a["long_right"] == a["long_lines"] == 4, a
            assert b["with_number"] > 0.999 and b["small"]["on_one_turn"] > 0.99, b  # a few points at the very seam
            assert c["one"] > 0.999 and c["pairs"] > 1000, c
        os.makedirs(f"{tmp}/runs on")  # somebody else's: each turn runs on past the place where the next one begins
        write(f"{tmp}/runs on", lambda w: w + 2, 0.35 - 1, long=1.085)
        config = dict(core=CORE.tolist(), chirality=1, ct="x-2.400um-y.zarr")
        a, b, c = score(H.open_result(f"other={tmp}/runs on:0", config)[1], lines, patches)
        assert a["with_number"] == a["points"] and a["right"] == 1 and b["small"]["on_one_turn"] > 0.99 and c["one"] > 0.999, (a, b, c)
        a, _, _ = score(H.open_result(f"other={tmp}/runs on:126")[1], lines, patches)
        assert a["right"] < 1, a  # by the numbers of the folders alone two sheets have one number there
        os.makedirs(f"{tmp}/lost")
        write(f"{tmp}/lost", lambda w: w - (w > 6), guess=(6,))  # the turns 6 and 7 have the same number, 6 is only a guess
        a, b, c = score(Both(f"{tmp}/lost", 0.0), lines, patches)
        assert abs(a["same"] - 1 / 11) < 1e-9 and a["long_right"] == 0 and a["long_one_off"] == 4, a
        assert 0.05 < c["same"] < 0.15 and c["one"] + c["same"] > 0.999, c
        assert b["small"]["on_one_turn"] > 0.95, b  # patches lie on one sheet; only those across the seam change
        assert a["right_by_support"] == {"1": [8, 0.5], "2": [36, 1.0], "1-59": [8, 0.5], "90-100": [36, 1.0]}, a["right_by_support"]  # two steps of every line touch turn 6
        assert set(b["by_support"]) == {"1", "2", "1-59", "90-100"} and b["by_support"]["2"][1] > 0.99, b["by_support"]
    print(f"test_handmade: ok ({c['pairs']} pairs of sheets that touch)")


if __name__ == "__main__":
    main()
