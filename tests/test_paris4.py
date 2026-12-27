#!/usr/bin/env python3
"""Checks src/eval/eval_paris4.py on a small artificial scroll whose numbers and sheets are known.
Part of TurnLinks, MIT licence.

usage: test_paris4.py          no download, a few seconds; exit code 1 if a check fails

The scroll is a spiral of three turns with one more sheet between two of them, over a third of the way round. Both
"published" results have the three turns only, and the newer one counts one higher. They are written as TIFF files and
read by the tool in its usual way. Our numbers are right first; then they are one too high over 40 % of the height. At
the end the newer result reaches only to 60 % of the height.
"""

import contextlib
import csv
import io
import json
import os
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "eval"))
import eval_paris4 as E

PITCH, INNER, LAYERS, CORE = 13.0, 100.0, 10, (200.0, 215.0)  # voxels; core: y, x
SECTOR = (11.45, 11.78)  # running turn over which the additional sheet lies, half a pitch outside of the spiral
HIGH = E.LAYER * LAYERS


def spiral(turn, z, out=0.0):
    """z, y, x of the sheet at a running turn: 0 in the direction +x, one more after every round clockwise."""
    r, a = INNER + PITCH * (turn - 10 + out), 2 * np.pi * turn
    return np.stack(np.broadcast_arrays(z, CORE[0] + r * np.sin(a), CORE[1] + r * np.cos(a)), -1).astype(np.float32)


def number(turn):
    """Our number, if it is right: it changes at the numbering cut, half a turn from the direction +x."""
    return np.floor(np.asarray(turn) - 0.5).astype(int) - 7


def write_run(folder, wrong=0.0):
    """A run folder with one chunk. The numbers of the first `wrong` part of the layers are one too high. Returns the
    centres of the sheetlets on the additional sheet that lie in the middle of their window."""
    os.makedirs(folder)
    row, column = (k.ravel() for k in np.mgrid[0:15, 0:15])
    y, x = E.WINDOW * row - CORE[0] + 5, E.WINDOW * column - CORE[1] + 5
    radius, share = np.hypot(y, x), np.arctan2(y, x) / (2 * np.pi) % 1
    sheets = []  # sheetlets of one layer: window, running turn, 1 on the additional sheet, height in the window
    for extra in (0, 1):
        for turn in (share[:, None] + np.arange(10, 13)).T:
            height = INNER + PITCH * (turn - 10 + extra / 2) - radius
            there = (np.abs(height) < 30) & ((SECTOR[0] <= turn) & (turn < SECTOR[1]) if extra else True)
            sheets += list(zip((4096 * row + column)[there], turn[there], np.full(there.sum(), extra), height[there]))
    window, turn, extra, height = np.array(sorted(sheets, key=lambda s: (s[0], s[3]))).T
    a, n = 2 * np.pi * turn, len(turn)
    s = np.zeros((LAYERS, n, 14), np.float32)
    s[..., 0], s[..., 1], s[..., 8], s[..., 9] = np.arange(LAYERS)[:, None], window, height, 1
    s[..., 2:5] = spiral(turn, E.LAYER * (np.arange(LAYERS)[:, None] + 0.5), extra / 2)
    s[..., 6], s[..., 7] = np.sin(a), np.cos(a)
    label = np.zeros((LAYERS, n, 4), np.int32)
    label[..., 0] = number(turn) + (np.arange(LAYERS)[:, None] < wrong * LAYERS)
    label[..., 1], label[..., 2] = 1, 1000
    # labelled points 3 voxels apart; each belongs to the sheetlet of its layer and sheet that is nearest
    points = []
    for e, (first, last) in enumerate(((10, 13), SECTOR)):
        t, z = (k.ravel() for k in np.meshgrid(np.arange(first, last, 3 / 800), np.arange(1.5, HIGH, 3)))
        mine = np.flatnonzero(extra == e)
        nearest = mine[np.abs(turn[mine] - t[:, None]).argmin(1)] + n * (z // E.LAYER).astype(int)
        normal = np.stack([0 * t, np.sin(2 * np.pi * t), np.cos(2 * np.pi * t)], 1)
        points.append(np.column_stack([spiral(t, z, e / 2), normal, nearest, np.ones(len(t))]))
    points = np.concatenate(points)
    points[np.argsort(points[:, 0], kind="stable")].astype(np.float32).tofile(folder + "/c00000.nd")
    s.tofile(folder + "/c00000.sl")
    label.tofile(folder + "/c00000.lab")
    surface = f"{E.SCROLL}/surfaces/{E.SCAN}-surface-m7-L2-th0.2.zarr"
    volume = f"{E.SCROLL}/volumes/{E.SCAN}-2.400um-0.2m-78keV-masked.zarr"
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(scroll=E.SCROLL, surface=surface, ct=volume, level=1, chunks=["c00000"]), f)
    with open(folder + "/solve.json", "w") as f:
        json.dump(dict(chirality=1), f)
    with open(folder + "/solve.cfg", "w") as f:
        f.write("chirality 1\ncut 180\n" + "".join(f"core {z} {CORE[1]} {CORE[0]}\n" for z in (0, HIGH)))
    return s[(np.abs(s[..., 8]) <= E.WINDOW / 2) & (extra == 1), 2:5]


