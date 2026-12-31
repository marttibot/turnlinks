#!/usr/bin/env python3
"""The team's best published spiral fit of PHerc. 332, FR20, as closed windings (tifxyz). Part of TurnLinks, MIT licence.

    python3 fr20.py CHECKPOINT UMBILICUS OUT [--step 5] [--anchors ANCHORS]
    python3 fr20.py --try          a self test with made-up numbers, no download

The team publishes the numbers of this fit, not its surfaces. So that benchmark_0332.py and along.py can ask it like any other unrolling, this lays a
grid on each of its windings, --step voxels of 9.6 um from point to point. No PyTorch and no GPU: 68 windings take about 4 minutes on four cores. From
https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/ it needs fr20/results/s1/checkpoint_fitted.ckpt (2.3 GB; s2 is the second seed),
umbilicus/umbilicus.json, and for --anchors anchors/anchors_train_records.json.

The formulas are those of villa's spiral-fitting at commit 0bddf2757 (transforms.py, flow_fields.py, gap_parameterization.py), written anew: a flow field on
two lattices of cubic B-splines, a linear transform by height, and the radii of the windings. fr20.cpp does the work. The version in NumPy here goes both
ways, so at the start 4,000 places are led there and back, and by both. The checkpoint is read as a zip file; nothing in it is executed. --anchors tells the
share of the team's training points that lie on a wrong winding, asked of the fit itself as the team's own scorer does."""
import argparse
import ctypes
import json
import os
import struct
import subprocess
import sys
import zipfile
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(HERE, "libfr20.so")
LO, RANGE, WINDOW = np.array([530.0, -2000.0, -2000.0]), np.array([8025.0, 4000.0, 4000.0]), (690, 8395)
TWO_PI, TAPS = 2 * np.pi, np.arange(-1, 3)[:, None]


