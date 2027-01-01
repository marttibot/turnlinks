#!/usr/bin/env python3
"""Turn numbers that keep to the marks of people.  Part of TurnLinks, MIT licence.

usage: tl_marks.py RUN MARKS [MARKS ...] [--um 9.6] [--rings [NUMBERED ...]] [--radius 1.0] [--weight W] [--patch-weight W]
                   [--part 0:2] [--dry] [--solved] [options of tl_parts.py]

A finished run is numbered once more, now with marks. MARKS can be
- a file with point collections of VC3D (*.json). Points with a winding number: the collection is a line across the
  sheets, and from point to point the number has to rise as the marks say. Points without a number, or all with the
  same: they lie on one sheet, in the order of the file. Collections with "winding_is_absolute" share one level.
- fibres that were traced in VC3D: its object store itself (*.vcobj, or ssh://NAME@HOST:PORT for one that a server keeps,
  tl_store.py), all of them as its "Export Fibers" writes them, or single ones (*.json). A fibre stays on one sheet, however often it goes round. The links that people have set
  between two fibres count, too: there both lie on one winding, or on two neighbouring ones.
- fibres with the number of their winding, counted through the whole scroll: a table (*.csv) with the columns winding, x, y, z and
  fibre, or points as the team makes them for its spiral fit of PHerc. 332 (*.json). src/tl_numbered.py says more about both.
- patches.npz of src/eval/handmade.py fetch, or a folder of tifxyz patches: every patch lies on one sheet, and two patches
  that touch each other lie on neighbouring sheets.
--um is the voxel size of the positions in the *.json files (the volume that was open in VC3D), if they do not say it
themselves ("voxel_size_um", as the files of tl_live.py do). Patches say it in their meta.json, or are in voxels of the scan,
as fibres are.

Every mark is put on the piece of sheet under it, and on the pieces of the same sheet within --radius mm, as the run has
them. Each of them is tied to one piece in the middle of the collection by a further relation: "the number here is the
number there plus so many sheets", with the weight --weight. A link between two neighbouring pieces weighs up to 1, and up to
0.5 more for every witness (tl_witness.py); a mark weighs 12 times that, a patch 6 times.
So marks do not overrule the scan by force. One that contradicts everything around it is left alone, and many that
agree move the numbers of a whole region. The solver finds the exact minimum of the cost with these relations. On which pieces a
fibre runs is read from the numbers as they are. Where they were wrong it can be the next sheet: so while a fibre still lies on
two sheets, all are tied again by the new numbers and solved once more (--rounds).

--rings: if points say which winding they lie on, counted through the whole scroll, they are first taken together, and a winding that is
missing or too many by them is put right all the way round and at every height (src/tl_numbered.py). A few fibres with a number do
little without this: each is satisfied by a small tear beside it. The points are those of NUMBERED, which are marks, too, or those among MARKS.

The marks themselves, with the numbers that they have got, go to RUN/marks_points.npy (a fibre as a narrow strip of its sheet): the
surfaces are drawn through them, also where the surface prediction shows no sheet, or only the next one. So the surfaces have
to be made again after this ("turnlinks.py marks" does both). RUN/unmarked keeps the numbers without marks. --part 0:2 takes
only every second collection and patch, to test the result on the others (eval/handmade.py score ... --part 1:2). --dry only
writes RUN/marks.bin. --solved: the numbers keep to these marks already (tl_live.py), only RUN/marks_points.npy is due, also
of the marks from before.
"""

import argparse
import csv
import glob
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import uuid

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, HERE + "/eval"]
import tl_store
import tl_vc3d
import vesdata

HEIGHT = 2.2  # voxels: so far from the middle of a piece of sheet a mark still lies on it
CLOSE = 0.6, 1.6  # voxels: a patch that lies closer than the first counts in full, further than the second not at all: 99 % of the
# pieces within 0.6 voxels of a verified patch turned out to be on its sheet, 78 % of those between 1.8 and 2.2
BESIDE, MANY = 17.0, 12  # voxels: and so far beside it; pieces lie a window apart. So many of them are looked at beside a point
LIFT = 0.8, 2.2  # voxels: so far outside of the detected surface run the fibres round the scroll, and those along the scroll, on the
# back of the sheet. Measured on 900 fibres that people have traced in Scroll 1 and PHerc0332: at this height they hang together best
DEPTHS, FEW = np.arange(-3.0, 5.51, 0.25), 6  # voxels: but a fibre of so many points looks for a height of its own among these. One that
# lies only 40 um beside the usual one, in a scan of 9 um, would else be tied to the neighbour or to nothing
CLING, GAIN = 0.05, 0.2  # voxels: one voxel away from the usual height costs so much a point, and it is left only if a point gains so much
TRACED, FINE = (2.2, 3.0), 5.0  # voxels: and so far from this height a piece still counts as one of the fibre. Nobody traces a straight line, and
# in a scan with voxels of more than 5 um it is less straight than in a finer one, reach()
STRIP = 3.0, 4.0  # voxels: points along the strip of a fibre, and across
WIDER = 24, BESIDE + 3.5  # so many pieces, and so far away in voxels, are looked at for the height of its own
OWN, NEAR = (5.0, 12.0), 4.0  # voxels: a fibre belongs to a piece with its number up to so far from the usual height, and beside it; points: so far along it the height says something
OURS = "TurnLinks:"  # collections with this name are places to look at (tl_live.py --places), and no marks
SWITCH = 6.0  # voxels: the points of a fibre have to lie so much closer to another sheet, all together, before they count for it
SURE, LINK = 100.0, 4  # the weight of a mark that somebody has set in live, and so many ties of this weight for a link between two traced fibres
WHOLE = 3  # the first step answers with this if no fibre lies on two sheets any more
RECORD = np.dtype([("chunk_a", "<i4"), ("a", "<i4"), ("chunk_b", "<i4"), ("b", "<i4"), ("d", "<i4"), ("weight", "<f4")])


def reach(about):
    """How far from the height at which a traced fibre runs does a piece of sheet still belong to it, in voxels of the run? about: its run.json"""
    return float(os.environ.get("TRACED") or TRACED[vesdata.voxel_um(about) > FINE])


