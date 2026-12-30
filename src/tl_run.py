#!/usr/bin/env python3
"""Stage "sheets": surface prediction -> sheetlets and links, chunk by chunk along the scroll.
Part of TurnLinks, MIT licence.

usage: tl_run.py CONFIG.json OUT [--z0 A] [--z1 B] [--threads N] [--layers 12] [--tmp DIR] [--blocks N]

CONFIG keys:
  scroll, surface, ct    name of the scroll; Zarr paths in the open-data bucket (or URLs) of the prediction and the scan
  level                  pyramid level of the surface prediction to use; all positions are voxels of this level
  core                   core line: rows [z, x1, y1, x2, y2, ...]; the numbering cut starts at the last point of a row
  umbilicus              instead of core: a json object with control_points {x, y, z} in level-0 voxels
  cut                    angle of the numbering cut, degrees
  chirality              +1 or -1: change of the number across the cut towards growing angle; may be left out, then
                         tl_sense.py finds it before the label stage
  ct_mask_level          pyramid level of the CT that is used to tell papyrus from air
  ct_mask_ratio          voxels of the surface level per voxel of that mask
  air                    grey value between air and papyrus
OUT receives mask.npz, solve.cfg (core line and cut for tl_label), run.json, and per chunk the files of tl_sheetlets.
With the environment variable HG=1 also the height maps that the evidence stage needs. A chunk is N window layers of 24
voxels; neighbouring chunks share one layer. Finished chunks (cNNNNN.ok) are kept, so an interrupted run goes on.
--blocks makes only a few chunks, spread over the height; they are the same as in the whole run, which keeps them.
"""

import argparse
import itertools
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata
from tl_sense import spread
from vz import Z

LAYER, MARGIN = 24, 48  # voxels: height of a window layer, and what tl_sheetlets needs above and below a chunk