class Fit:
    """The numbers of a checkpoint, and the formulas in NumPy"""

    def __init__(self, tensors, axis, lo=LO, extent=RANGE, window=WINDOW):
        self.t, self.lo, self.range, self.z0 = tensors, lo, extent, window[0]
        self.dr = np.logaddexp(float(np.ravel(tensors[0])[0]) * 12, 0) + 1
        z = np.arange(*window)
        m = np.exp(-0.5 * (np.arange(-300, 301) / 75.0) ** 2)
        smooth = lambda v: np.convolve(np.pad(v, (300, 300), mode="edge"), m / m.sum(), "valid")
        self.axis = np.ascontiguousarray(np.stack([smooth(np.interp(z, axis[:, 0], axis[:, i])) for i in (1, 2)], 1))  # y x at every height
        self.windings = len(tensors[9])

    @staticmethod
    def weights(f):
        return np.stack(((1 - f) ** 3, 3 * f**3 - 6 * f**2 + 4, -3 * f**3 + 3 * f**2 + 3 * f + 1, f**3)) / 6

    def taps(self, x, size):
        x = np.clip(x, 0, size - 1)
        x0 = np.floor(x).astype(np.int64)
        return np.clip(x0[None] + TAPS, 0, size - 1), self.weights(x - x0)

    def field(self, a, stage):
        z, y, x = a.T * 2 - 1
        phi, r, out = np.arctan2(y, x), np.minimum(np.hypot(y, x), 1), np.zeros((3, len(a)))
        for i in (0, 1):
            v, n, off = self.t[6 + i][stage], np.asarray(self.t[2 + i]), np.asarray(self.t[4 + i])
            zt, wz = self.taps(0.5 * (z + 1) * (v.shape[1] - 1), v.shape[1])
            rt, wr = self.taps(r * (len(n) - 1), len(n))
            nt = n[rt]
            p = (phi % TWO_PI)[None] * (nt / TWO_PI)
            p0 = np.floor(p).astype(np.int64)
            j = off[rt][None] + (p0[None] + TAPS[:, None]) % nt[None]
            w = wz[:, None, None, :] * self.weights(p - p0)[None] * wr[None, None] * (rt[None, None] != 0)
            out += np.einsum("ijkn,aijkn->an", w, v[:, zt[:, None, None, :], j[None]])
        s, c = np.sin(phi), np.cos(phi)
        return np.stack([out[0], out[1] * s + out[2] * c, out[1] * c - out[2] * s], -1)

    def flow(self, v, back):
        a, h = (v - self.lo) / self.range, (-1 if back else 1) / 3
        for stage in (1, 0) if back else (0, 1):
            for _ in range(3):
                k1 = self.field(a, stage)
                k2 = self.field(a + h / 2 * k1, stage)
                k3 = self.field(a + h / 2 * k2, stage)
                a = a + h / 6 * (k1 + 2 * k2 + 2 * k3 + self.field(a + h * k3, stage))
        return a * self.range + self.lo

    def middle(self, z):
        return np.stack([np.interp(z, self.z0 + np.arange(len(self.axis)), v) for v in self.axis.T], -1)

    def linear(self, a, back=False):
        g = np.asarray(self.t[1], float)
        v = np.clip((a[:, 0] - self.lo[0]) / self.range[0] * (len(g) - 1), 0, len(g) - 1)
        i = np.minimum(v.astype(int), len(g) - 2)
        f = (v - i)[:, None, None]
        m = (g[i] * (1 - f) + g[i + 1] * f) * (-40 if back else 40)
        mid = (m[:, 0, 0] + m[:, 1, 1]) / 2
        m = m - mid[:, None, None] * np.eye(2)[None]
        d = np.sqrt((m[:, 0, 0] ** 2 + m[:, 0, 1] * m[:, 1, 0]).astype(complex))
        e = (np.eye(2)[None] * np.cosh(d).real[:, None, None] + m * np.sinc(d * 1j / np.pi).real[:, None, None]) * np.exp(mid[:, None, None])
        return np.column_stack((a[:, 0], np.einsum("nij,nj->ni", e, a[:, 1:])))

    def radii(self, z, f):
        first, gap = np.asarray(self.t[9], float), self.t[8][0, 0]
        rows, columns = gap.shape
        x = (first[:-1] + f[:, None] * np.diff(first)[None]) * (columns - 1) / first[-1]
        v = np.clip((z - self.lo[0]) / self.range[0] * (rows - 1), 0, rows - 1)[:, None]
        xi, vi = np.clip(x.astype(int), 0, columns - 2), np.minimum(v.astype(int), rows - 2)
        at = lambda i: gap[i, xi] * (1 - x + xi) + gap[i, xi + 1] * (x - xi)
        u, four = (at(vi) * (1 - v + vi) + at(vi + 1) * (v - vi)) * 0.3, np.logaddexp(0, 4)
        wide = 1 + (self.dr - 1) * np.logaddexp(0, 4 + 200 * 20 / 19 * four * (1 + np.exp(-4)) * u) / four
        return self.dr * f[:, None] + np.cumsum(np.c_[np.zeros(len(z)), wide], axis=1)

    def lift(self, z, f, k):
        """Height in the fit, part of a turn, winding -> z y x in the scan, voxels of 9.6 um"""
        i, whole, r = np.arange(len(z)), np.floor(k).astype(int), self.radii(z, f)
        r = r[i, whole] + (k - whole) * (r[i, whole + 1] - r[i, whole])
        v = self.linear(self.flow(np.c_[z, r * np.sin(TWO_PI * f), -r * np.cos(TWO_PI * f)], False))
        v[:, 1:] += self.middle(v[:, 0])
        return v

    def ask(self, a):
        """The other way: z y x in the scan -> height in the fit, part of a turn, winding with its part"""
        w = a.astype(float).copy()
        w[:, 1:] -= self.middle(w[:, 0])
        z, y, x = self.flow(self.linear(w, True), True).T
        f, r = (np.arctan2(y, -x) / TWO_PI) % 1, np.hypot(y, x)
        rs, i = self.radii(z, f), np.arange(len(z))
        k = np.clip((rs < r[:, None]).sum(1) - 1, 0, rs.shape[1] - 2)
        return z, f, k + (r - rs[i, k]) / (rs[i, k + 1] - rs[i, k])


class Lattice(ctypes.Structure):
    _fields_ = [("v", ctypes.c_void_p), ("nz", ctypes.c_int64), ("all", ctypes.c_int64), ("n", ctypes.c_void_p), ("off", ctypes.c_void_p), ("rings", ctypes.c_int)]


