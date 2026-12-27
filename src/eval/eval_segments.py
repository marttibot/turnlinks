#!/usr/bin/env python3
"""Scores labels against the published segments of a scroll (PHerc1447: 18, PHerc0800: 6, PHerc0211: 1).

    python3 eval_segments.py LABELS.npy [--z Z0 Z1] [--json OUT] [--changes 6]

Meshes are fetched once from the public bucket; only versions on the scan of the label file are used. The label file is
read band by band (150 million points: about 1.2 GB).

- Every connected part of a segment is one surface. The label of the detected sheet under it is taken along the mesh
  normal, and the numbering cut is undone by walking over the mesh grid. A right labelling gives one number per part,
  also over several turns: the raw label then rises by exactly one per turn.
- Usable area: a segment is compared only where it lies on the detected sheets. The mesh is divided into cells of 1.7
  mm; a cell counts when the mesh runs within 0.2 sheet spacings of a detected sheet on at least 75 % of the area around
  it (chance 40 %). This uses the detected points, not their labels. Segments with less than a tenth of their area
  usable are dropped.
- Stretches: the usable area is cut where the mesh passes from one detected sheet to the next (refs.follow). Inside a
  stretch the mesh stays on one sheet, so every change of number there is an error of the labels: "one sheet, one
  number". Between two stretches the number may change rightly; "main number" counts such a change all the same.
- Changes: connected cells off the main number of their stretch, with the place where they begin.
- Segments named by turn: the difference of our numbers between the published meshes w058, w060 and w062 of PHerc1447
  (Sept 2026) must be the difference of their names, whatever our own offset is. Beside it stands the number of detected
  sheets between the meshes, counted without looking at labels.
"""

import argparse
import json
import os
import re
import resource
import sys
import time

import numpy as np
from scipy import ndimage as ni

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import patches as P
import refs as R

CELL_MM, ON_SHEET, COVERED, LEAST = 1.7, 0.75, 0.8, 0.1


def usable_cells(T):
    """Cells of the meshes that lie on detected sheets, judged together with their neighbours in the grid."""
    n = len(T.cell_key)
    w = T.mm2.astype(float)
    hit, on = np.bincount(T.cell, weights=w * T.hit, minlength=n), np.bincount(T.cell, weights=w * T.on, minlength=n)
    area = np.bincount(T.cell, weights=w * T.seen, minlength=n)
    row, col, good = T.cell_key // 10**4 % 10**4, T.cell_key % 10**4, np.zeros(n, bool)
    for p in range(len(T.pieces)):
        k = np.flatnonzero(T.cell_piece == p)
        shape = (int(row[k].max()) + 1, int(col[k].max()) + 1)
        grid = [np.zeros(shape) for _ in range(3)]
        for g, v in zip(grid, (hit, on, area)):
            g[row[k], col[k]] = v[k]
        a, b, c = (ni.convolve(g, np.ones((3, 3)), mode="constant") for g in grid)
        ok = (b >= ON_SHEET * np.maximum(a, 1e-9)) & (a >= COVERED * c) & (a > 0)
        good[k] = ok[row[k], col[k]] & (area[k] > 0)
    return good, area


def changes(T, i, main):
    """Connected cells of stretch i with another number than its main one: step, area and the place where the number
    changes."""
    use = T.stretch == i
    _, cells, number, _ = C.grouped_mode(T.cell[use], T.flat[use], T.mm2[use].astype(float))
    if (number == main).all():
        return []
    row, col = T.cell_key[cells] // 10**4 % 10**4, T.cell_key[cells] % 10**4
    shape = (int(row.max()) + 2, int(col.max()) + 2)
    at, num = np.full(shape, -1), np.full(shape, R.NONE)
    at[row, col], num[row, col] = np.arange(len(cells)), number
    k, w = np.searchsorted(cells, T.cell[use]), T.mm2[use].astype(float)
    area = np.bincount(k, weights=w)
    centre = np.stack([np.bincount(k, weights=w * T.pos[use][:, c]) / area for c in range(3)], 1)
    out = []
    for v in np.unique(number[number != main]):
        lab, n = ni.label(num == v)
        for c in range(1, n + 1):
            m = lab == c
            j = at[m]
            edge, place = np.argwhere(ni.binary_dilation(m) & (num == main)), centre[j[area[j].argmax()]]
            if len(edge):  # halfway between a cell on the main number and this patch
                near = np.argwhere(m)
                place = (
                    centre[at[tuple(edge[0])]] + centre[at[tuple(near[((near - edge[0]) ** 2).sum(1).argmin()])]]
                ) / 2
            out.append(
                dict(
                    step=int(v - main),
                    cm2=round(float(area[j].sum() / 100), 3),
                    at=[int(x) for x in np.round(place)],
                    middle=[int(x) for x in np.round((centre[j] * area[j, None]).sum(0) / area[j].sum())],
                )
            )
    return out


