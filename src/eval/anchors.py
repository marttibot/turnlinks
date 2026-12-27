#!/usr/bin/env python3
"""PHerc0332: the count of turns against the team's winding anchors.  Part of TurnLinks, MIT licence.

    python3 anchors.py NAME=RESULT ... [--rays NAME=STORE[@FROM:TO] ...] [--beside 8] [--json OUT.json]

For PHerc0332 the team publishes 24,452 points on papyrus fibres that people have traced by hand, each with the number of
its winding, counted through the whole scroll (anchors/ of the public benchmark data). They are made for its spiral fit.

RESULT is the folder of a run, or a folder with one tifxyz per turn (as in handmade.py). One constant is free for the whole
scroll: the commonest difference. Then: on how many anchors is the number right, on how many is it one off, and how many
turns are lost (-) or too many (+) on the way from the core to the rim?

--rays asks stores of rays for the spiral fit, as rays.py does for Scroll 1: a ray that passes two anchors of different
fibres says how many sheets lie between them. All stores are asked at the same pairs of anchors. @FROM:TO takes only
the rays of which the middle lies between these planes of the scan at 9.6 um, @!FROM:TO only the others.
"""

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import handmade
import rays
from eval_0332 import BASE, DATA

SPANS = ((1, 1), (2, 3), (4, 7), (8, 99), (1, 99))
RINGS = ((8, 15), (16, 23), (24, 31), (32, 39), (40, 47), (48, 55), (56, 63))


def load():
    """Positions (z y x, voxels of the surface level), windings (they grow along the sheet) and fibres of the anchors"""
    points, winding, fibre = [], [], []
    for part in ("held", "train"):
        name = f"anchors_{part}_records.json"
        with open(C.cached(f"{BASE}anchors/{name}", f"{DATA}/{name}")) as f:
            for q in json.load(f):
                points.append(q["p"])
                winding.append(q["w_cont"])
                fibre.append(q["source_fiber"])
    return handmade.to_voxels(points), np.array(winding), np.array(fibre)


def offsets(result, points, winding):
    """Turns too many (+) or too few (-) at every anchor, NaN without a number; one constant for all."""
    folder = result.folder if isinstance(result, handmade.Run) else None
    with open(folder + "/run.json" if folder else os.path.join(C.HERE, "..", "..", "configs", "PHerc0332.json")) as f:
        run = json.load(f)
    core, sense = np.array([[c[0], c[-2], c[-1]] for c in run["core"]], float), run["chirality"]
    number, _ = result.at(points.astype(np.float32))
    way = np.mod(handmade.turns_round(core, points) - result.cut / 360, 1)  # part of a turn since the cut
    apart = np.where(number == handmade.NONE, np.nan, number + sense * way) - winding
    ok = np.isfinite(apart)
    part = np.angle(np.exp(2j * np.pi * apart[ok]).mean()) / (2 * np.pi)
    whole = np.round(apart - part)
    values, count = np.unique(whole[ok], return_counts=True)
    return whole - values[count.argmax()]


def test_result(off, winding):
    ok = np.isfinite(off)
    out = {
        "anchors": len(off),
        "with_number": float(ok.mean()),
        "right": float((off[ok] == 0).mean()),
        "within_one": float((np.abs(off[ok]) <= 1).mean()),
        "by_winding": {},  # first winding: [anchors, median of the turns too many, share that is right, within one]
    }
    for a, b in RINGS:
        q = off[ok & (winding >= a) & (winding < b + 1)]
        if len(q) >= 30:
            out["by_winding"][f"{a}-{b}"] = [len(q), float(np.median(q)), float((q == 0).mean()), float((np.abs(q) <= 1).mean())]
    return out


def open_rays(text):
    folder, _, planes = text.partition("@")
    o, d, first, last, t, level, turn = rays.load(folder)
    if planes:
        low, high = (float(v) for v in planes.lstrip("!").split(":"))
        z = 2 * (o[:, 0] + (t[first] + t[last - 1]) / 2 * d[:, 0]) + 0.5
        keep = ((z >= low) & (z < high)) != planes.startswith("!")
        o, d, first, last, turn = o[keep], d[keep], first[keep], last[keep], turn[keep]
    return o, d, first, last, t, level, turn


def test_rays(stores, points, winding, fibre, beside):
    lines, found = [("anchors", points, winding)], {}
    for name, store in stores.items():
        pairs = rays.count(store, lines, beside)
        found[name] = {k: v for k, v in pairs.items() if fibre[k[1]] != fibre[k[2]]}
    names, pairs = list(found), sorted(set.intersection(*(set(v) for v in found.values())))
    apart = np.array([abs(winding[j] - winding[i]) for _, i, j in pairs])
    ok = (np.abs(apart - np.round(apart)) < 0.12) & (apart > 0.5)  # nearly the same angle round the core
    pairs, truth = [p for p, q in zip(pairs, ok) if q], np.round(apart[ok])
    value = np.array([[found[n][p][0] for n in names] for p in pairs])
    right = np.abs(value - truth[:, None]) < 0.5
    out = {"pairs": len(pairs), "stores": {n: len(stores[n][0]) for n in names}, "spans": {}}
    for a, b in SPANS:
        m = (truth >= a) & (truth <= b)
        if m.sum() >= 10:
            out["spans"][f"{a}-{b}"] = {
                "pairs": int(m.sum()),
                "right": dict(zip(names, map(float, right[m].mean(0)))),
                "counted": dict(zip(names, map(float, value[m].sum(0) / truth[m].sum()))),  # 1 = as many as people
            }
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="*", metavar="NAME=RESULT")
    ap.add_argument("--rays", nargs="+", default=[], metavar="NAME=STORE")
    ap.add_argument("--beside", type=float, default=8.0, help="voxels between an anchor and a ray (19.2 um each)")
    ap.add_argument("--json")
    a = ap.parse_args()
    points, winding, fibre = load()
    out = {"results": {}}
    for text in a.results:
        name, result = handmade.open_result(text)
        r = out["results"][name] = test_result(offsets(result, points, winding), winding)
        print(
            f"{name}: {100 * r['with_number']:.1f} % of {r['anchors']:,} anchors have a number; it is right on "
            f"{100 * r['right']:.1f} %, right or one off on {100 * r['within_one']:.1f} %"
        )
        for ring, (n, median, right, one) in r["by_winding"].items():
            print(f"  windings {ring}: {n:5d} anchors, {median:+.0f} turns, right {100 * right:.0f} %, within one {100 * one:.0f} %")
    if a.rays:
        stores = {n: open_rays(f) for n, f in (q.split("=", 1) for q in a.rays)}
        r = out["rays"] = test_rays(stores, points, winding, fibre, a.beside)
        print(f"{r['pairs']} pairs of anchors that rays of every store pass; share of right counts (turns counted / turns by people)")
        print("windings apart".ljust(16) + "pairs".rjust(7) + "".join(n.rjust(20) for n in stores))
        for span, v in r["spans"].items():
            row = (f"{100 * v['right'][n]:.1f} % ({v['counted'][n]:.2f})".rjust(20) for n in stores)
            print(span.replace("1-99", "all").replace("8-99", "8 or more").ljust(16) + str(v["pairs"]).rjust(7) + "".join(row))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
