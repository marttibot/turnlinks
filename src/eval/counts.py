#!/usr/bin/env python3
"""What one count brings that holds all the way round, on PHerc0332.  Part of TurnLinks, MIT licence.

    python3 counts.py RUN [--at 1200 2400] [--here] [--questions] [--json OUT.json]

RUN is a finished run of the whole of PHerc0332, for --questions with other unrollings looked up (turnlinks.py witness RUN
NAME=FOLDER ... --look). The team's 24,452 numbered points (anchors.py) play the person who counts.

--at: at these heights (planes of the run) somebody counts the sheets from the core to the rim, and sets a mark of two points
wherever his count and the numbers part, from the rim inward. He says that it holds all the way round (--here: only there). After
every mark: at how many of the points is the number right, at how many right or one off? "far": only at the points that lie more
than 250 planes from the heights at which he has counted.

--questions: takes every question that tl_counts.py finds for right, each by itself, and asks the same points.
"""

import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import anchors
import tl_counts
import traced
from live_marks import Judge
from tl_live import Live, answer

NEAR = 200.0  # planes: points that say what somebody counts at this height
FAR = 250.0
STEP = 12.0  # points: so many must agree that the count changes at a winding


class Points:
    """The numbered points, each on the piece of sheet under it, and the number that this piece should have; given: those of these fibres alone"""

    def __init__(self, live, given=None):
        self.live = live
        p, winding, name = anchors.load()
        some = np.isin(name, sorted(given)) if given is not None else slice(None)
        p, winding = p[some].astype(np.float32), winding[some]
        judge = Judge.__new__(Judge)
        judge.live = live
        self.angle = live.angle(p)
        self.node, _ = judge.pieces(p, self.angle)
        x = winding - live.sense * ((self.angle - live.cut) % 1)
        part = traced.begins_beside(x)
        ok = self.node >= 0
        self.at, self.angle, self.node, self.want = p[ok], self.angle[ok], self.node[ok], np.round(x - part).astype(int)[ok]
        self.fibre = name[some][ok]

    def off(self):
        return self.want - np.asarray(self.live.number)[self.node]

    def right(self, some=None):
        """Share of the points with the right number, and with the right one or one beside; one constant for all is free"""
        off = self.off()
        value, many = np.unique(off, return_counts=True)
        off = off - value[many.argmax()]
        off = off if some is None else off[some]
        return [round(100 * float((off == 0).mean()), 1), round(100 * float((np.abs(off) <= 1).mean()), 1)]

    def count(self, height, near=None, price=None):
        """What somebody finds who counts at this height: for every number of the run by how much it is off, with as few changes as
        pay, and the points that say so. near: these points instead of those at one height. price: so many points have to say it"""
        near = np.flatnonzero(np.abs(self.at[:, 0] - height) <= NEAR) if near is None else near
        n, off = np.asarray(self.live.number)[self.node[near]], self.off()[near]
        low, steps = n.min(), np.arange(off.min(), off.max() + 1)
        cost = np.zeros((n.max() - low + 1, len(steps)))
        for k, o in zip(n - low, off):
            cost[k] += steps != o
        price, best, back = price or max(STEP, 0.02 * len(near)), cost[0].copy(), []
        for row in cost[1:]:
            j = int(best.argmin())
            back.append(np.where(best <= best[j] + price, np.arange(len(steps)), j))
            best = np.minimum(best, best[j] + price) + row
        way = [int(best.argmin())]
        for b in reversed(back):
            way.append(int(b[way[-1]]))
        return near, low, steps[np.array(way[::-1])]

    def pair(self, near, low, way, j):
        """Two points on one ray, one just inside and one just outside of the number j at which the count parts from the numbers"""
        n, off, best = np.asarray(self.live.number)[self.node[near]], self.off()[near], None
        inner = near[(n < j) & (n >= j - 5) & (off == way[j - low - 1])]
        outer = near[(n >= j) & (n <= j + 4) & (off == way[j - low])]
        for q in inner:
            turn = self.angle[outer] - self.angle[q]
            far = np.abs(turn - np.round(turn)) * 8000 + 2 * np.abs(self.at[outer, 0] - self.at[q, 0]) + 20 * (np.asarray(self.live.number)[self.node[outer]] - np.asarray(self.live.number)[self.node[q]])
            k = int(far.argmin()) if len(far) else -1
            if k >= 0 and (best is None or far[k] < best[0]) and self.live.under(self.at[q]) and self.live.under(self.at[outer[k]]):
                best = far[k], q, outer[k]
        return best and best[1:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--at", type=float, nargs="*", default=[])
    ap.add_argument("--here", action="store_true")
    ap.add_argument("--questions", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    live = Live(a.run)
    points, rows = Points(live), []
    far = np.min([np.abs(points.at[:, 0] - h) for h in a.at] or [np.full(len(points.at), np.inf)], 0) > FAR
    low = int(np.percentile(live.number[:: max(1, len(live.number) // 100000)], 0.1))
    rows.append(dict(points=len(points.at), far=int(far.sum()), right=points.right(), right_far=points.right(far)))
    print(rows[0], flush=True)
    for h in a.at:
        done = set()
        while True:
            near, first, way = points.count(h)
            changes = [first + i for i in range(1, len(way)) if way[i] != way[i - 1] and first + i not in done]
            if not changes:
                break
            done.add(changes[-1])
            two = points.pair(near, first, way, changes[-1])
            if not two:
                continue
            n, count, t = np.asarray(live.number)[points.node[list(two)]], int(np.diff(points.want[list(two)])[0]), time.time()
            r = live.mark(points.at[list(two)], [0, count], all_round=not a.here)
            rows.append(dict(plane=h, winding=int(changes[-1]) - low + 1, count=count, numbers=int(n[1] - n[0]), seconds=round(time.time() - t, 1), changed=r["changed"], planes=r.get("planes"), torn=round(r["torn"]), cost=round(r["cost"]), right=points.right(), right_far=points.right(far)))
            print(rows[-1], flush=True)
    if a.questions:
        for q in tl_counts.questions(live):
            lines = tl_counts.heights(live, q)
            for some in (lines[len(lines) // 2 :][:1], lines) if lines else ():  # said of one height, and of all
                t, inner = time.time(), sorted(q["rows"])[len(q["rows"]) // 2]
                r = answer(live, q["more"], some, seconds=600)
                row = dict(names=q["names"], more=q["more"], inner=q["rows"][inner][0] - low + 1, outer=q["rows"][inner][1] - low + 1, planes=q["planes"], heights=len(some), seconds=round(time.time() - t, 1), stopped=r["stopped"])
                if not r["stopped"]:
                    row.update(changed=r["changed"], torn=round(r["torn"]), cost=round(r["cost"]), right=points.right())
                    live.undo()
                rows.append(row)
                print(row, flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rows, f)
    live.close()


if __name__ == "__main__":
    main()
