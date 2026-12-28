#!/usr/bin/env python3
"""Which sheets of ours does another unrolling jump over? A list of places with their coordinates, and outlines for the page.
Part of TurnLinks, MIT licence.

usage: left_out.py CONFIG OURS NAME=WINDINGS[@TRANSFORM.json] [NAME=...] --csv PLACES.csv [--json TOTALS.json]
                   [--constraints CONSTRAINTS.json [--level 0]] [--strips FLAT/strips --outline OUTLINE.json]
                   [--least 0.25] [--near 58] [--only 30:41]

OURS       folder with our windings, one tifxyz each (OUT/surfaces/windings)
WINDINGS   the same of another unrolling; the last number in a folder's name is its winding, it grows outward
TRANSFORM  only if these are drawn in another scan of the scroll, see eval/next_to.py
--least    smallest place in the list, cm2
--near     um: a sheet of ours that is nearer than this to one of their windings is not left out
--only     only these windings of ours, first:last+1
--constraints   a VC3D point-collection file with the places, to look at them or for the next spiral fit: every 5 mm a point
           on the sheet that is left out and one each on the sheet inside and outside of it, with their windings
--level    pyramid level of the scan whose voxels the points of this file are given in
--strips, --outline   outlines of the places on the flattened strips, for roll.py --outline; holes smaller than --least are filled

A place is left out by an unrolling if our surface follows a detected sheet there, and lies between two neighbouring
windings of the unrolling. The list holds the places that the first unrolling leaves out; for every other one it says how
much of the place it leaves out, too. Coordinates are voxels of the scan of CONFIG. The sheet itself is our winding.
"""

import argparse
import csv
import glob
import json
import os
import sys
import warnings

import cv2
import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "eval")]
import next_to  # noqa: E402
import vesdata  # noqa: E402
from tl_marks import points_file  # noqa: E402

SLAB = 5800.0  # um of height that are worked on at a time
REACH, ASIDE = 420.0, 173.0  # um: how far a winding is searched for along the normal, and how far beside it
EVERY = 5.0  # mm from one set of points in the file of constraints to the next
BETWEEN, ON = 1, 2
NONE = -9999  # no winding


def surface(folder):
    """z, y, x of the vertices (nan = no surface), what they rest on, and the direction of the normal of a surface of ours"""
    grid = np.stack([tifffile.imread(f"{folder}/{a}.tif").astype(np.float32) for a in "zyx"], -1)
    support = tifffile.imread(folder + "/support.tif")
    grid[(grid[..., 0] <= 0) | (support == 0)] = np.nan
    return grid, support, vesdata.about(folder).get("normal_outward_sign", 1)


def points_of(turns):
    """All vertices of an unrolling, sorted by height, with the number of their winding"""
    points, numbers = [], []
    for f in turns.folders:
        p = turns.read(f)
        p = p[np.isfinite(p[..., 0])].astype(np.float32)
        points.append(p)
        numbers.append(np.full(len(p), next_to.number(f), np.int16))
    points, numbers = np.concatenate(points), np.concatenate(numbers)
    order = np.argsort(points[:, 0])
    return points[order], numbers[order]


def compare(p, normal, tree, numbers, um, near):
    """For vertices p of ours: ON or BETWEEN two neighbouring windings, the number of the one inside, um / 2 to the nearer one"""
    away, found = tree.query(p, k=32, distance_upper_bound=REACH / um, workers=-1)
    i, j = np.nonzero(np.isfinite(away))
    v = found[i, j]
    along = ((tree.data[v] - p[i]) * normal[i]).sum(1)
    beside = np.sqrt(np.maximum(away[i, j] ** 2 - along**2, 0))
    ok = beside * um < ASIDE
    i, along, number = i[ok], along[ok] * um, numbers[v[ok]]
    way, who = np.full((2, len(p)), np.nan), np.full((2, len(p)), np.nan)  # inside, outside
    on = np.zeros(len(p), bool)
    on[i[np.abs(along) < near]] = True
    for side, some in enumerate((along <= -near, along >= near)):
        q = np.flatnonzero(some)
        q = q[np.argsort(-np.abs(along[q]), kind="stable")]  # the nearest one comes last and stays
        way[side, i[q]], who[side, i[q]] = np.abs(along[q]), number[q]
    kind = np.where(on, ON, 0).astype(np.uint8)
    with np.errstate(invalid="ignore"):
        kind[~on & (who[1] - who[0] == 1)] = BETWEEN
    return kind, np.nan_to_num(who[0], nan=NONE).astype(np.int16), np.nan_to_num(np.fmin(*way) / 2, nan=0).clip(0, 255).astype(np.uint8)


