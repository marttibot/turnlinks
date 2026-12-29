#!/usr/bin/env python3
"""The closed windings on the surfaces of another unrolling, with the numbers of this run.  Part of TurnLinks, MIT licence.

    python3 tl_onto.py OUT NAME[=WINDINGS[@UM]] [--to FOLDER] [--threads N]

NAME: an unrolling that this run has looked up (tl_witness.py: as a witness, or with --look); WINDINGS, if its folder has moved. It may
run well inside its sheets and still lose or double a winding here and there. This gives it back with the numbers of this run, so also
with every mark of people:

  1. A piece of sheet that lies on one of its surfaces says how the two count there: its own number less that of the surface.
  2. Every place of a closed winding asks the pieces of its winding within two millimetres, and so knows the surface to lie on.
  3. It moves there, up to 0.15 mm along its normal; where the other unrolling has no surface or the pieces disagree, it keeps to its
     neighbours (one_height in tl_surfaces.cpp). To pass the winding inside it has a high price.
  4. Between any two vertices a new one is set, and all are laid onto that surface once more, as finely as it is drawn.

Writes FOLDER (OUT/surfaces_onto_NAME)/windings/ and surfaces.json as tl_surfaces.py does, with half its step. In support.tif 4 says: on
a surface of the other unrolling, where no sheet with this number was detected. The other values, and trust.tif, are those of the vertex
before it moved.
"""

import argparse
import ctypes
import json
import os
import re
import sys
import time

import numpy as np
import tifffile
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tifxyz
import tl_surfaces
import tl_witness
import vesdata

UM = 19.2  # all lengths below are in voxels of this size
FAR, WIDE, ASKED = 110.0, 35.0, 24  # how far a piece may be that is asked, how fast it counts less, how many are asked
UP, STEP = 8.0, 0.5  # how far a place may move, and in which steps
SHARP, PULL, SLOPE, JUMP = 0.8, 12.0, 0.4, 8.0  # the score of a height, and what a step and a jump between two places cost
LEAST, ROOM = 2.0, 4.0  # from winding to winding: never less than this, and unwillingly less than that
CLOSE = 3.0  # how far a vertex may move at the end
TURN = 40.0  # a whole winding, as a distance in the tree of the other surfaces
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
        self.all, self.kept = self.u.windings, {}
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
        if w not in self.kept:
            while len(self.kept) > 5:
                self.kept.pop(next(iter(self.kept)))
            self.u.windings = [(w, folder)]
            self.kept[w] = self.u.vertices(-1e9, 1e9)
            self.u.windings = self.all
        return self.kept[w]

    def tree(self, low, high):
        """All vertices of the windings between two counts of turns; the count is a fourth coordinate, so that a search keeps to one"""
        some = [self.vertices(w, d) for w, d in self.all if low - 1.6 < self.u.sign * w < high + 0.6]
        some = [v for v in some if v is not None]
        if not some:
            return None
        p, n, turns = (np.concatenate(v) for v in zip(*some))
        return cKDTree(np.c_[p, TURN * turns], balanced_tree=False, compact_nodes=False), p, n

    def height(self, tree, p, normal, turns, most, threads):
        """How far above every place, along its normal, the surface with this count of turns lies; NaN: none within reach"""
        out = np.full(len(p), np.nan)
        ok = np.isfinite(turns) & np.isfinite(p).all(-1) & np.isfinite(normal).all(-1)
        if tree is None or not ok.any():
            return out
        tree, vertex, vertex_normal = tree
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
            if good.all() or not good.any():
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


