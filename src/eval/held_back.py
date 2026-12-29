#!/usr/bin/env python3
"""Do marks help where nobody has set one? Asked with the numbered fibres of PHerc0332.  Part of TurnLinks, MIT licence.

    python3 held_back.py RUN FIBRES [--folds 5] [--json OUT.json]

RUN is a finished run of the whole of PHerc0332, by itself or with other unrollings as witnesses; FIBRES the fibres that the team
has published for this scroll (a folder with files of VC3D, or its object store). To most of them the team has given the number of
their winding, counted through the whole scroll (anchors.py).

A fifth of these fibres is held back, five times, each time another one. The others play a person who counts the sheets from the
core to the rim, every 2.9 mm of height. Where his count and the numbers of the run part by the same step, at three heights or
more and at about the same winding, he says once for all these heights that this count holds all the way round the core. This goes
on until nothing of that kind is left (at most four times). Then he gives his fibres, each as one mark, with their numbers.
Before, in between and at the end: how many points of the fibres that were held back have the right number? One constant is free."""

import argparse
import glob
import json
import os
import shutil
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import anchors
import counts
import traced
from tl_live import Live

HEIGHTS = range(450, 4150, 150)  # planes of the run at which he counts
SAME = 3  # windings: so far apart it can still be the same one, seen at another height


def share(fibres, number, part):
    """Points of these fibres with the right number, with the one beside it, and all that have one"""
    off = [(f.part, f.follow(number)[0] - f.level) for f in fibres]
    value, many = np.unique(np.concatenate([d for _, d in off]), return_counts=True)
    d = np.concatenate([d for p, d in off if p == part]) - value[many.argmax()]
    return [int((d == 0).sum()), int((np.abs(d) == 1).sum()), len(d)]


def seen_by(live, given):
    """The numbered points of these fibres alone"""
    points = counts.Points(live)
    p, _, name = anchors.load()
    p = p.astype(np.float32)
    judge = counts.Judge.__new__(counts.Judge)
    judge.live = live
    node, _ = judge.pieces(p, live.angle(p))
    keep = np.isin(name, sorted(given))[node >= 0]
    points.at, points.angle, points.node, points.want = (a[keep] for a in (points.at, points.angle, points.node, points.want))
    return points


def rings(live, points, most=4):
    """Counts from the core to the rim at all heights, and says it wherever a winding is missing or too many all the way round"""
    said = []
    while len(said) < most:
        there = []
        for h in HEIGHTS:
            if (np.abs(points.at[:, 0] - h) <= counts.NEAR).sum() < 60:
                continue
            near, low, way = points.count(h)
            for i in np.flatnonzero(np.diff(way)) + 1:
                two = points.pair(near, low, way, low + i)
                if two:
                    there.append((int(low + i), int(way[i] - way[i - 1]), list(two)))
        like = lambda a, b: abs(a[0] - b[0]) <= SAME and a[1] == b[1]
        best = max(there, key=lambda q: sum(like(q, r) for r in there), default=None)
        some = [q[2] for q in there if like(q, best)]
        if len(some) < 3:
            break
        r = live.mark(np.concatenate([points.at[t] for t in some]), [n for t in some for n in (0, int(np.diff(points.want[t])[0]))], all_round=True, parts=[2] * len(some))
        said.append(dict(winding=best[0], heights=len(some), changed=int(r["changed"])))
        if not r["changed"]:
            break
    return said


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--json")
    a = ap.parse_args()
    rows, files = [], sorted(glob.glob(a.fibres + "/**/*.json", recursive=True)) if os.path.isdir(a.fibres) else [a.fibres]
    for k in range(a.folds):
        with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(a.run))) as run:  # marks stay in a copy
            for f in glob.glob(a.run + "/*"):
                if os.path.isfile(f):
                    (shutil.copy if f.endswith((".lab", ".json")) else os.symlink)(os.path.abspath(f), f"{run}/{os.path.basename(f)}")
            live = Live(run)
            found = {traced.called(f): f for file in files for f in traced.fibres_in(file, live.about)}
            fibres = [f for f in (traced.Fibre(live, q) for q in found.values()) if len(f.points) > 1]
            traced.look_up(live, fibres)
            traced.numbered(live, fibres)
            fibres = sorted((f for f in fibres if f.level is not None), key=lambda f: f.name)
            held = {fibres[i].name for i in np.random.default_rng(5).permutation(len(fibres))[k :: a.folds]}
            for f in fibres:
                f.part = "held" if f.name in held else "train"
            ways = traced.ways(live, [])
            ask = lambda: share(fibres, ways[0][1], "held")
            row = dict(held=len(held), before=ask(), others={name: share(fibres, way, "held") for name, way in ways[1:]})
            t0, row["rings"] = time.time(), rings(live, seen_by(live, {f.name for f in fibres} - held))
            row["counted"], row["seconds"] = ask(), round(time.time() - t0, 1)
            traced.give(live, fibres, True)
            row["given"] = ask()
            live.close()
        rows.append(row)
        print(row, flush=True)
    for name, some in [(k, [r[k] for r in rows]) for k in ("before", "counted", "given")] + [(k, [r["others"][k] for r in rows]) for k in rows[0]["others"]]:
        right, beside, all_ = np.sum(some, 0)
        print(f"{name:12s} right {100 * right / all_:.1f} %, one off {100 * beside / all_:.1f} % of {all_} points")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rows, f)


if __name__ == "__main__":
    main()
