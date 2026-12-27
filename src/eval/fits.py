#!/usr/bin/env python3
"""Scroll 1: the tests that others use for their spiral fits, for surfaces and numbers of any origin.
Part of TurnLinks, MIT licence.

    python3 fits.py CONFIG MARKS NAME=RESULT[:CUT] ... [--heights 8500:17000] [--lines 9900:10900,13400:14400] [--json OUT.json]

MARKS is the folder of `handmade.py fetch`; what this test needs besides is fetched into it (3 MB). RESULT and CUT as there.
--heights are planes of the 9.6 um level, as in the spiral fit. 8500:17000 is the part of the scroll on which
vesuvius-windsync (https://github.com/mevlanayalcin/vesuvius-windsync, scripts/eval_spiral_checkpoint.py) measures fits that
were made without annotation. Five questions, with the same marks and the same pairs of them:
- relative windings: two marks on one line across the sheets. How many turns lie between them?
- absolute windings: marks with the number of the team's winding. Is the number right, with one constant for all?
- same winding: two marks that people have put on one winding. Do they have the same number?
- evaluation fibres: fibres that the team keeps for tests. How often does the number change on the way along a fibre?
- verified patches: 500 of the 22,563, every 45th in the order of their names. A place counts if it lies on the turn on
  which most of the patch lies, and at most 58 um (6 voxels of the fit) from that surface. This is the strict measure of the
  team's satisfaction_metrics.py, but for one thing: there the place must also lie within 0.45 spacings of the turn; here
  the turn must be the nearest one.
Marks without a surface near them have no number; the table says how many have one. Patches without one count as wrong.

--lines are heights in which every single mark is asked by the team's own rule (get_unattached_pcl_satisfied_counts in
satisfaction_metrics.py): the marks of one line belong together, and the winding of the line is the median of its marks. A
mark is right if it lies within 0.45 windings of that winding and at most 58 um (6 voxels of the fit) from its surface.
9900:10900 and 13400:14400 are the two parts of the scroll in which OneSheet (https://github.com/praysimanjuntak/onesheet,
docs/unwrapping.md) scores the team's fit in this way, with and without patches that people have checked. Three kinds of
lines: arcs along one winding, fibres, and lines across the windings. Marks without a number count as wrong.
"""

import argparse
import concurrent.futures
import json
import os
import sys
import urllib.parse
import xml.etree.ElementTree as xml

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handmade as H
from common import S3, fetch

STEP, LEAST = 25, 200.0  # every 25th point of a fibre; fibres shorter than 200 voxels (9.6 um) are left out
NEAR = 3.0  # voxels of the surface level, 58 um: so far may a place of a patch be from its surface


def fibre_points(folder):
    """The evaluation fibres, every 25th point: positions (level-2 voxels, x y z) and the number of the fibre."""
    path = os.path.join(folder, "eval_fibers.npz")
    if not os.path.exists(path):
        prefix = H.INPUTS[len(S3) :] + "eval_fibers/"
        page = xml.fromstring(fetch(S3 + "?" + urllib.parse.urlencode({"list-type": "2", "prefix": prefix})))
        space = page.tag.split("}")[0] + "}"
        keys = sorted(q.findtext(space + "Key") for q in page.iter(space + "Contents"))
        with concurrent.futures.ThreadPoolExecutor(16) as pool:
            files = list(pool.map(lambda k: json.loads(fetch(S3 + urllib.parse.quote(k))), [k for k in keys if k.endswith(".json")]))
        lines = [np.array(f.get("line_points", []), float).reshape(-1, 3)[::STEP] * 0.25 for f in files if len(f.get("line_points", [])) >= STEP]
        np.savez_compressed(path, points=np.concatenate(lines).astype(np.float32), fibre=np.repeat(np.arange(len(lines)), [len(p) for p in lines]))
    d = np.load(path)
    return d["points"], d["fibre"]


