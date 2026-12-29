#!/usr/bin/env python3
"""How often does a fit of PHerc0332 jump to another winding along the held-back fibres?  Part of TurnLinks, MIT licence.

    FIT/villa/spiral-fitting/.venv/bin/python jumps.py RUN [RUN ...]

RUN   the folder of a fit that is scored (FIT/runs/T_s1), or of the test in README.md, which has the team's own fit FR20 (FIT/check)

The team counts jumps along its 51 lines: steps of more than half a winding from one point to the next, with a point every 69 um. In its score
files there is no such count for the fibres. So here the same function of the team, score in slice_eval.py, gets the 22 held-back fibres in place
of the lines: each from the first to the last point that the scorer asks, along the line that people have traced, with a point every 69 um as well.

The scorer itself asks the fibres every 0.47 mm. That is too far for this: from one such point to the next the sheet of a fit swings by a fifth
to a half of a winding around the fibre, without going over to another sheet.

It needs the model of the fit (checkpoint_fitted.ckpt), no graphics card, and one or two minutes for each. The fibres are fetched once."""

import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT + "/src/eval", ROOT + "/src"]
import common as C
from eval_0332 import BASE, DATA

VOXEL = 9.596  # um, of the positions here
STEP = 69 / VOXEL


def read(folder, name):
    """A file of the data set, by way of a local copy"""
    with open(C.cached(f"{BASE}{folder}/{name}", f"{DATA}/{name}")) as f:
        return json.load(f)


def held():
    """The held-back fibres as the team's program wants its lines: a name, and points z, y, x in voxels of 9.6 um"""
    ends = {}
    for q in read("anchors", "anchors_held_records.json"):
        ends.setdefault(q["source_fiber"], [q["p"], q["p"]])[1] = q["p"]
    out = []
    for name, two in ends.items():
        line = read("fibers/manual", "hub_fibers_266/" + name)["line_points"]
        x = np.array([p["position"] if isinstance(p, dict) else p for p in line], float) / 4
        first, last = (int(np.linalg.norm(x - p, axis=1).argmin()) for p in two)
        x = x[first : last + 1]
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]
        at = np.arange(0, along[-1], STEP)
        out.append((name, np.stack([np.interp(at, along, x[:, k]) for k in (2, 1, 0)], -1)))
    return out


def main():
    runs = [os.path.abspath(r) for r in sys.argv[1:]]
    if not runs:
        sys.exit(__doc__)
    os.environ["CUDA_VISIBLE_DEVICES"], os.environ["SPIRAL_ROOT"] = "", runs[0] + "/F/spiral-fitting"
    sys.path.insert(0, runs[0] + "/F/work")  # the team's scorer, as run_arm.sh has put it there
    import slice_eval

    fibres = held()
    print(f"{len(fibres)} fibres, {sum(len(x) - 1 for _, x in fibres) * STEP * VOXEL / 1e6:.2f} m")
    for run in runs:
        for model in sorted(glob.glob(run + "/D/out/*_Hx_Vb_*") + glob.glob(run + "/published/s*")):
            each = []
            s = slice_eval.score(model, fibres, min_points=2, per_line_out=each)
            some = sorted((q for q in each if q["jumps"]), key=lambda q: -q["jumps"])
            jumps, name = sum(q["jumps"] for q in each), f"{os.path.basename(run)} {os.path.basename(model)}"
            print(f"{name}: {jumps} jumps, {s['jumps_per_1k']:.2f} per 1,000 points, in {len(some)} fibres", flush=True)
            for q in some:
                print(f"    {q['seq']}  {q['jumps']}")


if __name__ == "__main__":
    main()
