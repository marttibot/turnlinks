#!/usr/bin/env python3
"""Cuts the scan along finished surfaces into stacks of layers, for any ink model.  Part of TurnLinks, MIT licence.

usage: surface_volume.py FLAT CT.zarr/0 OUT --page high|low [--layers 31] [--middle 15] [--strips] [--turns 10:20]
                         [--um UM] [--keep 350]

FLAT      output of flatten.py (with --strips its joined turns): surfaces whose lengths are right
CT        the level of the scan that the positions belong to; one pixel of the result is one voxel of it
OUT       gets OUT/NAME.zarr for every surface, like the surface volumes that the Vesuvius Challenge team publishes with its
          segments: OME-Zarr, uint8, layers x rows x columns in chunks of 128 x 128, one voxel from layer to layer, the sheet
          in the middle. Layer 0 is the outermost one: the written side of a roll faces the core, so the ink lies in the
          middle and in the layers after it. Places without surface are 0, and chunks without any are left out
--middle  um from the surface out to the middle of the sheet, as in read_ink.py
--page    turned and mirrored as the page is read, with the top of the page at high or at low z

With 31 layers a surface takes 42 MB per cm2 in a scan of 8.64 um, and 540 MB per cm2 in one of 2.4 um: all of PHerc0332 would be 1 TB.
Take a part with --turns. A run that was stopped goes on where it was.
"""

import argparse
import glob
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layers as sheet_layers
import vesdata
from read_ink import Surface, only

SIDE, BOX = 128, 512  # pixels: chunks of the result, and the part that is made at once


def write(s, chunks, depths, folder, um):
    """The stack of one surface, box by box."""
    rows, cols = (n * s.scale for n in s.there.shape)
    os.makedirs(folder + "/0", exist_ok=True)
    head = dict(zarr_format=2, shape=[len(depths), rows, cols], chunks=[len(depths), SIDE, SIDE], dtype="|u1", compressor=None, fill_value=0, order="C",
                filters=None, dimension_separator="/")  # fmt: skip
    axes = [dict(name=n, type="space", unit="micrometer") for n in "zyx"]
    level = dict(path="0", coordinateTransformations=[dict(type="scale", scale=[um] * 3)])
    for file, content in (("0/.zarray", head), (".zgroup", dict(zarr_format=2)), (".zattrs", dict(multiscales=[dict(version="0.4", axes=axes, datasets=[level])]))):
        with open(f"{folder}/{file}", "w") as f:
            json.dump(content, f, indent=1)
    boxes = [(r, c) for r in range(0, rows, BOX) for c in range(0, cols, BOX)]
    for n, (r, c) in enumerate(boxes):
        mark = f"{folder}/0/.box_{r}_{c}"
        part = s.there[r // s.scale : (r + BOX) // s.scale + 1, c // s.scale : (c + BOX) // s.scale + 1]
        if os.path.exists(mark) or not part.any():
            continue
        stack = sheet_layers.layers(chunks, s.grid, s.normal, s.scale, (r, r + BOX, c, c + BOX), depths)
        for i in range(0, BOX, SIDE):
            for j in range(0, BOX, SIDE):
                piece = stack[:, i : i + SIDE, j : j + SIDE]
                if piece.any():
                    os.makedirs(f"{folder}/0/0/{(r + i) // SIDE}", exist_ok=True)
                    with open(f"{folder}/0/0/{(r + i) // SIDE}/{(c + j) // SIDE}", "wb") as f:
                        f.write(piece.tobytes())
        open(mark, "w").close()
        if n % 50 == 49:
            print(f"  {n + 1} of {len(boxes)} parts, {chunks.read} chunks of the scan read", flush=True)
    for mark in glob.glob(folder + "/0/.box_*"):
        os.remove(mark)
    print(f"{folder}: {len(depths)} x {rows} x {cols}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flat")
    ap.add_argument("ct")
    ap.add_argument("out")
    ap.add_argument("--page", choices=["high", "low"], required=True)
    ap.add_argument("--layers", type=int, default=31)
    ap.add_argument("--middle", type=float, default=15.0)
    ap.add_argument("--strips", action="store_true")
    ap.add_argument("--turns", help="first:last+1")
    ap.add_argument("--um", type=float, help="voxel of the scan (default: from the surfaces)")
    ap.add_argument("--keep", type=int, default=350, help="chunks of the scan (2 MB each) in memory")
    a = ap.parse_args()
    folders = [os.path.dirname(f) for f in sorted(glob.glob(f"{a.flat}/{'strips' if a.strips else 'windings'}/*/meta.json"))]
    if a.turns:
        first, last = map(int, a.turns.split(":"))
        folders = [f for f in folders if first <= int(os.path.basename(f)[1:5]) < last]
    if not folders:
        sys.exit("no surfaces in " + a.flat)
    need = 0.0  # bytes: one for every pixel of every layer, and what the edges of the chunks add
    for f in folders:
        with open(f + "/meta.json") as g:
            meta = json.load(g)
        if not os.path.exists(f"{a.out}/{os.path.basename(f)}.done"):
            area = sum(meta.get("area_cm2_by_support", {}).values()) or meta.get("area_cm2", 0)
            need += 1.3 * a.layers * area / (meta["voxel_size_um"] * 1e-4) ** 2
    os.makedirs(a.out, exist_ok=True)
    free = shutil.disk_usage(a.out).free
    print(f"{len(folders)} surfaces, about {need / 1e9:,.1f} GB", flush=True)
    if need > free:
        sys.exit(f"only {free / 1e9:,.1f} GB are free: take some of the turns with --turns, or give a folder on a larger disk")
    only(a.out, ct=a.ct, page=a.page, layers=a.layers, middle=a.middle)
    chunks = sheet_layers.Chunks(vesdata.Array(a.ct), keep=a.keep)
    depths = np.arange(a.layers, dtype=np.float32) - (a.layers - 1) / 2
    for f in folders:
        done = f"{a.out}/{os.path.basename(f)}.done"
        if not os.path.exists(done):
            with open(f + "/meta.json") as g:
                um = a.um or json.load(g)["voxel_size_um"]
            write(Surface(f, a.page, "core", a.middle), chunks, depths, f"{a.out}/{os.path.basename(f)}.zarr", um)
            open(done, "w").close()


if __name__ == "__main__":
    main()
