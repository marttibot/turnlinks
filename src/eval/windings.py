"""The closed windings of an unrolling, asked for the winding at any place of the scan.  Part of TurnLinks, MIT licence.

Between two surfaces the winding of a point is read off by its distances to both, along the normal of the sheet. Used by
benchmark_0332.py and along.py; turns_at, which asks only for the nearest surface, by by_patches.py and find_switches.py."""

import os
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import tl_witness
import vesdata

REACH, BESIDE, APART = 14.0, 3.0, 6.4  # voxels of 19.2 um: how far sheets are looked for, how far beside a point, from sheet to sheet
SLAB, FINE = 120.0, 3.4  # planes at a time; how close to each other a surface is sampled, voxels
CELL, AROUND = 8.0, 40.0
HIGH, SIDE = 63.36, 14.0  # um, voxels: how near a surface must be along its normal, and a sample of it beside the place (if there is a hole)


def beside(points):
    """Function that says which places lie near one of these points"""
    low = points.min(0) - 5 * CELL
    n = ((points.max(0) + 5 * CELL - low) / CELL).astype(int) + 2
    there = np.zeros(n, bool)
    there[tuple(((points - low) / CELL).astype(int).T)] = True
    there = ndi.binary_dilation(there, np.ones((3, 3, 3), bool), iterations=3)

    def ask(p):
        i = np.floor((np.nan_to_num(p, nan=-1e6) - low) / CELL).astype(np.int64)
        ok = ((i >= 0) & (i < n)).all(-1)
        i[~ok] = 0
        return ok & there[tuple(np.moveaxis(i, -1, 0))]

    return ask