def lay(grid, number, pieces, other, before, threads):
    """One closed winding (z y x in voxels of UM, NaN: no surface) on the surfaces of the other unrolling. Returns the finer one, which of its
    vertices lie on them, and its cells for the next winding"""
    corners = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]])
    there = np.isfinite(corners).all((0, -1))
    if not there.any():
        return None
    middle, along, down = corners.mean(0), corners[1] - corners[0] + corners[3] - corners[2], corners[2] - corners[0] + corners[3] - corners[1]
    n = np.cross(along, down)
    n = other.outward(middle, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9))
    k = np.nonzero(there)
    p, q = middle[k], n[k]
    further, share = votes(p, pieces, threads)
    columns = there.shape[1]

    def turns(p, further, column):
        """The count of turns of the surface to lie on. At the ends of a winding a place may already lie beyond the cut"""
        part, outer_first = other.part(p), column < 0.5
        part = np.where(outer_first & (part < 0.1), part + 1, np.where(~outer_first & (part > 0.9), part - 1, part))
        return number + further + part + other.begin

    far_out = np.nanmedian(other.part(p)[k[1] < max(1, columns // 10)]) < 0.5  # the columns begin at the inner end
    side = lambda c: 1 - c / columns if far_out else c / columns
    aim = turns(p, further, side(k[1]))
    low, high = np.nanmin(aim, initial=np.inf), np.nanmax(aim, initial=-np.inf)
    tree = other.tree(low, high) if np.isfinite(low) else None
    height, sure, last = np.full(there.shape, np.nan), np.zeros(there.shape), np.full(there.shape, np.nan)
    height[k], sure[k] = other.height(tree, p, q, aim, UP, threads), share
    if before is not None:  # the winding inside this one, where it lies now
        far, i = before[0].query(p, distance_upper_bound=30, workers=threads)
        ok = np.isfinite(far)
        i = np.where(ok, i, 0)
        same = (q * before[2][i]).sum(1)
        h = ((before[1][i] - p) * before[2][i]).sum(1) / np.where(same > 0.5, same, 1)
        beside = np.linalg.norm(before[1][i] - p - h[:, None] * q, axis=1)
        last[k] = np.where(ok & (same > 0.5) & (beside < 14) & (h < 2), h, np.nan)
    move = one_height(height, sure, there, last)
    p = p + move[k][:, None] * q
    after = (cKDTree(p), p, q)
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
    return fine + np.where(on, np.nan_to_num(height), np.where(ok, soft, 0))[..., None] * n, on, after


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("name")
    ap.add_argument("--to", help="folder for the windings (RUN/surfaces_onto_NAME)")
    ap.add_argument("--surfaces", help="the closed windings of this run (RUN/surfaces)")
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
    tl_surfaces.library(a.threads)
    source = a.surfaces or run + "/surfaces"
    out = a.to or f"{run}/surfaces_onto_{a.name}"
    scan, unit = vesdata.voxel_um(about), vesdata.voxel_um(about) * 2 ** vesdata.ct_level(about)
    scale = unit / UM  # voxels of the run in voxels of UM
    place, number, further, sure = pieces_of(run, about, a.name)
    place = (place + 0.5) * scale - 0.5
    axis = [[(c[0] + 0.5) * scale - 0.5, *[(v + 0.5) * scale - 0.5 for v in c[1:]]] for c in about["core"]]
    other = Other(folder, float(um) if um else None, UM, dict(about, core=axis))
    print(f"[{time.time() - t0:5.0f} s] {len(place) / 1e6:.1f} million pieces of sheet lie on a surface of {a.name}", flush=True)
    names = sorted((w for w in os.listdir(source + "/windings") if re.fullmatch(r"w[+-]\d+", w)), key=lambda w: int(w[1:]))
    before, report, seen = None, {}, np.zeros(2)
    for w in names:
        k = int(w[1:])
        grid, support, meta = tifxyz.load(f"{source}/windings/{w}")
        trust = tifffile.imread(f"{source}/windings/{w}/trust.tif") if os.path.exists(f"{source}/windings/{w}/trust.tif") else None
        i = slice(*np.searchsorted(number, (k, k + 1)))
        done = lay((grid + 0.5) * (scan / UM) - 0.5, k, (place[i], further[i], sure[i]), other, before, a.threads)
        if done is None:
            continue
        fine, on, before = done
        fine = (fine + 0.5) * (UM / scan) - 0.5
        there = np.isfinite(fine).all(-1)
        twice = lambda v: np.repeat(np.repeat(v, 2, 0), 2, 1)[: there.shape[0], : there.shape[1]]
        support = np.where(there, np.maximum(twice(support if support is not None else np.isfinite(grid[..., 0]) * 2), 1), 0).astype(np.uint8)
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
        seen += on.sum(), there.sum()
        if len(report) % 10 == 0:
            print(f"[{time.time() - t0:5.0f} s] {len(report)} of {len(names)} windings, {100 * seen[0] / seen[1]:.0f} % of them on a surface of {a.name}", flush=True)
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
