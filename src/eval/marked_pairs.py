#!/usr/bin/env python3
"""How many windings lie between two marks that people have set? A test for turnlinks.py at, or for the answers of any other program.  Part of
TurnLinks, MIT licence.

python3 marked_pairs.py make PAIRS.csv [--marks MARKS.json] [--most 6]
python3 turnlinks.py at PHercParis4 PAIRS.csv --pairs --level 2 --alone --out ANSWER.csv
python3 marked_pairs.py score ANSWER.csv

MARKS.json: point collections of VC3D whose points have a winding number (wind_a), one collection for every row of sheets. Without --marks
the rows of Scroll 1 are fetched from the open data of the Vesuvius Challenge (relative_windings.json of its spiral dataset, in voxels of
level 2). make writes all pairs of one row that lie 1 to 6 windings apart: row, marked, x1, y1, z1, x2, y2, z2; the second mark lies outward.
score compares the column "apart" with "marked", also by the lower "trust" of the two places. In brackets: 95 %, whole rows resampled."""

import argparse
import csv
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

COLUMNS = ["row", "marked", "x1", "y1", "z1", "x2", "y2", "z2"]


def make(a):
    if a.marks:
        with open(a.marks) as f:
            said = json.load(f)
    else:
        from common import S3, fetch

        said = json.loads(fetch(S3 + "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/relative_windings.json"))
    n = 0
    with open(a.file, "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(COLUMNS)
        for name, c in said["collections"].items():
            points = sorted((q["wind_a"], q["p"]) for q in c["points"].values() if q.get("wind_a") is not None and q["wind_a"] == round(q["wind_a"]))
            for (u, p), (v, q) in itertools.combinations(points, 2):
                if 1 <= v - u <= a.most:
                    out.writerow([name, int(v - u), *p, *q])
                    n += 1
    print(f"{n:,} pairs of marks, 1 to {a.most} windings apart, in {a.file}")


def score(a):
    with open(a.file, newline="") as f:
        rows = list(csv.DictReader(f))
    value = lambda r, k: float(r[k]) if r.get(k) else np.nan  # noqa: E731
    marked, apart = (np.array([value(r, k) for r in rows]) for k in ("marked", "apart"))
    trust = np.array([min(value(r, "trust_1"), value(r, "trust_2")) for r in rows])
    _, row = np.unique([r["row"] for r in rows], return_inverse=True)
    rng = np.random.default_rng(0)

    def say(what, k):
        if not k.any():
            return
        right = np.bincount(row[k], (apart == marked)[k], row.max() + 1), np.bincount(row[k], minlength=row.max() + 1)
        some = rng.integers(0, len(right[0]), (2000, len(right[0])))
        again = right[0][some].sum(1) / np.maximum(right[1][some].sum(1), 1)
        low, high = np.percentile(100 * again, (2.5, 97.5))
        print(f"{what:32s} {k.sum():6,} pairs {100 * k.mean():5.0f} %   right {100 * (apart == marked)[k].mean():.1f} % ({low:.1f} to {high:.1f})")

    say("all", np.ones(len(rows), bool))
    say("with an answer", np.isfinite(apart))
    for low, high in ((90, 101), (80, 90), (60, 80), (0, 60)):
        say(f"trust {low} % or more" if high > 100 else f"trust {low} to {high - 1} %", np.isfinite(apart) & (trust >= low) & (trust < high))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["make", "score"])
    ap.add_argument("file")
    ap.add_argument("--marks")
    ap.add_argument("--most", type=int, default=6)
    a = ap.parse_args()
    make(a) if a.what == "make" else score(a)


if __name__ == "__main__":
    main()
