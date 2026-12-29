"""Unrolled-angle field A(y,x) for one z level.

A solves  min  sum  grad(A)^T D grad(A),   D = n n^T + eps I,
on a coarse grid, with a jump of 1 across the cut half line and no conduction across the core polyline.
n n^T comes from the labelled points, so the sign of the normals does not matter.
D is split into three non-negative edge weights (Selling / Fehrenbach-Mirebeau lattice reduction), so the
matrix is an M-matrix: A has no interior extrema and rises steadily along every ring, also in folded scrolls.

Convention: A = 0 on the +rot90(cut) side of the cut (for a +x cut: larger y) and grows with atan2(y, x) to 1.
"""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy import ndimage as ndi


def tensor_grid(y, x, ny, nx, w, h, y0, x0, shape, sig=1.2):
    """Structure tensor of the xy normals on the grid, normalised to trace 1, filled over empty areas.
    Returns txx, txy, tyy, support (0..1) and the raw smoothed weight."""
    H, W = shape
    j = np.clip(np.rint((y - y0) / h).astype(np.int64), 0, H - 1)
    i = np.clip(np.rint((x - x0) / h).astype(np.int64), 0, W - 1)
    f = j * W + i
    acc = lambda v: np.bincount(f, v, H * W).reshape(H, W)
    a, b, c, m = acc(w * nx * nx), acc(w * nx * ny), acc(w * ny * ny), acc(w)
    out = [np.zeros(shape) for _ in range(3)]
    left = np.ones(shape)
    raw = ndi.gaussian_filter(m, sig)
    s = sig
    for _ in range(7):  # normalised convolution, wider and wider where points are missing
        g = ndi.gaussian_filter(m, s)
        conf = g / (g + 0.05 * max(np.median(raw[raw > 1e-6]) if (raw > 1e-6).any() else 1, 1e-9))
        t = [ndi.gaussian_filter(v, s) / np.maximum(g, 1e-12) for v in (a, b, c)]
        for o, v in zip(out, t):
            o += left * conf * v
        left = left * (1 - conf)
        s *= 2
    tr = np.maximum(out[0] + out[2], 1e-6)
    return out[0] / tr, out[1] / tr, out[2] / tr, 1 - left, raw


def _selling(dxx, dxy, dyy):
    """D = sum_i w_i e_i e_i^T with integer e_i and w_i >= 0. Vectorised over all nodes."""
    n = dxx.size
    b = np.zeros((n, 3, 2), np.int64)
    b[:, 0] = (1, 0)
    b[:, 1] = (0, 1)
    b[:, 2] = (-1, -1)
    D = lambda u, v: dxx * u[:, 0] * v[:, 0] + dxy * (u[:, 0] * v[:, 1] + u[:, 1] * v[:, 0]) + dyy * u[:, 1] * v[:, 1]
    for _ in range(60):
        done = True
        for p, q, r in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
            bad = D(b[:, p], b[:, q]) > 1e-12
            if bad.any():
                done = False
                u, v = b[bad, p].copy(), b[bad, q].copy()
                b[bad, p] = -u
                b[bad, q] = v
                b[bad, r] = u - v
        if done:
            break
    w = np.stack([-D(b[:, 1], b[:, 2]), -D(b[:, 0], b[:, 2]), -D(b[:, 0], b[:, 1])], 1)
    e = np.stack([b[:, 0], b[:, 1], b[:, 2]], 1)
    e = np.stack([-e[..., 1], e[..., 0]], -1)  # perpendiculars
    return np.maximum(w, 0), e


def _cross(ax, ay, bx, by, cx, cy, dx, dy):
    """Do segments a-b and c-d cross?"""
    o = lambda px, py, qx, qy, rx, ry: (qx - px) * (ry - py) - (qy - py) * (rx - px)
    s1 = o(ax, ay, bx, by, cx, cy)
    s2 = o(ax, ay, bx, by, dx, dy)
    s3 = o(cx, cy, dx, dy, ax, ay)
    s4 = o(cx, cy, dx, dy, bx, by)
    return (s1 * s2 < 0) & (s3 * s4 <= 0)