def turns_at(w, points, high, found=None):
    """The turns from the first winding to the surface on which a place lies, counted along the sheet; NaN: no surface. And whether a second
    winding is within the distance, too. found: a dictionary; it gets the way from the surface to every place, outward ("far", voxels), and
    the nearest vertex of it ("cell": which of w.folders, row, column; -1: none)"""
    out, two, z = np.full(len(points), np.nan), np.zeros(len(points), bool), points[:, 0]
    if found is not None:
        found.update(far=np.full(len(points), np.nan), cell=np.full((len(points), 3), -1, np.int32))
    for low in np.arange(z.min(), z.max() + 1, SLAB):
        some = np.flatnonzero((z >= low) & (z < low + SLAB))
        w.close = beside(points[some]) if len(some) else None
        sheets = w.near(low - 8, low + SLAB + 8) if len(some) else None
        if sheets is None:
            continue
        at, normal, number, cell = sheets
        tree, begin = cKDTree(at), w.way(at.astype(float))
        many = min(int(np.ceil(24 * max(1.0, (FINE / w.fine) ** 2))), len(at))  # the finer the samples, the more of them, so that they reach as far
        for q in np.array_split(some, len(some) // 100000 + 1):
            d, k = tree.query(points[q], k=many, distance_upper_bound=np.hypot(SIDE, high) + 1.5)
            there, k, way = np.isfinite(d), np.where(np.isfinite(d), k, 0), w.way(points[q].astype(float))
            to = points[q][:, None] - at[k]
            up = (to * normal[k]).sum(2)
            h = np.abs(up)
            side = np.sqrt(np.maximum((to * to).sum(2) - h * h, 0))
            cost = np.where(there & (side < SIDE) & (h < high), h + 0.05 * side, np.inf)
            turns = number[k] + np.round(begin[k] - way[:, None]) + way[:, None]  # beside the seam the sheet may lie on its other side
            row, best = np.arange(len(q)), cost.argmin(1)
            out[q] = np.where(np.isfinite(cost[row, best]), turns[row, best], np.nan)
            two[q] = (np.isfinite(cost) & (np.abs(turns - turns[row, best][:, None]) > 0.5)).any(1)
            if found is not None:
                here = np.isfinite(cost[row, best])
                found["far"][q[here]], found["cell"][q[here]] = up[row, best][here], cell[k[row, best]][here]
    return out, two


def unit_of(about):
    """Size of a voxel of the run, in um"""
    return vesdata.voxel_um(about) * 2 ** vesdata.ct_level(about)


class Windings:
    """The surfaces of an unrolling, asked for the winding at any place"""

    def __init__(self, folder, about, planes=None):
        """about: what the run.json or the config of the scroll says. folder: one tifxyz folder per winding; @UM at its end gives the
        voxel size of the positions, where the files do not say it. planes: first and last plane of the run at which it will be asked;
        only what lies near them is kept, which saves memory"""
        folder, _, um = folder.partition("@")
        core = np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float)
        tl_witness.Unrolling.scan, tl_witness.Unrolling.other = vesdata.voxel_um(about), None
        self.u = u = tl_witness.Unrolling(folder, float(um) if um else None, unit_of(about), core, about["chirality"])
        self.sheets, self.height, self.folders, self.above, self.close = [], [], [], [], None
        for w, d in u.windings:
            x, ok = u.read(d)
            if not ok.any():
                continue
            some = np.where(ok[..., None], x, 0)
            # a winding may run past the place where the next one begins: there it lies on the sheet of the next one, and counts as that
            more = np.where(ok, np.round(u.turns(w, some, ok) - w * u.sign - self.way(some)), 0).astype(np.int8)
            x, above = np.where(ok[..., None], x, np.nan).astype(np.float32), 0
            if planes:
                r = np.flatnonzero((np.where(ok, x[..., 0], np.inf).min(1) <= planes[1] + AROUND) & (np.where(ok, x[..., 0], -np.inf).max(1) >= planes[0] - AROUND))
                if not len(r):
                    continue
                above = max(0, r[0] - 1)
                x, more = (v[above : r[-1] + 2].copy() for v in (x, more))
            self.sheets.append((w * u.sign, x, more))
            self.folders.append(d)
            self.above.append(above)  # rows of the file that are left out here
            self.height.append((np.nanmin(x[..., 0]), np.nanmax(x[..., 0])))
        apart = []
        for axis in (0, 1):  # of a scrap there may be single rows only
            d = [np.linalg.norm(np.diff(x, axis=axis), axis=-1) for _, x, _ in self.sheets[:: max(1, len(self.sheets) // 8)]]
            d = [np.median(v[np.isfinite(v)]) for v in d if np.isfinite(v).any()]
            apart += [float(np.median(d))] if d else []
        self.steps = max(1, int(np.ceil(max(apart) / FINE - 1e-3))) if apart else 1  # samples along a cell: none further than FINE from the next
        self.fine = max(apart) / self.steps if apart else FINE  # so far apart they are now

    def way(self, p):
        """Part of a turn since the cut at which this unrolling begins to count anew, growing outward along the sheet"""
        return np.mod(self.u.angle(p) - self.u.seam, 1)

    def near(self, low, high):
        """Samples of all surfaces between two planes: positions, normals away from the core, windings counted from the cut, and the
        nearest vertex (which of self.folders, row, column)"""
        out = []
        for m, ((w, x, more), (a, b)) in enumerate(zip(self.sheets, self.height)):
            if b < low or a > high:
                continue
            inside = np.nanmin(np.where(np.isfinite(x[..., 0]), x[..., 0], np.inf), 1) <= high
            inside &= np.nanmax(np.where(np.isfinite(x[..., 0]), x[..., 0], -np.inf), 1) >= low
            r = np.flatnonzero(inside)
            if len(r) < 2:
                continue
            rows = slice(max(0, r[0] - 1), r[-1] + 2)
            x = x[rows]
            c = x[:-1, :-1], x[:-1, 1:], x[1:, :-1], x[1:, 1:]
            i, j = np.nonzero(np.isfinite(sum(c)[..., 0]) & (c[0][..., 0] >= low - 8) & (c[0][..., 0] <= high + 8) & self.close(c[0]))
            p, q, s, t = (v[i, j].astype(float) for v in c)
            own, begin = w + more[rows][i, j].astype(float), self.way(p)
            cell = np.stack([np.full(len(i), m), self.above[m] + rows.start + i, j], 1).astype(np.int32)
            for e in (np.arange(self.steps) + 0.5) / self.steps:
                for f in (np.arange(self.steps) + 0.5) / self.steps:
                    across, down = (1 - e) * (q - p) + e * (t - s), (1 - f) * (s - p) + f * (t - q)
                    n = np.cross(across, down)
                    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
                    at = (1 - e) * ((1 - f) * p + f * q) + e * ((1 - f) * s + f * t)
                    out.append((at.astype(np.float32), n.astype(np.float32), (own + np.round(begin - self.way(at))).astype(np.float32), cell + np.array([0, e >= 0.5, f >= 0.5], np.int32)))
        if not out:
            return None
        at, n, w, cell = (np.concatenate(v) for v in zip(*out))
        if not len(at):  # there are surfaces between these planes, but none near a place that is asked for
            return None
        out = self.u.from_core(at)  # normals away from the core
        flip = n[:, 1] * out[:, 0] + n[:, 2] * out[:, 1] < 0
        # one mesh may be laid the other way round here and there; what counts is the side away from the core
        n[flip] *= -1
        return at, n, w, cell

    def ask(self, points, nearest=False):
        """For every point the winding, with its part between two surfaces, counted along the sheet without a cut; NaN without a
        surface on either side. And how far the point lies from the nearest surface, towards the core (voxels). nearest: also the
        winding of this surface, a whole number; with a surface on one side alone, or a gap in the count, it need not be the winding rounded"""
        turn, far, own = np.full(len(points), np.nan), np.full(len(points), np.nan), np.full(len(points), np.nan)
        self.close = beside(points)
        z = points[:, 0]
        for low in np.arange(np.floor(z.min() / SLAB) * SLAB, z.max() + 1, SLAB):
            some = np.flatnonzero((z >= low) & (z < low + SLAB))
            if not len(some):
                continue
            sheets = self.near(low - REACH, low + SLAB + REACH)
            if sheets is None:
                continue
            at, normal, number, _ = sheets
            tree = cKDTree(at)
            for begin in range(0, len(some), 4000):
                k = some[begin : begin + 4000]
                p = points[k]
                there = tree.query_ball_point(p, REACH, workers=1)
                n = np.array([len(v) for v in there])
                row, i = np.repeat(np.arange(len(k)), n), np.concatenate([np.asarray(v, int) for v in there]) if n.sum() else np.zeros(0, int)
                d = p[row] - at[i]
                h = (d * normal[i]).sum(-1)
                ok = (d**2).sum(-1) - h**2 < BESIDE**2
                row, i, h, d = row[ok], i[ok], h[ok], d[ok]
                w = number[i] + np.round(self.way(at[i].astype(float)) - self.way(p[row]))  # beside the cut the sheet may lie on its other side
                order = np.lexsort((w, row))
                row, i, h, w = row[order], i[order], h[order], w[order]
                first = np.flatnonzero(np.r_[True, (np.diff(row) != 0) | (np.diff(w) != 0)]) if len(row) else np.zeros(0, int)
                if not len(first):
                    continue
                last = np.r_[first[1:], len(row)]
                height = np.array([np.median(h[a:b]) for a, b in zip(first, last)])
                r, v, s = row[first], w[first], i[first]
                c = self.u.from_core(p[r])
                c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9)
                slant = np.maximum(np.abs((normal[s][:, 1:] * c).sum(1)), 0.2)
                begins = np.flatnonzero(np.r_[True, np.diff(r) != 0])
                for a, b in zip(begins, np.r_[begins[1:], len(r)]):
                    hh, vv, m = height[a:b], v[a:b], k[r[a]]
                    j = np.argmin(np.abs(hh))
                    if (hh >= 0).any() and (hh < 0).any():
                        i0, i1 = np.argmin(np.where(hh >= 0, hh, np.inf)), np.argmax(np.where(hh < 0, hh, -np.inf))
                        turn[m] = vv[i0] + hh[i0] / (hh[i0] - hh[i1]) * (vv[i1] - vv[i0]) if vv[i1] > vv[i0] else vv[j]
                        j = i0 if hh[i0] < -hh[i1] else i1
                    elif abs(hh[j]) < APART:
                        turn[m] = vv[j] + hh[j] / APART
                    else:
                        continue
                    far[m], own[m] = abs(hh[j]) / slant[a + j], vv[j]
        return (turn, far, own) if nearest else (turn, far)
