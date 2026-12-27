#!/usr/bin/env python3
"""Two unrollings of one scroll next to each other. It needs no reference.  Part of TurnLinks, MIT licence.

usage: next_to.py CONFIG A=TURNS B=TURNS[@TRANSFORM.json] [--planes 12] [--turns 100:136] [--json OUT.json]
                  [--picture OUT.jpg [--at PLANE]]

TURNS      folder with one tifxyz per turn. The last number in a folder's name is the number of its turn, it grows outward
TRANSFORM  only if the turns are drawn in another scan of the scroll: the published registration, which takes a place in the
           scan of CONFIG to that scan (key "transformation_matrix", 3 x 4)
--planes   how many planes, spread evenly over the height that both have, or the planes themselves: 900,2000,3100
--turns    "numbers" and "between" only for these turns of B, first:last+1
--picture  the turns of B in one plane, coloured by the difference between the two numbers

papyrus    How much of the papyrus has a turn within 75 um? How much of the turns lies on papyrus?
numbers    Where both have a turn at the same place (58 um), how much do their numbers differ? Along one turn of B the difference
           should stay what it is, and it should be the same at the core and at the rim.
between    From every point of a turn of B to the nearest point of its next turn outward: how many turns more than B does A count
           there, does the surface prediction show a sheet between the two, and how much papyrus lies between them? (Only if both
           ends are on turns of A too.)
"""

import argparse
import glob
import json
import os
import re
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import vesdata  # noqa: E402
from vz import address  # noqa: E402

NEAR, BESIDE, SAME, TWICE = 75.0, 19.3, 58.0, 28.0  # um: a turn near papyrus, beside it; two turns at one place, too close
GAP = 25.0  # voxels: a turn with a longer step between two columns is open there
STEP = 0.5  # voxels between two points of a turn
CLEAR = 2.5  # voxels: a sheet between two turns is at least so far from both
SUPPORT = 2  # value of support.tif on a detected sheet with this number (docs/SURFACES.md)


def number(path):
    return int(re.findall(r"\d+", os.path.basename(path))[-1]) * (-1 if re.search(r"-\d+$", os.path.basename(path)) else 1)


def end(radius):
    """The radius at the very end of a turn, from its last columns; nan if there are too few"""
    known = np.flatnonzero(np.isfinite(radius))
    return np.polyval(np.polyfit(known, radius[known], 1), 0) if len(known) > 5 else np.nan


def folders(root):
    found = [os.path.dirname(f) for f in glob.glob(root + "/*/x.tif")]
    if not found:
        sys.exit(f"no tifxyz folders in {root}")
    return sorted(found, key=number)


