#!/usr/bin/env python3
"""How much papyrus lies between one turn of an unrolling and the next?  It should be one sheet, everywhere.
Part of TurnLinks, MIT licence.

usage: papyrus_per_turn.py CONFIG NAME=WINDINGS [NAME=WINDINGS ...] [--planes 3400,4500,5500,6400,7250,8300] [--step 1]
                           [--json OUT.json] [--figure OUT.png] [--shift NAME=TURNS ...]

CONFIG    configuration of the scroll, with "air_level" and "sheet_mass" (src/tl_weigh.py measures them)
WINDINGS  folder with one tifxyz per turn, named w+012, w-003 ... (docs/SURFACES.md); surfaces of any origin
--planes  heights to look at, voxels of the surface level; 44 planes are read at each
--shift   adds a number of turns to the names in the figure, to put unrollings with other names side by side

From every vertex of a turn a line runs along the normal to the next turn. The CT value above air, summed along it, is the
papyrus between the two: half a sheet at either end, and any sheet between them that the unrolling has left out. Lines
count only if there is papyrus on both turns: beyond the rim of the roll and in holes nothing can be missing.
The result is the mean in sheets. It needs no reference and no numbers that are known to be right. It cannot see a sheet
that lies on two turns. The mass of a turn varies by about 10 % within a roll.
"""

import argparse
import glob
import json
import os
import sys

import numba
import numpy as np
import tifffile
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import vesdata  # noqa: E402

DEEP = 44  # planes that are read at every height
FAR = 60.0  # voxels: a next turn further away is not looked at
BESIDE = 9.0  # voxels between a line and the nearest vertex of the next turn
LIGHTEST, HEAVIEST = 19, 127  # above air: this much is papyrus; grains of sand and metal are cut off here
COLOURS = ("#7a8699", "#e07b39", "#1f63c4", "#2a9d6f", "#8a5bd0")


@numba.njit(parallel=True, fastmath=True)
def weigh(ct, low, points, normals, ways, air, most):
    """For every line: sum of the CT value above air, and the lower CT value of its two ends. Mean over 3 x 3 lines."""
    nz, ny, nx = ct.shape
    mass, ends = np.zeros(len(points), np.float32), np.zeros(len(points), np.float32)
    for i in numba.prange(len(points)):
        n0, n1, n2 = normals[i]
        side = np.sqrt(n1 * n1 + n2 * n2) + 1e-9
        e1, e2 = n2 / side, -n1 / side
        f0, f1, f2 = n1 * e2 - n2 * e1, -n0 * e2, n0 * e1
        steps = max(2, int(np.ceil(ways[i] / 0.5)))
        step = ways[i] / steps
        total = first = last = 0.0
        for u in (-4.0, 0.0, 4.0):
            for v in (-4.0, 0.0, 4.0):
                for k in range(steps):
                    t = (k + 0.5) * step
                    z = points[i, 0] + v * f0 + t * n0 - low[0]
                    y = points[i, 1] + u * e1 + v * f1 + t * n1 - low[1]
                    x = points[i, 2] + u * e2 + v * f2 + t * n2 - low[2]
                    a, b, c = int(np.floor(z)), int(np.floor(y)), int(np.floor(x))
                    if a < 0 or b < 0 or c < 0 or a >= nz - 1 or b >= ny - 1 or c >= nx - 1:
                        continue
                    p, q, r = z - a, y - b, x - c
                    here = (1 - p) * (
                        (1 - q) * ((1 - r) * ct[a, b, c] + r * ct[a, b, c + 1])
                        + q * ((1 - r) * ct[a, b + 1, c] + r * ct[a, b + 1, c + 1])
                    ) + p * (
                        (1 - q) * ((1 - r) * ct[a + 1, b, c] + r * ct[a + 1, b, c + 1])
                        + q * ((1 - r) * ct[a + 1, b + 1, c] + r * ct[a + 1, b + 1, c + 1])
                    )
                    if k == 0:
                        first += here / 9
                    if k == steps - 1:
                        last += here / 9
                    if here > 0:
                        total += min(here - air, most) * step / 9
        mass[i], ends[i] = total, min(first, last)
    return mass, ends


