#!/usr/bin/env python3
"""Lays finished surfaces flat without stretching them, so that lines of writing become straight.
Part of TurnLinks, MIT licence.

usage: flatten.py SURFACES OUT [--turns 10:20] [--strips] [--rounds 10]

SURFACES  the surfaces of a run (its windings/ folder, with --strips its strips/ folder), or any folder with
          windings/NAME/{x,y,z}.tif, meta.json and, if there are such, support.tif and trust.tif
OUT       gets the same folder with the same surfaces: tifxyz with the same step, resampled on flat paper

The surfaces stage keeps one scan plane per row. That is good for comparing and joining, but where a roll was squeezed
its sheets are bent up and down, and a straight line on the sheet then runs through many planes. Papyrus hardly
stretches. So the flat position of every vertex is moved until all distances on the grid are as in the scan ("as rigid
as possible", Sorkine and Alexa 2007, Liu et al. 2008): every triangle turns freely, and one linear system joins them,
again and again. Holes hold their edges together with a weak force only.

Where the numbering cut jumps from one plane to the next, all columns begin anew, and a slit goes across the winding. It is
in the files, not in the papyrus. So every column is first carried on to the place beside it in the next row (carry_on),
and the slit closes. Prints how much lengths were wrong before and after.
"""

import argparse
import glob
import json
import os
import sys

import numba
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

HOLE = 0.02  # weight of a triangle without surface, against 1 on a detected sheet
GUESS = 0.1  # weight of a triangle that only follows its neighbours (support 1)
SMALL = 60000  # vertices: larger grids are solved step by step
WALL = 3  # grid steps: a longer side of a cell would go from one place of the sheet to another
ROWS = 4  # a slit is at most so many rows high
FINE, STEPS = 3, np.array([1, 2, 3, 4, 5, 6, 9])  # across a slit the next column lies so many thirds of a column further on
REACH, AWAY = 160, 0.9  # columns: how far aside a column may go on; the price of a column that finds nothing beside it


def triangles(rows, cols):
    """Vertex numbers of two triangles per grid cell."""
    i = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)
    a, b, c, d = (v.ravel() for v in (i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]))
    return np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, c], 1)])


@numba.njit
def flat_shapes(points, tri, start, real, trust):
    """Every triangle laid flat with its true edge lengths (3 corners x 2), and the weights of its edges 12, 20, 01: half
    the cotangent of the opposite angle, not below a small value, times `trust`. Triangles in holes keep their start shape."""
    shape, weight = np.zeros((len(tri), 3, 2), np.float32), np.zeros((len(tri), 3), np.float32)
    for t in range(len(tri)):
        i, j, k = tri[t]
        ux, uy, vx, vy = start[j, 0] - start[i, 0], start[j, 1] - start[i, 1], start[k, 0] - start[i, 0], start[k, 1] - start[i, 1]
        if real[t]:
            e, f = points[j] - points[i], points[k] - points[i]
            x = np.sqrt((e * e).sum())
            along = (e * f).sum() / max(x, 1e-9)
            up = np.sqrt(max((f * f).sum() - along * along, 0.0))
            if ux * vy - vx * uy < 0:  # same orientation as on the start grid
                up = -up
            ux, uy, vx, vy = x, 0.0, along, up
        corners = np.array([[0.0, 0.0], [ux, uy], [vx, vy]])
        shape[t] = corners
        for n in range(3):
            a, b = corners[(n + 1) % 3] - corners[n], corners[(n + 2) % 3] - corners[n]
            area = abs(a[0] * b[1] - a[1] * b[0])
            weight[t, n] = min(max(0.5 * (a * b).sum() / max(area, 1e-6), 0.02), 20.0) * trust[t]
    return shape, weight


@numba.njit(fastmath=True)
def pull(tri, shape, weight, flat, right):
    """Best rotation of every triangle for the present positions, and the right side of the linear system."""
    right[:] = 0
    for t in range(len(tri)):
        c = s = 0.0
        for k in range(3):
            i, j = tri[t, (k + 1) % 3], tri[t, (k + 2) % 3]
            x0, y0 = shape[t, (k + 1) % 3, 0] - shape[t, (k + 2) % 3, 0], shape[t, (k + 1) % 3, 1] - shape[t, (k + 2) % 3, 1]
            x1, y1 = flat[i, 0] - flat[j, 0], flat[i, 1] - flat[j, 1]
            c += weight[t, k] * (x0 * x1 + y0 * y1)
            s += weight[t, k] * (x0 * y1 - y0 * x1)
        n = np.sqrt(c * c + s * s) + 1e-12
        c, s = c / n, s / n
        for k in range(3):
            i, j = tri[t, (k + 1) % 3], tri[t, (k + 2) % 3]
            x0, y0 = shape[t, (k + 1) % 3, 0] - shape[t, (k + 2) % 3, 0], shape[t, (k + 1) % 3, 1] - shape[t, (k + 2) % 3, 1]
            dx, dy = weight[t, k] * (c * x0 - s * y0), weight[t, k] * (s * x0 + c * y0)
            right[i, 0] += dx
            right[i, 1] += dy
            right[j, 0] -= dx
            right[j, 1] -= dy


