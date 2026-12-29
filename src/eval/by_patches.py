#!/usr/bin/env python3
"""Patches of single sheets, on the closed windings of any unrolling.  Part of TurnLinks, MIT licence.

    python3 by_patches.py RUN PATCHES [...] NAME=WINDINGS [...] [--planes A:B] [--within 63] [--chance] [--interval] [--json OUT.json]

RUN: a run or a config of the scroll (its axis, its scan, which way it turns). PATCHES: archives (.zip) or folders of tifxyz patches
in voxels of the full scan, for example SCROLL_s2.zip of sheetvote. WINDINGS: a folder with one tifxyz folder per winding, for a
run OUT/surfaces/windings; @UM at its end gives the voxel size of its positions, where the files do not say it. --planes: voxels of
the surface level, as in the run; without it all planes of the run but 0.2 mm at either end.

A patch is a piece of one sheet. A place on it lies on the winding whose surface is nearest along the normal of that surface, within
63 um (--within). In pressed parts a second winding can be as near as that, too; the program says how often. All unrollings are
asked at the same places, those where every one of them has a surface:

one winding   the area on the commonest winding of every patch, added up, as a share of the area of all patches. A patch that the
              planes or a gap cut into parts counts part by part. This says whether the numbers hold together, not whether they are
              right: one number for the whole scroll would get 100 %. So look at the next one, too
touching      where two patches lie only 86 to 144 um apart there is no room for a sheet between them, so they should be one
              winding apart. The same winding: one was lost there. Two or more: one was put in
far           two places on one patch, 10 to 15 mm apart: how often do they lie on the same winding?

--chance moves every patch by 0.1 to 0.6 mm, towards the core or away from it, and asks again: so much comes out on any surface that
runs about as the sheets do. --interval gives 95 % intervals for the first share, and for its difference to that of the unrolling
which is named last: the patches are drawn again 1,000 times.

A patch can be wrong itself. And patches and unrollings that come from one surface prediction can be wrong at the same places."""

import argparse
import glob
import io
import json
import os
import sys
import zipfile

import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import handmade as H
import vesdata
from tifxyz import areas
from windings import SLAB, Windings, beside, unit_of

HIGH, SIDE = 63.36, 14.0  # um, voxels: how near a surface must be along its normal, and a sample of it beside the place (if there is a hole)
TOUCH, FAR, MOVE = (86.4, 144.0), (10.0, 15.0), (0.09, 0.56)  # um between two sheets that touch; mm; mm that --chance moves a patch
END = 12  # planes at either end of a run that are left out


def patches(source, low, high, um):
    """Of every patch that reaches into these planes (voxels of the full scan): its positions z y x, NaN where it has no vertex, and its cm2"""
    if os.path.isdir(source):
        names, read = glob.glob(source + "/**/z.tif", recursive=True), lambda n: open(n, "rb").read() if os.path.exists(n) else b"{}"
    else:
        box = zipfile.ZipFile(source)
        held = set(box.namelist())
        names, read = [n for n in held if n.endswith("z.tif")], lambda n: box.read(n) if n in held else b"{}"
    for n in sorted(names):
        z = tifffile.imread(io.BytesIO(read(n)))
        if ((z > max(low, 0)) & (z < high)).any():
            y, x = (tifffile.imread(io.BytesIO(read(n[:-5] + c + ".tif"))) for c in "yx")
            there = (z > 0) & (y > 0) & (x > 0)
            cm2 = json.loads(read(n[:-5] + "meta.json")).get("area_cm2") or areas(x, y, z, there).sum() * (um / 1e4) ** 2
            yield np.where(there[..., None], np.stack([z, y, x], -1).astype(float), np.nan), cm2


def vertices(sources, about, low, high):
    """The vertices of all patches between two planes of the run: position z y x, normal (0: not known), patch, row, column, cm2"""
    per, um, out = 2 ** vesdata.ct_level(about), vesdata.voxel_um(about), []
    for g, cm2 in (q for s in sources for q in patches(s, low * per, high * per, um)):
        there, normal = np.isfinite(g[..., 0]), np.zeros(g.shape)
        if min(there.shape) > 1:
            normal = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
            normal = np.nan_to_num(normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9))
        p = (g + 0.5) / per - 0.5
        i, j = np.nonzero(there & (p[..., 0] >= low) & (p[..., 0] < high))
        if len(i) >= 5 and cm2 > 0:
            out.append([*(v[i, j].astype(np.float32) for v in (p, normal)), *(np.broadcast_to(np.int32(v), len(i)) for v in (len(out), i, j)), np.full(len(i), cm2 / there.sum())])
    if not out:
        sys.exit("no patch reaches into these planes")
    return [np.concatenate(v) for v in zip(*out)]