class Mask:
    """Where there is papyrus: a mask of the whole scroll at a coarse CT level, kept packed (1 bit per voxel)."""

    def __init__(self, cfg, out):
        file = os.path.join(out, "mask.npz")
        if not os.path.exists(file):
            self.build(cfg, file)
        d = np.load(file)
        self.bits, self.width, self.ratio = d["m"], int(d["n"]), cfg["ct_mask_ratio"]

    @staticmethod
    def build(cfg, file):
        """Threshold, close gaps, fill holes, drop small parts, grow by 2 voxels. Works in slabs to save memory."""
        ct = Z(cfg["ct"], cfg["ct_mask_level"], workers=16, cache=False)
        nz, ny, nx = ct.shape
        bits = np.zeros((nz, ny, (nx + 7) // 8), np.uint8)
        overlap, kept = 10, {}  # kept: chunks that the next slab reads again

        def chunk(index):
            if index not in kept:
                kept[index] = ct.chunk(index)
            return kept[index]

        for z in range(0, nz, 96):
            a, b = max(0, z - overlap), min(nz, z + 96 + overlap)
            for index in [i for i in kept if (i[0] + 1) * ct.chunks[0] <= a]:
                del kept[index]
            smooth = ndi.uniform_filter(ct.read((a, b), (0, ny), (0, nx), chunk=chunk).astype(np.float32), 3)
            solid = ndi.binary_closing(np.pad(smooth > cfg.get("air", 65), 4), iterations=3)[4:-4, 4:-4, 4:-4]
            for k in range(len(solid)):
                solid[k] = ndi.binary_fill_holes(solid[k])
            solid = ndi.binary_opening(solid, iterations=2)[z - a : min(nz, z + 96) - a]
            bits[z : z + len(solid)] = np.packbits(solid, axis=-1)
        # connected parts are found at half resolution or less; those below 0.2 % of the largest one are dropped
        step = max(2, int(np.ceil((nz * ny * nx / 6e7) ** (1 / 3))))
        parts, n = ndi.label(np.unpackbits(bits[::step, ::step], axis=-1)[..., :nx:step])
        if n > 1:
            size = np.bincount(parts.ravel())
            size[0] = 0
            keep = ndi.binary_dilation((size > 0.002 * size.max())[parts], iterations=2)
            del parts
            for z in range(0, nz, 64):
                e = min(nz, z + 64)
                full = keep[np.arange(z, e) // step][:, np.arange(ny) // step][:, :, np.arange(nx) // step]
                bits[z:e] &= np.packbits(full, axis=-1)
        grown = np.zeros_like(bits)
        for z in range(0, nz, 64):
            a, b = max(0, z - 2), min(nz, z + 66)
            solid = np.unpackbits(bits[a:b], axis=-1)[..., :nx].astype(bool)
            solid = ndi.binary_dilation(solid, iterations=2)[z - a : min(nz, z + 64) - a]
            grown[z : z + 64] = np.packbits(solid, axis=-1)
        np.savez_compressed(file + ".part.npz", m=grown, n=nx)
        os.replace(file + ".part.npz", file)

    def planes(self, a, b):
        return np.unpackbits(self.bits[a:b], axis=-1)[..., : self.width].astype(bool)

    def zrange(self):
        z = np.nonzero(self.bits.any((1, 2)))[0]
        return int(z[0]), int(z[-1]) + 1


def read_bits(surface, mask, mask_z0, ratio, box, kept):
    """Surface voxels of a box inside the mask, packed along x (the box starts at a multiple of 24 in x).

    mask holds the mask planes from plane mask_z0 on. kept: compressed chunks that the next box may need again."""
    z0, z1, y0, y1, x0, x1 = box
    out = np.zeros((z1 - z0, y1 - y0, (x1 - x0 + 7) // 8), np.uint8)
    size = surface.chunks
    for k in [k for k in kept if (k[0] + 1) * size[0] <= z0]:
        del kept[k]

    def copy(index):
        lo = [max(a, i * n) for a, i, n in zip((z0, y0, x0), index, size)]
        hi = [min(b, (i + 1) * n) for b, i, n in zip((z1, y1, x1), index, size)]
        limits = (10**9, mask.shape[1], mask.shape[2])
        g = [np.minimum(np.arange(a, b) // ratio, n - 1) for a, b, n in zip(lo, hi, limits)]  # voxel -> mask voxel
        g[0] = np.minimum(g[0] - mask_z0, mask.shape[0] - 1)
        m = mask[g[0][0] : g[0][-1] + 1, g[1][0] : g[1][-1] + 1, g[2][0] : g[2][-1] + 1]
        if not m.any():
            return
        if index not in kept:
            kept[index] = surface.raw(index)
        voxels = surface.decode(kept[index])
        if voxels is None:
            return
        voxels = voxels[tuple(slice(a - i * n, b - i * n) for a, b, i, n in zip(lo, hi, index, size))] > 0
        if not m.all():
            voxels = voxels & m[g[0] - g[0][0]][:, g[1] - g[1][0]][:, :, g[2] - g[2][0]]
        packed, first = np.packbits(voxels, axis=-1), (lo[2] - x0) // 8
        out[lo[0] - z0 : hi[0] - z0, lo[1] - y0 : hi[1] - y0, first : first + packed.shape[2]] = packed

    touched = [range(a // n, (b - 1) // n + 1) for a, b, n in zip((z0, y0, x0), (z1, y1, x1), size)]
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(copy, itertools.product(*touched)))
    return out


def write_solve_cfg(cfg, file):
    """Core line and numbering cut as a text file for tl_label."""
    if "core" in cfg:
        rows = cfg["core"]
    else:
        q = 2.0 ** vesdata.ct_level(cfg)
        rows = [[(c[k] + 0.5) / q - 0.5 for k in "zxy"] for c in cfg["umbilicus"]["control_points"]]
    with open(file, "w") as f:
        if cfg.get("chirality") is not None:
            f.write(f"chirality {cfg['chirality']}\n")
        f.write(f"cut {cfg.get('cut', 0)}\n")
        for row in sorted(rows):
            f.write("core " + " ".join("%.2f" % v for v in row) + "\n")
    return rows


def extent(hit, ratio, size, multiple):
    """First and last voxel of a mask profile with a margin of 12 voxels; the first one a multiple of `multiple`."""
    k = np.nonzero(hit)[0]
    return max(0, int(k[0]) * ratio - 12) // multiple * multiple, min(size, (int(k[-1]) + 1) * ratio + 12)


def band(mask, surface, z0=None, z1=None):
    """First plane and end plane of a run: those that are asked for, else where the papyrus begins and ends; and the window layers"""
    papyrus = mask.zrange()
    z0 = z0 if z0 is not None else papyrus[0] * mask.ratio
    z1 = z1 if z1 is not None else min(surface.shape[0], papyrus[1] * mask.ratio)
    return z0, z1, z0 // LAYER, -(-z1 // LAYER)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("--z0", type=int, help="first plane (default: where the papyrus starts)")
    ap.add_argument("--z1", type=int, help="end plane")
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--layers", type=int, default=12, help="window layers per chunk; fewer need less memory")
    ap.add_argument("--tmp", help="folder for the bit file of a chunk (default: OUT)")
    ap.add_argument("--blocks", type=int, help="make only this many chunks, spread over the height")
    a = ap.parse_args()
    t0 = time.time()
    with open(a.config) as f:
        cfg = json.load(f)
    os.makedirs(a.out, exist_ok=True)
    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads))
    surface = Z(cfg["surface"], cfg["level"], cache=False, workers=16)
    mask = Mask(cfg, a.out)
    ratio, papyrus = mask.ratio, mask.zrange()
    z0, z1, first, last = band(mask, surface, a.z0, a.z1)
    chunks, kept = [], {}
    core = write_solve_cfg(cfg, os.path.join(a.out, "solve.cfg"))
    print(f"{cfg['scroll']}: level {cfg['level']} z {z0}-{z1}, window layers {first}-{last}", flush=True)
    starts = range(first, last, a.layers)
    for layer in spread(starts, a.blocks) if a.blocks else starts:
        top = min(last, layer + a.layers + 1)  # neighbouring chunks share one layer
        if top - layer < 2 and chunks:
            break
        prefix = os.path.join(a.out, "c%05d" % layer)
        chunks.append(prefix)
        if os.path.exists(prefix + ".ok"):
            continue
        t1 = time.time()
        box_z0, box_z1 = max(0, layer * LAYER - MARGIN) // 3 * 3, min(surface.shape[0], top * LAYER + MARGIN)
        m = mask.planes(box_z0 // ratio, -(-box_z1 // ratio))
        if not m.any():
            chunks.pop()
            continue
        y0, y1 = extent(m.any((0, 2)), ratio, surface.shape[1], 3)
        x0, x1 = extent(m.any((0, 1)), ratio, surface.shape[2], 24)
        bits = read_bits(surface, m, box_z0 // ratio, ratio, (box_z0, box_z1, y0, y1, x0, x1), kept)
        file = os.path.join(a.tmp or a.out, f"bits_{os.getpid()}.bin")
        bits.tofile(file)
        sizes = [bits.shape[0], y1 - y0, x1 - x0, box_z0, y0, x0, layer, top]
        del bits, m
        t2 = time.time()
        p = subprocess.run(
            [os.path.join(HERE, "tl_sheetlets"), file, *map(str, sizes), prefix],
            env=env,
            stderr=subprocess.PIPE,
            text=True,
        )
        os.remove(file)
        if p.returncode:
            sys.exit(p.stderr)
        with open(prefix + ".ok.part", "w") as f:
            f.write(p.stderr)
        os.replace(prefix + ".ok.part", prefix + ".ok")
        print(
            f"  layers {layer}-{top - 1} ({(layer - first) / max(1, last - first):.0%}) y {y0}-{y1} x {x0}-{x1} "
            f"{p.stderr.strip().splitlines()[-2][-150:]} | read {t2 - t1:.0f}s, sheetlets {time.time() - t2:.0f}s, "
            f"total {time.time() - t0:.0f}s",
            flush=True,
        )
    if not chunks:
        sys.exit(f"no papyrus in planes {z0} to {z1}. Planes are voxels of the surface level; the roll lies at {papyrus[0] * ratio} to {papyrus[1] * ratio}")
    names = [os.path.basename(c) for c in chunks]
    with open(os.path.join(a.out, "run.json"), "w") as f:
        json.dump(dict(cfg, core=core, z0=z0, z1=z1, layers=[first, last], chunk_layers=a.layers, chunks=names), f)


if __name__ == "__main__":
    main()
