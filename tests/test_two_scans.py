#!/usr/bin/env python3
"""Two reconstructions of one scan (src/two_scans.py): on a made-up volume and a second one that is stretched along the axis, leaned and shifted, `register`
has to find the matrix, and surfaces and a fibre have to come out where they belong, and back again.  Part of TurnLinks, MIT licence."""

import contextlib
import io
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

two_scans.COARSE, two_scans.FINE, two_scans.BAND = (1, 32), (0, 64), 64
SIZE, AROUND = (448, 320, 320), 24
RULE = np.array([[1.0, 0.0008, 0.0, 5.3], [-0.0006, 1.0, 0.0, -7.2], [0.0, 0.0016, 1.008, -9.6]])  # x y z of the old volume -> of the new one
rng = np.random.default_rng(3)
field = sum(k * gaussian_filter(rng.standard_normal(tuple(s + 2 * AROUND for s in SIZE), dtype=np.float32), s) for s, k in ((2, 1.0), (7, 9.0)))  # detail of two sizes
field = np.clip(110 + 40 * field / field.std(), 1, 255)
inverse = np.linalg.inv(np.r_[RULE, [[0, 0, 0, 1]]]).astype(np.float32)
z, y, x = np.meshgrid(*[np.arange(s, dtype=np.float32) for s in SIZE], indexing="ij", sparse=True)
was = [(inverse[i, 0] * x + inverse[i, 1] * y + inverse[i, 2] * z + inverse[i, 3] + AROUND).ravel() for i in (2, 1, 0)]  # where a voxel of the new one lies in the old one
OLD, NEW = "20250101000000-9.362um-first.zarr", "20261223000000-9.362um-second.zarr"
volumes = {OLD: field[tuple(slice(AROUND, -AROUND) for _ in range(3))], NEW: map_coordinates(field, was, order=1, mode="nearest").reshape(SIZE)}


def level(path, k):
    q, n = volumes[os.path.basename(path)], 2**k
    q = q[tuple(slice(0, s // n * n) for s in q.shape)]
    return q.reshape(q.shape[0] // n, n, q.shape[1] // n, n, q.shape[2] // n, n).mean((1, 3, 5)).astype(np.uint8)


vesdata.level = level
with tempfile.TemporaryDirectory() as d:
    table = d + "/transform.json"
    names, said = ["https://somewhere/" + v for v in volumes], io.StringIO()
    with contextlib.redirect_stdout(said):
        two_scans.register(*names, table, 64, 25)
    q = two_scans.read(table)
    p = rng.uniform((40, 40, 40), (280, 280, 400), (500, 3))
    true = p @ RULE[:, :3].T + RULE[:, 3]
    there, back = two_scans.matrix(q, False), two_scans.matrix(q, True)
    off = np.linalg.norm(two_scans.moved(p, there) - true, axis=1)
    assert off.max() < 0.15, (off.max(), there)
    assert np.abs(two_scans.moved(true, back) - p).max() < 0.15
    assert (q["fixed_volume"], q["moving_volume"], q["schema_version"]) == (OLD, NEW, "1.1.0")
    a, b = np.array(q["fixed_landmarks"]), np.array(q["moving_landmarks"])
    assert len(a) == len(b) == q["fit"]["landmark_pairs"] > 40 and q["fit"]["in_sample_rms"] <= q["fit"]["held_out_rms"] < 0.2, q["fit"]
    assert np.linalg.norm(a @ RULE[:, :3].T + RULE[:, 3] - b, axis=1).max() < 1.5
    # what is to be typed into VC3D: rows of four numbers that lead from the old volume to the new one
    rows = said.getvalue().split("source volume " + OLD[:14] + ", matrix:\n")[1].split("\n")[:3]
    assert np.abs(np.array([[float(v) for v in r.split()] for r in rows]) - there).max() < 1e-3

    # a surface with a hole, and a fibre, by the command line: there and back
    os.makedirs(d + "/in/w+001")
    v, u = np.meshgrid(np.arange(40, 400, 20.0), np.arange(40, 280, 20.0), indexing="ij")
    x = np.stack([u, 60 + 0.3 * u, v], -1)
    x[3:5, 4:7] = -1
    for i, c in enumerate("xyz"):
        tifffile.imwrite(f"{d}/in/w+001/{c}.tif", x[..., i].astype(np.float32))
    tifffile.imwrite(d + "/in/w+001/mask.tif", (x[..., 2] > 0).astype(np.uint8))
    with open(d + "/in/w+001/meta.json", "w") as f:
        json.dump(dict(uuid="winding 1", bbox=[[0, 0, 0], [1, 1, 1]], coordinates=dict(volume_uuid=OLD[:14], scale_factor=1.0)), f)
    with open(d + "/fibre.json", "w") as f:
        json.dump(dict(line_points=(p[:9] * 0.5).tolist(), control_points=[dict(position=(w * 0.5).tolist()) for w in p[:4]], coordinates=dict(volume_uuid=OLD[:14], scale_factor=0.5)), f)
    run = lambda *w: subprocess.run([sys.executable, os.path.join(HERE, "..", "src", "two_scans.py"), "carry", table, *w], capture_output=True, text=True)
    for source, out in (("in", "out"), ("fibre.json", "there.json")):
        r = run(f"{d}/{source}", f"{d}/{out}")
        assert r.returncode == 0, r.stderr
        assert source != "in" or "beside their sheets" in r.stdout, r.stdout
        r = run(f"{d}/{out}", f"{d}/back_{out}", "--back")
        assert r.returncode == 0, r.stderr
    read = lambda where: np.stack([tifffile.imread(f"{d}/{where}/w+001/{c}.tif") for c in "xyz"], -1).astype(float)
    there, y = x[..., 2] > 0, read("out")
    assert (y[~there] == -1).all() and np.linalg.norm(y[there] - (x[there] @ RULE[:, :3].T + RULE[:, 3]), axis=1).max() < 0.3
    assert np.abs(read("back_out")[there] - x[there]).max() < 0.2 and os.path.exists(d + "/out/w+001/mask.tif")
    with open(d + "/out/w+001/meta.json") as f:
        meta = json.load(f)
    assert meta["coordinates"]["volume_uuid"] == NEW[:14] and meta["uuid"] != "winding 1" and "carried_over" in meta
    assert np.allclose(meta["bbox"], [y[there].min(0), y[there].max(0)], atol=0.1)
    with open(d + "/there.json") as f:
        fibre = json.load(f)
    assert fibre["coordinates"] == dict(volume_uuid=NEW[:14], scale_factor=0.5)
    assert np.abs(np.array(fibre["line_points"]) / 0.5 - true[:9]).max() < 0.2
    r = run(d + "/there.json", d + "/no.json")  # it is of the new volume already
    assert r.returncode and "belongs to the volume" in r.stderr
    # a registration of the team does not name the new volume, but its folder does
    os.makedirs(f"{d}/{NEW[:14]}-to-{OLD[:14]}-r1")
    with open(f"{d}/{NEW[:14]}-to-{OLD[:14]}-r1/transform.json", "w") as f:
        json.dump({k: v for k, v in q.items() if k != "moving_volume"}, f)
    assert two_scans.read(f"{d}/{NEW[:14]}-to-{OLD[:14]}-r1/transform.json")["moving_volume"] == NEW[:14]
    # two volumes that have nothing to do with each other are not matched
    volumes[NEW] = volumes[NEW][::-1, ::-1]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            two_scans.register(*names, table, 64, 25)
        raise AssertionError("matched")
    except SystemExit as e:
        assert "do not fit" in str(e) or "no matrix" in str(e)
print("two_scans: ok")