class Pieces:
    """All sheetlets of a run with their numbers; the ones that lie in two chunks are taken from the first."""

    def __init__(self, run):
        with open(run + "/run.json") as f:
            self.about = json.load(f)
        self.core = np.array([[c[0], c[-2], c[-1]] for c in self.about["core"]], float)
        self.sense, self.cut, self.reach = self.about["chirality"], float(self.about.get("cut", 0)) / 360, reach(self.about)
        place, normal, number, chunk, index, top = [], [], [], [], [], -1
        for c in self.about["chunks"]:
            s = np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)
            lab = np.fromfile(f"{run}/{c}.lab", np.int32).reshape(-1, 4)
            new = np.flatnonzero((s[:, 0] > top) & (s[:, 9] > 0.15))
            top = max(top, s[:, 0].max(initial=-1))
            n = s[new, 5:8] / np.linalg.norm(s[new, 5:8], axis=1, keepdims=True) * lab[new, 1:2]
            place.append(s[new, 2:5])
            normal.append(n.astype(np.float32))
            number.append(lab[new, 0])
            chunk.append(np.full(len(new), int(c[1:]), np.int32))
            index.append(new.astype(np.int32))
        self.place, self.normal, self.number, self.chunk, self.index = (np.concatenate(v) for v in (place, normal, number, chunk, index))
        self.angle = self.turn(self.place)
        self.by_z = np.argsort(self.place[:, 0], kind="stable").astype(np.int32)
        self.z = self.place[self.by_z, 0]

    def turn(self, p):
        """Angle round the core, in turns, without the whole ones."""
        x = p[:, 2] - np.interp(p[:, 0], self.core[:, 0], self.core[:, 1])
        y = p[:, 1] - np.interp(p[:, 0], self.core[:, 0], self.core[:, 2])
        return (np.arctan2(y, x) / (2 * np.pi)).astype(np.float32)

    def steps(self, angle):
        """How often the cut was passed at this angle, which goes on over the whole turns: number = sheet + steps"""
        return self.sense * np.floor(angle - self.cut).astype(np.int64)

    def beside(self, points, band=96.0, lift=0.0, raw=False, many=MANY, far=BESIDE + 2, high=HEIGHT):
        """The pieces of sheet at every point, for some points at a time: which points, the pieces next to each, how far the point lies
        from each (a little is added for what lies beside it, inf = it does not lie on it), and its height above the middle of the
        piece, or above a place `lift` voxels further out (one number, or one for every point)"""
        lift = np.broadcast_to(np.asarray(lift, np.float32), len(points))
        order = np.argsort(points[:, 0], kind="stable")
        zp = points[order, 0]
        for low in np.arange(zp[0], zp[-1] + 1e-3, band):
            i, j = np.searchsorted(zp, [low, low + band])
            u, v = np.searchsorted(self.z, [low - far - 1, low + band + far + 1])
            if j <= i or v <= u:
                continue
            here = self.by_z[u:v]
            tree = cKDTree(self.place[here])
            for q in np.array_split(order[i:j], max(1, (j - i) // 200000)):
                d, k = tree.query(points[q], k=min(many, len(here)), distance_upper_bound=far)
                d, k = d.reshape(len(q), -1), k.reshape(len(q), -1)
                ok, k = np.isfinite(d), here[np.where(np.isfinite(d), k, 0)]
                way = points[q][:, None] - self.place[k]
                h = (way * self.normal[k]).sum(2)
                beside = np.sqrt(np.maximum((way * way).sum(2) - h * h, 0))
                if raw:
                    yield q, k, np.where(ok, beside, np.inf), h
                    continue
                h = np.abs(h - lift[q][:, None])
                yield q, k, np.where(ok & (h < high), h + 0.05 * beside, np.inf), h

    def under(self, points, lift=0.0):
        """The piece of sheet under every point, -1 = none, and how far the point lies from its middle, or from a place `lift` above it"""
        found, height = np.full(len(points), -1, np.int64), np.full(len(points), 99.0)
        for q, k, cost, h in self.beside(points, lift=lift):
            m, row = cost.argmin(1), np.arange(len(q))
            good = np.isfinite(cost[row, m])
            found[q[good]], height[q[good]] = k[row, m][good], h[row, m][good]
        return found, height

    def follow(self, points, line, turn):
        """The same for fibres. line: which fibre every point belongs to; turn: the angle round the core, without jumps"""
        piece, cost, found = np.zeros((len(points), MANY), np.int64), np.full((len(points), MANY), np.inf), np.full(len(points), -1, np.int64)
        for q, k, c, _ in self.beside(points, high=self.reach):
            piece[q, : k.shape[1]], cost[q, : k.shape[1]] = k, c
        off = self.angle[piece] - turn[:, None]
        level = self.number[piece] - self.steps(turn[:, None] + off - np.round(off))
        for some in np.split(np.arange(len(points)), np.flatnonzero(np.diff(line)) + 1):
            way = one_sheet(level[some], cost[some], self.reach)
            found[some] = np.where(way >= 0, piece[some, way], -1)
        return found

    def depths(self, points, line, usual):
        """How far outside of the detected surface every fibre runs, own_depth(). line: which one every point belongs to; usual: what is
        expected there. Answers for every point"""
        height, beside, out = np.zeros((len(points), WIDER[0]), np.float32), np.full((len(points), WIDER[0]), np.inf, np.float32), np.array(usual, np.float32)
        for q, k, side, h in self.beside(points, raw=True, many=WIDER[0], far=WIDER[1]):
            height[q, : k.shape[1]], beside[q, : k.shape[1]] = h, side
        for some in np.split(np.arange(len(points)), np.flatnonzero(np.diff(line)) + 1):
            out[some] = own_depth(height[some], beside[some], float(usual[some[0]]))
        return out

    def onto(self, points, lift):
        """Points that lie so far outside of their sheet, moved onto it. lift: one number, or one for every point"""
        k, out = self.under(points, lift)[0], from_core(self, points)
        out = np.c_[np.zeros(len(out)), out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-3)]
        return (points - np.reshape(lift, (-1, 1)) * np.where(k[:, None] >= 0, self.normal[k], out)).astype(np.float32)

    def fibre_onto(self, points, usual):
        """The points of one traced fibre, moved onto its sheet from the height at which it runs"""
        return self.onto(points, self.depths(points, np.zeros(len(points), int), np.full(len(points), usual, np.float32)))

    def around(self, some, radius):
        """Pieces of the same sheet around the given ones: [(place in some, piece)]"""
        rows, low = [], np.inf
        for i in np.argsort(self.place[some, 0], kind="stable"):
            s = some[i]
            z = self.place[s, 0]
            if not low <= z < low + 96:  # a tree for some planes at a time
                low = z
                u, v = np.searchsorted(self.z, [low - radius, low + 96 + radius])
                far, tree = self.by_z[u:v], cKDTree(self.place[self.by_z[u:v]])
            near = far[tree.query_ball_point(self.place[s], radius)]
            off = np.abs((self.place[near] - self.place[s]) @ self.normal[s])
            turn = self.angle[near] - self.angle[s]
            sheet = self.number[near] - self.steps(self.angle[s] + turn - np.round(turn))
            same = (off < 3 + 0.08 * radius) & (sheet == self.number[s] - self.steps(self.angle[s]))
            rows.append(np.c_[np.full(same.sum(), i), near[same]])
        return np.concatenate(rows) if rows else np.zeros((0, 2), np.int64)


def keep_unmarked(run):
    """RUN/unmarked: the numbers without marks, kept before the first marks come in"""
    keep = run + "/unmarked"
    if not os.path.exists(keep + "/ready"):
        shutil.rmtree(keep, ignore_errors=True)
        os.makedirs(keep)
        with open(run + "/run.json") as f:
            for name in ["solve.json"] + [c + ".lab" for c in json.load(f)["chunks"]]:
                shutil.copy(f"{run}/{name}", f"{keep}/{name}")
        open(keep + "/ready", "w").close()
    return keep


def forget(run):
    """The marks no longer count: the numbers are to be made anew."""
    for name in ["marks.bin", "marks_points.npy", "marks_points_packed.npy", "marks_from.json", "marks_taken.json", *(n for n in os.listdir(run) if n.startswith("state_marks"))]:
        if os.path.exists(f"{run}/{name}"):
            os.remove(f"{run}/{name}")
    shutil.rmtree(run + "/unmarked", ignore_errors=True)


def follow_line(turn):
    """The angle along a row of points, without jumps"""
    return np.concatenate([turn[:1], turn[0] + np.cumsum(np.diff(turn) - np.round(np.diff(turn)))])


def own_depth(height, side, usual):
    """How far outside of the detected surface does a traced fibre run? People do not follow the same layer of a sheet everywhere, and in
    another scan the detected surface can lie elsewhere in it. So a fibre takes the height at which its points, all together, fit the
    detected pieces best, if that is clearly better than at the usual one. The numbers of the pieces do not count here: else its own
    mark could move it. height, side: [points, pieces of sheet beside each], how high the point lies above a piece, and how far
    beside it, in voxels (inf = there is none)"""
    if len(side) < FEW:
        return usual
    far = np.where(side <= BESIDE + 2, 0.05 * side, np.inf)
    price = lambda lift: np.minimum(np.abs(height - lift) + far, HEIGHT).min(1).mean()
    cost = np.array([price(lift) for lift in DEPTHS])
    own = int((cost + CLING * np.abs(DEPTHS - usual)).argmin())
    return float(DEPTHS[own]) if price(usual) - cost[own] >= GAIN else usual


def one_sheet(level, cost, high=HEIGHT):
    """Where does a line run that follows one sheet, like a traced fibre? level, cost: [points, pieces of sheet beside each], the
    number of a piece, and how far the point lies from it, in voxels (inf = it is not there). Where sheets lie close together, the
    piece next to a point can belong to the neighbour, above all where the scan does not show the sheet itself. So the line may
    change from one number to another, but only where the points of a few millimetres say so: every change costs SWITCH, a point
    without a piece `high`, and the way with the least cost is taken. Answers for every point which of its pieces, -1 = none"""
    levels = np.unique(level[np.isfinite(cost)])
    if not len(levels):
        return np.full(len(level), -1)
    row, rows = np.arange(len(levels)), np.arange(len(level))
    each = np.where(level[:, :, None] == levels, cost[:, :, None], np.inf)  # [points, pieces, levels]
    piece = each.argmin(1)
    price = np.minimum(each.min(1), high)
    best, came = np.zeros(len(levels)), []
    for step in price:
        stay = best <= best.min() + SWITCH
        came.append(np.where(stay, row, best.argmin()))
        best = np.where(stay, best, best.min() + SWITCH) + step
    k, way = int(best.argmin()), np.zeros(len(level), int)
    for j in rows[::-1]:
        way[j], k = k, int(came[j][k])
    return np.where(price[rows, way] < high, piece[rows, way], -1)


def fibres(file, about=None):
    """The fibres that were traced in VC3D and are in this file: one, all of them as its "Export Fibers" writes them, or the object
    store in which it keeps them; none, if it is another file. about: of the run; what was traced in another scan is left out"""
    if tl_store.is_one(file):
        found = tl_store.fibres(file)
    else:
        with open(file) as f:
            found = json.load(f)
        if found.get("type") == "vc3d_fiber":
            found = [found if "filename" in found or "uuid" in found else dict(found, filename=os.path.basename(file))]
        else:
            found = found.get("point_collections", []) if found.get("type") == "vc3d_fiber_collection" else []
    scan = re.search(r"\d{14}", os.path.basename((about or {}).get("ct") or ""))
    found = [dict(f, line_points=set_by_people(f)) for f in found if f.get("line_points") is not None]
    there = [f for f in found if len(f["line_points"]) > 1]
    if scan:
        tl_vc3d.brought({called(f): f for f in there}, scan.group())  # from another volume of the same scroll, if we know how it lies
    mine = [f for f in there if not scan or (f.get("coordinates") or {}).get("volume_uuid") in (None, "", scan.group())]
    if len(mine) < len(there):
        print(f"  {os.path.basename(file)}: {len(there) - len(mine)} of {len(there)} fibres were traced in another scan and are left out", flush=True)
    return mine


def set_by_people(found):
    """The line of a fibre between the outermost points that somebody has set. Beyond them VC3D goes on by itself, for about 3 mm;
    that is a guess, and VC3D does not count it either. Fewer than two such points: nothing yet. A file that does not tell of
    these points: the whole line"""
    line, there = np.asarray(found["line_points"], float).reshape(-1, 3), found.get("control_points")
    if there is None:
        return line
    at = [int(((line - (q["position"] if isinstance(q, dict) else q)) ** 2).sum(1).argmin()) for q in there] if len(line) else []
    return line[min(at) : max(at) + 1] if len(at) > 1 else line[:0]


def called(fibre):
    """The name by which the links of other fibres call it"""
    return os.path.basename(fibre.get("filename") or fibre.get("uuid", "fibre") + ".json")


def sign(found):
    """A short name for a fibre, a link or a collection (its name, points, numbers) as it is now: another one as soon as something
    about it has changed"""
    if isinstance(found, dict):
        text = called(found).encode() + np.round(np.asarray(found["line_points"], float), 1).tobytes()
    else:
        text = json.dumps([np.round(q, 1).tolist() if isinstance(q, np.ndarray) else q for q in found]).encode()
    return hashlib.sha256(text).hexdigest()[:16]


def voxel(fibre, scan):
    """In voxels of what size are the places in the file of a fibre? scan: the voxel size of the scan in which it was traced"""
    return fibre.get("voxel_size_um") or scan / float((fibre.get("coordinates") or {}).get("scale_factor") or 1)


def links(some, scan, unit):
    """What people have said in VC3D about two fibres at a place where they meet: [(one, its place, the other, its place, windings from
    the one to the other)], the fibres by name, the places z y x in voxels of the run. "branches": both lie on one winding.
    "adjacent_branches": on two neighbouring ones. Then the fibre that runs along the scroll, on the back of its sheet, lies further
    in than the one that runs round it, on the front of the next sheet. Links that VC3D has set by itself and that nobody has
    looked at are left out"""
    there, out = {called(f): f for f in some}, {}
    way = lambda f: next((v for v in ((f.get("hv_classification") or {}).get(k) for k in ("manual_tag", "automatic_tag")) if v), "")
    for f in some:
        for key, more in (("branches", 0), ("adjacent_branches", 1)):
            for q in f.get(key) or []:
                name = os.path.basename(q.get("branch_file") or "")
                if name not in there or q.get("auto"):
                    continue
                ends = [(called(f), q["control_point_position"]), (name, q["branch_control_point_position"])]
                ends = [(n, (np.array(p, float)[::-1] + 0.5) * voxel(f, scan) / unit - 0.5) for n, p in ends]
                if more:
                    ends.sort(key=lambda e: way(there[e[0]]) != "V")
                    if [way(there[e[0]]) for e in ends] != ["V", "H"]:
                        continue
                else:
                    ends.sort(key=lambda e: e[0])
                out[tuple((n, *np.round(p, 1).tolist()) for n, p in ends)] = (*ends[0], *ends[1], more)  # both files tell of it
    return list(out.values())


def fibre(found, um, every=0.5):
    """The line of a fibre that was traced in VC3D, x y z, one point every half millimetre, and how far outside of the detected
    surface it runs, in voxels of the run. um: of its own voxels"""
    p = np.array(found["line_points"], float).reshape(-1, 3)
    step = np.diff(p, axis=0)
    way = np.r_[0, np.cumsum(np.linalg.norm(step, axis=1))] * um / 1000
    some = np.unique(np.searchsorted(way, np.arange(0, way[-1] + every, every)).clip(0, len(p) - 1))
    return p[some], LIFT[int(np.abs(step[:, 2]).sum() * um / 1000 > 0.7 * way[-1])]


def way_of(found, scan, unit):
    """The same line in voxels of the run, z y x"""
    um = voxel(found, scan)
    at, lift = fibre(found, um)
    return ((at[:, ::-1] + 0.5) * um / unit - 0.5).astype(np.float32), lift


def set_points(found, scan, unit):
    """The points of a traced fibre that somebody has set, z y x in voxels of the run, and the way of the fibre at each of them"""
    um, line, there = voxel(found, scan), np.asarray(found["line_points"], float).reshape(-1, 3), found.get("control_points")
    p = np.array([q["position"] if isinstance(q, dict) else q for q in (there if there is not None else [])], float).reshape(-1, 3)
    if not len(p) or len(line) < 2:
        return np.zeros((0, 6))
    k = np.array([np.linalg.norm(line - q, axis=1).argmin() for q in p])
    way = line[np.minimum(k + 4, len(line) - 1)] - line[np.maximum(k - 4, 0)]
    return np.c_[(p[:, ::-1] + 0.5) * um / unit - 0.5, way[:, ::-1] / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]]