@numba.njit
def edges(tri, weight, cols, n):
    """The linear system of a grid: its diagonal, and the weights of the edges from every vertex to the right, down, and
    down and right. The grid has no other edges, so this needs far less memory than a general sparse matrix."""
    out = np.full((4, n), 0.0)
    out[0] = 1e-6  # holds the whole piece in its place
    for t in range(len(tri)):
        for k in range(3):
            i, j = tri[t, (k + 1) % 3], tri[t, (k + 2) % 3]
            low, apart = min(i, j), abs(i - j)
            out[1 if apart == 1 else 2 if apart == cols else 3, low] += weight[t, k]
            out[0, i] += weight[t, k]
            out[0, j] += weight[t, k]
    return out


@numba.njit(fastmath=True)
def solve_grid(system, cols, wanted, x, steps, error):
    """Conjugate gradients with the diagonal as preconditioner; x holds the first guess and gets the solution."""
    n, one = len(x), (1, cols, cols + 1)

    def times(v, out):
        out[:] = system[0] * v
        for k in range(3):
            w, d = system[k + 1], one[k]
            for i in range(n - d):
                out[i] -= w[i] * v[i + d]
                out[i + d] -= w[i] * v[i]

    q = np.empty(n)
    times(x, q)
    r = wanted - q
    p = r / system[0]
    rho, goal = (r * p).sum(), error * np.sqrt((wanted * wanted).sum())
    for _ in range(steps):
        if np.sqrt((r * r).sum()) <= goal:
            break
        times(p, q)
        a = rho / (p * q).sum()
        x += a * p
        r -= a * q
        old, rho = rho, 0.0
        for i in range(n):
            rho += r[i] * r[i] / system[0, i]
        b = rho / old
        for i in range(n):
            p[i] = r[i] / system[0, i] + b * p[i]


@numba.njit
def length_errors(points, flat, tri, real):
    """Relative error of the length of every edge of the real triangles."""
    out, m = np.empty(3 * real.sum(), np.float32), 0
    for t in range(len(tri)):
        if real[t]:
            for k in range(3):
                i, j = tri[t, k], tri[t, (k + 1) % 3]
                true = np.sqrt(((points[i] - points[j]) ** 2).sum())
                out[m] = abs(np.sqrt(((flat[i] - flat[j]) ** 2).sum()) / max(true, 1e-9) - 1)
                m += 1
    return out


def stretch(points, flat, tri, real):
    """Relative error of the edge lengths of the real triangles: median and 95th percentile of its size."""
    return np.percentile(length_errors(points, flat, tri, real), [50, 95]) if real.any() else np.zeros(2)


def finer(coarse, rows, cols):
    """Positions on a grid of every second vertex -> on the whole grid."""
    y, x = np.meshgrid(np.arange(rows) / 2, np.arange(cols) / 2, indexing="ij")
    j, i = (np.minimum(v.astype(int), n - 2) for v, n in ((y, coarse.shape[0]), (x, coarse.shape[1])))
    p, q = (y - j)[..., None], (x - i)[..., None]
    low = coarse[j, i] * (1 - q) + coarse[j, i + 1] * q
    return 2 * (low * (1 - p) + (coarse[j + 1, i] * (1 - q) + coarse[j + 1, i + 1] * q) * p)


