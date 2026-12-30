#!/usr/bin/env python3
"""PHerc0332: how far do the numbered fibres carry without a solver?  Part of TurnLinks, MIT licence.

    python3 no_solver.py NAME=WINDINGS [...] [--json OUT.json]

The same five rounds as remake_0332.py --part K: a fifth of the team's numbered training fibres is held back, and an unrolling
(WINDINGS: a folder with one tifxyz folder per winding) is corrected with the others. Here by simple rules. Every held-back point
takes over by how many windings the unrolling is off at given points:

  nearest    at the nearest given point on the same winding of the unrolling, less than half a turn away along the sheet
  three      at the nearest points there of three fibres: their median
  rings      one number for each winding of the unrolling and 9 mm of height: the median of the given points on this winding, or
             on the nearest one that has some
  anywhere   at the nearest given point in space

Printed is what docs/RESULTS.md has for TurnLinks: the points on a wrong winding, as a mean over the fibres, and the fibres that lie
mostly on a wrong one."""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import benchmark_0332 as B
from windings import Windings

MM = 0.0192  # a voxel of the points
ROUNDS, BAND = 5, 9.0


def constant(d):
    """The one number that is free for the whole unrolling, as in wrong_by() of benchmark_0332.py"""
    s = np.sort(d[np.isfinite(d)])
    many = np.searchsorted(s, s + 1, "right") - np.arange(len(s))
    begins = s[many == many.max()]
    return begins[len(begins) // 2] + 0.5


def carried(p, at, given, off, name):
    """For the points p, which the unrolling has at `at` (its windings, growing along the sheet): by how much it is off there, by every
    rule. given, off, name: the same of the given points, how much it is off at them, and their fibres"""
    q, there = given
    out = {rule: np.zeros(len(p)) for rule in ("nearest", "three", "rings", "anywhere")}
    for i in range(len(p)):
        far = np.linalg.norm(q - p[i], axis=1)
        out["anywhere"][i] = off[far.argmin()]
        if not np.isfinite(at[i]):
            continue
        sheet = np.flatnonzero(np.abs(there - at[i]) < 0.5)
        if len(sheet):
            order = sheet[np.argsort(far[sheet])]
            out["nearest"][i] = off[order[0]]
            _, first = np.unique(name[order], return_index=True)  # the nearest point of every fibre
            out["three"][i] = np.median(off[order[np.sort(first)[:3]]])
        band = np.abs(q[:, 0] - p[i, 0]) * MM < BAND / 2
        rings = np.abs(np.floor(there) - np.floor(at[i])) + (0 if not band.any() else np.where(band, 0, 1e6))
        out["rings"][i] = np.median(off[rings == rings.min()])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unrolling", nargs="+")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(os.path.join(HERE, "..", "..", "configs", "PHerc0332.json")) as f:
        about = json.load(f)
    p, want, name = B.numbered("train")
    fibres = np.unique(name)
    order, found = np.random.default_rng(29).permutation(len(fibres)), {}
    for who, _, folder in (u.partition("=") for u in a.unrolling):
        w = Windings(folder, about)
        at = w.ask(p)[0] + w.way(p)
        wrong = {}
        for k in range(ROUNDS):
            held = np.isin(name, fibres[order[k::ROUNDS]])
            off = at - want - constant((at - want)[~held])
            given = ~held & np.isfinite(off)
            rules = carried(p[held], at[held], (p[given], at[given]), np.round(off[given]), name[given])
            for rule, more in {"before": 0, **rules}.items():
                wrong.setdefault(rule, np.ones(len(p), bool))[held] = ~(np.abs(off[held] - more) <= 0.5 + 1e-9)
        print(f"{who}, {len(fibres)} fibres in {ROUNDS} rounds")
        found[who] = {}
        for rule, bad in wrong.items():
            share = np.array([bad[name == f].mean() for f in fibres])
            found[who][rule] = 100 * share.mean(), 100 * bad.mean(), int((share > 0.5).sum())
            print(f"  {rule:9s} {found[who][rule][0]:5.1f} % of the points on a wrong winding (of all points {found[who][rule][1]:.1f}), {found[who][rule][2]} fibres mostly", flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(found, f, indent=1)


if __name__ == "__main__":
    main()