def named_pairs(T, good, planes=32, bins=100):
    """Differences of our numbers between segments that carry a turn number in their name, cell by cell (32 planes by
    1/100 turn, same height and angle on both)."""
    turn = {i: int(m.group(1)) for i, p in enumerate(T.pieces) if (m := re.search(r"\bw(\d{2,3})\b", p["name"]))}
    names, S, out = sorted(set(turn.values())), T.stack_table(), []
    of = np.array([turn.get(i, -1) for i in range(len(T.pieces))])[T.piece]
    where = (
        lambda q: (T.pos[q, 0] // planes).astype(np.int64) * 10**4 + np.floor(T.phi[q] * bins).astype(np.int64) + 5000
    )
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            r, sure = dict(inner=a, outer=b, expected=b - a), np.zeros(0, np.int64)
            if S is not None:  # detected sheets between the two meshes along rays from the inner one
                q = (of[S["a"]] == a) & (of[S["b"]] == b) & np.isfinite(S["sheets"])
                on = q & good[T.cell[S["a"]]] & good[T.cell[S["b"]]]
                for k, m in (("sheets_between", on), ("sheets_between_everywhere", q)):
                    if m.sum() > 20:
                        v, n = np.unique(S["sheets"][m].astype(int), return_counts=True)
                        r[k] = dict(
                            rays=int(m.sum()),
                            **{str(x): round(float(y / m.sum()), 3) for x, y in zip(v, n) if y / m.sum() >= 0.005},
                        )
                if q.any():  # cells where the count confirms the names
                    _, g, m, s = C.grouped_mode(where(S["a"][q]), S["sheets"][q].astype(int), np.ones(q.sum()))
                    sure = g[(m == b - a) & (s >= 0.7)]
            for kind, use in (("confirmed", T.hit), ("usable", T.hit & good[T.cell]), ("all", T.hit)):
                got = []
                for v in (a, b):
                    q = np.flatnonzero(use & (of == v))
                    key = where(q)
                    if kind == "confirmed":
                        q, key = q[np.isin(key, sure)], key[np.isin(key, sure)]
                    _, g, m, _ = (
                        C.grouped_mode(key, T.flat[q], T.mm2[q].astype(float))
                        if len(q)
                        else (0, np.zeros(0, int), np.zeros(0, int), 0)
                    )
                    got.append(
                        (g, m, np.bincount(np.searchsorted(g, key), weights=T.mm2[q]) if len(q) else np.zeros(0))
                    )
                _, x, y = np.intersect1d(got[0][0], got[1][0], return_indices=True)
                if not len(x):
                    continue
                d, w = got[1][1][y] - got[0][1][x], np.minimum(got[0][2][x], got[1][2][y])
                v, k = np.unique(d, return_inverse=True)
                s, o = np.bincount(k, weights=w) / w.sum(), np.argsort(d)
                r[kind] = dict(
                    cm2=round(float(w.sum() / 100), 2),
                    median=int(d[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)]),
                    spread={int(p): round(float(q), 3) for p, q in zip(v, s) if q >= 0.005},
                    agree=round(float(max(s[v == b - a].sum(), s[v == a - b].sum())), 4),
                )
            out.append(r)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("labels"), a.add_argument("--z", type=float, nargs=2), a.add_argument("--json")
    a.add_argument("--changes", type=int, default=6, help="changes to print per segment (all of them go to the json)")
    a.add_argument("--spacing", type=float, default=5.0, help="distance of the samples in label voxels")
    o = a.parse_args()
    t0, log = time.time(), lambda t: print(t, file=sys.stderr, flush=True)
    L = C.open_labels(o.labels)
    if o.z:
        L.z0, L.z1 = max(L.z0, o.z[0]), min(L.z1, o.z[1])
    f = 2**L.scan_level
    T = R.Refs(L.cut, L.voxel_um, 1.0 / f, o.spacing)
    elsewhere, outside = [], []
    for name, g in P.official(L.scroll, L.volume):
        if g is None:
            elsewhere.append(name)
        elif not T.add("official", name, g, L.z0, L.z1, tile=CELL_MM * 1000 / L.voxel_um):
            outside.append(name)
    if not T.pieces:
        sys.exit("no published segment in these planes" + (f"; not on this scan: {elsewhere}" if elsewhere else ""))
    T.finish(probes=12).lay(L, log=log)
    good, cell_area = usable_cells(T)
    T.follow(good[T.cell])
    n = len(T.pieces)
    owner, number, share, size, on = T.stretch_numbers()
    ids = np.unique(T.stretch[T.stretch >= 0])
    _, main_share, main_area, seen = T.main_numbers(T.stretch >= 0)
    _, share_all, judged_all, _ = T.main_numbers()
    names = [p["name"] for p in T.pieces]
    out = dict(
        test="segments",
        scroll=L.scroll,
        labels=os.path.abspath(o.labels),
        z=[L.z0, L.z1],
        voxel_um=L.voxel_um,
        not_on_this_scan=elsewhere,
        outside_these_planes=outside,
        segments=[],
        dropped=[],
    )
    print(
        f"{L.scroll}, planes {L.z0:.0f}-{L.z1:.0f}, {L.count / 1e6:.1f} M points: {len(set(names))} published segments;"
        f" sheets lie {np.nanmedian(T.width) * L.voxel_um:.0f} um apart"
    )
    if elsewhere:
        print("  no version on this scan: " + ", ".join(elsewhere))
    print(f"  {'':42s}                      where the mesh lies on a detected sheet:     one sheet,     main number")
    print(
        f"  {'segment':42s} area cm2  covered   cm2    share  stretches  largest    one number    usable     all  turns"
        "  planes"
    )
    for name in sorted(set(names)):
        k = [i for i in range(n) if names[i] == name]
        area, mine = seen[k].sum(), np.flatnonzero(np.isin(owner, k))
        if area < 0.02:
            continue
        use = size[mine].sum()
        r = dict(
            name=name,
            cm2=round(float(area), 2),
            covered=float(judged_all[k].sum() / area),
            usable=float(use / area),
            usable_cm2=round(float(use), 2),
            parts=len(k),
            turns=float(max(T.pieces[i]["phi"][1] - T.pieces[i]["phi"][0] for i in k)),
            z=[min(T.pieces[i]["z"][0] for i in k), max(T.pieces[i]["z"][1] for i in k)],
            on_main_all=float((share_all[k] * judged_all[k]).sum() / max(judged_all[k].sum(), 1e-9)),
        )
        if r["usable"] < LEAST:
            out["dropped"].append(r)
            continue
        r.update(
            stretches=len(mine),
            largest_cm2=float(size[mine].max()),
            one_number=float((share[mine] * size[mine]).sum() / use),
            on_main=float((main_share[k] * main_area[k]).sum() / max(main_area[k].sum(), 1e-9)),
            numbers=[
                dict(number=int(number[i]), cm2=round(float(size[i]), 3), share=round(float(share[i]), 4))
                for i in mine[np.argsort(-size[mine])][:20]
            ],
        )
        r["changes"] = sorted(
            (c for i in mine for c in changes(T, ids[i], number[i]) if c["cm2"] >= 0.01), key=lambda c: -c["cm2"]
        )
        out["segments"].append(r)
        print(
            f"  {name[:42]:42s} {area:8.2f} {100 * r['covered']:7.1f}% {use:6.2f} {100 * r['usable']:6.1f}%"
            f" {r['stretches']:9d} {r['largest_cm2']:8.2f} {100 * r['one_number']:12.1f}% {100 * r['on_main']:9.1f}%"
            f" {100 * r['on_main_all']:6.1f}% {r['turns']:6.2f}  {r['z'][0]:.0f}-{r['z'][1]:.0f}"
        )
        for c in r["changes"][: o.changes]:
            print(
                f"      number changes by {c['step']:+d} at z {c['at'][0]} y {c['at'][1]} x {c['at'][2]}, for"
                f" {c['cm2']:.2f} cm2 around z {c['middle'][0]} y {c['middle'][1]} x {c['middle'][2]}"
            )
    j = sum(r["usable_cm2"] for r in out["segments"])
    if j:
        mean = lambda k: sum(r[k] * r["usable_cm2"] for r in out["segments"]) / j
        out["all"] = dict(usable_cm2=j, one_number=mean("one_number"), on_main=mean("on_main"))
        print(
            f"  {'all used segments':42s} {'':8s} {'':8s} {j:6.2f} {'':7s} {'':9s} {'':8s}"
            f" {100 * out['all']['one_number']:12.1f}% {100 * out['all']['on_main']:9.1f}%"
        )
    for r in out["dropped"]:
        print(f"  dropped: {r['name']}: only {100 * r['usable']:.0f} % of {r['cm2']:.2f} cm2 lies on detected sheets")
    out["named"] = named_pairs(T, good)
    for r in out["named"]:
        print(f"  w{r['outer']:03d} - w{r['inner']:03d}: the names say {r['expected']}")
        for k, t in (("sheets_between", "both on sheets"), ("sheets_between_everywhere", "everywhere")):
            if k in r:
                print(
                    f"      detected sheets between the meshes, {t}: "
                    + ", ".join(f"{x} on {100 * v:.1f} %" for x, v in r[k].items() if x != "rays")
                    + f" of {r[k]['rays']} rays"
                )
        for k, t in (
            ("confirmed", "where that count confirms the names"),
            ("usable", "where both lie on sheets"),
            ("all", "everywhere"),
        ):
            if k in r:
                q = r[k]
                print(
                    f"      our numbers {t}: median {q['median']:+d}, right on {100 * q['agree']:.1f} % of"
                    f" {q['cm2']:.2f} cm2  {q['spread']}"
                )
    stack = R.stack_report(T, 1.5, 6.0)
    out["stacked"] = stack
    print(f"  {time.time() - t0:.0f} s, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB")
    if o.json:
        with open(o.json, "w") as h:
            json.dump(out, h, indent=1, default=float)


if __name__ == "__main__":
    main()