def write_mesh(folder, grid, **more):
    os.makedirs(folder)
    grid = np.pad(grid, ((1, 1), (1, 1), (0, 0)), constant_values=-1)  # -1: no vertex
    for k, axis in enumerate("zyx"):
        tifffile.imwrite(f"{folder}/{axis}.tif", grid[..., k].astype(np.float32))
    for axis, values in more.items():
        tifffile.imwrite(f"{folder}/{axis}.tif", np.pad(values, 1))


def write_references(folder, top=HIGH + 60):
    """The two published results: from the outer end inward, and from the top down, as the real ones. The newer one
    begins at the height `top`."""
    turn, z = np.linspace(13, 10, 961), np.arange(0.5, HIGH + 60, 2.5)[::-1, None]
    write_mesh(folder + "/july", 8 * spiral(turn, z))
    turn, z = turn[::4], np.arange(0.5, top + 1, 5)[::-1, None]
    write_mesh(folder + "/newest", 2 * spiral(turn, z))
    bounds = [
        dict(winding=k + 1, column_begin=1 + int(np.argmax(turn < k + 1)), column_end=1 + int(np.sum(turn >= k)))
        for k in (10, 11, 12)
    ]
    os.makedirs(folder + "/cache")
    with open(folder + "/cache/newest_meta.json", "w") as f:
        json.dump(dict(winding_bounds=bounds, grid_shape=[0, len(turn) + 2]), f)


def write_surfaces(folder, additional):
    """Finished surfaces with our numbers: one mesh per number, a little longer than from cut to cut, and the additional
    sheet as one more."""
    z = np.arange(-20, HIGH + 20, 10.0)[:, None]
    for k in range(9, 13):
        t = np.arange(max(k + 0.49, 10), min(k + 1.51, 13), 0.0125)
        grid = 8 * spiral(t, np.maximum(z, 0.1)) + 3.5
        write_mesh(f"{folder}/windings/w{number(k + 0.6):+04d}", grid, support=np.full(grid.shape[:2], 2, np.uint8))
    if additional:
        grid = 8 * spiral(np.arange(*SECTOR, 0.0125), np.maximum(z, 0.1), 0.5) + 3.5
        write_mesh(f"{folder}/windings/w+040", grid, support=np.full(grid.shape[:2], 2, np.uint8))


