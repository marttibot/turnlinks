#!/usr/bin/env python3
"""PHerc0332: the benchmark on which the Vesuvius Challenge team measures its spiral fit, for any unrolling.  Part of TurnLinks, MIT licence.

    python3 benchmark_0332.py NAME=WINDINGS [...] [--json OUT.json]

The team has published how it measures its fits of this scroll, and the scores of eleven of them:
https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md . Its program asks the model of a fit. This one
asks the same four questions to the windings of any unrolling (WINDINGS: a folder with one tifxyz folder per winding):

  f025, f05     51 lines that people have traced in slices: share of the points within a quarter and half a winding of their
                line's median
  held patches  597 patches of sheet that the fits have not been given: share of their area that lies within 0.45 windings and
                57.6 um of one winding, the one at the middle column of the patch
  held fibres   22 fibres that the fits have not been given, 3,522 points with the number of their winding, counted through the
                whole scroll: share of the points on a wrong winding, as a mean over the fibres (the team's figure) and over all points

Between two surfaces the winding of a point is read off by its distances to both, along the normal of the sheet. The 57.6 um are
measured towards the core, as in the team's program. An unrolling may count its windings from any one, and its surfaces may run
through any layer of the sheet: so one constant is free for the whole scroll, and it is taken from the fibres that the team trains
its fits with, not from those held back. A point is on a wrong winding if it then lies half a winding or more from its number, or
has no surface on either side. (The team leaves points of the lines without a winding out; a fit has one everywhere. So for the
lines the shares are printed for the points with a surface alone, too.) What this program finds for the team's own fit FR20, and
what the team has published for it, are in docs/RESULTS.md.

The lines, the numbered points and the patches (24 MB) are fetched once from the team's server.
"""

import argparse
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import common as C
import eval_0332
from windings import Windings

UNIT = 19.192  # um: voxels in which everything is measured here
NEAR = 57.6 / UNIT  # six voxels of the scan at 9.6 um
PATCHES = "graph_patches/v1/band_graph_4000/"


def held_patches():
    """The patches that the team holds back: name, corners (z y x, voxels of 19.2 um) and the area by which it weighs them"""
    with open(C.cached(f"{eval_0332.BASE}fr20/results/s1/scores_trim.json", f"{eval_0332.DATA}/fr20_s1.json")) as f:
        area = {k: v["frozen_area"] for k, v in json.load(f)["held_patches"]["patches"].items()}
    folder = f"{eval_0332.DATA}/held_patches/"

    def get(name):
        for c in "zyx":
            path = f"{folder}{name}/{c}.tif"
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with urllib.request.urlopen(eval_0332.BASE + PATCHES + f"{name}/{c}.tif", timeout=60) as r, open(path + ".part", "wb") as f:
                    f.write(r.read())
                os.replace(path + ".part", path)
        x = np.stack([tifffile.imread(f"{folder}{name}/{c}.tif").astype(float) for c in "zyx"], -1)
        x[~((x > 0).all(-1) & np.isfinite(x).all(-1))] = np.nan
        return name, (x + 0.5) / 2 - 0.5, area[name]

    with ThreadPoolExecutor(3) as ex:
        return list(ex.map(get, sorted(area)))


def numbered(part):
    """The numbered points of the fibres that the team trains with ("train") or holds back ("held"): positions, windings (they grow
    along the sheet), fibres"""
    name = f"anchors_{part}_records.json"
    with open(C.cached(f"{eval_0332.BASE}anchors/{name}", f"{eval_0332.DATA}/{name}")) as f:
        q = json.load(f)
    return (np.array([v["p"][::-1] for v in q], float) + 0.5) / 2 - 0.5, np.array([v["w_cont"] for v in q]), np.array([v["source_fiber"] for v in q])


def lines(windings):
    """f025 and f05 of the 51 lines: points within a quarter, within half a winding of their line's median, points"""
    all_ = list(eval_0332.lines().values())
    p = np.concatenate(all_)
    p = (p + 0.5) / 8 - 0.5
    turn, _ = windings.ask(p)
    u = turn + windings.way(p)
    n, begin = np.zeros((len(all_), 4)), 0
    for i, line in enumerate(all_):
        k = slice(begin, begin + len(line))
        begin += len(line)
        along = np.unwrap(2 * np.pi * windings.u.angle(p[k])) / (2 * np.pi)
        t = u[k] - along  # the same all along one sheet
        there = np.isfinite(t)
        off = np.abs(t[there] - np.median(t[there])) if there.any() else np.zeros(0)
        n[i] = (off < 0.25).sum(), (off < 0.5).sum(), there.sum(), len(line)
    return n


