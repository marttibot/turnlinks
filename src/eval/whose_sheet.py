#!/usr/bin/env python3
"""Where two unrollings part, on whose sheet does the papyrus run on?  Part of TurnLinks, MIT licence.

    python3 whose_sheet.py OURS=WINDINGS THEIRS=WINDINGS --parts PART [PART ...] [--places 60] --json OUT.json
    python3 whose_sheet.py ... --look          # only places where the two agree: how well does this measure see that a sheet runs on?

It needs no mark, no fibre and no patch, only the scan. Two unrollings of one scroll follow the same sheet for a while, and then one
of them goes over to the next one. Up to such a border they have the same piece of papyrus, beyond it two different ones. Which of
the two is the continuation? runs_on.py asks the papyrus itself: the fibres of a sheet make a pattern like a bar code, which goes on
where the sheet goes on.

WINDINGS   folder with one tifxyz per winding; the last number in a folder's name is its winding. In the scan of the parts
PART       a part of the scroll as `tl_vc3d.py --page` keeps it, or its address: it knows the detected pieces of sheet. Only their
           places are used from it, not our numbers. The parts of a scroll: slabs/parts.json in turnlinks-data

1. Every piece of sheet is looked up on both unrollings: which winding runs through it? (tl_witness.py)
2. Borders: along a winding of the one, and in turn of the other, the difference of the two numbers is constant for some millimetres,
   and from one piece to the next it is another one. Of these places some are drawn by lot, and by lot, too, from which side each is
   looked at.
3. There the sheet is laid flat as the one has it and as the other has it, and the papyrus is asked (runs_on.py).
The two are treated alike in everything. As many places again, by a third, are drawn where the two agree for a centimetre: so well does
the papyrus run on where nobody doubts. By chance: beside the continuation at another place.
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
import runs_on
import tl_strip
from tl_witness import Unrolling, ask

LONG = 10  # pieces, 2 to 3 mm: so long the difference stays what it is on either side of a border, but for one in five of them
CALM = 40  # pieces on either side of a place where the two agree
SURE = 300  # of 1000: a piece lies clearly on a winding
APART = 2.0  # mm between two borders that are looked at
TRIED = list(itertools.product((("inside",), ("inner half",), ("middle",), ("outer",), ("inside", "outer"), ("inner half", "outer"), ("inside", "inner half", "outer")), ((0.06, 0.4), (0.1, 0.6), (0.1, 1.0), (0.15, 1.5), (0.2, 2.5)), (True,)))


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
        self.about = dict(scroll=head["scroll"], ct=head["volume"], surface="", level=round(np.log2(head["ratio"])), page="high" if head["down"] else "low")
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


class Views(runs_on.Views):
    """Its sheets laid flat, as one of the two has them"""

    def __init__(self, part):
        tl_strip.Strips.__init__(self, part, runs_on.AROUND, runs_on.AROUND)
        self.session = part
        n = np.arange(len(part.place), dtype=np.int32)
        self.table = dict(place=part.place, normal=part.normal, node=n, past=part.past, layer=part.layer, piece=n, said=part.said, picture=np.full(len(n), -1, np.int32), pictures=None)

    def gather(self, _):
        return self.table

    def at(self, k, by):
        q = self.sheet(self.table, k, float(self.session.place[k, 0]), by)
        return q and {n: q[n] if n == "shape" else np.asarray(q[n], np.int32 if n == "mine" else np.float32) for n in ("mine", "col", "row", "shape")}


    def beside(self, k, step):
        """The next sheet outward (step 1) or inward (-1), as the first unrolling counts, beside the same piece; or None"""
        t, z = self.table, self.session.place[k, 0]
        near = np.flatnonzero((np.abs(t["place"][:, 0] - z) < tl_strip.LAYER) & (t["said"][:, 0, 1] > 0))
        off = t["said"][near, 0, 0] + t["past"][near] - t["said"][k, 0, 0] - t["past"][k] - step
        return self.at(near[np.abs(off).argmin()], 0) if len(near) and np.abs(off).min() < 0.01 else None


WORK = ()  # for at_place(): the views, the places, the measures, mm of a pixel


def at_place(j):
    """Place j of WORK, in a process of its own: is it a border, and what does every measure say"""
    views, places, measures, mm = WORK
    k, calm = places[j]
    part, (ours, theirs) = views.session, (views.at(k, by) for by in (0, 1))
    if not ours or not theirs:
        return calm is None, None
    beside = [v for step in (-1, 1) if (v := views.beside(k, step))] if calm is not None else []
    said = runs_on.compare(views, float(part.place[k, 0]), ours, theirs, calm, measures, mm, beside)
    for q in said:
        if q:
            q[0].update(part=part.name, area=f"{part.name} {int(8 * part.past[k])} {int(part.said[k, 0, 0]) // 5}", wide=f"{part.name} {int(4 * part.past[k])}")
    return calm is None, said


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
    t0, found, about = time.time(), {True: [], False: []}, []
    names, measures = [u.partition("=")[0] for u in a.unrolling], TRIED if a.look else [runs_on.MEASURE]
    global WORK
    for address in a.parts:
        folder = fetched(address, a.keep)
        part = Part(folder)
        if folder != address:
            subprocess.run(["rm", "-rf", folder], check=True)
        shares = [part.look_up(*u.split("=", 1)) for u in a.unrolling]
        (many, some), (_, others) = part.borders(a.places)
        views, mm = Views(part), runs_on.BY * tl_strip.STEP * part.unit / 1000
        places = [(k, n) for n, k in enumerate(others)] + ([] if a.look else [(k, None) for k in some])
        WORK = views, places, measures, mm
        with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
            got = pool.map(at_place, range(len(places)), chunksize=2)
        for border, q in got:
            if q and any(q):
                found[border].append(q)
        said = [sum(bool(q and any(q)) for border, q in got if border == which) for which in (True, False)]
        about.append(dict(part=part.name, pieces=len(part.place), shares=[round(s, 3) for s in shares], border_pieces=many, looked_at=len(some), said=said[0]))
        print(f"{part.name}: {len(part.place):,} pieces of sheet, " + ", ".join(f"{100 * s:.0f} % on {n}" for n, s in zip(names, shares)) + f"; at {many:,} of them the two part; of {0 if a.look else len(some)} such places {said[0]} can be asked,"
              f" of {len(others)} without a border {said[1]}; {(time.time() - t0) / 60:.0f} min", flush=True)
    if a.look:
        return runs_on.choose(found[False], measures, mm)
    out = dict(names=names, measure=measures[0], parts=about)
    for which, what in ((True, "where the two part"), (False, "where they agree")):
        some = [q[0] for q in found[which]]
        out[what] = runs_on.told(what, *names, [q[0] for q in some], runs_on.by_chance([q[1] for q in some], mm).mean(0))
    out["places"] = [[int(which), q[0][0]["part"], q[0][0]["wide"], q[0][0]["area"], round(q[0][0]["left"], 1), *(round(v, 3) for k in ("theirs", "ours") for v in q[0][0][k])] for which in (True, False) for q in found[which]]
    print("NUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
