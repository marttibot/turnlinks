#!/usr/bin/env python3
"""Other unrollings of the same scroll as witnesses for the numbers.  Part of TurnLinks, MIT licence.

usage: tl_witness.py RUN NAME=FOLDER[@UM] [NAME=FOLDER[@UM] ...] [--um 2.4] [--band 6] [--say 4] [--look]
       tl_witness.py RUN --none

FOLDER holds one unrolling as tifxyz, one folder for every winding. The last whole number in the name of such a folder is
the number of its winding (w+012, turn_012, w-30). The numbers may begin anywhere, and may also fall on the way outward.
UM is the voxel size of the positions. Without it the meta.json files say it ("voxel_size_um", "voxel_um" or "scale_factor"), else --um,
else it is that of the scan. All positions must belong to the scan of the run.

Every piece of sheet of the run is looked up on every unrolling: is there a surface within 2 voxels, how near does it lie,
and does the next winding lie clearly further away? RUN/<chunk>.wit keeps the number that it has there and how sure that is,
and "VOICES" in RUN/run.json says how many unrollings there are. From then on the solver hears them: where two neighbouring
pieces of sheet lie on an unrolling, it says how many windings are between them, with the weight SAY = 0.5 at most (a link
between two pieces weighs up to 1). So the numbers follow the scan first, and where the scan leaves it open, what the others
have found there. An unrolling is only asked about differences between places close to each other, so an error that it makes
elsewhere does no harm. But where it has lost sheets, the numbers follow it (docs/RESULTS.md): look at a witness first,
with --look. --none takes the witnesses away again.

--say 4 gives them a stronger voice than the scan (0.5 if it is not said). For one unrolling that keeps to its sheets better
than TurnLinks does by itself: then the run begins about where that one stands, and marks go on from there.

With --look the solver does not hear them, and the numbers of the run stay as they are. But "turnlinks.py live" can then lay
every sheet flat as each of the unrollings has it, and take over one that is right where the others are wrong. What they say lies in
RUN/<chunk>.see. Unrollings that are there already stay, also the witnesses; one of the same name is looked up again.
"""

import argparse
import glob
import json
import os
import re
import sys
import time

import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import vesdata

HIGH, FULL = 2.0, 0.6  # voxels: a surface further from a piece of sheet is not on it; one that is closer than FULL counts in full
CLEAR = 1.5  # voxels: so much further away the next winding must lie for a sure answer
BESIDE = 11.0  # voxels between a piece and the vertices that are asked
LEVEL = 0.8  # cosine between both normals


def number(name):
    """w+012 -> 12, w-30 -> -30, turn_012 -> 12, scroll1-30 -> 30"""
    found = re.search(r"(\d+)\D*$", name)
    return found and int(found.group(1)) * (-1 if re.search(r"(^|[wW_])-\d+\D*$", name) else 1)


def names(about):
    """The other unrollings that have been looked up in a run: the witnesses first, then those that are only looked at"""
    return [*(about.get("witnesses") or {}), *(about.get("beside") or {})]


def said(run, chunk, about):
    """What they say about every piece of a chunk: its number there, and how sure that is (pieces x unrollings x 2)"""
    parts = [(".wit", len(about.get("witnesses") or {})), (".see", len(about.get("beside") or {}))]
    return np.concatenate([np.fromfile(f"{run}/{chunk}{end}", np.int16).reshape(-1, n, 2) for end, n in parts if n], 1)


def begins(folder):
    """The angle in degrees at which this unrolling begins to count anew, if the folder of a winding says so"""
    if os.path.exists(folder + "/meta.json"):
        with open(folder + "/meta.json") as f:
            return (json.load(f).get("numbering") or {}).get("begins_deg")