def wrong_by(d, known):
    """Which points lie on a wrong winding. d: the windings of an unrolling less the numbers that they should have, NaN without a surface. known:
    the points from which the one constant is taken that is free for the whole scroll. A stretch of one winding that holds the most of them (the
    middle one, if several do); what lies outside of it is wrong"""
    s = np.sort(d[known & np.isfinite(d)])
    if not len(s):
        return np.ones(len(d), bool)
    many = np.searchsorted(s, s + 1, "right") - np.arange(len(s))
    begins = s[many == many.max()]
    return ~(np.abs(d - begins[len(begins) // 2] - 0.5) <= 0.5 + 1e-9)


def fibres(windings):
    """Points of the held fibres on a wrong winding: {fibre: (wrong, points)}"""
    (p, want, _), (q, held, name) = numbered("train"), numbered("held")
    p, want, known = np.concatenate([p, q]), np.concatenate([want, held]), np.arange(len(p) + len(q)) < len(p)
    wrong = wrong_by(windings.ask(p)[0] + windings.way(p) - want, known)[~known]
    return {str(f): (int(wrong[name == f].sum()), int((name == f).sum())) for f in np.unique(name)}


def patches(windings):
    """For every held patch the share of its cells that lie on one winding, and the area by which the team weighs it"""
    found, middle, cells = held_patches(), [], []
    for _, x, _ in found:
        m = (x[:-1, :-1] + x[:-1, 1:] + x[1:, :-1] + x[1:, 1:]) / 4
        i, j = np.nonzero(np.isfinite(m[..., 0]))
        middle.append(m[i, j])
        cells.append((i, j))
    p = np.concatenate(middle)
    turn, far = windings.ask(p)
    u = turn + windings.way(p)
    angle = windings.u.angle(p)
    out, begin = [], 0
    for (_, _, area), (i, j) in zip(found, cells):
        k = slice(begin, begin + len(i))
        begin += len(i)
        if not len(i):
            out.append((0, 0, area))
            continue
        grid = np.full((i.max() + 1, j.max() + 1), -1)
        grid[i, j] = np.arange(len(i))
        columns = np.unique(j)
        column = columns[len(columns) // 2]
        rows = np.flatnonzero(grid[:, column] >= 0)
        begin_at = grid[rows[len(rows) // 2], column]
        along, a = np.full(len(i), np.nan), angle[k]  # the angle without jumps, from the middle of the patch
        along[begin_at], queue = a[begin_at], [begin_at]
        for q in queue:
            for di, dj in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                y, x = i[q] + di, j[q] + dj
                if 0 <= y < grid.shape[0] and 0 <= x < grid.shape[1] and grid[y, x] >= 0 and np.isnan(along[grid[y, x]]):
                    r = grid[y, x]
                    along[r] = along[q] + (a[r] - along[q]) - np.round(a[r] - along[q])
                    queue.append(r)
        t = u[k] - along + a[begin_at] - windings.way(p[k][begin_at][None])[0]  # whole on the surfaces
        some = t[(j == column) & np.isfinite(t)]
        if not len(some):
            out.append((0, len(i), area))
            continue
        aim = np.round(np.median(some))
        good = (np.abs(t - aim) <= 0.45) & (far[k] <= NEAR)
        out.append((int(good.sum()), len(i), area))
    return np.array(out, float)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unrolling", nargs="+", metavar="NAME=WINDINGS", help="with @UM at the end: the voxel size of its positions, where the files do not say it")
    ap.add_argument("--json")
    a = ap.parse_args()
    report = {}
    with open(os.path.join(HERE, "..", "..", "configs", "PHerc0332.json")) as f:
        about = json.load(f)
    for q in a.unrolling:
        name, _, folder = q.partition("=")
        w = Windings(folder, about)
        n = lines(w)
        f = fibres(w)
        s = patches(w)
        wrong, points = np.array(list(f.values())).T
        r = {
            "f025": n[:, 0].sum() / n[:, 3].sum(),
            "f05": n[:, 1].sum() / n[:, 3].sum(),
            "covered": n[:, 2].sum() / n[:, 3].sum(),
            "held_patches": (s[:, 0] / np.maximum(s[:, 1], 1) * s[:, 2]).sum() / s[:, 2].sum(),
            "held_fibre_off": (wrong / points).mean(),
            "held_fibre_off_points": wrong.sum() / points.sum(),
            "per_line": (n[:, :2] / n[:, 3:]).round(5).tolist(),
            "per_fibre": f,
        }
        report[name] = r
        print(
            f"{name:14s} f025 {100 * r['f025']:.1f}  f05 {100 * r['f05']:.1f}  held patches {100 * r['held_patches']:.1f}  "
            f"held fibre off {100 * r['held_fibre_off']:.1f} (of all points {100 * r['held_fibre_off_points']:.1f})\n"
            f"{'':14s} lines, only where there is a surface: f025 {100 * r['f025'] / r['covered']:.1f}  f05 {100 * r['f05'] / r['covered']:.1f}  (none at {100 * (1 - r['covered']):.1f} % of the points)",
            flush=True,
        )
    if a.json:
        with open(a.json, "w") as f:
            json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