class Model(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_double * 3), ("range", ctypes.c_double * 3), ("dr", ctypes.c_double), ("linear", ctypes.c_void_p), ("linears", ctypes.c_int), ("lat", Lattice * 2), ("gap", ctypes.c_void_p),
                ("gz", ctypes.c_int), ("gx", ctypes.c_int), ("first", ctypes.c_void_p), ("windings", ctypes.c_int), ("axis", ctypes.c_void_p), ("az0", ctypes.c_int), ("azn", ctypes.c_int)]


def fast(fit):
    """The same as fit.lift, in C++"""
    if not os.path.exists(LIBRARY):
        subprocess.run(["make", "-s", "-C", os.path.join(HERE, "..", ".."), "src/eval/libfr20.so"], check=True)
    lib, keep = ctypes.CDLL(LIBRARY), [np.ascontiguousarray(v) for v in fit.t]
    at = lambda v: v.ctypes.data
    m = Model((ctypes.c_double * 3)(*fit.lo), (ctypes.c_double * 3)(*fit.range), fit.dr, at(keep[1]), len(keep[1]), (Lattice * 2)(*(Lattice(at(keep[6 + i]), keep[6 + i].shape[2], keep[6 + i].shape[3], at(keep[2 + i]), at(keep[4 + i]), len(keep[2 + i])) for i in (0, 1))),
              at(keep[8]), keep[8].shape[2], keep[8].shape[3], at(keep[9]), len(keep[9]), at(fit.axis), fit.z0, len(fit.axis))

    def lift(z, f, k):
        v, out = [np.ascontiguousarray(np.broadcast_to(q, np.shape(z)), np.float64) for q in (z, f, k)], np.empty((len(z), 3), np.float32)
        lib.lift(ctypes.byref(m), ctypes.c_int64(len(z)), *(ctypes.c_void_p(at(q)) for q in (*v, out)))
        return out

    lift.keep = keep
    return lift


