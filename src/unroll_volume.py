#!/usr/bin/env python3
"""Unrolls any 3D volume of the scan along finished surfaces: an ink prediction, a fibre map, the CT itself.
Part of TurnLinks, MIT licence.

usage: unroll_volume.py SURFACES ZARR OUT --um 19.2 [--px 0.05] [--depth=-60:60] [--turns 10:20] [--strips] [--mean]
                        [--page high|low]

SURFACES  the surfaces of a run, or the output of flatten.py (its windings/ folder, with --strips its strips/ folder), or any
          folder with windings/NAME/{x,y,z}.tif and meta.json, or with NAME/..., as "live" saves single sheets
ZARR      one pyramid level of the volume: a folder, an address, or a path in the open data of the Vesuvius Challenge, as in the
          configurations (PHerc0332/volumes/NAME.zarr/2). It must have the frame of the scan
--um      voxel size of this level in micrometres
--px      millimetres per pixel of the pictures
--depth   from:to in micrometres, outward is positive: the largest value in this range along the normal is shown.
          Our surfaces lie on the inner, written side of the sheet, like the m7 prediction; the middle of the papyrus is
          about 15 um further out. So --depth=-45:35 looks for ink, and --depth=-5:35 --mean shows the fibres
--mean    the mean instead of the largest value
--page    pictures as the reader saw the page: from the side of the core, not mirrored, with the top of the page at high
          or at low z (Scroll 1: high). Without it OUT/w+012.png has the rows and columns of the tifxyz files, like the
          fibre pictures, and unrolled_map.py --pictures OUT can put all turns in one map
OUT/w+012.mask.png says where there is surface.

Every chunk of the volume is read once for all turns. Memory: about 2 bytes per pixel of all pictures (5 with --mean) and 0.5 GB;
--turns takes a part.
"""

import argparse
import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numba
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata
import vz

PIECE = 32  # vertices along the side of the pieces in which a picture is made


@numba.njit(fastmath=True)
def sample(chunk, points, normals, steps, best, total, count):
    """Trilinear values of one chunk at points + step * normal: the largest one, their sum and their number. Positions
    outside the chunk are left to the other chunks."""
    nz, ny, nx = chunk.shape
    for i in range(len(points)):
        for s in steps:
            z, y, x = points[i, 0] + s * normals[i, 0], points[i, 1] + s * normals[i, 1], points[i, 2] + s * normals[i, 2]
            a, b, c = int(np.floor(z)), int(np.floor(y)), int(np.floor(x))
            if a < 0 or b < 0 or c < 0 or a >= nz or b >= ny or c >= nx:
                continue
            a1, b1, c1 = min(a + 1, nz - 1), min(b + 1, ny - 1), min(c + 1, nx - 1)
            f, g, h = z - a, y - b, x - c
            low = (1 - g) * ((1 - h) * chunk[a, b, c] + h * chunk[a, b, c1]) + g * ((1 - h) * chunk[a, b1, c] + h * chunk[a, b1, c1])
            top = (1 - g) * ((1 - h) * chunk[a1, b, c] + h * chunk[a1, b, c1]) + g * ((1 - h) * chunk[a1, b1, c] + h * chunk[a1, b1, c1])
            v = (1 - f) * low + f * top
            best[i] = max(best[i], v)
            total[i] += v
            count[i] += 1