class Turns:
    """One unrolling: where its turns cross some planes, with the winding number of every point."""

    def __init__(self, text, scale):
        self.name, rest = text.split("=", 1)
        root, _, transform = rest.partition("@")
        self.folders, self.scale, self.matrix = folders(root), scale, None
        if transform:
            with open(transform) as f:
                self.matrix = np.array(json.load(f)["transformation_matrix"], float)
        self.lines = {}

    def read(self, folder):
        """The turn in voxels of the CT level: z, y, x; nan = nothing there"""
        x, y, z = (tifffile.imread(f"{folder}/{a}.tif").astype(np.float64) for a in "xyz")
        there, p = z > 0, np.stack([x, y, z], -1)
        if self.matrix is not None:
            p = (p - self.matrix[:, 3]) @ np.linalg.inv(self.matrix[:, :3]).T
        p[~there] = np.nan
        return (p[..., ::-1] - (self.scale - 1) / 2) / self.scale

    def height(self):
        """Lowest and highest plane that most turns reach"""
        heights = [self.read(f)[..., 0] for f in self.folders[:: max(1, len(self.folders) // 12)]]
        ends = [(np.nanmin(z), np.nanmax(z)) for z in heights if np.isfinite(z).any()]
        return np.percentile([e[0] for e in ends], 20), np.percentile([e[1] for e in ends], 80)

    def cut(self, planes, core, chirality=0):
        """Fills self.lines: {plane: [(turn, y x of every column, support)]}, and finds out how the winding number runs."""
        begins, senses = [], []
        for f in self.folders:
            p, k = self.read(f), number(f)
            support = tifffile.imread(f + "/support.tif") if os.path.exists(f + "/support.tif") else None
            for plane in planes:
                side = p[..., 0] - plane
                with np.errstate(invalid="ignore"):
                    crosses = (side[:-1] <= 0) != (side[1:] <= 0)
                row, column = np.nonzero(crosses & np.isfinite(side[:-1]) & np.isfinite(side[1:]))
                column, first = np.unique(column, return_index=True)
                if len(column) < 20:
                    continue
                row = row[first]
                t = (side[row, column] / (side[row, column] - side[row + 1, column]))[:, None]
                line, rests = np.full((p.shape[1], 2), np.nan), np.zeros(p.shape[1], int)
                line[column] = (p[row, column] * (1 - t) + p[row + 1, column] * t)[:, 1:]
                if support is not None:
                    rests[column] = np.minimum(support[row, column], support[row + 1, column])
                self.lines.setdefault(plane, []).append((k, line, rests))
                way = line[column] - core(plane)
                angle = np.unwrap(np.arctan2(way[:, 0], way[:, 1])) / (2 * np.pi)
                senses.append(np.sign(angle[-1] - angle[0]))
                begins.append(np.exp(2j * np.pi * (angle[0] - senses[-1] * column[0] / (p.shape[1] - 1))))
        self.sense, begins = 1 if np.sum(senses) >= 0 else -1, np.array(begins)
        self.begin = np.arctan2(np.median(begins.imag), np.median(begins.real)) / (2 * np.pi)
        if chirality:  # the sense in which the sheet runs outward is known: does the angle grow along the columns?
            self.outward = chirality * self.sense
            return
        # else: does a turn end at the radius where the next one outward begins, or where the next one inward begins?
        meet = {1: [], -1: []}
        for plane, lines in self.lines.items():
            ends = {k: [end(np.hypot(*(part - core(plane)).T)) for part in (line[:12], line[:-13:-1])] for k, line, _ in lines}
            for k, (_, last) in ends.items():
                for way in meet:
                    if k + way in ends:
                        meet[way].append(abs(last - ends[k + way][0]))
        if not np.isfinite(meet[1]).any() or not np.isfinite(meet[-1]).any():
            sys.exit(f'{self.name}: which way do the numbers grow? Add "chirality" to the configuration (docs/USAGE.md)')
        self.outward = 1 if np.nanmedian(meet[1]) <= np.nanmedian(meet[-1]) else -1

    def points(self, plane, core):
        """Points along all turns in a plane: y x, turn, winding number with its fraction, support"""
        out = []
        for k, line, rests in self.lines.get(plane, []):
            way = line - core(plane)
            angle = (np.arctan2(way[:, 0], way[:, 1]) / (2 * np.pi) - self.begin) * self.sense
            known = np.flatnonzero(np.isfinite(angle))
            if not len(known):
                continue
            # followed from column to column. A torn turn may begin or end anywhere between the two ends of a whole one, at 0 and 1
            path = np.unwrap(angle[known], period=1)
            a, long = path[0] % 1, path[-1] - path[0]
            a = min((a, a - 1), key=lambda v: max(0, -v) + max(0, v + long - 1))
            angle[known] = path - path[0] + a
            wind = k + angle if self.outward > 0 else k + 1 - angle
            far = np.hypot(*np.diff(line, axis=0).T)
            for i in np.flatnonzero(far < GAP):
                n = max(1, int(np.ceil(far[i] / STEP)))
                w = np.arange(n)[:, None] / n
                p = line[i] * (1 - w) + line[i + 1] * w
                out.append(np.c_[p, np.full(n, k), wind[i] * (1 - w) + wind[i + 1] * w, np.full(n, min(rests[i], rests[i + 1]))])
        return np.concatenate(out) if out else np.zeros((0, 5))


def papyrus_of(picture):
    """Papyrus in a CT plane: brighter than the Otsu level, without the crumbs around the roll"""
    level, _ = cv2.threshold(picture[picture > 0].reshape(1, -1).astype(np.uint8), 0, 255, cv2.THRESH_OTSU)
    papyrus = picture > level
    lumps, _ = ndi.label(ndi.binary_dilation(papyrus, iterations=4))
    size = np.bincount(lumps.ravel())
    size[0] = 0
    return papyrus & (size > 0.02 * size.max())[lumps]


def cover(papyrus, points, um, t):
    """Adds the measures of the papyrus in one plane to t"""
    at = tuple(np.clip(np.rint(points[:, :2]).astype(int), 0, np.array(papyrus.shape) - 1).T)
    empty = np.ones(papyrus.shape, bool)
    empty[at] = False
    beside = ndi.distance_transform_edt(~papyrus)[at] * um
    away, other = cKDTree(points[:, :2]).query(points[::7, :2], k=24, distance_upper_bound=TWICE / um)
    turn = np.append(points[:, 2], np.nan)
    close = np.isfinite(away) & (turn[other] != points[::7, 2:3])
    sums = dict(papyrus=papyrus.sum(), near=(ndi.distance_transform_edt(empty)[papyrus] * um <= NEAR).sum(), points=len(points))
    sums.update(on=(beside == 0).sum(), beside=(beside <= BESIDE).sum(), looked=len(close), twice=close.any(1).sum())
    sums.update(turns=len(np.unique(points[:, 2])), planes=1)
    for k, v in sums.items():
        t[k] = t.get(k, 0) + int(v)


def between(b, shift, ct, seen, cfg, rows):
    """From the points of one turn of B to its next turn. b: points of B; shift: number of A - number of B at the points of
    B, nan where A has no turn there"""
    for k in np.unique(b[:, 2]):
        i, j = np.flatnonzero(b[:, 2] == k)[::8], np.flatnonzero(b[:, 2] == k + 1)
        if not len(i) or not len(j):
            continue
        way, q = cKDTree(b[j, :2]).query(b[i, :2], distance_upper_bound=40)
        ok = np.isfinite(way) & (way > 2)
        i, j, way = i[ok], j[q[ok]], way[ok]
        more = shift[j] - shift[i]
        ok = np.isfinite(more)
        i, j, way, more = i[ok], j[ok], way[ok], more[ok]
        if not len(i):
            continue
        t = np.linspace(0, 1, 121)
        line = [(b[i, c][:, None] * (1 - t) + b[j, c][:, None] * t).astype(np.float32) for c in (0, 1)]
        sheet = ndi.map_coordinates(seen, line, order=0) & (np.minimum(t, 1 - t) * way[:, None] >= CLEAR)
        runs = (np.diff(np.pad(sheet, ((0, 0), (1, 0))).astype(np.int8), axis=1) == 1).sum(1)
        mass = np.full(len(i), np.nan)
        if cfg.get("sheet_mass"):
            mass = np.maximum(ndi.map_coordinates(ct, line, order=1) - cfg["air_level"], 0).mean(1) * way / cfg["sheet_mass"]
        rows.append(np.c_[np.full(len(i), k), more, runs, mass].astype(np.float32))


def draw(ct, b, shift, file, size=1300):
    ys, xs = b[:, 0], b[:, 1]
    y0, x0, y1, x1 = ys.min() - 30, xs.min() - 30, ys.max() + 30, xs.max() + 30
    f = size / max(y1 - y0, x1 - x0)
    part = ct[max(0, int(y0)) : int(y1), max(0, int(x0)) : int(x1)]
    lo, hi = np.percentile(part[part > 0], [3, 99.7])
    grey = cv2.resize(np.clip((part - lo) / (hi - lo), 0, 1), None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA)
    out = np.repeat((grey.clip(0, 1) * 120)[..., None], 3, 2).astype(np.uint8)
    known, count = np.unique(shift[np.isfinite(shift)], return_counts=True)
    known = known[count > 0.004 * count.sum()]
    hue = lambda v: cv2.cvtColor(np.uint8([[[int(v * 53) % 180, 225, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]  # noqa: E731
    at = np.rint((b[:, :2] - [max(0, int(y0)), max(0, int(x0))]) * f).astype(int)
    for v in [np.nan, *known]:
        m = np.isnan(shift) if np.isnan(v) else shift == v
        for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1)):
            y, x = (at[m] + [dy, dx]).T
            ok = (y >= 0) & (x >= 0) & (y < out.shape[0]) & (x < out.shape[1])
            out[y[ok], x[ok]] = (90, 90, 90) if np.isnan(v) else hue(v)
    for i, v in enumerate(known):
        cv2.rectangle(out, (10 + 46 * i, 8), (50 + 46 * i, 30), tuple(map(int, hue(v))), -1)
        cv2.putText(out, f"{int(v):+d}", (13 + 46 * i, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(file, out, [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("sets", nargs=2, metavar="NAME=TURNS")
    ap.add_argument("--planes", default="12")
    ap.add_argument("--turns")
    ap.add_argument("--json")
    ap.add_argument("--picture")
    ap.add_argument("--at", type=int, help="plane of the picture, else the middle one")
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    url, level, _ = vesdata.sources(cfg)
    ct, um = vesdata.level(url, level, threads=8), vesdata.voxel_um(cfg) * 2**level
    rows = np.array([[c[0], c[-1], c[-2]] for c in cfg["core"]], float)
    core = lambda z: np.array([np.interp(z, rows[:, 0], rows[:, c]) for c in (1, 2)])  # noqa: E731
    A, B = (Turns(s, 2.0**level) for s in a.sets)
    if "," in a.planes:
        planes = [int(z) for z in a.planes.split(",")]
    else:
        ends = [s.height() for s in (A, B)]
        planes = [int(z) for z in np.linspace(max(e[0] for e in ends), min(e[1] for e in ends), int(a.planes) + 2)[1:-1]]
    for s in (A, B):
        s.cut(sorted({*planes, *([a.at] if a.at else [])}), core, cfg.get("chirality", 0))
    print(f"planes {planes}")
    prediction = vesdata.level(address(cfg["surface"]), cfg["level"], threads=8)
    sums, places, gaps = {A.name: {}, B.name: {}, A.name + ", detected": {}}, [], []
    fraction = zero = None
    for plane in sorted({*planes, *([a.at] if a.at else [])}):
        picture = np.asarray(ct[plane : plane + 1])[0].astype(np.float32)
        p, q = A.points(plane, core), B.points(plane, core)
        if not len(p) or not len(q):
            continue
        away, i = cKDTree(p[:, :2]).query(q[:, :2], distance_upper_bound=SAME / um)
        both = np.isfinite(away)
        shift = np.where(both, p[np.minimum(i, len(p) - 1), 3] - q[:, 3], np.nan)
        if fraction is None:  # the two begin their turns at different angles
            fraction = np.angle(np.nanmean(np.exp(2j * np.pi * shift))) / (2 * np.pi)
        whole = np.round(shift - fraction)
        whole[np.abs(shift - fraction - whole) > 0.3] = np.nan
        if zero is None and np.isfinite(whole).any():  # the difference at the core counts as 0
            inner = whole[(q[:, 2] <= np.percentile(q[:, 2], 10)) & np.isfinite(whole)]
            v, n = np.unique(inner if len(inner) else whole[np.isfinite(whole)], return_counts=True)
            zero = v[n.argmax()]
        whole -= zero or 0
        if a.picture and plane == (a.at or planes[len(planes) // 2]):
            draw(picture, q, whole, a.picture)
        if plane not in planes:
            continue
        papyrus = papyrus_of(picture)
        for name, pts in ((A.name, p), (B.name, q), (A.name + ", detected", p[p[:, 4] >= SUPPORT])):
            if len(pts):
                cover(papyrus, pts, um, sums[name])
        if a.turns:
            first, last = map(int, a.turns.split(":"))
            kept = (q[:, 2] >= first) & (q[:, 2] < last)
            q, whole = q[kept], whole[kept]
        places.append(np.c_[np.full(len(q), plane), q[:, 2], whole][::3].astype(np.float32))
        shown = np.asarray(prediction[plane : plane + 1])[0] > 0
        between(q, whole, picture, shown, cfg, gaps)
        print(f"plane {plane}: {len(np.unique(p[:, 2]))} and {len(np.unique(q[:, 2]))} turns, the same place on {100 * both.mean():.0f} %", flush=True)
    out = dict(planes=planes, papyrus={k: v for k, v in sums.items() if v})
    share = lambda x, y: 100 * x / max(y, 1)  # noqa: E731
    for name, t in out["papyrus"].items():
        text = f"{name}: papyrus with a turn within {NEAR:.0f} um {share(t['near'], t['papyrus']):.1f} %; turns on papyrus {share(t['on'], t['points']):.1f} %, or one voxel beside it "
        text += f"{share(t['beside'], t['points']):.1f} %; within {TWICE:.0f} um of another turn {share(t['twice'], t['looked']):.1f} %; "
        print(text + f"{t['points'] * STEP * um / 1e6 / t['planes']:.2f} m and {t['turns'] / t['planes']:.0f} turns per plane")
    R = np.concatenate(places)
    known = R[np.isfinite(R[:, 2])]
    turns, most, kept = {}, 0, []
    for plane, k in np.unique(known[:, :2], axis=0):
        v, n = np.unique(known[(known[:, 0] == plane) & (known[:, 1] == k), 2], return_counts=True)
        most += n.max()
        kept.append((k, v[n.argmax()], n.sum()))
    kept = np.array(kept)
    for k in np.unique(kept[:, 0]):
        m = kept[:, 0] == k
        order = np.argsort(kept[m, 1])
        turns[int(k)] = float(kept[m, 1][order][np.searchsorted(np.cumsum(kept[m, 2][order]), kept[m, 2].sum() / 2)])
    n = max(1, len(turns) // 10)
    first, last = (np.median([turns[k] for k in ks]) for ks in (sorted(turns)[:n], sorted(turns)[-n:]))
    out["turns"] = a.turns or "all"
    out["numbers"] = dict(same_place=len(known) / len(R), same_difference=most / len(known), more_from_core_to_rim=float(last - first), by_turn=turns)
    print(f"both have a turn at the same place on {share(len(known), len(R)):.1f} % of {B.name}; there the difference of the numbers is the commonest one of the turn in its plane on {share(most, len(known)):.1f} %")
    print(f"from the core to the rim {A.name} counts {last - first:+.0f} turns more than {B.name}")
    G = np.concatenate(gaps) if gaps else np.zeros((0, 4))
    out["between"] = {}
    for v in range(-1, 4):
        g = G[G[:, 1] == v]
        if len(g) >= 0.002 * len(G) and len(g):
            out["between"][v] = dict(share=len(g) / len(G), sheet_seen=float((g[:, 2] > 0).mean()), papyrus=float(np.nanmedian(g[:, 3])))
            print(f"between two neighbouring turns of {B.name}, {A.name} counts {v:+d}: {share(len(g), len(G)):.1f} % of the places; a sheet is predicted between them on {100 * (g[:, 2] > 0).mean():.0f} %; papyrus there, in sheets: {np.nanmedian(g[:, 3]):.2f}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