def read(path):
    """The ten arrays of the model, as they lie in the zip file"""
    out = []
    with zipfile.ZipFile(path) as z, open(path, "rb") as raw:
        for n in range(10):
            info = next(i for i in z.infolist() if i.filename.endswith(f"/data/{n}"))
            assert info.compress_type == zipfile.ZIP_STORED
            raw.seek(info.header_offset)
            head = raw.read(30)
            assert head[:4] == b"PK\x03\x04"
            kind = "<i8" if n in (2, 3, 4, 5) else "<f4"
            out.append(np.memmap(path, kind, "r", info.header_offset + 30 + sum(struct.unpack_from("<HH", head, 26)), info.file_size // int(kind[2:])))
    print("numbers in the ten arrays:", [len(v) for v in out], flush=True)
    rings = [len(out[2]), len(out[3])]
    every = [int(out[4][-1]), int(out[5][-1])]
    out[1] = out[1].reshape(-1, 2, 2)
    for i in (0, 1):
        assert len(out[4 + i]) == rings[i] + 1 and (np.diff(out[4 + i]) == out[2 + i]).all()
        out[6 + i] = out[6 + i].reshape(2, 3, -1, every[i])
    out[8] = out[8].reshape(1, 1, 334, -1)
    out[9] = np.asarray(out[9], np.float64)
    assert (np.diff(out[9]) > 0).all() and np.isfinite(out[9]).all()
    return out


def made_up():
    rng, rings = np.random.default_rng(0), ((5, 8, 16), (9, 20, 33))
    t = [np.float32([0.9]), rng.normal(0, 2e-3, (12, 2, 2)).astype(np.float32)] + [None] * 8
    for i, (r, z, _) in enumerate(rings):
        n = 4 + 6 * np.arange(r)
        t[2 + i], t[4 + i] = n.astype(np.int64), np.r_[0, np.cumsum(n)].astype(np.int64)
        t[6 + i] = rng.normal(0, 0.001, (2, 3, z, n.sum())).astype(np.float32)
    t[9] = np.r_[0, np.cumsum(20 + 6 * np.arange(29))].astype(np.float64)
    t[8] = rng.normal(0, 2e-3, (1, 1, 34, int(t[9][-1]) + 5)).astype(np.float32)
    return Fit(t, np.array([[0, 700, 800], [5000, 760, 850], [9000, 720, 900]], float))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("checkpoint", nargs="?")
    ap.add_argument("umbilicus", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--step", type=float, default=5)
    ap.add_argument("--anchors")
    ap.add_argument("--try", dest="made_up", action="store_true")
    a = ap.parse_args()
    if a.made_up:
        fit = made_up()
    else:
        with open(a.umbilicus) as f:
            points = sorted(json.load(f)["control_points"], key=lambda q: q["z"])
        fit = Fit(read(a.checkpoint), np.array([[q["z"], q["y"], q["x"]] for q in points], float))
    lift, rng = fast(fit), np.random.default_rng(1)
    z, f, k = rng.uniform(WINDOW[0], WINDOW[1] - 1, 4000), rng.random(4000), rng.integers(0, fit.windings - 2, 4000).astype(float)
    k[::3] += rng.random(len(k[::3]))
    one, two = fit.lift(z, f, k), lift(z, f, k)
    back = np.stack(fit.ask(one), 1)
    way = np.abs(back - np.stack([z, f, k], 1))
    way[:, 1] = np.minimum(way[:, 1], 1 - way[:, 1])
    near = np.minimum(way[:, 2], np.abs(way[:, 2] - 1))  # where the turn is full the winding goes on
    print(f"C++ and NumPy: at most {np.abs(one - two).max():.4f} voxels apart; there and back: height {np.quantile(way[:, 0], 0.99):.4f} voxels, turn {np.quantile(way[:, 1], 0.99):.5f}, winding {np.quantile(near, 0.99):.4f} (99 % of the places)", flush=True)
    if np.abs(one - two).max() > 0.05 or np.quantile(way[:, 0], 0.99) > 0.1 or np.quantile(near, 0.99) > 0.01:
        sys.exit("that is too far: a checkpoint of another program?")
    if a.made_up:
        return
    if a.anchors:  # as the team's scorer: a point of a training fibre is wrong if it lies half a winding or more from its number
        with open(a.anchors) as f:
            said = json.load(f)
        p, w = np.array([q["p"][::-1] for q in said], float), np.array([q["w_cont"] for q in said], float)
        i = np.flatnonzero((p[:, 0] >= WINDOW[0]) & (p[:, 0] < WINDOW[1]))
        turn, at = (np.concatenate(v) for v in list(zip(*(fit.ask(p[j]) for j in np.array_split(i, len(i) // 1000 + 1))))[1:])
        want = w[i] - turn
        wrong, by = (np.abs(at - np.rint(want)) >= 0.5) | (np.abs(want - np.rint(want)) > 0.42), defaultdict(list)
        for j, bad in zip(i, wrong):
            by[said[j]["source_fiber"]].append(bad)
        print(f"training fibres, as the team's scorer asks: {len(by)}, {len(i)} points, {100 * np.mean([np.mean(v) for v in by.values()]):.2f} % on a wrong winding, mean of the fibres", flush=True)
    import tifffile

    heights = np.arange(WINDOW[0], WINDOW[1], a.step, dtype=float)
    for n in range(1, fit.windings - 1):
        middle = fit.radii(np.full(5, np.mean(WINDOW)), np.arange(5) / 5)[:, n].mean()
        turn = np.linspace(0, 1, max(8, int(np.ceil(TWO_PI * middle / a.step))) + 1)
        zz, ff = np.meshgrid(heights, turn, indexing="ij")
        v = lift(zz.ravel(), ff.ravel(), float(n)).reshape(*zz.shape, 3) * 4  # voxels of the scan, 2.4 um
        v[(v < 1).any(-1)] = -1
        folder = f"{a.out}/w{n:03d}"
        os.makedirs(folder, exist_ok=True)
        for c, q in zip("zyx", np.moveaxis(v, -1, 0)):
            tifffile.imwrite(f"{folder}/{c}.tif", q)
        with open(folder + "/meta.json", "w") as f:
            json.dump(dict(format="tifxyz", type="seg", uuid=f"w{n:03d}", scale=[1 / (4 * a.step)] * 2, voxel_size_um=2.399, volume="20251211183505"), f)
    print(f"{fit.windings - 2} windings, {len(heights)} rows", flush=True)


if __name__ == "__main__":
    main()