class Turn:
    """Vertices and normals of one surface in voxels of the volume, its picture, and the pieces of the picture."""

    def __init__(self, folder, um, px):
        import tifffile

        meta = vesdata.about(folder)
        self.name = os.path.basename(folder)
        self.sign = meta.get("normal_outward_sign", 1)
        grid = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(np.float32) for c in "zyx"], -1)
        there = grid[..., 0] > 0
        if os.path.exists(folder + "/support.tif"):
            there &= tifffile.imread(folder + "/support.tif") > 0
        ratio = um / meta["voxel_size_um"]  # level-0 voxels per voxel of the volume
        grid = (grid + 0.5) / ratio - 0.5
        hole = np.where(there[..., None], grid, np.nan)
        rows, cols = there.shape
        self.scale = meta["voxel_size_um"] / meta["scale"][0] / 1000 / px  # pixels per grid step
        self.size = max(1, round(rows * self.scale)), max(1, round(cols * self.scale))
        self.values, self.there = np.zeros(self.size, np.uint8), np.zeros(self.size, bool)
        self.total, self.count = np.zeros(self.size, np.uint16), np.zeros(self.size, np.uint8)  # only used with --mean
        self.pieces = []
        if min(rows, cols) < 3:
            return
        n = np.cross(np.gradient(hole, axis=0), np.gradient(hole, axis=1)) * meta.get("normal_outward_sign", 1)
        length = np.linalg.norm(n, axis=-1, keepdims=True)
        n = np.nan_to_num(n / np.maximum(length, 1e-9))  # points away from the core; 0 beside holes
        # seven channels: position, normal, and 1 where there is surface; everything 0 in holes
        self.data = np.concatenate([np.where(there[..., None], grid, 0), n, there[..., None]], -1).astype(np.float32)
        for r in range(0, rows, PIECE):
            for c in range(0, cols, PIECE):
                part = hole[max(0, r - 1) : r + PIECE + 1, max(0, c - 1) : c + PIECE + 1].reshape(-1, 3)
                part = part[np.isfinite(part[:, 0])]
                if len(part):
                    self.pieces.append((r, c, part.min(0), part.max(0)))

    def pixels(self, r, c):
        """Positions and normals of the pixels of one piece, and where they are in the picture."""
        k, (h, w) = self.scale, self.size
        y = np.arange(int(np.ceil(r * k)), min(h, int(np.ceil((r + PIECE) * k))))
        x = np.arange(int(np.ceil(c * k)), min(w, int(np.ceil((c + PIECE) * k))))
        if not len(y) or not len(x):
            return None
        r0, c0 = max(0, r - 2), max(0, c - 2)
        part = self.data[r0 : r + PIECE + 2, c0 : c + PIECE + 2]
        gx, gy = np.meshgrid((x + 0.5) / k - 0.5 - c0, (y + 0.5) / k - 0.5 - r0)
        gx, gy = gx.astype(np.float32), gy.astype(np.float32)
        out = [
            cv2.remap(part[..., a : a + 4], gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(len(gx), -1, b)
            for a, b in ((0, 4), (3, 4))
        ]
        weight = out[1][..., 3]
        good = (weight > 0.5) & (np.abs(out[1][..., :3]).sum(-1) > 0.1)
        p, n = out[0][..., :3][good] / weight[good][:, None], out[1][..., :3][good]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        yy, xx = np.nonzero(good)
        return p, n, yy + y[0], xx + x[0]


def draw(chunk, origin, pieces, steps, pad, mean):
    """Adds what one chunk of the volume contributes to the pictures."""
    for t, r, c, _, _ in pieces:
        found = t.pixels(r, c)
        if found is None:
            continue
        p, n, y, x = found
        p = p - origin.astype(np.float32)
        near = ((p > -pad) & (p < np.array(chunk.shape) + pad)).all(1)
        if not near.any():
            continue
        p, n, y, x = p[near], n[near], y[near], x[near]
        best, total, count = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32), np.zeros(len(p), np.int32)
        sample(chunk, p, n, steps, best, total, count)
        t.there[y, x] = True
        if mean:
            t.total[y, x] += np.round(total).astype(np.uint16)
            t.count[y, x] += count.astype(np.uint8)
        else:
            t.values[y, x] = np.maximum(t.values[y, x], np.clip(best, 0, 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surfaces")
    ap.add_argument("volume")
    ap.add_argument("out")
    ap.add_argument("--um", type=float, required=True)
    ap.add_argument("--px", type=float, default=0.05)
    ap.add_argument("--depth", default="-60:60")
    ap.add_argument("--turns", help="first:last+1")
    ap.add_argument("--strips", action="store_true", help="the joined turns in strips/ instead of single ones")
    ap.add_argument("--mean", action="store_true")
    ap.add_argument("--page", choices=["high", "low"], help="pictures as the reader saw the page; its top is at high or low z")
    a = ap.parse_args()
    folders = glob.glob(f"{a.surfaces}/{'strips' if a.strips else 'windings'}/*/meta.json") or glob.glob(f"{a.surfaces}/*/meta.json")
    folders = sorted(os.path.dirname(f) for f in folders)
    if a.turns:
        first, last = map(int, a.turns.split(":"))
        folders = [f for f in folders if first <= int(os.path.basename(f)[1:5]) < last]
    turns = [Turn(f, a.um, a.px) for f in folders]
    turns = [t for t in turns if t.pieces]
    if not turns:
        sys.exit("no surfaces in " + a.surfaces)
    vol = vesdata.Array(a.volume if os.path.isdir(a.volume) else vz.address(a.volume), threads=3)
    os.makedirs(a.out, exist_ok=True)
    inner, outer = (float(v) / a.um for v in a.depth.split(":"))
    steps = np.linspace(inner, outer, int(np.ceil(outer - inner)) + 1).astype(np.float32)
    if a.mean and len(steps) > 255:
        sys.exit("--mean takes at most 255 samples: take a coarser level of the volume, or less depth")
    pad, side = max(abs(inner), abs(outer)) + 1, np.array(vol.chunks)
    pieces = [(t, *p) for t in turns for p in t.pieces]
    first = np.maximum(np.array([p[3] for p in pieces]) - pad, 0) // side
    last = np.minimum(np.array([p[4] for p in pieces]) + pad, np.array(vol.shape) - 1) // side
    todo = {}  # chunk -> the pieces that may touch it
    for i, (p, q) in enumerate(zip(first.astype(int), last.astype(int))):
        for b in np.ndindex(*np.maximum(q - p + 1, 0)):
            todo.setdefault(tuple(p + b), []).append(i)
    order = sorted(todo)
    with ThreadPoolExecutor(3) as pool:  # reads three chunks ahead
        coming = [pool.submit(vol.chunk, c) for c in order[:3]]
        for k, c in enumerate(order):
            chunk = coming.pop(0).result()
            if k + 3 < len(order):
                coming.append(pool.submit(vol.chunk, order[k + 3]))
            if chunk is not None:
                draw(np.ascontiguousarray(chunk), np.array(c) * side, [pieces[i] for i in todo[c]], steps, pad, a.mean)
    for t in turns:
        if a.mean:
            t.values = np.round(t.total / np.maximum(t.count, 1)).astype(np.uint8)
        for end, picture in ((".png", t.values), (".mask.png", t.there.astype(np.uint8) * 255)):
            if a.page:  # seen from the core, with the top of the page up
                picture = cv2.flip(picture, 1) if t.sign < 0 else picture
                picture = cv2.rotate(picture, cv2.ROTATE_180) if a.page == "high" else picture
            cv2.imwrite(f"{a.out}/{t.name}{end}", picture)
    print(f"{a.out}: {len(turns)} {'strips' if a.strips else 'turns'}")


if __name__ == "__main__":
    main()
