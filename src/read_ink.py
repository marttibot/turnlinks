#!/usr/bin/env python3
"""Looks for ink along finished surfaces with a public ink reader for 9 um scans. No GPU is needed.
Part of TurnLinks, MIT licence.

usage: read_ink.py FLAT CT.zarr/0 READER OUT --page high|low [--turns 10:20] [--strips] [--stride 288] [--procs 2]
                   [--z 11000:14500] [--px 0.05] [--middle 15] [--toward out]

FLAT        output of flatten.py (with --strips its joined turns): surfaces whose lengths are right
CT          the pyramid level of the original scan with voxels of 8 to 10 um; the lossy copies lose strokes
READER      reader-v4 or reader-v3 (Domenico Russo), argus-v3 (ruiconte) or ink-9um (Vesuvius Challenge team), all MIT licence:
            fetched once from Hugging Face; or a file with weights of the same network
OUT         gets OUT/NAME.png (white = ink, 0.05 mm per pixel) and NAME.mask.png, for roll.py --ink; and
            OUT/tiles_*.npz, so that a run that was stopped goes on
--middle    um from the surface out to the middle of the sheet. Our surfaces lie on its inner side, like the m7 prediction: 15.
            0 for surfaces that run through the middle, like most published segments
--toward    side that is read: core (default; the written side of a roll faces the core) or out (as a control)

17 layers of the scan, one voxel apart and with the sheet in the middle, are cut out along the surface in tiles of 384 x 384
pixels (one pixel = one voxel) and given to the network (reader_net.py). Neighbouring tiles overlap and are blended. Tiles
that lie close to each other in the scroll are done one after the other, on all turns, so that every part of the scan is
read about once. Needs PyTorch (the CPU version is enough): about 1.5 s per tile on one core with AMX, 16 tiles per cm2.
"""

import argparse
import glob
import hashlib
import json
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layers as sheet_layers  # noqa: E402
import vesdata  # noqa: E402

TILE, SMALL = 384, 4  # pixels; the network's picture is kept at a quarter of the size
DEPTHS = np.arange(-8, 9, dtype=np.float32)
READERS = {  # address on Hugging Face, and SHA-256 of the file
    "reader-v4": ("domenicor046/reader-v4/resolve/main/reader-v4.pth", "d3bf96b910916d0a9653aaaf11d6033cbc17b3db32c0130a56084917fab8fecb"),
    "reader-v3": ("domenicor046/reader-v3/resolve/main/reader-v3.pth", "ea405417450abd8ace1b8ff79ebce3adb646c5e48ab95da46844d77efe984d8a"),
    "argus-v3": ("ruiconte/argus-v3/resolve/main/argus-v3.pth", "2d887d2bffaadcefae1507bea269e04e1e79c47a6320cce6071d701b4089bbe3"),
    "ink-9um": ("scrollprize/ink_9um/resolve/main/hybrid_3d2d-seed43/step-020000.pth", "b89b2ebcf49d71712c6c38631eec2306966c1602e80aa6f32a1d6123b0bdf1c9"),
}


def weights(name):
    """File with the weights of a reader: a file as it is, or one of READERS, which is fetched once."""
    if name not in READERS:
        if not os.path.exists(name):
            sys.exit(f"{name} is no file and none of {', '.join(READERS)}")
        return name
    address, digest = READERS[name]
    folder = os.path.join(os.environ.get("VZ_CACHE") or os.path.join(HERE, "..", "cache"), "readers")
    file = os.path.join(folder, name + ".pth")
    if not os.path.exists(file):
        print(f"fetching {name} from https://huggingface.co/{address}", flush=True)
        data = vesdata.fetch("https://huggingface.co/" + address)
        if data is None or hashlib.sha256(data).hexdigest() != digest:
            sys.exit("the weights at this address are not the ones that we know")
        os.makedirs(folder, exist_ok=True)
        with open(file + ".part", "wb") as f:
            f.write(data)
        os.replace(file + ".part", file)
    return file


def only(folder, **about):
    """A folder keeps what belongs to one reader, scan and page; others must not be mixed in."""
    os.makedirs(folder, exist_ok=True)
    note = folder + "/made_with.json"
    if os.path.exists(note):
        with open(note) as f:
            old = json.load(f)
        if old != about:
            sys.exit(f"{folder} was made with {old}; use another folder for {about}")
    with open(note, "w") as f:
        json.dump(about, f)