def relax(grid, there, sure, step, rounds, cut=None):
    """Flat positions (column, row) of every vertex in units of the grid step. A grid of every second vertex is laid flat
    first, and so on: this brings bends of the whole piece out quickly. sure: vertices on a detected sheet; the lengths
    between them count more. cut: the vertices below which the surface does not go on, though there is one"""
    rows, cols = there.shape
    start = np.stack(np.meshgrid(np.arange(cols), np.arange(rows)), -1).reshape(-1, 2).astype(float)
    flat, coarsest = start.copy(), min(rows, cols) < 24
    if not coarsest:
        cut2 = None if cut is None else (cut | np.r_[cut[1:], cut[-1:]])[::2, ::2]
        flat = finer(relax(grid[::2, ::2], there[::2, ::2], sure[::2, ::2], 2 * step, rounds, cut2)[0], rows, cols).reshape(-1, 2)
    points = np.where(there[..., None], grid, 0).reshape(-1, 3) / step
    tri = triangles(rows, cols)
    real = there.ravel()[tri].all(1)
    if cut is not None:  # the corners of a triangle: one on the left above, two of the others in the same cell
        real &= ~(cut.ravel()[tri[:, 0]] | cut.ravel()[tri[:, 0] + 1])
    trust = np.where(sure.ravel()[tri].all(1), 1.0, np.where(real, GUESS, HOLE)).astype(np.float32)
    shape, weight = flat_shapes(points, tri, start, real, trust)
    n = rows * cols
    system, right, small = edges(tri, weight, cols, n), np.zeros((n, 2)), n <= SMALL
    if small:
        apart = (1, cols, cols + 1)
        bands = [system[0], *(-w[: n - d] for w, d in zip(system[1:], apart))]
        matrix = sparse.diags([*bands, *bands[1:]], [0, *apart, *(-d for d in apart)]).tocsc()
        solve = splu(matrix, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)).solve
    for _ in range(20 * rounds if coarsest else rounds):
        pull(tri, shape, weight, flat, right)
        for k in (0, 1):
            wanted = right[:, k] + 1e-6 * start[:, k]
            if small:
                flat[:, k] = solve(wanted)
            else:  # a few steps from the last positions are enough, and need little memory
                x = flat[:, k].copy()
                solve_grid(system, cols, wanted, x, 40, 1e-6)
                flat[:, k] = x
    return flat.reshape(rows, cols, 2), start, points, tri, real, trust == 1


def lay_flat(grid, there, sure, step, rounds, cut=None):
    """Flat positions (column, row) in units of the grid step, triangles, which of them are surface, which of them lie on a
    detected sheet, and the errors of the lengths there before and after."""
    flat, start, points, tri, real, firm = relax(grid, there, sure, step, rounds, cut)
    flat = flat.reshape(-1, 2)
    # turn the whole piece back so that its rows run on average as before
    a, b = flat[there.ravel()], start[there.ravel()]
    a0, b0 = a.mean(0), b.mean(0)
    h = (a - a0).T @ (b - b0)
    c, s = h[0, 0] + h[1, 1], h[0, 1] - h[1, 0]
    c, s = np.array([c, s]) / np.hypot(c, s) if np.hypot(c, s) > 1e-9 else (1.0, 0.0)
    flat = (flat - a0) @ np.array([[c, s], [-s, c]]) + b0
    return flat, tri, real, firm, stretch(points, start, tri, firm), stretch(points, flat, tri, firm)


@numba.njit(fastmath=True)
def raster(flat, tri, real, values, out):
    """Values of the vertices on a regular grid of flat paper; NaN where there is no surface. The last value is a code (support): it is
    taken from the nearest vertex, the others are interpolated. Triangles that have been turned over, in a fold, lie below the others"""
    n = len(tri)
    for both in range(2 * n):
        t = both % n
        if not real[t]:
            continue
        a, b, c = flat[tri[t, 0]], flat[tri[t, 1]], flat[tri[t, 2]]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or (det > 0) != (both >= n):
            continue
        for y in range(max(0, int(np.ceil(min(a[1], b[1], c[1])))), min(out.shape[0] - 1, int(max(a[1], b[1], c[1]))) + 1):
            for x in range(max(0, int(np.ceil(min(a[0], b[0], c[0])))), min(out.shape[1] - 1, int(max(a[0], b[0], c[0]))) + 1):
                p = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
                q = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
                if p >= -1e-9 and q >= -1e-9 and p + q <= 1 + 1e-9:
                    for k in range(values.shape[1] - 1):
                        v = values[:, k]
                        out[y, x, k] = v[tri[t, 0]] * (1 - p - q) + v[tri[t, 1]] * p + v[tri[t, 2]] * q
                    out[y, x, -1] = values[tri[t, 0 if 1 - p - q >= max(p, q) else 1 if p >= q else 2], -1]


def walls(grid, step):
    """Vertices beside which the surface jumps: beside a fold two places of the sheet can come to lie side by side on the paper. There shall be a slit, not a wall"""
    out = np.zeros(grid.shape[:2], bool)
    for axis in (0, 1):
        far = np.linalg.norm(np.diff(grid, axis=axis), axis=-1) > WALL * step  # never where one of the two is missing
        ends = ((0, 1), (0, 0)), ((1, 0), (0, 0))
        out |= np.pad(far, ends[0] if axis == 0 else ends[0][::-1]) | np.pad(far, ends[1] if axis == 0 else ends[1][::-1])
    return out


