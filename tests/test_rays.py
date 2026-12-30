#!/usr/bin/env python3
"""src/tl_rays.py, src/tl_fit_inputs.py and src/eval/rays.py on artificial rolls: rays must count the sheets on them."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "src", "eval")]
import rays
import tifxyz

PITCH, FIRST, TURNS = 7.0, 60.0, 24
CUT = 0.5  # the numbers step at 180 degrees


def place(turn, z, sense=1):
    """Point of the spiral after `turn` revolutions outward, counted from +x, and its outward normal; z y x."""
    a, r = 2 * np.pi * turn * sense, FIRST + PITCH * turn
    way = np.stack([np.zeros_like(a), np.sin(a), np.cos(a)], -1)
    return np.stack([z, 420 + r * way[..., 1], 400 + r * way[..., 2]], -1), way


def write_run(folder, wrong=0.0, sense=1, seed=1):
    """A finished run of two chunks that share a layer. `wrong`: share of the pieces with a number that is one off."""
    rng = np.random.default_rng(seed)
    t, z = [], []
    for w in range(TURNS):
        n = int(2 * np.pi * (FIRST + PITCH * w) / 14)
        for height in range(7, 190, 14):
            t.append(w + (np.arange(n) + rng.random()) / n)
            z.append(np.full(n, height + 0.0))
    t, z = np.concatenate(t), np.concatenate(z)
    p, n = place(t, z, sense)
    s = np.zeros((len(p), 14), np.float32)
    s[:, 0], s[:, 2:5], s[:, 5:8], s[:, 9] = z // 24, p + rng.normal(0, 0.2, p.shape), n, 1
    side = rng.choice([-1, 1], len(p))  # the normals point either way, the labels know which
    s[:, 5:8] *= side[:, None]
    angle = sense * np.arctan2(s[:, 3] - 420, s[:, 4] - 400) / (2 * np.pi)
    t += (angle - t + 0.5) % 1 - 0.5  # the numbers step where the piece itself lies
    lab = np.zeros((len(p), 4), np.int32)
    lab[:, 0] = np.floor(t - CUT) + 1 - 10
    lab[:, 0] += (rng.random(len(p)) < wrong) * rng.choice([-1, 1], len(p))
    lab[:, 1], lab[:, 2] = side, 1000
    for chunk, lo, hi in (("c00000", 0, 4), ("c00004", 4, 7)):
        k = (s[:, 0] >= lo) & (s[:, 0] <= hi)
        s[k].tofile(f"{folder}/{chunk}.sl")
        lab[k].tofile(f"{folder}/{chunk}.lab")
    with open(folder + "/solve.cfg", "w") as f:
        f.write(f"chirality {sense}\ncut {CUT * 360:.0f}\ncore -50 400 420\ncore 300 400 420\n")
    info = {"scroll": "artificial", "level": 1, "chunks": ["c00000", "c00004"], "z0": 0, "z1": 192}
    info["surface"], info["ct"] = "x/surface-m7-L2-th0.2.zarr", "x/volumes/1-2.400um-0.2m-78keV-masked.zarr"
    with open(folder + "/run.json", "w") as f:
        json.dump(info, f)


def tool(name, *more):
    out = subprocess.run([sys.executable, os.path.join(HERE, "..", "src", name), *more], capture_output=True, text=True)
    return out.returncode, (out.stdout + out.stderr).strip().splitlines()


def true_turn(q, sense=1):
    """Turns outward of a place, and how far it lies from the sheet, in voxels of the run."""
    y, x = q[:, 1] - 420, q[:, 2] - 400
    a = sense * np.arctan2(y, x) / (2 * np.pi)
    w = (np.hypot(x, y) - FIRST) / PITCH - a
    return np.round(w) + a, (w - np.round(w)) * PITCH


def check(name, value, good):
    print(f"  {name:<74}{value}   {'ok' if good else 'WRONG'}")
    assert good, name


def test_store(tmp, sense):
    print("clockwise roll" if sense > 0 else "counter-clockwise roll")
    write_run(tmp, sense=sense)
    code, text = tool("tl_rays.py", tmp, tmp + "/store")
    assert code == 0, text
    print("  " + text[-1])
    o, d, first, last, t, level, _ = rays.load(tmp + "/store")
    n = last - first
    turn, off = true_turn(np.repeat(o, n, 0) + t[:, None] * np.repeat(d, n, 0), sense)
    off = np.abs(off)
    value = f"{np.median(off):.2f}, {off.max():.2f}"
    check("distance of the crossings from their sheets: median, largest (voxels)", value, np.median(off) < 0.3 and off.max() < 2.5)
    same = np.repeat(np.arange(len(n)), n)
    inside = np.flatnonzero(np.diff(same) == 0)
    step, truth = np.diff(level)[inside], np.round(np.diff(turn)[inside])
    check("steps between crossings are right", f"{(step == truth).mean() * 100:.2f} %", (step == truth).all())
    check("no sheet is left out", f"{(step == 1).mean() * 100:.1f} %", (step == 1).mean() > 0.995)
    check("sheets per ray", f"{np.median(n):.0f}", np.median(n) > 14)
    seeds = np.round(o + 192 * d, 3)
    check("no two rays begin at one place", len(seeds), len(np.unique(seeds, axis=0)) == len(seeds))
    share = len(n) / (np.pi * ((FIRST + PITCH * TURNS) ** 2 - FIRST**2) / PITCH * 192 * 0.0192**2 / 3 / 0.58**2)
    check("rays per square of 0.58 mm of every third turn", f"{share:.2f}", 0.6 < share < 1.6)

    with open(tmp + "/store/manifest.json") as f:
        m = json.load(f)
    mark = m.pop("fingerprint")
    text = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
    check("fingerprint of the manifest", mark[:8], hashlib.sha256(text).hexdigest() == mark)
    for k, a in m["shards"][0]["arrays"].items():
        with open(f"{tmp}/store/shard_0/{a['file']}", "rb") as f:
            data = f.read()
        assert hashlib.sha256(data).hexdigest() == a["sha256"] and len(data) == a["bytes"], k
        v = np.load(f"{tmp}/store/shard_0/{a['file']}")
        assert list(v.shape) == a["shape"] and v.dtype.str == a["dtype"], k
    check("checksums, shapes and types of the arrays", len(m["shards"][0]["arrays"]), True)


def test_fit_inputs(tmp, sense):
    z, turn = np.meshgrid(np.arange(0.0, 400, 10), 3 + np.linspace(0.02, 0.98, 90), indexing="ij")
    p, _ = place(turn, z)  # one closed turn; a hole in it must not go into the patches
    support = np.full(z.shape, 2)
    support[10:25, 30:50] = 1
    z, y, x = np.moveaxis((p + 0.5) * 8 - 0.5, -1, 0)
    trust = np.full(z.shape, 92)
    trust[:, :25] = 70  # less sure, but the fit is to have it
    tifxyz.save(tmp + "/surfaces/windings/w+003", x, y, z, support, {1: "guess", 2: "found"}, 80, 2.4, {"winding": 3}, trust)
    code, text = tool("tl_fit_inputs.py", tmp, tmp + "/fit", "--offline")
    assert code == 0, text
    n = [(tifffile.imread(f"{tmp}/fit/patches/{f}/z.tif") > 0).sum() for f in sorted(os.listdir(tmp + "/fit/patches"))]
    with open(tmp + "/fit/run_fit.sh") as f:
        text = f.read()
    check("... patches without the hole, and the command that adds them", n, 3000 < sum(n) < 3600 and "--tag turnlinks" in text)
    assert subprocess.run(["bash", "-n", tmp + "/fit/run_fit.sh"]).returncode == 0
    with open(tmp + "/fit/spiral-inputs.json") as f:
        m = json.load(f)["scroll"]
    check("the fit is told the turning sense", m["spiral_outward_sense"], m["spiral_outward_sense"] == ("CW" if sense > 0 else "ACW"))
    truth = TURNS + FIRST / PITCH  # the fit counts from the axis, so the empty core has windings as well
    check("... the number of windings, with those of the empty core", m["num_windings"], abs(m["num_windings"] - truth) <= 1.5)
    with open(tmp + "/fit/umbilicus.json") as f:
        c = json.load(f)["control_points"][0]
    check("... the axis, in voxels of the full scan", c, c == {"x": 3203.5, "y": 3363.5, "z": -396.5})
    with open(tmp + "/fit/fit-config.json") as f, open(tmp + "/fit/fit-config-2.json") as g:
        c, d = json.load(f), json.load(g)
    size = [c[k] for k in ("fit_volume_level", "z_begin", "z_end", "output_first_winding")]
    check("... level and height", size, size == [2, 0, 384, 1])
    edge = 2 * (FIRST + PITCH * TURNS)  # of the roll, in voxels of the fit, and so is the way from winding to winding
    room, way = c["model_flow_bounds_radius"], c["model_initial_dr_per_winding"]
    check("... room for all windings, and the way between two", (room, way), edge < room < edge + 200 and abs(way - 2 * PITCH) < 2)
    same = ("fit_volume_level", "z_end", "model_flow_voxel_resolution", "model_flow_bounds_radius", "model_gap_expander_num_windings")
    check("... two stages of one size", len(d) - len(c), [c[k] for k in same] == [d[k] for k in same])
    x, y, z = ((tifffile.imread(f"{tmp}/fit/outer_shell/{k}.tif") + 0.5) / 8 - 0.5 for k in "xyz")
    a = sense * np.arctan2(y - 420, x - 400) / (2 * np.pi) % 1
    off = np.hypot(x - 400, y - 420) - (FIRST + PITCH * (TURNS - 1 + a))  # the last turn ends at angle 0
    off = off[:, (a[0] > 0.1) & (a[0] < 0.9)]
    check("... the outer shell, closely round the last turn (voxels)", f"{off.min():.1f} to {off.max():.1f}", off.min() > 3 and off.max() < 16)
    with open(tmp + "/fit/relative_windings.json") as f:
        parts = [list(v["points"].values()) for v in json.load(f)["collections"].values()]
    good = [np.ptp(true_turn((np.array([q["p"][::-1] for q in r]) + 0.5) / 8 - 0.5, sense)[0] - [q["wind_a"] for q in r]) for r in parts]
    long = max(len(r) for r in parts)
    check("... relative windings in short pieces", f"{len(parts)} of up to {long}", max(good) < 0.6 and len(parts) > 100 and long == 12)

    code, _ = tool("tl_fit_inputs.py", tmp, tmp + "/fit", "--offline")
    check("made again into its own folder", code, code == 0)
    os.makedirs(tmp + "/foreign")
    with open(tmp + "/foreign/umbilicus.json", "w") as f:
        f.write("{}")
    code, text = tool("tl_fit_inputs.py", tmp, tmp + "/foreign", "--offline")
    check("nothing of others is written over", text[-1][-24:], code != 0 and os.path.getsize(tmp + "/foreign/umbilicus.json") == 2)


def test_marks(tmp):
    """Hand-made lines: right ones, and one on which the annotator left out a sheet."""
    lines = []
    for angle in np.arange(0.05, 1, 0.1):
        w = np.arange(1, TURNS - 1)
        lines.append(("line", place(w + angle, np.full(len(w), 95.0))[0], w.astype(float)))

    def right(lines, store):
        found = rays.count(rays.load(store), lines, 14.0)
        truth = np.array([lines[k][2][j] - lines[k][2][i] for k, i, j in found])
        return np.abs(np.array([v[0] for v in found.values()]) - truth) < 0.5, list(found)

    good, _ = right(lines, tmp + "/store")
    check("rays count as the lines do", f"{good.mean() * 100:.2f} % of {len(good)}", good.mean() > 0.999 and len(good) > 500)
    good, pairs = right([(a, np.delete(p, 8, 0), np.arange(len(w) - 1.0)) for a, p, w in lines], tmp + "/store")
    over = np.array([i < 8 <= j for _, i, j in pairs])
    value = f"{good[~over].mean() * 100:.0f} / {good[over].mean() * 100:.0f} %"
    check("a left-out sheet is seen, and only there", value, good[~over].all() and not good[over].any())
    write_run(tmp, wrong=0.05)
    assert tool("tl_rays.py", tmp, tmp + "/noisy")[0] == 0
    good, _ = right(lines, tmp + "/noisy")
    check("5 % of the pieces one off: pairs still right", f"{good.mean() * 100:.1f} %", good.mean() > 0.97)
    code, text = tool("tl_rays.py", tmp, tmp + "/empty", "--z0", "500")
    check("nothing to write: said in one line", text[-1][:8], code != 0 and text[-1].startswith("no rays"))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for sense in (-1, 1):
            folder = f"{tmp}/{sense}"
            os.makedirs(folder)
            test_store(folder, sense)
            test_fit_inputs(folder, sense)
        test_marks(folder)


if __name__ == "__main__":
    main()
