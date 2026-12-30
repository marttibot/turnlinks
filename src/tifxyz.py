"""Writes and reads surfaces as tifxyz, the format of VC3D: x.tif, y.tif, z.tif (float32, voxels of the full scan, -1 where
there is no surface) and meta.json. support.tif (uint8) says what every vertex rests on, trust.tif how well the numbers around
it agree, in percent (tl_surfaces.py). Part of TurnLinks, MIT licence.
There is deliberately no mask.tif: the official readers take a file of that name for "invalid here"."""

import json
import os
import uuid

import numpy as np
import tifffile

import vesdata

STEPS = {"trust_90": (90, 100), "trust_80": (80, 89), "trust_60": (60, 79), "trust_below_60": (0, 59)}  # percent, for the areas in meta.json


def areas(x, y, z, there):
    """Area of every cell of the grid as two triangles, in squared voxels; 0 where a corner is missing"""
    p = np.stack([x, y, z], -1).astype(np.float32)
    a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, :-1], p[1:, 1:]
    whole = there[:-1, :-1] & there[:-1, 1:] & there[1:, :-1] & there[1:, 1:]
    size = np.linalg.norm(np.cross(b - a, c - a), axis=-1) + np.linalg.norm(np.cross(b - d, c - d), axis=-1)
    return np.where(whole, np.nan_to_num(size), 0) / 2


def of_vertices(cell):
    """The area that belongs to every vertex: each corner of a cell has a quarter of it"""
    out = np.zeros((cell.shape[0] + 1, cell.shape[1] + 1))
    for r in (0, 1):
        for c in (0, 1):
            out[r : r + len(cell), c : c + cell.shape[1]] += cell / 4
    return out


def by_trust(own, trust):
    return {k: round(float(own[(trust >= a) & (trust <= b)].sum()), 4) for k, (a, b) in STEPS.items()}


def write(file, v):
    tifffile.imwrite(file, v.astype(np.uint8), compression="zlib", photometric="minisblack")


def save(folder, x, y, z, support, kinds, step, um, more, trust=None, parts=8):
    """support: 0 = no surface. kinds: the other values and their names, for the areas in meta.json: every corner of a cell counts
    for a quarter of it. With one kind only there is no support.tif. step: voxels of the full scan between two vertices; um: size
    of such a voxel. parts: positions are kept to this part of a voxel.
    Returns meta.json."""
    os.makedirs(folder, exist_ok=True)
    there = support > 0
    for name, v in zip("xyz", (x, y, z)):  # to 1/8 of a voxel: half the size on disk
        v = np.where(there, np.round(v * parts) / parts, -1).astype(np.float32)
        tifffile.imwrite(f"{folder}/{name}.tif", v, compression="zlib", predictor=3, photometric="minisblack")
    for name, v in ("support", support if len(kinds) > 1 else None), ("trust", trust):
        if v is not None:
            write(f"{folder}/{name}.tif", v)
    cell = areas(x, y, z, there) * (um * 1e-4) ** 2
    own = of_vertices(cell)
    by = {name: round(float(own[support == value].sum()), 4) for value, name in kinds.items()}
    if trust is not None:
        more = dict(area_cm2_by_trust=by_trust(own, trust), **more)
    name, box = os.path.basename(folder.rstrip("/")), [[float(f(v[there])) for v in (x, y, z)] for f in (np.min, np.max)]
    meta = dict(
        format="tifxyz",
        type="seg",
        uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps(["turnlinks", name, more.get("source"), box, float(cell.sum())]))),  # the same surface, the same name
        name=name,
        scale=[1 / step, 1 / step],
        bbox=box,
        area_vx2=float(cell.sum() / (um * 1e-4) ** 2),
        area_cm2=float(cell.sum()),
        area_cm2_by_support=by,
        voxel_size_um=um,
        **vesdata.frame(more.get("source")),
        **more,
    )
    with open(folder + "/meta.json", "w") as f:
        json.dump(meta, f, indent=1)
    return meta


def load(folder):
    """Positions (rows, columns, 3) as z y x in voxels of the full scan, NaN where there is no surface; support or None; meta"""
    grid = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(np.float64) for c in "zyx"], -1)
    with open(folder + "/meta.json") as f:
        meta = json.load(f)
    support, there = None, grid[..., 0] > 0
    if os.path.exists(folder + "/support.tif"):
        support = tifffile.imread(folder + "/support.tif")
        there &= support > 0
    return np.where(there[..., None], grid, np.nan), support, meta


def put_trust(folder, grid, support, trust, meta, note):
    """Writes trust.tif of a finished surface (as load gives it) anew, and in its meta.json the areas by trust, which it returns"""
    z, y, x = np.moveaxis(grid, -1, 0)
    write(folder + "/trust.tif", trust)
    meta.update(area_cm2_by_trust=by_trust(of_vertices(areas(x, y, z, support > 0) * (meta["voxel_size_um"] * 1e-4) ** 2), trust), trust_note=note)
    with open(folder + "/meta.json", "w") as f:
        json.dump(meta, f, indent=1)
    return meta["area_cm2_by_trust"]