def surface(folder, z0, z1, core, to_level):
    """Vertices and outward normals of one turn between two planes, and which of them start a line. None = too few."""
    z = to_level(tifffile.imread(folder + "/z.tif"))
    rows = np.nonzero(((z >= z0 - 12) & (z < z1 + 12)).any(1))[0]
    if len(rows) < 4:
        return None
    rows = slice(max(0, rows[0] - 1), rows[-1] + 2)
    grid = np.stack([z[rows]] + [to_level(tifffile.imread(f"{folder}/{a}.tif")[rows]) for a in "yx"], -1)
    down, along = np.full_like(grid, np.nan), np.full_like(grid, np.nan)
    down[1:-1], along[:, 1:-1] = grid[2:] - grid[:-2], grid[:, 2:] - grid[:, :-2]
    n = np.cross(down, along)
    length = np.linalg.norm(n, axis=-1)
    good = np.isfinite(grid).all(-1) & np.isfinite(length) & (length > 1)
    if good.sum() < 30:
        return None
    p, n = grid[good], n[good] / length[good][:, None]
    outward = np.median(n[:, 1] * (p[:, 1] - core[1]) + n[:, 2] * (p[:, 2] - core[0])) >= 0
    n = n if outward else -n
    return p.astype(np.float32), n.astype(np.float32), (p[:, 0] >= z0 + 3) & (p[:, 0] < z1 - 3)


def to_next(turn, following):
    """Start, direction and length of the lines from one turn to the next."""
    p, n, start = turn
    p, n = p[start], n[start]
    q, m, _ = following
    if len(p) < 30:
        return None
    away, j = cKDTree(q).query(p, distance_upper_bound=FAR)
    found = np.isfinite(away)
    p, n, j = p[found], n[found], j[found]
    lean = (n * m[j]).sum(1)
    way = ((q[j] - p) * m[j]).sum(1) / np.where(np.abs(lean) < 0.5, np.nan, lean)
    beside = np.linalg.norm(p + way[:, None] * n - q[j], axis=1)
    ok = (lean > 0.7) & (way > 0.5) & (way < FAR) & (beside < BESIDE)
    return (p[ok], n[ok], way[ok].astype(np.float32), (1 + lean[ok]) / 2) if ok.sum() >= 20 else None


def measure(cfg, sets, planes, step=1):
    """{name: {plane: {turn: [lines with papyrus on both ends, sum of their mass in sheets]}}}"""
    url, level, _ = vesdata.sources(cfg)
    ct = vesdata.level(url, level, threads=16)
    core = np.array([[c[0], c[-2], c[-1]] for c in cfg["core"]])
    scale = 2.0**level
    to_level = lambda v: np.where(v > 0, (v - (scale - 1) / 2) / scale, np.nan)  # noqa: E731  level 0 -> CT level
    air, sheet = cfg["air_level"], cfg["sheet_mass"]
    result = {name: {} for name in sets}
    for z0 in planes:
        z1 = z0 + DEEP
        if z1 > ct.shape[0]:
            print(f"plane {z0} lies beyond the scan ({ct.shape[0]} planes): left out; --planes takes others")
            continue
        middle = [np.interp((z0 + z1) / 2, core[:, 0], core[:, k]) for k in (1, 2)]
        box = ct[z0:z1]
        if not box.any():
            continue
        full = np.nonzero(box.any(0))
        low = np.array([z0, full[0].min(), full[1].min()], np.float32)
        box = box[:, full[0].min() : full[0].max() + 1, full[1].min() : full[1].max() + 1].copy()
        for name, folder in sets.items():
            recent, rows = {}, {}
            for path in sorted(glob.glob(folder + "/w[+-]*"), key=number):
                k = number(path)
                recent[k] = this = surface(path, z0, z1, middle, to_level)
                inner = recent.pop(k - step, None)
                lines = to_next(inner, this) if inner and this else None
                if lines:
                    p, n, way, lean = lines
                    mass, ends = weigh(box, low, p, n, way, air, HEAVIEST)
                    solid = ends > air + LIGHTEST
                    rows[k - step] = [int(solid.sum()), round(float((mass * lean)[solid].sum() / sheet), 2)]
            result[name][z0] = rows
            print(f"plane {z0}, {name}: " + table(rows), flush=True)
    return result