def nearest(line, there, place):
    """Which point of a traced fibre is the nearest to a place, of those that lie on a piece of sheet (there)? None if it is more
    than a millimetre away, two points"""
    far = np.linalg.norm(line - place, axis=1)
    j = int(far.argmin())
    near = [i for i in range(max(0, j - 2), min(len(line), j + 3)) if there[i]]
    return min(near, key=lambda i: far[i]) if near else None


def points_file(found, um, scan=None):
    """Collections of points as a file for VC3D. The object store of VC3D asks for more than the older versions did: no two points of
    a file may have the same id, every collection has an identity (here: made of what is in it), and the file says which scan its
    positions belong to. um: size of a voxel in which they are given; scan: the configuration of the scroll"""
    first = 1
    for c in found.values():
        c["points"] = {str(first + k): p for k, p in enumerate(c["points"].values())}
        first += len(c["points"])
        c["uuid"] = str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(["turnlinks", c.get("name", ""), [[p["p"], p.get("wind_a")] for p in c["points"].values()]])))
    there = {}
    if scan and scan.get("ct"):
        many = vesdata.voxel_um(scan) / um
        there = vesdata.frame(scan["ct"], 1 if abs(many - 1) < 1e-3 else round(many, 6))
    return dict(vc_pointcollections_json_version="1", voxel_size_um=um, **there, collections=found)


