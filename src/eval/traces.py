"""Straight rays in one cross-section: where they meet published traces, and which predicted sheets they pass.

Used only to check the reference meshes against the CT and the surface prediction, never on the solver's labels.
"""
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d


def slice_line(grid, ok, phi, z):
    """The curve in which a mesh cuts the plane z: per grid column (y, x, continuous angle, row), NaN where absent."""
    zz = grid[..., 0]
    a, b = zz[:-1], zz[1:]
    with np.errstate(invalid="ignore"):
        hit = ok[:-1] & ok[1:] & ((a - z) * (b - z) <= 0) & (a != b)
    has = hit.any(0)
    r, c = hit.argmax(0), np.arange(zz.shape[1])
    den = zz[r + 1, c] - zz[r, c]
    with np.errstate(invalid="ignore", divide="ignore"):
        t = np.where(has, (z - zz[r, c]) / np.where(den == 0, 1, den), np.nan)
    f = lambda A: A[r, c] * (1 - t) + A[r + 1, c] * t
    return np.stack([f(grid[..., 1]), f(grid[..., 2]), f(phi), r + t], 1)


@njit
def _hash(seg, cell, ny, nx):
    start = np.zeros(ny * nx + 1, np.int64)
    for turn in range(2):
        if turn == 1:
            for i in range(ny * nx):
                start[i + 1] += start[i]
            items = np.zeros(start[-1], np.int64)
            fill = start[:-1].copy()
        for s in range(len(seg)):
            y0, y1 = min(seg[s, 0], seg[s, 2]), max(seg[s, 0], seg[s, 2])
            x0, x1 = min(seg[s, 1], seg[s, 3]), max(seg[s, 1], seg[s, 3])
            for iy in range(max(0, int(y0 // cell)), min(ny - 1, int(y1 // cell)) + 1):
                for ix in range(max(0, int(x0 // cell)), min(nx - 1, int(x1 // cell)) + 1):
                    k = iy * nx + ix
                    if turn == 0:
                        start[k + 1] += 1
                    else:
                        items[fill[k]] = s
                        fill[k] += 1
    return start, items


@njit
def _cast(p, n, reach, seg, cell, ny, nx, start, items, most):
    m = len(p)
    ts = np.full((m, most), np.inf)
    ids = np.full((m, most), -1, np.int64)
    for i in range(m):
        ay, ax = p[i, 0], p[i, 1]
        by, bx = ay + n[i, 0] * reach, ax + n[i, 1] * reach
        cnt = 0
        for iy in range(max(0, int(min(ay, by) // cell)), min(ny - 1, int(max(ay, by) // cell)) + 1):
            for ix in range(max(0, int(min(ax, bx) // cell)), min(nx - 1, int(max(ax, bx) // cell)) + 1):
                k = iy * nx + ix
                for q in range(start[k], start[k + 1]):
                    s = items[q]
                    ey, ex = seg[s, 2] - seg[s, 0], seg[s, 3] - seg[s, 1]
                    det = n[i, 0] * ex - n[i, 1] * ey
                    if abs(det) < 1e-9:
                        continue
                    wy, wx = seg[s, 0] - ay, seg[s, 1] - ax
                    t = (wy * ex - wx * ey) / det
                    u = (wy * n[i, 1] - wx * n[i, 0]) / det
                    if t < 0 or t > reach or u < 0 or u >= 1:
                        continue
                    dup = False
                    for c in range(cnt):
                        if ids[i, c] == s:
                            dup = True
                            break
                    if dup:
                        continue
                    if cnt < most:
                        c = cnt
                        cnt += 1
                    elif t < ts[i, most - 1]:
                        c = most - 1
                    else:
                        continue
                    while c > 0 and ts[i, c - 1] > t:
                        ts[i, c] = ts[i, c - 1]
                        ids[i, c] = ids[i, c - 1]
                        c -= 1
                    ts[i, c] = t
                    ids[i, c] = s
    return ts, ids


class Traces:
    """All trace segments of one plane, ready for ray casting."""

    def __init__(self, lines, shape, cell=16.0):
        seg, owner, index = [], [], []
        for k, l in enumerate(lines):
            g = np.isfinite(l[:, 0])
            i = np.flatnonzero(g[:-1] & g[1:])
            seg.append(np.column_stack([l[i, :2], l[i + 1, :2]]))
            owner.append(np.full(len(i), k))
            index.append(i)
        self.lines = lines
        self.seg = np.concatenate(seg)
        self.owner, self.index = np.concatenate(owner), np.concatenate(index)
        self.cell, self.ny, self.nx = cell, int(shape[0] // cell) + 1, int(shape[1] // cell) + 1
        self.start, self.items = _hash(self.seg, cell, self.ny, self.nx)

    def cast(self, p, n, reach, most=8):
        """Sorted distances, trace number and segment position of the traces that each ray meets."""
        t, s = _cast(np.asarray(p, float), np.asarray(n, float), float(reach), self.seg, self.cell, self.ny, self.nx,
                     self.start, self.items, most)
        return t, np.where(s >= 0, self.owner[s], -1), np.where(s >= 0, self.index[s], -1)


def base_curve(line, sign, smooth=12.0, step=1.0):
    """The trace as a smooth curve: positions, outward unit normals, arc length and angle, one row per `step` voxels."""
    l = line[np.isfinite(line[:, 0])]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(l[:, :2], axis=0).T))]
    keep = np.r_[True, np.diff(s) > 1e-6]
    l, s = l[keep], s[keep]
    t = np.arange(0, s[-1], step)
    p = np.stack([np.interp(t, s, l[:, k]) for k in range(4)], 1)
    q = np.stack([gaussian_filter1d(p[:, k], smooth / step, mode="nearest") for k in (0, 1)], 1)
    d = np.gradient(q, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1) * sign
    return q, n, t, p[:, 2]