class Surface:
    """Positions (z, y, x in voxels of the scan) and normals of one flat surface, turned as the page is read."""

    def __init__(self, folder, page, toward, middle=0.0):
        with open(folder + "/meta.json") as f:
            meta = json.load(f)
        self.name, self.folder = os.path.basename(folder), folder
        self.scale = round(1 / meta["scale"][0])  # pixels per grid step
        grid = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(np.float32) for c in "zyx"], -1)
        there = grid[..., 0] > 0
        if os.path.exists(folder + "/support.tif"):
            there &= tifffile.imread(folder + "/support.tif") > 0
        grid[~there] = np.nan
        if meta.get("normal_outward_sign", 1) < 0:  # the same turns and mirrors as in unroll_volume.py --page
            grid = grid[:, ::-1]
        if page == "high":
            grid = grid[::-1, ::-1]
        self.grid = np.ascontiguousarray(grid)
        self.there = np.isfinite(self.grid[..., 0])
        normal = sheet_layers.normals_of(self.grid)
        core = np.array(sorted(meta["numbering"]["core_end"]), float)
        z = self.grid[..., 0]
        out = np.stack([np.zeros_like(z), self.grid[..., 1] - np.interp(z, core[:, 0], core[:, 2]), self.grid[..., 2] - np.interp(z, core[:, 0], core[:, 1])], -1)
        side = np.sign(np.nanmedian((normal * out).sum(-1)))  # +1: the normals point away from the core
        self.grid += np.nan_to_num(normal) * np.float32(side * middle / meta["voxel_size_um"])  # to the middle of the sheet
        self.normal = normal * np.float32(-side if toward == "core" else side)  # layers run from the outer side to the core
        self.angle = np.arctan2(out[..., 1], out[..., 2])
        self.radius = np.hypot(out[..., 1], out[..., 2])

    def tiles(self, stride, heights):
        """Upper left corners of the tiles, with a key that puts neighbours in the scroll next to each other."""
        rows, cols = (n * self.scale for n in self.there.shape)
        out = []
        for r in range(-stride // 4, max(1, rows - TILE // 4), stride):
            for c in range(-stride // 4, max(1, cols - TILE // 4), stride):
                box = tuple(slice(max(0, a // self.scale), max(1, (a + TILE) // self.scale)) for a in (r, c))
                there = self.there[box]
                if there.sum() < 0.12 * (TILE / self.scale) ** 2:
                    continue
                z, radius = np.nanmedian(self.grid[box][..., 0]), np.nanmedian(self.radius[box])
                if heights and not heights[0] <= z < heights[1]:
                    continue
                a = self.angle[box][there]
                angle = np.arctan2(np.sin(a).mean(), np.cos(a).mean())
                out.append((int(z // 512), int((angle + np.pi) / (2 * np.pi) * 12), float(radius), r, c))
        return out


def work(job):
    """One process: its share of the tiles."""
    number, a, plan = job
    import torch

    import reader_net

    torch.set_num_threads(1)
    net = reader_net.load(a.reader)
    chunks = sheet_layers.Chunks(vesdata.Array(a.ct), keep=a.keep)
    surfaces, done, start, count = {}, [], time.time(), 0
    part = len(glob.glob(f"{a.out}/tiles_{number}_*.npz"))

    def save():
        nonlocal done, part
        if done:
            file = f"{a.out}/tiles_{number}_{part:04d}.npz"
            np.savez(file[:-4] + ".part.npz", name=np.array([d[0] for d in done]), at=np.array([d[1] for d in done]), ink=np.stack([d[2] for d in done]))
            os.replace(file[:-4] + ".part.npz", file)
            done, part = [], part + 1

    for n, (name, r, c) in enumerate(plan):
        if name not in surfaces:
            while len(surfaces) >= a.surfaces:
                surfaces.pop(next(iter(surfaces)))
            surfaces[name] = Surface(name, a.page, a.toward, a.middle)
        s = surfaces.pop(name)
        surfaces[name] = s  # the ones used last stay
        volume = sheet_layers.layers(chunks, s.grid, s.normal, s.scale, (r, r + TILE, c, c + TILE), DEPTHS)
        if volume.any():
            with torch.inference_mode(), torch.autocast("cpu", dtype=torch.bfloat16):
                ink = net(torch.from_numpy(reader_net.normalise(volume))[None])
            ink = torch.sigmoid(ink.float())[0].numpy()
            ink = ink.reshape(TILE // SMALL, SMALL, TILE // SMALL, SMALL).mean((1, 3))
            done.append((s.name, (r, c), np.round(ink * 255).astype(np.uint8)))
            count += 1
        if len(done) >= 100:
            save()
        if n % 100 == 99:
            print(f"  process {number}: {n + 1} of {len(plan)} tiles, {(time.time() - start) / max(count, 1):.2f} s per tile, {chunks.read} chunks read", flush=True)
    save()


def assemble(folder, a):
    """All tiles of one surface blended into one picture."""
    s = Surface(folder, a.page, a.toward)
    rows, cols = (n * s.scale // SMALL for n in s.there.shape)
    size, edge = TILE // SMALL, TILE // SMALL
    window = np.maximum(np.outer(np.hanning(size + 2)[1:-1], np.hanning(size + 2)[1:-1]), 1e-3).astype(np.float32)
    total, weight = (np.zeros((rows + 2 * edge, cols + 2 * edge), np.float32) for _ in range(2))
    for f in sorted(glob.glob(a.out + "/tiles_*_[0-9][0-9][0-9][0-9].npz")):
        with np.load(f) as d:
            for i in np.flatnonzero(d["name"] == s.name):
                r, c = (int(v) // SMALL + edge for v in d["at"][i])
                total[r : r + size, c : c + size] += d["ink"][i] * window
                weight[r : r + size, c : c + size] += window
    if not weight.any():
        return False
    picture = (total / np.maximum(weight, 1e-6))[edge:-edge, edge:-edge]
    there = cv2.resize(s.there.astype(np.uint8), (cols, rows), interpolation=cv2.INTER_NEAREST) * (weight[edge:-edge, edge:-edge] > 0)
    wide, high = (round(n * SMALL * a.um / 1000 / a.px) for n in (cols, rows))
    picture = cv2.resize(picture, (wide, high), interpolation=cv2.INTER_AREA)
    there = cv2.resize(there, (wide, high), interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(f"{a.out}/{s.name}.png", np.round(picture * there).astype(np.uint8))
    cv2.imwrite(f"{a.out}/{s.name}.mask.png", there * 255)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flat")
    ap.add_argument("ct")
    ap.add_argument("reader")
    ap.add_argument("out")
    ap.add_argument("--page", choices=["high", "low"], required=True)
    ap.add_argument("--turns", help="first:last+1")
    ap.add_argument("--strips", action="store_true")
    ap.add_argument("--stride", type=int, default=288)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--z", help="heights in voxels of the scan, from:to")
    ap.add_argument("--px", type=float, default=0.05)
    ap.add_argument("--um", type=float, default=8.64, help="voxel of the scan")
    ap.add_argument("--middle", type=float, default=15.0)
    ap.add_argument("--toward", choices=["core", "out"], default="core")
    ap.add_argument("--keep", type=int, default=350, help="chunks of the scan (2 MB each) that every process keeps in memory")
    ap.add_argument("--surfaces", type=int, default=12, help="surfaces that every process keeps in memory")
    a = ap.parse_args()
    folders = [os.path.dirname(f) for f in sorted(glob.glob(f"{a.flat}/{'strips' if a.strips else 'windings'}/*/meta.json"))]
    if a.turns:
        first, last = map(int, a.turns.split(":"))
        folders = [f for f in folders if first <= int(os.path.basename(f)[1:5]) < last]
    if not folders:
        sys.exit("no surfaces in " + a.flat)
    a.reader = weights(a.reader)
    only(a.out, reader=os.path.basename(a.reader), ct=a.ct, page=a.page, toward=a.toward, middle=a.middle)
    done = set()
    for f in glob.glob(a.out + "/tiles_*_[0-9][0-9][0-9][0-9].npz"):
        with np.load(f) as d:
            done |= {(n, *at) for n, at in zip(d["name"].tolist(), d["at"].tolist())}
    heights = tuple(map(float, a.z.split(":"))) if a.z else None
    plan = []
    for f in folders:
        plan += [(key, f, r, c) for *key, r, c in Surface(f, a.page, a.toward).tiles(a.stride, heights) if (os.path.basename(f), r, c) not in done]
    plan.sort()
    print(f"{len(folders)} surfaces, {len(done)} tiles done, {len(plan)} to do", flush=True)
    if plan:
        places = sorted({tuple(key[:2]) for key, *_ in plan})  # whole neighbourhoods for every process
        share = {p: i * a.procs // len(places) for i, p in enumerate(places)}
        jobs = [(i, a, [p[1:] for p in plan if share[tuple(p[0][:2])] == i]) for i in range(a.procs)]
        with ProcessPoolExecutor(a.procs, multiprocessing.get_context("spawn")) as pool:  # ends with an error if a process is killed
            list(pool.map(work, jobs))
    made = sum(assemble(f, a) for f in folders)
    print(f"{a.out}: {made} pictures", flush=True)


if __name__ == "__main__":
    main()
