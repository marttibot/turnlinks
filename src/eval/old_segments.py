#!/usr/bin/env python3
"""Scroll 1 against its older segments: 2,100 cm2 of sheet that were traced piece by piece in 2023 and in June 2026, long
before the results that are compared here.  Part of TurnLinks, MIT licence.

usage: old_segments.py fetch FOLDER
       old_segments.py score CONFIG FOLDER NAME=RESULT [NAME=RESULT ...] [--json OUT.json]

FOLDER   for 1.2 GB of tifxyz files from the open-data bucket (the segments as laid into the 2.4 um scan by the team)
RESULT   like in handmade.py: OUT/surfaces, or a folder with windings/w+010 ... of a published result

One segment follows one sheet, some of them over several windings. How much of its area lies within 63 um of a winding of the
result, and how much of this has the commonest number of the segment? The number is followed round the core, so it must stay
the same along the whole segment. Every fourth vertex is used, in the planes that TurnLinks covers.
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import tifffile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handmade as H  # noqa: E402

SEGMENTS = H.S3 + "PHercParis4/segments/"
NAMES = """20230702185753 20230929220926 20231005123336 20231007101619 20231012184424 20231016151002 20231022170901 20231031143852
20231106155351 20231210121321 20231221180251 20260602204401-5753_-7 20260602225659-5753_0 20260602230115-20230702185753_v14
20260603005223-5753_-1 20260603024952-5753_-2 20260603042357-5753_-3 20260603145540-5753_-4 20260603185441-5753_-6
20260603190005-5753_-5 20260603193311-5753_-1_copy 20260603222816-20231005123336_v2_flatboi 20260604223808-20231210121321_v8""".split()
EVERY, STEP = 4, 20  # vertices, voxels of the scan from vertex to vertex
PLANES = 1536, 9120  # of the surface level


def fetch(folder):
    def one(name):
        os.makedirs(f"{folder}/{name}", exist_ok=True)
        for a in ("x.tif", "y.tif", "z.tif", "meta.json"):
            data = H.fetch(f"{SEGMENTS}{name}/mesh/{name.split('-')[0]}-on-20260411134726-2.4um.tifxyz/{a}")
            if data is None:
                sys.exit(f"{name}/{a} is not in the bucket any more")
            with open(f"{folder}/{name}/{a}", "wb") as f:
                f.write(data)
        print(name, flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, NAMES))


def load(folder):
    """Points (z y x, voxels of the surface level), rows, columns and number of the segment"""
    points, rows, columns, which = [], [], [], []
    for i, name in enumerate(NAMES):
        x, y, z = (tifffile.imread(f"{folder}/{name}/{a}.tif")[::EVERY, ::EVERY].astype(np.float32) for a in "xyz")
        p = (np.stack([z, y, x], -1) - 3.5) / 8
        r, c = np.nonzero((z > 0) & (p[..., 0] > PLANES[0]) & (p[..., 0] < PLANES[1]))
        points.append(p[r, c])
        rows.append(r)
        columns.append(c)
        which.append(np.full(len(r), i))
    return tuple(np.concatenate(v) for v in (points, rows, columns, which))


def score(a):
    with open(a.config) as f:
        config = json.load(f)
    core, sense = np.array([[c[0], c[-2], c[-1]] for c in config["core"]], float), config["chirality"]
    points, rows, columns, which = load(a.folder)
    cm2 = (STEP * EVERY * 2.4e-4) ** 2
    part, angle = H.follow(which.astype(np.int32), rows.astype(np.int32), columns.astype(np.int32), H.turns_round(core, points), 3)
    _, part = np.unique(part, return_inverse=True)
    print(f"{len(NAMES)} segments, {len(points) * cm2:.0f} cm2")
    out = {}
    for text in a.results:
        name, result = H.open_result(text)
        n = H.sheet_number(result.at(points.astype(np.float32))[0], angle, result.cut, sense)
        near, own = np.isfinite(n), np.full(part.max() + 1, np.nan)
        for p in np.unique(part[near]):
            values, count = np.unique(n[near & (part == p)], return_counts=True)
            own[p] = values[count.argmax()]
        right = near & (n == own[part])
        each = {s: [round(float((which == i).sum() * cm2), 1), float(near[which == i].mean()), float(right[which == i].mean())] for i, s in enumerate(NAMES)}
        out[name] = dict(cm2=len(points) * cm2, near=float(near.mean()), one_number=float(right.sum() / near.sum()), right=float(right.mean()), segments=each)
        print(f"{name}: {100 * near.mean():.1f} % within 63 um of a winding, {100 * right.sum() / near.sum():.1f} % of this on the number of the "
              f"segment; of the whole area {100 * right.mean():.1f} %", flush=True)  # fmt: skip
    print("\n| segment | cm2 | " + " | ".join(out) + " |\n|---|---|" + "---|" * len(out))
    for s in NAMES:
        print(f"| {s} | {next(iter(out.values()))['segments'][s][0]:.0f} | " + " | ".join(f"{100 * o['segments'][s][2]:.0f} %" for o in out.values()) + " |")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    sub.add_parser("fetch").add_argument("folder")
    s = sub.add_parser("score")
    s.add_argument("config")
    s.add_argument("folder")
    s.add_argument("results", nargs="+", metavar="NAME=RESULT")
    s.add_argument("--json")
    a = ap.parse_args()
    fetch(a.folder) if a.what == "fetch" else score(a)


if __name__ == "__main__":
    main()