def collections(file, um, unit, part=(0, 1), scan=None, onto=None, traced=None):
    """[(positions z y x in voxels of the run, wanted sheets, absolute?, name)]. part: the k-th of every n collections.
    A fibre that was traced in VC3D is one collection of points on one sheet. Its positions are in voxels of the scan (scan: their
    size), and `onto` moves them from the layer in which it runs to the detected surface. traced: fibres(file), if it is known"""
    traced = fibres(file) if traced is None else traced
    if traced or tl_store.is_one(file):
        lines = [(*way_of(f, scan or um, unit), called(f)) for f in traced]
        return [(onto(p, lift) if onto else p, np.zeros(len(p)), False, name) for p, lift, name in lines]
    with open(file) as f:
        found = json.load(f)
    um, found, out = found.get("voxel_size_um", um), [c for c in found.get("collections", {}).values() if not c.get("name", "").startswith(OURS)], []
    for c in found[part[0] :: part[1]]:
        p, whole = list(c["points"].values()), bool(c["metadata"].get("winding_is_absolute"))
        w = np.array([np.nan if q.get("wind_a") is None else q["wind_a"] for q in p], float)
        has = np.isfinite(w)
        whole = whole and bool(has.any())
        if not has.all() and has.sum() > (not whole):  # forgotten; they do not say that all lie on one sheet
            print(f"  {c.get('name', '')}: {(~has).sum()} of {len(p)} points have no winding number and are left out", flush=True)
            p, w = [q for q, ok in zip(p, has) if ok], w[has]
        if not p or (len(p) < 2 and not whole):
            continue
        at = (np.array([q["p"] for q in p], float)[:, ::-1] + 0.5) * um / unit - 0.5
        if np.isfinite(w).all():
            o = np.argsort(w, kind="stable")
            at, w = at[o], w[o]
        else:
            w = np.zeros(len(p))
        out.append((at.astype(np.float32), w, whole, c.get("name", "")))
    return out


def patches(source, um, unit):
    """Points of all patches: position, number of the patch, row and column. um: voxel size where a patch does not say it"""
    if source.endswith(".npz"):
        d = np.load(source)
        return d["points"], d["patch"], d["row"], d["column"]
    import tifffile

    rows = []
    for k, folder in enumerate(sorted(os.path.dirname(f) for f in glob.glob(source + "/*/meta.json"))):
        x, y, z = (tifffile.imread(f"{folder}/{c}.tif").astype(np.float32) for c in "xyz")
        there = (x > 0) & (z > 0)
        r, c = np.nonzero(there)
        with open(folder + "/meta.json") as f:
            size = json.load(f).get("voxel_size_um", um)
        p = (np.stack([z[there], y[there], x[there]], 1) + 0.5) * size / unit - 0.5
        rows.append((p, np.full(len(p), k), r, c))
    if not rows:
        sys.exit(f"no patches in {source}")
    return tuple(np.concatenate(v) for v in zip(*rows))


def tie(pieces, who, group, sheet, weight, records, place=None, hubs=None):
    """Relations of the pieces `who` to one piece of their group. sheet = wanted number of each, up to one level per group.
    place: a dictionary that gets, for every group, its first relation in records and how many there are; hubs: one that gets the piece to
    which its others are tied, and the number wanted there"""
    o = np.lexsort((-weight, who, group))  # the best mark on a piece comes first
    who, group, sheet, weight = who[o], group[o], sheet[o], weight[o]
    once = np.r_[True, (np.diff(group) != 0) | (np.diff(who) != 0)]
    who, group, sheet, weight = who[once], group[once], sheet[once], weight[once]
    edges = np.flatnonzero(np.r_[True, np.diff(group) != 0, True])
    kept = asked = 0
    first = sum(map(len, records))
    for a, b in zip(edges[:-1], edges[1:]):
        if b - a < 2:
            continue
        level = pieces.number[who[a:b]] - sheet[a:b]
        value, count = np.unique(level, return_counts=True)
        usual = value[count.argmax()]
        good = np.flatnonzero(level == usual) + a
        middle = np.median(pieces.place[who[good]], axis=0)
        hub = good[np.linalg.norm(pieces.place[who[good]] - middle, axis=1).argmin()]
        rest = np.r_[a:hub, hub + 1 : b]
        r = np.zeros(len(rest), RECORD)
        r["chunk_a"], r["a"] = pieces.chunk[who[hub]], pieces.index[who[hub]]
        r["chunk_b"], r["b"] = pieces.chunk[who[rest]], pieces.index[who[rest]]
        r["d"], r["weight"] = sheet[rest] - sheet[hub], weight[rest]
        records.append(r)
        if place is not None:
            place[int(group[a])] = first, len(r)
        if hubs is not None:
            hubs[int(group[a])] = int(who[hub]), int(sheet[hub])
        first += len(r)
        kept += count.max()
        asked += b - a
    return kept, asked