def turn_coordinate(grid, there, meta):
    """For every vertex the number of its sheet plus the part of a turn since the cut: along a strip it changes evenly from
    one end to the other. NaN where there is no surface."""
    core = np.array(sorted(meta["numbering"]["core_end"]), float)
    x, y, z = np.moveaxis(grid, -1, 0)
    part = np.arctan2(y - np.interp(z, core[:, 0], core[:, 2]), x - np.interp(z, core[:, 0], core[:, 1])) / (2 * np.pi)
    part = (part - meta["numbering"]["cut_deg"] / 360) % 1
    part = np.where(there, 1 - part if meta["numbering"]["chirality"] < 0 else part, np.nan)
    turn, step = np.full(part.shape, np.nan), np.diff(part, axis=1)
    step = (step - np.round(step))[np.isfinite(step)]
    # Holes can be wider than half a turn. So what is unwrapped is the difference from an even advance along the strip
    even = (np.median(step) if len(step) else 0) * np.arange(part.shape[1])
    for r in range(len(part)):  # without jumps along every row
        c = np.flatnonzero(there[r])
        if len(c):
            turn[r, c] = np.unwrap(part[r, c] - even[c], period=1)
    rows, cols, seen = there.any(1), np.arange(part.shape[1]), there.any(0)
    turn[rows] -= np.round(np.nanmedian(turn[rows], 1, keepdims=True) - np.nanmedian(turn[there.sum(1).argmax()]))  # the same whole number in all rows
    line = np.interp(cols, cols[seen], np.nanmedian(turn[:, seen], 0)) + even
    turn = part + np.round(line - part)
    low, high = min(meta["component_winding_ids"]), max(meta["component_winding_ids"]) + 1
    return turn + np.round((low + high - np.nanpercentile(turn, [0.5, 99.5]).sum()) / 2)


def crossing(turn, z, there, at):
    """Where a strip crosses the cut at the turn coordinate `at`: scan plane, row and column, for every row that does, in the
    order of the planes."""
    out = []
    for r in np.flatnonzero(there.any(1)):
        c = np.flatnonzero(there[r])
        d = turn[r, c] - at
        k = np.flatnonzero(((d[1:] >= 0) != (d[:-1] >= 0)) & (np.diff(c) <= 8) & (abs(d[1:] - d[:-1]) < 0.1))
        if len(k):
            i, j, w = c[k[0]], c[k[0] + 1], d[k[0]] / (d[k[0]] - d[k[0] + 1])
        else:
            i = j = c[abs(d).argmin()]
            w = 0
            if abs(d).min() > 0.004:  # the surface ends before the cut
                continue
        out.append((z[r, i] * (1 - w) + z[r, j] * w, r, i * (1 - w) + j * w))
    return np.array(sorted(out), float).reshape(-1, 3)


def courses(flat, turn, z, per_turn=48, levels=40):
    """In which direction the sheet runs on the flat paper: from a place to the one at the same height and the same angle, one
    turn further. Returns the position along the strip and the direction (radians) of many such steps."""
    low, (z0, z1) = np.floor(turn.min() * per_turn), np.percentile(z, [0.5, 99.5])
    t, k = turn * per_turn - low, (z - z0) / max(z1 - z0, 1e-6) * levels
    i, j = np.round(t).astype(int), np.round(k).astype(int)
    use = (abs(t - i) < 0.35) & (abs(k - j) < 0.35) & (j >= 0) & (j <= levels)
    n, cell = i.max() + 1, (j * (i.max() + 1) + i)[use]
    count = np.bincount(cell, minlength=(levels + 1) * n)
    mean = np.stack([np.bincount(cell, flat[use, c], (levels + 1) * n) for c in (0, 1)], -1) / np.maximum(count, 1)[:, None]
    mean[count < 3] = np.nan
    mean = mean.reshape(levels + 1, n, 2)
    step, middle = mean[:, per_turn:] - mean[:, :-per_turn], (mean[:, per_turn:] + mean[:, :-per_turn]) / 2
    good = np.isfinite(step[..., 0])
    step, middle = step[good], middle[good]
    if len(step) and np.median(step[:, 0]) < 0:
        step = -step
    return middle[:, 0], np.arctan2(step[:, 1], step[:, 0])