def number(path):
    return int(os.path.basename(path)[1:])


def add(rows, lo, hi):
    n = sum(r[0] for t, r in rows.items() if lo <= int(t) < hi)
    return n, sum(r[1] for t, r in rows.items() if lo <= int(t) < hi) / max(n, 1)


def table(rows):
    if not rows:
        return "no turns here"
    turns = [int(t) for t in rows]
    parts = [(t, *add(rows, t, t + 10)) for t in range(min(turns) // 10 * 10, max(turns) + 1, 10)]
    return "  ".join(f"{t}..{t + 9}: {m:.2f}" for t, n, m in parts if n > 300)


def together(result):
    """All heights in one."""
    out = {}
    for rows in result.values():
        for t, (n, m) in rows.items():
            a = out.setdefault(int(t), [0, 0.0])
            a[0], a[1] = a[0] + n, a[1] + m
    return out


def draw(result, shifts, scroll, file):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=160)
    ax.axhline(1, color="#999", lw=1, zorder=0)
    smooth = lambda v: np.convolve(v, np.ones(7), "same")  # noqa: E731
    for (name, heights), colour in zip(result.items(), COLOURS):
        rows = together(heights)
        x = np.arange(min(rows), max(rows) + 1)
        n, m = (smooth(np.array([rows.get(t, (0, 0))[k] for t in x], float)) for k in (0, 1))
        seen = n > 0.02 * n.max()
        each = []
        for r in heights.values():
            r = {int(t): v for t, v in r.items()}
            a, b = (smooth(np.array([r.get(t, (0, 0))[k] for t in x], float)) for k in (0, 1))
            each.append(np.where(a > 0.02 * max(a.max(), 1), b / np.maximum(a, 1), np.nan))
        x = x + shifts.get(name, 0)
        if len(each) > 2:
            low, high = np.full(len(x), np.nan), np.full(len(x), np.nan)
            some = np.isfinite(np.array(each)).sum(0) > 1
            low[some], high[some] = np.nanpercentile(np.array(each)[:, some], [10, 90], axis=0)
            ax.fill_between(x, np.where(seen, low, np.nan), np.where(seen, high, np.nan), color=colour, alpha=0.13, lw=0)
        ax.plot(x, np.where(seen, m / np.maximum(n, 1), np.nan), color=colour, lw=2.4, label=name.replace("_", " "))
    ax.set(xlabel="turn, counted from the core outward", ylabel="sheets of papyrus per turn", ylim=(0, 2.2))
    ax.set_yticks([0, 0.5, 1, 1.5, 2])
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc="upper left", ncol=3, fontsize=10.5)
    title = f"{scroll}: how much papyrus lies between one turn and the next?"
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=26)
    text = "Mass in the CT between neighbouring turns, in sheets. One turn should hold one sheet."
    ax.text(0, 1.025, text + (" Bands: the heights." if len(each) > 2 else ""), transform=ax.transAxes, color="#555")
    fig.tight_layout()
    fig.savefig(file)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("windings", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--planes", default="3400,4500,5500,6400,7250,8300")
    ap.add_argument("--step", type=int, default=1, help="compare every turn with the one so many turns further out")
    ap.add_argument("--shift", nargs="*", default=[], metavar="NAME=TURNS")
    ap.add_argument("--json")
    ap.add_argument("--figure")
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    sets = dict(w.split("=", 1) for w in a.windings)
    result = measure(cfg, sets, [int(z) for z in a.planes.split(",")], a.step)
    for name, heights in result.items():
        print(f"all heights, {name}: " + table(together(heights)))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(result, f)
    if a.figure:
        draw(result, {k: float(v) for k, v in (s.split("=") for s in a.shift)}, cfg["scroll"], a.figure)


if __name__ == "__main__":
    main()
