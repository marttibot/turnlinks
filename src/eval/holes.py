#!/usr/bin/env python3
"""How far can the surfaces be trusted where no sheet was detected?  Part of TurnLinks, MIT licence.

    python3 holes.py RUN [--mm 0.5,1,2,3] [--count 20] [--threads 2] [--json FILE]

Takes the detected sheets out of round holes and lays the field of tl_surfaces.py through the rest. The sheets that were
taken out then say on which turn the field puts them: right, one turn off, further off. Every second hole goes through all
turns, the others through one turn only, so that its neighbours are still there. --mm: radius of the holes; --count: holes
of every size and kind. Only sheets count whose number fits to those around them before (closer than a quarter of a turn).
"""

import argparse
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import tl_surfaces as T

ALL = -9999


class WithHoles(T.Points):
    """The points of a run without those in the holes. centre, radius in voxels; turn: the only one with this hole, or ALL"""

    def __init__(self, folder, roll, centre, radius, turn):
        self.tree, self.radius, self.turn, self.hidden = cKDTree(centre), radius, turn, {}
        super().__init__(folder, roll)

    def load(self, i, every=1):
        p, normal, number, piece = super().load(i, every)
        far, hole = self.tree.query(p, distance_upper_bound=self.radius.max())
        gone = np.isfinite(far)
        h = hole[gone]
        gone[gone] = (far[gone] < self.radius[h]) & ((self.turn[h] == ALL) | (self.turn[h] == number[gone]))
        if every == 1 or i not in self.hidden:
            value = number[gone] + self.roll.sense * self.roll.part(p[gone].astype(float))
            self.hidden[i] = p[gone], value.astype(np.float32), hole[gone]
        return p[~gone], normal[~gone], number[~gone], piece[~gone]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--mm", default="0.5,1,2,3")
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--json")
    a = ap.parse_args()
    T.library(a.threads)
    roll, cell = T.Roll(a.run), [12.0, 6.0, 6.0]
    voxel = roll.um * roll.ratio / 1000  # mm
    points = T.Points(a.run, roll)
    cover = T.Cover(points.sample[0])
    whole, _, shares = T.lay_field(roll, points, cover, cell, print)
    print("all sheets are there: points within a quarter, a half, one and a half of a turn", shares)

    p, wanted, _ = points.sample
    sizes, rng = [float(v) for v in a.mm.split(",")], np.random.default_rng(1)
    order, centre, radius, turn = rng.permutation(len(p))[:200000], [], [], []
    order = order[np.abs(whole.at(p[order]) - wanted[order]) < 0.25]
    for r in sorted(sizes * 2 * a.count, reverse=True):
        for n, i in enumerate(order):  # the first place that is far enough from the other holes
            if not centre or (np.linalg.norm(np.array(centre) - p[i], axis=1) > np.array(radius) + r / voxel + 60).all():
                centre.append(p[i].astype(float))
                radius.append(r / voxel)
                turn.append(ALL if len(turn) % 2 else round(float(wanted[i] - roll.sense * roll.part(p[i].astype(float)))))
                order = order[n + 1 :]
                break
        else:
            print(f"no room for more holes of {r} mm")
            break
    centre, radius, turn = np.array(centre), np.array(radius), np.array(turn)
    less = WithHoles(a.run, roll, centre, radius, turn)
    field, _, _ = T.lay_field(roll, less, cover, cell, print)
    q, wanted, hole = (np.concatenate(v) for v in zip(*less.hidden.values()))
    fits = np.abs(whole.at(q) - wanted) < 0.25
    hole, off = hole[fits], np.abs(field.at(q[fits]) - wanted[fits])
    report = []
    for one in (True, False):
        for r in sizes:
            these = ((turn != ALL) == one) & np.isclose(radius, r / voxel)
            e = off[these[hole]]
            if len(e):
                line = dict(hole="in one turn" if one else "through all turns", radius_mm=r, holes=int(these.sum()), sheets_points=len(e))
                line.update(right=float((e < 0.5).mean()), one_off=float(((e >= 0.5) & (e < 1.5)).mean()), median_off=float(np.median(e)))
                report.append(line)
                print(
                    f"{line['hole']:18s} radius {r:g} mm, {line['holes']:3d} holes, {len(e):8d} points: right turn {100 * line['right']:5.1f} %, "
                    f"one off {100 * line['one_off']:4.1f} %, median error {line['median_off']:.2f} of a turn"
                )
    if a.json:
        with open(a.json, "w") as f:
            json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
