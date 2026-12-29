#!/usr/bin/env python3
"""Scroll 1 against what people have marked in it.  Part of TurnLinks, MIT licence.

    python3 handmade.py fetch FOLDER                             reads 4 GB, keeps 0.3 GB
    python3 handmade.py score CONFIG FOLDER NAME=RESULT[:CUT] ... [--json OUT.json] [--common]
                              [--papyrus INNER:OUTER,INNER:OUTER] [--csv OUT.csv] [--part 1:2]

The team publishes the inputs of its spiral fit of PHercParis4. They come from people, or were checked by them:
- lines across the sheets, on which every sheet that is crossed has a number (relative_windings.json, abs_winding.json),
- 22,563 verified patches of surface. Each lies on one sheet. The 702 large ones are up to 454 cm2, many of them are
  narrow ribbons around fibres that were traced by hand over many centimetres.

RESULT is a folder with the numbers of a run (solve.json, .sl, .lab), a folder with one tifxyz per turn, named w+012,
w-003 ..., or the field.npz of our surfaces, which has a number at every place. CUT is the angle in degrees at which the numbers step to the next turn; it is read from the run or from the
meta.json of our surfaces. For surfaces of others give any (0): their turns begin where they begin, and may run on past the place where the
next one begins; the number of every vertex is then counted from CUT.
RUN@WITNESS asks for the numbers that another unrolling gives to the pieces of sheet of a run (turnlinks.py witness).

Four questions, none of which needs to know the absolute turn:
1. Lines. From one marked sheet to the next, does the number rise by one? Between any two marks of one line, near or far,
   is the number of turns right? On how many long lines has every sheet the right number?
2. Patches. Does a patch lie on one turn? Its commonest number is taken as right.
3. Patches on top of each other are different sheets. Where the next one is only 86 to 144 um away there is no room for
   another sheet between the two, and the number must rise by exactly one. The same number means a lost turn.
4. --papyrus=-50:-15,20:60. Two parts of the roll, given by the turns of the first result, for example the inside and the
   rim. How many turns lie between two verified sheets, for the same papyrus between them? The CT says how much papyrus
   it is ("air_level" and "sheet_mass" of the configuration). A count that is right inside and lower near the rim loses
   turns there.

A point has a number if a surface or a numbered piece of sheet lies within 63 um of it, measured along the normal.

--csv writes on which turn every verified patch lies in the first result, in the numbers of the team (whose turns begin at
+x of the core; the constant between their numbers and ours comes from the lines with absolute numbers).
"""

import argparse
import concurrent.futures
import glob
import io
import json
import os
import sys

import numba
import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import papyrus_per_turn
import tl_surfaces
import tl_witness
import vesdata
from common import S3, fetch

INPUTS = S3 + "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/"
LINES = ("relative_windings.json", "abs_winding.json")
UM = 19.2  # of a voxel of the surface level; positions below are in these voxels, z y x
REACH, BESIDE = 3.3, 14.0  # a surface counts within this distance along the normal, a vertex within this one beside it
NEAR, FAR, NEXT = 4.5, 7.5, 22.0  # voxels: two sheets that touch, and the furthest next sheet that is looked at
NONE = -(2**15)


# ------------------------------------------------------------------ the inputs
def to_voxels(xyz):
    """Level-2 voxels of the scan, x y z, to voxels of the surface level, z y x."""
    return (np.asarray(xyz, float).reshape(-1, 3)[:, ::-1] + 0.5) / 2 - 0.5


absolute = set()  # names of the lines whose numbers are those of the team's windings


def load_lines(folder, files=LINES, part=(0, 1)):
    """[(name, points, numbers written by the annotator)], ordered from the core outward. part: the k-th of every n"""
    out = []
    for name in files:
        with open(os.path.join(folder, name)) as f:
            for c in list(json.load(f)["collections"].values())[part[0] :: part[1]]:
                p = [q for q in c["points"].values() if q["wind_a"] is not None]
                p.sort(key=lambda q: q["wind_a"])
                if len(p) > 1:
                    title = c["name"] + (" (absolute)" if c["metadata"].get("winding_is_absolute") else "")
                    if title != c["name"]:
                        absolute.add(title)
                    out.append((title, to_voxels([q["p"] for q in p]), np.array([q["wind_a"] for q in p])))
    return out


def read_patch(name):
    """Points, rows, columns of one patch, its area in cm2, and whether it is a large one (every second vertex)."""
    url = INPUTS + "verified_patches/" + name + "/"
    x, y, z = (tifffile.imread(io.BytesIO(fetch(url + c + ".tif"))).astype(np.float32) for c in "xyz")
    meta, large, there = json.loads(fetch(url + "meta.json")), not name.startswith("band-seed"), (x > 0) & (z > 0)
    if large:
        mask = fetch(url + "mask.tif")
        if mask is not None:
            there &= tifffile.imread(io.BytesIO(mask)) > 0
        there[1::2] = there[:, 1::2] = False
    else:  # every third point is enough
        keep = np.zeros(there.size, bool)
        keep[np.flatnonzero(there)[::3]] = True
        there = keep.reshape(there.shape)
    r, c = np.nonzero(there)
    points = to_voxels(np.stack([x[there], y[there], z[there]], 1))
    return points.astype(np.float32), r.astype(np.int32), c.astype(np.int32), float(meta.get("area_cm2", 0)), large


