#!/usr/bin/env python3
"""Dense winding constraints for the team's spiral fit: a store of rays across the sheets, in the format of its neural
winding inference.  Part of TurnLinks, MIT licence.

usage: tl_rays.py RUN FOLDER [--level N] [--turns 3] [--spacing 0.58] [--reach 1.8] [--conf 950] [--z0 A] [--z1 B]

The spiral fit of the Vesuvius Challenge team (villa, spiral-fitting, dense_spacing_mode "winding_model") learns how many
turns lie between two points from rays: straight lines across the sheets with the places where they cross a sheet and a
count that goes up by one from sheet to sheet. The team makes them with a neural network, on GPUs, along an earlier fit.
This program writes the same kind of folder from the turn numbers of a run, for a whole scroll in a minute or two. Its path
belongs under "winding_inference" in the input manifest of the fit; tl_fit_inputs.py writes that and what else is needed.

--level    pyramid level of the scan whose voxels the positions are given in: the "fit_volume_level" of the fit
           (default: the level nearest to 9.6 um)
--turns    a ray begins on every third turn ...
--spacing  ... every 0.58 mm along the sheet and over its height
--reach    and runs this far to both sides, in mm
--conf     smallest confidence of a crossing (0-1000)
--z0 --z1  only this part of the height, in planes of the run

FOLDER/manifest.json and FOLDER/shard_0/*.npy:
  ray_origin_zyx, ray_step_zyx  position = origin + t * step, in voxels of --level; the ray starts from its seed at t = 192
  crossing_t, crossing_level    where it crosses a sheet, and how many turns further out this sheet lies than the seed
  crossing_offsets              the crossings of ray i are offsets[i] : offsets[i + 1]
  seed_winding                  our turn number at the seed
"""

import argparse
import hashlib
import json
import os

import numba
import numpy as np
from scipy.ndimage import map_coordinates, uniform_filter

import vesdata

ANCHOR = 192  # t of the seed
BESIDE = 14.0  # voxels of the run: a piece of sheet counts for a ray within this distance beside it (they lie 16 apart)
CELL = 16.0
KEYS = ("ray_origin_zyx", "ray_step_zyx", "seed_winding", "crossing_t", "crossing_level", "crossing_offsets")