def straighten(flat, turn, z):
    """Bends a strip of several turns straight. The sheet was straight when it was written on, but where a roll shrank more at
    one height than at another its strips come out as arcs. The middle line of the strip (a curve of the second degree in
    its direction) becomes a straight line; distances from it are kept. Returns the new positions, and the directions of
    the middle line at both ends in degrees."""
    x, angle = courses(flat, turn, z)
    first, last = flat[:, 0].min(), flat[:, 0].max()
    middle, half = (first + last) / 2, (last - first) / 2
    if len(x) < 30 or last - first < np.ptp(flat[:, 1]):  # a strip that is higher than long shows no arc
        return flat, (0.0, 0.0)
    span = np.ptp(x) / (2 * half)
    curve = np.polyfit((x - middle) / half, angle, 2 if span > 0.45 else 1 if span > 0.15 else 0)
    for _ in range(20):  # sum of absolute errors
        error = abs(angle - np.polyval(curve, (x - middle) / half))
        curve = np.polyfit((x - middle) / half, angle, len(curve) - 1, w=1 / np.sqrt(np.maximum(error, np.median(error) + 1e-6)))
    s = np.arange(-1.4 * half, 1.4 * half, 0.5)
    low, high = np.percentile(angle, [2, 98])  # seen up to half a turn from the ends, so not much more is allowed there
    more = 0.5 * (high - low) + 0.03
    way = np.clip(np.polyval(curve, np.clip(s / half, -1.1, 1.1)), low - more, high + more)
    line = np.stack([np.cumsum(np.cos(way)), np.cumsum(np.sin(way))], -1) * 0.5
    near = abs(flat[:, 0] - middle) < 0.25 * half
    centre = np.array([middle, np.median(flat[near if near.any() else slice(None), 1])])
    line += centre - line[abs(s).argmin()]
    along = np.interp(flat[:, 0], line[:, 0], s)
    for _ in range(30):  # the point of the middle line that every vertex stands on
        foot = flat - np.stack([np.interp(along, s, line[:, c]) for c in (0, 1)], -1)
        here = np.interp(along, s, way)
        move = foot[:, 0] * np.cos(here) + foot[:, 1] * np.sin(here)
        along += np.clip(move, -50, 50)
        if abs(move).max() < 0.01:
            break
    across = foot[:, 1] * np.cos(here) - foot[:, 0] * np.sin(here)
    return np.stack([along + middle, across + centre[1]], -1), tuple(np.degrees(np.interp([-half, half], s, way)))


def slits(grid, there, step):
    """Pairs of rows, the last one above and the first one below, between which all columns begin anew"""
    full = there.sum(1).astype(float)
    usual = np.array([np.median(full[max(0, r - 6) : r + 7]) for r in range(len(full))])
    rows, out = np.flatnonzero((full >= 0.5 * usual) & (full > 20)), []
    for a, b in zip(rows[:-1], rows[1:]):
        both = there[a] & there[b]
        if b - a <= ROWS and (both.sum() < 20 or np.median(np.linalg.norm(grid[b, both] - grid[a, both], axis=1)) > 2.5 * step * (b - a)):
            out.append((a, b))
    return out


@numba.njit
def chain(cost, price):
    """For every column the place in the other row, so that all together cost least: cost[column, place], and price for every one of STEPS"""
    columns, places = cost.shape
    best, back = cost[0].copy(), np.zeros((columns, places), np.int8)
    for c in range(1, columns):
        new = np.full(places, 1e18)
        for s in range(places):
            for k in range(len(STEPS)):
                q = s - STEPS[k]
                if q >= 0 and best[q] + price[k] < new[s]:
                    new[s], back[c, s] = best[q] + price[k], k
            new[s] += cost[c, s]
        best = new
    out = np.zeros(columns, np.int64)
    s = int(np.argmin(best))
    for c in range(columns - 1, -1, -1):
        out[c] = s
        if c:
            s -= STEPS[back[c, s]]
    return out


def between(place, there):
    """Positions between columns -> the column to the left, the part of the way to the next one, and whether there is a surface (one row or more).
    Never between a vertex and one that is missing"""
    k = np.clip(np.floor(place).astype(int), 0, there.shape[-1] - 2)
    t = place - k
    t = np.where(t < 0.01, np.minimum(t, 0), np.where(t > 0.99, np.maximum(t, 1), t))
    inside, left, right = (place >= -0.01) & (place <= there.shape[-1] - 0.99), there[..., k], there[..., k + 1]
    return k, np.clip(t, 0, 1), inside & (left | (t >= 1)) & (right | (t <= 0))


def turned(row, there, plane, numbering):
    """For every column with a surface the part of the turn since the cut, without a jump from 1 to 0, however wide the holes are"""
    core, c = np.array(sorted(numbering["core_end"]), float), np.flatnonzero(there)
    part = np.arctan2(row[c, 1] - np.interp(plane, core[:, 0], core[:, 2]), row[c, 0] - np.interp(plane, core[:, 0], core[:, 1])) / (2 * np.pi)
    part = ((-1 if numbering["chirality"] < 0 else 1) * (part - numbering["cut_deg"] / 360)) % 1
    step = np.diff(part)[np.diff(c) == 1]
    even = np.median(step - np.round(step)) * c if len(step) else 0.0 * c  # an even advance along the row
    line = even + np.angle(np.exp(2j * np.pi * (part - even)).mean()) / (2 * np.pi)
    line -= np.floor(np.median(line))
    return c, part - np.round(part - line)


