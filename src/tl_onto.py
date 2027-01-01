#!/usr/bin/env python3
"""The closed windings on the surfaces of another unrolling, with the numbers of this run.  Part of TurnLinks, MIT licence.

    python3 tl_onto.py OUT NAME[=WINDINGS[@UM]] [--to FOLDER] [--renumbered FOLDER] [--threads N]

NAME: an unrolling that this run has looked up (tl_witness.py: as a witness, or with --look); WINDINGS, if its folder has moved. It may
run well inside its sheets and still lose or double a winding here and there. This gives it back with the numbers of this run, so also
with every mark of people:

  1. A piece of sheet that lies on one of its surfaces says how the two count there: its own number less that of the surface. From all
     of them comes a map of the other one's whole sheet: how much further it counts, a whole number for every square millimetre, with
     as few and as short borders as the pieces allow (differences() below, an exact minimum).
  2. So every place of a closed winding knows on which surface it has to lie: the one that has its number there by this map. Where the
     winding has a gap, or lies too far away, it is taken from that surface: its place at the same height and angle (filled()).
  3. It moves there, up to 0.15 mm along its normal; where the other unrolling has no such surface, it keeps to its neighbours
     (one_height in tl_surfaces.cpp).
  4. Between any two vertices a new one is set, and all are laid onto that surface once more, as finely as it is drawn.
  5. A place for which the other unrolling has no surface gives way to the windings inside and outside of it (squeezed()).

Writes FOLDER (OUT/surfaces_onto_NAME)/windings/ and surfaces.json as tl_surfaces.py does, with half its step. In support.tif 4 says: on
a surface of the other unrolling, where no sheet with this number was detected. The other values, and trust.tif, are those of the vertex
before it moved.

--renumbered FOLDER also writes the surfaces of the other unrolling as they are, no vertex moved: only the numbers change, by the same
map, and where the answer changes within a winding, it is cut (w+012, w+012b ...) and ends 1 mm before that place. Where it has no
surface with a number any more, the part of the closed winding lies beside it (w+012_gap). renumbered.csv: which piece came from where.
"""

import argparse
import ctypes
import json
import os
import re
import sys
import time
from collections import Counter

import numpy as np
import tifffile
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tifxyz
import tl_solver
import tl_surfaces
import tl_witness
import vesdata

UM = 19.2  # all lengths below are in voxels of this size
FAR, WIDE, ASKED = 110.0, 35.0, 24  # how far a piece may be that is asked, how fast it counts less, how many are asked
ROW, PER, LAMBDA = 52.0, 128, 0.25  # the map of the differences: a row is so many voxels high, a turn has so many columns; what a border costs (mm)
UP, STEP = 8.0, 0.5  # how far a place may move, and in which steps
SHARP, PULL, SLOPE, JUMP = 0.8, 12.0, 0.4, 8.0  # the score of a height, and what a step and a jump between two places cost
LEAST, ROOM = 2.0, 4.0  # from winding to winding: never less than this, and unwillingly less than that
CLOSE = 3.0  # how far a vertex may move at the end
FURTHER = 40.0  # how far a place may be moved that is taken from the other surface as a whole
TURN = 40.0  # a whole winding, as a distance in the tree of the other surfaces
MARK = 3.0  # voxels of the run: so near a mark a piece is one that people have spoken about
NONE, SCRAP, MARGIN = -32768, 20, ROW  # no surface there; smaller pieces than so many cells are left out when a winding is cut; and so far from the cut it ends
KINDS = {**tl_surfaces.KINDS, 4: "witness"}


def pieces_of(run, about, name):
    """Of all pieces that lie on a surface of the other unrolling: place, own number, how much further that one counts, how sure"""
    column = tl_witness.names(about).index(name)
    place, number, further, sure = [], [], [], []
    for c in about["chunks"]:
        said = tl_witness.said(run, c, about)[:, column]
        own = np.fromfile(f"{run}/{c}.lab", np.int32).reshape(-1, 4)
        ok = (said[:, 1] > 0) & (own[:, 1] != 0) & (np.abs(own[:, 0]) < 9999)
        place.append(np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)[ok, 2:5])
        number.append(own[ok, 0])
        further.append((said[ok, 0] - own[ok, 0]).astype(np.int16))
        sure.append(said[ok, 1] / np.float32(1000))
    place, number, further, sure = (np.concatenate(v) for v in (place, number, further, sure))
    order = np.argsort(number, kind="stable")
    return place[order], number[order], further[order], sure[order]


