#!/usr/bin/env python3
"""tl_trust.py on artificial windings. One has a hole in its sheet. Beyond one angle all our numbers have slipped by one, so that every winding
goes over to the next sheet there; at another place the witness slips. Trust must be high where nothing of this is near, lower at both
places, lowest in the hole. The finished files must agree with each other, and with what tl_surfaces.py writes by itself."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
sys.path[:0] = [HERE, SRC]
import test_surfaces as S  # noqa: E402
import tifxyz  # noqa: E402

RATIO, UM, HEIGHT, WINDINGS = 2, 9.0, 600, (3, 4, 5)
OURS, THEIRS = 5.4, 1.5  # beyond these angles we and the witness have slipped
KINDS = {1: "field_only", 2: "detected"}
HOLE = 4, 3.4, 300.0, 130.0  # winding, angle, height, half its size in voxels


def radius(sheet):
    return 300 + 9.0 * sheet


def in_hole(sheet, angle, z):
    return (sheet == HOLE[0]) & (np.abs(angle - HOLE[1]) * radius(sheet) < HOLE[3]) & (np.abs(z - HOLE[2]) < HOLE[3])


def make_run(folder, rng):
    """Pieces of sheet with their numbers and what the witness says, and finished surfaces with an old trust.tif of 50 everywhere"""
    parts = []
    for sheet in range(WINDINGS[0], WINDINGS[-1] + 2):
        n = int(2 * np.pi * radius(sheet) * HEIGHT / 240)
        angle, z = 2 * np.pi * rng.random(n), HEIGHT * rng.random(n)
        found = ~in_hole(sheet, angle, z)
        angle, z = angle[found], z[found]
        way, r, own = np.stack([0 * z, np.sin(angle), np.cos(angle)], 1), radius(sheet) + rng.normal(0, 0.3, len(z)), sheet - (angle > OURS)
        errs = (rng.random(len(z)) < 0.03) * rng.choice((-1, 1), len(z))
        parts.append((np.c_[z, 500 + r * way[:, 1], 500 + r * way[:, 2], way], own, np.stack([own + 7 + (angle > THEIRS) + errs, 1000 * (rng.random(len(z)) < 0.9)], 1)))
    place, own, said = (np.concatenate(v) for v in zip(*parts))
    chunks = [f"c{i:05d}" for i in range(2)]
    for c, i in zip(chunks, (place[:, 0] < 250, place[:, 0] >= 250)):
        pieces, label = np.zeros((i.sum(), 14), np.float32), np.ones((i.sum(), 4), np.int32)
        pieces[:, 2:8], label[:, 0] = place[i], own[i]
        pieces.tofile(f"{folder}/{c}.sl")
        label.tofile(f"{folder}/{c}.lab")
        said[i].astype(np.int16).tofile(f"{folder}/{c}.wit")
    about = dict(scroll="test", ct=f"test/volumes/1-{UM:.3f}um-x.zarr", surface="test/s-L0-x.zarr", level=1, chunks=chunks, witnesses={"other": {}})
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(about, cut=0, core=[[0, 500, 500], [HEIGHT, 500, 500]]), f)
    report, joined = {}, []
    for k in WINDINGS:
        angle, z = np.arange(2 * np.pi, 0, -10 / radius(k)), np.arange(0, HEIGHT, 10.0)[:, None]
        sheet = k + (angle > OURS)
        support = np.broadcast_arrays(np.where(in_hole(sheet, angle, z), 1, 2), z)[0].astype(np.uint8)
        x, y, z = np.broadcast_arrays(500 + radius(sheet) * np.cos(angle), 500 + radius(sheet) * np.sin(angle), z)
        x, y, z = (RATIO * v + (RATIO - 1) / 2 for v in (x, y, z))
        one = x, y, z, support, np.full(support.shape, 50)
        meta = tifxyz.save(f"{folder}/surfaces/windings/w{k:+04d}", *one[:4], KINDS, 10 * RATIO, UM, dict(source="test", winding=k), one[4])
        report[f"{k:+d}"] = dict(area_cm2=meta["area_cm2"], **meta["area_cm2_by_trust"])
        joined.append([v[:, :-1] for v in one])
    *one, trust = (np.concatenate(v[::-1], 1) for v in zip(*joined))
    tifxyz.save(f"{folder}/surfaces/strips/w+003_w+005", *one, KINDS, 10 * RATIO, UM, dict(source="test"), trust)
    with open(folder + "/surfaces/surfaces.json", "w") as f:
        json.dump(dict(by_turn=report), f)


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    ask = lambda *what: subprocess.run([sys.executable, SRC + "/tl_trust.py", *what, "--threads", "2"], capture_output=True, text=True)
    trust_of = lambda folder: {n: tifffile.imread(f"{folder}/{n}/trust.tif") for n in sorted(os.listdir(folder))}
    same = lambda a, b: a.keys() == b.keys() and all((a[n] == b[n]).all() for n in a)

    def by_place(trust):
        """How likely an error is said to be, in percent: far from all, where we slip, where the witness slips, in the hole"""
        out = [[], [], [], []]
        for k in WINDINGS:
            v = 100 - trust[f"w{k:+04d}"].astype(float)
            angle, z = np.broadcast_arrays(np.arange(2 * np.pi, 0, -10 / radius(k)), np.arange(0, HEIGHT, 10.0)[:, None])
            hole = np.hypot((angle - HOLE[1]) * radius(k), z - HOLE[2]) if k == HOLE[0] else np.full(v.shape, 1e9)
            ours, theirs = (np.abs(angle - a) * radius(k) for a in (OURS, THEIRS))
            for i, there in enumerate(((ours > 350) & (theirs > 350) & (hole > 480), ours < 30, theirs < 30, hole < 15)):
                out[i].append(v[there])
        return [np.concatenate(v) for v in out]

    with tempfile.TemporaryDirectory() as t:
        make_run(t, np.random.default_rng(1))
        windings, strips = t + "/surfaces/windings", t + "/surfaces/strips"
        said = ask(t, t + "/surfaces", "--to", t + "/new")
        assert said.returncode == 0, said.stderr
        new = trust_of(t + "/new/windings")
        check("--to leaves the old files as they are", all((v == 50).all() for v in trust_of(windings).values()))
        far, ours, theirs, hole = by_place(new)
        check(f"far from all trouble an error is said to be unlikely: {far.mean():.1f} %, nowhere more than {far.max():.0f}", far.max() <= 5)
        check(f"it is likelier where our numbers slip: {ours.mean():.1f} %", ours.mean() > 1.5 * far.mean())
        check(f"and where the witness does: {theirs.mean():.1f} %", theirs.mean() > 1.25 * far.mean())
        check(f"and most of all in a hole: {hole.mean():.0f} %", hole.min() > 40)
        said = ask(t, t + "/surfaces")
        assert said.returncode == 0, said.stderr
        check("written into the surfaces it is the same", same(trust_of(windings), new))
        x, w = (np.stack([tifffile.imread(f"{f}/{c}.tif") for c in "xyz"], -1) for f in (strips + "/w+003_w+005", windings + "/w+004"))
        v, own = trust_of(strips)["w+003_w+005"], new["w+004"]
        at = int(np.flatnonzero((x[0] == w[0, 0]).all(1))[0])
        check("a strip has the trust of its windings", (v[:, at : at + w.shape[1] - 1] == own[:, :-1]).all())
        with open(t + "/surfaces/surfaces.json") as f:
            report = json.load(f)
        with open(windings + "/w+004/meta.json") as f:
            meta = json.load(f)
        area = sum(r["area_cm2"] for r in report["by_turn"].values())
        check("the areas add up", abs(sum(report[n] for n in tifxyz.STEPS) - area) < 0.03 and abs(sum(meta["area_cm2_by_trust"].values()) - meta["area_cm2"]) < 0.001)
        check("the files name the witness", "asked as well: other" in meta["trust_note"])
        check("a second time changes nothing", ask(t, t + "/surfaces").returncode == 0 and same(trust_of(windings), new))
        os.remove(t + "/c00001.wit")
        said = ask(t, t + "/surfaces", "--to", t + "/alone")
        assert said.returncode == 0, said.stderr
        far, ours, theirs, hole = by_place(trust_of(t + "/alone/windings"))
        seen = ours.mean() > 1.5 * far.mean() and theirs.max() <= far.max() and hole.min() > 40
        check(f"without a witness the same but for its slip: {far.mean():.1f}, {ours.mean():.1f}, {theirs.mean():.1f}, {hole.mean():.0f} %", seen)

    with tempfile.TemporaryDirectory() as t:  # tl_surfaces.py does it by itself
        S.make_run(t, 1, np.random.default_rng(3))
        label = np.fromfile(t + "/c00000.lab", np.int32).reshape(-1, 4)
        np.stack([label[:, 0] + 2, np.full(len(label), 900)], 1).astype(np.int16).tofile(t + "/c00000.wit")
        with open(t + "/run.json") as f:
            about = json.load(f)
        with open(t + "/run.json", "w") as f:
            json.dump(dict(about, witnesses={"other": {}}), f)
        said = subprocess.run([sys.executable, S.TOOL, t, t + "/surfaces", "--threads", "2"], capture_output=True, text=True)
        assert said.returncode == 0, said.stderr
        with open(t + "/surfaces/windings/w+005/meta.json") as f:
            check("tl_surfaces.py asks the witness by itself", "asked as well: other" in json.load(f)["trust_note"])
        said = ask(t, t + "/surfaces", "--to", t + "/new")
        assert said.returncode == 0, said.stderr
        a, b = (np.concatenate([v.ravel().astype(int) for v in trust_of(f + "/windings").values()]) for f in (t + "/surfaces", t + "/new"))
        off = np.abs(a - b)[a > 0]
        check(f"and says what tl_trust.py says afterwards ({100 * (off <= 5).mean():.0f} % of the vertices within 5)", (off <= 5).mean() > 0.9)
    print("trust:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
