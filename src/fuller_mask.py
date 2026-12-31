"""A fuller surface prediction: the published one, and the sheets that it leaves out where papyrus is pressed together.

    python3 src/fuller_mask.py CONFIG OUT --planes 960:1440 [--part 1/4] [--plain]

The sheets are found by tight-sheets (https://github.com/Caf3z1n/tight-sheets), version 1, by Caf3z1n: a small network that looks at the scan and
at the published prediction. This is code of our own for it; the weights (CC BY-NC 4.0, 23 MB) are fetched from its repository, always the same version.
It needs PyTorch, but no graphics card. --planes: as a run counts them. --part K/N: only every N-th block, for several machines. --plain: without the
network, the published prediction alone goes the same way.

OUT is a zarr group with the levels 0 and 1 of the published one: write it as "surface" into the configuration."""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import vesdata
from vz import Z

WEIGHTS = "https://raw.githubusercontent.com/Caf3z1n/tight-sheets/3e8f51e8570bb90b5f653bdf36a972af028cb7e2/weights/tight_sheets.pt"
SIDE, EDGE = 128, 16  # voxels: what the network sees at a time, and how much of it is left out at each face
KEPT = SIDE - 2 * EDGE  # 96: also the side of a chunk of OUT
THRESHOLD, REACH = -0.4, 3.0  # of tight-sheets: marked from here on; and so far to either side of a voxel lie the sheets that a valley parts
HALF = 4  # of the 8 voxels of level 0, so many make a voxel of level 1


def network(torch):
    """tight-sheets, version 1: scan and published prediction in; band of the sheets (and a second answer that is not used) out"""
    nn = torch.nn

    class Two(nn.Module):  # two convolutions and a short cut; the names are those of its weights
        def __init__(self, a, b, step=1):
            super().__init__()
            self.c1, self.n1 = nn.Conv3d(a, b, 3, step, 1, bias=False), nn.InstanceNorm3d(b, affine=True)
            self.c2, self.n2 = nn.Conv3d(b, b, 3, 1, 1, bias=False), nn.InstanceNorm3d(b, affine=True)
            self.sk = nn.Conv3d(a, b, 1, step, bias=False) if a != b or step > 1 else nn.Identity()

        def forward(self, x):
            y = nn.functional.leaky_relu(self.n1(self.c1(x)), 0.01)
            return nn.functional.leaky_relu(self.n2(self.c2(y)) + self.sk(x), 0.01)

    class Net(nn.Module):
        def __init__(self, wide):
            super().__init__()
            pairs = list(zip(wide, wide[1:]))
            self.e = nn.ModuleList([Two(2, wide[0])] + [nn.Sequential(Two(a, b, 2), Two(b, b)) for a, b in pairs])
            self.u = nn.ModuleList([nn.ConvTranspose3d(b, a, 2, 2) for a, b in pairs][::-1])
            self.d = nn.ModuleList([Two(2 * a, a) for a, _ in pairs][::-1])
            self.o = nn.Conv3d(wide[0], 2, 1)

        def forward(self, x):
            kept = []
            for step in self.e:
                x = step(x)
                kept.append(x)
            for up, down, side in zip(self.u, self.d, kept[-2::-1]):
                x = down(torch.cat([up(x), side], 1))
            return self.o(x)

    file = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "turnlinks", "tight_sheets.pt")
    if not os.path.exists(file):
        os.makedirs(os.path.dirname(file), exist_ok=True)
        urllib.request.urlretrieve(WEIGHTS, file + ".part")
        os.replace(file + ".part", file)
    saved = torch.load(file, map_location="cpu", weights_only=True)  # numbers only: nothing in the file is run
    net = Net(tuple(int(v) for v in saved["widths"]))
    net.load_state_dict({k: v.float() for k, v in saved["ema"].items()})
    return net.eval(), saved["norm"]


def normalized(scan, how):
    x = scan.astype(np.float32)
    if how["kind"] == "ct":
        return (np.clip(x, how["lo"], how["hi"]) - how["mean"]) / max(how["std"], 1e-8)
    return (x - x.mean()) / max(float(x.std()), 1e-8)


def answer(torch, net, how, scan, mask):
    """-1 to 1 for every voxel of a cube of 128: from THRESHOLD on there is a sheet"""
    x = torch.from_numpy(np.stack([normalized(scan, how), mask.astype(np.float32) * 2 - 1])[None])
    with torch.inference_mode(), torch.autocast("cpu", torch.bfloat16, enabled=BF16):
        y = net(x)[0, 0]
    return (torch.sigmoid(y.float()) * 2 - 1).numpy()


BF16 = False


def parted(t, where):
    """The voxels of `where` with t above THRESHOLD, without the valleys between two sheets: voxels that are lower than what lies REACH to
    either side of them, across the sheet. (As ridge2.cut of tight-sheets does it.)"""
    from scipy.ndimage import gaussian_filter, map_coordinates

    on = (t > THRESHOLD) & where
    s = gaussian_filter(t, 0.7)
    at = np.argwhere(on)
    if not len(at):
        return on
    first = np.gradient(s)
    bend = np.empty((len(at), 3, 3), np.float32)
    for i in range(3):
        second = np.gradient(first[i])
        for j in range(3):
            bend[:, i, j] = second[j][on]
    w, v = np.linalg.eigh((bend + bend.transpose(0, 2, 1)) / 2)
    n = v[:, :, 2]
    a, b = (map_coordinates(s, (at + n * r).T, order=1, mode="nearest") for r in (REACH, -REACH))
    here = s[on]
    valley = (here < a) & (here < b) & (w[:, 2] > 0) & (w[:, 2] > np.abs(w[:, 0]) * 0.5)
    on[tuple(at[valley].T)] = False
    return on


