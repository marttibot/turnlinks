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
import counts
import traced
from tl_live import LAYER, Live

HEIGHTS = range(450, 4150, 150)  # planes of the run at which he counts
SAME = 3  # windings: so far apart it can still be the same one, seen at another height


def share(fibres, number, part):
    """Points of the fibres of this part with the right number, with the one beside it, and all that have one; the constant from the other fibres"""
    off = [(f.part, f.follow(number)[0] - f.level) for f in fibres]
    value, many = np.unique(np.concatenate([d for p, d in off if p != part]), return_counts=True)
    d = np.concatenate([d for p, d in off if p == part]) - value[many.argmax()]
    return [int((d == 0).sum()), int((np.abs(d) == 1).sum()), len(d)]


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


def lone(order, usual, few=3):
    """Fibres, fewer than that side by side, that are off by themselves: those further in and those further out agree with each other. They
    have left their sheet, which is no reason to move all others"""
    runs = []
    for f in order:
        if runs and usual[runs[-1][-1]] == usual[f]:
            runs[-1].append(f)
        else:
            runs.append([f])
    for k in range(1, len(runs) - 1):
        if len(runs[k]) < few and usual[runs[k - 1][-1]] == usual[runs[k + 1][0]]:
            return runs[k] + lone([f for f in order if f not in runs[k]], usual, few)
    return []


def everywhere(live, points, p, q, every=96):
    """From the point p to the point q it is so many windings by the numbers that people have given. The same at every height of the
    scroll, as marks: two pieces of sheet with the numbers of these two, near the same side of the core, and that count"""
    n, m = (int(live.number[points.node[k]]) for k in (p, q))
    more, at, node, count = int(points.off()[q] - points.off()[p]), [], [], []
    beside, step = lambda turn: np.abs(turn - np.round(turn)), lambda v: int(live.steps(np.array([v]))[0])
    for z in np.arange(int(live.chunks[0][1:]) * LAYER + every / 2, (int(live.chunks[-1][1:]) + live.layers) * LAYER, every):
        c = live.chunk(live.near(z))
        k = np.flatnonzero((c["layer"] == int(z // LAYER)) & (c["support"] > 0.3))
        number, angle = np.asarray(live.number[c["node"][k]]), c["angle"][k]
        a, b = np.flatnonzero(number == n), np.flatnonzero(number == m)
        if len(a) and len(b):
            a = a[beside(angle[a] - points.angle[p]).argmin()]
            b = b[beside(angle[b] - angle[a]).argmin()]
            s, t = float(angle[a]), float(angle[b])  # on the shorter way round
            at += [c["place"][k[a]], c["place"][k[b]]]
            node += [int(c["node"][k[a]]), int(c["node"][k[b]])]
            count += [0, m - n + more - step(s + (t - s) - np.round(t - s)) + step(s)]
    return at, node, count


def few(live, points, most=12, price=60):
    """The same for somebody who has the numbers of a few fibres only, and so cannot count from the core to the rim at one height. He
    takes all his fibres together, from the core outward: by how much are the numbers of the run off along each of them? Where that
    changes, with at least so many points behind it (60 are about 3 cm of fibre), a winding is missing or too many between the last fibre
    before and the first one after, and he says so all the way round and at every height. For fibres that are off by themselves (lone)
    he does not. What does not make more of his points right he takes back."""
    said, vain, name = [], set(), points.fibre
    right = lambda: float(np.unique(points.off(), return_counts=True)[1].max() / len(points.at))
    while len(points.at) and len(said) < most:
        n, off, usual, middle, best = np.asarray(live.number)[points.node], points.off(), {}, {}, None
        for f in np.unique(name):
            v, m = np.unique(off[name == f], return_counts=True)
            usual[f], middle[f] = int(v[m.argmax()]), float(np.median(n[name == f]))
        near = np.flatnonzero(~np.isin(name, lone(sorted(usual, key=middle.get), usual)))
        near, low, way = points.count(None, near, max(price, 0.02 * len(near)))
        for j in np.flatnonzero(np.diff(way)) + 1 + low:
            inner, outer = near[(n[near] < j) & (off[near] == way[j - low - 1])], near[(n[near] >= j) & (off[near] == way[j - low])]
            if len(inner) and len(outer):
                p, q = inner[n[inner].argmax()], outer[n[outer].argmin()]
                if (name[p], name[q]) not in vain and (best is None or min(len(inner), len(outer)) > best[0]):
                    best = min(len(inner), len(outer)), int(j), p, q
        if best is None:
            break
        _, j, p, q = best
        before, (at, node, count) = right(), everywhere(live, points, p, q)
        r = live.mark(at, count, weight=1e-3, all_round=True, parts=[2] * (len(at) // 2), nodes=node) if at else None  # wishes alone, no ties
        if r and right() > before:
            said.append(dict(winding=j, between=[str(name[p]), str(name[q])], more=int(off[q] - off[p]), changed=int(r["changed"]), right=[round(100 * before, 1), round(100 * right(), 1)]))
        else:
            vain.add((name[p], name[q]))
            if r:
                live.undo()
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
            t0, row["rings"] = time.time(), rings(live, counts.Points(live, {f.name for f in fibres} - held))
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