def expected(above, there, below, there2, plane, plane2, numbering):
    """For every column of one row the one of the next row that lies in the same direction from the core. It is where to go on if there is nothing
    beside it: where a sheet is torn, the piece below may begin somewhere else. Without a numbering in meta.json: the same column"""
    cols = np.arange(len(above), dtype=float)
    if not numbering or min(there.sum(), there2.sum()) < 5:
        return cols
    (c, turn), (c2, turn2) = turned(above, there, plane, numbering), turned(below, there2, plane2, numbering)
    slope, middle = np.polyfit(c2, turn2, 1)
    if abs(slope) < 0.2 / len(cols):  # a scrap, or no row of a winding
        return cols
    order = np.argsort(turn2, kind="stable")
    first, last = turn2[order[0]], turn2[order[-1]]
    know = np.interp(turn, turn2[order], c2[order].astype(float))
    know += np.minimum(turn - first, 0) / slope + np.maximum(turn - last, 0) / slope
    return np.interp(cols, c, know) + np.minimum(cols - c[0], 0) + np.maximum(cols - c[-1], 0)


def beside(above, there, below, there2, far, usual):
    """For every column of one row the place beside it in the next one, in columns. far: what counts as near, in the unit of the points.
    usual: where to go on if there is nothing"""
    cols = len(above)
    at = np.arange(np.floor(min(0, usual.min()) - REACH) * FINE, np.ceil(max(cols, usual.max()) + REACH) * FINE) / FINE
    k, t, ok = between(at, there2)
    line = below[k] * (1 - t[:, None]) + below[k + 1] * t[:, None]
    way, way2 = np.zeros((cols, 3)), np.zeros((cols, 3))  # in which direction the two rows run
    way[1:-1] = np.where((there[2:] & there[:-2])[:, None], above[2:] - above[:-2], 0)
    way2[1:-1] = np.where((there2[2:] & there2[:-2])[:, None], below[2:] - below[:-2], 0)
    way2 = way2[np.clip(np.round(at).astype(int), 0, cols - 1)]
    cost = AWAY + 0.5 * np.minimum(np.abs(at - usual[:, None]) / 50, 1)
    for c in np.flatnonzero(there):
        near = np.minimum(np.linalg.norm(line - above[c], axis=1) / far, 1.5) + 0.5 * (way2 @ way[c] < 0)
        cost[c] = np.where(ok, np.minimum(near, cost[c]), cost[c])
    return at[chain(cost, 0.5 * np.abs(STEPS / FINE - 1))]


def carry_on(grid, there, layers, step, numbering=None):
    """The same winding with columns that run on across its slits, or None if it has none: positions, where there is a surface, the layers
    (rows x columns x n, the last one the support), for every old vertex its column there, and the vertices below which a slit stays open.
    Beside a fold a column may skip others or stand still for a while"""
    broken, (rows, cols) = slits(grid, there, step), there.shape
    if not broken:
        return None
    blocks = list(zip([0, *(b for _, b in broken)], [*(a + 1 for a, _ in broken), rows]))
    first, more = int(np.argmax([there[a:b].sum() for a, b in blocks])), (len(blocks) + 1) * (cols + REACH)
    wide = np.arange(-more, cols + more, dtype=float)
    place = {first: wide}  # of every new column its place in the old columns of a block
    for way in (1, -1):
        for i in range(first + way, len(blocks) if way > 0 else -1, way):
            a, b = broken[i - 1] if way > 0 else broken[i][::-1]
            usual = expected(grid[a], there[a], grid[b], there[b], *(np.median(grid[r, there[r], 2]) for r in (a, b)), numbering)
            to, c = beside(grid[a], there[a], grid[b], there[b], 2 * step * abs(b - a), usual), place[i - way]
            place[i] = np.interp(c, np.arange(cols), to) + np.minimum(c, 0) + np.maximum(c - cols + 1, 0)
    seen = np.zeros(len(wide), bool)  # there is something in it
    for i, (a, b) in enumerate(blocks):
        c = np.round(place[i]).astype(int)
        inside = (c >= 0) & (c < cols)
        seen[inside] |= there[a:b].any(0)[c[inside]]
    use = slice(np.flatnonzero(seen)[0], np.flatnonzero(seen)[-1] + 1)
    n = use.stop - use.start
    new, there2, layers2, column = np.zeros((rows, n, 3)), np.zeros((rows, n), bool), np.zeros((rows, n, layers.shape[2]), layers.dtype), np.zeros((rows, cols))
    for i, (a, b) in enumerate(blocks):
        c = place[i][use]
        k, t, ok = between(c, there[a:b])
        new[a:b] = np.where(ok[..., None], grid[a:b][:, k] * (1 - t)[:, None] + grid[a:b][:, k + 1] * t[:, None], 0)
        there2[a:b], layers2[a:b] = ok, np.where(ok[..., None], layers[a:b][:, np.where(t < 0.5, k, k + 1)], 0)
        column[a:b] = np.interp(np.arange(cols), c, np.arange(n))
    cut = np.zeros((rows, n), bool)
    for a, b in broken:
        both = there2[a] & there2[b] & (np.linalg.norm(new[b] - new[a], axis=1) < 1.8 * step * (b - a))
        cut[a:b] = ~both
        for r in range(a + 1, b):
            t = (r - a) / (b - a)
            new[r], there2[r] = np.where(both[:, None], new[a] * (1 - t) + new[b] * t, 0), both
            layers2[r] = np.where(both[:, None], np.minimum(layers2[a], layers2[b]), 0)
            layers2[r, both, -1] = 1  # no sheet was detected in between
            column[r] = column[a]
    return new, there2, layers2, column, cut