class Unrolling:
    """The windings of one folder: number, positions (z y x in voxels of the run), and the turns since the first beginning"""

    def __init__(self, folder, um, unit, core, sense):
        self.core, self.sense, self.unit, self.um = core, sense, unit, um
        folders = [os.path.dirname(f) for f in glob.glob(folder + "/*/z.tif")]
        self.windings = sorted((number(os.path.basename(d)), d) for d in folders if number(os.path.basename(d)) is not None)
        if not self.windings:
            sys.exit(f"{folder} has no folders of tifxyz windings with a number in their name")
        self.sign, self.seam = 1, 0.0
        begin, radius = [], []
        some = [q for q in self.windings if not q[1].endswith("_gap")] or self.windings  # without the parts of ours that tl_onto.py has laid into gaps
        for w, d in some[:: max(1, len(some) // 40)]:  # where the windings begin, and which way they are counted
            x, ok = self.read(d)
            c = np.flatnonzero(ok.sum(0) > 0.2 * ok.sum(0).max(initial=1))
            if len(c) < 3:
                continue
            a = self.along(x, ok)[c]
            if a.max() - a.min() > 0.9:
                begin.append(a.min())
            radius.append((w, np.nanmean(np.hypot(*self.from_core(x[ok]).T))))
        if begin:
            self.seam = float(np.angle(np.exp(2j * np.pi * np.array(begin)).mean()) / (2 * np.pi))
        said = [q for q in (begins(d) for _, d in self.windings) if q is not None]
        if said:  # pieces of windings may begin anywhere, so they say it (tl_onto.py --renumbered)
            self.seam = (sense * max(set(said), key=said.count) / 360 + 0.5) % 1 - 0.5
        if len(radius) > 2 and np.corrcoef(np.array(radius).T)[0, 1] < 0:
            self.sign = -1

    def read(self, folder, finest=0):
        """positions and which of them are there. finest: um, a grid with less than half of this from one vertex to the next is thinned"""
        um, meta = self.um, {}
        if os.path.exists(folder + "/meta.json"):
            with open(folder + "/meta.json") as f:
                meta = json.load(f)
        if um is None:
            factor = meta.get("scale_factor") or (meta.get("coordinates") or {}).get("scale_factor")
            um = meta.get("voxel_size_um") or meta.get("voxel_um") or (self.scan / float(factor) if factor else None)
        self.size = um or self.other or self.scan
        each = max(1, int(finest * float(np.min(meta.get("scale") or 0)) / self.size))
        thin = slice(None, None, each), slice(None, None, each)
        x = np.stack([tifffile.imread(f"{folder}/{c}.tif")[thin].astype(np.float32) for c in "zyx"], -1)
        ok = np.isfinite(x).all(-1) & (x[..., 0] > 0) & (x[..., 2] > 0)
        if os.path.exists(folder + "/support.tif"):
            ok &= tifffile.imread(folder + "/support.tif")[thin] > 0
        return (x + 0.5) * (self.size / self.unit) - 0.5, ok

    def from_core(self, p):
        z = p[..., 0]
        return np.stack([p[..., 1] - np.interp(z, self.core[:, 0], self.core[:, 2]), p[..., 2] - np.interp(z, self.core[:, 0], self.core[:, 1])], -1)

    def angle(self, p):
        """Angle round the core in turns, growing outward along the sheet, without the whole ones"""
        v = self.from_core(p)
        return self.sense * np.arctan2(v[..., 0], v[..., 1]) / (2 * np.pi)

    def along(self, x, ok):
        """The same for every column of a winding, without jumps"""
        n = ok.sum(0)
        c, out = np.flatnonzero(n), np.full(ok.shape[1], np.nan)
        v = np.angle((np.exp(2j * np.pi * np.where(ok, self.angle(np.where(ok[..., None], x, 0)), 0)) * ok).sum(0)[c]) / (2 * np.pi)
        d = np.diff(v)
        out[c] = np.r_[v[:1], v[0] + np.cumsum(d - np.round(d))]
        return out

    def turns(self, w, x, ok):
        """Turns since the first winding began, at every vertex. The end of a winding may run past the place where they begin"""
        a, n = self.along(x, ok) - self.seam, ok.sum(0)
        c = n > 0
        a -= np.floor(np.average(a[c], weights=n[c]))
        own = self.angle(x) - self.seam
        return self.sign * w + own + np.round(a[None] - own)

    def counted(self, w, x, ok, cut):
        """The number at every vertex if the count steps at this angle (degrees), wherever the windings begin and end"""
        cut = self.sense * cut / 360
        return self.sign * np.round(self.turns(w, x, ok) - np.mod(self.angle(x) - cut, 1) - np.mod(cut - self.seam, 1))

    def vertices(self, low, high):
        """Position, normal and turns of all vertices between two heights"""
        parts = []
        for w, d in self.windings:
            x, ok = self.read(d)
            here = ok & (x[..., 0] > low) & (x[..., 0] < high)
            if here.sum() < 4 or min(x.shape[:2]) < 2:
                continue
            turns = self.turns(w, x, ok)
            r = np.flatnonzero(here.any(1))
            s = slice(max(r[0] - 1, 0), r[-1] + 2)
            g = np.where(ok[s][..., None], x[s], np.nan).astype(np.float32)
            side = []
            for axis in (0, 1):
                step = np.diff(g, axis=axis)
                gap = np.full_like(np.take(g, [0], axis), np.nan)
                a, b = np.concatenate([step, gap], axis), np.concatenate([gap, step], axis)
                side.append(np.where(np.isfinite(a + b), (a + b) / 2, np.where(np.isfinite(a), a, b)))
            normal = np.cross(*side)
            size = np.linalg.norm(normal, axis=-1)
            keep = here[s] & (size > 1e-6)
            parts.append((g[keep], (normal[keep] / size[keep][:, None]).astype(np.float32), turns[s][keep].astype(np.float32)))
        return [np.concatenate(v) for v in zip(*parts)] if parts else None


def ask(u, vertices, tree, place, normal, cut):
    """For pieces of sheet: their number on this unrolling, in our way of counting, and how sure that is, 0 (none) to 1"""
    p, n, turns = vertices
    d, k = tree.query(place, k=8, distance_upper_bound=BESIDE)
    ok, k = np.isfinite(d), np.where(np.isfinite(d), k, 0)
    high = np.abs(((place[:, None] - p[k]) * n[k]).sum(2))
    level = np.abs((normal[:, None] * n[k]).sum(2))
    cost = np.where(ok & (high < HIGH) & (level > LEVEL), high + 0.04 * d, np.inf)
    best, row = cost.argmin(1), np.arange(len(place))
    good, v, h = np.isfinite(cost[row, best]), k[row, best], high[row, best]
    a, here = u.angle(p[k]), u.angle(p[v])
    off = turns[k] - turns[v][:, None] - (a - here[:, None] - np.round(a - here[:, None]))  # 0 = the same winding
    following = np.where(np.isfinite(cost) & (np.abs(off) > 0.5), high, HIGH + CLEAR).min(1)  # how far away the nearest other one is
    sure = np.clip((HIGH - h) / (HIGH - FULL), 0, 1) * np.clip((following - h) / CLEAR, 0, 1)
    own = u.angle(place)
    total = turns[v] + (own - here - np.round(own - here))
    number = np.round(total - (own - u.sense * cut) % 1 - (u.sense * cut) % 1)
    return np.where(good, number, 0).astype(np.int16), np.where(good, np.round(1000 * sure), 0).astype(np.int16)


def write_settings(run, about):
    with open(run + "/run.json.part", "w") as f:
        json.dump(about, f)
    os.replace(run + "/run.json.part", run + "/run.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("unrolling", nargs="*", help="NAME=FOLDER or NAME=FOLDER@UM")
    ap.add_argument("--um", type=float, help="voxel size of the positions of all that have no @UM")
    ap.add_argument("--band", type=int, default=6, help="chunks at a time; fewer need less memory")
    ap.add_argument("--say", type=float, help="the weight of a witness at a link between two pieces, which itself weighs up to 1 (0.5)")
    ap.add_argument("--across", type=float, help="the same for a step from one sheet to the next (as --say)")
    ap.add_argument("--none", action="store_true", help="take all witnesses away")
    ap.add_argument("--look", action="store_true", help="only to look at them in a live session, the solver does not hear them")
    a = ap.parse_args()
    run, t0 = os.path.abspath(a.run), time.time()
    with open(run + "/run.json") as f:
        about = json.load(f)
    chunks, settings = about["chunks"], about.setdefault("settings", {})
    if not a.none and (not a.unrolling or any("=" not in u for u in a.unrolling)):
        ap.error("name the unrollings: NAME=FOLDER")
    new = [u.split("=")[0] for u in a.unrolling]
    if a.look and set(new) & set(about.get("witnesses") or {}):
        ap.error("this run has a witness of that name already")
    if a.none or not a.look:
        settings.pop("VOICES", None)
        about.pop("witnesses", None)
        gone = [".wit"] + [".see"] * a.none
        if a.none:
            about.pop("beside", None)
            settings.pop("SAY", None)
            settings.pop("ACROSS", None)
        write_settings(run, about)  # without witnesses until all have been asked
        for c in chunks:
            for end in gone:
                if os.path.exists(f"{run}/{c}{end}"):
                    os.remove(f"{run}/{c}{end}")
        if a.none:
            return print("no other unrollings any more")
    old = about.get("beside") or {}
    stay = [i for i, name in enumerate(old) if name not in new]  # of those that are only looked at
    if not a.look and len(stay) < len(old):  # they are heard from now on
        for c in chunks:
            np.fromfile(f"{run}/{c}.see", np.int16).reshape(-1, len(old), 2)[:, stay].tofile(f"{run}/{c}.see")
        about["beside"] = {name: q for name, q in old.items() if name not in new}
        write_settings(run, about)
    core = np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float)
    scan = vesdata.voxel_um(about)
    unit = scan * 2 ** vesdata.ct_level(about)
    Unrolling.scan, Unrolling.other, all_, told = scan, a.um, 0, []
    own = 0
    if os.path.exists(run + "/solve.json"):
        with open(run + "/solve.json") as f:
            solve = json.load(f)
        own = solve["label_max"] - solve["label_min"] + 1
    for u in a.unrolling:
        name, folder, um = re.fullmatch(r"([^=]+)=(.*?)(?:@([\d.]+))?", u).groups()
        one = Unrolling(folder, float(um) if um else None, unit, core, about["chirality"])
        told.append((name, one, []))
        way = "" if one.sign > 0 else ", counted inward"
        print(f"  {name}: {len(one.windings)} windings, positions in voxels of {one.size:.4g} um, they begin at {360 * one.seam * one.sense % 360:.0f} degrees{way}", flush=True)
        if not a.look and len(one.windings) < 0.9 * own:
            print(f"  This run counts {own}. If {name} has lost sheets, the numbers will follow it there. Look at it first: --look, then turnlinks.py live.")
    for i in range(0, len(chunks), a.band):
        pieces = {c: np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)[:, 2:8] for c in chunks[i : i + a.band]}
        pieces = {c: s for c, s in pieces.items() if len(s)}
        if not pieces:
            continue
        low, high = min(s[:, 0].min() for s in pieces.values()), max(s[:, 0].max() for s in pieces.values())
        out = {c: np.zeros((len(s), len(told), 2), np.int16) for c, s in pieces.items()}
        all_ += sum(len(s) for s in pieces.values())
        for j, (_, u, shares) in enumerate(told):
            v = u.vertices(low - 12, high + 12)
            if v is None:
                continue
            tree = cKDTree(v[0], balanced_tree=False, compact_nodes=False)
            for c, s in pieces.items():
                for k in range(0, len(s), 50000):
                    q = s[k : k + 50000]
                    normal = q[:, 3:] / (np.linalg.norm(q[:, 3:], axis=1, keepdims=True) + 1e-9)
                    number, sure = ask(u, v, tree, q[:, :3], normal, float(about.get("cut", 0)) / 360)
                    out[c][k : k + 50000, j] = np.stack([number, sure], 1)
                    shares.append((sure > 0).sum())
        for c, o in out.items():
            if a.look and stay:
                o = np.concatenate([np.fromfile(f"{run}/{c}.see", np.int16).reshape(len(o), len(old), 2)[:, stay], o], 1)
            o.tofile(f"{run}/{c}.new")
        print(f"  chunks {i + 1} to {min(i + a.band, len(chunks))} of {len(chunks)}, {time.time() - t0:.0f} s", flush=True)
    found = {name: dict(folder=u.windings and os.path.dirname(u.windings[0][1]), share=round(float(sum(s) / max(all_, 1)), 3)) for name, u, s in told}
    for c in chunks:
        if not os.path.exists(f"{run}/{c}.new"):
            open(f"{run}/{c}.new", "w").close()
    for c in chunks:
        os.replace(f"{run}/{c}.new", f"{run}/{c}" + (".see" if a.look else ".wit"))
    if a.look:
        about["beside"] = {**{name: q for name, q in old.items() if name not in new}, **found}
    else:
        settings["VOICES"], about["witnesses"] = len(told), found
        if a.say is not None:
            settings["SAY"] = a.say
        if a.across is not None:
            settings["ACROSS"] = a.across
    write_settings(run, about)
    print("  pieces of sheet with a winding: " + ", ".join(f"{n} {100 * q['share']:.0f} %" for n, q in found.items()))
    for n, q in found.items():
        if q["share"] < 0.05:
            print(f"  {n} has a winding at almost no piece of sheet. Is the voxel size of its positions right ({n}=FOLDER@9.6), and do they belong to this scan?")


if __name__ == "__main__":
    main()
