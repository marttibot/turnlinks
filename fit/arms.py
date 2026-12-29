#!/usr/bin/env python3
"""What the team's spiral fitter is given of one automatic unrolling of PHerc0332, before and after TurnLinks has corrected it.  Part of
TurnLinks, MIT licence.

    python3 arms.py INPUTS BEFORE AFTER OUT

INPUTS   the folder pherc332_inputs of scrollturns' release 0.1.0: rays, patches and numbered points, as the fits of its author read them
BEFORE   the surfaces of the same release
AFTER    the same unrolling, corrected by TurnLinks with the 244 fibres that the team trains its fits with (src/eval/remake_0332.py)
OUT      a new folder; it gets
           before/numbers.json      the points of INPUTS, with the numbers of BEFORE. For scrollturns they are its own numbers there, less 10 at
                                    every point: one constant for the whole scroll (see below)
           after/numbers.json       the same points, with the numbers of AFTER
           after/winding_inference  the same rays, their crossings counted by AFTER
           after/patches            the same patches; where AFTER has two numbers in one, it is cut in two
           points.npz               the points with both numbers, for sure.py
           report.json              what has changed

Nothing of what the team holds back (51 lines, 597 patches, 22 fibres) is read here. An unrolling may count its windings from any one.
So one constant is free, and it is taken from the numbered fibres that the team trains with; they are fetched once from its server.

CORES=N in the environment: so many processes (default: all cores)."""

import glob
import hashlib
import json
import os
import shutil
import sys
import time
import uuid
from multiprocessing import get_context

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # every process does its part with one thread
    os.environ[v] = "1"
import numpy as np
import tifffile
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + "/src/eval", ROOT + "/src"]
import benchmark_0332 as B
from windings import SLAB, Windings

CORES = int(os.environ.get("CORES", os.cpu_count()))
FAR, SURE = 3.0, 0.3  # a point has a number if a surface is so near (voxels of 19.2 um), and its winding so close to a whole number
AWAY = 20 / 360  # points nearer than this to the place where the fitter begins a new winding are left out (part of a turn)
EVERY, SMALL, FEW = 3, 0.15, 100  # patches: every third node is asked; a number counts with this share of them; smaller pieces are dropped (nodes)
NONE = -9999
W = {}  # the two unrollings, before and after; the processes that ask them inherit this
T0 = time.time()


def say(*a):
    print(f"{time.time() - T0:6.0f} s ", *a, flush=True)


def to19(p):
    """Voxels of 9.6 um to voxels of 19.2 um, in which the surfaces are asked"""
    return (np.asarray(p, float) + 0.5) / 2 - 0.5


# --- the winding at any place ---


def _ask(job):
    name, p = job
    return W[name].ask(p)


