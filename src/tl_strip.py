#!/usr/bin/env python3
"""A sheet laid flat around one place, as the numbers are now.  Used by tl_live.py.  Part of TurnLinks, MIT licence.

usage: tl_strip.py RUN Z Y X OUT.jpg [--wide 60] [--high 12]

Every piece of sheet gets two small pictures of itself, read once from the scan and from the 3D ink prediction, in its own
plane. A sheet is laid flat by putting the pictures of its pieces side by side: the way along the sheet is the column, the
height in the roll is the row. Which pieces belong to it, only the numbers say. So after a mark nothing has to be read
again, and the new view is there within a tenth of a second. Where a number is wrong, a part of another sheet shows up, and
the fibres and the letters break off at its edge.

This is a quick view and not a surface: no field, no smoothing, and in tight folds the pieces lie one over the other.
"""

import argparse
import json
import os
import sys
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property

import numba
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import vesdata

LAYER = 24  # planes in one layer of windows
STEP = 2  # voxels of the run per pixel
WIDE, HIGH = 9, 8  # pixels on either side of the middle of a piece
PAPYRUS, INK = (0.0, 0.5), (-1.0, -0.5, 0.0, 0.5, 1.0)  # depths in voxels of the volume (two of the run), outward is positive
SIDE = 2  # sheets on either side whose pictures are read as well: a mark may bring them in
TAKE = 10.0, 5.0, 1.0, 1.4  # mm: how much of a sheet is taken over from another unrolling, to either side and up and down, and
# the distance of the points that say so


@numba.njit(fastmath=True, nogil=True, cache=True)
def read(chunk, low, place, along, up, normal, which, depths, best, total, count):
    """Adds one chunk of a volume to the pictures of the pieces `which`. Positions are in voxels of the volume"""
    nz, ny, nx = chunk.shape
    for k in which:
        for r in range(2 * HIGH):
            for c in range(2 * WIDE):
                u, v = c - WIDE + 0.5, r - HIGH + 0.5
                for d in depths:
                    z = place[k, 0] + v * up[k, 0] + d * normal[k, 0] - low[0]
                    y = place[k, 1] + u * along[k, 1] + v * up[k, 1] + d * normal[k, 1] - low[1]
                    x = place[k, 2] + u * along[k, 2] + v * up[k, 2] + d * normal[k, 2] - low[2]
                    a, b, e = int(np.floor(z)), int(np.floor(y)), int(np.floor(x))
                    if a < 0 or b < 0 or e < 0 or a >= nz or b >= ny or e >= nx:
                        continue
                    a1, b1, e1 = min(a + 1, nz - 1), min(b + 1, ny - 1), min(e + 1, nx - 1)
                    f, g, h = z - a, y - b, x - e
                    one = (1 - g) * ((1 - h) * chunk[a, b, e] + h * chunk[a, b, e1]) + g * ((1 - h) * chunk[a, b1, e] + h * chunk[a, b1, e1])
                    two = (1 - g) * ((1 - h) * chunk[a1, b, e] + h * chunk[a1, b, e1]) + g * ((1 - h) * chunk[a1, b1, e] + h * chunk[a1, b1, e1])
                    value = (1 - f) * one + f * two
                    best[k, r, c] = max(best[k, r, c], value)
                    total[k, r, c] += value
                    count[k, r, c] += 1


@numba.njit(fastmath=True, nogil=True, cache=True)
def put(pictures, which, column, row, shape):
    """The pictures side by side; where they overlap, the one counts more whose middle is nearer"""
    out, weight = np.zeros((pictures.shape[1], shape[0], shape[1]), np.float32), np.zeros(shape, np.float32)
    for i in range(len(which)):
        r0, c0 = int(np.floor(row[i])) - HIGH, int(np.floor(column[i])) - WIDE
        for r in range(2 * HIGH):
            if r0 + r < 0 or r0 + r >= shape[0]:
                continue
            for c in range(2 * WIDE):
                if c0 + c < 0 or c0 + c >= shape[1]:
                    continue
                w = (HIGH + 0.2 - abs(r + 0.5 - HIGH)) * (WIDE + 0.2 - abs(c + 0.5 - WIDE))
                w *= w
                weight[r0 + r, c0 + c] += w
                for m in range(pictures.shape[1]):
                    out[m, r0 + r, c0 + c] += w * pictures[which[i], m, r, c]
    for m in range(len(out)):
        out[m] /= np.maximum(weight, 1e-6)
    return out, weight