def look(ours, turns, um, near):
    """{winding of ours: (kind, number of their winding inside, um / 2 to the nearer one)} for one other unrolling"""
    points, numbers = points_of(turns)
    result, heights = {}, {}
    for k, folder in ours.items():
        z = tifffile.imread(folder + "/z.tif")
        z = np.where(z > 0, z, np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # rows without a surface
            heights[k] = np.nanmin(z, 1), np.nanmax(z, 1)
        result[k] = np.zeros(z.shape, np.uint8), np.full(z.shape, NONE, np.int16), np.zeros(z.shape, np.uint8)
    low, high = min(np.nanmin(h[0]) for h in heights.values()), points[-1, 0]
    for start in np.arange(low - 1, high, SLAB / um):
        stop, margin = start + SLAB / um, REACH / um
        a, b = np.searchsorted(points[:, 0], [start - margin, stop + margin])
        if b - a < 100:
            continue
        tree = cKDTree(points[a:b])
        for k, folder in ours.items():
            rows = np.flatnonzero((heights[k][1] > start) & (heights[k][0] <= stop))
            if not len(rows):
                continue
            first, last = max(0, rows[0] - 1), rows[-1] + 2
            grid, _, sign = surface(folder)
            grid = grid[first:last]
            normal = np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1)) * sign
            with np.errstate(invalid="ignore"):
                normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9
                r, c = np.nonzero(np.isfinite(normal[..., 0]) & (grid[..., 0] > start) & (grid[..., 0] <= stop))
            if len(r):
                for out, v in zip(result[k], compare(grid[r, c], normal[r, c], tree, numbers[a:b], um, near)):
                    out[first + r, c] = v
        print(f"{turns.name}: up to plane {min(stop, high):.0f}", flush=True)
    return result


def parts(mask):
    """Connected parts of a mask: labels, statistics and centres"""
    n, label, size, centre = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=4)
    return [(j, label, size[j], centre[j]) for j in range(1, n)]


def most(v):
    values, count = np.unique(v[v > NONE], return_counts=True)
    return int(values[count.argmax()]) if len(values) else ""


