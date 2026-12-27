#!/usr/bin/env python3
"""Rays that count sheets, against the lines on which people counted them.  Part of TurnLinks, MIT licence.

    python3 rays.py MARKS NAME=STORE ... [--beside 14] [--json OUT.json]
                    [--papyrus CONFIG] [--planes 4500,5500,6400,7250,8300] [--shift NAME=TURNS]

A STORE is a folder of rays for the team's spiral fit ("winding_inference_crossings"): that of the neural winding model,
published with the data set of the fit of PHercParis4 (NAME=team reads it from the public server), or one of tl_rays.py.
MARKS is the folder of handmade.py.

Two marks on one hand-made line lie some sheets apart. Where a ray passes both of them, it says how many sheets it counts
between them: the level of the ray is read next to every mark, between its crossings if need be. More than one ray
there: the median counts. A store is right if its count is less than half a sheet off. Every store is asked at the same
pairs of marks.

--papyrus asks the CT as well, at some heights: how much papyrus lies on the rays for every sheet that they count? It should
be one sheet. More means that they jump over sheets there. (Numbers of a run with the count by mass were made with this
measure. For them it is no independent test.) The table goes by turns, --shift adds a number to
the turns of a store, to put two of them side by side. CONFIG needs "air_level" and "sheet_mass".
"""

import argparse
import io
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
import handmade
from common import fetch

KEYS = ("ray_origin_zyx", "ray_step_zyx", "crossing_offsets", "crossing_t", "crossing_level", "seed_winding")
GROUPS = ((1, 1), (2, 3), (4, 7), (8, 99))


def load(folder):
    """origins, steps, first and last crossing of every ray, position and level of the crossings, turn of the seeds;
    in voxels of the run"""
    if folder == "team":
        folder = handmade.INPUTS + "winding_inference"
    here = os.path.isdir(folder)
    get = (lambda p: open(p, "rb").read()) if here else fetch
    manifest, parts, n = json.loads(get(folder + "/manifest.json")), [], 0
    if manifest.get("source_attributes", {}).get("level", 2) != 2:
        sys.exit(f"{folder}: the marks of PHercParis4 are in voxels of level 2; make the rays with --level 2")
    for shard in manifest["shards"]:
        a = []
        for k in KEYS:
            path = f"{folder}/{shard['name']}/{shard['arrays'][k]['file']}"
            a.append(np.load(path if here else io.BytesIO(fetch(path))))
        parts.append((a[0], a[1], a[2][:-1] + n, a[2][1:] + n, a[3], a[4], a[5]))
        n += a[2][-1]
    o, d, *rest = (np.concatenate(q) for q in zip(*parts))
    return (o + 0.5) / 2 - 0.5, d / 2, *rest


def count(store, lines, beside):
    """{(line, mark, mark): (sheets between them, turn of the inner one)}"""
    o, d, first, last, t, level, turn = store
    middle = o + ((t[first] + t[last - 1]) / 2)[:, None] * d
    half = (t[last - 1] - t[first]).max() / 2 * np.linalg.norm(d[0])
    tree, out = cKDTree(middle), {}
    for k, (_, p, _) in enumerate(lines):
        seen = {}
        for i, near in enumerate(tree.query_ball_point(p, half + beside)):
            if not near:
                continue
            j = np.array(near)
            size = np.linalg.norm(d[j], axis=1)
            at = ((p[i] - o[j]) * d[j]).sum(1) / size**2
            off = np.linalg.norm(p[i] - o[j] - at[:, None] * d[j], axis=1)
            ok = (off < beside) & (at >= t[first[j]]) & (at <= t[last[j] - 1])
            for r, s in zip(j[ok], at[ok]):
                x = slice(first[r], last[r])
                seen.setdefault(r, []).append((i, np.interp(s, t[x], level[x])))
        for r, marks in seen.items():
            for a in range(len(marks)):
                for b in range(a + 1, len(marks)):
                    key = (k, marks[a][0], marks[b][0])
                    x, y = marks[a][1], marks[b][1]
                    out.setdefault(key, []).append((abs(y - x), turn[r] + min(x, y)))
    return {k: tuple(np.median(v, axis=0)) for k, v in out.items()}