class Other:
    """The surfaces of the other unrolling, asked for the height of one of them above a place"""

    def __init__(self, folder, um, unit, about):
        core = np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float)
        tl_witness.Unrolling.scan, tl_witness.Unrolling.other = vesdata.voxel_um(about), None
        self.u = tl_witness.Unrolling(folder, um, unit, core, about["chirality"])
        self.all, self.kept, self.um = self.u.windings, {}, um
        self.most = len(self.all) - len({w for w, _ in self.all})  # so many folders more than numbers
        self.cut = self.u.sense * float(about.get("cut", 0)) / 360
        self.begin = self.cut % 1 - self.u.seam + np.round(self.u.seam)  # its turns, less its number in our way of counting and the part before a place

    def outward(self, p, normal):
        """The normals turned away from the core"""
        out = self.u.from_core(p)
        side = np.sign(normal[..., 1] * out[..., 0] + normal[..., 2] * out[..., 1])
        return normal * np.where(side == 0, 1, side)[..., None]

    def part(self, p):
        """Which part of its winding, 0 to 1 from the cut outward, lies before a place"""
        return np.mod(self.u.angle(p) - self.cut, 1)

    def vertices(self, w, folder):
        if folder not in self.kept:  # by its folder, not by its number: some lay a torn winding in several folders with one number (w061, w061b)
            while len(self.kept) > 5 + self.most:
                self.kept.pop(next(iter(self.kept)))
            self.u.windings = [(w, folder)]
            self.kept[folder] = self.u.vertices(-1e9, 1e9)
            self.u.windings = self.all
        return self.kept[folder]

    def tree(self, low, high):
        """All vertices of the windings between two counts of turns, their normals and counts; the count is a fourth coordinate, so that a
        search keeps to one"""
        some = [self.vertices(w, d) for w, d in self.all if low - 1.6 < self.u.sign * w < high + 0.6]
        some = [v for v in some if v is not None]
        if not some:
            return None
        p, n, turns = (np.concatenate(v) for v in zip(*some))
        return cKDTree(np.c_[p, TURN * turns], balanced_tree=False, compact_nodes=False), p, n, turns

    def flat(self, tree):
        """The same vertices, laid flat: height, and turns as a length, both in voxels"""
        _, p, _, turns = tree
        size = 2 * np.pi * float(np.median(np.linalg.norm(self.u.from_core(p), axis=1)))
        return cKDTree(np.c_[p[:, 0], size * turns], balanced_tree=False, compact_nodes=False), p, size

    def at(self, flat, z, turns, threads):
        """The place of the surface with this count of turns at a height and angle, from the vertices around it; NaN: it is not there"""
        tree, p, size = flat
        out, some = np.full((len(z), 3), np.nan), np.flatnonzero(np.isfinite(turns))
        if not len(some):
            return out
        want = np.c_[z[some], size * turns[some]]
        far, i = tree.query(want, k=range(1, min(8, len(p)) + 1), distance_upper_bound=12, workers=threads)
        near = far[:, 0] < 8
        some, want, far, i = some[near], want[near], far[near], i[near]
        there = np.isfinite(far)
        i = np.where(there, i, i[:, :1])
        there &= np.linalg.norm(p[i] - p[i[:, :1]], axis=-1) < 12  # not another layer where the sheet lies in folds
        a = np.concatenate([np.ones((*i.shape, 1)), tree.data[i] - want[:, None]], -1) * np.sqrt(np.where(there, np.exp(-((far / 5) ** 2)), 0))[..., None]
        b = (p[i] - p[i[:, :1]]) * a[..., :1]
        plane = np.linalg.solve(np.einsum("nki,nkj->nij", a, a) + np.diag([1e-6, 0.5, 0.5]), np.einsum("nki,nkj->nij", a, b))[:, 0]
        good = np.linalg.norm(plane, axis=1) < far[:, 0] + 4
        out[some] = p[i[:, 0]] + np.where(good[:, None], plane, 0)
        return out

    def height(self, tree, p, normal, turns, most, threads):
        """How far above every place, along its normal, the surface with this count of turns lies; NaN: none within reach"""
        out = np.full(len(p), np.nan)
        ok = np.isfinite(turns) & np.isfinite(p).all(-1) & np.isfinite(normal).all(-1)
        if tree is None or not ok.any():
            return out
        tree, vertex, vertex_normal, _ = tree
        at, n, t, h = p[ok], normal[ok], TURN * turns[ok], np.zeros(ok.sum())
        for _ in range(2):  # the second time from where the first one has led to
            far, i = tree.query(np.c_[at + h[:, None] * n, t], distance_upper_bound=most + 6, workers=threads)
            good = np.isfinite(far)
            i = np.where(good, i, 0)
            same = (n * vertex_normal[i]).sum(1)
            h = np.where(good & (np.abs(same) > 0.5), ((vertex[i] - at) * vertex_normal[i]).sum(1) / np.where(np.abs(same) > 0.5, same, 1), np.nan)
            beside = np.linalg.norm(vertex[i] - at - h[:, None] * n, axis=1)
            h = np.where((beside < 8) & (np.abs(h) < most), h, np.nan)
            good &= np.isfinite(h)
            if not good.any():
                break
            h = np.where(good, h, 0)
        out[ok] = np.where(good, h, np.nan)
        return out