def lay_whole(grid, there, sure, layers, step, rounds, numbering=None):
    """lay_flat, with the slits closed. Further answers what has to be drawn below the winding, so that nothing shows through where the
    slits were (flat positions, triangles, which of them are surface, positions in the scan, layers), and how many slits there were"""
    whole = carry_on(grid, there, layers, step, numbering)
    if whole is None:
        return *lay_flat(grid, there, sure, step, rounds), [], 0
    grid2, there2, layers2, column, cut = whole
    flat2, tri2, real2, *_ = lay_flat(grid2, there2, there2 & (layers2[..., -1] > 1), step, rounds, cut)
    # every old vertex: none is lost where columns were skipped
    k, rows, two = np.minimum(column.astype(int), there2.shape[1] - 2), np.arange(len(there))[:, None], flat2.reshape(*there2.shape, 2)
    t = (column - k)[..., None]
    flat, tri = (two[rows, k] * (1 - t) + two[rows, k + 1] * t).reshape(-1, 2), triangles(*there.shape)
    real, row, broken = there.ravel()[tri].all(1), tri // there.shape[1], slits(grid, there, step)
    for a, b in broken:
        real &= (row.max(1) <= a) | (row.min(1) >= b)
    firm = real & sure.ravel()[tri].all(1)
    points, start = np.where(there[..., None], grid, 0).reshape(-1, 3) / step, np.stack(np.indices(there.shape)[::-1], -1).reshape(-1, 2).astype(float)
    return flat, tri, real, firm, stretch(points, start, tri, firm), stretch(points, flat, tri, firm), [(flat2, tri2, real2, grid2, layers2)], len(broken)


def describe(meta, x, y, z, support, trust):
    """What meta.json says of the surface, for the new one: where it lies, its areas, and an identity of its own"""
    import uuid

    import tifxyz

    there, um = support > 0, meta.get("voxel_size_um")
    cell = tifxyz.areas(x, y, z, there)
    meta.update(bbox=[[float(f(v[there])) for v in (x, y, z)] for f in (np.min, np.max)], area_vx2=float(cell.sum()))
    if meta.get("uuid"):
        meta["uuid"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"turnlinks flat {meta['uuid']} {cell.sum():.0f}"))
    if um:
        own = tifxyz.of_vertices(cell) * (um * 1e-4) ** 2
        meta["area_cm2"] = float(cell.sum()) * (um * 1e-4) ** 2
        if "area_cm2_by_support" in meta:
            meta["area_cm2_by_support"] = {k: round(float(own[support == v].sum()), 4) for k, v in (("field_only", 1), ("other_number", 3), ("detected", 2)) if k in meta["area_cm2_by_support"]}
        if trust is not None and "area_cm2_by_trust" in meta:
            meta["area_cm2_by_trust"] = tifxyz.by_trust(own, trust)
    if "layout" in meta:
        meta["layout"] = dict(meta["layout"], rows="up the flat paper, the plane of the scan is in z.tif")


