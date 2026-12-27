#!/usr/bin/env python3
"""PHerc0332: the two line measures of the Vesuvius Challenge team, with the same rule for the numbers and for the surfaces.

    python3 lines0332.py RUN_OR_SURFACES [...] [--json FILE]

RUN: folder of a finished numbering; every numbered point counts. SURFACES: a folder with windings/; every cell of the grid
is sampled at 4 x 4 places, about as dense as the points. The 51 lines were traced by hand by the team (eval_0332.py fetches
them). For every point of a line the turn is read off between the sheet below and the sheet above it, the passes of the line
over the numbering cut are taken away, and the points within 0.25 and 0.5 of the median of the line are counted. So a
constant error of a whole line stays invisible. A jump is a step of more than half a turn from one point to the next.
With several inputs, the difference to the first one is given with a 95 % interval over the lines.
"""

import argparse
import glob
import json
import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import eval_0332
import tifxyz
import tl_surfaces

REACH, BESIDE, APART = 11, 4.5, 6.4  # voxels: how far sheets are looked for, how far beside the point, from sheet to sheet


def near(lines):
    """Function that says which points lie within about 12 voxels of a line"""
    p = np.concatenate(lines)
    low = p.min(0) - 20
    n = np.ceil((p.max(0) + 20 - low) / 4).astype(int) + 1
    there = np.zeros(n, bool)
    there[tuple(((p - low) / 4).astype(int).T)] = True
    there = ndi.binary_dilation(there, np.ones((3, 3, 3), bool), iterations=3)

    def ask(p):
        i = np.floor((np.nan_to_num(p, nan=-1e6) - low) / 4).astype(np.int64)
        ok = ((i >= 0) & (i < n)).all(-1)
        i[~ok] = 0
        return ok & there[tuple(np.moveaxis(i, -1, 0))]

    return ask


class Cut:
    """The half-plane where the numbers step"""

    def __init__(self, z, x, y, angle, sense):
        self.z, self.x, self.y, self.cos, self.sin, self.sense = z, x, y, np.cos(angle), np.sin(angle), sense

    def passes(self, a, b):
        """By how much the number changes on the way from a to b"""

        def turned(p):
            x, y = p[:, 2] - np.interp(p[:, 0], self.z, self.x), p[:, 1] - np.interp(p[:, 0], self.z, self.y)
            return self.cos * x + self.sin * y, self.cos * y - self.sin * x

        (ua, va), (ub, vb) = turned(a), turned(b)
        other = (va >= 0) != (vb >= 0)
        t = np.where(other, -va / np.where(vb == va, 1, vb - va), 0)
        return np.where(other & (ua + t * (ub - ua) > 0), np.where(vb >= 0, self.sense, -self.sense), 0)


def of_run(folder, close):
    """Points near the lines, outward normals and numbers"""
    roll = tl_surfaces.Roll(folder)
    points, out = tl_surfaces.Points(folder, roll), []
    for i in range(len(roll.chunks)):
        p, normal, number, _ = points.load(i)
        use = close(p)
        out.append((p[use], normal[use], number[use]))
    return [np.concatenate(v).astype(float) for v in zip(*out)], Cut(roll.z, roll.axis[:, 1], roll.axis[:, 0], roll.cut, roll.sense)


def of_surfaces(folder, close, steps=4):
    out = []
    for f in sorted(glob.glob(folder + "/windings/w*")):
        grid, _, meta = tifxyz.load(f)
        ratio = meta["label_voxel_in_level0_voxels"]
        grid = (grid - (ratio - 1) / 2) / ratio
        corners = grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]
        r, c = np.nonzero(close(corners[0]) & np.isfinite(sum(corners)[..., 0]))
        p, q, s, t = (v[r, c] for v in corners)
        for i in (np.arange(steps) + 0.5) / steps:
            for j in (np.arange(steps) + 0.5) / steps:
                across, down = (1 - i) * (q - p) + i * (t - s), (1 - j) * (s - p) + j * (t - q)
                normal = np.cross(across[:, ::-1], down[:, ::-1])[:, ::-1] * meta["normal_outward_sign"]
                normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
                out.append(((1 - i) * ((1 - j) * p + j * q) + i * ((1 - j) * s + j * t), normal, np.full(len(p), float(meta["winding"]))))
    n = meta["numbering"]
    z, x, y = ((np.array(n["core_end"]) - (ratio - 1) / 2) / ratio).T
    return [np.concatenate(v) for v in zip(*out)], Cut(z, x, y, np.radians(n["cut_deg"]), n["chirality"])


