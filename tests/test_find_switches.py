#!/usr/bin/env python3
"""src/find_switches.py on a made-up roll. One unrolling keeps to its sheets. The other one slips to the next sheet at half of the way round, on
the upper part of its height and from sheet 66 outward: one place, that goes through nine windings. The lists and the points name it."""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]
import tifxyz  # noqa: E402

APART, UNIT, FIRST, LAST = 6.0, 8.0, 60, 75  # voxels of the run from sheet to sheet (115 um); voxels of the scan in one of the run; sheets
ABOUT = dict(core=[[0, 500, 500], [400, 500, 500]], chirality=1, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=20, z1=380)
HIGH = np.arange(40, 340, 9.0)


def sheet(folder, turns, number):
    """A surface at these turns from the core, a number for every place"""
    turns = np.broadcast_to(turns, (len(HIGH), np.shape(turns)[-1]))
    x, y = (500 + APART * turns * f(2 * np.pi * turns) for f in (np.cos, np.sin))
    z = np.broadcast_to(HIGH[:, None], x.shape)
    tifxyz.save(f"{folder}/w{number:+04d}", *((v + 0.5) * UNIT - 0.5 for v in (x, y, z)), np.full(x.shape, 2, np.uint8), {2: "detected"}, 9 * UNIT, 2.4, {})