def collections(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(fetch(H.INPUTS + name))
    with open(path) as f:
        return [list(c["points"].values()) for c in json.load(f)["collections"].values()]


def pairs_of(groups, low, high):
    """All pairs of marks within a group that lie in the band: positions and the difference of their given numbers."""
    a, b, given = [], [], []
    for points in groups:
        p = [q for q in points if low <= q["p"][2] < high]
        i, j = np.triu_indices(len(p), 1)
        if len(i):
            xyz = np.array([q["p"] for q in p], float)
            a.append(xyz[i])
            b.append(xyz[j])
            w = np.array([q["wind_a"] or 0 for q in p], float)
            given.append(w[j] - w[i])
    return H.to_voxels(np.concatenate(a)), H.to_voxels(np.concatenate(b)), np.concatenate(given)


class Result:
    def __init__(self, text, core, sense):
        self.name, self.result = H.open_result(text)
        self.core, self.sense = core, sense

    def numbers(self, *groups):
        """For every group of points their numbers and angles round the core; the number is NaN where there is none.
        All are asked at once, because the surfaces are read once for every call. A field gives a number with its fraction,
        as a fit does; the tests round differences of numbers, not the numbers."""
        points = np.concatenate(groups)
        n = self.result.at(points.astype(np.float32))[0].astype(float)
        n[n == H.NONE] = np.nan
        n = getattr(self.result, "turn", n)
        self.height = self.result.height
        t, ends = H.turns_round(self.core, points), np.cumsum([0] + [len(g) for g in groups])
        return [(n[i:j], t[i:j]) for i, j in zip(ends[:-1], ends[1:])]

    def change(self, na, ta, nb, tb):
        """How many turns further out b lies than a, the shorter way round the core."""
        cut = self.result.cut / 360
        rounds = np.round(tb - ta)  # the angle of b, continued from a, is tb - rounds
        return nb - na - self.sense * (np.floor(tb - cut) - rounds - np.floor(ta - cut))


def marks(folder, low, high):
    """The positions of all tests, and what belongs to them."""
    a, b, given = pairs_of(collections(folder, "relative_windings.json"), low, high)
    p = [q for c in collections(folder, "abs_winding.json") for q in c if low <= q["p"][2] < high]
    absolute = H.to_voxels([q["p"] for q in p]), np.array([q["wind_a"] for q in p], float)
    c, d, _ = pairs_of(collections(folder, "same_windings.json"), low, high)
    xyz, fibre = fibre_points(folder)
    use = (xyz[:, 2] >= low) & (xyz[:, 2] < high)
    fibres = xyz[use], fibre[use]
    f = np.load(os.path.join(folder, "patches.npz"))
    chosen = np.argsort(f["names"])[np.linspace(0, len(f["names"]) - 1, 500, dtype=int)]
    patch, z = f["patch"], f["points"][:, 0] * 2 + 0.5
    use = np.flatnonzero(np.isin(patch, chosen) & (z >= low) & (z < high))
    use = use[np.lexsort((f["column"][use], f["row"][use], patch[use]))]
    n = len(f["names"])
    inside = np.bincount(patch[use], minlength=n) / np.maximum(np.bincount(patch, minlength=n), 1)
    patches = dict(points=f["points"][use].astype(float), cm2=f["area"] * inside)  # the area within the heights
    patches.update({k: f[k][use].astype(np.int64) for k in ("patch", "row", "column")})
    return dict(relative=(a, b, given), absolute=absolute, same=(c, d), fibres=fibres, patches=patches)


def lines(folder, low, high):
    """The marks between two heights, by kind of line: positions, the number of the line, the given winding."""
    out = {}
    for name, file in (("arcs", "same_windings.json"), ("across", "relative_windings.json")):
        rows = []
        for k, points in enumerate(collections(folder, file)):
            p = [q for q in points if low <= q["p"][2] < high]
            rows += [(k, *q["p"], 0.0 if name == "arcs" else q["wind_a"] or 0.0) for q in p if len(p) > 1]
        rows = np.array(rows, float).reshape(-1, 5)
        out[name] = H.to_voxels(rows[:, 1:4]), rows[:, 0].astype(int), rows[:, 4]
    xyz, fibre = fibre_points(folder)
    use = (xyz[:, 2] >= low) & (xyz[:, 2] < high)
    out["fibres"] = H.to_voxels(xyz[use]), fibre[use], np.zeros(use.sum())
    return out


def by_the_rule(r, kinds):
    """On what share of its marks is every kind of line kept on the right winding, and near enough to it? "alone": without the
    distance. The distance is measured at right angles to the winding; the team's code measures it to the place of the winding
    at the same angle, which is never nearer."""
    asked, start, out = r.numbers(*[m[0] for m in kinds.values()]), 0, {}
    for (name, (points, line, given)), (n, t) in zip(kinds.items(), asked):
        height, start = r.height[start : start + len(points)], start + len(points)
        right, alone = np.zeros(len(points), bool), np.zeros(len(points), bool)
        for k in np.unique(line):
            q = np.flatnonzero(line == k)
            angle = t[q].copy()
            for i in range(1, len(q)):  # followed from mark to mark, the shorter way round the core
                angle[i] -= np.round(angle[i] - angle[i - 1])
            value = n[q] - r.sense * np.floor(angle - r.result.cut / 360) - given[q]
            if np.isfinite(value).any():
                off = np.abs(value - np.round(np.nanmedian(value)))
                alone[q] = np.nan_to_num(off, nan=9) <= 0.45
                right[q] = alone[q] & (height[q] <= NEAR)
        out[name] = dict(lines=len(np.unique(line)), marks=len(points), right=float(right.mean()), alone=float(alone.mean()))
    return out


def one_angle(points, patch, part, angle):
    """Parts of a patch that do not hang together in its grid: their angles are joined at the place where they come nearest
    to the largest part, so that every patch can be asked for one number."""
    angle, first = angle.copy(), np.unique(patch, return_index=True)[1]
    for a, b in zip(first, np.append(first[1:], len(patch))):
        names, size = np.unique(part[a:b], return_counts=True)
        if len(names) == 1:
            continue
        main = a + np.flatnonzero(part[a:b] == names[size.argmax()])
        tree = cKDTree(points[main])
        for k in names[names != names[size.argmax()]]:
            q = a + np.flatnonzero(part[a:b] == k)
            d, j = tree.query(points[q])
            i = d.argmin()
            angle[q] -= np.round(angle[q[i]] - angle[main[j[i]]])
    return angle


def measure(r, m):
    ask = [*m["relative"][:2], m["absolute"][0], *m["same"], H.to_voxels(m["fibres"][0]), m["patches"]["points"]]
    (na, ta), (nb, tb), (n0, t0), (nc, tc), (nd, td), (nf, tf), (ns, tp) = r.numbers(*ask)
    out = {}
    # two marks on one line across the sheets
    e = r.change(na, ta, nb, tb) - m["relative"][2]
    ok = np.isfinite(e)
    right, near = float((np.round(e[ok]) == 0).mean()), float((abs(np.round(e[ok])) <= 1).mean())
    out["relative"] = dict(pairs=len(e), have=int(ok.sum()), right=right, near=near, error=float(abs(e[ok]).mean()))
    # marks with absolute numbers; the turns of the team change at +x of the core
    n = n0 - r.sense * (np.floor(t0 - r.result.cut / 360) - np.floor(t0))
    ok = np.isfinite(n)
    e = n[ok] - m["absolute"][1][ok]
    e -= np.round(np.median(e))
    out["absolute"] = dict(points=len(n), have=int(ok.sum()), right=float((np.round(e) == 0).mean()), error=float(abs(e).mean()))
    # marks on one winding
    e = r.change(nc, tc, nd, td)
    ok = np.isfinite(e)
    out["same"] = dict(pairs=len(e), have=int(ok.sum()), same=float((np.round(e[ok]) == 0).mean()), error=float(abs(e[ok]).mean()))
    # along the evaluation fibres
    xyz, fibre = m["fibres"]
    length, changes, whole, drift = 0.0, 0, [], []
    for i in np.unique(fibre):
        q = np.flatnonzero((fibre == i) & np.isfinite(nf))
        way = np.linalg.norm(np.diff(xyz[q], axis=0), axis=1).sum() if len(q) >= 5 else 0
        if way <= LEAST:
            continue
        d = r.change(nf[q[:-1]], tf[q[:-1]], nf[q[1:]], tf[q[1:]])
        length, changes = length + way / 1000, changes + int((np.round(d) != 0).sum())
        whole.append(bool((np.round(d) == 0).all()))
        drift.append(abs(d.sum()) / (way / 1000))
    have = int(np.isfinite(nf).sum())
    out["fibres"] = dict(fibres=len(whole), points=len(nf), have=have, changes=changes / length, clean=float(np.mean(whole)), drift=float(np.median(drift)))
    # verified patches: on how much of its area does a patch lie on its commonest turn?
    q = m["patches"]
    part, angle = H.follow(q["patch"], q["row"], q["column"], tp, 24)  # the angle, followed along the patch
    angle = one_angle(q["points"], q["patch"], part, angle)
    ns[r.height[-len(ns) :] > NEAR] = np.nan
    s = H.sheet_number(np.where(np.isfinite(ns), np.round(ns), H.NONE), angle, r.result.cut, r.sense)
    ok = np.isfinite(s)
    key, count = np.unique(q["patch"][ok] * 65536 + (s[ok] + 32768).astype(np.int64), return_counts=True)
    on = np.zeros(len(q["cm2"]))
    np.maximum.at(on, key // 65536, count)
    size = np.bincount(q["patch"], minlength=len(q["cm2"]))
    there = size > 0
    out["patches"] = dict(patches=int(there.sum()), cm2=float(q["cm2"][there].sum()), right=float((q["cm2"][there] * on[there] / size[there]).sum() / q["cm2"][there].sum()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("marks")
    ap.add_argument("results", nargs="+", metavar="NAME=RESULT[:CUT]")
    ap.add_argument("--heights", default="8500:17000")
    ap.add_argument("--lines", help="also this test, in these heights")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    core = np.array([[c[0], c[-2], c[-1]] for c in cfg["core"]], float)
    low, high = (float(v) for v in a.heights.split(":"))
    given, out = marks(a.marks, low, high), {}
    for text in a.results:
        r = Result(text, core, cfg["chirality"])
        out[r.name] = m = measure(r, given)
        q = m["relative"]
        print(f"{r.name}\n  two marks on a line: {q['have']} of {q['pairs']} pairs, right {100 * q['right']:.1f} %, within one {100 * q['near']:.1f} %, mean error {q['error']:.3f}")
        q = m["absolute"]
        print(f"  absolute windings: {q['have']} of {q['points']} marks, right {100 * q['right']:.1f} %, mean error {q['error']:.3f}")
        q = m["same"]
        print(f"  marks on one winding: {q['have']} of {q['pairs']} pairs, same number {100 * q['same']:.1f} %, mean difference {q['error']:.3f}")
        q = m["fibres"]
        print(f"  {q['fibres']} fibres: {q['changes']:.2f} changes of the number per 1000 voxels, {100 * q['clean']:.1f} % without any, drift {q['drift']:.3f} per 1000 voxels (points with a number {100 * q['have'] / q['points']:.1f} %)")
        q = m["patches"]
        print(f"  {q['patches']} patches, {q['cm2']:.0f} cm2: on the right turn and at most 58 um away {100 * q['right']:.1f} %", flush=True)
        for band in a.lines.split(",") if a.lines else []:
            m["lines " + band] = q = by_the_rule(r, lines(a.marks, *map(float, band.split(":"))))
            words = ", ".join(f"{100 * v['right']:.1f} % on {v['lines']} {k} ({v['marks']} marks)" for k, v in q.items())
            print(f"  heights {band}, marks on the right winding by the team's rule: {words}", flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, default=float)


if __name__ == "__main__":
    main()
