#!/usr/bin/env python3
"""How many sheets does a winding hold? The papyrus tells, without any marks of people, for several unrollings at the same places.
Part of TurnLinks, MIT licence.

usage: rhythm.py CONFIG NAME=WINDINGS[@TRANSFORM.json] [NAME=...] [--on NAME[:FIRST:STOP...]] [--places 800] [--seed 1]
                 [--marks FOLDER] [--threads 3] [--json OUT.json] [--picture OUT.png]

WINDINGS   folder with one tifxyz per winding; the last number in a folder's name is its winding, it grows outward
TRANSFORM  only if they are drawn in another scan of the scroll, see next_to.py
--on       the places are chosen on the windings of this unrolling (FIRST to STOP - 1), uniform over their area. Several belts:
           NAME:97:136:10:97 takes --places on windings 97 to 135, and as many on 10 to 96
--marks    also at marks that people have set on lines across the sheets (handmade.py fetch), where people have counted

On the inner side of a sheet of papyrus the fibres run along the winding, on its outer side along the height. So on the way
outward their direction swings once per sheet. Here it is measured how often it swings per winding of each unrolling.

At every place a column of the scan, 1.5 mm square and 0.6 mm deep to both sides, is read in layers along the normal of the
winding. In every layer the direction of the fibres and the mean CT value are measured (as in fibres.py). Then the windings
of every unrolling are found that cross this column, and the layers get the winding numbers between them. The strength at f
swings per winding is the part of the direction that swings f times per winding, a quarter of a swing ahead of the density.
It is taken in windows of 4 windings that follow each other, and averaged over all windows, columns and places.

A peak at 1: a winding holds one sheet. Strength at 1.4 to 2: windings that hold more than one sheet. A lower peak at 1 and
more at 1/2: sheets that have two windings. All unrollings are measured in the same columns, so only their counts make the
difference. How strong the swing is depends on the papyrus, too: on the scroll, on the place, and on how close the sheets lie.
A second, broad hump near 1/2 is there also where people confirm the count (thick and thin sheets take turns).

Too many windings do not show in the strength at 1.4 to 2: any unrolling that has enough of them passes there. So there is a
second test, of the windings that only one of two unrollings has. It takes two windings that both have, with one more of only
one of them in between. How much does the direction swing twice on the way between the two, as in two sheets, and how much once,
as in one? The yardstick are steps of one and of two windings that both have, in all belts, equally far apart. Two results: the
share of the additional windings that are there (1: all, 0: none), and how clear the fibres are at these places (1: as clear as
at the yardstick). Where they are unclear, the share is uncertain; its error says how much.
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numba
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import next_to  # noqa: E402
import vesdata  # noqa: E402
from vz import address  # noqa: E402

VOXEL, TILE, TILES, DEEP = 10.0, 770.0, 2, 600.0  # um: wanted voxel, side of a column; columns per side of a place; um to both sides
SHADE, BLUR = 60.0, 5.8  # um: shades wider than this are taken off, finer ones are smoothed
WINDOW = 4  # windings
ASIDE = 185.0  # um: a winding crosses a column if it has a vertex so near to its axis
HEAVY = 170  # CT value at which a voxel is cut off: grains of sand and metal
SWINGS = np.exp(np.linspace(np.log(0.3), np.log(3.32), 25))
NEAR = 70.0  # um: two unrollings have the same winding in a column if they cross it so near to each other
APART = np.array([60, 110, 140, 170, 200, 240, 300, 400])  # um: classes of the distance between two windings
GROUP, SLAB = 30000.0, 6000.0  # um of height: vertices in memory, vertices in one search tree
COLOURS = ("#1f63c4", "#e07b39", "#7a8699", "#2a9d6f", "#8a5bd0")


@numba.njit(fastmath=True, nogil=True)
def sample(box, points, out):
    """Linear interpolation between the voxels; -1 outside"""
    nz, ny, nx = box.shape
    for i in range(len(points)):
        z, y, x = points[i]
        if z < 0 or y < 0 or x < 0 or z >= nz - 1 or y >= ny - 1 or x >= nx - 1:
            out[i] = -1
            continue
        a, b, c = int(z), int(y), int(x)
        p, q, r = z - a, y - b, x - c
        low = (box[a, b, c] * (1 - r) + box[a, b, c + 1] * r) * (1 - q) + (box[a, b + 1, c] * (1 - r) + box[a, b + 1, c + 1] * r) * q
        a += 1
        high = (box[a, b, c] * (1 - r) + box[a, b, c + 1] * r) * (1 - q) + (box[a, b + 1, c] * (1 - r) + box[a, b + 1, c + 1] * r) * q
        out[i] = low * (1 - p) + high * p


class Scan:
    def __init__(self, cfg, threads):
        self.base = vesdata.voxel_um(cfg)  # um of a level-0 voxel
        self.level = max(0, int(round(np.log2(VOXEL / self.base))))
        self.um, self.half = self.base * 2**self.level, (2**self.level - 1) / 2
        self.ct = vesdata.level(address(cfg["ct"]), self.level, threads=threads)
        self.core = np.array([[c[0], c[-1], c[-2]] for c in cfg["core"]], float) * 2 ** vesdata.ct_level(cfg)  # z y x
        n = int(DEEP / self.um)
        self.depth = np.arange(-n, n + 1) * self.um

    def columns(self, grid, r, c):
        """The columns at a vertex of a winding: [(centre, normal, direction of the fibres and CT value in every layer)]"""
        step = np.nanmedian(np.linalg.norm(np.diff(grid[max(0, r - 6) : r + 7, max(0, c - 6) : c + 7], axis=0), axis=-1)) * self.base
        if not 20 < step < 500:
            return []
        n = max(2, int(round(TILE / step)))  # cells of the grid along the side of a column
        r0, c0 = r - n * TILES // 2, c - n * TILES // 2
        if r0 < 1 or c0 < 1 or r0 + n * TILES + 2 > grid.shape[0] or c0 + n * TILES + 2 > grid.shape[1]:
            return []
        p = grid[r0 - 1 : r0 + n * TILES + 2, c0 - 1 : c0 + n * TILES + 2].astype(float)
        normal = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9
        p, normal = p[1:-1, 1:-1], normal[1:-1, 1:-1]
        ok = np.isfinite(normal).all(-1) & np.isfinite(p).all(-1)
        tiles = [(i, j) for i in range(0, n * TILES, n) for j in range(0, n * TILES, n) if ok[i : i + n + 1, j : j + n + 1].all()]
        if not tiles:
            return []
        middle = p[ok].mean(0)
        away = middle[1:] - [np.interp(middle[0], self.core[:, 0], self.core[:, k]) for k in (1, 2)]
        if (normal[ok].mean(0)[1:] * away).sum() < 0:
            normal = -normal
        out = []
        fine, side = step / self.um, int(round(n * step / self.um))
        steps = (np.arange(side) + 0.5) / fine
        for i, j in tiles:
            across, down = np.meshgrid(steps + j, steps + i)
            place = [cv2.remap(v[..., k].astype(np.float32), across.astype(np.float32), down.astype(np.float32), cv2.INTER_LINEAR) for v in (p, normal) for k in range(3)]
            q, m = np.stack(place[:3], -1), np.stack(place[3:], -1)
            q = (q[None] + (self.depth / self.base)[:, None, None, None] * m[None] - self.half) / 2**self.level
            low, high = np.floor(q.min((0, 1, 2))).astype(int) - 1, np.ceil(q.max((0, 1, 2))).astype(int) + 2
            if (low < 0).any() or np.prod((high - low).astype(float)) > 6e7:
                continue
            box = np.asarray(self.ct[low[0] : high[0], low[1] : high[1], low[2] : high[2]])
            grey = np.empty(q.shape[0] * side * side, np.float32)
            sample(box, (q - low).reshape(-1, 3).astype(np.float32), grey)
            grey = grey.reshape(-1, side, side)
            if (grey > 0).mean() < 0.9:  # beyond the edge of the scan
                continue
            direction = np.empty(len(grey))
            for k, g in enumerate(grey):
                g = cv2.GaussianBlur(g - cv2.GaussianBlur(g, (0, 0), SHADE / self.um), (0, 0), BLUR / self.um)
                along, around = (np.gradient(g, axis=0) ** 2).mean(), (np.gradient(g, axis=1) ** 2).mean()
                direction[k] = (along - around) / (along + around + 1e-3)  # +1: the fibres run along the winding
            h, w = i + n // 2, j + n // 2
            out.append((p[h, w], normal[h, w], direction, np.minimum(grey, HEAVY).mean((1, 2))))
        return out


def crossings(turns, at, normal, base):
    """For every column {winding: um along the column} of the windings that cross it"""
    found, order = [{} for _ in at], np.argsort(at[:, 0])
    z, margin = at[order, 0], (DEEP + ASIDE) / base
    way = np.arange(-DEEP, DEEP + 1, 40.0) / base
    for start in np.arange(z[0], z[-1] + 1, GROUP / base):
        if not ((z >= start) & (z < start + GROUP / base)).any():
            continue
        points, numbers = [], []
        for f in turns.folders:
            p = turns.read(f)
            p = p[(p[..., 0] > start - margin) & (p[..., 0] < start + GROUP / base + margin)]
            points.append(p.astype(np.float32))
            numbers.append(np.full(len(p), next_to.number(f), np.int32))
        points, numbers = np.concatenate(points), np.concatenate(numbers)
        up = np.argsort(points[:, 0], kind="stable")
        points, numbers = points[up], numbers[up]
        for low in np.arange(start, start + GROUP / base, SLAB / base):
            here = order[(z >= low) & (z < low + SLAB / base)]
            a, b = np.searchsorted(points[:, 0], [low - margin, low + SLAB / base + margin])
            if not len(here) or b - a < 10:
                continue
            tree = cKDTree(points[a:b])
            line = at[here][:, None] + way[None, :, None] * normal[here][:, None]
            away, near = tree.query(line.reshape(-1, 3), k=10, distance_upper_bound=ASIDE / base)
            away, near = away.reshape(len(here), -1), near.reshape(len(here), -1)
            for i, column in enumerate(here):
                v = np.unique(near[i][np.isfinite(away[i])])
                d = points[a:b][v] - at[column]
                along = d @ normal[column] * base
                beside = np.sqrt(np.maximum((d * d).sum(1) * base**2 - along**2, 0))
                for k in np.unique(numbers[a:b][v]):
                    s = np.flatnonzero(numbers[a:b][v] == k)
                    s = s[np.argsort(beside[s])[:4]]
                    if beside[s[0]] < ASIDE:
                        weight = 1 / (beside[s] + 15) ** 2
                        found[column][int(k)] = float((along[s] * weight).sum() / weight.sum())
    return found


def in_a_row(crossing):
    """Depths and numbers of the windings in a column, if they follow each other: no number is missing, none lies wrong"""
    k = np.array(sorted(n for n, d in crossing.items() if abs(d) <= DEEP), int)
    d = np.array([crossing[n] for n in k])
    return (d, k) if len(k) > 1 and (np.diff(k) == 1).all() and (np.diff(d) > 8).all() else None


def strength(depth, direction, grey, d, k, window=WINDOW):
    """Mean strength at SWINGS over all windows of windings between the first and the last one; None if there are too few"""
    many = int(np.floor(k[-1] - k[0] - window + 1e-6)) + 1
    if many < 1:
        return None
    inside = (depth >= d[0]) & (depth <= d[-1])
    turn = np.interp(depth[inside], d, k.astype(float))
    density = grey[inside] - grey[inside].min() + 1.0
    weight, width = np.minimum(density / density.mean(), 1.5), np.maximum(np.gradient(turn), 1e-5)
    rest, total = (k[-1] - k[0] - window - (many - 1)) / 2, 0
    for i in range(many):
        first = k[0] + rest + i
        w = (turn >= first) & (turn <= first + window)
        if w.sum() < 8:
            return None
        x = turn[w] - first - window / 2
        h = np.cos(np.pi * x / window) ** 2 * width[w]
        h /= h.sum()
        f = direction[inside][w]
        f = (f - (f * weight[w] * h).sum() / (weight[w] * h).sum()) * weight[w]
        g = grey[inside][w] - (grey[inside][w] * h).sum()
        g /= np.sqrt((g * g * h).sum()) + 1e-6
        wave = np.exp(-2j * np.pi * SWINGS[:, None] * x)
        total = total + ((wave @ ((f - (f * h).sum()) * h)) * np.conj(wave @ (g * h))).imag
    return total / many


def mean(values, places, rng):
    """Mean over the places of the means of their columns, and its error from 200 random samples of the places"""
    names, i = np.unique(places, return_inverse=True)
    m = np.zeros((len(names), values.shape[1]))
    np.add.at(m, i, values)
    m /= np.bincount(i)[:, None]
    return m.mean(0), np.std([m[rng.integers(len(m), size=len(m))].mean(0) for _ in range(200)], 0), len(m)


def same(p, q):
    """The place in the depths q of every depth in p, -1 if it has none: in order, and as near to each other as possible"""
    worth = NEAR - np.abs(p[:, None] - q[None])
    best = np.zeros((len(p) + 1, len(q) + 1))
    for i in range(len(p)):
        for j in range(len(q)):
            best[i + 1, j + 1] = max(best[i, j + 1], best[i + 1, j], best[i, j] + worth[i, j] if worth[i, j] > 0 else 0)
    out, i, j = np.full(len(p), -1), len(p), len(q)
    while i and j:
        if best[i, j] == best[i - 1, j]:
            i -= 1
        elif best[i, j] == best[i, j - 1]:
            j -= 1
        else:
            i, j = i - 1, j - 1
            out[i] = j
    return out


def additional(depth, directions, first, second, places, belts, rng):
    """Are the windings there that only one of two unrollings has? {belt: {"first" / "second": (how many, [share, clarity], errors)}}"""
    rows = []  # kind (1 / 2: a step of one / two windings that both have, 3 / 4: only the first / second has one more), distance, ...
    for i, (p, q) in enumerate(zip(first, second)):
        if p is None or q is None:
            continue
        d, n = p[0], same(p[0], q[0])
        for j in range(len(d) - 1):
            ends = []
            if n[j] >= 0 and n[j + 1] >= 0:
                ends.append({1: (1, 1), 2: (4, 1)}.get(n[j + 1] - n[j]))
            if j + 2 < len(d) and n[j] >= 0 and n[j + 2] >= 0:
                ends.append((2, 2) if n[j + 1] >= 0 and n[j + 2] - n[j] == 2 else (3, 2) if n[j + 1] < 0 and n[j + 2] - n[j] == 1 else None)
            for kind, more in filter(None, ends):
                x = (np.arange(96) + 0.5) / 96
                v = np.interp(d[j] + x * (d[j + more] - d[j]), depth, directions[i])
                v = v - v.mean()
                once, twice = ((v * np.exp(-2j * np.pi * k * x)).mean() for k in (1, 2))
                rows.append((kind, d[j + more] - d[j], places[i], belts[i], once, twice))
    if not rows:
        return {}
    kind, far, place, belt = (np.array([r[k] for r in rows]) for k in range(4))
    once, twice = (np.array([r[k] for r in rows]) for k in (4, 5))
    if min((kind == 1).sum(), (kind == 2).sum()) < 100:
        return {}
    once = (once * np.exp(-1j * np.angle(once[kind == 1].mean()))).real  # in step with the steps of one winding that both have
    twice = (twice * np.exp(-1j * np.angle(twice[kind == 2].mean()))).real
    far, (names, place) = np.digitize(far, APART), np.unique(place, return_inverse=True)

    def share(k, b, weight):
        """In every class of distance: (one swing, two swings) = x * (that of two sheets) + y * (that of one sheet), least squares"""
        left, right = np.zeros((2, 2)), np.zeros(2)
        for c in range(1, len(APART)):
            level = []
            for m in (kind == 2, kind == 1, (kind == k) & (belt == b)):
                w = weight[m & (far == c)]
                if w.sum() < 8:
                    break
                level.append(np.array([(w * once[m & (far == c)]).sum(), (w * twice[m & (far == c)]).sum()]) / w.sum())
            else:
                known = np.stack(level[:2], 1)
                left += w.sum() * known.T @ known
                right += w.sum() * known.T @ level[2]
        if not left.any() or np.linalg.cond(left) > 1e9:
            return np.full(2, np.nan)
        x, y = np.linalg.solve(left, right)
        return np.array([x / (x + y), x + y])

    out = {}
    for b in np.unique(belt):
        for k, name in ((3, "first"), (4, "second")):
            many = int(((kind == k) & (belt == b)).sum())
            if many >= 60:
                drawn = [np.bincount(rng.integers(len(names), size=len(names)), minlength=len(names))[place].astype(float) for _ in range(200)]
                low, high = np.nanpercentile([share(k, b, w) for w in drawn], (16, 84), axis=0)
                out.setdefault(int(b), {})[name] = many, share(k, b, np.ones(len(kind))).tolist(), ((high - low) / 2).tolist()
    return out


def random_places(turns, first, stop, many, scan, rng, threads):
    """[(centre, normal, direction, grey, number of the place)] on random vertices of the windings"""
    chosen = [f for f in turns.folders if first <= next_to.number(f) < stop]
    size = np.array([np.isfinite(turns.read(f)[..., 0]).sum() for f in chosen], float)
    if not size.sum():
        sys.exit(f"{turns.name} has no windings from {first} to {stop - 1}")
    out, place = [], 0
    for f, n in zip(chosen, rng.multinomial(many, size / size.sum())):
        if not n:
            continue
        grid = turns.read(f)
        vertices = np.argwhere(np.isfinite(grid[..., 0]))
        some = vertices[rng.integers(len(vertices), size=n)]
        with ThreadPoolExecutor(threads) as pool:
            for columns in pool.map(lambda v: scan.columns(grid, *v), some):
                out += [(*q, place) for q in columns]
                place += 1
    return out


def at_marks(folder, turns, scan, many, rng, threads):
    """Columns at marks of people, with the numbers of the people: only where 5 or more marks follow each other"""
    import handmade

    ratio = round(scan.base and 2 ** scan.surface_level)
    marks = []  # line, number, z y x
    for i, (_, p, w) in enumerate(handmade.load_lines(folder)):
        marks += [(i, int(round(float(b))), *(np.asarray(a, float) * ratio + (ratio - 1) / 2)) for a, b in zip(p, w)]
    marks = np.array(marks)
    tree_of = {i: marks[marks[:, 0] == i] for i in np.unique(marks[:, 0])}
    good = [j for j, m in enumerate(marks) if all(((tree_of[m[0]][:, 1] - m[1]) == s).any() for s in (-2, -1, 1, 2))]
    good = np.array(good)[rng.permutation(len(good))[:many]]
    best = [(np.inf, None, None)] * len(good)
    want = marks[good, 2:]
    for f in turns.folders:  # the shape of the sheet there: the nearest winding
        grid = turns.read(f)
        p = grid.reshape(-1, 3)
        there = np.flatnonzero(np.isfinite(p[:, 0]))
        if not len(there):
            continue
        away, i = cKDTree(p[there]).query(want, distance_upper_bound=150 / scan.base)
        for q in np.flatnonzero(np.isfinite(away)):
            if away[q] < best[q][0]:
                best[q] = away[q], f, there[i[q]]
    out = []
    for f in sorted({b[1] for b in best if b[1]}):
        grid = turns.read(f)
        mine = [q for q in range(len(good)) if best[q][1] == f]
        with ThreadPoolExecutor(threads) as pool:
            for q, columns in zip(mine, pool.map(lambda q: scan.columns(grid, *np.unravel_index(best[q][2], grid.shape[:2])), mine)):
                line = tree_of[marks[good[q], 0]]
                for c in columns:
                    d = line[:, 2:] - c[0]
                    along = d @ c[1] * scan.base
                    beside = np.sqrt(np.maximum((d * d).sum(1) * scan.base**2 - along**2, 0))
                    own = {int(n): float(a) for n, a, b in zip(line[:, 1], along, beside) if b < 1300}
                    if len(own) > 1 and np.polyfit(list(own), list(own.values()), 1)[0] < 0:
                        own = {-n: a for n, a in own.items()}  # numbered inward
                    out.append((*c, q, own))
    return out


def picture(result, file):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, axes = plt.subplots(1, len(result["belts"]), figsize=(1.8 + 5.4 * len(result["belts"]), 4.4), dpi=160, sharey=True, squeeze=False)
    for ax, belt in zip(axes[0], result["belts"]):
        for (name, r), colour in zip(belt["unrollings"].items(), COLOURS):
            y, e = np.array(r["strength"]) * 1e4, np.array(r["error"]) * 1e4
            ax.fill_between(SWINGS, y - e, y + e, color=colour, alpha=0.18, lw=0)
            ax.plot(SWINGS, y, color=colour, lw=2.6, label=name)
        if "people" in result:
            ax.plot(SWINGS, np.array(result["people"]["strength"]) * 1e4, color="#333", lw=1.4, ls=(0, (5, 3)), label="between marks of people")
        ax.set_xscale("log")
        ax.set_xticks([1 / 3, 0.5, 1, 2, 3], ["1/3", "1/2", "1", "2", "3"])
        ax.minorticks_off()
        ax.axvline(1, color="#bbb", lw=1, ls=(0, (4, 3)), zorder=0)
        ax.axhline(0, color="#999", lw=0.8, zorder=0)
        ax.set_xlabel("swings of the fibre direction from one winding to the next")
        if len(result["belts"]) > 1:
            ax.set_title("windings " + " to ".join(map(str, belt["windings"])), fontsize=11, loc="left")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0, 0].set_ylabel("strength (x 10,000)")
    axes[0, 0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(file)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("windings", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--on", metavar="NAME[:FIRST:STOP]")
    ap.add_argument("--places", type=int, default=800)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--marks")
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--json")
    ap.add_argument("--picture")
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    scan = Scan(cfg, 8)
    scan.surface_level = vesdata.ct_level(cfg)
    sets = {t.name: t for t in (next_to.Turns(w, 1.0) for w in a.windings)}
    name, _, band = (a.on or next(iter(sets))).partition(":")
    band = [int(v) for v in band.split(":")] if band else [-(10**6), 10**6]
    if len(band) % 2:
        sys.exit("--on NAME:FIRST:STOP, or NAME:FIRST:STOP:FIRST:STOP...")
    rng, result = np.random.default_rng(a.seed), dict(on=a.on or name, swings=SWINGS.tolist(), belts=[], additional={})
    columns, belt, place, rows = [], [], [], {n: [] for n in sets}

    def show(label, s, e, more):
        at_ = " ".join(f"{1e4 * np.interp(f, SWINGS, s):.0f} +- {1e4 * np.interp(f, SWINGS, e):.0f}," for f in (0.5, 1, 1.5, 2))
        print(f"{label}: strength at 1/2, 1, 1.5 and 2 swings per winding {at_} {more}", flush=True)

    for number, (first, stop) in enumerate(zip(band[::2], band[1::2])):
        new = random_places(sets[name], first, stop, a.places, scan, np.random.default_rng(a.seed), a.threads)
        at, normal, there = np.array([c[0] for c in new]), np.array([c[1] for c in new]), np.array([c[4] for c in new])
        print(f"{len(new)} columns at {len(set(there))} places on the windings of {name}" + (f", {first} to {stop - 1}" if a.on and ":" in a.on else ""), flush=True)
        this = dict(windings=[first, stop - 1], places=len(set(there)), unrollings={})
        result["belts"].append(this)
        for n, t in sets.items():
            crossed = [in_a_row(c) for c in crossings(t, at, normal, scan.base)]
            rows[n] += crossed
            v = [(i, strength(scan.depth, *new[i][2:4], *q)) for i, q in enumerate(crossed) if q]
            v = [(i, s) for i, s in v if s is not None]
            if len(v) < 20:
                print(f"{n}: only {len(v)} columns with {WINDOW} windings in a row")
                continue
            i = [q[0] for q in v]
            s, e, m = mean(np.array([q[1] for q in v]), there[i], rng)
            um = np.median([(d[-1] - d[0]) / (k[-1] - k[0]) for d, k in (crossed[q] for q in i)])
            share = len(v) / len(new)
            this["unrollings"][n] = dict(strength=s.tolist(), error=e.tolist(), places=m, columns=len(v), share=share, um=float(um))
            show(n, s, e, f"{100 * share:.0f} % of the columns, {um:.0f} um from winding to winding")
        place += list(there + len(place))
        belt += [number] * len(new)
        columns += new
    one = next(iter(sets))
    for n in list(sets)[1:]:  # the windings that only one of the two has
        found = additional(scan.depth, [c[2] for c in columns], rows[one], rows[n], np.array(place), np.array(belt), rng)
        result["additional"][n] = {}
        for b, q in found.items():
            where = " to ".join(map(str, result["belts"][b]["windings"]))
            for who, (many, share, error) in q.items():
                mine, other = (one, n) if who == "first" else (n, one)
                result["additional"][n].setdefault(where, {})[mine] = dict(many=many, share=share, error=error)
                s = [f"{v:.2f} +- {e:.2f}" for v, e in zip(share, error)]
                print(f"windings {where}: {many} times {mine} has one that {other} does not have; share that is there {s[0]}, clarity of the fibres {s[1]}")
    if a.marks:
        found, rows = at_marks(a.marks, sets[one], scan, a.places, rng, a.threads), []
        for *c, q, own in found:
            r = in_a_row(own)
            v = r and strength(scan.depth, c[2], c[3], *r)
            if v is not None:
                rows.append((q, v))
        s, e, m = mean(np.array([r[1] for r in rows]), np.array([r[0] for r in rows]), rng)
        result["people"] = dict(strength=s.tolist(), error=e.tolist(), places=m, columns=len(rows))
        show("between marks of people", s, e, f"{m} places")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(result, f, indent=1)
    if a.picture:
        picture(result, a.picture)


if __name__ == "__main__":
    main()
