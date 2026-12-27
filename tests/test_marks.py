#!/usr/bin/env python3
"""tl_marks.py on an artificial scroll with a sector in which all sheets have slipped by one number: a few lines across the
sheets with the right numbers, as people draw them in VC3D, must set the whole sector right."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402

UM = 2.4  # voxel size of the marks; the sheetlets have voxels of 19.2


def lines(folder, sl, truth, angles, layers, wrong=()):
    """One collection per layer and angle: a point on every sheetlet along the ray, with its true number"""
    turn, out = np.arctan2(sl[:, 3], sl[:, 4]) % (2 * np.pi), {}
    for k, (a, l) in enumerate((a, l) for a in angles for l in layers):
        here = np.flatnonzero((np.abs(turn - a) < 0.06) & (sl[:, 0] == l) & (np.hypot(sl[:, 3], sl[:, 4]) > 60))
        _, one = np.unique(truth[here], return_index=True)
        points = {}
        for i, s in enumerate(here[one]):
            p = (sl[s, 2:5][::-1] + 0.5) * 19.2 / UM - 0.5
            points[str(i)] = dict(p=[float(v) for v in p], wind_a=float(truth[s] + 7 + (k in wrong and i == 3)))
        out[str(k)] = dict(name=f"line {k}", metadata=dict(winding_is_absolute=False), points=points)
    with open(folder + "/lines.json", "w") as f:
        json.dump(dict(collections=out), f)


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as folder:
        truth = T.artificial_scroll(folder, seed=5, slip=(1.3, 2.7, 130, 200))
        chunks = T.chunks_of(folder)
        with open(folder + "/run.json", "w") as f:
            json.dump(dict(chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1), f)
        _, before = T.label(folder)
        sl = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])
        lines(folder, sl, truth, (1.7, 2.0, 2.3), range(1, 12, 2), wrong=(4,))
        cmd = [sys.executable, T.SRC + "/tl_marks.py", folder, folder + "/lines.json", "--um", str(UM), "--radius", "1.2", "--threads", "1"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        print(p.stdout.strip() if p.returncode == 0 else p.stdout + p.stderr)
        after = np.concatenate([np.fromfile(f"{folder}/{c}.lab", np.int32).reshape(-1, 4)[:, 0] for c in chunks])
        kept = np.concatenate([np.fromfile(f"{folder}/unmarked/{c}.lab", np.int32).reshape(-1, 4)[:, 0] for c in chunks])
        with open(folder + "/solve.json") as f:
            proven = json.load(f)["proven_minimum"]
        a, b = (100 * T.equal(v, truth) for v in (before, after))
        check(f"right numbers: {a:.1f} % without marks, {b:.1f} % with marks", b > a + 2 and b > 98)
        check("the result is a proven minimum", proven)
        check("the numbers without marks are kept", np.array_equal(kept, before))
    print("marks:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
