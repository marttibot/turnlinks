#!/usr/bin/env python3
"""The matrix that leads from one scan of a scroll to another one, found from the two scans alone.  Part of TurnLinks, MIT licence.

    python3 find_matrix.py PHerc1451 20260319101107 20250521151225

For most scans the open data says how they lie to each other. For some it does not ("transforms": null), and then nothing that was found in one
can be shown in the other. This turns the second scan about its axis, the right way up and upside down, as it is and mirrored, until the two
overlap best (voxels of 1.2 and 0.6 mm). Then blocks at random places say where they really lie, in ever smaller voxels down to 19 um, each time
with one matrix through all of them. At last the two are compared at other places, as same_place.py does it. Needs the web and 16 GB, no GPU;
for scans in the new compression also pip install vc-delta3d."""

import argparse
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import fft
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import same_place
import vesdata
from vz import BUCKET

STEPS = (300, 40, 9, 160), (150, 40, 9, 200), (75, 40, 8, 240), (38.4, 44, 6, 300), (19.2, 44, 5, 400)  # size of a voxel in um, side of a block and
# how far it is sought in them, and how many blocks
ALIKE, CLEARER = 0.3, 0.04  # so alike two blocks must be, and so much more than at the next best place, before they have a say
NEAR = 2.5  # voxels from what a matrix says: a block agrees with it


def chain(second, first):
    """One matrix (3 x 4) for two, one after the other"""
    return np.c_[second[:, :3] @ first[:, :3], second[:, :3] @ first[:, 3] + second[:, 3]]


def back(m):
    inverse = np.linalg.inv(m[:, :3])
    return np.c_[inverse, -inverse @ m[:, 3]]


def through(m, places):
    return places @ m[:, :3].T + m[:, 3]