@numba.njit
def cross(seed, way, seed_turn, seed_angle, c, n, turn, angle, conf, sense, cut, reach, start, order, lo, size, most):
    """The crossings of every ray: position along it and number of the sheet, the seed's sheet being 0."""
    rays = len(seed)
    where = np.full((rays, 2 * most + 1), np.nan, np.float32)
    held, spot, mass = np.zeros(2 * most + 1, np.int64), np.zeros((2 * most + 1, 48)), np.zeros((2 * most + 1, 48))
    todo = np.zeros(4000, np.int64)
    for i in range(rays):
        held[:] = 0
        own = seed_turn[i] - sense * np.floor(seed_angle[i] - cut)
        cells, done, t = 0, -1, -reach
        while t <= reach:  # the cells round the ray, each of them once
            a0 = int((seed[i, 0] + t * way[i, 0] - lo[0]) // CELL)
            a1 = int((seed[i, 1] + t * way[i, 1] - lo[1]) // CELL)
            a2 = int((seed[i, 2] + t * way[i, 2] - lo[2]) // CELL)
            t += CELL * 0.4
            at = (a0 * size[1] + a1) * size[2] + a2
            if at == done:
                continue
            done = at
            for b0 in range(max(a0 - 1, 0), min(a0 + 2, size[0])):
                for b1 in range(max(a1 - 1, 0), min(a1 + 2, size[1])):
                    for b2 in range(max(a2 - 1, 0), min(a2 + 2, size[2])):
                        b, new = (b0 * size[1] + b1) * size[2] + b2, True
                        for k in range(max(cells - 90, 0), cells):
                            if todo[k] == b:
                                new = False
                                break
                        if new and start[b + 1] > start[b] and cells < len(todo):
                            todo[cells] = b
                            cells += 1
        for e in range(cells):
            for k in range(start[todo[e]], start[todo[e] + 1]):
                j = order[k]
                slope = way[i, 0] * n[j, 0] + way[i, 1] * n[j, 1] + way[i, 2] * n[j, 2]
                if slope < 0.5:
                    continue
                d0, d1, d2 = c[j, 0] - seed[i, 0], c[j, 1] - seed[i, 1], c[j, 2] - seed[i, 2]
                s = (d0 * n[j, 0] + d1 * n[j, 1] + d2 * n[j, 2]) / slope
                if abs(s) > reach:
                    continue
                e0, e1, e2 = d0 - s * way[i, 0], d1 - s * way[i, 1], d2 - s * way[i, 2]
                beside = e0 * e0 + e1 * e1 + e2 * e2
                if beside > BESIDE * BESIDE:
                    continue
                d = angle[j] - seed_angle[i]
                d -= np.round(d)
                if abs(d) > 0.35:
                    continue
                level = int(np.round(turn[j] - sense * np.floor(seed_angle[i] + d - cut) - own))
                if abs(level) <= most and held[level + most] < 48:
                    m = level + most
                    spot[m, held[m]], mass[m, held[m]] = s, np.exp(-beside / 32.0) * conf[j]
                    held[m] += 1
        if held[most] == 0:
            continue
        for side in (-1, 1):  # from the seed to both sides: every further sheet must lie further along the ray
            last = 0.0 if side < 0 else where[i, most]
            for k in range(0 if side < 0 else 1, most + 1):
                m = most + side * k
                best, s = 0.0, 0.0
                for e in range(held[m]):  # where most pieces of this sheet are
                    if k == 0 and abs(spot[m, e]) > 1.5:  # the seed's own sheet lies at the seed
                        continue
                    total, weight = 0.0, 0.0
                    for g in range(held[m]):
                        if abs(spot[m, g] - spot[m, e]) < 1.5:
                            total += mass[m, g] * spot[m, g]
                            weight += mass[m, g]
                    if weight > best:
                        best, s = weight, total / weight
                if best > 0 and (k == 0 or (s - last) * side >= 2.0):
                    where[i, m] = last = s
            if not np.isfinite(where[i, most]):
                where[i, :] = np.nan
                break
    return where


def cells(c):
    lo = c.min(0) - 1
    at = ((c - lo) // CELL).astype(np.int64)
    size = at.max(0) + 2
    key = (at[:, 0] * size[1] + at[:, 1]) * size[2] + at[:, 2]
    order = np.argsort(key, kind="stable")
    start = np.zeros(size.prod() + 2, np.int64)
    np.add.at(start, key + 1, 1)
    return np.cumsum(start), order, lo, size


def direction(c, n, seeds, own, cell=20.0):
    """Outward direction at the seeds: the mean normal of all sheets within about 0.6 mm. It is steadier than that of a
    single piece. Where the two differ much (at a fold), the piece itself counts."""
    lo = c.min(0) - 1.5 * cell
    shape = ((c.max(0) - lo) // cell).astype(int) + 3
    at = np.ravel_multi_index(((c - lo) // cell).astype(int).T, shape)
    total = [np.bincount(at, n[:, k], shape.prod()).reshape(shape) for k in range(3)]
    spot = ((seeds - lo) / cell - 0.5).T
    mean = np.stack([map_coordinates(uniform_filter(g, 3), spot, order=1) for g in total], 1)
    mean /= np.linalg.norm(mean, axis=1, keepdims=True) + 1e-9
    way = np.where(((mean * own).sum(1) > 0.7)[:, None], mean, own)
    return way / np.linalg.norm(way, axis=1, keepdims=True)


def scan(info):
    """Voxel size of the scan in um, and how many of its voxels one voxel of the run holds."""
    name = os.path.basename(info["surface"])
    made_on = int(name.split("-L")[1][0]) if "-L" in name else 0  # level that the surface prediction was made on
    return vesdata.voxel_um(info), 2 ** (made_on + info["level"])


def nearest_level(um):
    return max(0, round(float(np.log2(9.6 / um))))


def settings(run):
    """Core lines, numbering cut (in turns) and turning sense of a run."""
    core, cut, sense = [], 0.0, 1
    with open(run + "/solve.cfg") as f:
        for p in map(str.split, f):
            if p[0] == "core":
                core.append([float(v) for v in p[1:]])
            elif p[0] == "cut":
                cut = float(p[1]) / 360
            elif p[0] == "chirality":
                sense = int(float(p[1]))
    return np.array(sorted(core)), cut, sense


def middle(core):
    """One point per plane for the axis of the roll, z x y: the middle of the innermost sheet, which can be a long slit.
    Rows of the core line can come back along the slit to where the numbering cut begins; that part is left out."""
    out = []
    for row in core:
        p = row[1:].reshape(-1, 2)
        if len(p) > 1:
            away = np.linalg.norm(p[:, None] - p[None], axis=2)
            i, j = sorted(np.unravel_index(away.argmax(), away.shape))
            p = p[i : j + 1]
            way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            p = np.array([[np.interp(way[-1] / 2, way, p[:, k]) for k in (0, 1)]])
        out.append([row[0], *p[0]])
    out = np.array(out)
    if core.shape[1] > 3 and len(out) > 4:  # drawn by eye, plane by plane: a steadier line, over about 2 mm
        w = np.exp(-(((out[:, :1] - out[:, 0]) / 100) ** 2) / 2)
        out[:, 1:] = w @ out[:, 1:] / w.sum(1, keepdims=True)
    return out


def check_folder(path, name):
    """Nothing that TurnLinks has not made is written over."""
    if os.path.exists(f"{path}/{name}"):
        try:
            with open(f"{path}/{name}") as f:
                if json.load(f)["source_attributes"]["made_by"].startswith("TurnLinks"):
                    return
        except (KeyError, ValueError):
            pass
        raise SystemExit(f"{path} holds a store that TurnLinks has not made. Choose another folder.")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write(folder, arrays, facts):
    """The arrays with their checksums, and a manifest whose fingerprint covers all of it."""
    os.makedirs(folder + "/shard_0", exist_ok=True)
    entries = {}
    for name in KEYS:
        path = f"{folder}/shard_0/{name}.npy"
        np.save(path, arrays[name])
        with open(path, "rb") as f:
            data = f.read()
        entries[name] = {
            "file": name + ".npy",
            "shape": list(arrays[name].shape),
            "dtype": arrays[name].dtype.str,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    count = np.diff(arrays["crossing_offsets"])
    manifest = {
        "artifact_type": "winding_inference_crossings",
        "format_version": 1,
        "coordinate_order": "zyx",
        "anchor_sample": ANCHOR,
        "num_rays": len(count),
        "num_crossings": int(count.sum()),
        **facts,
        "shards": [
            {
                "name": "shard_0",
                "num_retained_rays": len(count),
                "num_crossings": int(count.sum()),
                "crossings_per_ray": {
                    "min": int(count.min()),
                    "max": int(count.max()),
                    "median": float(np.median(count)),
                },
                "arrays": entries,
            }
        ],
    }
    manifest["fingerprint"] = digest(manifest)
    with open(folder + "/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("folder")
    ap.add_argument("--level", type=int)
    ap.add_argument("--turns", type=int, default=3)
    ap.add_argument("--spacing", type=float, default=0.58)
    ap.add_argument("--reach", type=float, default=1.8)
    ap.add_argument("--conf", type=int, default=950)
    ap.add_argument("--z0", type=float, default=-np.inf)
    ap.add_argument("--z1", type=float, default=np.inf)
    a = ap.parse_args()
    with open(a.run + "/run.json") as f:
        info = json.load(f)
    check_folder(a.folder, "manifest.json")
    core, cut, sense = settings(a.run)
    um0, size = scan(info)
    a.level = nearest_level(um0) if a.level is None else a.level
    ratio, um = size / 2.0**a.level, um0 * size  # voxels of the output per voxel of the run; voxel of the run in um
    step, reach = a.spacing * 1000 / um, a.reach * 1000 / um

    axis = middle(core)

    def axis_at(z):
        return np.stack([z, np.interp(z, axis[:, 0], axis[:, 2]), np.interp(z, axis[:, 0], axis[:, 1])], 1)

    def angle(p):
        x, y = p[:, 2] - np.interp(p[:, 0], core[:, 0], core[:, -2]), p[:, 1] - np.interp(p[:, 0], core[:, 0], core[:, -1])
        return np.arctan2(y, x) / (2 * np.pi), np.hypot(x, y)

    starts = [int(c[1:]) for c in info["chunks"]]

    def load(chunk):
        s = np.fromfile(f"{a.run}/{chunk}.sl", np.float32).reshape(-1, 14)
        lab = np.fromfile(f"{a.run}/{chunk}.lab", np.int32).reshape(-1, 4)
        following = min((c for c in starts if c > int(chunk[1:])), default=np.inf)
        k = (lab[:, 2] >= a.conf) & (s[:, 0] < following)  # the layer that two chunks share is taken from the second one
        s, lab = s[k], lab[k]
        n = s[:, 5:8] / np.linalg.norm(s[:, 5:8], axis=1, keepdims=True) * lab[:, 1:2]  # outward
        return s[:, 2:5], n.astype(np.float32), lab[:, 0], 0.05 + lab[:, 2] / 1000.0

    parts, held = [], {}
    chunks = info["chunks"]
    for at, chunk in enumerate(chunks):
        near = chunks[max(at - 1, 0) : at + 2]
        held = {c: held[c] if c in held else load(c) for c in near}
        p, n, turn, conf = held[chunk]
        if len(p) < 100:
            continue
        # one seed per cell of the sheet, on every third turn: the piece nearest to the middle of the cell
        t, radius = angle(p)
        q = np.flatnonzero((turn % a.turns == 0) & (p[:, 0] >= a.z0) & (p[:, 0] < a.z1) & (conf > 0.5) & (radius > 12))
        if not len(q):
            continue
        cell = p[q] / (1.2 * step)
        key, off = np.c_[np.floor(cell).astype(int), turn[q]], np.abs(cell % 1 - 0.5).max(1)
        o = np.lexsort((off, key[:, 3], key[:, 2], key[:, 1], key[:, 0]))
        q = q[o[np.r_[True, (np.diff(key[o], axis=0) != 0).any(1)]]]
        c, m, w, f = (np.concatenate([held[k][i] for k in near]) for i in range(4))
        start, order, lo, size = cells(c)
        way = direction(c, m, p[q], n[q])
        most = int(np.ceil(reach / 3.0))
        where = cross(
            p[q].astype(np.float64), way, turn[q].astype(np.float64), t[q], c.astype(np.float64), m.astype(np.float64),
            w.astype(np.float64), angle(c)[0], f, sense, cut, reach, start, order, lo.astype(np.float64), size, most,
        )  # fmt: skip
        there = np.isfinite(where)
        ends = np.nanmin(np.c_[where, np.full(len(where), 0)], 1), np.nanmax(np.c_[where, np.full(len(where), 0)], 1)
        far = [np.hypot(*(p[q] + e[:, None] * way - axis_at(p[q, 0] + e * way[:, 0]))[:, 1:].T) for e in ends]
        k = (there.sum(1) >= 2) & (far[1] - far[0] > -0.45 * (ends[1] - ends[0]))  # the fit would turn such rays round
        there, where = there[k], where[k]
        r, level = np.nonzero(there)
        parts.append((p[q][k], way[k], turn[q][k], there.sum(1), where[r, level], level - most))
        print(f"  {chunk}: {k.sum()} rays, {there.sum() / max(k.sum(), 1):.1f} crossings each", flush=True)
    if not parts or not sum(len(x[0]) for x in parts):
        raise SystemExit(f"no rays: no numbered sheets with a confidence of {a.conf} between these planes")
    seed, way, turn, count, s, level = (np.concatenate(x) for x in zip(*parts))
    seed = (seed + 0.5) * ratio - 0.5
    arrays = {
        "ray_origin_zyx": (seed - ANCHOR * way).astype(np.float32),
        "ray_step_zyx": way.astype(np.float32),
        "seed_winding": turn.astype(np.int16),
        "crossing_t": (ANCHOR + s * ratio).astype(np.float32),
        "crossing_level": level.astype(np.int16),
        "crossing_offsets": np.r_[0, np.cumsum(count)].astype(np.int64),
    }
    facts = {
        "coordinate_space": f"voxels of {os.path.basename(info['ct'])}, level {a.level}",
        "source_attributes": {
            "made_by": "TurnLinks tl_rays.py",
            "level": a.level,
            "scroll": info.get("scroll", ""),
            "surface": info["surface"],
            "winding_step": a.turns,
            "spacing_mm": a.spacing,
            "reach_mm": a.reach,
            "smallest_confidence": a.conf,
        },
    }
    write(a.folder, arrays, facts)
    print(f"{len(count)} rays, {count.sum()} crossings, median {np.median(count):.0f} sheets per ray -> {a.folder}")


if __name__ == "__main__":
    main()