def papyrus(stores, config, planes, shift):
    """{store: {first turn of 15: [steps, sheets of papyrus per step]}}"""
    import papyrus_per_turn as weights
    import vesdata

    with open(config) as f:
        cfg = json.load(f)
    air, sheet = cfg["air_level"], cfg["sheet_mass"]
    url, level, _ = vesdata.sources(cfg)
    ct, rows = vesdata.level(url, level, threads=16), {n: [] for n in stores}
    for z0 in planes:
        z1 = z0 + weights.DEEP
        box = ct[z0:z1] if z1 <= ct.shape[0] else np.zeros(1)
        if not box.any():
            print(f"no papyrus in plane {z0}: left out; --planes takes others")
            continue
        full = np.nonzero(box.any(0))
        low = np.array([z0, full[0].min(), full[1].min()], np.float32)
        box = box[:, full[0].min() : full[0].max() + 1, full[1].min() : full[1].max() + 1].copy()
        for name, (o, d, first, last, t, lev, turn) in stores.items():
            ends = o[:, 0] + t[first] * d[:, 0], o[:, 0] + t[last - 1] * d[:, 0]
            r = np.flatnonzero((np.minimum(*ends) > z0 + 4) & (np.maximum(*ends) < z1 - 5))
            n = last[r] - first[r]
            at = np.repeat(first[r] - np.r_[0, np.cumsum(n)[:-1]], n) + np.arange(n.sum())
            r = np.repeat(r, n)
            i = np.flatnonzero(r[1:] == r[:-1])
            a, b, r = at[i], at[i + 1], r[i]
            size = np.linalg.norm(d[r], axis=1)
            way = ((t[b] - t[a]) * size).astype(np.float32)
            p, u = (o[r] + t[a][:, None] * d[r]).astype(np.float32), (d[r] / size[:, None]).astype(np.float32)
            ok = (way > 0.3) & (way < weights.FAR)
            mass, there = weights.weigh(box, low, p[ok], u[ok], way[ok], air, weights.HEAVIEST)
            on = there > air  # papyrus at both ends
            rows[name].append(np.c_[turn[r[ok]] + lev[a[ok]], (lev[b] - lev[a])[ok], mass / sheet][on])
    out = {}
    for name, x in rows.items():
        x, out[name] = np.concatenate(x) if x else np.zeros((0, 3)), {}
        for g in np.unique((x[:, 0] + shift.get(name, 0)) // 15 * 15):
            m = (x[:, 0] + shift.get(name, 0)) // 15 * 15 == g
            if m.sum() >= 300:
                out[name][int(g)] = [int(m.sum()), float(x[m, 2].sum() / x[m, 1].sum())]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("marks")
    ap.add_argument("stores", nargs="+")
    ap.add_argument("--beside", type=float, default=14.0, help="voxels between a mark and a ray (19.2 um each)")
    ap.add_argument("--papyrus", metavar="CONFIG")
    ap.add_argument("--planes", default="4500,5500,6400,7250,8300")
    ap.add_argument("--shift", action="append", default=[], metavar="NAME=TURNS")
    ap.add_argument("--json")
    a = ap.parse_args()
    lines, found, facts, stores = handmade.load_lines(a.marks), {}, {}, {}
    for q in a.stores:
        name, folder = q.split("=", 1)
        store = load(folder)
        found[name], stores[name] = count(store, lines, a.beside), store if a.papyrus else None
        facts[name] = {"rays": len(store[0]), "crossings": len(store[4]), "pairs": len(found[name])}
        print(f"{name}: {facts[name]['rays']} rays, {facts[name]['crossings']} crossings, {len(found[name])} pairs of marks")
    names, out = list(found), {"stores": facts, "spans": {}}
    pairs = sorted(set.intersection(*(set(v) for v in found.values())))
    truth = np.array([lines[k][2][j] - lines[k][2][i] for k, i, j in pairs])
    value = np.array([[found[n][p][0] for n in names] for p in pairs])
    right = np.abs(value - truth[:, None]) < 0.5
    print(f"{len(pairs)} pairs on {len({p[0] for p in pairs})} lines; right in % of the pairs")
    print("sheets apart".ljust(16) + "pairs".rjust(8) + "".join(n.rjust(12) for n in names))
    for lo, hi in GROUPS + ((2, 99),):
        m = (truth >= lo) & (truth <= hi)
        if m.any():
            row = [round(float(x) * 100, 1) for x in right[m].mean(0)]
            label = str(lo) if lo == hi else (f"{lo} or more" if hi == 99 else f"{lo} to {hi}")
            out["spans"][label] = {"pairs": int(m.sum()), **dict(zip(names, row))}
            print(label.ljust(16) + str(m.sum()).rjust(8) + "".join(f"{x:.1f}".rjust(12) for x in row))
    shift = {q.split("=")[0]: int(q.split("=")[1]) for q in a.shift}
    turn = np.array([found[names[-1]][p][1] for p in pairs]) + shift.get(names[-1], 0)  # after the last store
    out["by_turn"] = {}
    print("2 or more, by the turn of the inner mark")
    for g in np.unique(turn // 15 * 15):
        m = (truth >= 2) & (turn // 15 * 15 == g)
        if m.sum() >= 50:
            row = [round(float(x) * 100, 1) for x in right[m].mean(0)]
            out["by_turn"][int(g)] = {"pairs": int(m.sum()), **dict(zip(names, row))}
            print(f"{g:.0f} to {g + 14:.0f}".ljust(16) + str(m.sum()).rjust(8) + "".join(f"{x:.1f}".rjust(12) for x in row))
    if len(names) == 2:
        m = truth >= 2
        same = np.abs(value[:, 0] - value[:, 1]) < 0.5
        both, apart = right[m & same].mean(0), right[m & ~same].mean(0)
        out["same_count"] = {"share": float(same[m].mean()), "right": float(both[0])}
        out["other_count"] = {"right": dict(zip(names, map(float, apart)))}
        print(
            f"2 or more: both count the same on {same[m].mean() * 100:.1f} %, and {both[0] * 100:.1f} % of these are right; "
            f"of the others {names[0]} has {apart[0] * 100:.1f} % right, {names[1]} {apart[1] * 100:.1f} %"
        )
    if a.papyrus:
        out["papyrus"] = papyrus(stores, a.papyrus, [int(z) for z in a.planes.split(",")], shift)
        print("sheets of papyrus for every sheet that is counted (1 = right)")
        print("turns".ljust(16) + "".join(n.rjust(12) for n in names))
        for g in sorted(set.union(*(set(v) for v in out["papyrus"].values()))):
            row = [out["papyrus"][n].get(g) for n in names]
            print(f"{g} to {g + 14}".ljust(16) + "".join((f"{v[1]:.2f}" if v else "-").rjust(12) for v in row))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