def normals(points, group, many=9):
    """Normal of the surface through the points of the same group around each point; its sign is not known"""
    out = np.zeros(points.shape, np.float32)
    order = np.argsort(points[:, 0], kind="stable")
    for low in range(0, len(points), 400000):  # a thick slice at a time; a few points at its edges have fewer neighbours
        q = order[low : low + 400000]
        d, k = cKDTree(points[q]).query(points[q], k=min(many, len(q)), distance_upper_bound=30.0)
        ok = np.isfinite(d)
        k = np.where(ok, k, 0)
        ok &= group[q][k] == group[q][:, None]
        way = (points[q][k] - points[q][:, None]) * ok[..., None]
        way -= (way.sum(1) / ok.sum(1)[:, None])[:, None] * ok[..., None]
        value, vector = np.linalg.eigh(np.einsum("nki,nkj->nij", way, way))
        flat = value[:, 1] > 4 * value[:, 0] + 1e-3  # three points in one line have no normal
        out[q] = np.where(flat[:, None], vector[:, :, 0], 0)
    return out


def write_points(run, pieces, groups, before=None):
    """RUN/marks_points.npy: z y x, outward normal, number, group (below 0: a traced fibre). The number is that of the solution: most
    pieces of a group agree on one level. before: points of older marks whose files are not here (a run that was packed, tl_pack.py)"""
    rows, first = [], 0
    if before is not None and len(before):
        rows, first = [before], int(np.abs(before[:, 7]).max()) + 1
    for who, group, sheet, points, of, wanted, normal, high in groups:
        level = pieces.number[who] - sheet
        o = np.lexsort((level, group))
        key = np.flatnonzero(np.r_[True, (np.diff(group[o]) != 0) | (np.diff(level[o]) != 0)])
        count, g, v = np.diff(np.r_[key, len(o)]), group[o][key], level[o][key]
        best = np.lexsort((count, g))
        last = np.flatnonzero(np.r_[np.diff(g[best]) != 0, True])  # the commonest level of every group
        g, v, share = g[best][last], v[best][last], count[best][last] / np.bincount(np.searchsorted(g[best][last], group))
        at = np.clip(np.searchsorted(g, of), 0, len(g) - 1)
        ok = (g[at] == of) & (share[at] > 0.5)
        p, n = points[ok], normal[ok]
        none = np.abs(n).sum(1) < 0.5
        way = from_core(pieces, p[none])
        n[none] = np.c_[np.zeros(none.sum()), way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-3)]
        whole = np.c_[p, n, (v[at] + wanted)[ok], (at + first)[ok]].astype(np.float32)
        fibre = np.isfinite(high[ok])
        if fibre.any():
            whole[fibre, :3] = on_own_sheet(pieces, p[fibre], n[fibre], whole[fibre, 6].astype(np.int64), of[ok][fibre], high[ok][fibre])
            whole = np.concatenate([whole[~fibre], ribbon(pieces, whole[fibre])])
        rows.append(whole)
        first += len(g)
    rows = np.concatenate(rows)
    np.save(run + "/marks_points.part.npy", rows[np.argsort(rows[:, 0], kind="stable")])
    os.replace(run + "/marks_points.part.npy", run + "/marks_points.npy")
    print(f"  {len(rows)} points of the marks for the surfaces", flush=True)


def on_own_sheet(pieces, points, normal, number, of, high):
    """Where does the sheet of a traced fibre run? On the detected piece with its number, where there is one; else as far inside of
    the fibre as it does beside this place, and not on the neighbour that happens to lie there. number: of the solution at every point;
    high: how far a fibre of this kind runs outside of its sheet, nan = no fibre, the point stays"""
    out, own = np.array(points, np.float32), np.full(len(points), np.nan, np.float32)
    part = lambda k: (k - pieces.cut) % 1
    here = part(pieces.turn(points).astype(float))
    for q, k, side, h in pieces.beside(points, raw=True):
        there = (side < OWN[1]) & (np.abs(h - high[q][:, None]) < OWN[0])
        there &= pieces.number[k] - pieces.sense * np.round(here[q][:, None] - part(pieces.angle[k].astype(float))).astype(np.int64) == number[q][:, None]
        cost = np.where(there, np.abs(h - high[q][:, None]) + 0.05 * side, np.inf)
        m, row = cost.argmin(1), np.arange(len(q))
        good = np.isfinite(cost[row, m])
        own[q[good]] = h[row, m][good]
        out[q[good]] = (points[q] - h[row, m][:, None] * pieces.normal[k[row, m]])[good]
    for some in np.split(np.arange(len(points)), np.flatnonzero(np.diff(of)) + 1):
        if not len(some) or np.isnan(high[some[0]]):
            continue
        known = np.flatnonzero(np.isfinite(own[some]))
        gap = np.flatnonzero(np.isnan(own[some]))
        if len(gap):
            w = np.exp(-(((gap[:, None] - known) / NEAR) ** 2))
            h = (w @ own[some][known] + 0.5 * high[some[0]]) / (w.sum(1) + 0.5)
            out[some[gap]] = points[some[gap]] - h[:, None] * normal[some[gap]]
    fibre = np.isfinite(high)
    print(f"  {fibre.sum()} points of fibres: {np.isfinite(own[fibre]).mean():.0%} on a detected piece with their number", flush=True)
    return out


def ribbon(pieces, rows, gap=48.0):
    """The points of fibres, half a millimetre apart, as a narrow strip of their sheet with as many points as a detected piece has:
    so the surfaces can follow a fibre also where only the next sheet was detected. Their groups are below 0"""
    a, b = rows[:-1], rows[1:]
    way = b[:, :3] - a[:, :3]
    far = np.linalg.norm(way, axis=1)
    ok = (a[:, 7] == b[:, 7]) & (far < gap) & (far > 0)
    many = np.where(ok, np.ceil(far / STRIP[0]).astype(int), 1)
    first = np.repeat(np.arange(len(a)), many)
    t = (np.arange(len(first)) - np.repeat(np.r_[0, np.cumsum(many)[:-1]], many)) / many[first]
    p = a[first, :3] + t[:, None] * np.where(ok[first][:, None], way[first], 0)
    side = np.where((a[:, 3:6] * b[:, 3:6]).sum(1) < 0, -1, 1)[first][:, None]
    n = (1 - t)[:, None] * a[first, 3:6] + np.where(ok[first], t, 0)[:, None] * side * b[first, 3:6]
    p, n, first = np.r_[p, rows[-1:, :3]], np.r_[n, rows[-1:, 3:6]], np.r_[first, len(rows) - 1]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    along = np.r_[np.where(ok[:, None], way / np.maximum(far, 1e-6)[:, None], 0), np.zeros((1, 3), np.float32)][first]
    across = np.cross(n, along)
    across /= np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-6)
    p = np.concatenate([p + d * across for d in (-STRIP[1], 0, STRIP[1])])  # three rows
    n, first = np.tile(n, (3, 1)), np.tile(first, 3)
    part = lambda q: (pieces.turn(q).astype(float) - pieces.cut) % 1
    number = rows[first, 6] - pieces.sense * np.round(part(p) - part(rows[first, :3]))
    return np.c_[p, n, number, -1 - rows[first, 7]].astype(np.float32)


