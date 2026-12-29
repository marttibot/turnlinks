#!/usr/bin/env python3
"""Fibres that people have traced, on the closed windings of any unrolling.  Part of TurnLinks, MIT licence.

    python3 along.py RUN FIBRES NAME=WINDINGS [...] [--json OUT.json]

RUN: a run or a config of the scroll (its axis, its scan, which way it turns). FIBRES as for traced.py. WINDINGS: a folder with one
tifxyz folder per winding; @UM at its end gives the voxel size of its positions, where the files do not say it.

A fibre that runs round the scroll lies on the front of one sheet, however often it goes round. So all of it should lie on one winding
of the unrolling. At a point every half millimetre this looks for the surface that is nearest along the normal of the sheet. The
winding on which most of a fibre lies is its own. Then: how many millimetres of all fibres lie on their own winding, how many on
another one (stretches of two millimetres or more), and where is no surface at all (none within half the way to the next sheet)? In
contrast to traced.py this does not ask whether a piece of sheet was detected there. Fibres along the scroll lie on the back of their
sheet, nearly as close to the front of the next one, and are counted apart."""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import vesdata
from tl_marks import way_of

import traced
from windings import Windings, unit_of

STEP, SHORT = 0.5, 4  # mm from point to point; points on another winding that count
LONG = 20  # steps: fibres of a centimetre or more


def follow(windings, lines):
    """For every line the winding at each of its points, counted along the sheet without a cut, less that of the line; NaN: no surface"""
    p = np.concatenate(lines).astype(float)
    turn, _, own = windings.ask(p, nearest=True)
    whole = np.where(np.abs(turn - own) <= 0.5, own, np.nan) + windings.way(p)  # half the way to the next sheet, whether that has a surface or not
    angle, out, begin = windings.u.angle(p), [], 0
    for line in lines:
        k = slice(begin, begin + len(line))
        begin += len(line)
        a = np.unwrap(2 * np.pi * angle[k]) / (2 * np.pi)
        level = whole[k] - a
        there = np.isfinite(level)
        if there.any():
            level -= level[there][0]
            level = np.where(there, np.round(level), np.nan)
            value, many = np.unique(level[there], return_counts=True)
            level -= value[many.argmax()]
        out.append(level)
    return out


def count(levels):
    """Millimetres on the own winding, on another one, without a surface; changes from one to the other; long fibres, and those of
    them that never leave their winding (and have a surface on half of their way or more)"""
    own = other = none = changes = long = whole = 0
    for level in levels:
        there = np.isfinite(level)
        off = there & (level != 0)
        edge = np.flatnonzero(np.diff(np.r_[False, off, False].astype(int)))
        stretches = [(a, b) for a, b in zip(edge[::2], edge[1::2]) if b - a >= SHORT]
        away = sum(b - a for a, b in stretches)
        own, other, none = own + there.sum() - away, other + away, none + (~there).sum()
        if len(level) > LONG:
            long, whole = long + 1, whole + (not stretches and 2 * there.sum() >= len(level))
        changes += len(stretches)
    return {"own": own * STEP, "other": other * STEP, "none": none * STEP, "places": changes, "long": long, "whole": whole}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres")
    ap.add_argument("unrolling", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.run + "/run.json" if os.path.isdir(a.run) else a.run) as f:
        about = json.load(f)
    low, high = about.get("z0", 0) + 2, about.get("z1", 1e9) - 2
    lines = {"round": [], "along": []}
    for f in traced.fibres_in(a.fibres, about):
        p, lift = way_of(f, vesdata.voxel_um(about), unit_of(about))
        p = p[(p[:, 0] >= low) & (p[:, 0] < high)]
        if len(p) > 1:
            lines["along" if lift > 1 else "round"].append(p)
    report = {}
    for q in a.unrolling:
        name, _, folder = q.partition("=")
        w = Windings(folder, about)
        report[name] = {}
        for kind, some in lines.items():
            r = report[name][kind] = dict(count(follow(w, some)), fibres=len(some), mm=sum(map(len, some)) * STEP) if some else None
            if r:
                print(
                    f"{name:14s} {len(some):4d} fibres {'round the scroll' if kind == 'round' else 'along the scroll'}, {r['mm'] / 1000:.1f} m: "
                    f"{100 * r['own'] / r['mm']:.1f} % on their winding, {100 * r['other'] / r['mm']:.1f} % on another ({r['other']:.0f} mm, {r['places']} places), "
                    f"{100 * r['none'] / r['mm']:.1f} % without a surface; {r['whole']} of {r['long']} long ones never leave it",
                    flush=True,
                )
    if a.json:
        with open(a.json, "w") as f:
            json.dump(report, f, indent=1, default=float)


if __name__ == "__main__":
    main()