def patch_names():
    names, token = [], None
    import urllib.parse
    import xml.etree.ElementTree as xml

    prefix = INPUTS[len(S3) :] + "verified_patches/"
    while True:
        ask = {"list-type": "2", "prefix": prefix, "delimiter": "/"}
        if token:
            ask["continuation-token"] = token
        page = xml.fromstring(fetch(S3 + "?" + urllib.parse.urlencode(ask)))
        space = page.tag.split("}")[0] + "}"
        names += [q.find(space + "Prefix").text[len(prefix) : -1] for q in page.iter(space + "CommonPrefixes")]
        token = page.findtext(space + "NextContinuationToken")
        if not token:
            return sorted(names, key=lambda n: (n.startswith("band-seed"), n))


def get(folder, threads=32):
    os.makedirs(folder, exist_ok=True)
    for name in (*LINES, "same_windings.json"):  # the last one: points along one sheet, for tl_marks.py
        with open(os.path.join(folder, name), "wb") as f:
            f.write(fetch(INPUTS + name))
    names, parts = patch_names(), []
    large = sum(not n.startswith("band-seed") for n in names)
    for some, many in ((names[:large], 6), (names[large:], threads)):
        with concurrent.futures.ThreadPoolExecutor(many) as pool:
            for k, p in enumerate(pool.map(read_patch, some)):
                parts.append(p)
                if k % 2000 == 0:
                    print(f"  {len(parts)} of {len(names)} patches", flush=True)
    count = [len(p[0]) for p in parts]
    np.savez(
        os.path.join(folder, "patches.npz"),
        points=np.concatenate([p[0] for p in parts]),
        row=np.concatenate([p[1] for p in parts]),
        column=np.concatenate([p[2] for p in parts]),
        patch=np.repeat(np.arange(len(parts), dtype=np.int32), count),
        area=np.array([p[3] for p in parts], np.float32),
        large=np.array([p[4] for p in parts]),
        names=np.array(names),
    )
    print(f"{len(parts)} patches, {sum(count)} points, {sum(p[3] for p in parts):.0f} cm2")