def normals(grid):
    """Unit normals at all vertices of a grid with gaps (NaN)"""
    side = []
    for axis in (0, 1):
        step = np.diff(grid, axis=axis)
        gap = np.full_like(np.take(grid, [0], axis), np.nan)
        a, b = np.concatenate([step, gap], axis), np.concatenate([gap, step], axis)
        side.append(np.where(np.isfinite(a + b), (a + b) / 2, np.where(np.isfinite(a), a, b)))
    n = np.cross(side[1], side[0])
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def differences(place, number, further, sure, marked, other, say=print):
    """How much further the other unrolling counts, all over its sheet: a whole number for every cell of a map of it (rows of ROW voxels of height,
    PER columns to a turn). Every piece that lies on it says one; the map has the lowest sum of what the pieces object to and of LAMBDA for every
    millimetre along which two different numbers meet (tl_solver.py: the exact minimum). So a single piece that errs changes nothing, and what
    changes, changes in one stretch with a border. Two numbers that lie further apart than one cost as many times more. Where a mark lies, its number
    stays, whatever else is said there."""
    turns = number + further + other.part(place)
    low, top = int(np.floor(turns.min())), int(place[:, 0].min() / ROW)
    row, column = (place[:, 0] / ROW).astype(np.int64) - top, ((turns - low) * PER).astype(np.int64)
    rows, columns = int(row.max()) + 1, (int(np.floor(turns.max())) - low + 1) * PER
    values, value = np.unique(further, return_inverse=True)
    far = np.bincount(column, np.linalg.norm(other.u.from_core(place), axis=1), columns)
    many = np.bincount(column, minlength=columns)
    known = np.flatnonzero(many)
    wide = np.interp(np.arange(columns), known, far[known] / many[known]) * 2 * np.pi / PER * UM / 1000  # mm that a column is wide
    cell = row * columns + column
    key, k = np.unique(cell * len(values) + value, return_inverse=True)
    weight, spoken = np.bincount(k, sure), np.bincount(k, marked)
    at, what = key // len(values), values[key % len(values)]
    total = np.bincount(at, weight, rows * columns)
    dense = np.median(total[total > 0] / wide[np.flatnonzero(total > 0) % columns])  # what a mm2 says usually
    most = np.maximum(dense * wide, 1e-9)[at % columns]
    weight = weight * np.minimum(1, most / total[at])  # a cell that has very many counts no more than usual
    # the borders between two cells; and what marks have said: those cells have their number, the others see them as one more voice
    ids = np.arange(rows * columns, dtype=np.int32).reshape(rows, columns)
    down, along = np.broadcast_to(LAMBDA * dense * wide, (rows - 1, columns)), np.full((rows, columns - 1), LAMBDA * dense * ROW * UM / 1000)
    one, two = np.concatenate([ids[:-1].ravel(), ids[:, :-1].ravel()]), np.concatenate([ids[1:].ravel(), ids[:, 1:].ravel()])
    border, fixed, given = np.concatenate([down.ravel(), along.ravel()]), np.zeros(rows * columns, bool), np.zeros(rows * columns, np.int32)
    best = np.argsort(spoken, kind="stable")
    best = best[spoken[best] > 0]
    fixed[at[best]], given[at[best]] = True, what[best]  # by the most of them, if marks say two things in one cell
    free, both = ~fixed[one] & ~fixed[two], fixed[one] != fixed[two]
    side, mark = np.where(fixed[one], two, one)[both], np.where(fixed[one], one, two)[both]
    said = ~fixed[at]
    at, what, weight = np.r_[at[said], side], np.r_[what[said], given[mark]], np.r_[weight[said], border[both]]
    one, two, border = one[free], two[free], border[free]
    # nodes: the cells; one of number 0 for every block of 8 x 8, so that none has very many relations; and one that holds these at one level: its
    # relations weigh more than all that the cells of a block can say
    blocks = (rows + 7) // 8, (columns + 7) // 8
    ground = rows * columns
    root, block = ground + blocks[0] * blocks[1], (at // columns // 8) * blocks[1] + at % columns // 8
    unit = min(1000 / np.bincount(at, weight).max(), 0.9 * tl_solver.MOST / np.bincount(block, weight).max())
    a = np.concatenate([one, ground + block, np.full(root - ground, root)])
    b = np.concatenate([two, at, np.arange(ground, root)])
    d = np.concatenate([np.zeros(len(one), np.int32), what, np.zeros(root - ground, np.int32)])
    w = np.concatenate([border * unit, weight * unit, np.full(root - ground, tl_solver.MOST)])
    guess = np.zeros(root + 1, np.int32)
    guess[:ground] = values[np.bincount(value, sure).argmax()]
    best = np.argsort(weight, kind="stable")
    guess[at[best]] = what[best]
    first = np.where(fixed, given, guess[:ground]).reshape(rows, columns)
    r, c = np.divmod(np.arange(ground), columns)
    p, q = np.divmod(np.arange(root - ground), blocks[1])
    middle = np.r_[np.c_[r, c], np.c_[8 * p + 3.5, 8 * q + 3.5], [[rows / 2, columns / 2]]]
    s = tl_solver.Solver(root + 1, a, b, d, np.clip(np.round(w), 1, tl_solver.MOST), place=middle, first=guess)
    if not s.solve():
        raise RuntimeError("the map of differences is not solved")
    field = np.where(fixed, given, np.asarray(s.number)[:ground] - int(s.number[root])).reshape(rows, columns)
    some = total.reshape(rows, columns) > 0
    say(f"the two counts differ by {np.unique(field)[0]:+d} to {np.unique(field)[-1]:+d}; {100 * (field == first)[some].mean():.1f} % of the cells as their own pieces say", flush=True)
    return field, low, top


class Map:
    """The differences between the two counts, asked from our side: which surface of the other unrolling has this number of ours here?"""

    def __init__(self, *pieces, other, say=print):
        self.field, self.low, self.top = differences(*pieces, other, say)
        rows, columns = self.field.shape
        self.own = (np.arange(columns // PER)[None, :, None] + self.low - self.field.reshape(rows, -1, PER)).astype(np.int16)

    def ask(self, z, part, number, near):
        """For places of closed windings (height, part of the winding before them, number): how much further the other one counts on the surface
        that has this number, NaN where none has it, and how sure that is. If two have it, the one is taken that `near`, a function of these
        places, says or the nearest to what it says; the other one is the third answer"""
        row = np.clip((z / ROW).astype(np.int64) - self.top, 0, len(self.own) - 1)
        here = self.own[row, :, np.clip((part * PER).astype(np.int64), 0, PER - 1)] == number[:, None]
        many, first = here.sum(1), here.argmax(1).astype(float)
        second, two = np.full(len(first), np.nan), np.flatnonzero(many > 1)
        if len(two):
            aim = near(two)
            unsure = two[np.isnan(aim)]
            aim = np.nan_to_num(aim) + number[two] - self.low
            first[two], second[two] = np.argsort(np.where(here[two], np.abs(np.arange(here.shape[1])[None] - aim[:, None]), np.inf), 1, kind="stable")[:, :2].T
        first[many == 0] = np.nan
        share = np.where(many > 1, 0.8, many > 0)
        if len(two):
            share[unsure] = 0.4
        return first + self.low - number, share, second + self.low - number


def votes(place, pieces, threads):
    """For every place: how much further the other unrolling counts there, by the pieces around it, and the share of these votes"""
    at, further, sure = pieces
    if len(at) < 5:
        return np.full(len(place), np.nan), np.zeros(len(place))
    far, i = cKDTree(at).query(place, k=min(ASKED, len(at)), distance_upper_bound=FAR, workers=threads)
    ok = np.isfinite(far)
    i = np.where(ok, i, 0)
    weight = np.where(ok, (np.exp(-((far / WIDE) ** 2) / 2) + 1e-4) * sure[i], 0)
    best, most, total, said = np.full(len(place), np.nan), np.zeros(len(place)), weight.sum(1), further[i]
    for value in np.unique(further):
        w = np.where(said == value, weight, 0).sum(1)
        best, most = np.where(w > most, value, best), np.maximum(w, most)
    return best, most / np.maximum(total, 1e-9)


def one_height(height, share, there, before):
    """The height of every cell of a winding (rows, columns): near `height` where `share` is large, smooth elsewhere, and above `before`, the
    height of the winding before it. NaN: not known"""
    steps = np.arange(-UP, UP + STEP / 2, STEP, dtype=np.float32)
    h = np.nan_to_num(height.astype(np.float32), nan=99)[..., None]
    apart = np.abs(h - steps)
    score = PULL * (share[..., None] ** 2 * np.maximum(np.exp(-(apart**2) / (2 * SHARP**2)), 0.5 * np.exp(-apart / 2))) - 0.003 * steps**2
    room = steps - np.nan_to_num(before.astype(np.float32), nan=-99)[..., None]
    score -= 0.15 * np.maximum(ROOM - room, 0) ** 2 + np.where(room < LEAST, 3 + 2 * (LEAST - room), 0)
    score, there, best = np.ascontiguousarray(score, np.float32), np.ascontiguousarray(there, np.uint8), np.zeros(there.shape, np.float32)
    pointer = ctypes.c_void_p
    ctypes.CDLL(HERE + "/libsurfaces.so").one_height(
        score.ctypes.data_as(pointer), there.ctypes.data_as(pointer), ctypes.c_int64(there.shape[0]), ctypes.c_int64(there.shape[1]), len(steps),
        ctypes.c_float(SLOPE), ctypes.c_float(JUMP), best.ctypes.data_as(pointer),
    )  # fmt: skip
    return np.where(there > 0, best * STEP - UP, 0)


def finer(grid):
    """The same surface with a vertex between any two; a new one is there where all are that it lies between"""
    rows, columns = grid.shape[:2]
    out = np.full((2 * rows - 1, 2 * columns - 1, 3), np.nan)
    out[::2, ::2] = grid
    out[1::2, ::2] = (grid[1:] + grid[:-1]) / 2
    out[::2, 1::2] = (grid[:, 1:] + grid[:, :-1]) / 2
    out[1::2, 1::2] = (grid[1:, 1:] + grid[1:, :-1] + grid[:-1, 1:] + grid[:-1, :-1]) / 4
    return out


def to_vertices(cells, normal, there, shape):
    """What the cells around it say, at every vertex: the mean of their moves"""
    total, many = np.zeros((*shape, 3)), np.zeros(shape)
    move = np.where(there[..., None], cells[..., None] * np.nan_to_num(normal), 0)
    for r in (0, 1):
        for c in (0, 1):
            total[r : r + there.shape[0], c : c + there.shape[1]] += move
            many[r : r + there.shape[0], c : c + there.shape[1]] += there
    return total / np.maximum(many, 1)[..., None]


def inside(columns, column, begins_inside):
    """How near the inner end of a winding a column lies: 1 there, 0 at the outer end"""
    return 1 - column / columns if begins_inside else column / columns


def step_of(grid):
    """The distance from one vertex to the next, in voxels"""
    d = np.linalg.norm(np.diff(grid, axis=0), axis=-1)
    d = d[np.isfinite(d)]
    return float(np.median(d)) if len(d) else 0.0


def filled(grid, detected, number, pieces, other, map_, threads):
    """One closed winding (z y x in voxels of UM, NaN: no surface) with its gaps closed, and brought near where it lies too far away: a vertex that is
    not there, or that rests on no detected sheet and has the surface with its number not within UP, gets the place of that surface at the same height and
    angle, if it has one there and this is not much further away than the gap is wide"""
    rows, columns = grid.shape[:2]
    ok, r = np.isfinite(grid).all(-1), np.arange(rows)
    if ok.sum() < 4:
        return grid
    known = np.flatnonzero(ok.any(1))
    z = np.interp(r, known, np.nanmean(grid[known, :, 0], 1)) if len(known) > 1 else np.full(rows, grid[ok][0, 0])
    k = np.nonzero(ok)
    part = other.part(grid[k])
    first = np.nanmedian(part[k[1] < max(1, columns // 10)]) < 0.5
    u = np.full(ok.shape, np.nan)  # the part of the winding before a vertex, growing outward also beyond the cut
    u[k] = part + beyond(part, inside(columns, k[1], first))
    for c in np.flatnonzero(ok.any(0) & ~ok.all(0)):  # at a gap: from what lies above and below
        some = np.flatnonzero(ok[:, c])
        u[:, c] = np.interp(r, some, u[some, c])
    u[: known[0]], u[known[-1] + 1 :] = np.nan, np.nan  # no rows above the first and below the last one
    k = np.nonzero(np.isfinite(u))
    u, there = u[k], ok[k]
    steps, near = ndi.distance_transform_edt(~ok, return_indices=True)
    p, away = grid[tuple(near)][k], FURTHER + 1.5 * step_of(grid) * steps[k]  # for a gap the nearest place that is there, and how far it may lie from it
    n = other.outward(p, np.nan_to_num(normals(grid))[k])
    further, _, second = map_.ask(z[k[0]], u - np.floor(u), number + np.floor(u).astype(int), lambda some: votes(p[some], pieces, threads)[0])
    aim, aim2 = number + u + further + other.begin, number + u + second + other.begin
    tree = other.tree(np.nanmin(np.r_[aim, aim2]), np.nanmax(np.r_[aim, aim2])) if np.isfinite(aim).any() else None
    if tree is None:
        return grid
    height = other.height(tree, p, n, np.where(there, aim, np.nan), UP, threads)
    some = np.flatnonzero(np.isnan(height) & np.isfinite(aim) & ~(there & detected[k]))
    flat = other.flat(tree)
    to = other.at(flat, z[k[0][some]], aim[some], threads)
    near_enough = lambda to, some: np.isfinite(to).all(-1) & (np.linalg.norm(np.nan_to_num(to) - p[some], axis=1) < away[some])
    good = near_enough(to, some)
    again = np.flatnonzero(~good & ~there[some] & np.isfinite(aim2[some]))  # two surfaces have this number, and the first one has a hole here or is too far away
    if len(again):
        to[again] = other.at(flat, z[k[0][some[again]]], aim2[some[again]], threads)
        good[again] = near_enough(to[again], some[again])
    out = grid.copy()
    out[k[0][some[good]], k[1][some[good]]] = to[good]
    return out


def beyond(part, inside):
    """At the ends of a winding a place may already lie beyond the cut: -1, 1"""
    return np.where((inside < 0.5) & (part < 0.1), 1, np.where((inside >= 0.5) & (part > 0.9), -1, 0))


def above(p, n, side, threads, low, high):
    """How far above every place, along its normal, another winding lies (its nearest place there, as a plane): between low and high, or NaN"""
    tree, at, normal = side
    far, i = tree.query(p, distance_upper_bound=30, workers=threads)
    ok = np.isfinite(far)
    i = np.where(ok, i, 0)
    same = (n * normal[i]).sum(1)
    h = ((at[i] - p) * normal[i]).sum(1) / np.where(same > 0.5, same, 1)
    beside = np.linalg.norm(at[i] - p - h[:, None] * n, axis=1)
    return np.where(ok & (same > 0.5) & (beside < 14) & (h > low) & (h < high), h, np.nan)


def side_of(fine, other, some=None):
    """The middles of the cells of a winding as it is written, and their normals, for the windings beside it; some: only at these vertices"""
    m = np.isfinite(fine[::2, ::2]).all(-1)
    m = m[:-1, :-1] & m[:-1, 1:] & m[1:, :-1] & m[1:, 1:]
    if some is not None:
        m &= some[1::2, 1::2]
    r, c = np.nonzero(m)
    if not len(r):
        return None
    r, c = 2 * r + 1, 2 * c + 1
    n = np.cross(fine[r, c + 1] - fine[r, c - 1], fine[r + 1, c] - fine[r - 1, c])
    size = np.linalg.norm(n, axis=1, keepdims=True)
    good = size[:, 0] > 1e-9
    if not good.any():
        return None
    r, c, n = r[good], c[good], n[good] / size[good]
    p = fine[r, c].astype(float)
    return cKDTree(p, balanced_tree=False, compact_nodes=False), p, other.outward(p, n)


def lay(grid, number, pieces, other, map_, before, threads):
    """One closed winding (z y x in voxels of UM, NaN: no surface) on the surfaces of the other unrolling; before: side_of() the winding inside. Returns
    the finer one, and which of its vertices lie on them"""
    corners = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]])
    there = np.isfinite(corners).all((0, -1))
    if not there.any():
        return None
    middle, along, down = corners.mean(0), corners[1] - corners[0] + corners[3] - corners[2], corners[2] - corners[0] + corners[3] - corners[1]
    n = np.cross(along, down)
    n = other.outward(middle, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9))
    k = np.nonzero(there)
    p, q = middle[k], n[k]
    columns = there.shape[1]
    first = np.nanmedian(other.part(p)[k[1] < max(1, columns // 10)]) < 0.5  # the columns begin at the inner end
    side = lambda c: inside(columns, c, first)
    part = other.part(p)
    more = beyond(part, side(k[1]))
    further, share, second = map_.ask(p[:, 0], part, number + more, lambda some: votes(p[some], pieces, threads)[0])
    two = np.isfinite(second)
    if two.any():  # two surfaces have this number here: neighbours take the same one
        less, most = np.fmin(further, second), np.fmax(further, second)
        weight, say = np.zeros(there.shape), np.zeros(there.shape)
        weight[k] = np.where(two, np.where(share > 0.5, 1, 1e-3), 0)
        say[k] = weight[k] * (further == most)
        outer = ndi.gaussian_filter(say, 3)[k] > 0.5 * ndi.gaussian_filter(weight, 3)[k]
        further, second = np.where(two, np.where(outer, most, less), further), np.where(two, np.where(outer, less, most), second)

    def turns(p, further, column):
        """The count of turns of the surface to lie on"""
        part = other.part(p)
        return number + further + part + beyond(part, column) + other.begin

    aim, aim2 = turns(p, further, side(k[1])), turns(p, second, side(k[1]))
    low, high = np.nanmin(np.r_[aim, aim2], initial=np.inf), np.nanmax(np.r_[aim, aim2], initial=-np.inf)
    tree = other.tree(low, high) if np.isfinite(low) else None
    found = other.height(tree, p, q, aim, UP, threads)
    again = np.flatnonzero(np.isnan(found) & np.isfinite(second))  # two surfaces have this number, and the first one has a hole here
    if len(again):
        found[again] = other.height(tree, p[again], q[again], aim2[again], UP, threads)
        further[again] = np.where(np.isfinite(found[again]), second[again], further[again])
    height, sure, last = np.full(there.shape, np.nan), np.zeros(there.shape), np.full(there.shape, np.nan)
    height[k], sure[k] = found, share
    if before is not None:  # a place with a surface goes there, whatever lies inside; one without keeps away from the winding inside
        last[k] = np.where(np.isfinite(found), np.nan, above(p, q, before, threads, -30, UP))
    move = one_height(height, sure, there, last)
    fine = finer(grid + to_vertices(move, n, there, grid.shape[:2]))
    n = other.outward(np.nan_to_num(fine), np.nan_to_num(normals(fine)))
    ok = np.isfinite(fine).all(-1) & (np.abs(n).sum(-1) > 0)
    say = np.full(there.shape, np.nan)
    say[k] = further
    k = np.nonzero(ok)
    own = say[np.minimum(k[0] // 2, there.shape[0] - 1), np.minimum(k[1] // 2, columns - 1)]
    height = np.full(ok.shape, np.nan)
    height[k] = other.height(tree, fine[k], n[k], turns(fine[k], own, side(k[1] / 2)), CLOSE, threads)
    on = np.isfinite(height)
    weight = ndi.gaussian_filter(on.astype(float), 2)
    soft = np.where(weight > 1e-3, ndi.gaussian_filter(np.where(on, height, 0), 2) / np.maximum(weight, 1e-3), 0) * np.minimum(2 * weight, 1)
    on &= np.abs(np.nan_to_num(height) - soft) < 1.5
    fine += np.where(on, np.nan_to_num(height), np.where(ok, soft, 0))[..., None] * n
    return fine, on


def squeezed(windings, other, threads):
    """windings: {number: (fine, on)} from lay(). Where the other unrolling has lost a winding, there is none of its surfaces for one of ours, and that one may
    lie wherever its neighbours in the sheet do: so it gives way to the windings inside and outside of it, which lie on a surface. First inwards, from the
    outermost winding on, then outwards; LEAST voxels from each, or halfway if there is no room for that"""
    sides = {k: side_of(fine, other) for k, (fine, _) in windings.items()}

    def give_way(k, inward):
        fine, on = windings[k]
        own = np.isfinite(fine).all(-1) & ~on
        if not own.any():
            return
        s, normal = np.nonzero(own), np.nan_to_num(normals(fine))
        p = fine[s].astype(float)
        n = other.outward(p, normal[s])
        ask = lambda j, low, high: above(p, n, sides[j], threads, low, high) if sides.get(j) is not None else np.full(len(p), np.nan)
        most, least = np.nan_to_num(ask(k + 1, -UP, 30) - LEAST, nan=np.inf), np.full(len(p), -np.inf)
        if not inward:
            least = np.nan_to_num(ask(k - 1, -30, UP) + LEAST, nan=-np.inf)
            tight = least > most
            least[tight] = most[tight] = (least[tight] + most[tight]) / 2
        move = np.clip(0, least, most)
        if np.abs(move).max() < 0.05:
            return
        flat = np.zeros(own.shape)
        flat[s] = np.minimum(move, 0) if inward else np.maximum(move, 0)
        soft = (ndi.gaussian_filter(flat, 1.5) / np.maximum(ndi.gaussian_filter(own.astype(float), 1.5), 1e-3))[s]
        move = np.clip(np.minimum(move, soft) if inward else np.where(move >= 0, np.maximum(move, soft), move), least, most)
        fine[s] = p + move[:, None] * n
        sides[k] = side_of(fine, other)

    for k in sorted(windings, reverse=True):
        give_way(k, True)
    for k in sorted(windings):
        give_way(k, False)


def told(other, x, m, aim):
    """The number under which a piece of a winding has to lie so that a reader (tl_witness.Unrolling) counts right on it. He takes it to begin within the first turn of its
    winding. x: positions (rows, columns), m: which of them belong to the piece, aim: the turns that he shall find there"""
    along, n = other.u.along(x, m) - other.u.seam, m.sum(0)
    along -= np.floor(np.average(along[n > 0], weights=n[n > 0]))
    return int(other.u.sign * np.round(np.median((aim - along[None])[m])))


def letters(n):
    """Nothing for the first of several, then b, c ... z, aa, ab ..."""
    out = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(97 + r) + out
    return "" if out == "a" else out


def whole_cells(m):
    """The vertices of these that belong to a cell with four of them, and how many cells there are"""
    cells, out = m[:-1, :-1] & m[:-1, 1:] & m[1:, :-1] & m[1:, 1:], np.zeros(m.shape, bool)
    for r in (0, 1):
        for c in (0, 1):
            out[r : r + cells.shape[0], c : c + cells.shape[1]] |= cells
    return out, int(cells.sum())


class Renumbered:
    """The surfaces of the other unrolling as they are, with the numbers that this run gives them: no vertex moves. The map says for every cell of its whole sheet how much
    further it counts. The commonest answer is the difference between the two ways of counting. A winding with another one gets another number, and one on which the
    answer changes is cut there (w+012, w+012b ...). Where it changes, the other unrolling goes over from one sheet to the next, and the map knows the place to about 1 mm:
    so its surface ends that far from there. gaps() lays the parts of our closed windings beside it where it has none now with their number (w+012_gap)"""

    def __init__(self, other, map_, to, frame):
        """frame: what our own windings say about the scan of their positions ("coordinates"); one of the other unrolling that says nothing gets it, too"""
        self.other, self.to, self.used, self.table, self.pieces, u = other, to, Counter(), [], [], other.u
        self.said, self.kept = {}, {}
        said = self.said
        (rows, columns), seen = map_.field.shape, Counter()
        for w, d in other.all:
            x, ok = u.read(d)
            if ok.sum() < 4 or min(ok.shape) < 2:
                continue
            x = np.where(ok[..., None], x, 0).astype(float)
            part = other.part(x)
            r = np.clip((x[..., 0] / ROW).astype(np.int64) - map_.top, 0, rows - 1)
            c = np.clip(np.nan_to_num((np.round(u.turns(w, x, ok) - other.begin - part) + part - map_.low) * PER).astype(np.int64), 0, columns - 1)
            v = said[d] = np.where(ok, map_.field[r, c], NONE).astype(np.int16)
            seen.update(dict(zip(*(q.tolist() for q in np.unique(v[ok], return_counts=True)))))
            border = np.zeros(ok.shape, bool)
            for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])):
                other_one = (v[a] != v[b]) & ok[a] & ok[b]
                border[a] |= other_one
                border[b] |= other_one
            if border.any():
                v[ndi.distance_transform_edt(~border) * step_of(np.where(ok[..., None], x, np.nan)) < MARGIN] = NONE
        self.usual = seen.most_common(1)[0][0]
        for w, d in other.all:
            for v in np.unique(said[d][said[d] != NONE]) if d in said else ():
                if whole_cells(said[d] == v)[1] < SCRAP:
                    continue
                (x, m, aim), meta = self.piece(w, d, v), {}
                if os.path.exists(d + "/meta.json"):
                    with open(d + "/meta.json") as f:
                        meta = {k: q for k, q in json.load(f).items() if not k.startswith("area") and k not in ("seen_cm2", "wrap", "winding")}
                um = meta.get("voxel_size_um") or meta.get("voxel_um") or other.um or u.scan
                if abs(um / u.scan - 1) < 0.005:
                    meta = {**frame, **meta}
                self.pieces.append((float(aim[m].min()), float(aim[m].max()), w, d, v))
                self.write(x, [tifffile.imread(f"{d}/{a}.tif") for a in "xyz"], m, aim, um, meta, os.path.basename(d), int(u.sign * (self.usual - v)))

    def piece(self, w, d, v):
        """Of one folder the part with this answer: positions, which vertices belong to it, and the turns that a reader shall find there"""
        x, ok = self.other.u.read(d)
        x = np.where(ok[..., None], x, 0).astype(float)
        return x, whole_cells(self.said[d] == v)[0], self.other.u.turns(w, x, ok) - (v - self.usual)

    def near(self, w, d, v):
        """Its vertices in a tree, the turns as a fourth coordinate, and how far one of them reaches"""
        if (d, v) not in self.kept:
            while len(self.kept) > 7:
                self.kept.pop(next(iter(self.kept)))
            x, m, aim = self.piece(w, d, v)
            self.kept[d, v] = cKDTree(np.c_[x[m], TURN * aim[m]], balanced_tree=False, compact_nodes=False), 0.9 * step_of(np.where(m[..., None], x, np.nan))
        return self.kept[d, v]

    def write(self, x, xyz, m, aim, um, meta, was, by, end=""):
        k = told(self.other, x, m, aim)
        self.used[k, end] += 1
        name = f"w{k:+04d}{letters(self.used[k, end])}{end}"
        os.makedirs(f"{self.to}/{name}", exist_ok=True)
        i, j = (slice(q[0], q[-1] + 1) for q in (np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))))
        m, p = m[i, j], [np.where(m, q, -1).astype(np.float32)[i, j] for q in xyz]
        for a, q in zip("xyz", p):
            tifffile.imwrite(f"{self.to}/{name}/{a}.tif", q, compression="zlib", predictor=3, photometric="minisblack")
        area = float(tifxyz.areas(*p, m).sum()) * (um * 1e-4) ** 2
        begins = dict(begins_deg=round(360 * self.other.u.seam * self.other.u.sense % 360, 3), note="here every winding begins to count, as in the unrolling itself; a piece need not begin there")
        meta.update(format="tifxyz", type="seg", uuid=name, name=name, bbox=[[float(f(q[m])) for q in p] for f in (np.min, np.max)], area_cm2=round(area, 4), was=was, numbering=begins)
        with open(f"{self.to}/{name}/meta.json", "w") as f:
            json.dump(meta, f, indent=1)
        self.table.append([k, name, was, by, area, end])

    def gaps(self, number, fine, scale, meta, threads):
        """fine: a winding from lay(); scale: voxels of UM in one of the scan. The parts of it without a vertex of the other unrolling with this number near them"""
        there = np.isfinite(fine).all(-1)
        x = np.where(there[..., None], fine, 0).astype(float)
        part, column = self.other.part(x), np.broadcast_to(np.arange(there.shape[1]), there.shape)
        first = np.nanmedian(np.where(there, part, np.nan)[:, : max(2, there.shape[1] // 10)]) < 0.5
        aim = number + self.usual + part + beyond(part, inside(there.shape[1] - 1, column, first)) + self.other.begin
        free, p = there.copy(), np.c_[x[there], TURN * aim[there]]
        for low, high, *which in self.pieces:
            if low < aim[there].max() + 0.1 and high > aim[there].min() - 0.1:
                tree, far = self.near(*which)
                free[there] &= ~np.isfinite(tree.query(p, distance_upper_bound=far, workers=threads)[0])
        m, many = whole_cells(ndi.binary_dilation(free, np.ones((3, 3), bool)) & there)
        if many >= SCRAP:
            keep = dict({k: meta[k] for k in ("coordinates", "volume") if k in meta}, voxel_size_um=meta["voxel_size_um"], scale=[2 * v for v in meta["scale"]])
            self.write(x, np.moveaxis((x[..., ::-1] + 0.5) / scale - 0.5, -1, 0), m, aim, meta["voxel_size_um"], keep, "TurnLinks", 0, "_gap")

    def list(self):
        """Of several pieces with the same number the largest gets the plain name; then the list of them all"""
        self.table.sort(key=lambda q: (q[0], q[5], -q[4]))
        used = Counter()
        for q in self.table:
            used[q[0], q[5]] += 1
            os.rename(f"{self.to}/{q[1]}", f"{self.to}/{q[1]}.now")
            q.append(f"w{q[0]:+04d}{letters(used[q[0], q[5]])}{q[5]}")
        for q in self.table:
            with open(f"{self.to}/{q[1]}.now/meta.json") as f:
                meta = dict(json.load(f), uuid=q[6], name=q[6])
            with open(f"{self.to}/{q[1]}.now/meta.json", "w") as f:
                json.dump(meta, f, indent=1)
            os.rename(f"{self.to}/{q[1]}.now", f"{self.to}/{q[6]}")
        with open(self.to + "/renumbered.csv", "w") as f:
            f.write("name,was,number changed by,cm2\n" + "".join(f"{q[6]},{q[2]},{q[3]:+d},{q[4]:.2f}\n" for q in self.table))
        theirs = [q for q in self.table if q[2] != "TurnLinks"]
        return sum(q[4] for q in theirs if q[3]), sum(q[4] for q in theirs), sum(q[4] for q in self.table) - sum(q[4] for q in theirs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("name")
    ap.add_argument("--to", help="folder for the windings (RUN/surfaces_onto_NAME)")
    ap.add_argument("--surfaces", help="the closed windings of this run (RUN/surfaces)")
    ap.add_argument("--renumbered", metavar="FOLDER", help="also the surfaces of the other unrolling as they are, only with other numbers where this run counts differently")
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    a = ap.parse_args()
    run, t0 = os.path.abspath(a.run), time.time()
    with open(run + "/run.json") as f:
        about = json.load(f)
    known = {**(about.get("witnesses") or {}), **(about.get("beside") or {})}
    a.name, _, folder = a.name.partition("=")
    if a.name not in known:
        sys.exit(f"this run has not looked up {a.name}: python3 turnlinks.py witness {a.run} {a.name}={folder or 'WINDINGS'} --look")
    folder, _, um = (folder or known[a.name].get("folder") or "").partition("@")
    if not os.path.isdir(folder):
        sys.exit(f"where are the windings of {a.name}? {a.name}=WINDINGS")
    if a.renumbered and os.path.isdir(a.renumbered) and os.listdir(a.renumbered):
        sys.exit(f"{a.renumbered} is not empty: --renumbered wants a new folder")
    tl_surfaces.library(a.threads)
    source = a.surfaces or run + "/surfaces"
    out = a.to or f"{run}/surfaces_onto_{a.name}"
    scan, unit = vesdata.voxel_um(about), vesdata.voxel_um(about) * 2 ** vesdata.ct_level(about)
    scale = unit / UM  # voxels of the run in voxels of UM
    place, number, further, sure = pieces_of(run, about, a.name)
    if not len(place):
        sys.exit(f"no piece of sheet of this run lies on a surface of {a.name}: is it the same scan?")
    marked = np.zeros(len(place), bool)
    if os.path.exists(run + "/marks_points.npy"):  # on the same sheet as a point that people have marked (tl_marks.py)
        points = np.load(run + "/marks_points.npy")
        if len(points):
            tree = cKDTree(np.c_[points[:, :3], TURN * points[:, 6]], balanced_tree=False, compact_nodes=False)
            marked = np.isfinite(tree.query(np.c_[place, TURN * number], distance_upper_bound=MARK, workers=a.threads)[0])
    place = (place + 0.5) * scale - 0.5
    axis = [[(c[0] + 0.5) * scale - 0.5, *[(v + 0.5) * scale - 0.5 for v in c[1:]]] for c in about["core"]]
    other = Other(folder, float(um) if um else None, UM, dict(about, core=axis))
    print(f"[{time.time() - t0:5.0f} s] {len(place) / 1e6:.1f} million pieces of sheet lie on a surface of {a.name}", flush=True)
    names = sorted((w for w in os.listdir(source + "/windings") if re.fullmatch(r"w[+-]\d+", w)), key=lambda w: int(w[1:]))
    map_ = Map(place, number, further, sure, marked, other=other, say=lambda *v, **more: print(f"[{time.time() - t0:5.0f} s]", *v, **more))
    frame = {k: v for k, v in tifxyz.load(f"{source}/windings/{names[0]}")[2].items() if k == "coordinates"} if names else {}
    theirs = Renumbered(other, map_, a.renumbered, frame) if a.renumbered else None
    before, report, seen, windings = None, {}, np.zeros(2), {}
    for w in names:
        k = int(w[1:])
        grid, support, _ = tifxyz.load(f"{source}/windings/{w}")
        i = slice(*np.searchsorted(number, (k, k + 1)))
        pieces = place[i], further[i], sure[i]
        grid = filled((grid + 0.5) * (scan / UM) - 0.5, support == 2 if support is not None else np.zeros(grid.shape[:2], bool), k, pieces, other, map_, a.threads)
        done = lay(grid, k, pieces, other, map_, before, a.threads)
        if done is None:
            continue
        windings[k] = done[0].astype(np.float32), done[1]
        before = side_of(windings[k][0], other, done[1])
        seen += done[1].sum(), np.isfinite(done[0]).all(-1).sum()
        if len(windings) % 10 == 0:
            print(f"[{time.time() - t0:5.0f} s] {len(windings)} of {len(names)} windings, {100 * seen[0] / seen[1]:.0f} % of them on a surface of {a.name}", flush=True)
    squeezed(windings, other, a.threads)
    for w in names:
        k = int(w[1:])
        if k not in windings:
            continue
        fine, on = windings.pop(k)
        _, support, meta = tifxyz.load(f"{source}/windings/{w}")
        if theirs:
            theirs.gaps(k, fine, scan / UM, meta, a.threads)
        trust = tifffile.imread(f"{source}/windings/{w}/trust.tif") if os.path.exists(f"{source}/windings/{w}/trust.tif") else None
        fine = (fine + 0.5) * (UM / scan) - 0.5
        there = np.isfinite(fine).all(-1)
        twice = lambda v: np.repeat(np.repeat(v, 2, 0), 2, 1)[: there.shape[0], : there.shape[1]]
        support = np.where(there, np.maximum(twice(support) if support is not None else 2, 1), 0).astype(np.uint8)
        support[there & on & (support != 2)] = 4
        z, y, x = np.moveaxis(np.nan_to_num(fine), -1, 0)
        gone = ("format", "type", "uuid", "name", "scale", "bbox", "area_vx2", "area_cm2", "area_cm2_by_support", "area_cm2_by_trust", "voxel_size_um", "coordinates")
        more = {key: v for key, v in meta.items() if key not in gone and key != "winding_column_ranges"}
        more["on_the_surfaces_of"] = a.name
        more["support_note"] = more.get("support_note", "").replace(", 0 outside", f", 4 on a surface of {a.name}, 0 outside")
        m = tifxyz.save(f"{out}/windings/{w}", x, y, z, support, KINDS, 1 / meta["scale"][0] / 2, meta["voxel_size_um"], more, twice(trust) if trust is not None else None, 2)
        steps = np.linalg.norm(np.diff(fine, axis=1), axis=-1)
        length = np.median(np.nansum(steps[np.isfinite(steps).any(1)], 1)) * scan / 1000
        report[k] = dict(length_mm=round(float(length), 1), area_cm2=round(m["area_cm2"], 3), **m["area_cm2_by_support"], **m.get("area_cm2_by_trust", {}))
    if theirs:
        changed, every, more = theirs.list()
        print(f"[{time.time() - t0:5.0f} s] {a.name} as it is, {every:,.0f} cm2: {changed:,.0f} have another number now, and {more:,.0f} cm2 of our own lie in its gaps: {a.renumbered}", flush=True)
    total = {key: round(sum(r.get(key, 0) for r in report.values()), 2) for key in next(iter(report.values())) if key != "length_mm"}
    old = {}
    if os.path.exists(source + "/surfaces.json"):
        with open(source + "/surfaces.json") as f:
            old = json.load(f)
    old.update(turns=len(report), length_m=round(sum(r["length_mm"] for r in report.values()) / 1000, 2), **total, on_the_surfaces_of=a.name, seconds=round(time.time() - t0), by_turn=report)
    with open(out + "/surfaces.json", "w") as f:
        json.dump(old, f, indent=1)
    print(f"[{time.time() - t0:5.0f} s] {len(report)} closed windings, {total['area_cm2']:,.0f} cm2, {100 * seen[0] / seen[1]:.0f} % of them on a surface of {a.name}: {out}")


if __name__ == "__main__":
    main()
