#!/usr/bin/env python3
"""How many marks does a scroll need?  Part of TurnLinks, MIT licence.

    python3 live_marks.py RUN FOLDER [--order doubt|random] [--seed 0] [--again 1] [--json OUT.json]

FOLDER holds what people have marked in Scroll 1 (handmade.py fetch). Every second line across the sheets is given to the
running solver (tl_live.py), one after the other, as if somebody set them by hand. After every one the numbers are asked
at marks that are never given: the other lines, and all verified patches.

--order doubt: first the lines at the places where most neighbouring pieces of one sheet have different numbers. This
order does not know what is wrong at a line, only where the solver itself is in doubt. The order is found anew after
every mark that changes something (--again 10: after every tenth of them, for a whole scroll). --order random: any order.
"""

import argparse
import csv
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import handmade
from tl_live import Live
from tl_marks import follow_line

NEAR = 60.0  # voxels: doubts so close to a line count for it


class Judge:
    """The marks that are not given, each on the piece of sheet under it."""

    def __init__(self, live, lines, folder):
        self.live, self.lines = live, []
        for name, p, w in lines:
            node, sheet = self.pieces(p, follow_line(live.angle(p)))
            self.lines.append((node, sheet, w))
        d = np.load(os.path.join(folder, "patches.npz"))
        p, patch = d["points"], d["patch"]
        z0, z1 = live.about["z0"] + 6, live.about["z1"] - 6
        ok = np.flatnonzero((p[:, 0] > z0) & (p[:, 0] < z1))
        ok = ok[np.lexsort((d["column"][ok], d["row"][ok], patch[ok]))]
        p, patch, row, column = p[ok].astype(np.float32), patch[ok], d["row"][ok], d["column"][ok]
        part, angle = handmade.follow(patch, row, column, live.angle(p), 12)
        self.node, self.sheet = self.pieces(p, angle)
        good = self.node >= 0
        self.node, self.sheet, self.part, self.large = self.node[good], self.sheet[good], part[good], d["large"][patch[good]]
        self.weight = (d["area"] / np.maximum(np.bincount(d["patch"], minlength=len(d["area"])), 1))[patch[good]]

    def pieces(self, p, angle):
        """For many points: the piece under each (its place in live.number, -1 = none) and what its steps at the cut add"""
        live, node, add = self.live, np.full(len(p), -1), np.zeros(len(p), np.int64)
        chunk = np.array([live.chunks.index(live.near(z)) for z in np.unique(p[:, 0] // 24) * 24 + 12])
        which = chunk[np.searchsorted(np.unique(p[:, 0] // 24), p[:, 0] // 24)]
        for c in np.unique(which):
            q, i = live.chunk(live.chunks[c]), np.flatnonzero(which == c)
            d, k = q["tree"].query(p[i], k=10, distance_upper_bound=16)
            ok, k = np.isfinite(d), q["good"][np.where(np.isfinite(d), k, 0)]
            way = p[i][:, None] - q["place"][k]
            h = np.abs((way * q["normal"][k]).sum(2))
            cost = np.where(ok & (h < 2.2), h + 0.05 * np.sqrt(np.maximum((way * way).sum(2) - h * h, 0)), np.inf)
            best, row = cost.argmin(1), np.arange(len(i))
            good = np.isfinite(cost[row, best])
            k = k[row, best]
            off = q["angle"][k] - angle[i]
            node[i[good]] = q["node"][k[good]]
            add[i] = live.steps(angle[i] + off - np.round(off))
        return node, add

    def ask(self):
        n = np.asarray(self.live.number)
        right = known = 0
        for node, add, w in self.lines:
            ok = node >= 0
            v, w = n[node[ok]] - add[ok], w[ok]
            a, b = np.triu_indices(len(v), 1)
            right, known = right + int(((v[b] - v[a]) == (w[b] - w[a])).sum()), known + len(a)
        v = n[self.node] - self.sheet
        key = self.part.astype(np.int64) * 4096 + (v + 2048)
        k, count = np.unique(key, return_inverse=True)
        area = np.bincount(count.ravel(), self.weight)
        part = k // 4096
        most, total, big = np.zeros(part.max() + 1), np.zeros(part.max() + 1), np.zeros(part.max() + 1, bool)
        np.maximum.at(most, part, area)
        np.add.at(total, part, area)
        big[self.part] = self.large
        share = lambda m: float(most[m].sum() / max(total[m].sum(), 1e-9))
        return dict(pairs=right / max(known, 1), known=known, large=share(big), small=share(~big), patches=share(total > 0))


def doubt(heavy, p):
    """How much doubt lies near a line of points; heavy is sorted by plane"""
    p = p[::3]
    a, b = np.searchsorted(heavy[:, 0], (p[:, 0].min() - NEAR, p[:, 0].max() + NEAR))
    h = heavy[a:b]
    low, high = p[:, 1:].min(0) - NEAR, p[:, 1:].max(0) + NEAR
    h = h[((h[:, 1:3] > low) & (h[:, 1:3] < high)).all(1)]
    return sum(float(h[(np.abs(h[:, 0] - q[0]) < NEAR) & (np.hypot(h[:, 1] - q[1], h[:, 2] - q[2]) < NEAR), 3].sum()) for q in p) / len(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("folder")
    ap.add_argument("--order", choices=("doubt", "random"), default="doubt")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--most", type=int, default=1000, help="lines to give")
    ap.add_argument("--again", type=int, default=1, help="find the order anew after so many marks that change something")
    ap.add_argument("--json")
    a = ap.parse_args()
    live = Live(a.run)
    z0, z1 = live.about["z0"] + 6, live.about["z1"] - 6
    relative = len(handmade.load_lines(a.folder, handmade.LINES[:1]))
    lines = [q for q in handmade.load_lines(a.folder)[:relative] if z0 < q[1][:, 0].min() and q[1][:, 0].max() < z1]
    give, keep = lines[0::2], lines[1::2]
    judge, random = Judge(live, keep, a.folder), np.random.default_rng(a.seed)
    rows = [dict(judge.ask(), marks=0, seconds=0.0, changed=0)]
    show = lambda r: print(f"{r['marks']:4d} marks: {100 * r['pairs']:.1f} % of {r['known']} pairs right, large patches {100 * r['large']:.1f} %, small {100 * r['small']:.1f} %; {1000 * r['seconds']:.0f} ms, {r['changed']:,} changed", flush=True)
    show(rows[0])
    order, moved = None, 0
    while give and len(rows) <= a.most:
        if a.order == "random":
            i = int(random.integers(len(give)))
        else:  # the line with most doubt around it
            if order is None or moved >= a.again:
                heavy, moved = np.concatenate([live.breaks(c) for c in live.chunks]), 0
                heavy = heavy[np.argsort(heavy[:, 0], kind="stable")]
                order = [doubt(heavy, p) for _, p, _ in give]
                del heavy
            i = int(np.argmax(order))
            order.pop(i)
        name, p, w = give.pop(i)
        r = live.mark(p, w, name=name)
        if r is None:
            continue
        moved += r["changed"] > 0
        rows.append(dict(judge.ask() if r["changed"] else {k: rows[-1][k] for k in ("pairs", "known", "large", "small", "patches")}, marks=len(rows), seconds=r["seconds"], changed=r["changed"], line=name, sheets=len(p)))
        if r["changed"] or not give:
            show(rows[-1])
    live.close()
    s = np.array([r["seconds"] for r in rows[1:]])
    print(f"{len(s)} marks: {1000 * np.median(s):.1f} ms in the median, {1000 * s.max():.0f} ms at most")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