def saved(path, turn):
    """A turn written by --save: greatest distance of a vertex from the sheet (voxels), mean distance of the vertices
    along rows and columns (level-0 voxels), and whether it is the wanted turn, complete, and has its normals outward.
    """
    with open(path + "/meta.json") as f:
        meta = json.load(f)
    p = np.stack([tifffile.imread(f"{path}/{c}.tif").astype(float) for c in "xyz"], -1)
    p[tifffile.imread(path + "/support.tif") != 2] = np.nan
    x, y, z = np.moveaxis((p - 3.5) / 8, -1, 0)
    x, y = x - CORE[1], y - CORE[0]
    by_radius, angle = (np.hypot(x, y) - INNER) / PITCH + 10, np.arctan2(y, x) / (2 * np.pi)
    off = np.nanmax(np.abs((by_radius - angle + 0.5) % 1 - 0.5)) * PITCH
    steps = [np.nanmean(np.linalg.norm(np.diff(p, axis=k), axis=-1)) for k in (0, 1)]
    normal = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)) * meta["normal_outward_sign"]
    good = np.nanmin(by_radius) > turn - 0.02 and np.nanmax(by_radius) < turn + 1.02
    good &= len(np.unique((angle[np.isfinite(angle)] * 60).round())) >= 60  # every 6 degrees
    good &= np.nanmin(z) < 5 and HIGH < np.nanmax(z) < HIGH + E.BEYOND
    return off, steps, good and np.nanmin(normal[..., 0] * x + normal[..., 1] * y) > 0


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as folder:
        # three turns, one strip and one block, and files instead of addresses
        E.STRIPS, E.BLOCKS, E.TURNS = [(0, 10, 12)], 1, dict(newest=(11, 14), july=(10, 13))
        E.P._Http = lambda path: open(path, "rb", 0)
        write_references(folder + "/full")
        write_references(folder + "/short", 0.6 * HIGH)
        sheet = write_run(folder + "/right")
        write_run(folder + "/wrong", wrong=0.4)
        write_surfaces(folder + "/without", False)
        write_surfaces(folder + "/with", True)

        def run(name, surfaces, references="full"):
            E.JULY, E.NEWEST = (f"{folder}/{references}/{r}/" for r in ("july", "newest"))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sys.argv = ["eval_paris4.py", f"{folder}/{name}", "--surfaces", f"{folder}/{surfaces}"]
                sys.argv += ["--cache", f"{folder}/{references}/cache", "--json", folder + "/out.json"]
                sys.argv += ["--missed", folder + "/left.csv", "--figure", folder + "/map.png"]
                E.main()
            with open(folder + "/out.json") as f, open(folder + "/left.csv") as g:
                return json.load(f), list(csv.DictReader(g))

        out, left = run("right", "without")
        area = np.linalg.norm(np.diff(spiral(np.linspace(10, 13, 9999), 0), axis=0), axis=1).sum() * HIGH * 19.2e-4**2
        for r in ("newest", "july"):
            a = out[r]["all"]
            text = f"{a['published_cm2']:.2f} of {area:.2f} cm2, {100 * a['numbered']:.1f} % with a number"
            check(f"{r}: {text}", abs(a["published_cm2"] / area - 1) < 0.01 and a["numbered"] > 0.99)
            check(f"{r}: right numbers score {100 * a['same']:.2f} %", a["same"] == 1)
            n = out[r]["steps"]["all"]
            check(f"{r}: they rise by one at {n['alone']:.0f} places", n["rise_by_one"] == 1 and n["alone"] > 500)
        d = out["newest_minus_july"]["all"]["difference"]
        check(f"the newest result counts one higher than July on {100 * d['+1']:.1f} %", d["+1"] == 1)
        at = np.array([[float(k[c]) for c in "zyx"] for k in left])
        same = len(at) == len(sheet) and np.abs((np.sort(at, 0) - 3.5) / 8 - np.sort(sheet, 0)).max() < 0.1
        check(f"left out: {len(left)} sheetlets, and these are the {len(sheet)} of the additional sheet", same)
        turns = {(k["newest"], k["newest_turn"], k["july"], k["july_turn"], k["ours"]) for k in left}
        check(f"  it lies between turns {turns}", turns == {("between", "12", "between", "11", "between")})
        gap = {round(float(k["july_um_inside"]) / 19.2, 1) for k in left} | {
            round(float(k["july_um_outside"]) / 19.2, 1) for k in left
        }
        check(f"  distances to them {min(gap)} to {max(gap)} voxels (6.5)", 6.4 <= min(gap) <= max(gap) <= 6.6)
        t = np.linspace(*SECTOR, 999)
        area = np.linalg.norm(np.diff(spiral(t, 0, 0.5), axis=0), axis=1).sum() * HIGH * 19.2e-4**2
        v = out["detected_sheets"]["all"]
        parts = [v[k] for k in ("left_newest", "left_july", "left_both", "left_ours")]
        check(f"  area {parts[0]:.2f}, true {area:.2f} cm2", len(set(parts)) == 1 and abs(parts[0] / area - 1) < 0.12)

        v = run("right", "nothing here")[0]["detected_sheets"]["all"]
        check("without any surface nothing is on it or left out", v["on_ours"] == v["left_ours"] == 0 < v["on_july"])

        with contextlib.redirect_stdout(io.StringIO()):
            sys.argv = [
                "eval_paris4.py",
                folder + "/right",
                "--cache",
                folder + "/full/cache",
                "--save",
                folder + "/saved",
            ]
            E.main()
        for r, first in (("newest", 11), ("july", 10)):
            names = sorted(os.listdir(f"{folder}/saved/{r}/windings"))
            off, steps, good = zip(*(saved(f"{folder}/saved/{r}/windings/{k}", 10 + i) for i, k in enumerate(names)))
            text = f"{names[0]} to {names[-1]}, vertices at most {max(off):.2f} voxels off the sheet"
            check(f"--save, {r}: {text}", names == [f"w{first + i:+04d}" for i in range(3)] and max(off) < 0.15)
            steps = np.array(steps)
            check(f"  {steps.min():.1f} to {steps.max():.1f} level-0 voxels apart (80)", np.abs(steps - 80).max() < 2)
            check("  each is one whole turn, over the wanted heights, with the normals outward", all(good))

        out, left = run("wrong", "with")
        shared = out["detected_sheets"]["left_out_lies_on"]
        for r in ("newest", "july"):
            a, half = out[r]["all"], 5 / HIGH  # half a cell of the mesh, 10 voxels
            text = f"{100 * a['same']:.1f} % the same, {100 * a['one_off']:.1f} % one off"
            good = max(abs(a["same"] - 0.6), abs(a["one_off"] - 0.4)) <= half
            check(f"{r}, 40 % of the height one too high: {text}", good)
            check("  and still one step from turn to turn", out[r]["steps"]["all"]["rise_by_one"] == 1)
        v = out["detected_sheets"]["all"]
        check(f"surfaces with the additional sheet leave out {v['left_ours']} cm2", v["left_ours"] == 0)
        check(
            "  they have all that the others leave out", shared["both"]["ours"] == 1 and shared["july"]["newest"] == 0
        )
        check(
            f"  the published ones {v['left_july']:.2f} as before",
            v["left_july"] == parts[0] and len(left) == len(sheet),
        )

        full, out = out, run("right", "without", "short")[0]
        share = out["newest"]["all"]["published_cm2"] / full["newest"]["all"]["published_cm2"]
        high = out["shared_z"][1]
        check(f"newest, when it ends at 60 % of the height: {100 * share:.1f} % of the area", abs(share - 0.6) < 0.03)
        check(
            "  July has the same area as before",
            out["july"]["all"]["published_cm2"] == full["july"]["all"]["published_cm2"],
        )
        v, d = out["detected_sheets"]["all"], out["newest_minus_july"]["all"]
        parts = [v[k] / parts[0] for k in ("left_newest", "left_july", "left_both", "left_ours")]
        check(f"  left out by each up to plane {high:.0f}: {parts[0]:.2f} of what it was", np.allclose(parts, 0.6))
        check(f"  July has the newest result beside it on {100 * d['both']:.1f} % of its area there", d["both"] > 0.99)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
