#!/usr/bin/env python3
"""eval/rhythm.py on an artificial pack of flat sheets, with fibres along the winding on the inner half of every sheet and along the height on
the outer half: windings that follow every sheet, windings that leave out every second one, and windings that count every sheet twice."""

import os
import sys
import tempfile

import numpy as np
import tifffile
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src", "eval"), os.path.join(HERE, "..", "src")]
import next_to  # noqa: E402
import rhythm  # noqa: E402
from test_run import volume  # noqa: E402

SIZE, FIRST, PITCH, THICK, SHEETS = 360, 40, 14, 10, 16  # voxels of 10 um


def more():
    """Columns through sheets of different thickness. The first unrolling follows every sheet. The second one leaves some out, and counts some
    others twice: the windings that only the first one has are there, those that only the second one has are not."""
    rng, depth = np.random.default_rng(1), np.arange(-600, 601, 10.0)
    directions, first, second = [], [], []
    for _ in range(900):
        edge = np.cumsum(np.r_[-700, rng.uniform(80, 230, 20)])
        sheet = np.clip(np.searchsorted(edge, depth, "right") - 1, 0, 19)
        along = (depth - edge[sheet]) / (edge[sheet + 1] - edge[sheet]) < 0.5  # the inner half of every sheet
        directions.append(np.where(along, 0.1, -0.1) + rng.normal(0, 0.2, len(depth)))
        inside = np.flatnonzero(np.abs(edge) < 600)
        lost, twice = rng.random(20) < 0.12, rng.random(20) < 0.12
        first.append((edge[inside] + rng.normal(0, 5, len(inside)), inside))
        d = np.sort(np.r_[edge[[i for i in inside if not lost[i]]], [(edge[i] + edge[i + 1]) / 2 for i in inside[:-1] if twice[i]]])
        second.append((d, np.arange(len(d))))
    found = rhythm.additional(depth, directions, first, second, np.arange(900) // 3, np.zeros(900, int), rng)[0]
    for name, truth in (("first", 1), ("second", 0)):
        many, share, error = found[name]
        print(f"{many} windings that only the {name} unrolling has: share that is there {share[0]:.2f} +- {error[0]:.2f}, should be {truth}")
        assert many > 300 and error[0] < 0.1 and abs(share[0] - truth) < 0.2, "additional windings"


def main():
    rng = np.random.default_rng(0)
    ct = np.full((SIZE, SIZE, 2 * FIRST + PITCH * SHEETS), 40.0, np.float32)
    for k in range(SHEETS):
        x = FIRST + PITCH * k
        lines = ndi.gaussian_filter1d(rng.normal(0, 1, (2, SIZE)), 1.5) * 60
        ct[:, :, x : x + THICK // 2] = 130 + lines[0][:, None, None]  # changes along the height: the fibres run along the winding
        ct[:, :, x + THICK // 2 : x + THICK] = 130 + lines[1][None, :, None]
    ct = np.clip(ct + rng.normal(0, 6, ct.shape), 1, 255).astype(np.uint8)
    with tempfile.TemporaryDirectory() as t:
        volume(t + "/scan-10.0um.zarr/0", ct)
        cfg = dict(scroll="artificial", ct=t + "/scan-10.0um.zarr", surface="surface.zarr", level=0, core=[[0, -3000, 180], [SIZE, -3000, 180]])
        z, y = np.meshgrid(np.arange(10, SIZE - 5, 20), np.arange(10, SIZE - 5, 20), indexing="ij")
        sets = dict(right=range(SHEETS), half=range(0, SHEETS, 2), twice=np.arange(0, SHEETS, 0.5))
        for name, places in sets.items():
            for n, k in enumerate(places):
                folder = f"{t}/{name}/w{n:+04d}"
                os.makedirs(folder)
                for a, v in zip("xyz", (np.full(z.shape, FIRST + PITCH * k), y, z)):
                    tifffile.imwrite(f"{folder}/{a}.tif", v.astype(np.float32))
        scan = rhythm.Scan(cfg, 2)
        assert scan.um == 10
        turns = {n: next_to.Turns(f"{n}={t}/{n}", 1.0) for n in sets}
        columns = rhythm.random_places(turns["right"], 5, 11, 40, scan, rng, 2)
        at, normal = np.array([c[0] for c in columns]), np.array([c[1] for c in columns])
        peak = {}
        for n, turn in turns.items():
            found = [rhythm.in_a_row(c) for c in rhythm.crossings(turn, at, normal, scan.base)]
            values = [rhythm.strength(scan.depth, *c[2:4], *q) for c, q in zip(columns, found) if q]
            values = np.array([v for v in values if v is not None])
            m = values.mean(0)
            peak[n] = rhythm.SWINGS[m.argmax()], m.max(), np.interp(1, rhythm.SWINGS, m), len(values)
            print(n, "peak at %.2f swings per winding, strength %.3f, at one swing %.3f, %d columns" % peak[n])
    assert len(columns) >= 30 and (normal[:, 2] > 0.99).all(), "outward is away from the core"
    assert abs(peak["right"][0] - 1) < 0.11 and peak["right"][1] > 0.2, "every sheet has a winding: one swing"
    assert abs(peak["half"][0] - 2) < 0.25 and peak["half"][2] < 0.2 * peak["half"][1], "every second sheet is left out: two swings"
    assert abs(peak["twice"][0] - 0.5) < 0.06 and peak["twice"][2] < 0.3 * peak["twice"][1], "every sheet is counted twice: half a swing"
    more()
    print("rhythm: ok")


if __name__ == "__main__":
    main()
