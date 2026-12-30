#!/usr/bin/env python3
"""eval/no_solver.py on made-up points: an unrolling of ten windings that is right on one half and one winding off on the other. Where
the nearest given fibre lies in the same half every rule mends it, at the border only the one that asks the winding itself."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("TL_SRC", os.path.join(HERE, "..", "src"))
sys.path[:0] = [SRC, os.path.join(SRC, "eval")]
import no_solver as N


def main():
    """Winding w lies 10 w voxels from the core, the angle grows along x. From winding 5 on the unrolling counts one too few."""
    rng = np.random.default_rng(0)

    def points(n):
        w, x = rng.integers(0, 10, n), rng.uniform(0, 100, n)
        return np.c_[rng.uniform(0, 100, n), 10.0 * w, x], w + x / 1000, np.where(w >= 5, -1.0, 0.0), w

    q, true, off, fibre = points(400)
    p, want, wrong, _ = points(100)
    got = N.carried(p, want + wrong, (q, true + off), off, fibre)
    for rule in ("nearest", "rings"):  # winding 4 as it is and winding 5 counted as 4 have one number here: only there a rule can fail
        clear = np.abs(want + wrong - 4.05) > 0.5
        assert (got[rule][clear] == wrong[clear]).all(), rule
    assert np.mean(got["anywhere"] == wrong) > 0.9 and set(got) == {"nearest", "three", "rings", "anywhere"}
    d = np.r_[np.full(90, 3.02), np.full(10, 2.02), np.nan]
    assert abs(N.constant(d) - 3.02) <= 0.5, "the constant must leave the ninety points right"
    lost = N.carried(p[:1], np.array([np.nan]), (q, true + off), off, fibre)
    assert lost["nearest"][0] == lost["rings"][0] == 0, "where the unrolling has no winding there is nothing to carry over"
    print("the simple rules: carried over within a block, not across its border")


if __name__ == "__main__":
    main()
