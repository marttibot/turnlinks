"""near38.py NAME=WINDINGS [...] : PHerc. 332, how many points that people have traced lie within 38 um of the surface of their own winding?

As the author of scrollturns measures it (https://github.com/NikhilGogu/scrollturns#other-unrollings-of-pherc-332): along the team's 51 lines, and here also along the 22
fibres that its fits are not given. A line lies on one winding: its own is the one on which most of its points lie. The fibres have their numbers, and one constant is free for the
whole scroll, from the training fibres, as in benchmark_0332.py. A point without a surface counts as not near."""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src")
sys.path[:0] = [SRC + "/eval", SRC]
import benchmark_0332 as B
import eval_0332
import windings as W

NEAR = 38 / B.UNIT


def heights(w, p, which):
    """How far every point lies from the surface of winding `which` there (counted from the cut), along its normal; NaN: none beside it"""
    out = np.full(len(p), np.nan)
    w.close = W.beside(p)
    for low in np.arange(np.floor(p[:, 0].min() / W.SLAB) * W.SLAB, p[:, 0].max() + 1, W.SLAB):
        some = np.flatnonzero((p[:, 0] >= low) & (p[:, 0] < low + W.SLAB) & np.isfinite(which))
        sheets = w.near(low - W.REACH, low + W.SLAB + W.REACH) if len(some) else None
        if sheets is None:
            continue
        at, normal, number, _ = sheets
        tree, begin, way = cKDTree(at), w.way(at.astype(float)), w.way(p)
        for j, i in zip(some, tree.query_ball_point(p[some], 8)):
            i = np.asarray(i, int)
            if not len(i):
                continue
            i = i[np.abs(number[i] + np.round(begin[i] - way[j]) - which[j]) < 0.5]
            d = p[j] - at[i]
            h = (d * normal[i]).sum(-1)
            ok = (d**2).sum(-1) - h**2 < W.BESIDE**2
            if ok.any():
                out[j] = np.median(h[ok])
    return out


with open(SRC + "/../configs/PHerc0332.json") as f:
    about = json.load(f)
for q in sys.argv[1:]:
    name, _, folder = q.partition("=")
    w = W.Windings(folder, about)
    all_ = [(np.asarray(v, float) + 0.5) / 8 - 0.5 for v in eval_0332.lines().values()]
    p = np.concatenate(all_)
    _, _, own = w.ask(p, nearest=True)
    way, angle, which, i = w.way(p), w.u.angle(p), np.full(len(p), np.nan), 0
    for line in all_:
        k = slice(i, i + len(line))
        i += len(line)
        along = np.unwrap(2 * np.pi * angle[k]) / (2 * np.pi)
        level = own[k] + way[k] - along  # the same all along one winding
        there = np.isfinite(level)
        if there.any():
            v, n = np.unique(np.round(level[there] - (way[k] - along)[there][0]), return_counts=True)
            which[k] = np.round(v[n.argmax()] + (way[k] - along)[there][0] - (way[k] - along))
    lines = heights(w, p, which)
    (a, want, _), (b, held, fibre) = B.numbered("train"), B.numbered("held")
    t, _, o = w.ask(np.concatenate([a, b]), nearest=True)
    d = t + w.way(np.concatenate([a, b])) - np.concatenate([want, held])
    s = np.sort(d[: len(a)][np.isfinite(d[: len(a)])])
    many = np.searchsorted(s, s + 1, "right") - np.arange(len(s))
    begins = s[many == many.max()]
    c = begins[len(begins) // 2] + 0.5
    fibres = heights(w, b, np.round(held + c - w.way(b)))
    near = np.abs(fibres) <= NEAR
    print(f"{name:26s} within 38 um of their own winding: lines {100 * (np.abs(lines) <= NEAR).mean():.1f} %, held fibres {100 * np.mean([near[fibre == f].mean() for f in np.unique(fibre)]):.1f} % (of all points {100 * near.mean():.1f}); no surface of it: {100 * np.isnan(lines).mean():.1f} and {100 * np.isnan(fibres).mean():.1f} %", flush=True)
