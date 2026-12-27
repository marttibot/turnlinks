#!/usr/bin/env python3
"""src/eval/next_to.py on an artificial roll: two unrollings that begin their turns at different angles and run in different
directions; one is drawn in another scan and has left out a sheet. Two turns are torn off, and their files hold only the rest."""

import json
import os
import sys
import tempfile

import numpy as np
import tifffile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "eval"))
import next_to as N

TURNS, PITCH, FIRST, SIZE, LEVEL = 16, 8.0, 24.0, 330, 3
MOVE = np.array([[0.0, -0.25, 0, 900], [0.25, 0, 0, 40], [0, 0, 0.25, 30]])  # another scan: turned, four times coarser


def place(wind):  # y x in voxels of the CT level
    r, a = FIRST + PITCH * wind, 2 * np.pi * wind
    return np.stack([SIZE / 2 + r * np.sin(a), SIZE / 2 + r * np.cos(a)], -1)


def write(folder, wind, matrix=None):
    os.makedirs(folder)
    yx = np.where(((wind >= 0) & (wind < TURNS))[:, None], place(wind), np.nan)
    z = np.arange(0, 40, 4.0)
    p = np.stack([np.tile(yx[:, 1], (len(z), 1)), np.tile(yx[:, 0], (len(z), 1)), np.tile(z[:, None], (1, len(wind)))], -1) * 8 + 3.5
    if matrix is not None:
        p = p @ matrix[:, :3].T + matrix[:, 3]
    for name, v in zip("xyz", np.moveaxis(np.where(np.isnan(p), -1, p), -1, 0)):
        tifffile.imwrite(f"{folder}/{name}.tif", v.astype(np.float32))


with tempfile.TemporaryDirectory() as t:
    s = np.linspace(0, 1, 161)
    for k in range(TURNS):
        write(f"{t}/a/w{k - 5:+04d}", k + s)  # outward, from angle 0
        wind = k + 1 - s + 1 / 3  # inward, from another angle, without the sheet from 7 to 8
        wind = wind[dict([(3, slice(0, 70)), (11, slice(100, None))]).get(k, slice(None))]  # the rest of a torn turn
        write(f"{t}/b/turn_{k:03d}", np.where(wind >= 7, wind + 1, wind), MOVE)
    json.dump({"transformation_matrix": MOVE.tolist()}, open(t + "/move.json", "w"))
    cfg = dict(scroll="test", ct="test-2.4um", surface="surface", level=LEVEL, air_level=40, sheet_mass=2 * 80 + 40, core=[[0, SIZE / 2, SIZE / 2]])
    json.dump(cfg, open(t + "/cfg.json", "w"))
    y, x = np.mgrid[:SIZE, :SIZE] - SIZE / 2
    r, a = np.hypot(y, x), np.arctan2(y, x) / (2 * np.pi) % 1
    away = np.min([np.abs(r - FIRST - PITCH * (k + a)) for k in range(TURNS)], 0)
    ct = np.repeat(np.where(away < 1, 120, 40).astype(np.uint8)[None], 40, 0)
    ct[:, r > FIRST + PITCH * TURNS + 6] = 0
    N.vesdata.level = lambda url, n, threads=8: (away[None] < 1).repeat(40, 0) if url.endswith("surface") else ct
    N.vesdata.sources = lambda cfg: ("ct", LEVEL, None)
    sys.argv = ["next_to.py", t + "/cfg.json", f"A={t}/a", f"B={t}/b@{t}/move.json", "--planes", "3", "--json", t + "/out.json", "--picture", t + "/p.jpg"]
    N.main()
    out = json.load(open(t + "/out.json"))
    assert os.path.getsize(t + "/p.jpg") > 1000
    json.dump(dict(cfg, chirality=1), open(t + "/cfg.json", "w"))  # the same when the turning sense is given
    N.main()
    assert json.load(open(t + "/out.json")) == out

a, b = out["papyrus"]["A"], out["papyrus"]["B"]
assert a["near"] / a["papyrus"] > 0.99 and 0.85 < b["near"] / b["papyrus"] < 0.97, "papyrus covered"
assert a["beside"] / a["points"] > 0.99, "turns on papyrus"
n = out["numbers"]
assert n["more_from_core_to_rim"] == 1 and n["same_place"] > 0.98 and n["same_difference"] > 0.95, n
assert all(v == (k >= 7) for k, v in n["by_turn"].items() for k in [int(k)] if k not in (6, 7)), n["by_turn"]
one = out["between"]["1"]
assert one["sheet_seen"] > 0.95 and one["papyrus"] > 1.5 * out["between"]["0"]["papyrus"], out["between"]
print("test_next_to: ok")
