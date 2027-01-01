#!/usr/bin/env python3
"""few() of src/tl_numbered.py on an artificial scroll in which every sheet outside of one radius has slipped by one number. Somebody has
the numbers of six short fibres, three inside and three outside, and of a seventh that lies on a wrong sheet by itself. He has to find the one
place where a winding is missing, say so all the way round and at every height, and leave the seventh alone. Where the numbers are right,
he has nothing to say. Then the same from a file, as somebody gives it to "turnlinks.py marks": with --rings the numbers follow. The file can be
a table with one number for each fibre, or hold points; of these one has been forgotten."""

import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402

sys.path[:0] = [T.SRC + "/eval", T.SRC]
import anchors  # noqa: E402
import benchmark_0332  # noqa: E402
import remake_0332  # noqa: E402
import tl_live  # noqa: E402
import tl_marks  # noqa: E402
import tl_numbered  # noqa: E402

failed = []


def check(what, ok):
    print(("ok    " if ok else "WRONG ") + what, flush=True)
    failed.extend([] if ok else [what])


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    truth = T.artificial_scroll(folder, seed=5, slip=(-1, 7, 140, 1e9))
    chunks = T.chunks_of(folder)
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=0, z1=400, chunk_layers=2), f)
    subprocess.run([sys.executable, T.SRC + "/tl_parts.py", folder, "--threads", "1"], check=True, capture_output=True)
    p = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])[:, 2:5]
    live = tl_live.Live(folder)
    node = np.concatenate([live.ids(c) for c in chunks])
    radius, angle = np.hypot(p[:, 1], p[:, 2]), live.angle(p)
    right = lambda: 100 * T.equal(np.asarray(live.number)[node], truth)

    def fibres(some):
        """Numbered points on pieces of one winding each: radius, side of the core, between which planes, and by how much its number is wrong"""
        points, at = tl_numbered.Points.__new__(tl_numbered.Points), []
        for k, (r, side, low, high, wrong) in enumerate(some):
            here = (np.abs((angle - side + 0.5) % 1 - 0.5) < 0.04) & (p[:, 0] > low) & (p[:, 0] < high)
            winding = truth[np.flatnonzero(here)[np.abs(radius[here] - r).argmin()]]
            at += [(i, winding + 40 + wrong, f"fibre {k}") for i in np.flatnonzero(here & (truth == winding))]
        i = np.array([q[0] for q in at])
        points.live, points.at, points.angle, points.node = live, p[i], angle[i], node[i]
        points.want, points.fibre = np.array([q[1] for q in at]), np.array([q[2] for q in at])
        return points

    given = [(60, 0.1, 0, 288, 0), (90, 0.4, 100, 288, 0), (120, 0.7, 40, 200, 0), (165, 0.2, 140, 288, 0), (185, 0.9, 20, 180, 0), (205, 0.55, 0, 240, 1), (225, 0.6, 0, 200, 0)]
    points, before = fibres(given), right()
    said, after = tl_numbered.few(live, points, price=12), right()
    check(f"{len(points.at)} points of seven fibres: {len(said)} winding missing, {said[0]['more'] if said else 0:+d} at the number {said[0]['winding'] if said else 0}", len(said) == 1 and said[0]["more"] == 1)
    check(f"said at every height, {said[0]['changed'] if said else 0} numbers change; right {before:.1f} -> {after:.1f} %", after > before + 15 and after > 92)
    check("nothing more to say", not tl_numbered.few(live, points, price=12) and right() == after)
    live.close()

    # from files. Three centimetres of fibre have to say that a winding is missing, so this scroll has large voxels now
    with open(folder + "/run.json") as f:
        about = json.load(f)
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(about, ct="x-40.000um-y.zarr"), f)
    at, winding, name = points.at, points.want, points.fibre
    turn = np.arctan2(at[:, 1], at[:, 2]) / (2 * np.pi)
    records = [dict(p=q[::-1].tolist(), w_cont=float(w + t % 1 + 0.3), source_fiber=f) for q, w, t, f in zip(at, winding, turn, name)]  # it begins somewhere else
    line = lambda f: {str(i): dict(p=at[i][::-1].tolist(), wind_a=int(winding[i])) for i in np.flatnonzero(name == f)}
    collections = {str(i): dict(name=f, metadata=dict(winding_is_absolute=True), points=line(f)) for i, f in enumerate(np.unique(name))}
    for form, found in (("records of the team", records), ("points of VC3D", dict(vc_pointcollections_json_version="1", collections=collections))):
        with open(folder + "/numbered.json", "w") as f:
            json.dump(found, f)
        got = {}
        for how in ([], ["--rings"], ["--rings"]):  # the third time there are marks in the run already
            said = subprocess.run([sys.executable, T.SRC + "/tl_marks.py", folder, folder + "/numbered.json", *how, "--threads", "1"], capture_output=True, text=True)
            live = tl_live.Live(folder)
            got.setdefault(bool(how), []).append(right())
            live.close()
        check(f"{form}: right {before:.1f} -> {got[False][0]:.1f} % as marks alone, {got[True][0]:.1f} and {got[True][1]:.1f} % if they are taken together first", min(got[True]) > max(92, got[False][0] + 10) and np.ptp(got[True]) < 0.5)
        check("and it says so, and whose number the others contradict", "1 winding missing at winding" in said.stdout and "said all the way round" in said.stdout and "count again: fibre 2, fibre 3" in said.stdout and said.stdout.count("fibre 5: its number is 1 too high") == said.stdout.count("its number is") == 1)
    # a table: for every fibre one number, at one place. The fibres are in an export of VC3D
    some, scan = np.unique(name), lambda q: ((q + 0.5) * 8 - 0.5)[:, ::-1]  # voxels of the scan, x y z
    traced = at + np.c_[np.zeros(len(at)), at[:, 1:] * tl_marks.LIFT[0] / np.hypot(at[:, 1], at[:, 2])[:, None]]  # people trace a little outside of the detected surface
    way = {f: np.flatnonzero(name == f)[np.argsort(at[name == f, 0], kind="stable")] for f in some}
    with open(folder + "/fibres.json", "w") as f:
        json.dump(dict(type="vc3d_fiber_collection", point_collections=[dict(filename=f"{f}.json", line_points=scan(traced[way[f]]).tolist()) for f in some]), f)
    row = lambda f, i: f"{winding[i]},{','.join(f'{v:.0f}' for v in scan(traced[i : i + 1])[0])},{f}"
    place = {f: way[f][len(way[f]) // (2 + k % 3)] for k, f in enumerate(some)}  # somewhere on it
    for form, lines in (("a table, one number for each fibre", ["winding,x,y,z,fibre", *(row(f, place[f]) for f in some)]),
                        ("one from a spreadsheet, without places", ["Fibre;Winding", *(f"{f}.json;{winding[way[f][0]]}" for f in some), "fibre 9;", "fibre 8;12"])):
        with open(folder + "/counted.csv", "w") as f:
            f.write("\n".join(lines) + "\n")
        got = []
        for how in ([], ["--rings"]):
            said = subprocess.run([sys.executable, T.SRC + "/tl_marks.py", folder, folder + "/fibres.json", *(how or ["--radius", "1"]), folder + "/counted.csv", "--threads", "1"], capture_output=True, text=True)
            live = tl_live.Live(folder)
            got.append(right())
            live.close()
        check(f"{form}: right {before:.1f} -> {got[0]:.1f} % as marks alone, {got[1]:.1f} % if they are taken together first", got[1] > max(92, got[0] + 10) and "1 winding missing at winding" in said.stdout)
    check("and it says which fibre is not there", said.stdout.count("fibre 8: this fibre is in none of the files given") and "fibre 9" not in said.stdout)
    # a number that has been forgotten does not take the others with it
    line = collections["3"]["points"]
    line[next(iter(line))].pop("wind_a")
    with open(folder + "/numbered.json", "w") as f:
        json.dump(dict(vc_pointcollections_json_version="1", collections=collections), f)
    p_, w_, whole, _ = tl_marks.collections(folder + "/numbered.json", 320, 320)[3]
    check("of a collection in which one number has been forgotten the others count", whole and len(p_) == len(line) - 1 and set(w_.tolist()) == set(winding[name == some[3]].tolist()))

    # a collection whose numbers are absolute, along a sheet that is right: they go up by one where it passes an angle of 0. Nothing has to move
    pieces, live = tl_marks.Pieces(folder), tl_live.Live(folder)
    sheet, far = pieces.number - pieces.steps(pieces.angle), np.hypot(pieces.place[:, 1], pieces.place[:, 2])  # the same all along one sheet
    near = np.flatnonzero((np.abs(pieces.angle) < 0.06) & (np.abs(far - 100) < 30) & (np.abs(pieces.place[:, 0] - 150) < 40))
    near = near[sheet[near] == sheet[near[np.abs(far[near] - 100).argmin()]]]
    near = near[np.argsort(pieces.angle[near])]
    whole = sheet[near] + 60 + pieces.sense * np.floor(pieces.angle[near]).astype(int)
    line = {str(k): dict(p=pieces.place[i][::-1].tolist(), wind_a=int(v)) for k, (i, v) in enumerate(zip(near, whole))}
    with open(folder + "/whole.json", "w") as f:
        json.dump(dict(vc_pointcollections_json_version="1", voxel_size_um=live.unit, collections={"1": dict(name="whole", metadata=dict(winding_is_absolute=True), points=line)}), f)
    (q, w, _, _), = tl_marks.collections(folder + "/whole.json", live.unit, live.unit)
    r, place = live.mark(q, tl_live.by_line(live, q, w)), {(c, i): k for k, (c, i) in enumerate(zip(pieces.chunk.tolist(), pieces.index.tolist()))}
    check(f"{len(near)} points with absolute numbers on both sides of an angle of 0 in the page: {r['changed']} numbers change", set(whole) == {whole[0], whole[0] + pieces.sense} and not r["changed"] and not r["missed"])
    live.close()
    for cut in (0.0, 0.25, -0.3):  # where the run begins to count
        pieces.cut, ties = cut, []
        pieces.number = sheet + pieces.steps(pieces.angle)
        tl_marks.take_points(pieces, [folder + "/whole.json"], live.unit, live.unit, argparse.Namespace(part=(0, 1), radius=1.0, weight=12, torn=0, taken={}), ties)
        ties = np.concatenate(ties)
        off = [int(pieces.number[place[q["chunk_b"], q["b"]]] - pieces.number[place[q["chunk_a"], q["a"]]] - q["d"]) for q in ties]
        check(f"and as marks, if the run begins to count at {360 * cut:.0f} degrees: {len(ties)} ties, {np.count_nonzero(off)} of them against the numbers", len(ties) > 2 and not any(off))

    # as the benchmark of PHerc0332 comes to it, with the numbered points of the team
    anchors.load = lambda: (np.repeat(at, 2, 0), np.repeat(winding + turn % 1 + 0.3, 2), np.repeat(name, 2))
    os.remove(folder + "/marks.bin")
    said = remake_0332.rings_first(folder, set(name))
    check(f"the same as the benchmark comes to it: {said[0]['right'] if said else 'nothing'} % of the points are right", len(said) == 1 and said[0]["more"] == 1 and os.path.exists(folder + tl_numbered.FILE))
# one number at one place says all others of its fibre, also where this runs two and a half times round the core and over the cut
with tempfile.TemporaryDirectory() as folder:
    for sense, cut in ((1, 0.3), (-1, 0.0), (-1, -0.2)):
        w = np.linspace(3.2, 5.7, 900)  # it grows outward; with a sense of -1 the angle falls
        q = np.c_[500 + 20 * np.sin(w), *((200 + 9 * w) * v(2 * np.pi * sense * w) for v in (np.sin, np.cos))]
        turn = lambda p: np.arctan2(p[:, 1], p[:, 2]) / (2 * np.pi)
        run = argparse.Namespace(about=dict(ct="x-2.400um-y.zarr", surface="s-L2-x", level=0), cut=cut, sense=sense, fibre_onto=lambda p, lift: p)
        number = tl_marks.wanted(w, turn(q), run)
        with open(folder + "/one.json", "w") as f:
            json.dump(dict(type="vc3d_fiber", filename="one.json", line_points=((q + 0.5) * 4 - 0.5)[:, ::-1].tolist()), f)
        with open(folder + "/one.csv", "w") as f:
            x, y, z = ((q[250] + 0.5) * 4 - 0.5)[::-1]
            f.write(f"fiber,winding,x,y,z\none,{number[250]},{x:.1f},{y:.1f},{z:.1f}\n")
        p, winding, _ = tl_marks.numbered_in(folder + "/one.csv", 9.6, 9.6, turn, run, [folder + "/one.json"])
        mine, at = tl_marks.wanted(winding, turn(p), run), [int(np.linalg.norm(q - v, axis=1).argmin()) for v in p]
        check(f"one number for a fibre that runs round 2.5 times, sense {sense:+d}, cut {cut:+.1f}: {len(p)} points, windings {mine.min()} to {mine.max()}", len(p) > 50 and (mine == number[at]).all() and np.ptp(mine) >= 2)
# which fibres are off by themselves: as few as possible, two ways if there are two, and an answer at once if all contradict each other
alone = lambda *off: tl_numbered.lone(list(range(len(off))), dict(enumerate(off)))
told = alone(0, 0, -1, -1, -1, -1), alone(0, 0, -1, -1, 0, -1, -1), alone(0, 0, -1, 0, -1, -1), alone(0, 1, 1, 0, 0), alone(0, 0, 1, 1, 1, 0), alone(0, -1, -2, -2), alone(0, 1, 0, 0, 1, 1, 0), alone()
check(f"fibres off by themselves: {told}", told == ([[]], [[4]], [[2], [3]], [[1, 2]], [[]], [[]], [[2, 3]], [[]]))
check("and two ways of three each", alone(0, 1, 1, 0, 2, 0, 1) == [[1, 2, 4], [3, 4, 5]])
check("and of sixty that alternate", 28 < len(alone(*(k % 2 for k in range(60)))[0]) < 31)
# the choice of fibres from the core to the rim (remake_0332.py --spread), among forty of which every fourth is too short
names, long = [f"fibre {i:02d}" for i in range(40)], [30 if i % 4 == 3 else 80 for i in range(40)]
winding = np.concatenate([np.full(n, 1.5 * i) for i, n in enumerate(long)])
benchmark_0332.numbered = lambda part: (None, winding, np.repeat(names, long))
some = [[int(f[-2:]) for f in remake_0332.spread(names, n, [31, 2])] for n in (9, 9, 17, 30)]
check(f"nine of forty fibres from the core to the rim: {some[0]}", some[0] == some[1] and len(set(some[0])) == 9 and {0, 1, 37, 38} < set(some[0]) and max(np.diff(some[0])) < 10)
check("the three innermost and outermost of seventeen, none too short, none twice", {0, 1, 2, 36, 37, 38} < set(some[2]) and not any(i % 4 == 3 for q in some for i in q) and [len(set(q)) for q in some] == [9, 9, 17, 30])
print("few: " + ("ok" if not failed else "WRONG"))
sys.exit(bool(failed))
