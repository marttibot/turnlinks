"""look.py OUT FOLDER K : where does a correction harm fibres that lay right before?  Numbers over all points only, no names and no places.

OUT: a run of remake_0332.py --part K; FOLDER: the unrolling that it corrects. For the held-back points of part K: right or wrong on the unrolling as it is, on our own
closed windings with the corrected numbers, and on the corrected windings laid onto the unrolling; by how much; on what kind of surface (support.tif)."""
import json
import os
import sys

import numpy as np
import tifffile

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src")
sys.path[:0] = [SRC + "/eval", SRC]
import benchmark_0332 as B
import windings as W

out, folder, part = sys.argv[1], sys.argv[2], int(sys.argv[3])
with open(SRC + "/../configs/PHerc0332.json") as f:
    about = json.load(f)
p, want, name = B.numbered("train")
names = sorted(set(name.tolist()))
held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[part::5]]
ask = np.isin(name, held)


def off(folder):
    """The windings less the right number and the constant: within half a winding of 0 is right. NaN: no surface. And the object to ask further"""
    w = W.Windings(folder, about)
    d = w.ask(p)[0] + w.way(p) - want
    s = np.sort(d[~ask & np.isfinite(d)])
    many = np.searchsorted(s, s + 1, "right") - np.arange(len(s))
    begins = s[many == many.max()]
    return d - begins[len(begins) // 2] - 0.5, w


def kind(w, points):
    """support.tif at the nearest vertex; -1: none near"""
    found = {}
    W.turns_at(w, points, W.HIGH / B.UNIT, found)
    cell, says = found["cell"], np.full(len(points), -1)
    for m in np.unique(cell[cell[:, 0] >= 0, 0]):
        i = np.flatnonzero(cell[:, 0] == m)
        s = tifffile.imread(w.folders[m] + "/support.tif") if os.path.exists(w.folders[m] + "/support.tif") else None
        if s is not None:
            says[i] = s[np.minimum(cell[i, 1], s.shape[0] - 1), np.minimum(cell[i, 2], s.shape[1] - 1)]
    return says, found["far"]


old, w0 = off(folder)
own, w1 = off(out + "/surfaces/windings")
new, w2 = off(out + "/onto/windings")
share = {}
for who, d in (("as it is", old), ("our own", own), ("corrected", new)):
    bad = ~(np.abs(d) <= 0.5)
    share[who] = np.array([bad[name == f].mean() for f in held])
    print(f"{who:10s} {100 * share[who].mean():.1f} % wrong, mean of the fibres; no surface {100 * np.isnan(d[ask]).mean():.1f} %; the constant's middle: median of the right ones {np.nanmedian(d[ask & (np.abs(d) <= 0.5)]):+.3f}")
right_before = np.array([share["as it is"][held.index(f)] <= 0.5 for f in name[ask]])
q = np.flatnonzero(ask)[right_before]
a, b, c = (np.abs(d[q]) <= 0.5 for d in (old, new, own))
print(f"on the {(share['as it is'] <= 0.5).sum()} fibres mostly right before: {len(q)} points; right before and after {(a & b).sum()}, right -> wrong {(a & ~b).sum()}, wrong -> right {(~a & b).sum()}, wrong both {(~a & ~b).sum()}")
lost, won, kept = q[a & ~b], q[~a & b], q[a & b]
bins = [0.5, 0.6, 0.75, 1.0, 1.5, 9]
for who, k, d in (("lost", lost, new), ("won", won, old), ("wrong before", q[~a], old), ("wrong after", q[~b], new)):
    print(f"{who:13s} by how much, windings: " + ", ".join(f"{lo}-{hi}: {((np.abs(d[k]) > lo) & (np.abs(d[k]) <= hi)).sum()}" for lo, hi in zip(bins[:-1], bins[1:])) + f", no surface: {np.isnan(d[k]).sum()}")
print("lost: how near the middle they lay before |d| " + ", ".join(f"{lo}-{hi}: {((np.abs(old[lost]) >= lo) & (np.abs(old[lost]) < hi)).sum()}" for lo, hi in ((0, .2), (.2, .3), (.3, .4), (.4, .51))))
print(f"lost: right on our own closed windings {(np.abs(own[lost]) <= 0.5).sum()} of {len(lost)}")
for who, k in (("lost", lost), ("won", won), ("kept", kept)):
    s, far = kind(w2, p[k])
    print(f"{who:5s} support " + ", ".join(f"{v}: {(s == v).sum()}" for v in np.unique(s)) + f"; how far from its nearest surface, um: median {np.nanmedian(np.abs(far)) * B.UNIT:.0f}")
move = new[q] - old[q]
move = move[np.isfinite(move)]
print("change of the reading, windings: within .05: %.0f %%, .1: %.0f %%, .2: %.0f %%, .5: %.0f %%; about one or more: %.1f %%; median of the small ones %+.3f" % (*(100 * (np.abs(move) < v).mean() for v in (.05, .1, .2, .5)), 100 * (np.abs(move) > .7).mean(), np.median(move[np.abs(move) < .5])))
