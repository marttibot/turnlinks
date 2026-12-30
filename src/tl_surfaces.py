#!/usr/bin/env python3
"""Stage "surfaces": every turn as a closed surface.  Part of TurnLinks, MIT licence.

usage: tl_surfaces.py RUN OUT [--cells 12,6,6] [--strip 4] [--turns=-10:20] [--least 0.05] [--field FILE] [--threads 2]

RUN  the folder of a finished numbering (run.json, solve.json, .sl .nd .lab)
OUT  gets  windings/w+012/        x.tif y.tif z.tif support.tif trust.tif meta.json, one vertex every 10 voxels (0.17 to 0.19 mm)
           strips/w+012_w+015/    some turns joined to one sheet
           field.npz              the smooth field behind them (class Field reads it)
           surfaces.json          areas and shares, in total and for every turn

The numbers say on which turn every detected piece of sheet lies. But sheets are torn, the surface prediction has gaps, and
some numbers contradict each other. A turn put together from its pieces only would have holes. So a smooth field is laid
through all numbered points (tl_surfaces.cpp): at a point of turn k it should have the value k plus the part of a turn
round the core since the numbering cut. A point whose number does not fit to those around it loses its weight (Geman and
McClure 1987), and the field is held to rise outward everywhere. Outside the roll it goes on from the edge. Turn k is where the
field has the value of turn k. So every turn is closed, neighbours keep apart, and none ends inside the roll. At last every
vertex moves along its normal onto the detected sheet, if there is one closer than 0.45 of the way to the next turn; a sheet
with the number of this turn comes first. Between such places this shift fades out. What people have marked counts like a
detected sheet; a traced fibre is a narrow strip of it that weighs HEAVY times as much (RUN/marks_points.npy, tl_marks.py).

support.tif says what a vertex rests on:
  2  a detected sheet with this number
  3  a detected sheet with another number of its own: the field, that is the sheets all around, overrules it
  1  no detected sheet, only the field: a good guess in a small hole, and no more than a guess in a large one
  0  outside: further out or further in than every detected sheet at this height and angle

trust.tif says how likely it is, in percent, that the turn has kept to its sheet at a vertex. This is estimated from how well
the numbers of the detected sheets within a quarter of a millimetre agree with the field, and from how tight the sheets lie.
If the run has a witness (tl_witness.py), tl_trust.py estimates it instead: it asks the witness as well, and looks further around.
"""

import argparse
import ctypes
import hashlib
import json
import os
import sys
import tempfile
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tifxyz
import tl_trust
import vesdata
from tl_marks import STRIP

STEP = 10  # voxels between two vertices
BEND = np.array([0.03, 0.01, 0.001, 0.0003], np.float32)  # against one point in every cell: bending along the sheet, mixed, across; slope
ROUNDS = ((4, (9, 3, 2)), (2, (2, 1)), (1, (1, 0.6, 0.4, 0.4)))  # size of the cells; how far off points may be, in turns
STEPS = 25  # of conjugate gradients in every round
MOST = 12_000_000  # points in memory at a time; if a slab has more, only every second or third is used for the field
SLAB, NODES, LAP = 100, 14_000_000, 10  # so many planes of cells or nodes are solved at a time; planes that two slabs share
RISE = 0.01, 0.04  # turns per voxel: where the field rises less than this outward (a gap of 2 mm), it is held to rise at least by that
FIRM = 3.0  # weight of such a place against a cell with points
HEAVY, WHOLE, FIBRE = 4.0, 240.0, 10**9  # the strip of a fibre weighs so many times a detected sheet; voxels^2 of a piece of sheet; numbers of its pieces
REACH, BESIDE = 0.45, 8.0  # a sheet pulls a vertex over this part of the way to the next turn; voxels beside the vertex
PITCH = 8.0  # voxels between two turns where nothing else is known
MOST_STEPS = 60000  # of 2 voxels: longer curves are lost
SLIP, LATE = 10.0, 6  # voxels that a column may be drawn along the sheet from one plane to the next; planes for which it remembers its place
CLOSE, LEAP = 0.5, 50.0  # of the usual distance: columns nearer to each other than this have lost their hold; voxels: a jump of the cut
NARROW, WIDE, EASE = 0.7, 1.5, 100  # steps between two columns, at least and at most; how often in every plane they are moved towards that
LONG = 3  # steps: a cell with a longer side is not papyrus
SCRAP = 0.01  # of a turn: if less of it is inside the roll, it is not written
TRUST = 4.3, -6.9, -1.0  # logistic: the share of points around that fit, turns per voxel, constant. Fitted on 51 lines of PHerc0332
MARGIN = np.array([20, 80, 80])  # voxels of the field outside the roll: torn outer turns go on there until the cut
NONE = -9999
LAYER, PIECE = 24, 28.0  # planes of a layer of windows, and size of a window
KINDS = {1: "field_only", 3: "other_number", 2: "detected"}

F32, F64, I32, I64, I8, U8 = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float32, np.float64, np.int32, np.int64, np.int8, np.uint8))
Q, D = ctypes.c_int64, ctypes.c_double
lib = None


def library(threads):
    global lib
    if not os.path.exists(HERE + "/libsurfaces.so"):
        sys.exit("the programs are not built yet: run make")
    os.environ["OMP_NUM_THREADS"] = str(max(1, threads))  # also for the threads of the pool
    os.environ.setdefault("OMP_WAIT_POLICY", "passive")  # threads that wait leave the processor to others
    lib = ctypes.CDLL(HERE + "/libsurfaces.so")
    grid = [Q, Q, Q, F32]
    lib.surf_evaluate.argtypes = [*grid, Q, F32, F32]
    lib.surf_solve.argtypes = [*grid, I64, F32, F32, F32, F32, ctypes.c_void_p, D, ctypes.c_int, D, F64, I64, F32, F32, F32, D, F32]
    lib.surf_flat.argtypes, lib.surf_flat.restype = [*grid, F64, F64, I8, U8, F64, F64, D, D, D, D, Q, F32, F32, F32, I64], Q
    lib.surf_starts.argtypes = [*grid, F64, F64, Q, F64, F64, F64, D, D, D, Q, Q, F32]
    lib.surf_around.argtypes = [*grid, U8, D, D, D]
    lib.surf_trace.argtypes, lib.surf_trace.restype = [*grid, F64, F64, *[D] * 8, U8, Q, Q, F64, Q, F32], Q
    lib.surf_chain.argtypes = [*grid, F64, F64, Q, F64, F64, F64, D, D, D, Q, Q, U8, Q, Q, F64, Q, F32]
    lib.surf_follow.argtypes = [Q, F32, F64, Q, F32, F64, F64]
    lib.surf_apart.argtypes, lib.surf_apart.restype = [Q, F64, U8, D, I64], Q
    lib.surf_ease.argtypes = [Q, F64, D, D, Q]
    lib.surf_snap.argtypes = [Q, F32, F32, F32, I32, F32, F32, I32, I64, Q, Q, Q, F64, D, D, F32, F32, F32]
    lib.omp_set_num_threads(max(1, threads))


