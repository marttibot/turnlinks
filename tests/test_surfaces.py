"""tl_surfaces.py on an artificial roll: squeezed, wavy, with holes, with pieces that carry a wrong number, and with an outermost
turn that is torn off half way round. The closed turns must lie on the true sheet, also in the holes and where the numbers are
wrong, go once round from cut to cut, and say what they rest on."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL, CUTTER = (os.path.join(HERE, "..", "src", f"tl_{name}.py") for name in ("surfaces", "patches"))
TURNS, PITCH, CORE, HEIGHT, MIDDLE, CUT = 12, 8.0, 40.0, 240, 260.0, 30.0
WINDOW = 24  # voxels: size of a piece of sheet


def sheet(turn, z, sense):
    """The point (z y x) of the true sheet at a turn (with its fraction since the cut) and a height"""
    angle, r = np.radians(CUT) + 2 * np.pi * sense * turn, CORE + PITCH * turn + 2 * np.sin(z / 40)
    return np.stack([z, MIDDLE + 0.8 * r * np.sin(angle) + 6 * np.sin(z / 70), MIDDLE + 1.25 * r * np.cos(angle)], -1)


def turn_of(p, sense):
    """Back: the turn of any point, with its fraction, both since the place where the numbers step: a half-plane from the axis"""
    z, y, x = np.moveaxis(p, -1, 0)
    v, u = (y - MIDDLE - 6 * np.sin(z / 70)) / 0.8, (x - MIDDLE) / 1.25
    own = (np.arctan2(v, u) - np.radians(CUT)) * sense / (2 * np.pi)
    part = (np.arctan2(y - MIDDLE, x - MIDDLE) - np.radians(CUT)) * sense / (2 * np.pi)
    shift = part - own - np.round(part - own)  # the squeezed roll reaches the half-plane a little earlier or later
    return (np.hypot(u, v) - CORE - 2 * np.sin(z / 40)) / PITCH + shift, part % 1


def make_run(folder, sense, rng):
    """The files that tl_surfaces.py reads from a finished run"""
    points, labels, middles = [], [], []
    # wrong numbers: single pieces and a larger place in one turn; the big hole goes through three turns
    for k in range(TURNS):
        steps = int(2 * np.pi * (CORE + PITCH * k) / WINDOW)
        for i in range(steps // 2 if k == TURNS - 1 else steps):
            for j in range(HEIGHT // WINDOW):
                part, low = (i + 0.5) / steps, j * WINDOW
                if rng.random() < 0.12 or (4 <= k <= 6 and 0.3 < part < 0.42 and 60 < low < 150):
                    continue
                turn = k + (i + (np.arange(5) + rng.random()) / 5) / steps
                z = low + (np.arange(5) + rng.random()) / 5 * WINDOW
                t, z = (v.ravel() for v in np.meshgrid(turn, z))
                p = sheet(t, z, sense)
                n = np.cross(sheet(t + 1e-4, z, sense) - p, sheet(t, z + 1e-2, sense) - p)
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                way = 1 if rng.random() < 0.5 else -1  # the normal of a piece points to any side; the label says which
                outward = np.sign((n * (p - [0, MIDDLE, MIDDLE]) * [0, 1, 1]).sum())
                wrong = int(rng.random() < 0.04) + int(k == 8 and 0.6 < part < 0.75 and 100 < low < 190)
                middle = sheet(np.array([k + part]), np.array([low + WINDOW / 2]), sense)
                number = int(np.floor(turn_of(middle, sense)[0][0] + 1e-9))
                points.append(np.c_[p + rng.normal(0, 0.2, p.shape), n * outward * way, np.full(len(p), len(labels)), np.ones(len(p))])
                labels.append((number + wrong, way, 900, 0))
                middles.append(middle[0])
    points = np.concatenate(points).astype(np.float32)
    points.tofile(folder + "/c00000.nd")
    np.array(labels, np.int32).tofile(folder + "/c00000.lab")
    pieces = np.zeros((len(middles), 14), np.float32)
    pieces[:, 2:5] = middles
    pieces.tofile(folder + "/c00000.sl")
    core = [[0.0, MIDDLE + 5, MIDDLE - 3, MIDDLE, MIDDLE], [float(HEIGHT), MIDDLE + 5, MIDDLE - 3, MIDDLE, MIDDLE]]  # the last point is the axis
    config = dict(scroll="test", surface="test/surface-m7-L2-x.zarr", ct="test/volumes/1-2.400um-x.zarr", level=1, core=core, chunks=["c00000"])
    config.update(cut=CUT, chirality=sense)
    with open(folder + "/run.json", "w") as f:
        json.dump(config, f)
    with open(folder + "/solve.json", "w") as f:
        json.dump(dict(chirality=sense), f)
    with open(folder + "/solve.cfg", "w") as f:
        f.write(f"chirality {sense}\ncut {CUT}\n" + "".join("core " + " ".join(map(str, c)) + "\n" for c in core))


def load(folder):
    grid = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(float) for c in "zyx"], -1)
    with open(folder + "/meta.json") as f:
        meta = json.load(f)
    support = tifffile.imread(folder + "/support.tif")
    assert ((grid[..., 0] >= 0) == (support > 0)).all()
    return np.where(support[..., None] > 0, (grid - 3.5) / 8, np.nan), support, meta


def check(sense, rng):
    with tempfile.TemporaryDirectory() as t:
        make_run(t, sense, rng)
        said = subprocess.run([sys.executable, TOOL, t, t + "/surfaces", "--threads", "2"], capture_output=True, text=True)
        assert said.returncode == 0, said.stdout + said.stderr
        off = {1: [], 2: [], 3: []}
        for k in range(TURNS):
            grid, support, meta = load(f"{t}/surfaces/windings/w{k:+04d}")
            turn, part = turn_of(grid, sense)
            away = turn - part - k
            away -= np.round(away * (np.abs(away) > 0.8))  # exactly at the cut the part of a turn can be 0 or 1
            for s in off:
                off[s].append(np.abs(away[support == s]) * PITCH)
            inner = slice(3, -3)
            if k < TURNS - 1:
                there = support[inner] > 0
                assert there[:, 1:-1].mean() > (0.99 if k else 0.95), (k, there.mean(), "a turn has holes")
                ends = part[inner][:, [1, -2]]
                assert np.nanmin(ends[:, 0]) > 0.9 and np.nanmax(ends[:, 1]) < 0.1, (k, "the outermost end does not come first")
            else:
                assert 0.44 < np.nanmax(part[:, 1:-1]) < 0.53, "the last turn does not end where it is torn off"
            r, c = np.array(support.shape) // 2
            if support[r - 1 : r + 2, c - 1 : c + 2].all():
                normal = np.cross(grid[r, c + 1, ::-1] - grid[r, c, ::-1], grid[r + 1, c, ::-1] - grid[r, c, ::-1]) * meta["normal_outward_sign"]
                assert (normal * (grid[r, c, ::-1] - [MIDDLE, MIDDLE, grid[r, c, 0]])).sum() > 0, "the normal points inward"
        off = {s: np.concatenate(v) for s, v in off.items()}
        limit = {s: np.percentile(v, 98) for s, v in off.items()}
        assert limit[2] < 0.5 and limit[1] < 2.5 and limit[3] < 1.0, limit  # voxels; the next turn is 8 away
        share = {s: len(v) / sum(map(len, off.values())) for s, v in off.items()}
        assert 0.7 < share[2] < 0.9 and 0.03 < share[3] < 0.12, share
        with open(t + "/surfaces/surfaces.json") as f:
            report = json.load(f)
        for names in ("detected", "other_number", "field_only"), ("trust_90", "trust_80", "trust_60", "trust_below_60"):
            assert abs(sum(report[n] for n in names) - report["area_cm2"]) < 0.02, report
        assert report["turns"] == TURNS and report["trust_below_60"] < 0.05 * report["area_cm2"], report
        grid, support, meta = load(f"{t}/surfaces/strips/w+004_w+007")
        assert meta["component_winding_ids"] == [7, 6, 5, 4]
        turn, _ = turn_of(grid[len(grid) // 2], sense)
        assert np.nanmax(np.diff(turn)) < 0.1 and np.nanmax(np.abs(np.diff(turn))) < 0.4, "the turns of a strip do not follow each other"
        for k, (a, b) in zip(meta["component_winding_ids"], meta["winding_column_ranges"]):
            assert abs(np.nanmedian(turn[a:b]) - k - 0.5) < 0.1
        said = subprocess.run([sys.executable, CUTTER, t + "/surfaces", t + "/patches", "--least", "0.05"], capture_output=True, text=True)
        assert said.returncode == 0, said.stderr
        size = 0
        for f in sorted(os.listdir(t + "/patches")):
            grid = np.stack([tifffile.imread(f"{t}/patches/{f}/{c}.tif").astype(float) for c in "zyx"], -1)
            turn, part = turn_of((grid[grid[..., 0] >= 0] - 3.5) / 8, sense)
            away = np.abs(turn - part - int(f[1:].split("_")[0]))
            away = np.minimum(away, np.abs(away - 1)) * PITCH  # at the cut the part of a turn can be 0 or 1
            assert np.percentile(away, 98) < 1.0 and away.max() < 4, (f, away.max(), "a patch leaves its sheet")
            size += len(away)
        assert 0.7 < size / len(off[2]) < 1.1, (size, len(off[2]), "too little or too much of the turns is in the patches")
    return {s: f"{limit[s]:.2f}" for s in (2, 3, 1)}


def check_columns():
    """A turn in which five pleats open quickly on one side: there its columns must follow the sheet, on the other side they must stay"""
    import tl_surfaces as S

    S.library(1)
    angle, curves = np.linspace(0, 2 * np.pi, 8000), []
    for row in range(120):
        deep = min(120, max(0, row - 40) * 4) * sum(np.exp(-((((angle - c) * 30)) ** 2) / 2) for c in np.linspace(1, 2.6, 5))
        curves.append(((300 - deep)[:, None] * np.c_[np.sin(angle), np.cos(angle)] + 500).astype(np.float32))
    length = np.array([S.lengths(c)[-1] for c in curves])
    grid = S.Turns.columns(None, curves, np.ones(len(curves), bool), round(np.median(length) / S.STEP) + 1)
    longest = np.hypot(*np.moveaxis(np.diff(grid, axis=1), -1, 0)).max() / S.STEP
    smooth = np.arctan2(grid[..., 0] - 500, grid[..., 1] - 500) < 0  # the half beyond pi has no pleats
    slip = np.hypot(*np.moveaxis(np.diff(grid, axis=0), -1, 0))[smooth[1:] & smooth[:-1]].max() / S.STEP
    p = np.concatenate([np.broadcast_to(np.arange(len(grid))[:, None, None] * float(S.STEP), (*grid.shape[:2], 1)), grid], -1)
    there = np.ones(grid.shape[:2], np.uint8)
    S.cut_long(p, there, there.copy())
    left = np.nansum(np.linalg.norm(np.diff(p, axis=1), axis=-1)) / length.sum()
    assert length[-1] > 1.4 * length[0] and slip < 1 and longest < S.WIDE + 0.05 and left > 0.985, (length[-1] / length[0], slip, longest, left)

    at = np.r_[0, np.cumsum(np.r_[np.full(40, 10.0), 80, np.full(20, 1.0), np.full(40, 10.0)])]  # one wide gap, and columns that have run into each other
    eased = at.copy()
    S.lib.surf_ease(len(eased), eased, S.NARROW * S.STEP, S.WIDE * S.STEP, 2000)
    apart = np.diff(eased)
    assert eased[0] == 0 and eased[-1] == at[-1] and apart.min() > 0.95 * S.NARROW * S.STEP and apart.max() < 1.05 * S.WIDE * S.STEP, (apart.min(), apart.max())
    print(f"columns: {100 * left:.1f} % of the sheet stays, no two columns more than {longest:.1f} steps apart; beside the pleats they move by {slip:.1f} at most")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, "..", "src"))
    check_columns()
    print("test_surfaces: ok, 98 % of the vertices are closer to the true sheet than this (voxels; found, other number, only the field):",
          *(check(s, np.random.default_rng(3)) for s in (1, -1)))  # fmt: skip
