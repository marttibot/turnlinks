#!/usr/bin/env python3
"""tl_live.py on an artificial scroll in which all sheets of a sector have slipped by one number: marks set one after the other must set
the sector right, every answer must be the exact minimum that a solve from the beginning finds, and taking a mark away must bring the
old numbers back. Then the page: it is served to this computer only, and a session goes on with the marks of the last one. In a second
scroll a whole winding is miscounted at all heights: one count that holds all the way round must set most of it right."""

import copy
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.error
import urllib.request
from contextlib import closing

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402
import test_marks  # noqa: E402

sys.path.insert(0, T.SRC)
import tl_counts  # noqa: E402
import tl_live  # noqa: E402
import tl_marks  # noqa: E402
import tl_store  # noqa: E402


def cost(folder):
    with open(folder + "/solve.json") as f:
        r = json.load(f)
    assert r["proven_minimum"]
    return r["cost"]


def keep(file, fibres):
    """Saves these fibres and their links in an object store of VC3D, as far as TurnLinks looks into one"""
    new, key = not os.path.exists(file), lambda name: hashlib.md5(name.encode()).digest()
    with closing(sqlite3.connect(file)) as c, c:
        if new:
            c.executescript("""PRAGMA journal_mode=WAL; PRAGMA user_version=22;
                CREATE TABLE objects(id INTEGER PRIMARY KEY, uuid BLOB UNIQUE, state INTEGER, kind TEXT, name TEXT, geometry_manifest TEXT, meta TEXT, approval_state TEXT DEFAULT 'pending');
                CREATE TABLE fibers(object_id INTEGER PRIMARY KEY, family TEXT, manual_family INTEGER);
                CREATE TABLE edges(uuid BLOB PRIMARY KEY, state INTEGER, a_uuid BLOB, b_uuid BLOB, kind INTEGER, approval_state INTEGER, meta TEXT,
                    a_anchor_x REAL, a_anchor_y REAL, a_anchor_z REAL, b_anchor_x REAL, b_anchor_y REAL, b_anchor_z REAL);
                CREATE TABLE geometry_chunks(hash BLOB PRIMARY KEY, data BLOB);""")
        c.execute("UPDATE objects SET state=1")  # retired, if it does not come again
        c.execute("DELETE FROM edges")
        for name, f in fibres.items():
            arrays = {}
            for what in ("line_points", "control_points"):
                if what in f:
                    line = np.array(f[what], "<f8")
                    parts = [q.tobytes() for q in np.array_split(line, 2)]
                    hashes = [hashlib.sha256(q).digest() for q in parts]
                    c.executemany("INSERT OR IGNORE INTO geometry_chunks VALUES (?, ?)", zip(hashes, parts))
                    arrays[what] = dict(dtype="<f8", shape=line.shape, chunks=[h.hex() for h in hashes])
            about = json.dumps(dict(arrays=arrays))
            c.execute("INSERT INTO objects(uuid, state, kind, name, geometry_manifest, meta) VALUES (?, 0, 'fiber', ?, ?, '{}') ON CONFLICT(uuid) DO UPDATE SET state=0", (key(name), name, about))
            c.execute("INSERT OR REPLACE INTO fibers SELECT id, ?, 0 FROM objects WHERE uuid=?", (f["hv_classification"]["automatic_tag"], key(name)))
            for q in [dict(q, adjacent=k == "adjacent_branches") for k in ("branches", "adjacent_branches") for q in f[k]]:
                other = q["branch_file"][:-5]
                if name < other and other in fibres:  # both tell of it
                    said = json.dumps(dict(adjacent=q["adjacent"], **({"auto": True} if q.get("auto") else {})))
                    c.execute("INSERT INTO edges VALUES (?, 0, ?, ?, 5, 0, ?, ?, ?, ?, ?, ?, ?)", (key(name + other + said), key(name), key(other), said, *q["control_point_position"], *q["branch_control_point_position"]))