def records_of(file):
    """The points with the number of their winding in this file, as the team makes them for its spiral fit; none, if it is another file"""
    if not file.endswith(".json"):
        return []
    with open(file) as f:
        found = json.load(f)
    return [q for q in found if isinstance(q, dict) and "w_cont" in q and "p" in q] if isinstance(found, list) else []


def table(file):
    """The table in which somebody has written the windings of fibres: [(fibre, winding, the place x y z where it was counted, or None)]. Rows
    without a winding have not been counted yet"""
    with open(file, newline="", encoding="utf-8-sig") as f:
        text, out = f.read(), []
    for row in csv.DictReader(io.StringIO(text), delimiter=max(",;\t", key=text.partition("\n")[0].count)):
        q = {k.strip().lower(): v.strip() for k, v in row.items() if k and v}
        if "winding" in q and ("fibre" in q or "fiber" in q):
            place = [float(q[c]) for c in "xyz" if c in q]
            out.append((os.path.basename(q.get("fibre") or q["fiber"]).removesuffix(".json"), float(q["winding"]), place if len(place) == 3 else None))
    return out or sys.exit(f"{file}: no row with a winding and the name of a fibre, in columns that are called so")


def counted_in(file, unit, turn, run, stores):
    """numbered_in() for a table. A fibre runs along one sheet, so one number for one place of it says all others. The number is that of the
    closed winding on which this place lies, as the run begins them. stores: files with these fibres"""
    scan, rows, out = vesdata.voxel_um(run.about), table(file), []
    stores = [s for s in stores if (s.endswith((".json", ".vcobj")) or tl_store.served(s)) and not records_of(s)]
    there = {called(f).removesuffix(".json"): f for s in stores for f in fibres(s, run.about)}
    for name, winding, place in rows:
        if name not in there:
            print(f"  {name}: this fibre is in none of the files given", flush=True)
            continue
        p, lift = way_of(there[name], scan, unit)
        line = (np.asarray(there[name]["line_points"], float).reshape(-1, 3)[:, ::-1] + 0.5) * voxel(there[name], scan) / unit - 0.5
        far = np.linalg.norm(line - ((np.array(place[::-1]) + 0.5) * scan / unit - 0.5 if place else p[len(p) // 2]), axis=1)  # the points of p are 0.5 mm apart,
        k = int(far.argmin())  # so the nearest of them could lie one time round further on
        if far[k] * unit > 2000:
            print(f"  {name}: runs {far[k] * unit / 1000:.0f} mm beside the place of this row, and is left out", flush=True)
            continue
        here, way = follow_line(turn(line))[k], follow_line(turn(p))  # both begin at the first point of the fibre
        out.append((run.fibre_onto(p, lift).astype(np.float32), winding + run.sense * ((here - run.cut) % 1 + way - here), np.full(len(p), name)))
    return tuple(np.concatenate(v) for v in zip(*out)) if out else sys.exit(f"{file}: give the file with these fibres, too, a store of VC3D or its export")


def numbered_in(file, um, unit, turn, run, stores=()):
    """All points of this file that say which winding of the whole scroll they lie on: positions (z y x, voxels of the run), windings that grow
    along the sheet, by one for every time round, and the names of their fibres. turn: angles of positions round the core, in turns; stores: for
    a table, the files that its fibres are in"""
    if file.endswith(".csv"):
        return counted_in(file, unit, turn, run, stores)
    found = records_of(file)
    if found:
        p = (np.array([q["p"] for q in found], float)[:, ::-1] + 0.5) * um / unit - 0.5
        return p.astype(np.float32), np.array([q["w_cont"] for q in found], float), np.array([str(q.get("source_fiber", "")) for q in found])
    lines = [] if fibres(file) else [(p, w, name or str(k)) for k, (p, w, whole, name) in enumerate(collections(file, um, unit)) if whole]
    if not lines:
        return np.zeros((0, 3), np.float32), np.zeros(0), np.zeros(0, str)
    p, w = np.concatenate([q[0] for q in lines]), np.concatenate([q[1] for q in lines])
    return p, w + run.sense * (turn(p) % 1), np.repeat([q[2] for q in lines], [len(q[0]) for q in lines])  # whole numbers, which begin at an angle of 0


def wanted(winding, angle, run):
    """The number that the piece of sheet at each of these points should have, in the count of the run, up to one constant for all"""
    x = winding - run.sense * ((angle - run.cut) % 1)
    beside = np.angle(np.exp(2j * np.pi * x).mean()) / (2 * np.pi) if len(x) else 0  # the two counts begin at two sides of the core
    return np.round(x - beside).astype(np.int64)


def from_core(pieces, p):
    """y and x of places, from the core line at their height"""
    return np.stack([p[:, 1] - np.interp(p[:, 0], pieces.core[:, 0], pieces.core[:, 2]), p[:, 2] - np.interp(p[:, 0], pieces.core[:, 0], pieces.core[:, 1])], 1)


def take_points(pieces, sources, um, unit, a, records):
    """All point collections and traced fibres: relations, and the marks themselves as points"""
    low, high = pieces.place[:, 0].min() - 14, pieces.place[:, 0].max() + 14
    rows, k, scan, some, names = [], 0, vesdata.voxel_um(pieces.about), [], {}  # names: of every mark: the file, and its sign
    for source in sources:
        if source.endswith(".csv") or records_of(source):  # points with the number of their winding, all on one level
            p, winding, name = numbered_in(source, um, unit, pieces.turn, pieces, sources)
            turn = pieces.turn(p)
            rows.append((p, np.zeros(len(p)), wanted(winding, turn, pieces) - pieces.steps(turn), turn, p, np.full(len(p), np.nan, np.float32)))
            print(f"  {os.path.basename(source)}: {len(p)} points of {len(set(name))} fibres with the number of their winding", flush=True)
            continue
        found = fibres(source, pieces.about)
        some += [(f, tl_store.where(source)) for f in found]
        lines = [] if found else collections(source, um, unit, a.part)
        for p, w, whole, name in lines:
            k += 1
            if not whole:
                names[k] = tl_store.where(source), sign((name, p, w))
            turn = follow_line(pieces.turn(p))
            if whole:  # the numbers of the team begin at an angle of 0, and one level counts for all such collections
                turn -= np.floor(turn[0])
            rows.append((p, np.full(len(p), 0 if whole else k), np.round(w).astype(np.int64), turn, p, np.full(len(p), np.nan, np.float32)))
        if not found:
            print(f"  {os.path.basename(source)}: {len(lines)} collections", flush=True)
    some = some[a.part[0] :: a.part[1]]
    names.update({k + 1 + i: (source, sign(f)) for i, (f, source) in enumerate(some)})
    some, of_file = [f for f, _ in some], {called(f): source for f, source in some}
    traced, lines = {called(f): k + 1 + i for i, f in enumerate(some)}, [way_of(f, scan, unit) for f in some]
    if sum(len(p) for p, _ in lines):  # all fibres at once: so the search trees through the run are made only once
        line, who = np.concatenate([p for p, _ in lines]), np.concatenate([np.full(len(p), k + 1 + i) for i, (p, _) in enumerate(lines)])
        cut = np.flatnonzero(np.diff(who)) + 1
        usual = np.concatenate([np.full(len(p), lift, np.float32) for p, lift in lines])
        lift = pieces.depths(line, who, usual)
        moved = pieces.onto(line, lift)
        turn = np.concatenate([follow_line(t) for t in np.split(pieces.turn(moved), cut)])
        rows.append((moved, who, np.zeros(len(line), np.int64), turn, line, lift))
        own = len(np.unique(who[lift != usual]))
        print(f"  {own} of {len(lines)} fibres run at a height of their own, not at the usual one", flush=True)
    k += len(some)
    points, of, number, turn, line, above = (np.concatenate(v) for v in zip(*rows)) if rows else (np.zeros((0, 3)),) * 6
    ok = (points[:, 0] > low) & (points[:, 0] < high)
    if not ok.any():
        return []
    points, of, number, turn, line, above = points[ok], of[ok], number[ok], turn[ok], line[ok], above[ok]
    m, by_fibre, linked = pieces.under(points)[0], np.isin(of, list(traced.values())), []
    if some:
        m[by_fibre] = pieces.follow(points[by_fibre], of[by_fibre], turn[by_fibre])
        there = links(some, scan, unit)
        for *both, more in there:  # each end is where the fibre runs, not where the nearest sheet is
            at = []
            for name, p in (both[:2], both[2:]):
                i = np.flatnonzero(of == traced[name])
                j = nearest(points[i], m[i] >= 0, p) if len(i) else None
                at += [] if j is None else [i[j]]
            if len(at) == 2:
                k += 1
                linked.append((k, at, more))
            names[k if len(at) == 2 else -1 - len(names)] = of_file[both[0]], sign((*both, more))
        on = np.flatnonzero(by_fibre & (m >= 0))
        off = pieces.angle[m[on]] - turn[on]
        level = pieces.number[m[on]] - pieces.steps(turn[on] + off - np.round(off))
        torn = len(np.unique(of[on][1:][(of[on][1:] == of[on][:-1]) & (level[1:] != level[:-1])]))
        a.torn += torn
        print(f"  {len(some)} fibres, and {len(linked)} of {len(there)} links between two of them; {torn} fibres lie on more than one sheet by the numbers as they are", flush=True)
    ok = np.flatnonzero(m >= 0)
    if not len(ok):  # none of them lies on a detected sheet
        a.taken.update({name: [source, 0, 0] for source, name in names.values()})
        return []
    near = pieces.around(m[ok], a.radius * 1000 / unit)
    mark, who = ok[near[:, 0]], near[:, 1]
    off = pieces.angle[who] - turn[mark]
    sheet, group = number[mark] + pieces.steps(turn[mark] + off - np.round(off)), of[mark]
    place, hubs = {}, {}
    kept, asked = tie(pieces, who, group, sheet, np.full(len(who), a.weight), records, place, hubs)
    tie_linked(pieces, linked, points, of, number, turn, m, hubs, records, place)
    a.taken.update({name: [source, *place.get(i, (0, 0))] for i, (source, name) in names.items()})
    print(f"  {len(points)} marks in this run, {len(ok)} of them on a piece of sheet; {asked} pieces around them, {100 * kept / max(asked, 1):.1f} % have the wanted number already", flush=True)
    return [(who, group, sheet, line, of, number + pieces.steps(turn), np.where(m[:, None] >= 0, pieces.normal[m], 0), above)]


def take_patches(pieces, source, um, unit, a, records):
    """All patches of a folder or file: relations, and their points"""
    import handmade

    points, patch, row, column = patches(source, um, unit)
    ok = (points[:, 0] > pieces.place[:, 0].min() - 14) & (points[:, 0] < pieces.place[:, 0].max() + 14) & (patch % a.part[1] == a.part[0])
    points, patch, row, column = points[ok], patch[ok], row[ok], column[ok]
    o = np.lexsort((column, row, patch))
    points, patch, row, column = points[o], patch[o], row[o], column[o]
    if not len(points):
        return []
    part, angle = handmade.follow(patch, row, column, pieces.turn(points).astype(float), 12)
    many, part, angle = len(np.unique(patch)), part.astype(np.int32), angle.astype(np.float32)
    del patch, row, column, o
    s, height = pieces.under(points)
    ok = np.flatnonzero(height < CLOSE[1])
    off = pieces.angle[s[ok]] - angle[ok]
    sheet = pieces.steps(angle[ok] + off - np.round(off))
    weight = a.patch_weight * np.clip((CLOSE[1] - height[ok]) / (CLOSE[1] - CLOSE[0]), 0, 1)
    kept, asked = tie(pieces, s[ok], part[ok], sheet, weight, records)
    n = normals(points, part)
    side = np.where(s >= 0, (n * pieces.normal[s]).sum(1), 0)  # outward as the piece of sheet under it, else away from the core
    n *= np.where(np.where(side == 0, (n[:, 1:] * from_core(pieces, points)).sum(1), side) < 0, -1, 1)[:, None].astype(np.float32)
    touching = tie_touching(pieces, points, n, part, s, np.where(height < CLOSE[1], a.patch_weight * np.clip((CLOSE[1] - height) / (CLOSE[1] - CLOSE[0]), 0, 1), 0), records)
    once = np.unique(part[ok].astype(np.int64) * len(pieces.place) + s[ok], return_index=True)[1]
    print(f"  {os.path.basename(source)}: {many} patches, {asked} pieces of sheet on them, {100 * kept / max(asked, 1):.1f} % have the number of most of their patch already", flush=True)
    print(f"  {touching} pairs of pieces under patches that touch each other: one number apart", flush=True)
    return [(s[ok][once], part[ok][once], sheet[once], points, part, pieces.steps(angle), n, np.full(len(points), np.nan, np.float32))]


def tie_linked(pieces, linked, points, of, number, turn, m, hubs, records, place):
    """Two fibres that somebody has linked are tied to each other as wholes, from the piece that holds the one together to that of the
    other: a link that contradicts the scan would else tear one of them at this place (Live.meet in tl_live.py)"""
    def wanted(j, t, count):
        off = pieces.angle[m[j]] - t
        return count + int(pieces.steps(t + off - np.round(off)))

    first = sum(map(len, records))
    for k, at, more in linked:
        ends = []
        for j, t, count in zip(at, follow_line(pieces.turn(points[at])), (0, more)):
            own = wanted(j, turn[j], number[j])  # in the numbers of the fibre
            hub, there = hubs.get(int(of[j]), (int(m[j]), own))
            ends.append((hub, wanted(j, t, count) - own + there))
        (a, v), (b, w) = ends
        r = np.zeros(LINK, RECORD)
        r["chunk_a"], r["a"], r["chunk_b"], r["b"] = pieces.chunk[a], pieces.index[a], pieces.chunk[b], pieces.index[b]
        r["d"], r["weight"] = w - v, SURE
        records.append(r)
        place[k] = first, len(r)
        first += len(r)


def tie_touching(pieces, points, normal, part, s, weight, records):
    """Two patches on top of each other, only 86 to 144 um apart, are two sheets that touch: there is no room for a third one
    between them, so their numbers are one apart."""
    import handmade

    inner, outer, far = handmade.next_sheet(pieces.core, points, normal, part, every=2)
    ok = (far < handmade.FAR) & (weight[inner] > 0) & (weight[outer] > 0) & (s[inner] != s[outer])
    a, b, w = s[inner[ok]], s[outer[ok]], np.minimum(weight[inner[ok]], weight[outer[ok]])
    order = np.lexsort((-w, b, a))
    a, b, w = a[order], b[order], w[order]
    once = np.r_[True, (np.diff(a) != 0) | (np.diff(b) != 0)] if len(a) else np.zeros(0, bool)
    a, b, w = a[once], b[once], w[once]
    off = pieces.angle[b] - pieces.angle[a]
    r = np.zeros(len(a), RECORD)
    r["chunk_a"], r["a"], r["chunk_b"], r["b"] = pieces.chunk[a], pieces.index[a], pieces.chunk[b], pieces.index[b]
    r["d"], r["weight"] = 1 + pieces.steps(pieces.angle[a] + off - np.round(off)) - pieces.steps(pieces.angle[a]), w
    records.append(r)
    return len(r)


def tie_marks(run, a):
    """RUN/marks.bin for the solver, and RUN/marks_groups.npz for write_points"""
    pieces, before, calls, a.taken, a.torn = Pieces(run), run + "/marks_from.json", [a], {}, 0
    if a.solved and os.path.exists(before):  # the marks of the last call without --solved count further
        with open(before) as f:
            calls.insert(0, argparse.Namespace(**{**vars(a), **json.load(f)}))
    scan, records, groups = vesdata.voxel_um(pieces.about), [], []
    unit = scan * 2 ** vesdata.ct_level(pieces.about)
    for b in calls:
        lines = [q for q in b.marks if q.endswith((".json", ".vcobj", ".csv")) or tl_store.served(q)]
        groups += take_points(pieces, lines, b.um or unit, unit, b, records) if lines else []
        for source in b.marks:
            if source not in lines:
                groups += take_patches(pieces, source, scan, unit, b, records)
    if not records:
        sys.exit("no mark lies on a piece of sheet of this run")
    if a.again and not a.torn:
        sys.exit(WHOLE)
    if not a.solved:
        records = np.concatenate(records)
        if a.all_round and os.path.exists(run + "/marks_all_round.bin"):  # counts that hold all the way round, said before any of these marks (tl_numbered.py)
            records = np.concatenate([records, np.fromfile(run + "/marks_all_round.bin", RECORD)])
        records.tofile(run + "/marks.bin.part")
        os.replace(run + "/marks.bin.part", run + "/marks.bin")
        print(f"  {len(records)} relations from the marks", flush=True)
        with open(before, "w") as f:
            json.dump(dict(marks=[tl_store.where(m) for m in a.marks], um=a.um, part=a.part), f)
        # A live session that watches the same file does not set these again, and takes them away when they go out of the file:
        # "sign": [file, their first relation in marks.bin, how many]
        with open(run + "/marks_taken.json", "w") as f:
            json.dump(a.taken, f)
    np.savez(run + "/marks_groups.npz", *(v for g in groups for v in g))


def traced(groups):
    """Are there fibres among the marks that have just been tied?"""
    with np.load(groups) as f:
        return any(np.isfinite(f[k]).any() for k in f.files[7::8])


def heaviest_link(run):
    """What a link between two neighbouring pieces weighs at most: 1, and more with every witness that has a say (tl_witness.py)"""
    with open(run + "/run.json") as f:
        settings = json.load(f).get("settings", {})
    say = float(settings.get("SAY", 0.5))
    return 1 + max(say, float(settings.get("ACROSS", say))) * float(settings.get("VOICES", 0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("marks", nargs="*")
    ap.add_argument("--um", type=float, help="voxel size of the positions of the marks (default: that of the surface level)")
    ap.add_argument("--radius", type=float, default=1.0, help="mm")
    ap.add_argument("--weight", type=float, help="of every piece around a point (default: 12 times what a link weighs at most)")
    ap.add_argument("--patch-weight", type=float, help="of every piece on a patch (default: 6 times)")
    ap.add_argument("--part", default="0:1", help="K:N = only every N-th collection and patch, from the K-th on")
    ap.add_argument("--dry", action="store_true", help="only RUN/marks.bin")
    ap.add_argument("--solved", action="store_true", help="only RUN/marks_points.npy")
    ap.add_argument("--rings", nargs="*", metavar="NUMBERED", help="first take all points together that say which winding they lie on, and put right all the way round what is missing or too many by them")
    ap.add_argument("--all-round", action="store_true", help=argparse.SUPPRESS)  # what this has found is in the run already
    ap.add_argument("--rounds", type=int, default=3, help="while a fibre still lies on two sheets, all are tied again by the new numbers and solved once more, up to so many times in all")
    ap.add_argument("--tie", action="store_true", help=argparse.SUPPRESS)  # the first step, in a process of its own
    ap.add_argument("--again", action="store_true", help=argparse.SUPPRESS)  # ... by the numbers of the round before
    a, rest = ap.parse_known_args()
    a.part, run = [int(v) for v in a.part.split(":")], os.path.abspath(a.run)
    groups = run + "/marks_groups.npz"
    a.marks += [f for f in a.rings or [] if f not in a.marks]  # these numbers hold as marks, too
    if not a.marks and not a.solved:
        ap.error("no marks")
    link = heaviest_link(run)
    a.weight, a.patch_weight = 12 * link if a.weight is None else a.weight, 6 * link if a.patch_weight is None else a.patch_weight
    if a.tie:
        return tie_marks(run, a)
    keep, more = keep_unmarked(run), []
    if a.rings is not None and not a.solved:
        import tl_numbered

        if os.path.exists(run + "/marks.bin"):  # what is missing is looked for in the numbers without marks
            os.remove(run + "/marks.bin")
        said, about = tl_numbered.first(run, tl_numbered.from_files(a.rings or [m for m in a.marks if m.endswith((".json", ".csv"))], a.um, a.marks))
        tl_numbered.tell(said, about)
        more = ["--all-round"]
    for k in range(1 if a.solved or a.dry else max(1, a.rounds)):
        if k and not traced(groups):
            break
        code = subprocess.call([sys.executable, __file__, *sys.argv[1:], "--tie", *more, *["--again"] * (k > 0)])  # gives its memory back before the solve
        if k and code == WHOLE:
            break
        if code or a.dry:
            if os.path.exists(groups):
                os.remove(groups)
            sys.exit(code)
        if not a.solved:
            p = subprocess.Popen([sys.executable, f"{HERE}/tl_parts.py", run, *rest], env=dict(os.environ, INIT=keep))
            signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C reaches the solver, which saves its state and ends
            signal.signal(signal.SIGTERM, lambda *_, p=p: p.send_signal(signal.SIGTERM))
            if p.wait():
                sys.exit(p.returncode)
    with np.load(groups) as f:
        flat = [f[k] for k in f.files]
    old = run + "/marks_points_packed.npy"  # tl_pack.py
    old = np.load(old) if a.solved and os.path.exists(old) and not os.path.exists(run + "/marks_from.json") else None
    write_points(run, Pieces(run), [flat[i : i + 8] for i in range(0, len(flat), 8)], old)
    os.remove(groups)


if __name__ == "__main__":
    main()
