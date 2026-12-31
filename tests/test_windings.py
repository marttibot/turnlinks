#!/usr/bin/env python3
"""src/eval/windings.py reads the winding of a place off the surfaces of any unrolling. One artificial sheet, unrolled four times: windings
of exactly one turn; windings that run on past the place where the next one begins (as scrollturns' do); some that end before it; some
that are counted inward. Whatever the way, between any two places the same number of windings must come out."""

import os
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "src", "eval")]
import tifxyz  # noqa: E402
from windings import HIGH, Windings, turns_at  # noqa: E402

APART, UNIT = 9.0, 8.0  # voxels of the run from sheet to sheet; voxels of the scan in one of the run
ABOUT = dict(core=[[0, 400, 400], [500, 400, 400]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1)


def unrolling(folder, begin, turns, inward, along=5.0, up=10.0):
    """Windings 6 to 14 of a spiral. Each begins `begin` turns after the cut and runs for so many turns; voxels between two vertices"""
    for n in range(6, 15):
        t = n + begin + np.arange(0, turns, along / (2 * np.pi * APART * n))
        z = np.arange(40, 200, up)[:, None]
        x, y, z = np.broadcast_arrays(400 + APART * t * np.cos(2 * np.pi * t), 400 + APART * t * np.sin(2 * np.pi * t), z)
        name = f"{folder}/w{40 - n if inward else n:+04d}"
        tifxyz.save(name, *((v + 0.5) * UNIT - 0.5 for v in (x, y, z)), np.full(x.shape, 2, np.uint8), {2: "detected"}, 5 * UNIT, 2.4, {})


def main():
    rng, failed = np.random.default_rng(3), []
    angle, count = rng.random(4000), 7.6 + 6 * rng.random(4000)  # turns; the count of a place grows along the sheet and across the sheets
    p = np.c_[60 + 120 * rng.random(4000), 400 + APART * count * np.sin(2 * np.pi * angle), 400 + APART * count * np.cos(2 * np.pi * angle)]
    for what, begin, turns, inward in (("one turn each", 0.0, 1.0, False), ("1.085 turns each", 0.46, 1.085, False), ("0.98 turns each", 0.11, 0.98, False), ("1.085 turns each, counted inward", 0.7, 1.085, True)):
        with tempfile.TemporaryDirectory() as folder:
            unrolling(folder, begin, turns, inward)
            w = Windings(folder, ABOUT)
            turn, _ = w.ask(p)
            off = turn + w.way(p) - count
            there = np.isfinite(off)
            right = np.mean(np.abs(off[there] - np.median(off[there])) < 0.25)
            ok = right > 0.998 and there.mean() > 0.97
            print(f"{'ok  ' if ok else 'FAIL'}  windings of {what}: {100 * there.mean():.1f} % of the places lie between surfaces, {100 * right:.1f} % of these have the right count", flush=True)
            failed += [] if ok else [what]
            some = p[(p[:, 0] > 100) & (p[:, 0] < 104)]
            part = Windings(folder, ABOUT, (100, 104))
            here = [np.nan_to_num(v.ask(some)[0], nan=-1) for v in (w, part)]
            ok = np.array_equal(*here) and sum(x.size for _, x, _ in part.sheets) < 0.8 * sum(x.size for _, x, _ in w.sheets)
            print(f"{'ok  ' if ok else 'FAIL'}  and the same for a few planes, with only what lies near them in memory", flush=True)
            failed += [] if ok else [what + ", a few planes"]
    with tempfile.TemporaryDirectory() as folder:  # one winding is a scrap: every other row of it is empty
        unrolling(folder, 0.0, 1.0, False)
        x, y, z = (tifffile.imread(f"{folder}/w+006/{c}.tif") for c in "xyz")
        for c, v in zip("xyz", (x, y, z)):
            v[::2] = -1
            tifffile.imwrite(f"{folder}/w+006/{c}.tif", v)
        ok = Windings(folder, ABOUT).steps == w.steps
        print(f"{'ok  ' if ok else 'FAIL'}  a winding of single rows does no harm", flush=True)
        failed += [] if ok else ["a scrap"]
    many = []
    for step in (2.5, 4.0, 5.0, 6.0, 8.5):  # voxels: whatever the grid, no place between its vertices is passed over (as 4.9 % were at a step of 5 until 31 December)
        with tempfile.TemporaryDirectory() as folder:
            unrolling(folder, 0.0, 1.0, False, step, step)
            many.append(np.isfinite(Windings(folder, ABOUT).ask(p)[0]).mean())
    ok = min(many) > max(many) - 0.002
    print(f"{'ok  ' if ok else 'FAIL'}  coarse and fine grids are read alike: a winding at {', '.join(f'{100 * v:.1f}' for v in many)} % of the places", flush=True)
    failed += [] if ok else ["coarse grids"]
    p = np.c_[60 + 120 * rng.random(4000), 400 + APART * (np.floor(count) + angle) * np.sin(2 * np.pi * angle), 400 + APART * (np.floor(count) + angle) * np.cos(2 * np.pi * angle)]
    with tempfile.TemporaryDirectory() as folder:  # in the middle of a hole the sheets above and below are nearer than its own: that one is found all the same, however finely it is sampled
        unrolling(folder, 0.0, 1.0, False, 5.0, 5.0)
        for name in os.listdir(folder):
            for c in "xyz":
                v = tifffile.imread(f"{folder}/{name}/{c}.tif")
                row, column = np.indices(v.shape)
                v[(row % 10 < 4) & (column % 10 < 4)] = -1
                tifffile.imwrite(f"{folder}/{name}/{c}.tif", v)
        w, found = Windings(folder, ABOUT), []
        for steps in (w.steps, w.steps + 2):
            w.fine, w.steps = w.fine * w.steps / steps, steps
            found.append(np.isfinite(turns_at(w, p, HIGH / 19.2)[0]).mean())
    ok = found[1] > found[0] - 0.003
    print(f"{'ok  ' if ok else 'FAIL'}  beside holes, too: a surface at {100 * found[0]:.1f} % of the places on it, and at {100 * found[1]:.1f} % if it is sampled more finely", flush=True)
    failed += [] if ok else ["beside holes"]
    sys.exit(f"{len(failed)} failed" if failed else 0)


if __name__ == "__main__":
    main()