class Picture:
    """Stands for the scan"""

    level = 0

    def array(self, _):
        return np.zeros((400, 512, 512), np.uint8)

    def levels(self):
        return [1, 0]

    def tile(self, *_):
        return b"a picture"


def all_the_way_round(check):
    """Every sheet outside of one radius has slipped by one number. A person counts once, on two points at one height"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:  # a watcher may still write
        truth = T.artificial_scroll(folder, seed=5, slip=(-1, 7, 140, 1e9))
        chunks = T.chunks_of(folder)
        about = dict(chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=0, z1=400, chunk_layers=2)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        subprocess.run([sys.executable, T.SRC + "/tl_parts.py", folder, "--threads", "1"], check=True, capture_output=True)
        p = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])[:, 2:5]
        radius, angle = np.hypot(p[:, 1], p[:, 2]), np.arctan2(p[:, 1], p[:, 2])
        here = (np.abs(p[:, 0] - 168) < 13) & (np.abs(angle - 1) < 0.15)
        i, j = (np.flatnonzero(here & (np.abs(radius - r) < 6))[0] for r in (115, 170))
        live = tl_live.Live(folder)
        numbers = lambda: np.concatenate([np.array(live.number)[live.ids(c)] for c in chunks])
        right = lambda: 100 * T.equal(numbers(), truth)
        before, first, began, count = right(), numbers(), live.innermost, [0, int(truth[j] - truth[i])]
        was, here_only, r = np.array(live.number), live.mark(p[[i, j]], count), live.undo()
        check("a mark taken away leaves the numbers as they were", len(set((numbers() - first).tolist())) == 1)
        r = live.mark(p[[i, j]], count, all_round=True)
        after = right()
        shown, moved = numbers() - r["first"] - (first - began), np.count_nonzero(np.array(live.number) - r["first"] != was - began)  # as the page writes them: the innermost winding is 1
        check(
            f"counted from the core {r['moved']} have another number, the {np.mean(shown[radius < 110] == 0):.1%} inside keep theirs",
            np.mean(shown[radius < 110] == 0) > 0.98 and np.mean(shown[radius > 180] == 1) > 0.8 and moved == r["moved"],
        )
        check(
            f"one count of {count[1]} windings, the numbers say {first[j] - first[i]}: {here_only['changed']} numbers changed here, {r['changed']} all the way round,"
            f" planes {r['planes'][0]}-{r['planes'][1]}; right {before:.1f} -> {after:.1f} %",
            after > before + 12 and r["changed"] > 50 * here_only["changed"] and not r["broken"] and r["not_along"] < 0.1 * r["along"],
        )
        now = numbers()
        live.save(folder + "/live/marks.json")
        live.undo()
        tl_live.take(live, folder + "/live/marks.json", live.unit)
        check("the file of the marks says that it holds all the way round", T.equal(numbers(), now) == 1 and live.marks[-1]["all_round"])
        live.undo()
        ends = [np.flatnonzero((truth == truth[k]) & (np.abs(angle - 1) < 0.4) & (np.abs(p[:, 0] - z) < 24))[0] for z in (p[:, 0].min() + 20, p[:, 0].max() - 20) for k in (i, j)]
        two = live.mark(p[ends], count * 2, all_round=True, parts=[2, 2])
        check(f"said of two heights, it is asked between them as well: {r['along']} pieces of sheet for one, {two['along']} for two; right {right():.1f} %", two["along"] > 2.8 * r["along"] and right() > before + 10 and not two["broken"])
        live.undo()
        tl_live.take(live, folder + "/live/marks.json", live.unit)
        late = live.mark(p[[i, j]], [0, count[1] + 3], all_round=True, most=1)
        check("a mark that costs too much is given up", late["stopped"] and T.equal(numbers(), now) == 1)
        live.close()

        # another unrolling that counts right: the program finds the ring by itself, and asks
        about["witnesses"] = dict(other="elsewhere")
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        for c in chunks:
            np.stack([np.load(f"{folder}/{c}.npy") + 100, np.full(len(np.load(f"{folder}/{c}.npy")), 900)], 1).astype(np.int16).tofile(f"{folder}/{c}.wit")
        live = tl_live.Live(folder)
        asked = tl_counts.questions(live, least=0.5)
        ring = 140 / 9  # the winding at the radius where the numbers slip
        inner, outer = asked[0]["rows"][sorted(asked[0]["rows"])[2]] if asked else (0, 0)
        low = np.median(numbers() - truth) if asked else 0
        check(f"{len(asked)} question: {asked[0]['more']:+d} between {inner} and {outer}", len(asked) == 1 and asked[0]["more"] == 1 and inner - low <= ring + 1 and outer - low >= ring - 2)
        places = tl_counts.places(live, asked[0])
        r = live.mark(places[0]["points"], [0, places[0]["has"] + 1], all_round=True)
        one = right()
        check(f"{len(places)} places to count at; right with the answer {one:.1f} %", len(places) >= 3 and r["changed"] > 1000 and one > before + 12)
        live.undo()
        lines = tl_counts.heights(live, asked[0], every=0.4)
        r = tl_live.answer(live, 1, lines, name="counted as other")
        check(f"the same said at {len(lines)} heights: {right():.1f} %", len(lines) >= 4 and right() > one + 2 and r["broken"] < 0.1 * r["ties"])
        now = numbers()
        many = live.save(folder + "/live/marks.json")
        live.undo()
        tl_live.take(live, folder + "/live/marks.json", live.unit)
        check(f"in the file these are {many} collections, and one mark again, {100 * T.equal(numbers(), now):.1f} % the same", many == len(lines) and len(live.marks) == 3 and T.equal(numbers(), now) > 0.999)
        live.close()


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:  # a watcher may still write
        truth = T.artificial_scroll(folder, seed=5, slip=(1.3, 2.7, 130, 200))
        chunks = T.chunks_of(folder)
        about = dict(chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=0, z1=400, chunk_layers=2)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        subprocess.run([sys.executable, T.SRC + "/tl_parts.py", folder, "--threads", "1"], check=True, capture_output=True)
        numbers = lambda where: np.concatenate([np.fromfile(f"{where}/{c}.lab", np.int32).reshape(-1, 4)[:, 0] for c in chunks])
        before = numbers(folder)
        sl = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])
        test_marks.lines(folder, sl, truth, (1.7, 2.0, 2.3), range(1, 12, 2))

        live = tl_live.Live(folder)
        start = np.array(live.number)
        found = tl_marks.collections(folder + "/lines.json", test_marks.UM, live.unit)
        was, known = np.array(live.number), live.lately()
        r = live.effect(found[0][0][::3], lambda: dict(there=np.array(live.number)))
        check(
            f"what a mark would do is known before it is set: {r['changed']} numbers, and then all is as it was",
            r["changed"] == np.count_nonzero(r["there"] != was) > 0 and np.array_equal(live.number, was) and np.array_equal(live.lately(), known),
        )

        at = sl[:, 2:5]  # along one sheet, into the part in which the numbers have slipped: that is the place to look at
        angle, near = np.arctan2(at[:, 1], at[:, 2]), np.abs(np.hypot(at[:, 1], at[:, 2]) - 165) < 12
        some = np.flatnonzero(near & (np.abs(at[:, 0] - 168) < 12) & (angle > 0.4) & (angle < 2))
        some = some[truth[some] == np.unique(truth[some])[len(np.unique(truth[some])) // 2]]
        place = live.slip(at[some[np.argsort(angle[some])]])
        check(f"the numbers slip at an angle of 1.3, and there the page goes: {np.arctan2(place[1], place[2]):.2f}, {len(some)} pieces", len(some) > 8 and abs(np.arctan2(place[1], place[2]) - 1.3) < 0.2)

        row = live.around(*live.under(found[0][0][0]), 220)  # a fibre that was traced in VC3D: a line from piece to piece of one sheet
        whole = live.chunk(live.near(found[0][0][0][0]))
        row = row[whole["layer"][row] == whole["layer"][row[0]]]
        row = whole["place"][row[np.argsort(whole["angle"][row])]]
        way = np.concatenate([a + np.arange(0, 1, 0.05)[:, None] * (b - a) for a, b in zip(row, row[1:])])
        with open(folder + "/fibre.json", "w") as f:
            json.dump(dict(type="vc3d_fiber", filename="one.json", line_points=((way[:, ::-1] + 0.5) * live.unit / 2.4 - 0.5).tolist()), f)
        ((p, w, _, name),) = tl_marks.collections(folder + "/fibre.json", 99.0, live.unit, scan=2.4)
        ((low, *_),) = tl_marks.collections(folder + "/fibre.json", 99.0, live.unit, scan=2.4, onto=live.onto)
        down = np.linalg.norm(p - low, axis=1)  # the layer in which it runs lies so far outside of the detected surface
        off = np.linalg.norm(p[:, None] - way[None], axis=2).min(1).max()
        step = np.linalg.norm(np.diff(p, axis=0), axis=1).max() * live.unit / 1000
        check(f"a fibre from VC3D is a mark on one sheet: {len(way)} points, {len(p)} of them taken, at most {step:.2f} mm apart", name == "one.json" and off < 0.01 and 2 < len(p) < len(way) and step < 0.8 and not w.any() and np.abs(down[:, None] - np.array(tl_marks.LIFT)).min(1).max() < 0.02)

        out = way[:, 1:] / np.linalg.norm(way[:, 1:], axis=1, keepdims=True)
        deep = {s: live.depth(way + s * np.c_[np.zeros(len(way)), out], 0.8) for s in (0.8, 2.8, -1.2)}
        check(f"a fibre is moved onto its sheet from the height at which it runs, not from the usual one: {deep}", all(abs(v - deep[0.8] - (s - 0.8)) < 0.3 for s, v in deep.items()) and abs(deep[0.8] - 0.8) < 0.8)

        os.makedirs(folder + "/traced")  # a folder in which VC3D saves fibres: one is new, another one comes, the first is changed, both go
        names, there, many = [folder + f"/traced/{k}.json" for k in (1, 2)], lambda: sum(m is not None for m in live.marks), []
        threading.Thread(target=tl_live.watch, args=(live, folder + "/traced", 2.4), daemon=True).start()
        for name, points in ((names[0], way), (names[1], way[::-1]), (names[0], way[:150]), (names[0], None), (names[1], None)):
            if points is None:
                os.remove(name)
            else:
                with open(name + ".part", "w") as f:
                    json.dump(dict(type="vc3d_fiber", line_points=((points[:, ::-1] + 0.5) * live.unit / 2.4 - 0.5).tolist()), f)
                os.replace(name + ".part", name)
            time.sleep(1.5)
            many.append(there())
        check(f"fibres in a folder that is watched: {many} marks", many == [1, 2, 2, 1, 0])

        # all fibres of a project in one file, as VC3D exports them: two parts of this row, a row on the next sheet further in, and
        # links between them. One of these is wrong, but it was set by VC3D itself and nobody has looked at it
        c, half = live.near(way[0][0]), len(way) // 2
        q = live.chunk(c)
        inner = way - 9 * q["normal"][q["good"][q["tree"].query(way)[1]]]
        scan = lambda p: ((p[..., ::-1] + 0.5) * live.unit / 2.4 - 0.5).tolist()
        parts = dict(a=(way[: half + 1], "H"), b=(way[half:], "H"), c=(inner, "V"))
        fibres = {k: dict(type="vc3d_fiber", uuid=k, line_points=scan(p), hv_classification=dict(automatic_tag=hv), branches=[], adjacent_branches=[]) for k, (p, hv) in parts.items()}

        def link(kind, one, place, other, there, **more):
            for k, p, m, r in ((one, place, other, there), (other, there, one, place)):  # both tell of it
                fibres[k][kind].append(dict(branch_file=m + ".json", control_point_position=scan(p), branch_control_point_position=scan(r), pending=True, **more))

        def export(name):
            with open(name + ".part", "w") as f:
                json.dump(dict(type="vc3d_fiber_collection", version=1, point_collections=list(fibres.values())), f)
            os.replace(name + ".part", name)

        link("branches", "a", way[half], "b", way[half])
        link("adjacent_branches", "a", way[5], "c", inner[5])
        link("branches", "a", way[9], "c", inner[9], auto=True)
        export(folder + "/all.json")
        said = [(one, other, more) for one, _, other, _, more in tl_marks.links(tl_marks.fibres(folder + "/all.json"), 2.4, live.unit)]
        first, was = len(live.marks), np.array(live.number)
        tl_live.take(live, folder + "/all.json", live.unit)
        new = live.marks[first:]
        check(f"fibres in one file and the links between them: {said}, {len(new)} marks", sorted(said) == [("a.json", "b.json", 0), ("c.json", "a.json", 1)] and [m["traced"] for m in new] == [True] * 3 + [False] * 2 and new[4]["numbers"] == [0.0, 1.0] and np.array_equal(live.number, was))
        lines = {name: (p, [-1 if q is None else int(live.chunk(q[0])["node"][q[1]]) for q in live.follow(p)], None) for p, _, _, name in tl_marks.collections(folder + "/all.json", 99.0, live.unit, scan=2.4, onto=live.onto)}
        r = live.meet("a.json", way[9], "c.json", inner[9], 0, lines)
        check(f"a wrong link has its say, too: {r['changed']} numbers would change", r["changed"] > 0 or r["missed"])
        while any(live.marks[first:]):
            live.undo()
        for name, (p, *_) in lines.items():  # and between fibres that are marks of this session: tied from fibre to fibre
            r = live.mark(p, name=name, traced=True)
            lines[name] = p, r["way"], r["hold"]
        right, wrong = (live.meet("c.json", inner[5], "a.json", way[5], more, lines) for more in (1, 0))
        check(f"links tie two whole fibres: {right['ties']} ties, {right['changed']} and {wrong['changed']} numbers changed, and no fibre is torn", right["ties"] == tl_live.LINK and right["changed"] == 0 and not right["missed"] and wrong["changed"] + len(wrong["missed"]) > 0 and not any(live.parts(p) for p, *_ in lines.values()))
        while any(live.marks[first:]):
            live.undo()
        dry = subprocess.run([sys.executable, T.SRC + "/tl_marks.py", folder, folder + "/all.json", "--dry"], capture_output=True, text=True, env=dict(os.environ, PYTHONWARNINGS="error"))
        check("and as marks for a solve: " + "; ".join(k.strip() for k in dry.stdout.splitlines()[:2]), dry.returncode == 0 and "3 fibres, and 2 of 2 links" in dry.stdout and "100.0 %" in dry.stdout)
        threading.Thread(target=tl_live.watch, args=(live, folder + "/all.json", 2.4), daemon=True).start()
        time.sleep(1.5)
        check("a session that watches the same file does not set them once more", there() == 0)
        tl_marks.forget(folder)
        whole = copy.deepcopy(fibres)
        in_store = lambda name: keep(name, fibres)  # as VC3D does it
        for name, save in ((folder + "/exported.json", export), (folder + "/project.vcobj", in_store), (folder + "/shared.vcobj", in_store)):
            many, fibres, place = [], copy.deepcopy(whole), name
            save(name)
            if "shared" in name:  # by a server, for several people
                import test_store

                stand, tl_store.EVERY = test_store.Stand(name), 0.3
                place = f"http://127.0.0.1:{stand.port}"
            threading.Thread(target=tl_live.watch, args=(live, place, 2.4), daemon=True).start()
            for step in range(4):
                if step == 1:  # the link to the neighbour goes, then this fibre, then all
                    fibres["c"]["adjacent_branches"] = fibres["a"]["adjacent_branches"] = []
                elif step:
                    fibres = {k: v for k, v in fibres.items() if k != "c" and step == 2}
                if step:
                    save(name)
                time.sleep(2.5)
                many.append(there())
            check(f"and in what is watched, {os.path.basename(place)}: {many} marks", many == [5, 4, 3, 0])

        num = lambda on: [int(live.number[live.chunk(c)["node"][i]]) for c, i in on]
        slip = low.astype(float).copy()
        for j in range(len(low) // 2, len(low) - 1):  # one point of it slips to the next sheet
            c, i = live.under(low[j])
            near = [(low[j] + d * live.chunk(c)["normal"][i]) for d in np.arange(3, 12, 0.5)]
            near = [q for q in near if live.under(q) and abs(num([live.under(q)])[0] - num([(c, i)])[0]) == 1]
            if near:
                slip[j] = near[0]
                break
        plain, r = live.mark(slip), live.undo()
        r = live.mark(slip, traced=True)
        tied = live.relations[-1]
        check(f"all {len(tied) + 1} pieces of a fibre are tied to one of them, so that it cannot tear in its middle", len(tied) > 5 and len(np.unique(tied[["chunk_a", "a"]])) == 1 and np.all(tied["weight"] == live.light))
        check(f"one point of a fibre that lies on the next sheet does no harm: {plain['changed']} numbers would change if it counted, {r['changed']} do", len(near) and plain["changed"] > 0 == r["changed"] and live.follow(slip)[j] is None and not r["missed"])
        live.undo()

        r, now = live.mark(*found[0][:2]), np.array(live.number)
        (node, old), z = live.lately(), int(found[0][0][0][0])
        same = np.array_equal(node, np.flatnonzero(now != start)) and np.array_equal(old, start[now != start]) and np.array_equal(live.before(z), start[live.plane(z)[1]])
        check(f"the {r['changed']} numbers that a mark has changed are known, and what they were", r["changed"] == len(node) > 0 and same)
        live.undo()
        check("and the other way round when it is taken away", np.array_equal(live.lately()[0], node) and np.array_equal(live.lately()[1], now[node]) and np.array_equal(live.number, start))
        answers = [live.mark(p, w, name=name) for p, w, _, name in found]
        moved = sum(a["changed"] for a in answers)
        check(f"{len(answers)} marks, {moved} numbers changed, all marks kept", moved > 0 and not any(a["broken"] for a in answers))

        p, w = found[0][:2]  # one more step than the first mark says, on the same sheets
        z, torn = int(p[0][0]), lambda: {tuple(np.round(q, 3)) for c in chunks for q in live.breaks(c).tolist()}
        r = live.mark(p, np.asarray(w) + (np.arange(len(p)) == len(p) - 1), weight=3)
        a, b, wanted, says = (r["missed"] or [[0, 0, 0, 0]])[0]
        check(f"a count that others hold is not kept, and the answer says so: {r['steps']} steps, points {a} and {b}, {wanted} wanted, {says} there", len(r["missed"]) == 1 and b == len(p) - 1 and wanted == says + 1)
        live.undo()
        whole = torn()
        angle, radius = np.arctan2(sl[:, 3], sl[:, 4]), np.hypot(sl[:, 3], sl[:, 4])
        at = lambda r, a, h: (np.abs(radius - r) + 100 * np.abs(angle - a) + np.abs(sl[:, 2] - h)).argmin()
        one = at(150, -1, 150)  # where no mark holds the numbers
        live.mark([sl[k, 2:5] for k in (one, at(radius[one] + 9, angle[one], sl[one, 2]))], None)  # two sheets are said to be one
        new, places = [tuple(np.round(q, 3)) for rows in live.torn() for q in rows.tolist()], live.tears()
        near = all(min(np.abs(np.array(q[:3]) - k[:3]).max() for k in new) < 60 for q in places)
        check(f"a wrong mark: {len(new)} links along sheets are torn now, in {len(places)} places", set(new) == torn() - whole and len(places) > 0 and near)
        many, doubts = tl_live.places(live, folder + "/places.json", 5, 2.4), np.array(live.doubts(5))  # and the list for VC3D
        with open(folder + "/places.json") as f:
            (listed,) = json.load(f)["collections"].values()
        back = [(np.array(q["p"][::-1]) + 0.5) * 2.4 / live.unit - 0.5 for q in listed["points"].values()]
        none = tl_marks.collections(folder + "/places.json", 2.4, live.unit)
        check(f"the {many} most doubtful places as points for VC3D, which are no marks", many == len(doubts) > 0 and np.abs(back - doubts[:, :3]).max() < 0.02 and not none)
        live.undo()
        middle = p.mean(0)
        xy, node = live.plane(z)
        i = np.linalg.norm(xy[:, :2] - middle[[2, 1]], axis=1).argmin()  # a piece that is clicked on, at its end
        near = xy[i, :2] + 0.9 * xy[i, 2:]
        clicked = live.under(np.array([z, near[1], near[0]])), live.clicked(np.array([[z, near[1], near[0]]]), 0, int(node[i]), None)
        check("a click takes the piece that was shown", live.chunk(clicked[1][0])["node"][clicked[1][1]] == node[i])

        live.undo(answers[3]["mark"])
        live.mark(*found[3][:2], name=found[3][3])
        again = np.concatenate([r for r in live.relations if r is not None])
        many = live.save(folder + "/live/marks.json", um=2.0)
        assert live.close(write=True) == 0
        after, settled = numbers(folder), cost(folder)
        a, b = (100 * T.equal(v, truth) for v in (before, after))
        check(f"right numbers: {a:.1f} % without marks, {b:.1f} % with marks", b > a + 2 and b > 98)
        check("the numbers without marks are kept", np.array_equal(numbers(folder + "/unmarked"), before))
        again.tofile(folder + "/again.bin")
        os.makedirs(folder + "/alone")
        shutil.copytree(folder, folder + "/alone/run", ignore=shutil.ignore_patterns("alone", "live", "*.lab", "*.vcobj*"))  # the store of the fibres may just be closing
        env = dict(os.environ, MARKS=folder + "/again.bin", OMP_NUM_THREADS="1")
        for name in ("START", "INIT", "KEEP", "LIVE"):
            env.pop(name, None)
        command = [T.SRC + "/tl_label", folder + "/alone/run/solve.cfg", folder + "/alone/run/solve.json", *(f"{folder}/alone/run/{c}" for c in chunks)]
        subprocess.run(command, env=env, check=True, capture_output=True)
        alone = cost(folder + "/alone/run")
        check(f"cost {settled} mark by mark, {alone} in a solve from the beginning with the same marks", settled == alone)
        env.pop("MARKS")
        said = subprocess.run(command, env=dict(env, START=folder + "/state", UH="30"), check=True, capture_output=True, text=True).stderr  # UH: weight of the hints
        check("a solve goes on from its state with the sides of its own numbers, and does not find them again", "as in the labels" in said and "does not fit" not in said and "outward side: " in said and "steps; angle" not in said)

        live = tl_live.Live(folder)  # the next session
        tl_live.take(live, folder + "/live/marks.json", live.unit)
        same = np.concatenate([np.array(live.number)[np.fromfile(f"{folder}/live/{c}.id", np.int32)] for c in chunks])
        check(f"the next session begins with the {many} marks", many == len(found) and T.equal(same, after) == 1)
        for _ in range(many):
            live.undo()
        check("without all marks the numbers are the old ones", live.undo() is None and len(set((np.array(live.number) - start).tolist())) == 1)

        done = []
        threading.Thread(target=lambda: done.append(tl_live.page(live, Picture(), 8779, None, False)), daemon=True).start()

        def ask(path, data=None, **header):
            r = urllib.request.Request("http://127.0.0.1:8779/" + path, None if data is None else json.dumps(data).encode(), header)
            try:
                with urllib.request.urlopen(r, timeout=20) as f:
                    return f.read()
            except urllib.error.HTTPError as e:
                return e.code

        for _ in range(100):
            time.sleep(0.05)
            try:
                text = ask("").decode()
                break
            except OSError:
                pass
        check("the page comes, with what it must know", '"scroll"' in text and "/*ABOUT*/" not in text)
        plane = ask("plane/60")
        n = int(np.frombuffer(plane, np.int32, 1)[0])
        check(f"plane 60: {n} pieces and their numbers", n > 50 and len(plane) == 4 + 20 * n and len(ask("numbers/60")) == 4 * n)
        points = dict(points=found[0][0].tolist(), numbers=found[0][1].tolist())
        check("no other page can set a mark", ask("mark", points) == 403 and ask("plane/60", Host="elsewhere.org") == 403)
        r = json.loads(ask("mark", points, **{"X-TurnLinks": "live"}))
        kept = json.loads(ask("marks"))["marks"]
        check("a mark that comes from the page is kept and saved", r["broken"] == 0 and len([m for m in kept if m]) == 1 and os.path.exists(folder + "/live/marks.json"))
        with open(folder + "/live/marks.json") as f:
            saved = json.load(f)["collections"].values()
        ids = [k for c in saved for k in c["points"]]
        check("the file is one that the object store of VC3D takes: no point id twice, and an identity", len(set(ids)) == len(ids) > 0 and all(re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", c["uuid"]) for c in saved))
        r = json.loads(ask("undo", {}, **{"X-TurnLinks": "live"}))
        check("and can be taken away", r["seconds"] >= 0 and not any(json.loads(ask("marks"))["marks"]))
        ask("finish", {}, **{"X-TurnLinks": "live"})
        for _ in range(100):
            time.sleep(0.05)
            if done:
                break
        check("Finish ends the page", done == [True])
        live.close()

        # all lines have been taken in by "turnlinks.py marks". Then, in the file that is watched, one goes and one is changed, then all go
        with open(folder + "/lines.json") as f:
            lines = json.load(f)
        subprocess.run([sys.executable, T.SRC + "/tl_marks.py", folder, folder + "/lines.json", "--um", str(test_marks.UM)], check=True, capture_output=True)
        live, news, again = tl_live.Live(folder), [], []
        live.flat = types.SimpleNamespace(after=lambda: again.append(live.news["turn"]))
        with_all = np.count_nonzero(live.number + (start[0] - live.number[0]) != start)
        threading.Thread(target=tl_live.watch, args=(live, folder + "/lines.json", test_marks.UM), daemon=True).start()
        limit, much = tl_live.MUCH, []
        for step in range(3):
            tl_live.MUCH = limit if step == 2 else -1  # at first everything is much
            if step:
                one, other, *_ = lines["collections"]
                lines["collections"].pop(one)
                changed = lines["collections"][other]["points"]
                changed.pop(list(changed)[-1])
                lines["collections"] = lines["collections"] if step == 1 else {}
                with open(folder + "/lines.part", "w") as f:
                    json.dump(lines, f)
                os.replace(folder + "/lines.part", folder + "/lines.json")
            time.sleep(3)
            news.append([live.news["turn"], live.news.get("came"), live.news.get("went")])
            much.append(live.news.get("much"))
        check(f"the page hears of a mark that moves much of the scroll: {much}", much[1] is not None and much[2] is None)
        check(f"the sheet that the page shows is laid flat again, before the page hears of it: {again}", again and again[0] == 0)
        check(f"marks of an earlier solve go out with the file that is watched: {news}, {with_all} numbers had changed", news == [[0, None, None], [1, 1, 2], [2, 0, len(found) - 1]] and with_all > 0 and len(set((np.array(live.number) - start).tolist())) == 1)
        live.close()
    all_the_way_round(check)
    print("live:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