def solve(txx, txy, tyy, mask, h, y0, x0, core, cut=(1.0, 0.0), eps=0.05, eps_field=None, far=None):
    """core: list of (x, y); the cut starts at its last point and runs along cut = (dx, dy).
    Returns A (nan outside mask)."""
    H, W = mask.shape
    ex = eps if eps_field is None else eps_field
    # keep the tensor's own spread: trace-1 tensor, add eps
    dxx, dyy, dxy = txx + ex, tyy + ex, txy
    idx = -np.ones(H * W, np.int64)
    on = np.flatnonzero(mask)
    idx[on] = np.arange(on.size)
    j, i = np.divmod(on, W)
    w, e = _selling(dxx.ravel()[on], dxy.ravel()[on], dyy.ravel()[on])
    core = np.asarray(core, float).reshape(-1, 2)
    cut = np.asarray(cut, float)
    cut = cut / np.hypot(*cut)
    c0 = core[-1] + 1e-3 * np.array([-cut[1], cut[0]]) + 1e-4
    c1 = c0 + cut * (far or 4 * h * max(H, W))
    rows, cols, vals = [], [], []
    rhs = np.zeros(on.size)
    for k in range(3):
        for sgn in (1, -1):
            dj, di = sgn * e[:, k, 1], sgn * e[:, k, 0]
            jj, ii = j + dj, i + di
            ok = (jj >= 0) & (jj < H) & (ii >= 0) & (ii < W) & (w[:, k] > 1e-10)
            t = np.where(ok, idx[np.clip(jj, 0, H - 1) * W + np.clip(ii, 0, W - 1)], -1)
            s = np.flatnonzero(t >= 0)
            t = t[s]
            ww = 0.5 * w[s, k]
            ax, ay, bx, by = x0 + h * i[s], y0 + h * j[s], x0 + h * ii[s], y0 + h * jj[s]
            for a, b in zip(core[:-1], core[1:]):
                ww = np.where(_cross(ax, ay, bx, by, a[0], a[1], b[0], b[1]), 0, ww)
            cr = _cross(ax, ay, bx, by, c0[0], c0[1], c1[0], c1[1])
            side = (bx - ax) * (-cut[1]) + (by - ay) * cut[0]  # >0: crosses towards the A = 0 side
            jump = np.where(cr, np.where(side > 0, 1.0, -1.0), 0.0)
            # energy 1/2 w (A_b + jump - A_a)^2
            rows += [s, t, s, t]
            cols += [s, t, t, s]
            vals += [ww, ww, -ww, -ww]
            np.add.at(rhs, s, ww * jump)
            np.add.at(rhs, t, -ww * jump)
    M = sp.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (on.size, on.size))
    # pin each connected part
    nc, lab = sp.csgraph.connected_components(M, directed=False)
    first = np.unique(lab, return_index=True)[1]
    big = np.bincount(lab).argmax()
    M = (M + sp.csc_matrix((np.full(first.size, 1e-3), (first, first)), M.shape)).tocsc()
    d = M.diagonal()
    a = None
    for reg in (1e-10, 1e-8, 1e-6):  # nodes without conductance would make the matrix singular
        try:
            a = spl.splu(
                M + sp.diags(np.where(d > 0, 0, 1.0) + reg * max(d.max(), 1e-12)).tocsc(),
                permc_spec="MMD_AT_PLUS_A",
                diag_pivot_thresh=0.0,
                options=dict(SymmetricMode=True),
            ).solve(rhs)
        except RuntimeError:
            continue
        if np.isfinite(a).all():
            break
        a = None
    if a is None:
        return np.full((H, W), np.nan)
    a[lab != big] = np.nan
    A = np.full(H * W, np.nan)
    A[on] = a
    A = A.reshape(H, W)
    return A
