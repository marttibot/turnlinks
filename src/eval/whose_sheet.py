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
HIGH = 5  # mm of height at a place where the two agree, about as much as is left at a border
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
        self.session = part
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


def at_place(j):
    views, places, mm, look = WORK
    k, calm = places[j]
    part = views.session
    ours, theirs = views.at(k, 0), views.at(k, 1)
    if not ours or not theirs:
        return calm is None, None
    ours["known"] = part.said[ours["mine"], 1, 1] > 0
    found = lines.heights(theirs, ours, mm / grain.BY, calm, grain.SIDES, grain.LEAST, HIGH)
    if found is None:
        return calm is None, None
    both = np.isin(ours["mine"], theirs["mine"])
    stays = dict(ours, **{n: ours[n][both] for n in ("mine", "col", "row")})
    z = float(part.place[k, 0])
    if look:
        return False, looked_at(views, z, stays, ours, found, mm)
    said = grain.judge(*views.pictures(z, stays, theirs, ours), [], *found, mm, False)
    if not said:
        return calm is None, None
    turn = int(part.said[k, 0, 0])
    row = dict(said[0], part=part.name, area=f"{part.name} {int(8 * part.past[k])} {turn // 5}", wide=f"{part.name} {int(4 * part.past[k])}")
    return calm is None, (row, said[1])


DEEP = {"inside": (-2.0, -1.5, -1.0), "inner half": (-1.0, -0.5, 0.0), "outer half": (0.0, 0.5, 1.0), "outer": (0.5, 1.0, 1.5), "outside": (1.0, 1.5, 2.0), "far outside": (1.5, 2.0, 2.5)}  # in the scans of the prize scrolls
TRIED = list(itertools.product(DEEP.items(), (3.0,), (0.5, 1.0), ((0.15, 1.5), (0.2, 2.5), (0.3, 4.0)), (0.0, 8.0), (0.0, 0.15, 0.3)))  # depth, half, gap, pattern, slope from so many mm, moved so far


def looked_at(views, z, stays, ours, found, mm):
    """The two halves by several measures, at a place where nobody doubts"""
    out, (good, common, side) = [], found
    before = None
    for (_, depths), half, gap, band, wider, near in TRIED:
        if depths != before:
            tl_strip.PAPYRUS = before = depths
            grain.HALF, grain.GAP, grain.WIDER = 4.0, 1.0, 8.0
            pictures = views.pictures(z, stays, ours, ours)
        grain.HALF, grain.GAP, (grain.FINE, grain.COARSE), grain.WIDER, grain.NEAR = half, gap, band, wider, near
        said = grain.judge(*pictures, [], good, common, side, mm, False)
        out.append(said and (said[0]["after"], said[0]["left"], said[1]))
    return out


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
        out[what] = grain.told(what, [q[0] for q in some], grain.by_chance([q[1] for q in some], mm))
    out["places"] = [[what == "border", q["part"], q["wide"], q["area"], round(q["left"], 1), *(round(q[k][n], 3) for k in ("before", "after") for n in (0, 1))] for what, some in (("border", rows), ("calm", calms)) for q, _ in some]
    print(f"(first {names[1]}, then {names[0]})\nNUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


def choose(tried, mm):
    """Which measure parts best a sheet that runs on from another one?"""
    rng = np.random.default_rng(0)
    if len(tried) < 5:
        return print(f"only {len(tried)} places")
    for i, (depth, half, gap, band, wider, near) in enumerate(TRIED):
        grain.NEAR = near
        some = [q[i] for q in tried if q[i]]
        h, same = np.array([q[1] for q in some]), np.array([q[0] for q in some])
        other = [grain.fits(some[j][2][0], some[k][2][1], mm) for j, k in (rng.choice(len(some), 2, replace=False) for _ in range(1500))]
        other = np.array([q for q in other if np.isfinite(q[0])])
        clear = (same[:, 0].mean() - other[:, 0].mean()) / np.sqrt((same[:, 0].var() + other[:, 0].var()) / 2)
        print(f"MEASURE {depth[0]:11s} half {half:.0f} gap {gap:.1f} band {band[0]:.2f} to {band[1]:.1f} slope {wider:.0f} near {near:.2f}: together {(same[:, 0] * h).sum() / h.sum():+.3f} (another place {other[:, 0].mean():+.3f}), clear by {clear:.2f}, at once {100 * same[:, 1].mean():.0f} % ({100 * other[:, 1].mean():.0f} %); {len(some)} places, {np.median(h):.0f} mm high", flush=True)


if __name__ == "__main__":
    main()