# ------------------------------------------------------------------ numbers at the points
def nearest(tree, points, normals, query, reach):
    """Index of the surface point under every query point, and its distance along the normal (99 = none)."""
    far, k = np.hypot(reach, REACH) + 1.5, min(10, tree.n)
    best, height = np.zeros(len(query), np.int64), np.full(len(query), 99.0, np.float32)
    for q in np.array_split(np.arange(len(query)), max(1, len(query) // 200000)):
        d, j = tree.query(query[q], k=k, distance_upper_bound=far)
        ok, j = np.isfinite(d), np.where(np.isfinite(d), j, 0)
        way = query[q][:, None] - points[j]
        h = np.abs((way * normals[j]).sum(2))
        beside = np.sqrt(np.maximum((way * way).sum(2) - h * h, 0))
        cost = np.where(ok & (beside < reach) & (h < REACH), h + 0.05 * beside, 99.0)
        m, row = cost.argmin(1), np.arange(len(q))
        best[q], height[q] = j[row, m], np.where(cost[row, m] < 99, h[row, m], 99.0)
    return best, height


class Run:
    """Numbers of a finished run: the pieces of sheet with their labels."""

    reach = 17.0  # pieces lie a window apart

    def __init__(self, folder, witness=None):
        with open(folder + "/run.json") as f:
            self.run = json.load(f)
        self.folder, self.cut = folder, float(self.run.get("cut", 0))
        self.names = tl_witness.names(self.run)
        self.witness = witness and self.names.index(witness)

    def at(self, points):
        number, height = np.full(len(points), NONE, np.int32), np.full(len(points), 99.0, np.float32)
        self.sure = np.zeros(len(points), np.int32)  # confidence of the numbers, 0-1000
        normal, order = np.zeros((len(points), 3), np.float32), np.argsort(points[:, 0], kind="stable")
        z = points[order, 0]
        for c in self.run["chunks"]:
            s = np.fromfile(f"{self.folder}/{c}.sl", np.float32).reshape(-1, 14)
            if len(s) < 10:
                continue
            a, b = np.searchsorted(z, [s[:, 2].min() - 14, s[:, 2].max() + 14])
            if b <= a:
                continue
            lab = np.fromfile(f"{self.folder}/{c}.lab", np.int32).reshape(-1, 4)
            if self.witness is not None:
                said = tl_witness.said(self.folder, c, self.run)[:, self.witness]
                there = said[:, 1] > 0
                s, lab = s[there], np.c_[said[there, 0], lab[there, 1:]]
                if len(s) < 10:
                    continue
            n = s[:, 5:8] / np.linalg.norm(s[:, 5:8], axis=1, keepdims=True) * lab[:, 1:2]  # outward
            j, h = nearest(cKDTree(s[:, 2:5]), s[:, 2:5], n, points[order[a:b]], self.reach)
            better = np.flatnonzero(h < height[order[a:b]])
            q = order[a:b][better]
            number[q], height[q], normal[q] = lab[j[better], 0], h[better], n[j[better]]
            self.sure[q] = lab[j[better], 2]
        self.height = height  # distance of the point from the sheet, along the normal
        return number, normal


class Surfaces:
    """One tifxyz per turn, w+012, or patches of the turns, w+012_0001 (tl_patches.py)"""

    reach = BESIDE
    roll = None  # of somebody else's windings: where they begin, tl_witness.Unrolling (counted_from_cut)

    def __init__(self, folder, cut=None):
        self.files = {p: int(os.path.basename(p)[1:].split("_")[0]) for p in sorted(glob.glob(folder + "/w[+-]*"))}
        if not self.files:
            sys.exit(f"no turns w+... in {folder}")
        self.cut = cut
        if cut is None:
            with open(next(iter(self.files)) + "/meta.json") as f:
                self.cut = float(json.load(f).get("numbering", {}).get("cut_deg", 0))
        self.folder = folder

    def counted_from_cut(self, config):
        """The windings of others need not begin at the cut, and may run on past the place where the next one begins. So the number of
        every vertex is counted from the cut"""
        meta = next(iter(self.files)) + "/meta.json"
        if os.path.exists(meta):
            with open(meta) as f:
                if "numbering" in json.load(f):  # ours: each begins and ends at the cut
                    return
        core = np.array([[c[0], c[-2], c[-1]] for c in config["core"]], float)
        tl_witness.Unrolling.scan, tl_witness.Unrolling.other = vesdata.voxel_um(config), None
        self.roll = tl_witness.Unrolling(self.folder, None, UM, core, config["chirality"])

    def vertices(self, w, folder, low, high):
        """Vertices, normals and turn between two heights, one every 0.2 mm."""
        if "_" in os.path.basename(folder):  # one of very many
            with open(folder + "/meta.json") as f:
                box = json.load(f)["bbox"]
            if box[1][2] / 8 < low or box[0][2] / 8 > high:
                return None
        z = (tifffile.imread(folder + "/z.tif").astype(np.float32) - 3.5) / 8
        there, kind, trust, add = z > 0, np.zeros(z.shape, np.uint8), np.zeros(z.shape, np.uint8), np.zeros(z.shape, np.int8)
        if os.path.exists(folder + "/support.tif"):
            kind = tifffile.imread(folder + "/support.tif")
            there &= kind > 0
        if os.path.exists(folder + "/trust.tif"):
            trust = tifffile.imread(folder + "/trust.tif")
        if os.path.exists(folder + "/add.tif"):  # corrected surfaces: windings to add at every vertex, 127 = no answer
            add = tifffile.imread(folder + "/add.tif").astype(np.int8)
            there &= add != 127
        elif self.roll:
            p, ok = self.roll.read(folder)
            add = np.where(ok, self.roll.counted(w, np.where(ok[..., None], p, 0), ok, self.cut) - w, 0).astype(np.int8)
        kind = np.stack([kind.astype(np.int16), trust, add], -1)
        rows = np.flatnonzero((there & (z > low) & (z < high)).any(1))
        if len(rows) < 2:
            return None
        rows = slice(max(rows[0] - 1, 0), rows[-1] + 2)
        x, y = ((tifffile.imread(f"{folder}/{c}.tif")[rows].astype(np.float32) - 3.5) / 8 for c in "xy")
        grid, there, kind = np.stack([z[rows], y, x], -1), there[rows], kind[rows]
        grid[~there] = np.nan
        side = []
        for axis in (0, 1):
            d = np.diff(grid, axis=axis)
            size = np.linalg.norm(d, axis=-1)
            step = np.nanmedian(size) if np.isfinite(size).any() else 11
            if step < 5.5:  # finer than needed
                some = np.s_[:: int(11 // step)] if axis == 0 else np.s_[:, :: int(11 // step)]
                grid, kind = grid[some], kind[some]
        for axis in (0, 1):
            d, ahead, back = np.diff(grid, axis=axis), np.full_like(grid, np.nan), np.full_like(grid, np.nan)
            if axis == 0:
                ahead[:-1], back[1:] = d, d
            else:
                ahead[:, :-1], back[:, 1:] = d, d
            both = (ahead + back) / 2
            side.append(np.where(np.isfinite(both), both, np.where(np.isfinite(ahead), ahead, back)))
        n = np.cross(*side)
        size = np.linalg.norm(n, axis=-1)
        ok = np.isfinite(size) & (size > 1e-6) & (grid[..., 0] > low) & (grid[..., 0] < high)
        return grid[ok], (n[ok] / size[ok][:, None]).astype(np.float16), (w + kind[ok][:, 2]).astype(np.int32), kind[ok][:, :2].astype(np.uint8)

    def at(self, points, bands=9):
        number, order = np.full(len(points), NONE, np.int32), np.argsort(points[:, 0], kind="stable")
        self.height = np.full(len(points), 99.0, np.float32)  # distance of the point from the surface, along the normal
        self.support = np.zeros((len(points), 2), np.uint8)  # of our surfaces: support.tif and trust.tif at this place
        z = points[order, 0]
        edges = [z[0] // 64 * 64 + 64 * k for k in range(int((z[-1] - z[0] // 64 * 64) // 64) + 1)]
        for some in np.array_split(np.array(edges), min(bands, len(edges))):  # the turns are read once for every band
            parts = (self.vertices(w, f, some[0] - 16, some[-1] + 80) for f, w in self.files.items())
            parts = [q for q in parts if q is not None and len(q[0])]
            if not parts:
                continue
            p, n, w, kind = (np.concatenate(q) for q in zip(*parts))
            del parts
            o = np.argsort(p[:, 0], kind="stable")
            p, n, w, kind = p[o], n[o], w[o], kind[o]
            for a in some:
                i, j = np.searchsorted(z, [a, a + 64])
                u, v = np.searchsorted(p[:, 0], [a - 16, a + 80])
                if j > i and v > u:
                    k, h = nearest(cKDTree(p[u:v]), p[u:v], n[u:v], points[order[i:j]], self.reach)
                    number[order[i:j]], self.height[order[i:j]] = np.where(h < 99, w[u:v][k], NONE), h
                    self.support[order[i:j]] = np.where(h[:, None] < 99, kind[u:v][k], 0)
        return number, None


class Everywhere:
    """The field behind our surfaces (field.npz). It has a number at every place, as the spiral fit has."""

    def __init__(self, file):
        tl_surfaces.library(os.cpu_count())
        self.field = tl_surfaces.Field.load(file)
        self.cut = float(np.degrees(self.field.roll.cut))

    def at(self, points):
        p = np.asarray(points, float)
        self.turn = self.field.turn(p)
        slope = np.stack([self.field.at(p + e) - self.field.at(p - e) for e in 0.7 * np.eye(3)], 1) / 1.4
        number = np.round(self.turn).astype(np.int32)
        self.height = np.abs(self.turn - number) / np.maximum(np.linalg.norm(slope, axis=1), 1e-3)  # distance from the turn
        return number, None


def open_result(text, config=None):
    """NAME=FOLDER[:CUT] or NAME=RUN@WITNESS"""
    name, folder = text.split("=", 1)
    cut = None
    if "@" in folder and os.path.exists(folder.rsplit("@", 1)[0] + "/run.json"):
        return name, Run(*folder.rsplit("@", 1))
    if folder.endswith(".npz"):
        return name, Everywhere(folder)
    if ":" in folder and folder.rsplit(":", 1)[1].lstrip("-").replace(".", "").isdigit():
        folder, cut = folder.rsplit(":", 1)
    if os.path.exists(folder + "/run.json") and glob.glob(folder + "/*.lab"):
        return name, Run(folder)
    if os.path.isdir(folder + "/windings"):
        folder += "/windings"
    surfaces = Surfaces(folder, None if cut is None else float(cut))
    if config:
        surfaces.counted_from_cut(config)
    return name, surfaces


# ------------------------------------------------------------------ the angle, followed along a patch
@numba.njit
def follow(patch, row, column, turn, gap):
    """The angle round the core (in turns) without jumps along every connected part of a patch.
    Points are ordered by patch, row, column. A part is made of runs of a row; runs of rows no more than `gap` apart hang
    together where they share a column. Returns the part of every point and its angle."""
    n = len(patch)
    run, angle = np.zeros(n, np.int64), np.zeros(n)
    angle[0], runs = turn[0], 0
    for i in range(1, n):
        if patch[i] != patch[i - 1] or row[i] != row[i - 1] or column[i] - column[i - 1] > gap:
            runs += 1
            angle[i] = turn[i]
        else:
            d = turn[i] - turn[i - 1]
            angle[i] = angle[i - 1] + d - np.round(d)
        run[i] = runs
    runs += 1
    first = np.zeros(runs + 1, np.int64)
    for i in range(n):
        first[run[i] + 1] = i + 1
    parent, offset = np.arange(runs), np.zeros(runs)
    for r in range(runs):
        i, end = first[r], first[r + 1]
        q = r - 1
        while q >= 0 and patch[first[q]] == patch[i] and row[i] - row[first[q]] <= gap:
            if row[first[q]] != row[i]:
                x, y, total, shared = i, first[q], 0.0, 0
                while x < end and y < first[q + 1]:
                    if column[x] == column[y]:
                        total += angle[y] - angle[x]
                        shared += 1
                        x += 1
                        y += 1
                    elif column[x] < column[y]:
                        x += 1
                    else:
                        y += 1
                if shared:
                    a, up = r, 0.0
                    while parent[a] != a:
                        up += offset[a]
                        a = parent[a]
                    b, down = q, 0.0
                    while parent[b] != b:
                        down += offset[b]
                        b = parent[b]
                    if a != b:
                        parent[a], offset[a] = b, np.round(total / shared) + down - up
            q -= 1
    part = np.zeros(n, np.int64)
    for i in range(n):
        a, up = run[i], 0.0
        while parent[a] != a:
            up += offset[a]
            a = parent[a]
        part[i] = a
        angle[i] += up
    return part, angle


def turns_round(core, points):
    """Angle round the core, in turns; image y points down."""
    z = points[:, 0]
    x = points[:, 2] - np.interp(z, core[:, 0], core[:, 1])
    y = points[:, 1] - np.interp(z, core[:, 0], core[:, 2])
    return np.arctan2(y, x) / (2 * np.pi)


def sheet_number(number, angle, cut, sense):
    """The number without its steps at the cut: constant along a sheet."""
    out = number.astype(float)
    out[number == NONE] = np.nan
    return out - sense * np.floor(angle - cut / 360)


# ------------------------------------------------------------------ the three tests
def test_all_pairs(apart, wrong, inner, marked):
    """Two marks on one line, all such pairs, however far apart: is the number of turns between them right? The same
    three measures as in vesuvius-windsync, which uses the lines of relative_windings.json too."""
    apart, wrong, inner = (np.concatenate(v) for v in (apart, wrong, inner))

    def row(m):
        e = np.abs(wrong[m])
        return [int(m.sum()), float((e == 0).mean()), float((e <= 1).mean()), float(e.mean())]  # pairs, right, +-1, mean

    spans = ((1, 2), (3, 5), (6, 15), (16, 99))
    inner = inner // 15 * 15
    return {
        "marked": marked,
        "all": row(np.ones(len(wrong), bool)),
        "by_distance": {f"{a}-{b}": row(m) for a, b in spans if (m := (apart >= a) & (apart <= b)).any()},
        "by_turn": {f"{t}..{t + 14}": row(inner == t) for t in np.unique(inner) if t > NONE // 2},  # turn of the inner mark
    }


def by_support(rests, right, weight):
    """{what a surface rests on there: [weight, share that is right]}, and the same by trust.tif"""
    kind, trust = rests.T
    groups = {"2": kind == 2, "3": kind == 3, "1": kind == 1}
    groups.update({f"{a}-{b}": (trust >= a) & (trust <= b) for a, b in ((90, 100), (80, 89), (60, 79), (1, 59))})
    return {k: [float(weight[m].sum()), float(weight[m & right].sum() / weight[m].sum())] for k, m in groups.items() if m.any()}


def test_lines(lines, core, sense, cut, number, sure=None, relative=0, place=None, support=None):
    """relative: the pairs of marks are counted on so many of the first lines. place: number of every mark in the first
    result; the groups of turns follow it, so that they are the same for all results."""
    place = number if place is None else place
    steps, whole, marked, found, at, turns, least, rests = [], [], 0, 0, 0, [], [], []
    pairs, possible = ([], [], []), 0
    for i, (name, p, w) in enumerate(lines):
        a = turns_round(core, p)
        a = np.concatenate([a[:1], a[0] + np.cumsum(np.diff(a) - np.round(np.diff(a)))])
        n = sheet_number(number[at : at + len(p)], a, cut, sense)
        at += len(p)
        ok = np.isfinite(n)
        marked, found = marked + len(p), found + int(ok.sum())
        turns += list(place[at - len(p) : at][ok][:-1])
        if sure is not None:
            c = sure[at - len(p) : at][ok]
            least += list(np.minimum(c[1:], c[:-1]))
        if support is not None and support.any():
            c = support[at - len(p) : at][ok].astype(int)  # below, a step counts for the weaker one of its two marks
            rests += [(1 if 1 in (a[0], b[0]) else max(a[0], b[0]), min(a[1], b[1])) for a, b in zip(c[1:], c[:-1])]
        if i < relative:
            possible += len(w) * (len(w) - 1) // 2
            a, b = np.triu_indices(int(ok.sum()), 1)
            for q, v in zip(pairs, (w[ok][b] - w[ok][a], n[ok][b] - n[ok][a] - w[ok][b] + w[ok][a], place[at - len(p) : at][ok][a])):
                q.append(v.astype(int))
        n, w = n[ok], w[ok]
        steps += [(b, c) for b, c in zip(np.diff(w), np.diff(n))]
        if len(w) > 1:
            wrong = int((np.diff(n) != np.diff(w)).sum())
            whole.append((name, int(w[-1] - w[0]), int(n[-1] - n[0]), wrong, int(np.median(number[at - len(p) : at][ok]))))
    one = np.array([c for b, c in steps if b == 1])
    turns = np.array([t for t, (b, _) in zip(turns, steps) if b == 1]) // 15 * 15  # groups of 15 turns
    known = {}
    if least:  # the same for steps between two sheets whose numbers are sure (confidence 950 of 1000), and for the others
        high = np.array([c >= 950 for c, (b, _) in zip(least, steps) if b == 1])
        known = {k: [int(m.sum()), float((one[m] == 1).mean())] for k, m in (("950", high), ("below", ~high)) if m.any()}
    rests = np.array([k for k, (b, _) in zip(rests, steps) if b == 1]).reshape(-1, 2)
    groups = {f"{t}..{t + 14}": [int((turns == t).sum()), float((one[turns == t] == 1).mean())] for t in np.unique(turns) if t > NONE // 2}
    long = [(h, m) for _, h, m, _, _ in whole if h >= 8]
    return {
        "points": marked,
        "with_number": found,
        "steps": len(one),
        "right": float((one == 1).mean()),
        "same": float((one == 0).mean()),
        "two": float((one == 2).mean()),
        "long_lines": len(long),
        "long_every": sum(h >= 8 and not wrong for _, h, _, wrong, _ in whole),  # every marked sheet has the right number
        "long_right": sum(h == m for h, m in long),  # as many turns from the first to the last sheet
        "long_one_off": sum(abs(h - m) == 1 for h, m in long),
        "long_turns": sum(h for h, _ in long),
        "long_counted": sum(m for _, m in long),
        "longest_right": max((h for h, m in long if h == m), default=0),
        "right_by_turn": groups,  # turns of the first result: [steps, share that is right]
        "right_by_confidence": known,
        "right_by_support": by_support(rests, one == 1, np.ones(len(one))) if len(rests) else {},
        "pairs": test_all_pairs(*pairs, possible) if relative else None,
        "lines": whole,  # name, turns by hand, turns counted, wrong steps, turn of its middle
    }


def shares(part, cm2, n):
    """For every part: share of its points on the commonest number, and the area that has a number."""
    ok = np.flatnonzero(np.isfinite(n))
    key, count = np.unique(part[ok].astype(np.int64) * 65536 + (n[ok] + 32768).astype(np.int64), return_counts=True)
    parts = part.max() + 1
    best = np.zeros(parts, np.int64)
    np.maximum.at(best, key // 65536, count)
    total = np.bincount(part[ok], minlength=parts)
    return best / np.maximum(total, 1), total, np.bincount(part[ok], cm2[ok], parts)


def test_patches(part, cm2, large, n, support=None):
    share, total, area = shares(part, cm2, n)
    size = np.bincount(part, minlength=len(share))
    big = np.bincount(part, large, len(share)) > 0
    out = {"cm2": float(cm2.sum()), "with_number": float(cm2[np.isfinite(n)].sum() / cm2.sum())}
    for name, g in (("large", big & (size >= 200)), ("small", ~big & (total >= 5))):
        g &= total > 0
        if g.any():
            on = float((share * area)[g].sum() / area[g].sum())
            clean = float((share[g] >= 0.98).mean())
            out[name] = {"patches": int(g.sum()), "cm2": float(area[g].sum()), "on_one_turn": on, "clean": clean}
    if support is not None and support.any():  # by what the surface rests on: [cm2, share on the own turn of the patch]
        ok = np.flatnonzero(np.isfinite(n))
        order = ok[np.lexsort((n[ok], part[ok]))]
        first = np.flatnonzero(np.r_[True, (np.diff(part[order]) != 0) | (np.diff(n[order]) != 0)])
        count, p = np.diff(np.r_[first, len(order)]), part[order[first]]
        own = np.zeros(part.max() + 1)
        best = np.lexsort((count, p))
        own[p[best]] = n[order[first]][best]  # the commonest number of every part comes last
        out["by_support"] = by_support(support[ok], n[ok] == own[part[ok]], cm2[ok])
    return out


def next_sheet(core, points, normals, patch, every=6):
    """For every sixth point the next verified patch outward: (index, index, distance in voxels)."""
    known = np.flatnonzero(np.abs(normals).sum(1) > 0.5)
    order = known[np.argsort(points[known, 0], kind="stable")]
    z, rows = points[order, 0], []
    a = np.abs(turns_round(core, points))
    clear = (a > 0.005) & (a < 0.495)  # away from +x and -x, where the numbers step
    pick = np.random.default_rng(0).random(len(points)) < 1 / every
    for low in np.arange(z[0] // 64 * 64, z[-1] + 1, 64):
        i, j = np.searchsorted(z, [low, low + 64])
        u, v = np.searchsorted(z, [low - 10, low + 74])
        here = order[i:j]
        here = here[clear[here] & pick[here]]
        if not len(here):
            continue
        tree = cKDTree(points[order[u:v]])
        for q in np.array_split(here, max(1, len(here) // 100000)):
            d, k = tree.query(points[q], k=min(48, tree.n), distance_upper_bound=NEXT + 2)
            ok, k = np.isfinite(d), order[u + np.where(np.isfinite(d), k, 0)]
            way, n = points[k] - points[q][:, None], normals[q][:, None] + normals[k]
            n = n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-9)
            h = (way * n).sum(2)
            beside = np.sqrt(np.maximum((way * way).sum(2) - h * h, 0))
            ok &= (beside < 9) & ((normals[q][:, None] * normals[k]).sum(2) > 0.85)
            ok &= (h > NEAR) & (h < NEXT) & (patch[k] != patch[q][:, None])
            cost = np.where(ok, h + 0.02 * beside, 99.0)
            m, row = cost.argmin(1), np.arange(len(q))
            good = cost[row, m] < 99
            rows.append(np.stack([q[good], k[row, m][good], h[row, m][good]], 1))
    rows = np.concatenate(rows)
    return rows[:, 0].astype(np.int64), rows[:, 1].astype(np.int64), rows[:, 2]


def write_turns(path, names, area, patch, part, angle, n, lines, core, sense, cut, number):
    """One row per patch: where it lies, in the turns of the team."""
    offset, at = [], 0
    for name, p, w in lines:
        a = turns_round(core, p)
        a = np.concatenate([a[:1], a[0] + np.cumsum(np.diff(a) - np.round(np.diff(a)))])
        if name in absolute:
            offset.append(w - sheet_number(number[at : at + len(p)], a, cut, sense) - sense * np.floor(a))
        at += len(p)
    offset = np.nanmedian(np.concatenate(offset))
    with open(path, "w") as f:
        f.write("patch,cm2,share_with_a_number,share_of_these_on_one_turn,first_turn,last_turn\n")
        for i in np.split(np.arange(len(patch)), np.flatnonzero(np.diff(patch)) + 1):
            k = patch[i[0]]
            i = i[part[i] == np.bincount(part[i]).argmax()]  # its largest connected part
            known = i[np.isfinite(n[i])]
            if not len(known):
                f.write(f"{names[k]},{area[k]:.3f},0,,,\n")
                continue
            value, count = np.unique(n[known], return_counts=True)
            on = known[n[known] == value[count.argmax()]]
            turn = value[count.argmax()] + sense * np.floor(angle[on]) + offset
            share = f"{len(known) / len(i):.3f},{len(on) / len(known):.3f}"
            f.write(f"{names[k]},{area[k]:.3f},{share},{turn.min():.0f},{turn.max():.0f}\n")
    print(f"{path}: the turns of all patches; the numbers of the team are ours + {offset:.0f} at the same place")


def test_pairs(inner, outer, distance, number):
    ok = (number[inner] != NONE) & (number[outer] != NONE) & (distance < FAR)
    rise = number[outer[ok]] - number[inner[ok]]
    return {
        "pairs": int(ok.sum()),
        "one": float((rise == 1).mean()),
        "same": float((rise == 0).mean()),
        "more": float((rise >= 2).mean()),
    }


def test_papyrus(config, points, normals, pairs, numbers, parts, planes=(2300, 3400, 4500, 5500, 6400, 7250, 8300)):
    """{part of the roll: {papyrus between two verified sheets: [pairs, mean number of turns in every result]}}"""
    P = papyrus_per_turn
    url, level, _ = P.vesdata.sources(config)
    ct, (inner, outer, distance) = P.vesdata.level(url, level, threads=16), pairs
    first = next(iter(numbers.values()))
    known = np.all([(n[inner] != NONE) & (n[outer] != NONE) for n in numbers.values()], 0)
    rows = []
    for z in planes:
        inside = [(points[q, 0] >= z + 3) & (points[q, 0] < z + P.DEEP - 3) for q in (inner, outer)]
        g = np.flatnonzero(known & inside[0] & inside[1])
        if len(g) < 10:
            continue
        a, b, d = inner[g], outer[g], distance[g].astype(np.float32)
        n = normals[a] + normals[b]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        start = points[a] + ((points[b] - points[a]) - d[:, None] * n) / 2  # the line runs midway between the two points
        low = np.floor(np.minimum(points[a].min(0), points[b].min(0)) - 12).astype(int)
        high = np.ceil(np.maximum(points[a].max(0), points[b].max(0)) + 12).astype(int)
        box = ct[z : z + P.DEEP, low[1] : high[1], low[2] : high[2]]
        corner = np.array([z, low[1], low[2]], np.float32)
        mass, ends = P.weigh(box, corner, start.astype(np.float32), n.astype(np.float32), d, config["air_level"], P.HEAVIEST)
        solid = ends > config["air_level"] + P.LIGHTEST
        rises = [(m[b] - m[a])[solid] for m in numbers.values()]
        rows.append(np.stack([first[a][solid], d[solid], mass[solid] / config["sheet_mass"], *rises], 1))
    rows, out = np.concatenate(rows), {}
    for low, high in parts:
        part = rows[(rows[:, 0] >= low) & (rows[:, 0] < high)]
        near = part[part[:, 1] < FAR]
        out[f"{low}..{high - 1}"] = {"touching": [len(near), float(near[:, 2].mean())]}
        far = part[part[:, 1] >= FAR]
        for a, b in ((1.2, 1.6), (1.6, 2.0), (2.0, 2.5), (2.5, 3.2), (3.2, 4.5)):
            q = far[(far[:, 2] >= a) & (far[:, 2] < b)]
            if len(q) >= 30:
                out[f"{low}..{high - 1}"][f"{a}-{b}"] = [len(q), *(float(v) for v in q[:, 3:].mean(0))]
    return out


# ------------------------------------------------------------------ report
def report(results):
    p1, names = (lambda v: f"{100 * v:.1f} %"), list(results)
    R = [results[n] for n in names]
    rows = [
        ("**hand-made lines**: points with a number", [p1(r["lines"]["with_number"] / r["lines"]["points"]) for r in R]),
        ("steps from one marked sheet to the next", [f"{r['lines']['steps']:,}" for r in R]),
        ("the number rises by one", [p1(r["lines"]["right"]) for r in R]),
        ("all pairs of marks on one line", [f"{r['lines']['pairs']['all'][0]:,} of {r['lines']['pairs']['marked']:,}" for r in R]),
        ("... the count between the two is right", [p1(r["lines"]["pairs"]["all"][1]) for r in R]),
        ("... right or one off", [p1(r["lines"]["pairs"]["all"][2]) for r in R]),
        ("... mean error, turns", [f"{r['lines']['pairs']['all'][3]:.2f}" for r in R]),
        ("lines over 8 turns or more: every sheet right", [f"{r['lines']['long_every']} of {r['lines']['long_lines']}" for r in R]),
        ("... as many turns from the first to the last sheet", [str(r["lines"]["long_right"]) for r in R]),
        ("**verified patches**: area with a number", [p1(r["patches"]["with_number"]) for r in R]),
        ("large patches: area on one turn", [p1(r["patches"]["large"]["on_one_turn"]) for r in R]),
        ("small patches: area on one turn", [p1(r["patches"]["small"]["on_one_turn"]) for r in R]),
        ("small patches with 98 % or more on one turn", [p1(r["patches"]["small"]["clean"]) for r in R]),
        ("**verified sheets that touch**: one turn apart", [p1(r["pairs"]["one"]) for r in R]),
        ("the same number (a lost turn)", [p1(r["pairs"]["same"]) for r in R]),
    ]
    print("| | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
    for text, values in rows:
        print(f"| {text} | " + " | ".join(values) + " |")


def score(a):
    with open(a.config) as f:
        config = json.load(f)
    core, sense = np.array([[c[0], c[-2], c[-1]] for c in config["core"]], float), config["chirality"]
    part = [int(v) for v in a.part.split(":")]
    lines, d = load_lines(a.folder, part=part), np.load(os.path.join(a.folder, "patches.npz"))
    relative = len(load_lines(a.folder, LINES[:1], part))
    points, patch, large = d["points"], d["patch"], d["large"]
    order = np.lexsort((d["column"], d["row"], patch))
    order = order[patch[order] % part[1] == part[0]]
    points, patch = points[order], patch[order]
    cm2 = (d["area"] / np.maximum(np.bincount(patch, minlength=len(large)), 1))[patch].astype(np.float32)
    part, angle = follow(patch, d["row"][order], d["column"][order], turns_round(core, points), 12)
    _, part = np.unique(part, return_inverse=True)
    part, angle = part.astype(np.int32), angle.astype(np.float32)
    sources, numbers, normals = [open_result(t, config) for t in a.results], {}, None
    marks = np.concatenate([p for _, p, _ in lines])
    out, first = {}, None
    for name, s in sources:
        number, n = s.at(np.concatenate([marks, points]).astype(np.float32))
        sure = s.sure[: len(marks)] if isinstance(s, Run) else None
        first = number[: len(marks)] if name == sources[0][0] else first
        support = getattr(s, "support", np.zeros((len(number), 2), np.uint8))
        out[name] = {"lines": test_lines(lines, core, sense, s.cut, number[: len(marks)], sure, relative, first, support[: len(marks)])}
        numbers[name] = number[len(marks) :]
        normals = n[len(marks) :] if normals is None and n is not None else normals
        print(f"  {name}: {100 * (numbers[name] != NONE).mean():.1f} % of the points have a number", flush=True)
    if normals is None:
        sys.exit("one of the results must be a run folder: it gives the outward normals of the patches")
    inner, outer, distance = next_sheet(core, points, normals, patch)
    everywhere = np.all([n != NONE for n in numbers.values()], 0)
    for name, s in sources:
        number = np.where(everywhere, numbers[name], NONE) if a.common else numbers[name]
        n = sheet_number(number, angle, s.cut, sense)
        out[name]["patches"] = test_patches(part, cm2, large[patch], n, s.support[len(marks) :] if hasattr(s, "support") else None)
        if a.csv and name == sources[0][0]:
            write_turns(a.csv, d["names"], d["area"], patch, part, angle, n, lines, core, sense, s.cut, first)
        out[name]["pairs"] = test_pairs(inner, outer, distance, number)
    report(out)
    for name, r in out.items():
        for k, (n, right) in r["lines"]["right_by_confidence"].items():
            what = "confidence of 950 or more" if k == "950" else "less"
            print(f"{name}: {n} steps between sheets with a {what}: {100 * right:.1f} % right")
        for k, (steps, right) in r["lines"]["right_by_support"].items():
            area, own = r["patches"]["by_support"].get(k, (0, np.nan))
            what = {"2": "on a detected sheet", "3": "on a sheet with another number", "1": "without a detected sheet"}.get(k, f"trust {k} %")
            print(f"{name}, {what}: {steps:.0f} steps, {100 * right:.1f} % right; {area:.0f} cm2 of the verified patches, {100 * own:.1f} % on their turn")
    if a.papyrus:
        parts = [tuple(int(v) for v in p.split(":")) for p in a.papyrus.split(",")]
        out["papyrus"] = test_papyrus(config, points, normals, (inner, outer, distance), numbers, parts)
        print("\n| papyrus between two verified sheets, in sheets | " + " | ".join(numbers) + " |")
        print("|---|" + "---|" * len(numbers))
        for text, rows in out["papyrus"].items():
            print(f"| turns {text}: sheets that touch hold {rows['touching'][1]:.2f} |" + " |" * len(numbers))
            for k, v in rows.items():
                if k != "touching":
                    print(f"| {k} ({v[0]} pairs) | " + " | ".join(f"{m:.2f}" for m in v[1:]) + " |")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_subparsers(dest="what", required=True)
    f = what.add_parser("fetch")
    f.add_argument("folder")
    s = what.add_parser("score")
    s.add_argument("config")
    s.add_argument("folder")
    s.add_argument("results", nargs="+", metavar="NAME=RESULT")
    s.add_argument("--json")
    s.add_argument("--common", action="store_true", help="patches: only points that have a number in every result")
    s.add_argument("--papyrus", metavar="INNER:OUTER,...")
    s.add_argument("--csv", help="on which turn every patch lies in the first result")
    s.add_argument("--part", default="0:1", help="K:N = only every N-th line and patch, from the K-th on, e.g. those that tl_marks.py did not get")
    a = ap.parse_args()
    get(a.folder) if a.what == "fetch" else score(a)


if __name__ == "__main__":
    main()
