#!/usr/bin/env python3
"""tl_onto.py on an artificial scroll. The closed windings of the run have the right numbers and run up to 2.5 voxels beside their sheets.
Another unrolling runs exactly in the sheets, but counts inward, begins elsewhere, and in one sector its outer half lies one sheet further
out. On its surfaces the closed windings must run in the sheets and keep their numbers, in that sector, too."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402
from test_witness import SPACING, unrolling  # noqa: E402

sys.path.insert(0, T.SRC)
import tifxyz  # noqa: E402

UNIT = 19.2 / 2.4  # voxels of the scan in one of the run


def closed(folder, number, winding):
    """A closed winding of the run, its outermost end first, that wavers about its sheet; `number`: its true one"""
    a = np.arange(2 * np.pi, 0, -10 / (SPACING * (winding + 1)))
    z = np.arange(5, 330, 10.0)[:, None]
    r = SPACING * (winding + a / (2 * np.pi)) + 2.5 * np.sin(3 * a) * np.cos(z / 40)
    x, y, z = np.broadcast_arrays(400 + r * np.cos(a), 400 + r * np.sin(a), z + 40)
    more = dict(source="TurnLinks surfaces, numbers test, volume x-2.400um-y.zarr", winding=int(number), support_note="0 outside")
    support = np.full(x.shape, 2, np.uint8)
    tifxyz.save(f"{folder}/windings/w{number:+04d}", *((v + 0.5) * UNIT - 0.5 for v in (x, y, z)), support, {1: "field_only", 2: "detected"}, 10 * UNIT, 2.4, more)


def beside(folder, number, winding):
    """Voxels between every vertex of a winding and the sheet on which it should lie, and the angle there"""
    p = (tifxyz.load(f"{folder}/windings/w{number:+04d}")[0] + 0.5) / UNIT - 0.5
    p = p[np.isfinite(p).all(-1)]
    y, x = p[:, 1] - 400, p[:, 2] - 400
    a = np.arctan2(y, x) % (2 * np.pi)
    turns = np.hypot(x, y) / SPACING - a / (2 * np.pi)  # n all over sheet n; beyond the cut the next one goes on
    off = turns - winding
    off = np.where(a < 0.3, off - np.round(off).clip(0, 1), np.where(a > 6, off - np.round(off).clip(-1, 0), off))
    return SPACING * off, a


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as folder:
        truth = T.artificial_scroll(folder, seed=5, slip=None)
        chunks = T.chunks_of(folder)
        for c in chunks:  # the same shift as in unrolling()
            s = np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14)
            s[:, 2:5] += 40, 400, 400
            s.tofile(f"{folder}/{c}.sl")
        with open(folder + "/solve.cfg", "w") as f:
            f.write("chirality 1\ncut 0\ncore 0 400 400\n")
        about = dict(chunks=chunks, core=[[0, 400, 400], [500, 400, 400]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        _, own = T.label(folder)
        more = int(np.median(own - truth))  # our number less the true one
        print(f"  {100 * T.equal(own, truth):.1f} % of the pieces have the right number")
        unrolling(folder + "/other", (3.6, 4.6))
        run = lambda *what: subprocess.run([sys.executable, *what], capture_output=True, text=True)
        said = run(T.SRC + "/tl_onto.py", folder, "other")
        check("an unrolling that has not been looked up is refused", said.returncode != 0 and "--look" in said.stderr)
        said = run(T.SRC + "/tl_witness.py", folder, f"other={folder}/other", "--look")
        assert said.returncode == 0, said.stderr
        some = range(8, 30)
        for n in some:
            closed(folder + "/surfaces", n + more, n)
        said = run(T.SRC + "/tl_onto.py", folder, "other", "--threads", "2")
        assert said.returncode == 0, said.stderr
        print(said.stdout.strip())
        before = np.concatenate([np.abs(beside(folder + "/surfaces", n + more, n)[0]) for n in some])
        after, angle = (np.concatenate(v) for v in zip(*(beside(folder + "/surfaces_onto_other", n + more, n) for n in some)))
        after = np.abs(after)
        check(f"voxels from their sheet: {before.mean():.2f} before, {after.mean():.2f} after", before.mean() > 0.9 and after.mean() < 0.1)
        check(f"{100 * np.mean(after < 0.5):.1f} % of the vertices lie in it", np.mean(after < 0.5) > 0.95)
        sector = (angle > 3.9) & (angle < 4.3)
        check(f"also where the other one is on the next sheet: {100 * np.mean(after[sector] < 0.5):.1f} %", np.mean(after[sector] < 0.5) > 0.95)
        _, support, meta = tifxyz.load(f"{folder}/surfaces_onto_other/windings/w{some[5] + more:+04d}")
        old = tifxyz.load(f"{folder}/surfaces/windings/w{some[5] + more:+04d}")
        check("twice as fine, and it says whose surfaces they are", support.shape == tuple(2 * v - 1 for v in old[1].shape) and meta["scale"][0] == 2 * old[2]["scale"][0] and meta["on_the_surfaces_of"] == "other")
    print("onto:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