def main():
    way = np.linspace(0, 1, 300)
    with tempfile.TemporaryDirectory() as t:
        for n in range(FIRST, LAST):
            sheet(t + "/right", n + way, n)
            slips = (way[None] >= 0.5) & (HIGH[:, None] >= 190) & (n >= 66)
            sheet(t + "/slips", n + way[None] + slips, n + 100)  # its count begins elsewhere, that must not matter
        with open(t + "/run.json", "w") as f:
            json.dump(ABOUT, f)
        turns = np.linspace(FIRST, LAST - 1, 14 * 300)  # the same as one strip of 14 turns, its rows round the scroll, and no number in its name
        strip = turns[None] + ((turns[None] % 1 >= 0.5) & (HIGH[:, None] >= 190) & (turns[None] >= 66))
        sheet(t + "/strip", strip, 0)
        for c in "xyz":
            with open(f"{t}/strip/w+000/{c}.tif", "rb") as f:
                turned = tifffile.imread(f).T
            tifffile.imwrite(f"{t}/strip/w+000/{c}.tif", turned)
        for name in os.listdir(t + "/strip/w+000"):
            if name not in ("x.tif", "y.tif", "z.tif", "meta.json"):
                os.remove(t + "/strip/w+000/" + name)
        os.rename(t + "/strip/w+000", t + "/strip/long")
        for one, two in (("slips", "right"), ("right", "right"), ("strip", "right")):
            subprocess.run([sys.executable, f"{HERE}/../src/find_switches.py", t + "/run.json", f"{one}={t}/{one}", f"{two}2={t}/{two}", "--csv", f"{t}/{one}.csv", "--points", f"{t}/{one}.json", "--least", "0.2"], check=True)
        # the same surfaces in voxels of a smaller level, which only VC3D's words in meta.json say; and in no scan of this scroll
        shutil.copytree(t + "/slips", t + "/small")
        shutil.copytree(t + "/slips", t + "/elsewhere")
        for name in os.listdir(t + "/slips"):
            for c in "xyz":
                p = tifffile.imread(f"{t}/slips/{name}/{c}.tif")
                tifffile.imwrite(f"{t}/small/{name}/{c}.tif", np.where(p > 0, (p + 0.5) / 4 - 0.5, p).astype(np.float32))
                tifffile.imwrite(f"{t}/elsewhere/{name}/{c}.tif", np.where(p > 0, p + 900 * UNIT, p).astype(np.float32))
            with open(f"{t}/small/{name}/meta.json", "w") as f:
                json.dump(dict(coordinates=dict(scale_factor=0.25)), f)
        ask = [sys.executable, f"{HERE}/../src/find_switches.py", t + "/run.json"]
        # and once more on a grid eight times as fine, as some write them (one vertex for every voxel): it is thinned, and the place is the same
        os.makedirs(t + "/fine/long")
        rows, columns = (np.linspace(0, k - 1, 8 * (k - 1) + 1) for k in tifffile.imread(t + "/strip/long/x.tif").shape)
        for c in "xyz":
            p = tifffile.imread(f"{t}/strip/long/{c}.tif")
            p = p[np.floor(rows).astype(int)] * (1 - rows % 1)[:, None] + p[np.ceil(rows).astype(int)] * (rows % 1)[:, None]
            tifffile.imwrite(f"{t}/fine/long/{c}.tif", (p[:, np.floor(columns).astype(int)] * (1 - columns % 1) + p[:, np.ceil(columns).astype(int)] * (columns % 1)).astype(np.float32))
        with open(t + "/fine/long/meta.json", "w") as f:
            json.dump(dict(scale=[8 / (9 * UNIT)] * 2, voxel_size_um=2.4), f)
        os.makedirs(t + "/x-2.400um-y.zarr/2")  # a scan without a single voxel: for the pictures it only has to be there
        with open(t + "/x-2.400um-y.zarr/2/.zarray", "w") as f:
            json.dump(dict(zarr_format=2, shape=[4000] * 3, chunks=[128] * 3, dtype="|u1", compressor=None, fill_value=0, order="C", filters=None, dimension_separator="/"), f)
        with open(t + "/look.json", "w") as f:
            json.dump(dict(ABOUT, ct=t + "/x-2.400um-y.zarr"), f)
        for one in ("slips", "strip"):
            said = subprocess.run([*ask[:2], t + "/look.json", f"{one}={t}/{one}", f"right2={t}/right", "--look", f"{t}/look_{one}"], env=dict(os.environ, VZ_CACHE=t + "/cache"), capture_output=True, text=True)
            assert said.returncode == 0 and os.path.getsize(f"{t}/look_{one}/place_01.jpg") > 20000, said.stdout + said.stderr
            if len(sys.argv) > 1:
                shutil.copy(f"{t}/look_{one}/place_01.jpg", f"{sys.argv[1]}_{one}.jpg")
        for one, name in (("small", "slips"), ("fine", "strip")):
            subprocess.run([*ask, f"{name}={t}/{one}", f"right2={t}/right", "--csv", f"{t}/{one}.csv", "--least", "0.2"], check=True, capture_output=True)
        lost = subprocess.run([*ask, f"slips={t}/elsewhere", f"right2={t}/right"], capture_output=True, text=True)
        assert lost.returncode and "the same scan" in lost.stderr, lost.stdout + lost.stderr
        same = [[*csv.DictReader(open(f"{t}/{k}.csv"))] for k in ("slips", "small")]
        assert len(same[0]) == len(same[1]) == 1 and all(abs(float(same[0][0][k]) - float(same[1][0][k])) <= 9 for k in same[0][0]), same
        table, none, long, fine = ([*csv.DictReader(open(f"{t}/{k}.csv"))] for k in ("slips", "right", "strip", "fine"))
        with open(t + "/slips.json") as f:
            points = json.load(f)
    assert not none, none
    assert len(long) == 1 and long[0]["surface_of_strip"] in ("long+7", "long+8") and int(long[0]["through_windings"]) in (7, 8, 9), long
    assert len(fine) == 1 and all(abs(float(fine[0][k]) / float(long[0][k]) - 1) < 0.1 for k in ("border_mm", "cm2_at_stake")) and fine[0]["through_windings"] in ("7", "8", "9"), (long, fine)
    assert len(table) == 1, table
    q = {k: float(v) for k, v in table[0].items()}
    assert q["surface_of_slips"] == 166 and q["through_windings"] in (8, 9) and (q["winding_of_right2"], q["and_beyond_the_border"]) == (66, 67), q  # the last one may have nothing beside it
    x, y, z = ((q[k] + 0.5) / UNIT - 0.5 for k in "xyz")
    turn = np.hypot(x - 500, y - 500) / APART
    on_upright, on_level = abs(np.arctan2(y - 500, x - 500)) > np.pi - 0.12 and z > 185, abs(z - 190) < 20
    assert 65.8 < turn < 67.8 and (on_upright or on_level), (x, y, z, turn)
    p = next(iter(points["collections"].values()))["points"]["1"]["p"]
    assert [q[k] for k in "xyz"] == p and points["voxel_size_um"] == 2.4, (q, p)
    print("where an unrolling switches sheets: ok")


if __name__ == "__main__":
    main()