class Roll:
    """What a run says about its scroll: size of the voxels, turning sense, and the numbering cut, a half-plane that begins at
    the last point of the core line at every height"""

    def __init__(self, folder):
        with open(folder + "/run.json") as f:
            run = json.load(f)
        with open(folder + "/solve.json") as f:
            self.sense = int(json.load(f)["chirality"])
        self.name, self.scroll, self.volume, self.chunks = os.path.basename(folder.rstrip("/")), run["scroll"], run["ct"], run["chunks"]
        self.um, self.ratio = vesdata.voxel_um(run), 2 ** vesdata.ct_level(run)  # um per voxel of the scan; such voxels per voxel here
        self.cut = np.radians(float(run.get("cut", 0)))  # as in tl_run.py
        rows = sorted(run["core"], key=lambda r: r[0])
        z = np.array([r[0] for r in rows], float)
        self.z = np.arange(np.floor(z[0]) - 400, np.ceil(z[-1]) + 401)
        j = np.clip(np.searchsorted(z, self.z, side="right"), 1, max(1, len(z) - 1))
        a, b = j - 1, np.minimum(j, len(z) - 1)
        t = np.clip((self.z - z[a]) / np.maximum(z[b] - z[a], 1e-9), 0, 1)
        same = np.array([len(rows[p]) == len(rows[q]) for p, q in zip(a, b)])  # else the nearer row, as in tl_label
        t = np.where(same, t, np.round(t))[:, None]
        end = np.array([r[:-3:-1] for r in rows], float)  # y x of the last point
        self.axis = (1 - t) * end[a] + t * end[b]

    def at(self, z):
        return np.interp(z, self.z, self.axis[:, 0]), np.interp(z, self.z, self.axis[:, 1])

    def part(self, p):
        """Part of a turn round the axis since the cut, in the direction of growing angle"""
        y, x = self.at(p[..., 0])
        return ((np.arctan2(p[..., 1] - y, p[..., 2] - x) - self.cut) / (2 * np.pi)) % 1

    def full(self, v):
        """Voxels of the surface level -> voxels of the full scan"""
        return self.ratio * v + (self.ratio - 1) / 2


