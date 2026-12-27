#!/usr/bin/env python3
"""Stage "orient": which side of every sheetlet points outward, from a smooth angle field around the core line.
Part of TurnLinks, MIT licence.

usage: tl_orient.py RUN [--grid 14] [--every 2] [--procs 2]

The field A grows by one from cut to cut around the core and follows the sheets (afield.py). It is made from
n n^T of the sheetlet normals, so their sign does not matter. Outward is the direction in which A grows, turned by a
quarter. One field per `every` window layers, on a grid of `grid` voxels.
Writes per chunk .ori, float32 per sheetlet: cosine between its normal and the outward direction, 0 = unknown; and
afield.npz with the fields.
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import afield

# columns of a .sl record that are used here
LAYER, CZ, CY, CX, NY, NX, SUPPORT, POINTS = 0, 2, 3, 4, 6, 7, 9, 10


def read_cfg(run):
    """Core rows [z, x1, y1, ...] and the direction (dx, dy) of the numbering cut, from solve.cfg."""
    rows, angle = [], 0.0
    with open(os.path.join(run, "solve.cfg")) as f:
        for line in f:
            p = line.split()
            if p[0] == "core":
                rows.append([float(v) for v in p[1:]])
            if p[0] == "cut":
                angle = np.deg2rad(float(p[1]))
    return rows, (np.cos(angle), np.sin(angle))


def core_at(rows, z):
    """Core line (x, y) at height z: linear between two rows of equal length, else the nearer row."""
    j = np.searchsorted([r[0] for r in rows], z)
    if j == 0:
        r = rows[0][1:]
    elif j == len(rows):
        r = rows[-1][1:]
    else:
        a, b = rows[j - 1], rows[j]
        t = (z - a[0]) / (b[0] - a[0])
        if len(a) == len(b):
            r = [p * (1 - t) + q * t for p, q in zip(a[1:], b[1:])]
        else:
            r = a[1:] if t < 0.5 else b[1:]
    return np.array(r).reshape(-1, 2)


def field_of_level(job):
    """Angle field at one height from the sheetlets (y, x, ny, nx, weight) around it."""
    z, s, core, cut, h = job
    y, x, ny, nx, w = s.T
    y0, x0 = y.min() - 2 * h, x.min() - 2 * h
    shape = int((y.max() - y0) / h) + 4, int((x.max() - x0) / h) + 4
    txx, txy, tyy, _, amount = afield.tensor_grid(y, x, ny, nx, w, h, y0, x0, shape)
    inside = amount > 0.02 * np.median(amount[amount > 1e-6])
    inside = ndi.binary_fill_holes(ndi.binary_closing(np.pad(inside, 8), iterations=5)[8:-8, 8:-8])
    parts, n = ndi.label(inside)
    if n > 1:
        inside = parts == np.bincount(parts.ravel())[1:].argmax() + 1
    return z, y0, x0, afield.solve(txx, txy, tyy, inside, h, y0, x0, core, cut)


def gradient(A, h):
    """Gradient of A, wrapped so that the unit jump across the cut disappears."""
    wrap = lambda d: d - np.rint(d)
    gx, gy = np.full(A.shape, np.nan), np.full(A.shape, np.nan)
    gx[:, 1:-1] = wrap(A[:, 2:] - A[:, :-2]) / (2 * h)
    gy[1:-1] = wrap(A[2:] - A[:-2]) / (2 * h)
    return gx, gy


def level_jobs(records, rows, cut, every, grid):
    """Input of field_of_level for all heights. Reads chunk by chunk: a whole scroll does not fit in memory."""
    span = [(int(m[0, LAYER]), int(m[-1, LAYER])) if len(m) else (1, 0) for m in records]
    lowest, highest = min(p for p, q in span if q >= p), max(q for p, q in span)
    held = {}
    for layer in range(lowest, highest + 1, every):
        near = []
        for i, (p, q) in enumerate(span):
            if q < layer or p >= layer + every:
                held.pop(i, None)
                continue
            if i not in held:
                held[i] = np.array(records[i][:, [LAYER, CZ, CY, CX, NY, NX, SUPPORT, POINTS]])
            s = held[i]
            near.append(s[(s[:, 0] >= layer) & (s[:, 0] < layer + every) & (np.hypot(s[:, 4], s[:, 5]) > 0.3)])
        q = np.concatenate(near) if near else np.zeros((0, 8), np.float32)
        if len(q) >= 200:
            z, weight = q[:, 1].mean(), q[:, 6] * np.minimum(1, q[:, 7] / 60)
            yield z, np.c_[q[:, 2], q[:, 3], q[:, 4], q[:, 5], weight], core_at(rows, z), cut, grid


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--grid", type=float, default=14)
    ap.add_argument("--every", type=int, default=2)
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    with open(os.path.join(a.run, "run.json")) as f:
        chunks = json.load(f)["chunks"]
    rows, cut = read_cfg(a.run)
    records = []
    for c in chunks:
        file = os.path.join(a.run, c + ".sl")
        empty = np.zeros((0, 14), np.float32)
        records.append(np.memmap(file, np.float32, "r").reshape(-1, 14) if os.path.getsize(file) else empty)

    fields = []
    with ProcessPoolExecutor(a.procs) as pool:
        batch = []
        for job in level_jobs(records, rows, cut, a.every, a.grid):
            batch.append(job)
            if len(batch) == 4 * a.procs:
                fields += pool.map(field_of_level, batch, chunksize=1)
                batch = []
        fields += pool.map(field_of_level, batch, chunksize=1)
    fields.sort(key=lambda f: f[0])
    fields = [(z, y0, x0, A.astype(np.float32)) for z, y0, x0, A in fields]
    heights = np.array([f[0] for f in fields])

    unclear = total = 0
    for c, record in zip(chunks, records):
        s = np.array(record)
        out = np.zeros(len(s), np.float32)
        blocks = [s[i : i + 100000, CZ] for i in range(0, len(s), 100000)] or [s[:, CZ]]
        near = np.concatenate([np.abs(b[:, None] - heights[None].astype(np.float32)).argmin(1) for b in blocks])
        for i in np.unique(near):
            m = np.nonzero(near == i)[0]
            z, y0, x0, A = fields[i]
            gx, gy = gradient(A, a.grid)
            j = np.clip(np.rint((s[m, CY] - y0) / a.grid).astype(int), 0, A.shape[0] - 1)
            k = np.clip(np.rint((s[m, CX] - x0) / a.grid).astype(int), 0, A.shape[1] - 1)
            u, v = gx[j, k], gy[j, k]
            ny, nx = s[m, NY], s[m, NX]
            d = (-ny * u + nx * v) / (np.hypot(u, v) * np.hypot(nx, ny) + 1e-12)
            out[m] = np.where(np.isfinite(d), d, 0)
        out.tofile(os.path.join(a.run, c + ".ori"))
        total += len(out)
        unclear += (np.abs(out) < 0.5).sum()
    np.savez_compressed(
        os.path.join(a.run, "afield.npz"),
        z=heights,
        grid=a.grid,
        **{"A%d" % i: f[3].astype(np.float32) for i, f in enumerate(fields)},
        origin=np.array([[f[1], f[2]] for f in fields]),
    )
    print(
        f"angle field on {len(fields)} levels, {unclear / max(1, total):.2%} of sheetlets without a clear side, "
        f"{time.time() - t0:.0f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
