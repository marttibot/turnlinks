#!/usr/bin/env python3
"""A traced fibre where the scan does not show its own sheet, but the next one, pressed against it: the points for the surfaces must
stay on the line of the fibre and not move onto the neighbour, and the closed turn must run along the fibre there."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("SRC") or os.path.join(HERE, "..", "src")
sys.path[:0] = [SRC, HERE]
import tl_marks as M  # noqa: E402
import test_surfaces as S  # noqa: E402

TURN, PART, LOW, HIGH = 6, (0.52, 0.72), 60, 150  # the sheet that is not detected, and where


def pressed(folder):
    """The roll of test_surfaces.py: turn 6 is not detected in a part of the scroll, and turn 7 lies 3 voxels from it there instead of 8"""
    p = np.fromfile(folder + "/c00000.nd", np.float32).reshape(-1, 8)
    turn, part = S.turn_of(p[:, :3].astype(float), 1)
    k = np.round(turn - part)
    side = np.minimum((part - PART[0]) / 0.02, (PART[1] - part) / 0.02).clip(0, 1) * np.minimum((p[:, 0] - LOW) / 10, (HIGH - p[:, 0]) / 10).clip(0, 1)
    gone = (k == TURN) & (side > 0)
    out = np.c_[np.zeros(len(p)), p[:, 1] - S.MIDDLE, p[:, 2] - S.MIDDLE]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    for more, way in ((1, 5.0), (2, 3.5), (3, 2.0)):
        q = k == TURN + more
        p[q, :3] -= (way * side[q])[:, None] * out[q]
    p[~gone].astype(np.float32).tofile(folder + "/c00000.nd")


def pieces_of(folder):
    """The pieces of sheet of this run, as tl_marks.Pieces has them"""
    p = np.fromfile(folder + "/c00000.nd", np.float32).reshape(-1, 8)
    label = np.fromfile(folder + "/c00000.lab", np.int32).reshape(-1, 4)
    piece = p[:, 6].astype(int)
    some = np.unique(piece)
    count = np.bincount(piece, minlength=len(label))[some][:, None]
    mean = lambda v: np.stack([np.bincount(piece, v[:, i], len(label))[some] for i in range(3)], 1) / count
    P = M.Pieces.__new__(M.Pieces)
    P.about = {}
    P.core, P.sense, P.cut = np.array([[0, S.MIDDLE, S.MIDDLE], [S.HEIGHT, S.MIDDLE, S.MIDDLE]], float), 1, S.CUT / 360
    P.place, normal, P.number = mean(p[:, :3]), mean(p[:, 3:6]) * label[some, 1:2], label[some, 0]
    P.normal = normal / np.linalg.norm(normal, axis=1, keepdims=True)
    P.angle = P.turn(P.place)
    P.by_z = np.argsort(P.place[:, 0], kind="stable")
    P.z = P.place[P.by_z, 0]
    return P


def on_turn(way, height=2.5):
    """Points on turn 6, so many voxels outside of the sheet, and the direction outward"""
    p = S.sheet(TURN + way, np.full(len(way), 105.0), 1)
    n = np.cross(S.sheet(TURN + way + 1e-4, np.full(len(way), 105.0), 1) - p, [1.0, 0, 0])
    n *= np.sign((n * (p - [0, S.MIDDLE, S.MIDDLE])).sum(1))[:, None] / np.linalg.norm(n, axis=1, keepdims=True)
    return p + height * n, n


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as t:
        S.make_run(t, 1, np.random.default_rng(3))
        pressed(t)
        P = pieces_of(t)
        way = np.arange(0.40, 0.84, 16 / (2 * np.pi * 95))  # a fibre round the scroll, half of it where its sheet is not detected; a point every 16 voxels
        line, n = on_turn(way)
        number = np.full(len(line), TURN)
        off = lambda p: np.abs(S.turn_of(p.astype(float), 1)[0] - S.turn_of(p.astype(float), 1)[1] - TURN) * S.PITCH
        moved = P.onto(line, 1.0)
        there = M.on_own_sheet(P, line, n, number, np.ones(len(line)), np.full(len(line), 1.0))
        inside = (way > PART[0] + 0.03) & (way < PART[1] - 0.03)
        check(f"the points keep to the fibre ({off(there)[inside].max():.1f} voxels off at most; moved onto the next piece {off(moved)[inside].max():.1f})", off(there).max() < 1.5 and off(moved)[inside].max() > 1.5)
        rows = np.c_[there, n, number, np.ones(len(line))].astype(np.float32)
        strip = M.ribbon(P, rows)
        check(f"a strip with {len(strip) / len(rows):.0f} points for one, all with this number and on this sheet", len(strip) > 10 * len(rows) and (strip[:, 6] == TURN).all() and off(strip[:, :3]).max() < 2)
        ends, out = on_turn(np.array([1.0, 1.05]), 0)
        q = M.ribbon(P, np.c_[ends, out, np.round(np.subtract(*S.turn_of(ends, 1))), [1, 1]].astype(np.float32))
        check("the number goes on by one at the cut", np.array_equal(q[:, 6], np.round(np.subtract(*S.turn_of(q[:, :3].astype(float), 1)))) and set(q[:, 6]) == {TURN, TURN + 1})

        def closed(marks):
            if marks is not None:
                np.save(t + "/marks_points.npy", marks[np.argsort(marks[:, 0], kind="stable")])
            said = subprocess.run([sys.executable, SRC + "/tl_surfaces.py", t, t + "/surfaces", "--threads", "2", "--strip", "0"], capture_output=True, text=True)
            assert said.returncode == 0, said.stdout + said.stderr
            grid, support, _ = S.load(f"{t}/surfaces/windings/w{TURN:+04d}")
            turn, part = S.turn_of(grid, 1)
            some = (np.abs(grid[..., 0] - 105) < 6) & (part > PART[0] + 0.03) & (part < PART[1] - 0.03)
            return np.abs(turn - part - TURN)[some] * S.PITCH, support[some]

        before, _ = closed(None)
        after, support = closed(strip)
        check(f"the closed turn runs along the fibre: {np.median(after):.1f} voxels off, at most {after.max():.1f} (without the fibre {np.median(before):.1f})", after.max() < 1.6 and np.median(before) > 1.5)
        check("and rests on it", (support == 2).mean() > 0.9)
        with open(t + "/surfaces/surfaces.json") as f:
            check("all turns are there", json.load(f)["turns"] == S.TURNS)
    print("strip:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