class Field:
    """A cubic B-spline on a regular grid, given by its control points u"""

    def __init__(self, low, cell, shape, file=None):
        self.low, self.cell = np.array(low, float), np.array(cell, float)
        if file:  # so the system can take its memory for something else, and an interrupted run can go on
            there = os.path.exists(file) and os.path.getsize(file) == 4 * int(np.prod(shape))
            self.u = np.memmap(file, np.float32, "r+" if there else "w+", shape=tuple(shape))
        else:
            self.u = np.zeros(shape, np.float32)

    def save(self, file, roll):
        low, high = min(float(p.min()) for p in self.u), max(float(p.max()) for p in self.u)
        middle, unit = (low + high) / 2, max(high - low, 2e-3) / 64000
        u = np.memmap(tempfile.TemporaryFile(dir=os.path.dirname(os.path.abspath(file))), np.int16, "w+", shape=self.u.shape)
        for i, plane in enumerate(self.u):
            u[i] = np.round((plane - middle) / unit)
        np.savez_compressed(file, u=u, unit=unit, middle=middle, low=self.low, cell=self.cell, axis=np.c_[roll.z, roll.axis], cut=roll.cut, sense=roll.sense)

    @classmethod
    def load(cls, file):
        with np.load(file) as f:
            new, new.roll = cls(f["low"], f["cell"], (1, 1, 1)), Roll.__new__(Roll)
            new.u = np.ascontiguousarray(f["u"] * np.float32(f["unit"]) + np.float32(f["middle"]), np.float32)
            new.roll.z, new.roll.axis, new.roll.cut, new.roll.sense = f["axis"][:, 0], f["axis"][:, 1:], float(f["cut"]), int(f["sense"])
        return new

    def turn(self, p):
        """The turn of any place: a whole number on the sheet, with the fraction between two sheets (of a loaded field)"""
        return self.at(p) - self.roll.sense * self.roll.part(np.asarray(p, float))

    def nodes(self, axis):
        return self.low[axis] + (np.arange(self.u.shape[axis]) - 1) * self.cell[axis]

    def place(self, p):
        """Positions in units of the grid"""
        low, cell, most = (np.asarray(v, p.dtype) for v in (self.low, self.cell, np.array(self.u.shape) - 2.001))
        return np.ascontiguousarray(np.clip((p - low) / cell + 1, 1, most), np.float32)

    def look(self, place):
        if lib is None:
            library(os.cpu_count())
        out = np.empty(len(place), np.float32)
        lib.surf_evaluate(*self.u.shape, self.u, len(place), place, out)
        return out

    def at(self, p):
        return self.look(self.place(p))

    def inside(self, cover):
        """Which nodes lie in the roll?"""
        return np.stack([cover.plane(z, self.nodes(1), self.nodes(2)) for z in self.nodes(0)]).astype(np.uint8)

    def go_on(self, cover, rise=0.25):
        """Outside the roll the field goes on from its edge, by `rise` per voxel (see surf_around). The two nodes next to the
        edge stay as they are, because they still shape the field inside."""
        inside = self.inside(cover)
        lib.surf_around(*self.u.shape, self.u, ndi.maximum_filter(inside, (1, 5, 5)), *self.cell[1:], rise)

    def by_planes(self, value, out):
        """Fills an array for the nodes, plane by plane, from a function of their positions"""
        plane = np.stack(np.meshgrid([0.0], self.nodes(1), self.nodes(2), indexing="ij"), -1).reshape(-1, 3)
        for i, z in enumerate(self.nodes(0)):
            plane[:, 0] = z
            out[i] = value(plane).reshape(out.shape[1:])
        return out

    def sides(self, coarse):
        """In which direction of the plane (y x, in 1/127) the turns follow each other, at every node, from a coarser field"""

        def side(p):
            d = np.stack([coarse.at(p + e) - coarse.at(p - e) for e in 0.5 * np.diag(coarse.cell)[1:]], 1) / coarse.cell[1:]
            return np.round(127 * d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9))

        return self.by_planes(side, np.empty((*self.u.shape, 2), np.int8))

    def solve(self, points, tolerance, side, coarse, pairs=None):
        """One round: points further off than the tolerance lose weight, and the field moves to the minimum. coarse: the field
        whose slope it takes over where there are no points. pairs: places between which it has to rise"""
        first, place, light, wanted, piece, heavy = points
        weight = np.full(len(place), light, np.float32) * heavy
        if tolerance is not None:
            off = self.look(place) - wanted
            whole = (np.bincount(piece, off) / np.maximum(np.bincount(piece), 1))[piece].astype(np.float32)
            # a piece of sheet has a right or a wrong number as a whole
            weight = weight / (1 + (off / tolerance) ** 2) ** 2 / (1 + (whole / tolerance) ** 2) ** 2
        nothing = np.zeros(self.u.shape[0] + 1, np.int64), *(np.zeros((1, 3), np.float32),) * 2, np.zeros(1, np.float32)
        flat, left = self.cell[1] / self.cell[0], np.zeros(1)
        side = None if side is None else side.ctypes.data_as(ctypes.c_void_p)
        lib.surf_solve(*self.u.shape, self.u, first, place, weight, wanted, BEND, side, flat, STEPS, 1e-3, left, *(pairs or nothing), FIRM, coarse)

    def make_rise(self, roll, points, cover, side, coarse, tolerance, rounds=4):
        """Where numbers contradict each other, or where there are none, the field can fall outward for a stretch. Then a turn
        would pass a place three times, or run round a hill. There the field is held to rise by at least RISE[1] per voxel, and
        the points around have to give way. Returns the number of these nodes and of all nodes in the roll."""
        check = self.inside(cover)
        check[tuple(np.round(points[1]).astype(np.int64).T)] = 1
        y, x = (v.copy() for v in roll.at(self.nodes(0)))
        held, near = 0, int(check.sum())
        for _ in range(rounds):
            most = max(3 * held, near // 5) + 1000
            outer, inner, rise = np.empty((most, 3), np.float32), np.empty((most, 3), np.float32), np.empty(most, np.float32)
            begin = np.empty(self.u.shape[0] + 1, np.int64)
            at = self.low, self.cell, side, check, y, x, roll.cut, roll.sense
            held = lib.surf_flat(*self.u.shape, self.u, *at, *RISE, most, outer, inner, rise, begin)
            if not held:
                break
            check[tuple(np.round((outer[:held] + inner[:held]) / 2).astype(np.int64).T)] = 2  # these are held from now on
            self.solve(points, tolerance, side, coarse, (begin, outer, inner, rise))
        return held, near


class Points:
    """The numbered points of the detected sheets, chunk by chunk. sample = some of them from the whole scroll"""

    def __init__(self, folder, roll):
        self.folder, self.roll = folder, roll
        self.size = [os.path.getsize(f"{folder}/{c}.nd") // 32 for c in roll.chunks]
        self.pieces = np.r_[0, np.cumsum([os.path.getsize(f"{folder}/{c}.lab") // 16 for c in roll.chunks])]
        self.turns, self.heights = [], []
        self.marks, self.heavy = None, 1.0
        if os.path.exists(folder + "/marks_points.npy"):  # points that people have marked, with their numbers (tl_marks.py)
            self.marks = np.load(folder + "/marks_points.npy", mmap_mode="r")
            begin = [int(c[1:]) * LAYER for c in roll.chunks[1:]]
            self.marks = np.split(self.marks, np.searchsorted(self.marks[:, 0], begin))
            # so much does a point of a traced fibre count that its strip weighs HEAVY times as much as a detected sheet of this size
            self.heavy = HEAVY * STRIP[0] * STRIP[1] / WHOLE * sum(self.size) / max(int(self.pieces[-1]), 1)
            self.size = [n + len(m) for n, m in zip(self.size, self.marks)]
        with open(folder + "/solve.json", "rb") as f:
            self.sign = hashlib.sha256(f.read() + str(self.size).encode()).hexdigest()[:16]
        self.sample = self.gather(range(len(roll.chunks)), 1 + sum(self.size) // MOST)

    def load(self, i, every=1):
        """Position, outward normal, number and piece of sheet of the points of a chunk"""
        file = f"{self.folder}/{self.roll.chunks[i]}"
        p = np.fromfile(file + ".nd", np.float32).reshape(-1, 8)[::every]
        piece = p[:, 6].astype(np.int32)
        label = np.fromfile(file + ".lab", np.int32).reshape(-1, 4)
        sheet = np.fromfile(file + ".sl", np.float32).reshape(-1, 14)
        ok = label[piece, 0] != NONE
        p, piece = p[ok], piece[ok]
        # the number belongs to the middle of the piece of sheet: a point on the other side of the cut has the next one
        beyond = np.round(self.roll.part(p[:, :3].astype(float)) - self.roll.part(sheet[:, 2:5].astype(float))[piece]).astype(np.int32)
        number = label[piece, 0] - self.roll.sense * beyond
        # the label says on which side of the piece "outward" is; the normal of a point can have the other sign
        side = np.where((p[:, 3:6] * sheet[piece, 5:8]).sum(1) < 0, -1, 1) * label[piece, 1]
        out = p[:, :3], p[:, 3:6] * side[:, None].astype(np.float32), number, piece + np.int32(self.pieces[i])
        if self.marks is None:
            return out
        m = self.marks[i][::every]
        m = m[(m[:, 0] >= p[:, 0].min(initial=np.inf)) & (m[:, 0] <= p[:, 0].max(initial=-np.inf))]  # not above or below the run
        # every square of a patch is a piece of its own
        square = np.unique(np.c_[m[:, 7], np.floor(m[:, :3] / PIECE)].astype(np.int64), axis=0, return_inverse=True)[1]
        more = m[:, :3], m[:, 3:6], m[:, 6].astype(np.int32), (np.where(m[:, 7] < 0, FIBRE, self.pieces[-1]) + square.ravel()).astype(np.int32)
        return tuple(np.concatenate(v) for v in zip(out, more))

    def gather(self, chunks, every, low=-np.inf, high=np.inf):
        """Position, value that the field should have there, and piece of sheet"""
        some = [(np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros(0, np.int32))]
        for i in chunks:
            p, _, number, piece = self.load(i, every)
            if len(self.heights) == i:  # the first time
                self.heights.append((p[:, 0].min(), p[:, 0].max()) if len(p) else (np.inf, -np.inf))
                self.turns += [number.min(), number.max()] if len(p) else []
            use = (p[:, 0] >= low) & (p[:, 0] < high)
            value = number[use] + self.roll.sense * self.roll.part(p[use].astype(float))
            some.append((p[use], value.astype(np.float32), piece[use]))
        return [np.concatenate(v) for v in zip(*some)]

    def between(self, low, high):
        chunks = [i for i, (a, b) in enumerate(self.heights) if a - 20 < high and b + 20 > low]
        return self.gather(chunks, 1 + sum(self.size[i] for i in chunks) // MOST, low, high)


class Cover:
    """Where the roll is, in every plane: where sheets were detected, gaps between them of up to about 2 mm, and all that is
    enclosed. Scraps beside the roll do not count."""

    cell = np.array([24.0, 12.0, 12.0])  # voxels

    def __init__(self, p, reach=5, least=0.03):
        self.low = p.min(0) - MARGIN
        there = np.zeros(np.ceil((p.max(0) + MARGIN - self.low) / self.cell).astype(int) + 1, np.uint8)
        there[tuple(((p - self.low) / self.cell).astype(int).T)] = 1
        there = ndi.maximum_filter1d(there, 3, axis=0) > 0
        full = np.flatnonzero(there.any((1, 2)))
        for i in full:  # MARGIN is wider than reach
            wide = ndi.distance_transform_edt(~there[i]) <= reach
            closed = ndi.distance_transform_edt(wide) > reach
            around, _ = ndi.label(~(closed | there[i]))
            part, n = ndi.label(around != around[0, 0])
            size = np.bincount(part.ravel())
            size[0] = 0
            there[i] = (size >= least * size.sum())[part]
        self.there = there[full[np.abs(full[:, None] - np.arange(len(there))).argmin(0)]]  # above and below: the next plane
        self.wide = ndi.maximum_filter(self.there, (1, 3, 3))

    def plane(self, z, y, x):
        """For a grid of places in one plane"""
        i, j, k = (np.clip((np.asarray(v) - low) // c, 0, n - 1).astype(int) for v, low, c, n in zip((z, y, x), self.low, self.cell, self.there.shape))
        return self.there[i][np.ix_(j, k)]

    def planes(self, z):
        """For the C++ code: a picture of every plane, up to one cell beyond the edge, its size, and its corner and cell"""
        i = np.clip((z - self.low[0]) // self.cell[0], 0, len(self.wide) - 1).astype(int)
        return np.ascontiguousarray(self.wide[i], np.uint8), *self.wide.shape[1:], np.concatenate([self.low[1:], self.cell[1:]])

    def at(self, p):
        """For single places, up to one cell beyond the edge"""
        return self.wide[tuple(np.clip((p - self.low) // self.cell, 0, np.array(self.there.shape) - 1).astype(int).T)]


def lay_field(roll, points, cover, cell, say, file=None):
    """The field through all points, from coarse to fine cells. The fine grids are solved slab by slab, so that the memory
    does not grow with the height of the scroll. If the result lies in a file, an interrupted run goes on from there."""
    p, wanted, piece = points.sample
    low, high, field = p.min(0) - MARGIN, p.max(0) + MARGIN, None
    from_core = np.hypot(p[:, 1] - roll.at(p[:, 0])[0], p[:, 2] - roll.at(p[:, 0])[1])
    inmost = np.median(wanted - from_core / PITCH)

    def simple(p):
        """An even roll of round turns: to begin with, and further out than all points"""
        y, x = roll.at(p[:, 0])
        return inmost + np.hypot(p[:, 1] - y, p[:, 2] - x) / PITCH

    for coarse, rounds in ROUNDS:
        t, last, size, finest = time.time(), field, np.asarray(cell, float) * coarse, coarse == ROUNDS[-1][0]
        some = slice(None, None, 4 if last is None else 1)  # a coarse grid needs fewer points
        shape = [int(np.ceil((b - a) / c)) + 4 for a, b, c in zip(low, high, size)]
        slab = shape[0] if last is None else int(np.clip(NODES // (shape[1] * shape[2]), SLAB // 3, SLAB))
        state = dict(run=points.sign, low=low.tolist(), cell=size.tolist(), slab=slab, begin=0, points=0, near=[0, 0, 0], held=[0, 0])
        if finest and file and os.path.exists(file) and os.path.exists(file + ".json"):
            with open(file + ".json") as f:
                before = json.load(f)
            if all(before[k] == state[k] for k in ("run", "low", "cell", "slab")):
                state = before
                say(f"goes on from plane {low[0] + state['begin'] * size[0]:.0f}")
        field = Field(low, size, shape, file if finest else None)
        for a in range(state["begin"], shape[0], slab):
            b = min(a + slab, shape[0])
            b = shape[0] if shape[0] - b < slab // 4 else b
            a0, b0 = max(a - 2 * LAP, 0), min(b + 2 * LAP, shape[0])
            part = Field(low + [a0 * size[0], 0, 0], size, (b0 - a0, *shape[1:]))
            z = part.nodes(0)
            if finest:
                q, u, e = points.between(z[0], z[-1])
            else:
                use = (p[some, 0] >= z[0]) & (p[some, 0] < z[-1])
                q, u, e = p[some][use], wanted[some][use], piece[some][use]
            place = part.place(q)
            del q
            plane = np.minimum(place[:, 0].astype(np.int64), b0 - a0 - 3)
            order = np.argsort(plane, kind="stable")
            place, want, whole = (np.ascontiguousarray(v[order]) for v in (place, u, e))
            heavy = np.where(whole >= FIBRE, points.heavy, 1).astype(np.float32)
            whole = np.unique(whole, return_inverse=True)[1]
            i = place.astype(np.int64)
            cells = len(np.unique((i[:, 0] * shape[1] + i[:, 1]) * shape[2] + i[:, 2]))
            # every cell with points has the weight 1, taken together
            given = np.searchsorted(plane[order], np.arange(b0 - a0 + 1)).astype(np.int64), place, cells / max(len(i), 1), want, whole, heavy
            del i, u, e, plane, order
            base = part.by_planes(last.at if last else simple, part.u).copy()  # not exact, but a good start
            side = part.sides(last) if last else None
            for k, tolerance in enumerate(rounds):
                part.solve(given, tolerance if last or k else None, side, base)
            held = part.make_rise(roll, given, cover, side, base, rounds[-1]) if last else (0, 0)
            part.go_on(cover)
            own = (place[:, 0] + a0 >= a) & (place[:, 0] + a0 < b)
            off = np.abs(part.look(place[own]) - want[own])
            field.u[min(a + LAP, b0) if a else 0 : b0] = part.u[min(a + LAP, b0) - a0 if a else 0 :]
            if a:  # from the slab before to this one, over the planes that both have
                n = min(a + LAP, b0) - (a - LAP)
                ramp = np.linspace(0, 1, 2 * LAP)[:n, None, None].astype(np.float32)
                field.u[a - LAP : a - LAP + n] = (1 - ramp) * field.u[a - LAP : a - LAP + n] + ramp * part.u[a - LAP - a0 : a - LAP - a0 + n]
            state["points"] += len(off)
            state["near"] = [n + int((off < d).sum()) for n, d in zip(state["near"], (0.25, 0.5, 1.5))]
            state["held"] = [n + m for n, m in zip(state["held"], held)]
            state["begin"] = b
            if finest and file:
                with open(file + ".json", "w") as f:
                    json.dump(state, f)
            if b == shape[0]:
                break
            say(f"  up to plane {field.nodes(0)[b]:.0f}")
        shares = {d: round(n / max(state["points"], 1), 4) for d, n in zip(("0.25", "0.5", "1.5"), state["near"])}
        say(
            f"cells of {' x '.join(f'{v:g}' for v in size)} voxels: {field.u.size / 1e6:.1f} million, {state['points'] / 1e6:.1f} million points; "
            f"{100 * shares['0.25']:.1f} % within a quarter of a turn, {100 * shares['0.5']:.1f} % within half"
            + (f"; held to rise at {100 * state['held'][0] / state['held'][1]:.1f} % of the nodes" if state["held"][1] else "") + f"; {time.time() - t:.0f} s"
        )  # fmt: skip
    return field, state["points"], shares


class Inside:
    """In the roll, and between its innermost and its outermost detected sheet by height and part of a turn"""

    def __init__(self, field, roll, cover, p, wanted, every=20, parts=180):
        fits = np.abs(field.at(p) - wanted) < 0.6
        p, u = p[fits], wanted[fits]
        self.roll, self.cover, self.every, self.parts, self.z0 = roll, cover, every, parts, float(p[:, 0].min())
        planes = int((p[:, 0].max() - self.z0) / every) + 1
        cell = self.cells(p, planes)
        self.edge = {}
        for sign in (1, -1):  # the third furthest point of a cell, so that a stray one does not count
            order = np.lexsort((-sign * u, cell))
            c, first, n = np.unique(cell[order], return_index=True, return_counts=True)
            edge = np.full(planes * parts, -np.inf)
            edge[c] = sign * u[order][first + np.minimum(2, n - 1)]
            # over gaps of up to 2 mm in height or 16 degrees, but not beyond the torn end of a turn
            wide = ndi.maximum_filter(edge.reshape(planes, parts), size=(5, 9), mode=("nearest", "wrap"))
            self.edge[sign] = ndi.minimum_filter(wide, size=(5, 9), mode=("nearest", "wrap"))

    def cells(self, p, planes):
        i = np.clip((p[:, 0] - self.z0) / self.every, 0, planes - 1).astype(np.int64)
        return i * self.parts + np.minimum((self.roll.part(p.astype(float)) * self.parts).astype(np.int64), self.parts - 1)

    def __call__(self, p, u):
        c = self.cells(p, len(self.edge[1]))
        near = (p[:, 0] > self.z0 - self.every) & (p[:, 0] < self.z0 + (len(self.edge[1]) + 1) * self.every)
        return near & self.cover.at(p) & (u < self.edge[1].ravel()[c] + 0.3) & (-u < self.edge[-1].ravel()[c] + 0.3)


class Agreement:
    """What share of the points around a place fits to the field? Counted in cells of 8 voxels, 3 x 3 x 3 of them together."""

    def __init__(self, p, fits, cell=8.0):
        self.low, self.cell = p.min(0) - cell, cell
        i = ((p - self.low) / cell).astype(np.int64)
        shape = i.max(0) + 2
        i = np.ravel_multi_index(i.T, shape)
        points, good = (27 * ndi.uniform_filter(np.bincount(i, w, shape.prod()).reshape(shape).astype(np.float32), 3, mode="constant") for w in (None, fits))
        self.share = good / (points + 2)  # where there are few points, nothing is sure

    def __call__(self, p):
        return ndi.map_coordinates(self.share, ((p - self.low) / self.cell - 0.5).T, order=1, mode="nearest")


def running_median(v, reach):
    """Median over the planes around, column by column; NaN = no value"""
    pad = np.pad(v, ((reach, reach), (0, 0)), constant_values=np.nan)
    return np.nanmedian(np.lib.stride_tricks.sliding_window_view(pad, 2 * reach + 1, 0), -1)


def boxes(p, box):
    """Order of the points by boxes, where every box begins, number of boxes, first corner"""
    low = p.min(0).astype(float) - 1
    i = ((p - low) / box).astype(np.int64)
    n = i.max(0) + 1
    i = (i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2]
    return np.argsort(i, kind="stable"), np.r_[0, np.cumsum(np.bincount(i, minlength=int(n.prod())))].astype(np.int64), n, low


def spread_shift(shift, weight, say=None):
    """The shift onto the sheet: smooth over found places, fading out over about 2 mm of a hole. say: how much more some places count"""
    out, left = np.zeros_like(shift), np.ones_like(shift)
    for width in (0.7, 1.5, 3.0, 6.0):
        a, b = (ndi.gaussian_filter(v, width, mode="nearest") for v in (shift * weight if say is None else shift * weight * say, weight))
        share = np.minimum(b / 0.3, 1) * left
        out += share * a / np.maximum(b if say is None else ndi.gaussian_filter(weight * say, width, mode="nearest"), 1e-6)
        left -= share
    return out


def cut_long(grid, support, trust, most=LONG):
    """No side of a cell may be longer than `most` steps. Where the sheets above a plane lie on another turn than those below it, a turn
    has to go over from one to the other. That is no papyrus: of two vertices that are too far apart the second one is taken out."""
    for axis in (0, 1):
        g, s = np.moveaxis(grid, axis, 0), np.moveaxis(support, axis, 0)
        for i in range(1, len(g)):
            far = np.linalg.norm(g[i] - g[i - 1], axis=-1) > most * STEP
            g[i][far], s[i][far] = np.nan, 0
    return grid, support, np.where(support > 0, trust, 0).astype(np.uint8)


def lengths(curve):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(curve, axis=0).T).astype(float))]


class Turns:
    """All turns as grids: one plane per row, columns along the curve from cut to cut"""

    def __init__(self, field, roll, inside, z, first, count):
        self.field, self.roll, self.inside, self.z, self.first = field, roll, inside, z, first
        self.y, self.x = (v.copy() for v in roll.at(z))
        self.start, self.grid, self.found = np.empty((len(z), count), np.float32), {}, {}
        far = float(np.hypot(*(field.cell * field.u.shape)[1:]))
        planes = *field.u.shape, field.u, field.low, field.cell, len(z), z, self.y, self.x, roll.cut, roll.sense
        lib.surf_starts(*planes, far, first, count, self.start)
        self.where = inside.cover.planes(z)
        lib.surf_chain(*planes, 2.0, first, count, *self.where, MOST_STEPS, self.start)

    def trace(self, k):
        f, roll, curves, buffer = self.field, self.roll, [], np.empty((MOST_STEPS, 2), np.float32)
        there, *size = self.where
        for i, r in enumerate(self.start[:, k - self.first]):
            n = 0
            if r > 0:
                at = self.z[i], self.y[i], self.x[i], roll.cut, roll.sense, k, r, 2.0
                n = lib.surf_trace(*f.u.shape, f.u, f.low, f.cell, *at, there[i], *size, len(buffer), buffer)
            curves.append(buffer[:n].copy() if n > 8 else None)
        length = np.array([np.nan if c is None else lengths(c)[-1] for c in curves])
        if np.isfinite(length).sum() < 3:
            return
        # A curve that does not end where the next turn begins has lost its way. Without a next turn: one that is longer or
        # shorter than those around it
        off, after = np.abs(length / running_median(length[:, None], 6)[:, 0] - 1), np.full(len(length), -1.0)
        if 0 <= k + roll.sense - self.first < self.start.shape[1]:
            after = self.start[:, k + roll.sense - self.first]
        end = np.array([np.nan if c is None else np.hypot(c[-1, 0] - y, c[-1, 1] - x) for c, y, x in zip(curves, self.y, self.x)])
        good = np.where(after > 0, np.abs(end - after) < 5, off < 0.06)
        if good.sum() < 3:
            return
        grid = self.columns(curves, good, max(3, round(np.median(length[good]) / STEP) + 1))
        p, there = self.points(grid, slice(None))
        there[there] = np.abs(self.off(p, np.broadcast_to(np.linspace(0, 1, there.shape[1]), there.shape)[there], k)) < 0.75
        grid[~there] = np.nan  # a curve that has lost its way for a while
        self.between(grid, k)
        p, there = self.points(grid, slice(None))
        there[there] = self.inside(p, self.field.at(p))
        if there.sum() > 50:
            grid[~there] = np.nan
            self.grid[k], self.found[k] = grid, np.zeros((*there.shape, 4), np.float16)  # shift, weight, share with this number, trust

    def columns(self, curves, good, count):
        """The curves as a grid. In the middle plane the columns are evenly spaced. From there up and down a column goes on to
        the nearest place of the next curve (surf_follow), and is drawn a little towards even spacing. Where a curve leaves the
        course of those before, or leaves a part of the sheet out, the columns lose their hold: they lie evenly between their
        neighbours that have one, and remember for LATE planes where they have been. Columns that come too far apart, or too near
        to each other, are eased back (surf_ease), or the sheet between them would be lost (LONG). Where the cut itself jumps,
        because the core ends elsewhere, or where most columns lose their hold, all begin anew."""
        grid, rows, index = np.full((len(curves), count, 2), np.nan, np.float32), np.flatnonzero(good), np.arange(count)
        even, middle = index / (count - 1), len(rows) // 2
        ramp = np.minimum(1, np.minimum(index, index[::-1]) / 20)
        for way in (rows[middle:], rows[: middle + 1][::-1]):
            sure, where = None, even
            for i in way:
                c, along = curves[i], lengths(curves[i])
                place = lambda at: np.stack([np.interp(at, along, c[:, a]) for a in (0, 1)], 1).astype(np.float32)
                hold = ()
                if sure is not None and np.hypot(*(c[0] - sure[0])) < LEAP + 2 * STEP * abs(i - seen[0]):
                    near, late, kept = np.empty(count), abs(i - seen), np.empty(count, np.int64)
                    lib.surf_follow(count, sure, where * along[-1], len(c), c, along, near)
                    stays = np.hypot(*(place(near) - sure).T) < 1.5 * STEP + 2 * late
                    hold = kept[: lib.surf_apart(count, near, stays.astype(np.uint8), CLOSE * along[-1] / (count - 1), kept)]
                if len(hold) < 0.2 * count:
                    where, grid[i] = even, place(even * along[-1])
                    sure, seen = grid[i].copy(), np.full(count, i)
                    continue
                near = np.interp(index, hold, near[hold])
                spread = even * along[-1]
                at = spread + 0.95 * ndi.gaussian_filter1d(ramp * (near - spread), 2.0, mode="nearest")  # the ends stay on the cut
                at = np.clip(at, near - SLIP, near + SLIP)
                at[[0, -1]] = 0, along[-1]
                at, usual = np.interp(index, hold, at[hold]), along[-1] / (count - 1)
                lib.surf_ease(count, at, min(NARROW * STEP, 0.6 * usual), max(WIDE * STEP, 1.2 * usual), EASE)
                where, grid[i] = at / along[-1], place(at)
                held = np.isin(index, hold) | (late >= LATE)
                sure[held], seen[held] = grid[i][held], i
        return grid

    def off(self, p, way, k):
        """How far the places p lie from turn k, in turns. way: about where they are on the way from cut to cut, 0 to 1"""
        part = self.roll.part(p)
        off = self.field.at(p) - self.roll.sense * part - k
        beyond = ((way > 0.5) & (part < 0.25)).astype(int) - ((way < 0.5) & (part > 0.75))  # perhaps a little beyond the cut
        other = off - self.roll.sense * beyond
        return np.where(np.abs(other) < np.abs(off), other, off)

    def between(self, grid, k, most=12):
        """Vertices that are missing get a place between the nearest ones below and above them in their column, and are moved
        to the value k of the field"""
        there, i = np.isfinite(grid[..., 0]), np.arange(len(grid))[:, None]
        below = np.maximum.accumulate(np.where(there, i, -1), axis=0)
        above = np.minimum.accumulate(np.where(there, i, len(grid))[::-1], axis=0)[::-1]
        row, column = np.nonzero(~there & (below >= 0) & (above < len(grid)) & (above - below <= most))
        a, b = below[row, column], above[row, column]
        t = ((row - a) / np.maximum(b - a, 1))[:, None]
        place = (1 - t) * grid[a, column] + t * grid[b, column]
        grid[row, column] = self.to_level(self.z[row], place, column / (grid.shape[1] - 1), k)

    def to_level(self, z, place, way, k, steps=40):
        """Moves vertices within their plane to the place where the field has the value of turn k. Those that find none near by
        stay where they are."""
        out, left = place.copy(), np.arange(len(place))
        for step in range(steps):
            p = np.concatenate([z[left, None], out[left]], 1)
            off = self.off(p, way[left], k)
            left, p, off = (v[np.abs(off) > 0.01] for v in (left, p, off))
            if not len(left):
                return out
            normal, gap = self.slope(p)
            move = np.clip(-off * gap, -1.5, 1.5) * (gap < 25) * (1 if step < 20 else 0.5)
            out[left] += move[:, None] * normal[:, 1:]
        lost = left[np.abs(off) > 0.1]
        out[lost] = place[lost]
        return out

    def points(self, grid, rows):
        there = np.isfinite(grid[rows][..., 0])
        z = np.broadcast_to(self.z[rows][:, None], there.shape)
        return np.concatenate([z[there][:, None], grid[rows][there]], 1), there

    def slope(self, p):
        """Outward normal of the turns, and voxels to the next turn"""
        d = np.empty((len(p), 3))
        for axis in range(3):
            e = np.eye(3)[axis]
            round_core = (self.roll.part(p + e) - self.roll.part(p - e) + 0.5) % 1 - 0.5
            d[:, axis] = (self.field.at(p + e).astype(float) - self.field.at(p - e) - self.roll.sense * round_core) / 2
        steep = np.maximum(np.linalg.norm(d, axis=1), 1e-3)
        return (d / steep[:, None]).astype(np.float32), (1 / steep).astype(np.float32)

    def meet_sheets(self, rows, p, normal, number):
        """How far are the detected sheets from the vertices of these rows, along the normal of the turn?"""
        agreement = Agreement(p, np.abs(self.field.at(p) - number - self.roll.sense * self.roll.part(p)) < 0.25)
        order, begin, n, low = boxes(p, BESIDE)
        p, normal, number = (np.ascontiguousarray(v[order]) for v in (p, normal, number.astype(np.int32)))
        for k, grid in self.grid.items():
            v, there = self.points(grid, rows)
            if not len(v):
                continue
            outward, gap = self.slope(v)
            reach, (shift, weight, own) = (REACH * np.clip(gap, 3, 14)).astype(np.float32), np.empty((3, len(v)), np.float32)
            sheets = p, normal, number, begin, *map(int, n), low, BESIDE, BESIDE
            lib.surf_snap(len(v), v.astype(np.float32), outward, reach, np.full(len(v), k, np.int32), *sheets, shift, weight, own)
            sure = TRUST[0] * agreement(v) + TRUST[1] / gap + TRUST[2]
            self.found[k][rows][there] = np.stack([shift, np.minimum(weight, 1), own, 1 / (1 + np.exp(-sure))], 1)

    def surface(self, k):
        """Positions (z y x), support and trust of turn k, columns in the direction of growing angle"""
        grid, (shift, weight, own, trust) = self.grid.pop(k), np.moveaxis(self.found.pop(k).astype(np.float32), -1, 0)
        p, there = self.points(grid, slice(None))
        normal, _ = self.slope(p)
        level = np.maximum(np.hypot(normal[:, 1], normal[:, 2]), 0.5)  # moved inside the plane, so that a row keeps its height
        shift = spread_shift(shift, weight)[there] / level**2
        out = np.full((*there.shape, 3), np.nan)
        out[there] = np.stack([p[:, 0], p[:, 1] + shift * normal[:, 1], p[:, 2] + shift * normal[:, 2]], 1)
        support = np.where(there, np.where(weight < 0.5, 1, np.where(own > 0.5, 2, 3)), 0).astype(np.uint8)
        return cut_long(out, support, np.clip(np.round(100 * trust), 1, 100))


class Writer:
    """Writes turns, and joins every few of them to a strip. The outermost end of the sheet always comes first."""

    def __init__(self, out, roll, z, together, witnesses=()):
        self.out, self.roll, self.z, self.together, self.waiting, self.report = out, roll, z, together, [], {}
        level = z[::10]
        self.shared = dict(
            source=f"TurnLinks surfaces, numbers {roll.name}, volume {roll.volume}",
            scroll=roll.scroll,
            set=roll.name,
            label_voxel_in_level0_voxels=roll.ratio,
            layout=dict(columns="outermost end first", rows="increasing z"),
            normal_outward_sign=-1 if roll.sense > 0 else 1,
            normal_note="sign * cross(dP/dcolumn, dP/drow) in (x, y, z) points away from the scroll core",
            support_note="2 detected sheet with this number, 3 detected sheet with another number of its own, 1 no detected sheet, only the field, 0 outside",
            trust_note=tl_trust.note(witnesses),
            numbering=dict(
                cut_deg=float(np.degrees(roll.cut)),
                chirality=roll.sense,
                core_end=roll.full(np.stack([level, *roll.at(level)[::-1]], 1)).round(1).tolist(),
                note="level-0 voxels z, x, y; across the cut towards increasing angle the label changes by chirality",
            ),
        )

    def write(self, folder, grid, support, trust, extra):
        r, c = np.flatnonzero(support.any(1)), np.flatnonzero(support.any(0))
        rows, columns = slice(r[0], r[-1] + 1), slice(c[0], c[-1] + 1)
        z, y, x = np.moveaxis(self.roll.full(np.nan_to_num(grid[rows, columns])), -1, 0)
        more = dict(self.shared, **extra(columns))
        return tifxyz.save(folder, x, y, z, support[rows, columns], KINDS, self.roll.ratio * STEP, self.roll.um, more, trust[rows, columns])

    def turn(self, k, grid, support, trust):
        if self.roll.sense > 0:  # the angle grows on the way outward
            grid, support, trust = grid[:, ::-1], support[:, ::-1], trust[:, ::-1]
        m = self.write(f"{self.out}/windings/w{k:+04d}", grid, support, trust, lambda c: dict(winding=k))
        steps = np.linalg.norm(np.diff(grid, axis=1), axis=-1)  # nan where there is no surface
        length = np.median(np.nansum(steps[np.isfinite(steps).any(1)], 1)) * self.roll.ratio * self.roll.um / 1000
        self.report[k] = dict(length_mm=round(float(length), 1), area_cm2=round(m["area_cm2"], 3), **m["area_cm2_by_support"], **m["area_cm2_by_trust"])
        if len(self.waiting) == self.together:
            self.strip()
        if self.together:
            self.waiting.append((k, grid, support, trust))

    def strip(self):
        if not self.waiting:
            return
        turns = self.waiting[::-1]  # the outermost first; the last column of a turn is the first one of the next
        edges = np.r_[0, np.cumsum([t[1].shape[1] - 1 for t in turns])]

        def extra(c):
            ranges = np.clip(np.stack([edges[:-1], edges[1:]], 1) - c.start, 0, c.stop - c.start)
            return dict(component_winding_ids=[t[0] for t in turns], winding_column_ranges=ranges.tolist())

        joined = (np.concatenate([t[i][:, :-1] for t in turns], 1) for i in (1, 2, 3))
        self.write(f"{self.out}/strips/w{turns[-1][0]:+04d}_w{turns[0][0]:+04d}", *joined, extra)
        self.waiting = []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--cells", default="12,6,6", help="size of the cells of the field in voxels, z y x")
    ap.add_argument("--strip", type=int, default=4, help="turns in a strip; 0: no strips")
    ap.add_argument("--turns", help="FIRST:LAST, only these")
    ap.add_argument("--least", type=float, default=0.05, help="a turn is written if this part of it has been detected")
    ap.add_argument("--field", help="a finished field.npz: only the turns are taken out of it again")
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    a = ap.parse_args()
    t = time.time()

    def say(text):
        print(f"[{time.time() - t:5.0f} s] {text}", flush=True)

    warnings.filterwarnings("ignore", "All-NaN slice encountered")  # planes in which a turn has no curve
    library(a.threads)
    roll = Roll(a.run)
    points = Points(a.run, roll)
    first, last = int(min(points.turns)), int(max(points.turns))
    say(f"{sum(points.size) / 1e6:.1f} million points, turns {first} to {last}")
    cell, cover = [float(v) for v in a.cells.split(",")], Cover(points.sample[0])
    os.makedirs(a.out, exist_ok=True)
    unfinished = a.out + "/field.part"
    if a.field:
        field, used, shares = Field.load(a.field), None, None  # what the field rests on was said when it was made
    else:
        field, used, shares = lay_field(roll, points, cover, cell, say, unfinished)
        field.save(a.out + "/field.npz", roll)

    if a.turns:
        first, last = map(int, a.turns.split(":"))
    height = points.sample[0][:, 0]
    z = np.arange(np.ceil(height.min() / STEP), np.floor(height.max() / STEP) + 1) * STEP
    turns = Turns(field, roll, Inside(field, roll, cover, *points.sample[:2]), z, first, last - first + 1)
    del points.sample, height
    with ThreadPoolExecutor(a.threads) as pool:
        list(pool.map(turns.trace, range(first, last + 1)))
    say(f"{len(turns.grid)} turns traced")
    depth = np.array([np.minimum(z - low, high - z) for low, high in points.heights])  # how far a plane lies inside every chunk
    for i in range(len(roll.chunks)):
        rows = np.flatnonzero(depth.argmax(0) == i)
        if len(rows):
            turns.meet_sheets(slice(rows[0], rows[-1] + 1), *points.load(i)[:3])
    say("moved onto the detected sheets")

    new = tl_trust.Trust(a.run, a.threads) if os.path.exists(f"{a.run}/{roll.chunks[0]}.wit") else None
    writer = Writer(a.out, roll, z, a.strip, new.names if new else ())
    for k in range(first, last + 1):
        grid, support, trust = turns.surface(k) if k in turns.grid else (None, np.zeros(1), None)
        if grid is not None and (support > 0).mean() >= SCRAP and (support > 1).sum() >= a.least * (support > 0).sum():
            if new:
                trust = new.percent(k, grid, support, STEP * roll.ratio * roll.um / 1000)
            writer.turn(k, grid, support, trust)
        else:
            writer.strip()
    writer.strip()
    report = writer.report
    total = {n: round(sum(r[n] for r in report.values()), 2) for n in ("area_cm2", *KINDS.values(), *tifxyz.STEPS)}
    by_turn = {f"{k:+d}": r for k, r in report.items()}
    mm = roll.ratio * roll.um / 1000
    out = dict(scroll=roll.scroll, height_mm=round((z[-1] - z[0]) * mm, 1), length_m=round(sum(r["length_mm"] for r in report.values()) / 1000, 2))
    out.update(turns=len(report), **total, cells=field.cell.tolist(), points=used, points_within_turns=shares)
    out.update(seconds=round(time.time() - t), by_turn=by_turn)
    with open(a.out + "/surfaces.json", "w") as f:
        json.dump(out, f, indent=1)
    for file in (unfinished, unfinished + ".json"):
        if os.path.exists(file):
            os.remove(file)
    say(
        f"{len(report)} closed turns, {total['area_cm2']:,.0f} cm2: {total['detected']:,.0f} on a detected sheet with this number, "
        f"{total['other_number']:,.0f} on one with another number, {total['field_only']:,.0f} only from the field"
    )


if __name__ == "__main__":
    main()
