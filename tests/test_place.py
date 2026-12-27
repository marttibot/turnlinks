#!/usr/bin/env python3
"""tl_place.py: a scan in which the same sheets are a quarter brighter at the lower end than in the middle, and darker at the upper end.
One mass for all miscounts there; the mass by place must give the same count everywhere."""

import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import tl_place  # noqa: E402

FACTOR = 1.12


def main():
    rng, chunks = np.random.default_rng(0), [f"c{8 * k:05d}" for k in range(12)]
    bright = lambda z: 1.25 - 0.4 * z / (12 * 8 * 24)  # of a sheet, by height
    with tempfile.TemporaryDirectory() as run:
        truth = {}
        for k, c in enumerate(chunks):
            layer, row, column = (v.ravel() for v in np.meshgrid(8 * k + np.arange(8), range(12), range(12), indexing="ij"))
            step = np.where(rng.random((len(layer), 5)) < 0.7, 1, 2)  # sheets from one piece to the next: 1 touches, 2 with one hidden between
            height = np.cumsum(np.c_[np.zeros(len(layer)), step * rng.uniform(5.2, 6.8, step.shape)], 1)
            s = np.zeros((len(layer), 6, 14), np.float32)
            s[..., 0], s[..., 1] = layer[:, None], (4096 * row + column)[:, None]
            s[..., 2], s[..., 3], s[..., 4] = layer[:, None] * 24 + 12, row[:, None] * 28, column[:, None] * 28 + height
            s[..., 7], s[..., 8], s[..., 9], s[..., 10] = 1, height, 0.9, 100
            mass = np.full((len(layer), 6), -1, np.float32)
            mass[:, :5] = step * bright(s[:, :5, 2]) * rng.normal(1, 0.15, step.shape)
            s.reshape(-1, 14).tofile(f"{run}/{c}.sl")
            mass.ravel().tofile(f"{run}/{c}.mas")
            truth[c] = np.c_[step, -np.ones(len(step))].ravel()
        info = dict(chunks=chunks, sheet_by_place=FACTOR)
        with open(run + "/run.json", "w") as f:
            json.dump(info, f)
        for again in range(2):  # the same result if the step is repeated
            tl_place.count(run, info)
        ends = []
        for c in (chunks[0], chunks[5], chunks[-1]):
            count, mass, t = np.fromfile(f"{run}/{c}.den", np.float32), np.fromfile(f"{run}/{c}.mas", np.float32), truth[c]
            assert (count[t < 0] == -1).all(), "no count stays no count"
            for sheets in (1, 2):
                got = count[t == sheets].mean() * FACTOR / sheets
                assert abs(got - 1) < 0.06, f"{c}: {sheets} sheets counted as {got * sheets:.2f}"
            ends.append(mass[t == 1].mean())
        assert ends[0] > 1.35 * ends[-1], "the test needs a scan that differs from end to end"
    print("mass by place: ok")


if __name__ == "__main__":
    main()