class Strips:
    """live: the session (tl_live.Live), whose numbers change. wide, high: mm on either side of the place"""

    def __init__(self, live, wide=60.0, high=12.0):
        self.live, self.wide, self.high, self.lock = live, wide, high, threading.Lock()
        self.parts, self.kept = OrderedDict(), OrderedDict()
        self.down = (live.about.get("page") or {1: "high", -1: "low"}[live.sense]) == "high"  # the top of the page lies at high z
        self.outward = 1 if self.down != (live.sense > 0) else -1  # does a reader's right hand point outward along the sheet?

    @cached_property
    def volumes(self):
        """The scan, and the ink prediction if there is one"""
        about = self.live.about
        url, n, _ = vesdata.sources(about)
        out, ink = [vesdata.level(url, n + 1)], about.get("ink")
        if ink and ink.rsplit("/", 1)[-1].isdigit():
            from vz import address

            group, k = ink.rsplit("/", 1)
            group = group if os.path.isdir(group) else address(group)
            for m in (int(k) + 1, int(k), int(k) + 2):  # the level with the voxels of the scan above
                if vesdata.fetch(f"{group}/{m}/.zarray") is None and vesdata.fetch(f"{group}/{m}/zarr.json") is None:
                    continue
                a = vesdata.Array(f"{group}/{m}")
                if all(abs(p - q) < 3 for p, q in zip(a.shape, out[0].shape)):
                    out.append(a)
                    break
        return out

    def part(self, c):
        """What the strips need of one chunk"""
        if c in self.parts:
            self.parts.move_to_end(c)
            return self.parts[c]
        live = self.live
        s = np.fromfile(f"{live.run}/{c}.sl", np.float32).reshape(-1, 14)
        side = np.fromfile(f"{live.run}/{c}.lab", np.int32).reshape(-1, 4)[:, 1]
        layer = s[:, 0].astype(np.int32)
        use = np.flatnonzero((s[:, 9] > 0.12) & ((layer > layer.min()) | (c == live.chunks[0])))  # a layer of two chunks once
        normal = s[use, 5:8] / np.linalg.norm(s[use, 5:8], axis=1, keepdims=True) * side[use, None]
        place = s[use, 2:5].copy()
        node = live.ids(c)[use]
        past = np.float32((live.sense * (live.angle(place) - live.cut)) % 1)  # part of the way round since the last step
        self.parts[c] = dict(place=place, normal=normal.astype(np.float32), node=node, past=past, layer=layer[use], piece=use, chunk=np.full(len(use), int(c[1:])))
        if live.names:  # the number on every other unrolling, and how sure it is
            self.parts[c]["said"] = live.said(c)[use]
        while len(self.parts) > 24:
            self.parts.popitem(last=False)
        return self.parts[c]

    def gather(self, z):
        """All pieces of the band of heights around z, in one table"""
        planes = self.high * 1000 / self.live.unit
        near = [c for c in self.live.chunks if int(c[1:]) * LAYER < z + planes and (int(c[1:]) + self.live.layers + 1) * LAYER > z - planes]
        if tuple(near) in self.kept:
            return self.kept[tuple(near)]
        parts = [self.part(c) for c in near]
        table = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        table["picture"] = np.full(len(table["node"]), -1, np.int32)
        table["pictures"] = None
        self.kept[tuple(near)] = table
        while len(self.kept) > 2:
            self.kept.popitem(last=False)
        return table

    def look(self, table, which, said=None):
        """Reads the pictures of pieces that have none yet"""
        new = which[table["picture"][which] < 0]
        if not len(new):
            return 0
        half = (table["place"][new] + 0.5) / STEP - 0.5
        n = table["normal"][new]
        flat = np.maximum(np.hypot(n[:, 1], n[:, 2]), 0.2)
        right = self.live.sense * self.outward  # columns grow to the reader's right
        along = np.stack([0 * flat, n[:, 2] / flat, -n[:, 1] / flat], 1) * right  # the way round the core
        up = np.stack([1 + 0 * flat, -n[:, 0] * n[:, 1] / flat**2, -n[:, 0] * n[:, 2] / flat**2], 1)
        up = np.clip(up, -2, 2) * (-1 if self.down else 1)  # rows grow downward on the page
        along, up, half = (np.ascontiguousarray(v, np.float32) for v in (along, up, half))
        reach = np.abs(along) * WIDE + np.abs(up) * HIGH + 2
        out = np.zeros((len(new), len(self.volumes), 2 * HIGH, 2 * WIDE), np.uint8)
        for m, (volume, depths) in enumerate(zip(self.volumes, (PAPYRUS, INK))):
            size = np.array(volume.chunks)
            low, high = np.floor((half - reach) / size).astype(int), np.floor((half + reach) / size).astype(int)
            wanted = {}
            for k in range(len(new)):
                for i in np.ndindex(*(high[k] - low[k] + 1)):
                    wanted.setdefault(tuple((low[k] + i).tolist()), []).append(k)
            grid = [-(-s // c) for s, c in zip(volume.shape, volume.chunks)]
            wanted = {i: np.array(k) for i, k in sorted(wanted.items()) if all(0 <= a < b for a, b in zip(i, grid))}
            best, total = (np.zeros((len(new), 2 * HIGH, 2 * WIDE), np.float32) for _ in range(2))
            count, names = np.zeros(best.shape, np.int32), list(wanted)
            with ThreadPoolExecutor(12) as pool:
                for at in range(0, len(names), 24):  # a few chunks at a time stay in memory
                    for i, chunk in zip(names[at : at + 24], pool.map(volume.chunk, names[at : at + 24])):
                        if chunk is not None:
                            read(chunk, np.array(i) * size, half, along, up, n, wanted[i], np.array(depths), best, total, count)
                    if said:
                        said((m + min(at + 24, len(names)) / len(names)) / len(self.volumes))
            out[:, m] = np.clip(best if m else total / np.maximum(count, 1), 0, 255)
        before = table["pictures"] if table["pictures"] is not None else out[:0]
        table["picture"][new] = np.arange(len(new)) + len(before)
        table["pictures"] = np.concatenate([before, out])
        return len(new)

    def sheet(self, table, seed, z, by=None):
        """All pieces on the sheet through one piece, and where each of them lies when it is laid flat. by: as another unrolling
        has the sheet, its place in live.names"""
        live, at, known, number = self.live, seed, True, None
        if by is None:
            number = np.asarray(live.number)[table["node"]]
        else:
            number, known = table["said"][:, by, 0].astype(np.int32), table["said"][:, by, 1] > 0
            if not known[at]:  # this unrolling has no surface here: the nearest place of the same sheet where it has one
                off = table["place"] - table["place"][at]
                near = np.flatnonzero(known & (np.abs(off @ table["normal"][at]) < 2.5) & ((off * off).sum(1) < 30**2))
                if not len(near):
                    return None
                at = near[(off[near] ** 2).sum(1).argmin()]
        middle, turns = table["place"][at], number[at] + table["past"][at]
        round_ = 2 * np.pi * np.hypot(*(middle[1:] - [np.interp(middle[0], live.core[:, 0], live.core[:, k]) for k in (2, 1)]))
        half = self.wide * 1000 / live.unit  # voxels
        off, wide = number + table["past"] - turns, 1.25 * min(half / max(round_, 1), 1.5)
        planes = self.high * 1000 / live.unit
        here = known & (np.abs(table["place"][:, 0] - z) < planes + 14)
        mine = np.flatnonzero(here & (np.abs(off) < wide))
        way = self.way(table, mine, off[mine], wide, float(z))
        if way is None:
            return None
        place, shape = table["place"][mine], (int(2 * planes / STEP), int(2 * half / STEP))
        s = self.along(*way[:3], table["layer"][mine], off[mine])
        col = self.outward * s / STEP + shape[1] / 2
        row = (z - place[:, 0] if self.down else place[:, 0] - z) / STEP + shape[0] / 2
        good = (col > -WIDE) & (col < shape[1] + WIDE)
        sure = np.ones(len(mine)) if by is None else table["said"][mine, by, 1] / 1000
        return dict(mine=mine[good], sure=sure[good], col=col[good], row=row[good], shape=shape, line=way[3], turns=turns, off=off, here=here, wide=wide)

    def seed(self, table, chunk, piece):
        """The place of a piece in the table, or None"""
        at = np.flatnonzero(table["node"] == int(self.live.ids(chunk)[piece]))
        if not len(at):  # a layer that two chunks have
            at = np.flatnonzero((np.abs(table["place"] - self.live.chunk(chunk)["place"][piece]) < 0.01).all(1))
        return at[0] if len(at) else None

    def lay(self, chunk, piece, z, said=None, by=None):
        """The sheet through one piece, laid flat. Answers the pictures (papyrus, ink, where there is sheet), and for the plane z
        the way of the sheet through it: column, y, x. by: as another unrolling has the sheet, its place in live.names"""
        with self.lock:
            table = self.gather(float(z))
            at = self.seed(table, chunk, piece)
            q = None if at is None else self.sheet(table, at, z, by)
            if q is None:
                return None
            mine, off, wide = q["mine"], q["off"], q["wide"]
            if by is None:  # the sheets beside it, too: a mark may bring them in
                near = np.abs(off - np.round(off)) < wide if wide < 0.5 else True
                self.look(table, np.union1d(mine, np.flatnonzero(q["here"] & near & (np.abs(off) < SIDE + wide))), said)
            else:
                self.look(table, mine, said)
            pictures, weight = put(table["pictures"], table["picture"][mine], q["col"], q["row"], q["shape"])
            line = q["line"]
            path = np.stack([self.outward * line[:, 0] / STEP + q["shape"][1] / 2, line[:, 1], line[:, 2]], 1)
            new = np.zeros(len(mine), bool) if by is not None else self.change(table["node"][mine]) != self.change(table["node"][[at]])
            nothing = np.zeros((1, 0, 2 * HIGH, 2 * WIDE), np.uint8)  # what the last answer has brought to the sheet that runs through the middle
            lit = put(nothing, np.zeros(int(new.sum()), np.int64), q["col"][new], q["row"][new], q["shape"])[1] > 0
            out = dict(pictures=np.clip(pictures, 0, 255).astype(np.uint8), there=weight > 0, lit=lit, path=path[np.argsort(path[:, 0])], pieces=len(mine))
            out["winding"] = int(np.asarray(self.live.number)[table["node"][at]]) if by is None else None
            return dict(out, turns=float(q["turns"]), wide=float(wide), mm=STEP * self.live.unit / 1000, cells=np.c_[q["col"], q["row"], table["place"][mine], q["sure"]])

    def change(self, node):
        """By how much the last answer has changed these numbers"""
        place, before = self.live.lately()
        if not len(place):
            return np.zeros(len(node), int)
        k = np.minimum(np.searchsorted(place, node), len(place) - 1)
        return np.where(place[k] == node, np.asarray(self.live.number)[node] - before[k], 0)

    def whole(self, chunk, piece, z, around=30.0):
        """How much of the sheet is there within so many mm to either side, in our numbers and in every other unrolling; None = it
        has no surface here"""
        with self.lock:
            table, out = self.gather(float(z)), []
            at = self.seed(table, chunk, piece)
            for by in [None, *range(len(self.live.names))] if at is not None else []:
                q = self.sheet(table, at, z, by)
                if q is not None:
                    nothing = np.zeros((1, 0, 2 * HIGH, 2 * WIDE), np.uint8)
                    there = put(nothing, np.zeros(len(q["mine"]), np.int64), q["col"], q["row"], q["shape"])[1] > 0
                    n, m = int(around * 1000 / self.live.unit / STEP), there.shape[1] // 2
                    q = round(float(there[:, max(0, m - n) : m + n].mean()), 3)
                out.append(q)
            return out

    def taken(self, chunk, piece, z, by):
        """The places of a mark that takes over the middle of the sheet as another unrolling has it, without its picture"""
        with self.lock:
            table = self.gather(float(z))
            at = self.seed(table, chunk, piece)
            q = self.sheet(table, at, z, by) if at is not None else None
        if q is None:
            return []
        cells = np.c_[q["col"], q["row"], table["place"][q["mine"]], q["sure"]]
        return self.points(dict(there=np.zeros(q["shape"], bool), mm=STEP * self.live.unit / 1000, cells=cells), q["shape"][1] / 2)

    @staticmethod
    def points(strip, column):
        """Places for a mark "one sheet" that takes over a part of a strip: a grid of points around a column, row by row, to and fro"""
        side, high, fine, rough = (v / strip["mm"] for v in TAKE)
        col, row, sure = strip["cells"][:, 0] - column, strip["cells"][:, 1] - strip["there"].shape[0] / 2, strip["cells"][:, 5]
        some = np.flatnonzero((np.abs(col) < side) & (np.abs(row) < high) & (sure > 0.3))
        r, c = np.round(row[some] / rough).astype(int), np.round(col[some] / fine).astype(int)
        far = np.hypot(row[some] - r * rough, col[some] - c * fine)
        best = some[np.lexsort((far, c, r))]
        r, c = np.round(row[best] / rough).astype(int), np.round(col[best] / fine).astype(int)
        first = np.r_[True, (np.diff(r) != 0) | (np.diff(c) != 0)] if len(best) else np.zeros(0, bool)
        best, r, c = best[first], r[first], c[first]
        return strip["cells"][best[np.lexsort((np.where(r % 2, -c, c), r))], 2:5]

    def way(self, table, mine, off, wide, z):
        """How far along the sheet every part of a turn lies, layer by layer: the middles of the pieces, smoothed"""
        if len(mine) < 10:
            return None
        layer = table["layer"][mine]
        layers = np.arange(layer.min(), layer.max() + 1)
        place = table["place"][mine]
        count = max(8, int(2 * wide * 2 * np.pi * np.median(np.hypot(*(place[:, 1:] - np.median(self.live.core[:, [2, 1]], axis=0)).T)) / 10))
        bins = np.linspace(-wide, wide, count + 1)
        b = np.clip(np.digitize(off, bins) - 1, 0, count - 1)
        key = (layer - layers[0]) * count + b
        middle = None
        for _ in range(2):  # the second time without those that lie on another sheet
            w = np.ones(len(mine)) if middle is None else 1.0 / (1 + (np.linalg.norm(place[:, 1:] - middle.reshape(-1, 2)[key], axis=1) / 4) ** 4)
            total = np.bincount(key, w, len(layers) * count).reshape(len(layers), count)
            sums = np.stack([np.bincount(key, w * place[:, k], len(layers) * count).reshape(len(layers), count) for k in (1, 2)], -1)
            for axis, far in ((0, 3), (1, 1), (0, 3), (1, 1)):  # over the neighbours
                total, sums = box(total, axis, far), box(sums, axis, far)
            middle = sums / np.maximum(total, 1e-9)[..., None]
            for k in range(len(layers)):
                ok = total[k] > 1e-3
                if ok.sum() < 2:
                    middle[k] = np.nan
                    continue
                for m in (0, 1):
                    middle[k, :, m] = np.interp(np.arange(count), np.flatnonzero(ok), middle[k, ok, m])
        good = np.isfinite(middle[:, 0, 0])
        if not good.any():
            return None
        for k in np.flatnonzero(~good):
            middle[k] = middle[np.flatnonzero(good)[np.abs(np.flatnonzero(good) - k).argmin()]]
        length = np.cumsum(np.concatenate([np.zeros((len(layers), 1)), np.hypot(*np.moveaxis(np.diff(middle, axis=1), -1, 0))], 1), 1)
        centre = (bins[:-1] + bins[1:]) / 2
        length -= np.array([np.interp(0, centre, v) for v in length])[:, None]
        k = int(np.clip(z // LAYER - layers[0], 0, len(layers) - 1))
        return layers, centre, length, np.c_[length[k], middle[k]]

    @staticmethod
    def along(layers, centre, length, layer, off):
        """Voxels along the sheet for pieces at these parts of a turn"""
        out, width = np.zeros(len(off)), centre[1] - centre[0]
        at = np.clip((off - centre[0]) / width, 0, len(centre) - 1.001)
        i, f, k = at.astype(int), at - at.astype(int), layer - layers[0]
        out = length[k, i] * (1 - f) + length[k, np.minimum(i + 1, len(centre) - 1)] * f
        beyond = off - np.clip(off, centre[0], centre[-1])
        slope = (length[k, -1] - length[k, 0]) / (centre[-1] - centre[0])
        return out + beyond * slope


def box(a, axis, far):
    """Sum over the neighbours up to `far` places away"""
    pad = [(0, 0)] * a.ndim
    pad[axis] = (far + 1, far)
    c = np.cumsum(np.pad(a, pad), axis)
    n = a.shape[axis]
    return np.take(c, range(2 * far + 1, 2 * far + 1 + n), axis) - np.take(c, range(n), axis)


def picture(strip):
    """The strip as one picture: papyrus in its colour, ink dark"""
    import cv2

    ct = strip["pictures"][0].astype(np.float32)
    ink = strip["pictures"][1].astype(np.float32) if len(strip["pictures"]) > 1 else 0 * ct
    there = strip["there"]
    size = (2 * round(1.2 / strip["mm"]) + 1,) * 2  # the scan is not equally bright everywhere: seen against 1.2 mm around
    many, one, two = (cv2.blur(np.float32(there * v), size) for v in (1, ct, ct * ct))
    many = np.maximum(many, 1e-6)
    wide = np.maximum(np.sqrt(np.maximum(two / many - (one / many) ** 2, 0)), 6)
    grey = np.clip(0.55 + (ct - one / many) / wide / 4.4, 0, 1) * 0.6 + 0.38
    dark = np.clip((ink - 70) / 110, 0, 1)
    out = np.stack([grey * k for k in (0.66, 0.84, 1.0)], -1) * (1 - 0.9 * dark)[..., None]  # blue, green, red
    return np.uint8(255 * np.where(there[..., None], out, 0.09))


def main():
    import cv2

    import tl_live

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("place", type=float, nargs=3, help="z y x in voxels of the run")
    ap.add_argument("out")
    ap.add_argument("--wide", type=float, default=60, help="mm on either side")
    ap.add_argument("--high", type=float, default=12, help="mm above and below")
    a = ap.parse_args()
    live = tl_live.Numbered(a.run, (a.place[0], a.high))
    found = live.under(np.array(a.place))
    if not found:
        sys.exit("no sheet at this place")
    strip = Strips(live, a.wide, a.high).lay(*found, a.place[0])
    cv2.imwrite(a.out, picture(strip))
    print(json.dumps(dict(pieces=strip["pieces"], size=strip["there"].shape)))


if __name__ == "__main__":
    main()