def main():
    import tifffile

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surfaces")
    ap.add_argument("out")
    ap.add_argument("--turns", help="first:last+1")
    ap.add_argument("--strips", action="store_true", help="the joined turns in strips/ instead of single ones")
    ap.add_argument("--rounds", type=int, default=10)
    a = ap.parse_args()
    folders = sorted(glob.glob(f"{a.surfaces}/{'strips' if a.strips else 'windings'}/*/meta.json"))
    folders = [os.path.dirname(f) for f in folders]
    if a.turns:
        first, last = map(int, a.turns.split(":"))
        folders = [f for f in folders if first <= int(os.path.basename(f)[1:5]) < last]
    if not folders:
        sys.exit("no surfaces in " + a.surfaces)
    for f in folders:
        name = os.path.basename(f)
        done = f"{a.out}/{'strips' if a.strips else 'windings'}/{name}/meta.json"  # written last
        if os.path.exists(done) and os.path.getmtime(done) > os.path.getmtime(f + "/meta.json"):
            print(f"{name}: is there already", flush=True)
            continue
        with open(f + "/meta.json") as g:
            meta = json.load(g)
        step = 1 / meta["scale"][0]
        grid = np.stack([tifffile.imread(f"{f}/{c}.tif").astype(np.float64) for c in "xyz"], -1)
        there = grid[..., 2] > 0
        support = np.where(there, 2, 0).astype(np.uint8)
        if os.path.exists(f + "/support.tif"):
            support = tifffile.imread(f + "/support.tif")
            there &= support > 0
        trust = tifffile.imread(f + "/trust.tif") if os.path.exists(f + "/trust.tif") else None
        if there.sum() < 50 or min(there.shape) < 3:
            print(f"{name}: too small, left out", flush=True)
            continue
        sure = there & (support > 1)
        sure = sure if sure.sum() > 50 else there
        layers = np.stack([*([] if trust is None else [trust]), support], -1).astype(np.float32)
        flat, tri, real, firm, before, after, under, closed = lay_whole(grid, there, sure, layers, step, a.rounds, meta.get("numbering"))
        if not real.any():
            print(f"{name}: too small, left out", flush=True)
            continue
        bent = (0.0, 0.0)
        if len(meta.get("component_winding_ids", [])) > 1 and "numbering" in meta:
            use = there.ravel()
            flat[use], bent = straighten(flat[use], turn_coordinate(grid, there, meta)[there], grid[..., 2][there])
            after = stretch(np.where(there[..., None], grid, 0).reshape(-1, 3) / step, flat, tri, firm)
            under = []  # it would have to be bent, too
        used = np.concatenate([q[np.unique(w[ok])] for q, w, ok, *_ in ((flat, tri, real), *under)])
        lo = np.floor(used.min(0)).astype(int) - 1
        size = np.ceil(used.max(0)).astype(int) + 2 - lo
        out = np.full((size[1], size[0], 3 + layers.shape[2]), np.nan, np.float32)
        for q, w, ok, x, more in (*under, (flat, tri, real, grid, layers)):
            raster(q - lo, w, ok, np.concatenate([x.reshape(-1, 3), more.reshape(-1, layers.shape[2])], 1).astype(np.float32), out)
        good = np.isfinite(out[..., 0]) & ~walls(out[..., :3], step)
        folder = f"{a.out}/{'strips' if a.strips else 'windings'}/{name}"
        os.makedirs(folder, exist_ok=True)
        new = [np.where(good, np.round(np.nan_to_num(out[..., k]) * 8) / 8, -1).astype(np.float32) for k in range(3)]
        new += [np.where(good, np.round(np.nan_to_num(out[..., k])), 0).astype(np.uint8) for k in ((-1, 3) if trust is not None else (-1,))]
        for c, data in zip(("x", "y", "z", "support", "trust"), new):
            tifffile.imwrite(f"{folder}/{c}.tif", data, compression="zlib", predictor=3 if c in "xyz" else None)
        for k in ("winding_column_ranges", "seams"):  # columns of the grid before
            meta.pop(k, None)
        p = np.where(there[..., None], grid, 0).reshape(-1, 3)
        old = np.linalg.norm(np.cross(p[tri[real, 1]] - p[tri[real, 0]], p[tri[real, 2]] - p[tri[real, 0]]), axis=1).sum() / 2
        kept = good.sum() * step**2 / old  # the paper that it covers now
        across = np.where(there, flat[:, 0].reshape(there.shape), np.nan)
        rows = there.sum(1) > 0.1 * there.sum(1).max()
        wide = np.ptp(flat[there.ravel(), 0]) / np.nanmax(np.nanmax(across[rows], 1) - np.nanmin(across[rows], 1))  # 1: its parts lie one above the other
        describe(meta, *new[:4], new[4] if trust is not None else None)
        meta["flattened"] = dict(length_error_before=before.round(4).tolist(), length_error_after=after.round(4).tolist(),
                                 straightened_deg=np.round(bent, 2).tolist(), slits_closed=closed, area_kept=round(float(kept), 3),
                                 width_by_widest_row=round(float(wide), 3))
        with open(folder + "/meta.json", "w") as g:
            json.dump(meta, g, indent=1)
        print(
            f"{name}: {there.shape[1]} x {there.shape[0]} -> {size[0]} x {size[1]}, lengths wrong by {before[0]:.1%} "
            f"(5 % of the edges by more than {before[1]:.1%}) -> {after[0]:.1%} ({after[1]:.1%})"
            + f", {closed} slit{'s' * (closed > 1)} closed" * bool(closed)
            + f", {kept:.1%} of the area is there"
            + (f", ends bent straight by {bent[0]:.0f} and {bent[1]:.0f} degrees" if any(bent) else ""),
            flush=True,
        )


if __name__ == "__main__":
    main()