def spots(here, every):
    """Vertices of a place that lie about `every` steps apart"""
    r, c = np.nonzero(here)
    cell, out = np.stack([r // every, c // every], 1), []
    for v in np.unique(cell, axis=0):
        q = np.flatnonzero((cell == v).all(1))
        if 4 * len(q) >= every**2:
            i = q[np.argmin((r[q] - r[q].mean()) ** 2 + (c[q] - c[q].mean()) ** 2)]
            out.append((int(r[i]), int(c[i])))
    return out


def next_sheet(p, outward, other, um):
    """The point of a neighbouring winding of ours that lies from p in this direction, if a sheet was detected there"""
    grid, support, _ = other
    with np.errstate(invalid="ignore"):
        q = grid[(np.abs(grid - p).max(-1) * um < REACH) & (support == 2)] - p
    along = q @ outward
    beside = np.linalg.norm(q - along[:, None] * outward, axis=1) * um
    ok = (along > 0) & (beside < 140)  # the nearest vertex: the grid has a step of 0.2 mm
    return p + q[ok][np.argmin(beside[ok])] if ok.any() else None


def constraints(rows, ours, um, name, level):
    """Point collections of VC3D: the sheet inside of the place, the place itself and the sheet outside of it"""
    collections, n, full = {}, 0, 0
    for k in sorted({r["winding"] for r in rows}):
        grid, _, sign = surface(ours[k])
        others = [(j, surface(ours[j])) if j in ours else (j, None) for j in (k - 1, k + 1)]
        for place, row in enumerate(rows, 1):
            if row["winding"] != k:
                continue
            for i, (r, c) in enumerate(row["spots"], 1):
                p = grid[r, c]
                down = grid[min(r + 1, len(grid) - 1), c] - grid[max(r - 1, 0), c]
                right = grid[r, min(c + 1, grid.shape[1] - 1)] - grid[r, max(c - 1, 0)]
                normal = np.cross(down, right) * sign
                if not np.isfinite(normal).all() or not normal.any():
                    continue
                normal /= np.linalg.norm(normal)
                found = {k: p}
                for j, other in others:
                    q = next_sheet(p, normal * np.sign(j - k), other, um) if other else None
                    if q is not None:
                        found[j] = q
                if len(found) == 1:
                    continue
                full += len(found) == 3
                points = {}
                for j in sorted(found):
                    n += 1
                    points[str(n)] = dict(p=[round(float((v + 0.5) / 2**level - 0.5), 1) for v in found[j][::-1]], wind_a=float(j))
                collections[str(len(collections) + 1)] = dict(
                    name=f"left_out_by_{name}_{place:03d}_{i}", points=points, metadata=dict(winding_is_absolute=False), color=[1.0, 0.25, 0.1]
                )
    return points_file(collections, um * 2**level, dict(ct=vesdata.about(ours[rows[0]["winding"]]).get("source", ""), voxel_um=um) if rows else None), full


def places(k, folder, found, names, least):
    """The places of one winding of ours that the first unrolling leaves out, and the area of all of them in cm2"""
    grid, support, _ = surface(folder)
    trust = tifffile.imread(folder + "/trust.tif") if os.path.exists(folder + "/trust.tif") else None
    meta = vesdata.about(folder)
    cell = (meta["voxel_size_um"] / meta["scale"][0] / 1e4) ** 2
    sheet = (support == 2) & np.isfinite(grid[..., 0])  # a detected sheet with this number
    left = {n: (found[n][k][0] == BETWEEN) & sheet for n in names}
    area = {n: float(v.sum() * cell) for n, v in left.items()}
    area["all"] = float(np.logical_and.reduce(list(left.values())).sum() * cell)
    first = names[0]
    closed = cv2.morphologyEx(left[first].astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) & np.isfinite(grid[..., 0])
    rows = []
    for j, label, size, centre in parts(closed):
        here = (label == j) & left[first]
        if here.sum() * cell < least:
            continue
        r, c = np.nonzero(here)
        i = np.argmin((r - centre[1]) ** 2 + (c - centre[0]) ** 2)
        z, y, x = grid[r[i], c[i]]
        row = dict(winding=k, cm2=round(float(here.sum() * cell), 2), x=round(float(x)), y=round(float(y)), z=round(float(z)))
        row.update(z_from=round(float(grid[here][:, 0].min())), z_to=round(float(grid[here][:, 0].max())))
        if trust is not None:
            row["trust_percent"] = round(float(trust[here].mean()))
        row["spots"] = spots(here, max(1, round(EVERY * 1000 * meta["scale"][0] / meta["voxel_size_um"]))) or [(int(r[i]), int(c[i]))]
        row["um_to_the_nearer_winding"] = round(2 * float(np.median(found[first][k][2][here])))
        for n in names:
            inside = most(found[n][k][1][here & left[n]])
            row[f"{n}_inside"], row[f"{n}_outside"] = inside, inside + 1 if inside != "" else ""
            if n != first:
                row[f"{n}_leaves_out_percent"] = round(100 * float((here & left[n]).sum() / here.sum()))
        rows.append(row)
    return rows, area


def outlines(strip, ours, left, least):
    """Outlines of the places on a flattened strip, in steps of its grid (column, row); places under `least` cm2 are left out"""
    grid, _, _ = surface(strip)
    meta = vesdata.about(strip)
    points, marks = [], []
    for k in meta["component_winding_ids"]:
        if k in ours:
            g = surface(ours[k])[0]
            ok = np.isfinite(g[..., 0])
            points.append(g[ok])
            marks.append(left[k][ok])
    there = np.isfinite(grid[..., 0])
    mask = np.zeros(there.shape, np.uint8)
    if points:
        _, i = cKDTree(np.concatenate(points)).query(grid[there], workers=-1)
        mask[there] = np.concatenate(marks)[i]
    step = meta["voxel_size_um"] / meta["scale"][0] / 1000  # mm
    width = 2 * int(round(0.5 / step)) + 1  # gaps of up to 1 mm are closed
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width)))
    for value in (1, 0):  # crumbs, then small holes
        for j, label, size, _ in parts(mask == value):
            if size[4] * step**2 < 100 * least:
                mask[label == j] = 1 - value
    fine = 4
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.25 / step)
    soft = cv2.resize(soft, None, fx=fine, fy=fine, interpolation=cv2.INTER_LINEAR)
    lines, _ = cv2.findContours((soft > 0.5).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    lines = [cv2.approxPolyDP(c, 0.5 * fine, True)[:, 0] for c in lines if len(c) > 8]
    return [np.round((c + 0.5) / fine - 0.5, 1).tolist() for c in lines if len(c) > 3]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("ours")
    ap.add_argument("others", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--json")
    ap.add_argument("--constraints")
    ap.add_argument("--level", type=int, default=0)
    ap.add_argument("--strips")
    ap.add_argument("--outline")
    ap.add_argument("--least", type=float, default=0.25)
    ap.add_argument("--near", type=float, default=58)
    ap.add_argument("--only")
    a = ap.parse_args()
    if bool(a.strips) != bool(a.outline):
        sys.exit("--strips and --outline belong together")
    with open(a.config) as f:
        um = vesdata.voxel_um(json.load(f))
    ours = {next_to.number(f): f for f in next_to.folders(a.ours)}
    if a.only:
        first, stop = map(int, a.only.split(":"))
        ours = {k: f for k, f in ours.items() if first <= k < stop}
    others = [next_to.Turns(t, 1.0) for t in a.others]
    names = [t.name for t in others]
    found = {t.name: look(ours, t, um, a.near) for t in others}
    rows, total = [], {}
    for k, folder in ours.items():
        more, area = places(k, folder, found, names, a.least)
        rows += more
        for n, v in area.items():
            total[n] = total.get(n, 0) + v
    rows.sort(key=lambda r: -r["cm2"])
    with open(a.csv, "w", newline="") as f:
        out = csv.DictWriter(f, [n for n in rows[0] if n != "spots"] if rows else ["winding", "cm2"], extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)
    if a.constraints:
        points, full = constraints(rows, ours, um, names[0], a.level)
        with open(a.constraints, "w") as f:
            json.dump(points, f, separators=(",", ":"))
        print(f"{len(points['collections'])} constraints, {full} of them with a point on both neighbours")
    total = {f"left_out_by_{n}_cm2": round(v, 1) for n, v in total.items()}
    total.update(places=len(rows), places_cm2=round(sum(r["cm2"] for r in rows), 1))
    if len(names) > 1:
        total["places_left_out_by_the_second_too"] = sum(r[f"{names[1]}_leaves_out_percent"] >= 50 for r in rows)
    print(json.dumps(total))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(total, f, indent=1)
    if a.outline:
        left = {k: (found[names[0]][k][0] == BETWEEN) & (tifffile.imread(f + "/support.tif") == 2) for k, f in ours.items()}
        drawn = {os.path.basename(s): outlines(s, ours, left, a.least) for s in sorted(glob.glob(a.strips + "/w*"))}
        with open(a.outline, "w") as f:
            json.dump(dict(label=f"Left out by {names[0]}", strips={s: v for s, v in drawn.items() if v}), f, separators=(",", ":"))
        print(f"{sum(map(len, drawn.values()))} outlines on {len(drawn)} strips")


if __name__ == "__main__":
    main()
