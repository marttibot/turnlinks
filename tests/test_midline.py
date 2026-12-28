"""tl_midline.py on an artificial scroll that is pressed flat: 40 windings around a flat middle line that lies aslant. Next to this
line, far from the core, some sheets have the wrong side and wrong numbers, as in the first run of such a scroll. The chain of
points must lie on the line all the same."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "tl_midline.py")
HALF, PITCH, WINDINGS, LAYERS, TILT = 600.0, 8.0, 40, 24, 0.25  # voxels: half of the flat line, distance of two sheets


def winding(k):
    """Places and outward normals along one winding around the line from (-HALF, 0) to (HALF, 0): (along, across)"""
    r, flat = k * PITCH, np.arange(-HALF, HALF, 20.0)
    turn = np.linspace(0, np.pi, max(4, int(np.pi * r / 20)))
    parts = [
        (np.c_[flat, np.full(len(flat), -r)], np.tile([0.0, -1.0], (len(flat), 1))),
        (np.c_[flat, np.full(len(flat), r)], np.tile([0.0, 1.0], (len(flat), 1))),
    ]
    for side in (-1, 1):
        out = np.c_[side * np.sin(turn), np.cos(turn)]
        parts.append((out * r + [side * HALF, 0], out))
    return tuple(np.concatenate(v) for v in zip(*parts))


def scroll(folder, core, cut=100.0):
    """The run folder: pieces of sheet with their numbers, in chunks of eight layers"""
    along = np.array([np.cos(TILT), np.sin(TILT)])  # x y
    across = np.array([-along[1], along[0]])
    chunks = []
    for first in range(0, LAYERS, 8):
        sl, lab = [], []
        for k in range(1, WINDINGS + 1):
            p, n = winding(k)
            xy, normal = core + p[:, :1] * along + p[:, 1:] * across, n[:, :1] * along + n[:, 1:] * across
            angle = np.arctan2(xy[:, 1] - core[1], xy[:, 0] - core[0]) / (2 * np.pi)
            number, side = k + np.floor(angle - cut / 360).astype(int), np.ones(len(p), int)
            wrong = (k <= 3) & (np.abs(p[:, 0]) > 300) & (p[:, 1] < 0)  # they are numbered as if they lay on the other half
            number, side = np.where(wrong, number - 2 * k, number), np.where(wrong, -1, side)
            for layer in range(first, first + 8):
                s = np.zeros((len(p), 14), np.float32)
                s[:, 0], s[:, 2], s[:, 3], s[:, 4] = layer, layer * 24 + 12, xy[:, 1], xy[:, 0]
                s[:, 6], s[:, 7], s[:, 9], s[:, 10] = normal[:, 1], normal[:, 0], 0.9, 100
                sl.append(s)
                lab.append(np.c_[number, side, np.full(len(p), 900), np.zeros(len(p), int)].astype(np.int32))
        name = f"c{first:05d}"
        np.concatenate(sl).tofile(f"{folder}/{name}.sl")
        np.concatenate(lab).tofile(f"{folder}/{name}.lab")
        np.array([0, 1, np.float32(1).view(np.int32)], np.int32).tofile(f"{folder}/{name}.wrel")
        chunks.append(name)
    rows = [[z, float(core[0]), float(core[1])] for z in range(0, LAYERS * 24 + 1, 96)]
    about = dict(scroll="flat", surface="flat-surface-m7-L0.zarr", ct="flat-10.0um.zarr", level=0, z0=0, z1=LAYERS * 24, chunk_layers=8, chunks=chunks, core=rows, cut=cut, chirality=1)
    with open(folder + "/run.json", "w") as f:
        json.dump(about, f)
    with open(folder + "/config.json", "w") as f:
        json.dump(dict(scroll="flat", core=rows), f)
    return along, across


def main():
    core = np.array([1400.0, 1000.0])
    with tempfile.TemporaryDirectory() as folder:
        along, across = scroll(folder, core)
        r = subprocess.run([sys.executable, TOOL, folder, folder + "/config.json", folder + "/flat.json", "--every", "48"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        print(r.stdout.strip())
        with open(folder + "/flat.json") as f:
            rows = json.load(f)["core"]
    points = np.array([row[1:] for row in rows]).reshape(len(rows), -1, 2)
    assert (points[:, -1] == core).all(), "the last point of every row is the core"
    flat = [p for p in points if np.ptp(p[:, 0]) > 10]
    assert len(flat) >= 8, "most rows have a line"
    way = np.array(flat) - core
    off, reach = np.abs(way @ across).max(), (way @ along).max() - (way @ along).min()
    print(f"the points lie at most {off:.1f} voxels beside the middle line, and reach over {reach:.0f} of {2 * HALF:.0f} voxels")
    assert off < PITCH and reach > 1.8 * HALF
    print("midline: ok")


if __name__ == "__main__":
    main()
