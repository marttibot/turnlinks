#!/usr/bin/env python3
"""Where two unrollings part, on whose sheet does the papyrus run on?  Part of TurnLinks, MIT licence.

    python3 whose_sheet.py OURS=WINDINGS THEIRS=WINDINGS --parts PART [PART ...] [--places 60] --json OUT.json
    python3 whose_sheet.py ... --look          # only places where the two agree: how well does this measure see that a sheet runs on?

It needs no mark, no fibre and no patch, only the scan. Two unrollings of one scroll follow the same sheet for a while, and then one
of them goes over to the next one. Up to such a border they have the same piece of papyrus, beyond it two different ones. Which of
the two is the continuation? A sheet has fibres that run along the winding for centimetres, each at a height of its own, brighter
and darker ones: from top to bottom a pattern like a bar code, which goes on where the sheet goes on (grain_runs_on.py).

WINDINGS   folder with one tifxyz per winding; the last number in a folder's name is its winding. In the scan of the parts
PART       a part of the scroll as `tl_vc3d.py --page` keeps it, or its address: it knows the detected pieces of sheet. Only their
           positions are used from it, not our numbers. The parts of a scroll: slabs/parts.json in turnlinks-data

1. Every piece of sheet is looked up on both unrollings: which winding runs through it? (tl_witness.py)
2. Borders: along a winding of the one, and in turn of the other, the difference of the two numbers is constant for some millimetres,
   and from one piece to the next it is another one. Of these places some are drawn by lot.
3. The sheet is laid flat on either side of the border: the half that both have, and beyond it once as the one has it, once as the other.
4. In each the scan is averaged along the fibres, 3 mm wide, beginning 1 mm from the border: a profile from top to bottom. How far does
   it go up and down with that of the common half? 1: they are the same. 0: they know nothing of each other.
The two are treated alike: the same heights, the same papyrus on either side, and the lot decides from which side a border is looked at.
Where the two agree: the same at places without a border for a centimetre. By chance: beside the half of another place.
"""

import argparse
import glob
import gzip
import itertools
import json
import multiprocessing
import os
import subprocess
import sys
import time
import zipfile

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import grain_runs_on as grain
import lines_run_on as lines
import tl_strip
import vesdata
from tl_witness import Unrolling, ask
from vz import address

LONG = 10  # pieces, 2 to 3 mm: so long the difference stays what it is on either side of a border, but for one in five of them
CALM = 40  # pieces on either side of a place where the two agree
GAP, HALF = 0.5, 3.0  # mm: so far from the border the two halves begin, and as wide they are
ROW, COL = 0.5, 0.25  # mm: cells in which the pieces are counted when the border is followed
ASIDE = 5.0  # mm: so far to either side of the place it may go
LEAN = 2  # cells to the side from one row to the next at most
THERE = 0.5  # of a row of a half is papyrus at least
LEAST = 4.0  # mm of height at least
HIGH = 8.0  # mm of height at a place where the two agree, about as much as is left at a border
SURE = 300  # of 1000: a piece lies clearly on a winding
APART = 2.0  # mm between two borders that are looked at


