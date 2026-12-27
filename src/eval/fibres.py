#!/usr/bin/env python3
"""Do the windings of an unrolling follow the sheets? The papyrus itself tells, without any marks of people.
Part of TurnLinks, MIT licence.

usage: fibres.py CONFIG NAME=WINDINGS[@TRANSFORM.json] [NAME=...] [--places 3000] [--seed 1] [--between]
                 [--json OUT.json] [--picture OUT.png]

WINDINGS   folder with one tifxyz per winding; the last number in a folder's name is its winding, it grows outward
TRANSFORM  only if they are drawn in another scan of the scroll, see next_to.py
--between  with several unrollings: look also at the places between two neighbouring windings of one of them where another
           one counts more windings

A sheet of papyrus has two layers. On its inner side the fibres run along the winding, on its outer side along the
height. So on the way from one winding to the next one the direction of the fibres turns away and comes back exactly once.
At random places, uniform over the area of the windings, the scan is read in layers from one winding to the next one
outward, half a step beyond both ends, in patches of 0.7 mm. In every layer the change of the grey value along the height
and along the winding is measured; their difference, divided by their sum, is the direction of the fibres: +1 = along the
winding, -1 = along the height.

rhythm     How strongly does the direction swing once from winding to winding, in step at all places? A place where no two
           windings can be laid (a hole, a sharp fold) counts as 0. It is 0 if the windings have nothing to do with the
           sheets, and it falls if they lie beside the sheet, leave one out or count one twice.
one, two   The same without regard to where in the sheet the windings lie: how much of the fibre signal runs a quarter of a
           swing ahead of the papyrus density, for one and for two swings from winding to winding. A left out sheet
           shows as "two". About a fifth of "one" shows up as "two" anyway, because the swing is not a pure wave.

The scan has to show single fibres: about 10 um per voxel or finer. How clear the fibres are differs from scroll to scroll.
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import CloughTocher2DInterpolator
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import next_to  # noqa: E402
import vesdata  # noqa: E402
from vz import address  # noqa: E402

LAYERS = np.linspace(-0.5, 1.5, 41)  # 0 = this winding, 1 = the next one
STEP = (LAYERS > -1e-6) & (LAYERS < 1 - 1e-6)
WIDE, VOXEL = 700.0, 10.0  # um: side of a patch, wanted size of a voxel
SHADE, BLUR = 60.0, 5.8  # um: shades wider than this are taken off, finer ones are smoothed
LEAST, MOST = 30.0, 700.0  # um between two windings
REACH = 4  # vertices on either side that make the local surface
COLOURS = ("#1f63c4", "#7a8699", "#e07b39", "#2a9d6f", "#8a5bd0")


class Reader:
    """The scan in layers between two windings"""

    def __init__(self, cfg, threads):
        self.base = vesdata.voxel_um(cfg)
        self.level = max(0, int(round(np.log2(VOXEL / self.base))))
        self.um, self.half = self.base * 2**self.level, (2**self.level - 1) / 2
        self.ct = vesdata.level(address(cfg["ct"]), self.level, threads=threads)
        rows = np.array([[c[0], c[-1], c[-2]] for c in cfg["core"]], float) * 2 ** vesdata.ct_level(cfg)
        self.core = lambda z: np.array([np.interp(z, rows[:, 0], rows[:, i]) for i in (1, 2)])  # y x
        n = int(round(WIDE / self.um))
        self.side = (np.arange(n) - (n - 1) / 2) * self.um / self.base

    def outward(self, points, at):
        """Normal of a piece of surface that points away from the core"""
        n = np.linalg.svd(points - points.mean(0), full_matrices=False)[2][2]
        away = at[1:] - self.core(at[0])
        along = n[1:] @ away
        return n * np.sign(along) if abs(along) > 0.2 * np.linalg.norm(away) else None

    def layers(self, at, normal, here, there):
        """Fibre direction and mean CT value of every layer. here, there: vertices of the two windings around the place"""
        up = np.array([1.0, 0, 0])
        v = up - (up @ normal) * normal
        v /= np.linalg.norm(v)
        u = np.cross(v, normal)
        V, U = np.meshgrid(self.side, self.side, indexing="ij")
        height = []
        for points in (here, there):
            q = points - at
            height.append(CloughTocher2DInterpolator(np.c_[q @ u, q @ v], q @ normal)(U, V))
        way = height[1] - height[0]
        if not np.isfinite(way).all() or way.min() < 0 or not LEAST < np.median(way) * self.base < MOST:
            return None
        h = height[0] + LAYERS[:, None, None] * way
        p = at + U[..., None] * u + V[..., None] * v + h[..., None] * normal
        p = (p - self.half) / 2**self.level
        lo, hi = np.floor(p.min((0, 1, 2))).astype(int) - 1, np.ceil(p.max((0, 1, 2))).astype(int) + 2
        if (lo < 0).any() or np.prod((hi - lo).astype(float)) > 6e7:
            return None
        box = np.asarray(self.ct[lo[0] : hi[0], lo[1] : hi[1], lo[2] : hi[2]]).astype(np.float32)
        grey = ndi.map_coordinates(box, (p - lo).transpose(3, 0, 1, 2), order=1)
        if (grey > 0).mean() < 0.98:  # beyond the edge of the scan
            return None
        fine = grey - ndi.gaussian_filter(grey, (0, SHADE / self.um, SHADE / self.um))
        fine = ndi.gaussian_filter(fine, (0, BLUR / self.um, BLUR / self.um))
        around = ((fine[:, 1:-1, 2:] - fine[:, 1:-1, :-2]) ** 2).mean((1, 2))
        along = ((fine[:, 2:, 1:-1] - fine[:, :-2, 1:-1]) ** 2).mean((1, 2))
        mean = grey.mean((1, 2))
        return (along - around) / (along + around + 1e-3), mean / mean.mean(), float(np.median(way) * self.base)


def block(grid, r, c):
    """Vertices around a vertex; None at a hole or an edge"""
    b = grid[max(0, r - REACH) : r + REACH + 1, max(0, c - REACH) : c + REACH + 1].reshape(-1, 3)
    b = b[np.isfinite(b).all(1)].astype(float)
    return b if len(b) >= 30 else None


def places(turns, reader, many, rng, threads):
    """Reads `many` random places. Returns a list of dicts, and how many places could not be laid."""
    folder = {next_to.number(f): f for f in turns.folders}
    pairs = [k for k in sorted(folder) if k + 1 in folder]
    kept = {}

    def grid(k):
        if k not in kept:
            for old in [q for q in kept if q < k - 1]:
                del kept[old]
            kept[k] = turns.read(folder[k]).astype(np.float32)
        return kept[k]

    size = np.array([np.isfinite(grid(k)[..., 0]).sum() for k in pairs], float)
    kept.clear()
    want = rng.multinomial(many, size / size.sum())
    found = []
    for k, n in zip(pairs, want):
        if not n:
            continue
        here, there = grid(k), grid(k + 1)
        inside, nodes = np.argwhere(np.isfinite(here[..., 0])), np.argwhere(np.isfinite(there[..., 0]))
        if not len(nodes):
            continue
        tree = cKDTree(there[tuple(nodes.T)])

        def one(place):
            r, c = place
            at, a = here[r, c].astype(float), block(here, r, c)
            normal = None if a is None else reader.outward(a, at)
            if normal is None:
                return None
            way = np.arange(5.0, MOST / reader.base, 8.0)
            away, node = tree.query(at + way[:, None] * normal)
            i = int(away.argmin())
            if away[i] * reader.base > 215:
                return None
            b = block(there, *nodes[node[i]])
            q = None if b is None else reader.layers(at, normal, a, b)
            return q and dict(winding=k, at=at, normal=normal, fibres=q[0], papyrus=q[1], um=q[2])

        with ThreadPoolExecutor(threads) as pool:
            found += [p for p in pool.map(one, inside[rng.integers(len(inside), size=n)]) if p]
    return found, many - len(found)


def swing(x, n):
    """Part of the layers from one winding to the next that swings n times; complex"""
    x = np.asarray(x)[..., STEP]
    return 2 * ((x - x.mean(-1, keepdims=True)) * np.exp(-2j * np.pi * n * LAYERS[STEP])).mean(-1)


def ahead(found, n):
    """n swings of the fibre direction, a quarter ahead of the papyrus; one value per place"""
    f, p = (swing([q[a] for q in found], n) for a in ("fibres", "papyrus"))
    return (f * np.conj(p) / (np.abs(p) + 1e-6)).imag


def spread(values, rng):
    """Standard error of the size of a mean, from 400 random samples"""
    return float(np.std([abs(values[rng.integers(len(values), size=len(values))].mean()) for _ in range(400)]))


def report(found, lost, rng):
    once = np.r_[swing([q["fibres"] for q in found], 1), np.zeros(lost)]
    out = dict(places=len(found) + lost, laid=len(found), rhythm=abs(once.mean()), rhythm_error=spread(once, rng))
    out["phase"] = float(-np.angle(once.mean()) / (2 * np.pi))  # where the fibres run along the winding: - = inside of it
    for n, name in ((1, "one"), (2, "two")):
        v = ahead(found, n)
        out[name], out[name + "_error"] = float(v.mean()), float(v.std() / np.sqrt(len(v)))
    out["um"] = float(np.median([q["um"] for q in found]))
    f = np.array([q["fibres"] for q in found])
    out["direction"], out["direction_error"] = f.mean(0).tolist(), (f.std(0) / np.sqrt(len(f))).tolist()
    return out


def more_between(found, turns, base):
    """How many windings of another unrolling lie between the two windings, at every place? -1: it has no windings at the
    two ends, or its count is not clear."""
    at, normal = np.array([q["at"] for q in found]), np.array([q["normal"] for q in found])
    um = np.array([q["um"] for q in found])
    middle, where = at + normal * (um / 2 / base)[:, None], [[] for _ in found]
    for f in turns.folders:
        p = turns.read(f)
        p = p[np.isfinite(p[..., 0])]
        for j, near in enumerate(cKDTree(p).query_ball_point(middle, 600 / base)) if len(p) else ():
            if not near:
                continue
            d = p[near] - at[j]
            h = d @ normal[j]
            side = np.linalg.norm(d - h[:, None] * normal[j], axis=1)
            if side.min() * base < 150:
                where[j].append(h[side.argmin()] * base / um[j])
    out = np.full(len(found), -1)
    for j, s in enumerate(where):
        s = np.sort(s)
        if (np.abs(s) < 0.25).any() and (np.abs(s - 1) < 0.25).any():
            out[j] = ((s >= 0.25) & (s <= 0.75)).sum()
    return out


def picture(results, between, file):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    wide = 2 if between else 1
    fig, axes = plt.subplots(1, wide, figsize=(5.4 * wide + 0.6, 4.6), dpi=160, sharey=True, squeeze=False)
    axes = axes[0]

    def draw(ax, sets, title):
        for label, r, colour in sets:
            y, e = np.array(r["direction"]), np.array(r["direction_error"])
            y = y - y[STEP].mean()
            ax.fill_between(LAYERS, y - e, y + e, color=colour, alpha=0.18, lw=0)
            ax.plot(LAYERS, y, color=colour, lw=2.4, label=label)
        ax.axhline(0, color="#999", lw=0.8, zorder=0)
        for x in (0, 1):
            ax.axvline(x, color="#bbb", lw=1, ls=(0, (4, 3)), zorder=0)
        ax.set_xticks([0, 1], ["winding", "next winding"])
        ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, -0.36))

    draw(axes[0], [(n, r, c) for (n, r), c in zip(results.items(), COLOURS)], "All places")
    if between:
        name, r = max(between.items(), key=lambda t: t[1]["more"]["places"] if "more" in t[1] else 0)
        a, b = name.split(" / ")
        sets = [(f"both count one winding ({r['same']['laid']} places)", r["same"], COLOURS[1])]
        sets.append((f"{b} counts one more ({r['more']['laid']} places)", r["more"], COLOURS[0]))
        draw(axes[1], sets, f"Between two windings of {a}")
    axes[0].set_ylabel("fibres along the height     along the winding")
    fig.tight_layout()
    fig.savefig(file, bbox_inches="tight")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("windings", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--places", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--between", action="store_true")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--json")
    ap.add_argument("--picture")
    a = ap.parse_args()
    with open(a.config) as f:
        reader = Reader(json.load(f), 8)
    sets = [next_to.Turns(t, 1.0) for t in a.windings]
    results, between, read = {}, {}, {}
    for t in sets:
        rng = np.random.default_rng(a.seed)
        found, lost = places(t, reader, a.places, rng, a.threads)
        read[t.name] = found
        r = results[t.name] = report(found, lost, rng)
        print(
            f"{t.name}: rhythm {r['rhythm']:.4f} +- {r['rhythm_error']:.4f}; one swing {r['one']:.4f} +- "
            f"{r['one_error']:.4f}, two {r['two']:.4f} +- {r['two_error']:.4f}; {r['laid']} of {r['places']} places, "
            f"{r['um']:.0f} um from winding to winding",
            flush=True,
        )
    for t in sets if a.between else []:
        for other in sets:
            if other is t:
                continue
            n = more_between(read[t.name], other, reader.base)
            q = between[f"{t.name} / {other.name}"] = {}
            for key, v in (("same", 0), ("more", 1)):
                part = [p for p, m in zip(read[t.name], n) if m == v]
                if len(part) < 30:
                    continue
                r = q[key] = report(part, 0, np.random.default_rng(a.seed))
                print(
                    f"between two windings of {t.name}, {other.name} counts {v} more: {len(part)} places; one swing "
                    f"{r['one']:.4f} +- {r['one_error']:.4f}, two {r['two']:.4f} +- {r['two_error']:.4f}",
                    flush=True,
                )
    if a.json:
        with open(a.json, "w") as f:
            json.dump(dict(layers=LAYERS.tolist(), unrollings=results, between=between), f, indent=1)
    if a.picture:
        picture(results, between if any("more" in b for b in between.values()) else None, a.picture)


if __name__ == "__main__":
    main()