def asked(name, p):
    """Winding and distance to the nearest surface at every point, slab by slab on all cores"""
    slab = np.floor(p[:, 0] / SLAB).astype(int)
    order = np.argsort(slab, kind="stable")
    parts = []
    for k in np.split(order, np.flatnonzero(np.diff(slab[order])) + 1):
        parts += np.array_split(k, max(1, len(k) // 60000))
    turn, far = np.full(len(p), np.nan), np.full(len(p), np.nan)
    with get_context("fork").Pool(CORES) as pool:
        for k, (t, f) in zip(parts, pool.imap(_ask, ((name, p[k]) for k in parts))):
            turn[k], far[k] = t, f
    return turn, far


def on_sheet(name, p):
    """The whole winding at every point, and which points have one: those that lie on a surface, not between two"""
    turn, far = asked(name, p)
    whole = np.round(turn)
    ok = np.isfinite(turn) & (np.abs(turn - whole) < SURE) & (far < FAR)
    return np.where(ok, whole, 0), ok


class Numbers:
    """Whole numbers in the count of the team. The fitter begins a new winding along -x from the axis; an unrolling may do so at
    another side, and count from another one"""

    def __init__(self, name):
        self.name, self.w = name, W[name]
        p, want, _ = B.numbered("train")  # these grow along the sheet
        part = self.part(p)
        beside = np.angle(np.exp(2j * np.pi * np.mod(want - part, 1)).mean()) / (2 * np.pi)  # the team's own begin, seen from -x
        k, ok = self.raw(p)
        off = np.round(want - part - beside).astype(int)[ok] - k[ok]
        value, many = np.unique(off, return_counts=True)
        self.shift = int(value[many.argmax()])
        self.about = {
            "turn_begins_beside_the_team": round(float(beside), 4),
            "shift": self.shift,
            "training_points": len(p),
            "with_a_number": int(ok.sum()),
            "right": round(float(many.max() / ok.sum()), 4),
        }

    def part(self, p):
        """Part of a turn since -x"""
        return np.mod(self.w.u.angle(p) - 0.5, 1)

    def raw(self, p):
        """The numbers of the unrolling, each winding beginning at -x, and which points have one"""
        whole, ok = on_sheet(self.name, p)
        k = np.round(whole + self.w.way(p) + self.w.u.seam - 0.5 - self.part(p))
        return np.where(ok, k, 0).astype(int), ok

    def __call__(self, p):
        k, ok = self.raw(p)
        return k + self.shift, ok


# --- numbered points ---


def collections(at, numbers, some):
    """These points as point collections of VC3D with absolute numbers, grouped as in INPUTS. Two things are there for the store of the fitter:
    the ids run through the whole file, because it takes no file in which two points have the same id; and that the numbers are absolute stands
    beside metadata, too. VC3D reads it there, but the store does not, and then the fit takes them for relative, without a word"""
    groups = {}
    for n, j in enumerate(np.flatnonzero(some & (numbers > 0)), 1):  # the fitter counts from the axis: no number below 1
        group, place = at[j][:2]
        if group not in groups:
            groups[group] = {
                "name": f"numbers_{int(group):05d}",
                "color": [0.2, 0.5, 0.9],
                "metadata": {"winding_is_absolute": True},
                "points": {},
                "winding_is_absolute": True,
            }
        groups[group]["points"][str(n)] = {"creation_time": 0, "p": place, "wind_a": int(numbers[j])}
    return {"vc_pointcollections_json_version": "1", "collections": groups}


def points(inputs, out, number, report):
    """The points of INPUTS with the numbers of both unrollings, only where both have one"""
    with open(inputs + "/abs_winding.json") as f:
        source = json.load(f)["collections"]
    at = [(group, v["p"], v["wind_a"]) for group, q in source.items() for v in q["points"].values()]
    p, own = to19([q[1][::-1] for q in at]), np.array([q[2] for q in at])
    (before, had), (after, has) = number["before"](p), number["after"](p)
    edge = np.abs(np.mod(W["before"].u.angle(p), 1) - 0.5) < AWAY
    ok = had & has & ~edge
    value, many = np.unique((before - own)[had], return_counts=True)
    report["points"] = {
        "points": len(p),
        "near_the_begin": int(edge.sum()),
        "with_both_numbers": int(ok.sum()),
        "after_differs": int((after != before)[ok].sum()),
        "before_against_their_own_numbers": {int(v): int(n) for v, n in zip(value, many)},
        "lowest": int(min(after[ok].min(), before[ok].min())),
        "highest": int(max(after[ok].max(), before[ok].max())),
    }
    say("points", report["points"])
    for name, k in (("before", before), ("after", after)):
        os.makedirs(f"{out}/{name}", exist_ok=True)
        with open(f"{out}/{name}/numbers.json", "w") as f:
            json.dump(collections(at, k, ok), f)
    np.savez(out + "/points.npz", p=p, before=before, after=after, ok=ok)


# --- rays ---


def write_rays(folder, arrays):
    """A folder as the fitter reads it (winding_inference_crossings, version 1)"""
    os.makedirs(folder + "/shard_0")
    about = {}
    for n, x in arrays.items():
        path = f"{folder}/shard_0/{n}.npy"
        np.save(path, x)
        with open(path, "rb") as f:
            about[n] = {"bytes": x.nbytes, "dtype": x.dtype.str, "file": n + ".npy", "sha256": hashlib.sha256(f.read()).hexdigest(), "shape": list(x.shape)}
    manifest = {
        "artifact_type": "winding_inference_crossings",
        "coordinate_order": "zyx",
        "coordinate_space": "voxels of 9.6 um",
        "format_version": 1,
        "num_crossings": len(arrays["crossing_t"]),
        "num_rays": len(arrays["ray_origin_zyx"]),
        "shards": [{"name": "shard_0", "arrays": about}],
    }
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    with open(folder + "/manifest.json", "w") as f:
        json.dump(dict(manifest, fingerprint=digest), f, indent=1)


def levels(name, p, first):
    """How many windings each crossing lies from a fixed one, counted along its ray (first: the first crossing of the same ray), and which
    crossings have a number"""
    whole, ok = on_sheet(name, p)
    way = W[name].way(p)
    return np.where(ok, whole + np.round(way - way[first]), 0).astype(int), ok


def rays(inputs, out, report):
    """The rays of INPUTS, their crossings counted by AFTER. Crossings without a number are left out. Where the count does not go up from one
    crossing to the next, a new ray begins, and what is left with a single crossing is dropped"""
    names = ("ray_origin_zyx", "ray_step_zyx", "crossing_t", "crossing_level", "crossing_offsets", "seed_winding")
    a = {n: np.load(f"{inputs}/winding_inference/shard_0/{n}.npy") for n in names}
    offsets = a["crossing_offsets"]
    many = np.diff(offsets)
    ray, first = np.repeat(np.arange(len(many)), many), np.repeat(offsets[:-1], many)
    p = to19(a["ray_origin_zyx"][ray] + a["crossing_t"][:, None] * a["ray_step_zyx"][ray])
    own = a["crossing_level"].astype(int)
    found = {name: levels(name, p, first) for name in W}
    for name, (level, ok) in found.items():
        off = level - own  # the same all along a ray whose count stays as it was
        k = np.flatnonzero(ok[1:] & ok[:-1] & (ray[1:] == ray[:-1]))
        same = off[k] == off[k + 1]
        report["rays_" + name] = {
            "crossings": len(p),
            "with_a_number": round(float(ok.mean()), 4),
            "neighbours": len(k),
            "step_as_in_the_rays": round(float(same.mean()), 5),
        }
        say("rays", name, report["rays_" + name])
    level, ok = found["after"]
    keep = np.flatnonzero(ok)
    new = np.r_[True, (np.diff(ray[keep]) != 0) | (np.diff(level[keep]) <= 0)]
    part = np.cumsum(new) - 1
    enough = np.bincount(part)[part] >= 2
    keep, part = keep[enough], part[enough]
    begin = np.flatnonzero(np.r_[True, np.diff(part) != 0])
    offsets = np.r_[begin, len(keep)]
    r, seed = ray[keep[begin]], np.repeat(level[keep[begin]], np.diff(offsets))
    write_rays(
        out,
        {
            "ray_origin_zyx": a["ray_origin_zyx"][r],
            "ray_step_zyx": a["ray_step_zyx"][r],
            "crossing_t": a["crossing_t"][keep],
            "crossing_level": (level[keep] - seed).astype("<i2"),
            "crossing_offsets": offsets.astype("<i8"),
            "seed_winding": np.zeros(len(begin), a["seed_winding"].dtype),
        },
    )
    report["rays_written"] = {"rays": len(begin), "crossings": len(keep)}
    say("rays written", report["rays_written"])


# --- patches ---


def read(folder):
    return np.stack([tifffile.imread(f"{folder}/{c}.tif") for c in "zyx"], -1)


def split(there, nodes, numbers, some):
    """For each of these numbers the largest piece of the patch that lies nearest to nodes with it. there: the nodes with a surface"""
    grid = np.full(there.shape, NONE)
    grid[tuple(nodes.T)] = numbers
    nearest = ndi.distance_transform_edt(grid == NONE, return_distances=False, return_indices=True)
    grid = grid[tuple(nearest)]
    for w in some:
        lab, pieces = ndi.label(there & (grid == w))
        if pieces:
            yield w, lab == np.bincount(lab.ravel())[1:].argmax() + 1


def write_piece(folder, out, name, w, x, piece):
    """This piece of a patch as a tifxyz folder of its own"""
    x = np.where(piece[..., None], x, -1).astype(np.float32)
    rows, columns = np.flatnonzero(piece.any(1)), np.flatnonzero(piece.any(0))
    x = x[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]
    to = f"{out}/{name}_n{w:03d}"
    os.makedirs(to)
    for i, c in enumerate("zyx"):
        tifffile.imwrite(f"{to}/{c}.tif", x[..., i])
    p = x[(x > 0).all(-1)]
    with open(folder + "meta.json") as f:
        meta = json.load(f)
    meta.update(
        uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"turnlinks/{name}/{w}")),
        name=f"{name}_n{w:03d}",
        source="scrollturns, cut by TurnLinks",
        bbox=[p.min(0)[::-1].tolist(), p.max(0)[::-1].tolist()],
    )
    with open(to + "/meta.json", "w") as f:
        json.dump(meta, f)