def halved(mask):
    """Level 1 from level 0"""
    a, b, c = (n // 2 for n in mask.shape)
    return mask.reshape(a, 2, b, 2, c, 2).sum((1, 3, 5)) >= HALF


def header(shape, codec):
    return dict(shape=[int(n) for n in shape], chunks=[KEPT] * 3, dtype="|u1", compressor=codec.get_config(), fill_value=0, filters=None, order="C", zarr_format=2, dimension_separator="/")


def main():
    global BF16
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("--planes", required=True)
    ap.add_argument("--part", default="1/1")
    ap.add_argument("--plain", action="store_true")
    a = ap.parse_args()
    import numcodecs

    cfg = json.load(open(a.config))
    assert cfg["level"] == 1, "a run must read level 1 of the prediction"
    mask, fine = Z(cfg["surface"], 0, cache=False), vesdata.ct_level(cfg) - 1  # the level of the scan that has the voxels of level 0
    scan = Z(cfg["ct"], fine, cache=False)  # the scan itself, not the smaller copy of it that a run reads
    low, high = (2 * int(v) for v in a.planes.split(":"))
    k, n = map(int, a.part.split("/"))
    codec = numcodecs.Zstd(level=3)
    for level, shape in ((0, mask.shape), (1, [-(-v // 2) for v in mask.shape])):
        os.makedirs(f"{a.out}/{level}", exist_ok=True)
        with open(f"{a.out}/{level}/.zarray", "w") as f:
            json.dump(header(shape, codec), f)
    with open(f"{a.out}/.zgroup", "w") as f:
        f.write('{"zarr_format": 2}')
    if not a.plain:
        import torch

        torch.set_num_threads(os.cpu_count())
        net, how = network(torch)
        x, y = np.zeros([SIDE] * 3, np.uint8), np.zeros([SIDE] * 3, bool)
        took = {}
        for BF16 in (False, True):
            answer(torch, net, how, x, y)
            t = time.time()
            for _ in range(2):
                answer(torch, net, how, x, y)
            took[BF16] = (time.time() - t) / 2
        BF16 = took[True] < took[False]
        print(f"a cube takes {took[False]:.1f} s, {took[True]:.1f} s in bfloat16", flush=True)
    # columns of 2 x 2 x 2 chunks, so that every chunk of level 1 is made at once
    step = 2 * KEPT
    grid = [range(lo // step, -(-hi // step)) for lo, hi in zip((low, 0, 0), (min(high, mask.shape[0]), *mask.shape[1:]))]
    blocks = [(i, j, l) for i in grid[0] for j in grid[1] for l in grid[2]]
    blocks = [b for m, b in enumerate(blocks) if (b[0] * 7 + b[1] * 3 + b[2]) % n == k - 1]
    t0, cubes, seen, voxels = time.time(), 0, 0, np.zeros(2)

    def read(b):
        lo = np.array(b) * step - EDGE
        box = [(int(v), int(v) + step + 2 * EDGE) for v in lo]
        out = np.zeros([step + 2 * EDGE] * 3, bool)
        inner = [(max(0, p), min(q, s)) for (p, q), s in zip(box, mask.shape)]
        if any(p >= q for p, q in inner):
            return b, None, None
        there = tuple(slice(p - r, q - r) for (p, q), r in zip(inner, lo))
        out[there] = mask.read(*inner) > 0
        if not out[EDGE:-EDGE, EDGE:-EDGE, EDGE:-EDGE].any():
            return b, None, None
        if a.plain:
            return b, out, None
        v = np.zeros(out.shape, np.uint8)
        v[there] = scan.read(*inner)
        return b, out, v

    with ThreadPoolExecutor(3) as pool:
        for b, m, v in pool.map(read, blocks):
            if m is None:
                continue
            seen += 1
            new = np.zeros([step] * 3, bool)
            for c in np.ndindex(2, 2, 2):
                w = tuple(slice(q * KEPT, q * KEPT + SIDE) for q in c)
                inside = tuple(slice(q * KEPT, (q + 1) * KEPT) for q in c)
                if a.plain:
                    new[inside] = m[w][EDGE:-EDGE, EDGE:-EDGE, EDGE:-EDGE]
                elif m[w].any():
                    t = answer(torch, net, how, v[w], m[w])
                    new[inside] = parted(t, v[w] > 0)[EDGE:-EDGE, EDGE:-EDGE, EDGE:-EDGE]
                    cubes += 1
            voxels += m[EDGE:-EDGE, EDGE:-EDGE, EDGE:-EDGE].sum(), new.sum()
            for c in np.ndindex(2, 2, 2):
                part = new[tuple(slice(q * KEPT, (q + 1) * KEPT) for q in c)]
                if part.any():
                    name = "/".join(str(2 * p + q) for p, q in zip(b, c))
                    os.makedirs(os.path.dirname(f"{a.out}/0/{name}"), exist_ok=True)
                    with open(f"{a.out}/0/{name}", "wb") as f:
                        f.write(codec.encode(np.ascontiguousarray(part.astype(np.uint8) * 255)))
            part = halved(new)
            if part.any():
                name = "/".join(map(str, b))
                os.makedirs(os.path.dirname(f"{a.out}/1/{name}"), exist_ok=True)
                with open(f"{a.out}/1/{name}", "wb") as f:
                    f.write(codec.encode(np.ascontiguousarray(part.astype(np.uint8) * 255)))
            if seen % 50 == 0:
                print(f"  {seen} blocks with sheets, {cubes} cubes, marked {voxels[1] / max(voxels[0], 1):.2f} times as many voxels, {time.time() - t0:.0f} s", flush=True)
    print(f"{seen} of {len(blocks)} blocks have sheets, {cubes} cubes, {voxels[1] / max(voxels[0], 1):.2f} times as many voxels, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