def read_off(line, tree, sheets, cut, most):
    """The turn at every point of the line, between the sheets below and above, without the passes over the cut"""
    p, normal, number = sheets
    far, i = tree.query(line, k=most, distance_upper_bound=REACH)
    ok = np.isfinite(far)
    i = np.where(ok, i, 0)
    d = line[:, None] - p[i]
    height = (d * normal[i]).sum(-1)  # of the point of the line over the sheet
    ok &= (d**2).sum(-1) - height**2 < BESIDE**2
    here = number[i] + cut.passes(p[i.ravel()], np.repeat(line, i.shape[1], 0)).reshape(i.shape)
    turn = np.full(len(line), np.nan)
    for j in np.flatnonzero(ok.any(1)):
        turns = np.unique(here[j, ok[j]])
        h = np.array([np.median(height[j, ok[j]][here[j, ok[j]] == k]) for k in turns])
        if (h >= 0).any() and (h < 0).any():
            a, b = np.argmin(np.where(h >= 0, h, np.inf)), np.argmax(np.where(h < 0, h, -np.inf))
            rising = turns[a] + h[a] / (h[a] - h[b]) * (turns[b] - turns[a])
            turn[j] = rising if turns[b] > turns[a] else turns[a] if h[a] < -h[b] else turns[b]
        else:
            a = np.argmin(np.abs(h))
            if abs(h[a]) < APART:
                turn[j] = turns[a] + h[a] / APART
    return turn - np.r_[0, np.cumsum(cut.passes(line[:-1], line[1:]))]


def score(folder, lines, close):
    sheets, cut = of_surfaces(folder, close) if os.path.isdir(folder + "/windings") else of_run(folder, close)
    tree = cKDTree(sheets[0])
    most = max(map(len, tree.query_ball_point(np.concatenate(lines)[::97], REACH)))  # points within reach of a place
    out = []
    for line in lines:
        turn = read_off(line, tree, sheets, cut, min(len(sheets[0]), int(1.3 * most) + 20))
        there = turn[np.isfinite(turn)]
        off = np.abs(there - np.median(there)) if len(there) else there
        out.append([(off < 0.25).sum(), (off < 0.5).sum(), len(there), (np.abs(np.diff(there)) > 0.5).sum(), len(line)])
    return np.array(out, float)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="+")
    ap.add_argument("--json")
    a = ap.parse_args()
    lines = [p / 8 for p in eval_0332.lines().values()]  # 8 voxels of the scan are one of ours
    close, first, report = near(lines), None, {}
    for name in a.input:
        n = score(name, lines, close)
        quarter, half, covered, jumps, points = n.sum(0)
        r = dict(within_quarter=quarter / points, within_half=half / points, covered=covered / points, jumps_per_1000=1000 * jumps / covered)
        report[name] = {k: round(float(v), 5) for k, v in r.items()}
        print(
            f"{name}: {100 * quarter / points:.1f} % of {points:.0f} points within a quarter of a turn, {100 * half / points:.1f} % within half "
            f"({100 * covered / points:.1f} % have a turn), {1000 * jumps / covered:.1f} jumps in 1000 points"
        )
        share = 100 * n[:, :2] / n[:, 4:]
        if first is not None:
            more = share - first
            pick = np.random.default_rng(0).integers(len(more), size=(4000, len(more)))
            low, high = np.percentile(more[pick].mean(1), [2.5, 97.5], 0)
            print("  more than the first one, mean of the lines: " + ", ".join(f"{m:+.1f} ({x:+.1f} to {y:+.1f})" for m, x, y in zip(more.mean(0), low, high)))
        first = share if first is None else first
    if a.json:
        with open(a.json, "w") as f:
            json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