class Scan:
    def __init__(self, scroll, name):
        self.um, self.url, self.opened = float(re.search(r"([\d.]+)um", name)[1]), f"{BUCKET}{scroll}/volumes/{name}", {}

    def level(self, um):
        """The scan in voxels that are as large as they can be but not larger than um, and how many voxels of the scan make one of them"""
        n = max(0, int(np.floor(np.log2(um * 1.05 / self.um))))
        while n not in self.opened:
            try:
                array = vesdata.level(self.url, n)
                per = 2 ** round(np.log2(self.level(self.um)[0].shape[0] / array.shape[0])) if n else 1
                self.opened[n] = array, per
            except FileNotFoundError:
                n -= 1
        return self.opened[n]

    def at(self, places, um):
        """The scan at places (x y z in its voxels), as voxels of um would show it, 0 outside. None: all of it is outside"""
        array, per = self.level(um)
        q = (places.reshape(-1, 3)[:, ::-1] + 0.5) / per - 0.5
        low, high = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0), np.minimum(np.ceil(q.max(0)).astype(int) + 3, array.shape)
        if (high - low < 2).any():
            return None
        box, finer = np.asarray(array[tuple(map(slice, low, high))]).astype(np.float32), self.um * per / um
        if finer < 0.8:
            box = ndi.gaussian_filter(box, 0.4 / finer)
        return ndi.map_coordinates(box, (q - low).T, order=1).reshape(places.shape[:-1])

    def whole(self, um):
        """All of the scan in voxels of um, and the matrix from their places to those of the scan"""
        array, per = self.level(um / 2)
        k = max(1, int(um / (2 * self.um * per)))
        parts = []
        for z in range(0, array.shape[0] - k + 1, 64 * k):
            v = np.asarray(array[z : z + 64 * k]).astype(np.float32)
            n, h, w = (s // k for s in v.shape)
            if n:
                parts.append(v[: n * k, : h * k, : w * k].reshape(n, k, h, k, w, k).mean((1, 3, 5)))
        v, size = np.concatenate(parts), self.um * per * k
        shape = [max(1, int(s * size / um)) for s in v.shape]
        v = ndi.gaussian_filter(v, 0.35 * um / size)
        v = ndi.affine_transform(v, np.full(3, um / size), 0.5 * um / size - 0.5, shape, order=1)
        return v, np.c_[np.eye(3) * um / self.um, np.full(3, 0.5 * um / self.um - 0.5)]


def tell(v, um):
    """What tells a place from its surroundings: the scan without what changes only over some millimetres; 0 where there is no papyrus. And
    where there is some"""
    there = ndi.binary_erosion(v > 0.3 * np.median(v[v > 0]))
    wide = 2500 / um
    v = (v - ndi.gaussian_filter(v * there, wide) / np.maximum(ndi.gaussian_filter(there.astype(np.float32), wide), 1e-3)) * there
    return np.clip(v / v[there].std(), -3, 3).astype(np.float32), there


def turned(angle, up, mirror):
    a = np.radians(angle)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ np.diag([mirror, up, up])


class Overlap:
    """How well one whole scan lies over another one, for any turn, at the best shift"""

    def __init__(self, a, b):
        self.a, self.b = a, b
        reach = int(np.ceil(np.hypot(*b.shape[1:]))) + 2
        self.shape = b.shape[0] + 2, reach, reach
        self.size = [fft.next_fast_len(n + m, real=True) for n, m in zip(a.shape, self.shape)]
        self.of_a = fft.rfftn(a, self.size, workers=-1).conj()
        self.norm = float(np.linalg.norm(a) * np.linalg.norm(b))

    def ask(self, turn):
        """turn: rotation (x y z) from the first scan to the second. How alike they are, and the matrix, in voxels of the two arrays"""
        r = turn[::-1, ::-1]  # for z y x
        middle_a, middle_b = (np.array(self.shape) - 1) / 2, (np.array(self.b.shape) - 1) / 2
        b = ndi.affine_transform(self.b, r, middle_b - r @ middle_a, self.shape, order=1)
        c = fft.irfftn(fft.rfftn(b, self.size, workers=-1) * self.of_a, self.size, workers=-1)
        s = np.array(np.unravel_index(c.argmax(), c.shape))
        s = np.where(s > np.array(self.shape), s - self.size, s)
        move = middle_b + r @ (s - middle_a)
        return float(c.max()) / self.norm, np.c_[turn, move[::-1]]


def first(ours, other, say):
    """The turn at which the whole scans overlap best: a matrix from voxels of our scan to those of the other"""
    (a, of_a), (b, of_b) = ours.whole(1200), other.whole(1200)
    over = Overlap(tell(a, 1200)[0], tell(b, 1200)[0])
    kinds = [(angle, up, mirror) for mirror in (1, -1) for up in (1, -1) for angle in range(0, 360, 3)]
    found = sorted(((over.ask(turned(*kind))[0], kind) for kind in kinds), reverse=True)
    best = []
    for alike, (angle, *rest) in found:
        if all(rest != list(of) or abs((angle - its + 180) % 360 - 180) > 9 for _, (its, *of) in best):
            best.append((alike, (angle, *rest)))
    say("the whole scans in voxels of 1.2 mm; best turns: " + ", ".join(f"{alike:.3f} at {angle} degrees{' upside down' if up < 0 else ''}{' mirrored' if mirror < 0 else ''}" for alike, (angle, up, mirror) in best[:4]))
    (a, of_a), (b, of_b) = ours.whole(600), other.whole(600)
    a, there = tell(a, 600)
    over = Overlap(a, tell(b, 600)[0])
    again = sorted(((*over.ask(turned(angle + d, *rest)), (angle + d, *rest)) for _, (angle, *rest) in best[:4] for d in range(-3, 4)), key=lambda t: -t[0])
    say(f"in voxels of 0.6 mm: {again[0][0]:.3f} at {again[0][2][0]} degrees; the best of another turn {max((q[0] for q in again if abs(q[2][0] - again[0][2][0]) > 9 or q[2][1:] != again[0][2][1:]), default=0):.3f}")
    inside = through(of_a, np.argwhere(ndi.binary_erosion(there, iterations=2))[:, ::-1].astype(float))
    return chain(of_b, chain(again[0][1], back(of_a))), inside


def match(a, b, far):
    """Where a block fits best into one that is larger by far voxels on every side: how alike the two are there (1: the same) and at the next best place, the
    shift in voxels, and how sharply it is known (3 x 3; large across a sheet, small along it)"""
    n, a = a.size, (a - a.mean()) / max(a.std(), 1e-6)
    size = [fft.next_fast_len(k, real=True) for k in b.shape]
    b = b - b.mean()
    of_b, of_one = fft.rfftn(b, size), fft.rfftn(np.ones(a.shape, np.float32), size).conj()
    inner = (slice(0, 2 * far + 1),) * 3
    mean = fft.irfftn(of_b * of_one, size)[inner] / n
    spread = np.sqrt(np.maximum(fft.irfftn(fft.rfftn(b * b, size) * of_one, size)[inner] / n - mean**2, 1e-3 * max(b.var(), 1e-6)))
    c = fft.irfftn(of_b * fft.rfftn(a, size).conj(), size)[inner] / n / spread
    s = np.array(np.unravel_index(c.argmax(), c.shape))
    away = np.linalg.norm(np.stack(np.meshgrid(*[np.arange(2 * far + 1)] * 3, indexing="ij"), -1) - s, axis=-1)
    if (s == 0).any() or (s == 2 * far).any():
        return None
    d = c[tuple(slice(k - 1, k + 2) for k in s)]
    slope = np.array([d[2, 1, 1] - d[0, 1, 1], d[1, 2, 1] - d[1, 0, 1], d[1, 1, 2] - d[1, 1, 0]]) / 2
    bend = np.diag([d[2, 1, 1] + d[0, 1, 1], d[1, 2, 1] + d[1, 0, 1], d[1, 1, 2] + d[1, 1, 0]] - 2 * d[1, 1, 1])
    bend[0, 1] = bend[1, 0] = (d[2, 2, 1] - d[2, 0, 1] - d[0, 2, 1] + d[0, 0, 1]) / 4
    bend[0, 2] = bend[2, 0] = (d[2, 1, 2] - d[2, 1, 0] - d[0, 1, 2] + d[0, 1, 0]) / 4
    bend[1, 2] = bend[2, 1] = (d[1, 2, 2] - d[1, 2, 0] - d[1, 0, 2] + d[1, 0, 0]) / 4
    values, ways = np.linalg.eigh(-bend)
    values = np.maximum(values, 1e-3)
    fine = np.clip((ways / values) @ ways.T @ slope, -0.7, 0.7)
    return float(c.max()), float(c[away > 3].max()), (s - far + fine)[::-1], ((ways * values) @ ways.T)[::-1, ::-1]


def blocks(ours, other, m, inside, step, seed):
    """Random places (x y z in our scan), where their blocks really lie in the other scan, how sharply that is known, and how many had no say"""
    um, side, far, many = step
    rng = np.random.default_rng(seed)
    places = inside[rng.integers(len(inside), size=many)] + rng.uniform(-0.5, 0.5, (many, 3)) * 600 / ours.um
    grid = lambda n: np.stack(np.meshgrid(*[np.arange(n) - (n - 1) / 2] * 3, indexing="ij"), -1)[..., ::-1] * um / ours.um
    small, large = grid(side), grid(side + 2 * far)

    def one(p):
        a, b = ours.at(p + small, um), other.at(through(m, p + large), um)
        if a is None or b is None or (a > 0).mean() < 0.5 or (b > 0).mean() < 0.3:
            return None
        found = match(a, b, far)
        if not found or found[0] < ALIKE or found[0] - found[1] < CLEARER:
            return False
        return p, through(m, p + found[2] * um / ours.um), found[3], found[0]

    with ThreadPoolExecutor(8) as pool:
        out = list(pool.map(one, places))
    return [q for q in out if q], sum(q is False for q in out)


def fit(found, m, near):
    """The matrix that most blocks agree with (within near voxels of the other scan), fitted to those. Returns it, and which blocks agree"""
    p, q, sharp = (np.array([f[k] for f in found]) for k in range(3))
    middle, size = p.mean(0), max(p.std(), 1)
    x = np.c_[(p - middle) / size, np.ones(len(p))]
    miss = q - through(m, p)
    rng, most, agree = np.random.default_rng(1), -1, None
    for _ in range(4000):
        k = rng.choice(len(p), 4, replace=False)
        if abs(np.linalg.det(x[k])) < 0.02:
            continue
        ok = np.linalg.norm(x @ np.linalg.solve(x[k], miss[k]) - miss, axis=1) < near
        if ok.sum() > most:
            most, agree = ok.sum(), ok
    for _ in range(5):
        left, right = np.zeros((12, 12)), np.zeros(12)
        for row, w, d in zip(x[agree], sharp[agree], miss[agree]):
            j = np.kron(np.eye(3), row)  # 3 x 12: the correction is linear in the place
            left += j.T @ w @ j
            right += j.T @ w @ d
        c = np.linalg.solve(left + 1e-9 * np.trace(left) * np.eye(12), right).reshape(3, 4)
        agree = np.linalg.norm(x @ c.T - miss, axis=1) < near
    new = m + np.c_[c[:, :3] / size, c[:, 3] - c[:, :3] @ middle / size]
    return new, agree


def across(found, m, um):
    """How far the blocks lie from where the matrix leads, in the direction in which they are known best: across the sheets. In um"""
    out = []
    for p, q, sharp, _ in found:
        way = np.linalg.eigh(sharp)[1][:, -1]
        out.append(abs((q - through(m, p)) @ way) * um)
    return np.array(out)


def find(ours, other, say):
    m, inside = first(ours, other, say)
    for k, step in enumerate(STEPS):
        if step[0] < 0.8 * max(ours.um, other.um):
            continue
        for turn in range(2):
            found, unsure = blocks(ours, other, m, inside, step, 10 * k + turn)
            if len(found) < 12:
                raise SystemExit(f"only {len(found)} blocks of {step[0]} um a voxel fit anywhere, {unsure} are unsure: the two scans do not lie over each other")
            m, agree = fit(found, m, NEAR * step[0] / other.um)
            miss = across([f for f, ok in zip(found, agree) if ok], m, other.um)
            say(f"{step[0]:5} um: {agree.sum()} of {len(found)} blocks agree with one matrix, {unsure} are unsure; alike {np.median([f[3] for f in found]):.2f}; across the sheets {np.median(miss):.0f} um, nine in ten within {np.percentile(miss, 90):.0f}")
    z = np.array([f[0][2] for f in found])
    miss = across(found, m, other.um)
    edges = np.percentile(z, np.linspace(0, 100, 7))
    say("from the bottom to the top, across the sheets: " + ", ".join(f"{np.median(miss[(z >= a) & (z <= b)]):.0f}" for a, b in zip(edges, edges[1:])) + " um (medians of sixths of the height, blocks that do not agree included)")
    return m, inside


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scroll")
    ap.add_argument("ours")
    ap.add_argument("other")
    a, begin = ap.parse_args(), time.time()
    say = lambda text: print(f"{time.time() - begin:5.0f} s  {text}", flush=True)
    names = same_place.volumes(a.scroll)
    ours, other = (Scan(a.scroll, names[v]) for v in (a.ours, a.other))
    say(f"{names[a.other]} of {a.scroll}, from {names[a.ours]}")
    m, inside = find(ours, other, say)
    print(f'"{a.other}": ("{a.ours}", "' + " ".join(f"{v:.9f}".rstrip("0").rstrip(".") if k % 4 < 3 else f"{v:.3f}".rstrip("0").rstrip(".") for k, v in enumerate(m.ravel())) + '"),', flush=True)
    print("and back:", " ".join(f"{v:.9f}" if k % 4 < 3 else f"{v:.3f}" for k, v in enumerate(back(m).ravel())), flush=True)
    one, two = same_place.Scan(a.scroll, names[a.ours]), same_place.Scan(a.scroll, names[a.other])
    rng = np.random.default_rng(99)
    with ThreadPoolExecutor(8) as pool:
        seen = [v for v in pool.map(lambda p: same_place.compare(one, two, m, p), inside[rng.integers(len(inside), size=240)] + rng.uniform(-0.5, 0.5, (240, 3)) * 600 / ours.um) if v]
    say("at other places: " + same_place.said(np.array(seen).reshape(-1, 3)))


if __name__ == "__main__":
    main()
