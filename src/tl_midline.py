#!/usr/bin/env python3
"""The middle line of a scroll that is pressed flat, from the numbers of a first run.  Part of TurnLinks, MIT licence.

usage: tl_midline.py RUN CONFIG.json OUT.json [--every 96]

One core point in every plane is enough as long as the cross-section is more or less round. In a flat scroll the sheets of
the upper and of the lower half run side by side along a middle line, far to the left and right of the core. Which side of
a sheet points outward changes at this line, and with one point the program can only guess where it lies.

RUN is a first run with this one point (CONFIG.json); away from the middle line its numbers are right. Rays go across the
flat direction. On every ray the middle line lies where as many sheets of the upper as of the lower half lie between it and
an outer winding, which both halves have. OUT.json is the configuration with a chain of points along this line in every row
of `core`. The last point of a row is the core as before, so the numbers begin at the same place. Then number again:
`turnlinks.py run OUT.json NEW_RUN`.
"""

import argparse
import json
import os
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tl_live

STEP = 40.0  # voxels from one ray to the next
ONE = 2.2  # voxels: pieces that lie closer together belong to one sheet
AT = np.array([-1, -0.8, -0.62, -0.45, -0.3, -0.16, 0, 0.16, 0.3, 0.45, 0.62, 0.8, 1])  # points of the chain, as parts of the way from the core to the two ends


def sheets_on(ray, place, normal, number, along, across):
    """The sheets that cross a ray: how far across, their number, and whether their outer side points that way (+1 or -1)"""
    way = place - ray
    side, slope = way @ along, normal @ across
    some = (np.abs(side) < 14) & (np.abs(slope) > 0.35)
    t = (way[some] @ across) + side[some] * (normal[some] @ along) / slope[some]
    k, out = number[some], np.sign(slope[some])
    order = np.argsort(t)
    parts = np.split(order, np.flatnonzero(np.diff(t[order]) > ONE) + 1) if len(order) else []
    return np.array([(np.median(t[p]), np.median(k[p]), np.sign(out[p].sum())) for p in parts]).reshape(-1, 3)


def middle(sheets, windings):
    """Where the middle line crosses this ray, by every outer winding that lies on both sides of it"""
    t, k, out = sheets.T
    found = []
    for one in windings:
        before, after = np.flatnonzero((out < 0) & (abs(k - one) <= 1)), np.flatnonzero((out > 0) & (abs(k - one) <= 1))
        if len(before) and len(after) and before.max() + 2 < after.min():
            inside = t[before.max() + 1 : after.min()]
            found.append(np.median(inside))
    return found


def plane(live, z, windings):
    """The core, the flat direction, and points on the middle line of one plane: (along, across), counted from the core"""
    q = live.chunk(live.near(z))
    some = (np.abs(q["place"][:, 0] - z) < 20) & (q["support"] > 0.3)
    place, normal = q["place"][some, 1:].astype(float), q["normal"][some, 1:].astype(float)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)
    number = np.asarray(live.number[q["node"][some]]) - live.steps(q["angle"][some])
    core = np.array([np.interp(z, live.core[:, 0], live.core[:, i]) for i in (2, 1)])
    if len(place) < 500:
        return core, None, []
    along = np.linalg.eigh(np.cov(place.T))[1][:, 1]
    along *= np.sign(along[1]) or 1
    across, rows = np.array([along[1], -along[0]]), []
    ends = np.percentile((place - core) @ along, [0.2, 99.8])
    for s in np.arange(np.ceil(ends[0] / STEP), ends[1] / STEP) * STEP:
        found = middle(sheets_on(core + s * along, place, normal, number, along, across), windings)
        if found and np.subtract(*np.percentile(found, [80, 20])) < 16:
            rows.append((s, np.median(found)))
    return core, along, np.array(rows).reshape(-1, 2)


def chain(rows):
    """Points at fixed parts of the way to either end; not a number where no ray is near"""
    out, low, high = np.full((len(AT), 2), np.nan), rows[:, 0].min(), rows[:, 0].max()
    for i, f in enumerate(AT):
        s = -f * low if f < 0 else f * high
        near = np.abs(rows[:, 0] - s) < 2.3 * STEP
        out[i] = s, np.median(rows[near, 1]) if near.sum() > 1 else np.nan
    out[AT == 0] = 0
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("--every", type=int, default=96, help="planes from one row to the next")
    a = ap.parse_args()
    live = tl_live.Numbered(a.run)
    low, high = np.percentile(live.number[::100], [0.1, 99.9])
    windings = np.arange(low + 0.3 * (high - low), high, 3)
    heights, chains, flat, bare = [], [], [], []
    for z in range(live.about["z0"] + 36, live.about["z1"] - 30, a.every):
        core, along, rows = plane(live, float(z), windings)
        if len(rows) >= 8 and rows[:, 0].min() < 0 < rows[:, 0].max():
            heights.append(float(z))
            chains.append(chain(rows))
            flat.append((core, along))
        else:
            bare.append(float(z))
    if len(heights) < 3:
        sys.exit("no middle line found: is this scroll flat, and has the run numbered most of it?")
    chains = np.array(chains)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # nothing found in five rows
        smooth = np.array([np.nanmedian(chains[max(0, i - 2) : i + 3], axis=0) for i in range(len(chains))])
    for i in range(len(AT)):  # what is still open comes from the rows above and below
        for j in range(2):
            there = np.isfinite(smooth[:, i, j])
            smooth[:, i, j] = np.interp(heights, np.array(heights)[there], smooth[there, i, j]) if there.any() else 0
    smooth[:, AT == 0] = 0
    out = []
    for z, points, (core, along) in zip(heights, smooth, flat):
        across = np.array([along[1], -along[0]])
        yx = core + points[:, :1] * along + points[:, 1:] * across
        out.append([z] + [round(float(v), 1) for y, x in [*yx, core] for v in (x, y)])
    for row in live.core.tolist():  # above, below and between, where no middle line was found: the core alone
        if any(abs(row[0] - z) <= a.every / 2 for z in bare) or not heights[0] - a.every / 2 < row[0] < heights[-1] + a.every / 2:
            out.append([row[0]] + row[1:] * (len(AT) + 1))
    out.sort()
    with open(a.config) as f:
        config = json.load(f)
    config["core"] = out
    with open(a.out, "w") as f:
        json.dump(config, f)
    half = np.median([p[-1, 0] - p[0, 0] for p in smooth]) * live.unit / 1000
    print(f"{len(out)} rows with {len(AT) + 1} points each, {len(heights)} with a middle line; it is {half:.0f} mm long: {a.out}")


if __name__ == "__main__":
    main()