class Part:
    """The pieces of sheet of a part of a scroll, and the numbers that unrollings have there. For tl_strip.Strips it is a session"""

    def __init__(self, folder):
        page = sorted(glob.glob(folder + "/**/index.html", recursive=True))[0]
        with open(page, encoding="utf-8") as f:
            text = f.read()
        head, _ = json.JSONDecoder().raw_decode(text[text.index("const A = ") + 10 :])
        with gzip.open(os.path.join(os.path.dirname(page), "pieces.bin")) as f:
            raw, n, at = f.read(), head["pieces"], 0
        cols = []
        for kind in ("<u2", "<u2", "u1", "i1", "i1", "i1", "u1"):  # x, y, height in the layer, normal z y x, layer
            size = np.dtype(kind).itemsize
            cols.append(np.ascontiguousarray(np.frombuffer(raw, np.uint8, n * size, at).reshape(size, n).T).view(kind)[:, 0])
            at += n * size
        x, y, high, *normal, layer = cols
        self.layer = layer.astype(np.int32) + head["layer0"]
        self.place = np.stack([self.layer * tl_strip.LAYER + high / 8, y / 8, x / 8], 1).astype(np.float32)
        self.normal = np.stack(normal, 1).astype(np.float32) / 127
        self.name, self.unit, self.sense, self.cut = os.path.basename(os.path.dirname(page)), head["unit"], head["sense"], head["cut"]
        self.core, self.um = np.array(head["core"], float), head["um"]
        self.about = dict(scroll=head["scroll"], ct=head["volume"], level=round(np.log2(head["ratio"])), page="high" if head["down"] else "low")
        x, y = (self.place[:, k] - np.interp(self.place[:, 0], self.core[:, 0], self.core[:, j]) for k, j in ((2, 1), (1, 2)))
        self.past = ((self.sense * (np.arctan2(y, x) / (2 * np.pi) - self.cut)) % 1).astype(np.float32)
        self.names, self.said, self.number = [], np.zeros((n, 0, 2), np.int16), None

    def look_up(self, name, folder):
        """The numbers of an unrolling at all pieces"""
        Unrolling.scan, Unrolling.other = self.um, None
        u = Unrolling(folder, None, self.unit, self.core, self.sense)
        v, out = u.vertices(self.place[:, 0].min() - 12, self.place[:, 0].max() + 12), np.zeros((len(self.place), 2), np.int16)
        if v is not None:
            tree = cKDTree(v[0], balanced_tree=False, compact_nodes=False)
            for k in range(0, len(out), 50000):
                s = slice(k, k + 50000)
                normal = self.normal[s] / (np.linalg.norm(self.normal[s], axis=1, keepdims=True) + 1e-9)
                out[s] = np.stack(ask(u, v, tree, self.place[s], normal, self.cut), 1)
        self.names.append(name)
        self.said = np.concatenate([self.said, out[:, None]], 1)
        return float((out[:, 1] > 0).mean())

    def borders(self, most, seed=0):
        """Pieces at which the two unrollings part, and others where they agree"""
        sure = (self.said[..., 1] >= SURE).all(1)
        apart = self.said[:, 0, 0].astype(int) - self.said[:, 1, 0]
        lots, found, calm = np.random.default_rng(seed), [], []
        for by in (0, 1):  # along the windings of the one, and of the other
            k = np.flatnonzero(sure)
            k = k[np.lexsort((self.past[k], self.said[k, by, 0], self.layer[k]))]
            step = np.hypot(*np.diff(self.place[k, 1:], axis=0).T) * self.unit / 1000
            new = (np.diff(self.layer[k]) != 0) | (np.diff(self.said[k, by, 0]) != 0) | (step > 1.0)
            run, d = np.r_[0, np.cumsum(new)], apart[k]
            for wide, few, out in ((LONG, 0.8, found), (CALM, 1.0, calm)):
                j = np.arange(wide - 1, len(k) - wide)
                j = j[run[j - wide + 1] == run[j + wide]]
                same = lambda v, a, b: np.mean([d[j + i] == v for i in range(a, b)], 0) >= few
                if wide == LONG:
                    j = j[(d[j] != d[j + 1]) & same(d[j], 1 - wide, 1) & same(d[j + 1], 1, wide + 1)]
                    j += lots.integers(0, 2, len(j))  # from which side it is looked at
                else:
                    j = j[same(d[j], 1 - wide, wide + 1)]
                    j = j[lots.permutation(len(j))[: 50 * most]]
                out.append(k[j])
        out = []
        for some, many in ((found, most), (calm, -(-most // 3))):
            some = lots.permutation(np.concatenate(some))
            taken = np.zeros((0, 3))
            chosen = []
            for i in some[: 200 * many]:
                if len(chosen) == many:
                    break
                if not len(taken) or np.linalg.norm(taken - self.place[i], axis=1).min() * self.unit / 1000 > APART:
                    chosen.append(int(i))
                    taken = np.concatenate([taken, self.place[i][None]])
            out.append((len(some), chosen))
        return out


class Views(grain.Views):
    """Its sheets laid flat, as one of the two has them"""

    def __init__(self, part):
        tl_strip.Strips.__init__(self, part, lines.AROUND, lines.AROUND)
        self.session, grain.HALF, grain.GAP = part, ASIDE + HALF, GAP  # so far to either side the scan is read
        n = np.arange(len(part.place), dtype=np.int32)
        self.table = dict(place=part.place, normal=part.normal, node=n, past=part.past, layer=part.layer, piece=n, said=part.said, picture=np.full(len(n), -1, np.int32), pictures=None)

    @property
    def volumes(self):
        if "scan" not in self.__dict__:
            about = self.session.about  # the small copy of the community mirror, or the original
            url = f"{vesdata.VOLCOMP}/{about['scroll']}/volumes/{os.path.basename(about['ct'])}"
            if vesdata.fetch(url + "/zarr.json") is None:
                url = address(about["ct"])
            self.scan = grain.Kept(vesdata.level(url, about["level"] + 1))
        return [self.scan]

    def gather(self, _):
        return self.table

    def at(self, k, by):
        q = self.sheet(self.table, k, float(self.session.place[k, 0]), by)
        return q and {n: q[n] if n == "shape" else np.asarray(q[n], np.int32 if n == "mine" else np.float32) for n in ("mine", "col", "row", "shape")}


WORK = ()  # for at_place(): the views, the places, mm of a pixel, --look
DEEP = {"inside": (-2.0, -1.5, -1.0), "inner half": (-1.0, -0.5, 0.0), "outer": (0.5, 1.0, 1.5), "outside": (1.0, 1.5, 2.0)}  # depths in voxels of the scan, 0.037 mm in those of the prize scrolls; outward is positive
MEASURE = ("inside", "outer"), (0.2, 2.5), True  # the depths, each for itself; the pattern in mm; and whether they are asked together how the fibres slope
TRIED = list(itertools.product((("inside",), ("inner half",), ("outer",), ("outside",), ("inside", "outer"), ("inside", "outside"), ("inside", "inner half", "outer"), ("inside", "inner half", "outside"), ("inner half", "outer")), ((0.15, 1.5), (0.2, 2.5), (0.3, 4.0)), (False, True)))


def curve(a, b, mm):
    """How far two halves go up and down together, for every way by which the one is moved up or down; the mean of all depths"""
    r = int(grain.SHIFT / mm)
    return np.mean([[grain.agree(p[0], q[0], p[1], q[1], s, mm) for s in range(-r, r + 1)] for p, q in zip(a, b)], 0)


def fits(a, b, mm):
    """together, and at once (grain_runs_on.py)"""
    q = curve(a, b, mm)
    r = len(q) // 2
    return (float(q[r]), float(abs(int(np.nanargmax(q)) - r) * mm <= grain.ONCE)) if np.isfinite(q[r]) else (np.nan, np.nan)


def judge(pictures, found, measure, mm):
    """pictures: depth -> those of the half that both have, of the sheet as the second has it, and as the first has it. Answers how well the
    two continue the half that both have, and the profiles; or None if too little is left"""
    depths, (grain.FINE, grain.COARSE), joint = measure
    good, common, side = found
    row = np.minimum((np.arange(len(pictures[depths[0]][0][0])) * mm).astype(int), len(good) - 1)
    good, common = good[row], common[row]
    half = {}  # depth -> for every slope the profile of the half that both have
    for d in depths:
        half[d] = [(wave, on & common) for wave, on in (grain.profile(*pictures[d][0], 1 - side, s, mm) for s in grain.SLOPES)]
    clear = np.array([[wave[on].var() / max(np.mean([w[o].var() for w, o in half[d] if o.any()] or [1]), 1e-9) if on.sum() * mm >= grain.LEAST else 0 for wave, on in half[d]] for d in depths])
    if not clear.any(1).all():
        return None
    best = [int(clear.sum(0).argmax())] * len(depths) if joint else clear.argmax(1)
    one, sides = [half[d][k] for d, k in zip(depths, best)], []
    for j in (1, 2):
        new = []
        for d, k in zip(depths, best):
            p, there = pictures[d][j][0], pictures[d][1][1] * pictures[d][2][1]  # the same papyrus counts in both
            wave, on = grain.profile(p, there, side, grain.SLOPES[k], mm)
            new.append((wave, on & good))
        sides.append(new)
    said = [fits(one, new, mm) for new in sides]
    if not np.isfinite([q[0] for q in said]).all():
        return None
    return dict(before=said[0], after=said[1], left=float(sides[1][0][1].sum() * mm)), (one, sides[1])


def border(ours, theirs, mm):
    """Where do the two part, row by row? The pieces that both have lie on one side, those of the one and of the other on the other side.
    Answers the border in mm from the place for every row of ROW mm, and the side on which they differ (1 right, -1 left)"""
    rows, cols = int(2 * lines.AROUND / ROW), int(2 * (ASIDE + GAP + HALF + 1) / COL)
    both = [np.isin(v["mine"], w["mine"]) for v, w in ((ours, theirs), (theirs, ours))]

    def count(v, some):
        r, c = (v["row"][some] * mm / ROW).astype(int), np.floor((v["col"][some] - v["shape"][1] / 2) * mm / COL).astype(int) + cols // 2
        there = (r >= 0) & (r < rows) & (c >= 0) & (c < cols)
        return np.bincount(r[there] * cols + c[there], minlength=rows * cols).reshape(rows, cols)

    common, mine, other = count(ours, both[0]), count(ours, ~both[0]), count(theirs, ~both[1])
    wide, far = int((GAP + HALF) / COL), int(ASIDE / COL)
    middle = np.arange(-far, far + 1) + cols // 2
    sums = lambda n: np.cumsum(np.pad(n, ((0, 0), (1, 0))), 1)
    C, M, O = sums(common), sums(mine), sums(other)
    within = lambda S, a, b: S[:, middle + b] - S[:, middle + a]
    best = None
    for side in (1, -1):
        this, that = ((-wide, 0), (0, wide)) if side > 0 else ((0, wide), (-wide, 0))  # where both have the same, and where they differ
        bad = within(C, *that) + within(M, *this) + within(O, *this)
        good = within(C, *this) + 0.5 * (within(M, *that) + within(O, *that))
        cost = (bad - good).astype(float)
        way, total = np.zeros(rows, int), 0.0
        start = rows // 2
        near = np.abs(np.arange(-far, far + 1)) <= round(0.75 / COL)
        for order in (range(start, rows), range(start, -1, -1)):  # from the place up, and down
            order = list(order)
            sofar, back = np.where(near, cost[order[0]], np.inf), []
            for r in order[1:]:
                moved = np.stack([np.roll(sofar, k) for k in range(-LEAN, LEAN + 1)])
                for n, k in enumerate(range(-LEAN, LEAN + 1)):  # nothing comes in from beyond the end
                    if k > 0:
                        moved[n, :k] = np.inf
                    elif k < 0:
                        moved[n, k:] = np.inf
                moved += 0.5 * np.abs(np.arange(-LEAN, LEAN + 1))[:, None]
                back.append(moved.argmin(0))
                sofar = moved.min(0) + cost[r]
            at = int(sofar.argmin())
            total += sofar[at]
            for r, b in zip(order[:0:-1], back[::-1]):
                way[r] = at
                at -= int(b[at]) - LEAN
            way[order[0]] = at
        if best is None or total < best[0]:
            best = total, side, way.copy()
    return (best[2] - far) * COL, best[1]


def half(p, there, x0, side, slope, mm):
    """The profile of one half, from top to bottom, along lines with this slope through the border (x0, pixels from the middle, for every
    row): smoothed, less what is around it. And the rows in which there is papyrus enough"""
    rows, m = len(p), p.shape[1] / 2
    d = np.arange(round(GAP / mm), round((GAP + HALF) / mm)) + 0.5
    x = np.floor(m + x0[:, None] + side * d[None]).astype(int)
    y = np.arange(rows)[:, None] + np.round(slope * side * d).astype(int)[None]
    inside = (y >= 0) & (y < rows) & (x >= 0) & (x < p.shape[1])
    x, y = np.clip(x, 0, p.shape[1] - 1), np.clip(y, 0, rows - 1)
    w = there[y, x] * inside
    much, sheet = (p[y, x] * w).sum(1), w.sum(1)
    kept = lambda sigma: gaussian_filter1d(much, sigma / mm) / np.maximum(gaussian_filter1d(sheet, sigma / mm), 0.05 * len(d))
    return kept(grain.FINE) - kept(grain.COARSE), sheet > THERE * len(d)


def judge(pictures, x0, side, use, measure, mm):
    """pictures: depth -> those of the half that both have, of the sheet as the second has it, and as the first has it. Answers how well the
    two continue the half that both have, and the profiles; or None if too little is left"""
    depths, (grain.FINE, grain.COARSE), joint = measure
    known = {}  # depth -> for every slope the profile of the half that both have
    for d in depths:
        known[d] = [(wave, on & use) for wave, on in (half(*pictures[d][0], x0, -side, s, mm) for s in grain.SLOPES)]
    enough = lambda on: on.sum() * mm >= LEAST
    clear = np.array([[wave[on].var() / max(np.mean([w[o].var() for w, o in known[d] if o.any()] or [1]), 1e-9) if enough(on) else 0 for wave, on in known[d]] for d in depths])
    if not clear.any(1).all():
        return None
    best = [int(clear.sum(0).argmax())] * len(depths) if joint else clear.argmax(1)
    one, sides = [known[d][k] for d, k in zip(depths, best)], []
    for j in (1, 2):
        new = []
        for d, k in zip(depths, best):
            p, there = pictures[d][j][0], pictures[d][1][1] * pictures[d][2][1]  # the same papyrus counts in both
            wave, on = half(p, there, x0, side, grain.SLOPES[k], mm)
            new.append((wave, on & use))
        sides.append(new)
    said, left = [fits(one, new, mm) for new in sides], float((sides[1][0][1] & one[0][1]).sum() * mm)
    if left < LEAST or not np.isfinite([q[0] for q in said]).all():
        return None
    return dict(before=said[0], after=said[1], left=left), (one, sides[1])


def at_place(j):
    views, places, mm, look = WORK
    k, calm = places[j]
    part = views.session
    ours, theirs = views.at(k, 0), views.at(k, 1)
    if not ours or not theirs:
        return calm is None, None
    only = lambda v, w, same: dict(v, **{n: v[n][np.isin(v["mine"], w["mine"]) == same] for n in ("mine", "col", "row")})
    both = only(ours, theirs, True)
    if calm is None:  # the pieces that both have on the one side; and on the other those that only the one or only the other has
        (way, side), sheets = border(ours, theirs, mm / grain.BY), (both, only(theirs, ours, False), only(ours, theirs, False))
    else:  # nobody parts from anybody: a line straight up and down
        way, side, sheets = np.zeros(int(2 * lines.AROUND / ROW)), 1 if np.random.default_rng(calm).integers(2) else -1, (both, both, both)
    if min(len(v["mine"]) for v in sheets) < 20:
        return calm is None, None
    pictures = {}
    for d in DEEP if look else MEASURE[0]:
        tl_strip.PAPYRUS = DEEP[d]
        pictures[d] = views.pictures(float(part.place[k, 0]), *sheets)
    high = len(pictures[d][0][0])
    x0 = gaussian_filter1d(np.interp((np.arange(high) + 0.5) * mm / ROW - 0.5, np.arange(len(way)), way), 0.5 / mm) / mm
    use = np.ones(high, bool)
    if calm is not None:  # as much of the height as a border has, drawn by lot
        there = [half(*pictures[d][0], x0, q, 0.0, mm)[1] for q in (1, -1)]
        on, tall = np.flatnonzero(there[0] & there[1]), int(HIGH / mm)
        if not len(on):
            return False, None
        begin = on[0] + int(np.random.default_rng(calm + 1000).integers(max(on[-1] - on[0] - tall, 0) + 1))
        use = (np.arange(high) >= begin) & (np.arange(high) < begin + tall)
    if look:
        return False, [judge(pictures, x0, side, use, m, mm) for m in TRIED]
    said = judge(pictures, x0, side, use, MEASURE, mm)
    if not said:
        return calm is None, None
    turn = int(part.said[k, 0, 0])
    row = dict(said[0], beside=[], part=part.name, area=f"{part.name} {int(8 * part.past[k])} {turn // 5}", wide=f"{part.name} {int(4 * part.past[k])}")
    return calm is None, (row, said[1])


def by_chance(kept, mm, times=3000):
    """The half that both have at one place, beside the continuation at another"""
    rng, out = np.random.default_rng(0), []
    for _ in range(times if len(kept) > 1 else 0):
        i, j = rng.choice(len(kept), 2, replace=False)
        q = fits(kept[i][0], kept[j][1], mm)
        if np.isfinite(q[0]):
            out.append(q)
    return np.array(out) if out else np.zeros((1, 2))


def fetched(address, to):
    """A folder: that of a part or of windings, downloaded and unpacked if it is an address"""
    if os.path.isdir(address):
        return address
    file = os.path.join(to, os.path.basename(address.split("#")[0]))
    folder = file.split(".")[0]
    if not os.path.isdir(folder):
        os.makedirs(to, exist_ok=True)
        subprocess.run(["curl", "-sSfL", "--retry", "8", "-o", file, address.split("#")[0]], check=True)
        if file.endswith(".zip"):
            with zipfile.ZipFile(file) as z:
                z.extractall(folder)
        else:
            os.makedirs(folder)
            subprocess.run(["tar", "-xf", file, "-C", folder], check=True)
        os.remove(file)
    return folder


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unrolling", nargs=2, metavar="NAME=WINDINGS")
    ap.add_argument("--parts", nargs="+", required=True)
    ap.add_argument("--places", type=int, default=60, help="borders of every part that are looked at; and a third as many places where the two agree")
    ap.add_argument("--look", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--keep", default="parts", help="downloaded parts go there, and are removed after use")
    ap.add_argument("--json")
    a = ap.parse_args()
    t0, rows, calms, tried, about = time.time(), [], [], [], []
    names = [u.partition("=")[0] for u in a.unrolling]
    global WORK
    for address in a.parts:
        folder = fetched(address, a.keep)
        part = Part(folder)
        if folder != address:
            subprocess.run(["rm", "-rf", folder], check=True)
        shares = [part.look_up(*u.split("=", 1)) for u in a.unrolling]
        (many, some), (_, others) = part.borders(a.places)
        views, mm = Views(part), grain.BY * tl_strip.STEP * part.unit / 1000
        places = [(k, n) for n, k in enumerate(others)] + ([] if a.look else [(k, None) for k in some])
        WORK = views, places, mm, a.look
        with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
            got = pool.map(at_place, range(len(places)), chunksize=2)
        rows += [q for border, q in got if border and q]
        calms += [q for border, q in got if not border and q and not a.look]
        tried += [q for border, q in got if q and a.look]
        about.append(dict(part=part.name, pieces=len(part.place), shares=[round(s, 3) for s in shares], border_pieces=many, looked_at=len(some), said=sum(bool(q) for border, q in got if border)))
        print(f"{part.name}: {len(part.place):,} pieces of sheet, " + ", ".join(f"{100 * s:.0f} % on {n}" for n, s in zip(names, shares)) + f"; at {many:,} of them the two part; {len(some)} places looked at, {about[-1]['said']} can be compared, {sum(bool(q) for border, q in got if not border)} of {len(others)} without a border; {(time.time() - t0) / 60:.0f} min", flush=True)
    if a.look:
        return choose(tried, mm)
    out = dict(names=names, parts=about)
    for what, some in (("where the two part", rows), ("where they agree", calms)):
        out[what] = grain.told(what, [q[0] for q in some], [round(float(v), 3) for v in by_chance([q[1] for q in some], mm).mean(0)])
    out["places"] = [[what == "border", q["part"], q["wide"], q["area"], round(q["left"], 1), *(round(q[k][n], 3) for k in ("before", "after") for n in (0, 1))] for what, some in (("border", rows), ("calm", calms)) for q, _ in some]
    print(f"(first {names[1]}, then {names[0]})\nNUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


def choose(tried, mm):
    """Which measure parts best a sheet that runs on from another one?"""
    if len(tried) < 5:
        return print(f"only {len(tried)} places")
    for i, (depths, band, joint) in enumerate(TRIED):
        some = [q[i] for q in tried if q[i]]
        h, same, other = np.array([q[0]["left"] for q in some]), np.array([q[0]["after"] for q in some]), by_chance([q[1] for q in some], mm, 1500)
        clear = (same[:, 0].mean() - other[:, 0].mean()) / np.sqrt((same[:, 0].var() + other[:, 0].var()) / 2)
        print(f"MEASURE {' + '.join(depths)} | {band[0]:.2f} to {band[1]:.1f} | {'joint' if joint else 'each'} | together {(same[:, 0] * h).sum() / h.sum():+.3f} (another place {other[:, 0].mean():+.3f}), clear by {clear:.2f}, at once {100 * same[:, 1].mean():.0f} % ({100 * other[:, 1].mean():.0f} %); {len(some)} places, {np.median(h):.0f} mm high", flush=True)


if __name__ == "__main__":
    main()