def turns_at(w, points, high):
    """The turns from the first winding to the surface on which a place lies, counted along the sheet; NaN: no surface. And whether a second
    winding is within the distance, too"""
    out, two, z = np.full(len(points), np.nan), np.zeros(len(points), bool), points[:, 0]
    for low in np.arange(z.min(), z.max() + 1, SLAB):
        some = np.flatnonzero((z >= low) & (z < low + SLAB))
        w.close = beside(points[some]) if len(some) else None
        sheets = w.near(low - 8, low + SLAB + 8) if len(some) else None
        if sheets is None:
            continue
        at, normal, number = sheets
        tree, begin = cKDTree(at), w.way(at.astype(float))
        for q in np.array_split(some, len(some) // 100000 + 1):
            d, k = tree.query(points[q], k=min(24, len(at)), distance_upper_bound=np.hypot(SIDE, high) + 1.5)
            there, k, way = np.isfinite(d), np.where(np.isfinite(d), k, 0), w.way(points[q].astype(float))
            to = points[q][:, None] - at[k]
            h = np.abs((to * normal[k]).sum(2))
            side = np.sqrt(np.maximum((to * to).sum(2) - h * h, 0))
            cost = np.where(there & (side < SIDE) & (h < high), h + 0.05 * side, np.inf)
            turns = number[k] + np.round(begin[k] - way[:, None]) + way[:, None]  # beside the seam the sheet may lie on its other side
            row, best = np.arange(len(q)), cost.argmin(1)
            out[q] = np.where(np.isfinite(cost[row, best]), turns[row, best], np.nan)
            two[q] = (np.isfinite(cost) & (np.abs(turns - turns[row, best][:, None]) > 0.5)).any(1)
    return out, two


def touching(points, normals, patch, unit):
    """For every third vertex the nearest one of another patch that touches this one: pairs of indices"""
    known, out = np.flatnonzero(normals.any(1)), [np.zeros((0, 2), int)]
    here, tree = known[np.random.default_rng(0).random(len(known)) < 1 / 3], cKDTree(points[known])
    for q in np.array_split(here, len(here) // 50000 + 1):
        d, k = tree.query(points[q], k=min(48, len(known)), distance_upper_bound=TOUCH[1] / unit + 3)
        ok, k = np.isfinite(d), known[np.where(np.isfinite(d), k, 0)]
        way, level = points[k] - points[q][:, None], (normals[k] * normals[q][:, None]).sum(2)
        n = normals[q][:, None] + np.where(level < 0, -1, 1)[..., None] * normals[k]
        h = np.abs((way * n).sum(2)) / np.maximum(np.linalg.norm(n, axis=2), 1e-9)
        side = np.sqrt(np.maximum((way * way).sum(2) - h * h, 0))
        ok &= (np.abs(level) > 0.85) & (side < 110 / unit) & (h > TOUCH[0] / unit) & (h < TOUCH[1] / unit) & (patch[k] != patch[q][:, None])
        cost, row = np.where(ok, h + 0.02 * side, np.inf), np.arange(len(q))
        m = cost.argmin(1)
        out.append(np.stack([q, k[row, m]], 1)[np.isfinite(cost[row, m])])
    return np.concatenate(out)


def far_apart(points, part, unit, most=200000):
    """Pairs of vertices of one part, 10 to 15 mm apart, drawn at random"""
    rng, order, out = np.random.default_rng(3), np.argsort(part, kind="stable"), [np.zeros((0, 2), int)]
    first = np.searchsorted(part[order], np.arange(part.max() + 2))
    for _ in range(40):
        i = rng.integers(0, len(part), 400000)
        a, b = first[part[i]], first[part[i] + 1]
        j = order[(a + rng.random(len(i)) * (b - a)).astype(np.int64)]
        d = np.linalg.norm(points[i] - points[j], axis=1) * unit / 1000
        out.append(np.stack([i, j], 1)[(d >= FAR[0]) & (d <= FAR[1])])
        if sum(map(len, out)) >= most:
            break
    return np.concatenate(out)[:most]


def moved(points, patch, core, unit):
    """Every patch moved as a whole, on the line from the core through its middle"""
    rng, z = np.random.default_rng(1), points[:, 0]
    out = points[:, 1:] - np.stack([np.interp(z, core[:, 0], core[:, i]) for i in (2, 1)], 1)
    middle = np.stack([np.bincount(patch, v) for v in out.T], 1)
    middle *= (rng.uniform(*MOVE, len(middle)) * rng.choice((-1, 1), len(middle)) * 1000 / unit / np.maximum(np.linalg.norm(middle, axis=1), 1e-9))[:, None]
    return np.c_[points[:, 0], points[:, 1:] + middle[patch]].astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("what", nargs="+", metavar="PATCHES or NAME=WINDINGS")
    ap.add_argument("--planes", metavar="A:B")
    ap.add_argument("--within", type=float, default=HIGH, metavar="UM")
    ap.add_argument("--chance", action="store_true")
    ap.add_argument("--interval", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    unrollings, sources = [q.split("=", 1) for q in a.what if "=" in q], [q for q in a.what if "=" not in q]
    if not unrollings or not sources:
        ap.error("name one or more archives or folders of patches, and one or more unrollings as NAME=WINDINGS")
    with open(a.run + "/run.json" if os.path.isdir(a.run) else a.run) as f:
        about = json.load(f)
    low, high = map(int, a.planes.split(":")) if a.planes else (about.get("z0", 0) + END, about.get("z1", 10**6) - END)
    unit, core = unit_of(about), np.array([[c[0], c[-2], c[-1]] for c in about["core"]], float)
    points, normals, patch, row, column, cm2 = vertices(sources, about, low, high)
    part, angle = H.follow(patch, row, column, about["chirality"] * H.turns_round(core, points), 1)
    part = np.unique(part, return_inverse=True)[1]
    turns, level, chance, out = {}, {}, {}, dict(planes=[low, high], within_um=a.within, patches=int(patch[-1]) + 1, cm2=float(cm2.sum()), unrollings={})
    of = lambda m: float(cm2[m].sum() / cm2.sum())
    for name, folder in unrollings:
        w = Windings(folder, about)
        turns[name], two = turns_at(w, points, a.within / unit)
        level[name] = np.round(turns[name] - angle + w.u.seam)  # less the way along the patch: a whole number, the same all over a sheet
        if a.chance:
            chance[name] = np.round(turns_at(w, moved(points, patch, core, unit), a.within / unit)[0] - angle + w.u.seam)
        here = int(sum(np.count_nonzero((x[..., 0] >= low) & (x[..., 0] < high)) > 3 for _, x, _ in w.sheets))
        r = out["unrollings"][name] = dict(windings=here, has_a_surface=of(np.isfinite(turns[name])), second_winding_within=of(two))
        print(f"{name}: {here} windings, a surface at {100 * r['has_a_surface']:.1f} % of the area, within the distance a second one at {100 * r['second_winding_within']:.1f} %", flush=True)
    both = np.isfinite(sum(level.values()))
    out["all_have_a_surface"] = of(both)
    print(f"{out['patches']:,} patches, {out['cm2']:,.0f} cm2 between the planes {low} and {high}; all have a surface at {100 * of(both):.1f} % of this")

    def one_winding(n):
        share, _, area = H.shares(part, cm2, n)
        return share * area, area

    def share(right, area):
        """And the 95 % interval, the parts of the patches drawn again"""
        i = np.random.default_rng(5).integers(0, len(area), (1000, len(area))) if a.interval else []
        return [float(right.sum() / area.sum()), *map(float, np.percentile([right[k].sum() / area[k].sum() for k in i], (2.5, 97.5)) if a.interval else ())]

    right, touch, far = {k: one_winding(np.where(both, n, np.nan)) for k, n in level.items()}, touching(points, normals, patch, unit), far_apart(points, part, unit)
    last, say = unrollings[-1][0], lambda v: f"{100 * v:.1f} %"
    print(f"\n{'':16s}{'one winding':30s}{'by chance':12s}{'touching: one apart, same, more':35s}far: the same")
    for name in level:
        r = out["unrollings"][name]
        r["one_winding"] = share(*right[name])
        rise = np.abs(np.round(np.diff(np.where(both, turns[name], np.nan)[touch])))
        same = np.diff(np.where(both, level[name], np.nan)[far])
        rise, same = rise[np.isfinite(rise)], same[np.isfinite(same)] == 0
        r["touching"] = dict(pairs=len(rise), one_apart=float(np.mean(rise == 1)), same=float(np.mean(rise == 0)), more=float(np.mean(rise > 1))) if len(rise) else None
        r["far"] = dict(pairs=len(same), same=float(same.mean())) if len(same) else None
        r["chance"] = share(*one_winding(chance[name]))[0] if a.chance else None
        one = say(r["one_winding"][0]) + (" ({:.1f} to {:.1f})".format(*(100 * v for v in r["one_winding"][1:])) if a.interval else "")
        three = ", ".join(map(say, list(r["touching"].values())[1:])) if r["touching"] else "-"
        print(f"{name:16s}{one:30s}{say(r['chance']) if a.chance else '-':12s}{three:35s}{say(r['far']['same']) if r['far'] else '-'}")
    for name in level if a.interval else ():
        if name != last:
            r = out["unrollings"][name]["more_than_" + last] = share(right[name][0] - right[last][0], right[last][1])
            print("{}: {:+.1f} points more on one winding than {} (95 %: {:+.1f} to {:+.1f})".format(name, 100 * r[0], last, *(100 * v for v in r[1:])))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