def patches(inputs, out, number, report):
    """The patches of INPUTS. One that lies on one winding by AFTER, or has no number at all, is copied as it is; one that lies on several is
    cut into a piece for each"""
    folders = sorted(glob.glob(inputs + "/verified_patches/*/"))
    os.makedirs(out)
    with get_context("fork").Pool(CORES) as pool:
        xyz = pool.map(read, folders, 64)
    there = [(x > 0).all(-1) & np.isfinite(x).all(-1) for x in xyz]
    nodes = [np.argwhere(t[1::EVERY, 1::EVERY]) * EVERY + 1 for t in there]
    begin = np.r_[0, np.cumsum([len(n) for n in nodes])]
    p = to19(np.concatenate([x[tuple(n.T)] for x, n in zip(xyz, nodes)]))
    say(len(folders), "patches,", len(p), "nodes asked")
    (after, has), (before, had) = number["after"](p), number["before"](p)
    whole = cut = dropped = unknown = moved = 0
    for i, folder in enumerate(folders):
        k, name = slice(begin[i], begin[i + 1]), os.path.basename(folder.rstrip("/"))
        a, b = after[k][has[k]], before[k][had[k]]
        value, many = np.unique(a, return_counts=True)
        unknown += not len(a)
        moved += len(a) > 0 and len(b) > 0 and np.median(a) != np.median(b)
        some = value[many >= SMALL * many.sum()]
        if len(some) < 2:
            shutil.copytree(folder, f"{out}/{name}")
            whole += 1
            continue
        cut += 1
        for w, piece in split(there[i], nodes[i][has[k]], a, some):
            if piece.sum() < FEW:
                dropped += 1
            else:
                write_piece(folder, out, name, w, xyz[i], piece)
    report["patches"] = {
        "patches": len(folders),
        "nodes": len(p),
        "nodes_with_a_number": round(float(has.mean()), 4),
        "left_whole": whole,
        "without_a_number": int(unknown),
        "cut": cut,
        "pieces_too_small": dropped,
        "with_another_number": int(moved),
        "written": len(os.listdir(out)),
    }
    say("patches", report["patches"])


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    inputs, before, after, out = sys.argv[1:]
    with open(ROOT + "/configs/PHerc0332.json") as f:
        about = json.load(f)
    os.makedirs(out)
    W.update(before=Windings(before, about), after=Windings(after, about))
    say("surfaces read")
    number, report = {name: Numbers(name) for name in W}, {}
    for name in W:
        report["numbers_" + name] = number[name].about
        say(name, number[name].about)
    points(inputs, out, number, report)
    rays(inputs, out + "/after/winding_inference", report)
    patches(inputs, out + "/after/patches", number, report)
    with open(out + "/report.json", "w") as f:
        json.dump(report, f, indent=1)
    say("done")


if __name__ == "__main__":
    main()
