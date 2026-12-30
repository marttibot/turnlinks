#!/usr/bin/env python3
"""Two reconstructions of one scan (src/two_scans.py): on a made-up volume and a second one that is stretched along the axis, leaned and shifted, `compare` has
to find the rule, and surfaces and a fibre have to come out where they belong, and back again.  Part of TurnLinks, MIT licence."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import two_scans
import vesdata

rng = np.random.default_rng(3)
LEVEL, SIZE, PER = 2, (260, 200, 200), 4
RULE = np.array([[1.0, 0.0004, 0.0, 3.0], [-0.0003, 1.0, 0.0, -2.0], [0.0, 0.0008, 1.004, -1.5]])  # x y z of the first volume -> of the second, in voxels of the scan


def papyrus(z, y, x):
    """Something with detail in all directions, at any place (voxels of the level)"""
    return map_coordinates(field, [z, y, x], order=3, mode="nearest")


field = gaussian_filter(rng.standard_normal(tuple(s + 40 for s in SIZE)), 1.3)
field = np.clip(110 + 45 * field / field.std(), 1, 255)
grid = np.stack(np.meshgrid(*[np.arange(s, dtype=float) for s in SIZE], indexing="ij"), -1)
first = field[20:-20, 20:-20, 20:-20]
inverse = np.linalg.inv(np.r_[RULE, [[0, 0, 0, 1]]])
at = (grid[..., ::-1] + 0.5) * PER - 0.5  # x y z in voxels of the scan, of every voxel of the second volume
was = ((at @ inverse[:3, :3].T + inverse[:3, 3]) + 0.5) / PER - 0.5  # where it lies in the first one, in voxels of the level
second = papyrus(*(was[..., i] + 20 for i in (2, 1, 0)))
volumes = {"20250101000000-9.362um-first.zarr": first, "20261223000000-9.362um-second.zarr": second}


def level(path, k):
    q = volumes[os.path.basename(path)].astype(np.uint8)
    return q if k == LEVEL else q[::8, ::8, ::8]


vesdata.level = level
with tempfile.TemporaryDirectory() as d:
    table = d + "/table.json"
    two_scans.compare(*["https://somewhere/" + v for v in volumes], table, 120, 9)
    with open(table) as f:
        q = json.load(f)
    p = rng.uniform((250, 250, 200), (550, 550, 800), (500, 3))
    true = p @ RULE[:, :3].T + RULE[:, 3]
    off = np.linalg.norm(two_scans.moved(p, q) - true, axis=1)
    assert off.max() < 0.6, off.max()
    assert np.abs(two_scans.moved(true, q, back=True) - p).max() < 0.6
    m = np.array(q["matrix_x_y_z"])
    assert np.abs(p @ m[:, :3].T + m[:, 3] - true).max() < 0.6 and abs(m[2, 2] - 1.004) < 2e-4, m

    # a surface with a hole, and a fibre, by the command line: there and back
    os.makedirs(d + "/in/w+001")
    v, u = np.meshgrid(np.arange(200, 800, 20.0), np.arange(250, 550, 20.0), indexing="ij")
    x = np.stack([u, 300 + 0.3 * u, v], -1)
    x[3:5, 4:7] = -1
    for i, c in enumerate("xyz"):
        tifffile.imwrite(f"{d}/in/w+001/{c}.tif", x[..., i].astype(np.float32))
    tifffile.imwrite(d + "/in/w+001/mask.tif", (x[..., 2] > 0).astype(np.uint8))
    with open(d + "/in/w+001/meta.json", "w") as f:
        json.dump(dict(uuid="winding 1", bbox=[[0, 0, 0], [1, 1, 1]], coordinates=dict(volume_uuid="20250101000000", scale_factor=1.0)), f)
    with open(d + "/fibre.json", "w") as f:
        json.dump(dict(line_points=(p[:9] * 0.5).tolist(), control_points=[dict(position=(w * 0.5).tolist()) for w in p[:4]], coordinates=dict(volume_uuid="20250101000000", scale_factor=0.5)), f)
    run = lambda *w: subprocess.run([sys.executable, os.path.join(HERE, "..", "src", "two_scans.py"), "carry", table, *w], capture_output=True, text=True)
    for source, out in (("in", "out"), ("fibre.json", "there.json")):
        r = run(f"{d}/{source}", f"{d}/{out}")
        assert r.returncode == 0, r.stderr
        r = run(f"{d}/{out}", f"{d}/back_{out}", "--back")
        assert r.returncode == 0, r.stderr
    read = lambda where: np.stack([tifffile.imread(f"{d}/{where}/w+001/{c}.tif") for c in "xyz"], -1).astype(float)
    there, y = x[..., 2] > 0, read("out")
    assert (y[~there] == -1).all() and np.linalg.norm(y[there] - (x[there] @ RULE[:, :3].T + RULE[:, 3]), axis=1).max() < 0.7
    assert np.abs(read("back_out")[there] - x[there]).max() < 0.2 and os.path.exists(d + "/out/w+001/mask.tif")
    with open(d + "/out/w+001/meta.json") as f:
        meta = json.load(f)
    assert meta["coordinates"]["volume_uuid"] == "20261223000000" and meta["uuid"] != "winding 1" and "carried_over" in meta
    assert np.allclose(meta["bbox"], [y[there].min(0), y[there].max(0)], atol=0.1)
    with open(d + "/there.json") as f:
        fibre = json.load(f)
    assert fibre["coordinates"] == dict(volume_uuid="20261223000000", scale_factor=0.5)
    assert np.abs(np.array(fibre["line_points"]) / 0.5 - true[:9]).max() < 0.6
    r = run(d + "/there.json", d + "/no.json")  # it is of the second volume already
    assert r.returncode and "belongs to the volume" in r.stderr
    # two volumes that have nothing to do with each other are not matched
    volumes["20261223000000-9.362um-second.zarr"] = np.clip(110 + 45 * gaussian_filter(rng.standard_normal(SIZE), 1.3) * 5, 1, 255)
    try:
        two_scans.compare(*["https://somewhere/" + v for v in volumes], table, 120, 9)
        raise AssertionError("matched")
    except SystemExit as e:
        assert "do not fit" in str(e)
print("two_scans: ok")
