#!/usr/bin/env python3
"""tl_vc3d.py: a fibre that is saved in VC3D, or a focus point that is moved there, brings the sheet into VC3D.  Part of TurnLinks, MIT licence.

VC3D is a stand-in here: it answers the calls that we make as apps/VC3D/agent_bridge/SPEC.md of the team's villa describes them, and
is as strict: a surface is listed only a moment after its import, no identity comes twice into a store, only the things of the
store that is chosen for them are listed, and nobody may write to the store of a fibre that is open."""

import contextlib
import http.client
import http.server
import io
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import zipfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE) + "/src"]
import test_join as T
import tl_live
import tl_segment
import tl_vc3d
from test_live import Picture, keep

LEFT = dict(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else {}  # the program itself runs with 3.9 as well, the Python of a Mac
VOLUME, UM = "20250101000000", 2.4


class Asked:
    """A VC3D that gives these answers, one after the other"""

    def __init__(self, *has):
        self.has = list(has)

    def ask(self, _):
        return self.has.pop(0)


class Stand:
    """A VC3D that is running, with a project and a volume open"""

    def __init__(self, folder, fibres):
        self.folder, self.asked, self.jobs, self.edited, self.lines = folder, [], {}, False, []
        self.stores = {"mine": dict(path=fibres, surfaces={"old": dict(id="old", name="of the annotator", tags=[])}, seen=set())}
        self.routes, self.active, self.volume = dict(surface="mine", fiber="mine", point_collection="mine"), "old", VOLUME
        self.dots, self.lit, self.project, self.open_fibre = {"mine": {"of the annotator": [[1, 2, 3]]}, "ours": {}}, ["old"], "/project.vcproj", True
        self.focus, self.late, self.too_soon, self.shared = dict(x=1.0, y=1.0, z=1.0), 0, 0, None
        self.write()
        self.open("bridge")

    def open(self, name):
        self.place = f"{self.folder}/{name}"
        self.door = socket.socket(socket.AF_UNIX)
        self.door.bind(self.place)
        self.door.listen(4)
        threading.Thread(target=self.serve, args=(self.door,), daemon=True).start()

    def close(self):
        """Somebody closes VC3D: its project file is what is left of it"""
        self.write()
        self.door.close()
        os.remove(self.place)
        for line in self.lines:
            line.shutdown(socket.SHUT_RDWR)
        self.lines, self.active = [], None

    def write(self):
        with open(self.folder + "/project.vcproj", "w") as f:
            json.dump(dict(format="vcproj", selections={k: v for k, v in self.routes.items() if v}, stores=[dict(id=k) for k in self.stores]), f)

    def serve(self, door):
        while True:
            try:
                line, _ = door.accept()
            except OSError:
                return
            self.lines.append(line)
            threading.Thread(target=self.talk, args=(line,), daemon=True).start()

    def talk(self, line):
        for text in line.makefile("rb"):
            q = json.loads(text)
            assert q["jsonrpc"] == "2.0"
            self.asked.append((q["method"], q["params"]))
            try:
                answer = dict(result=getattr(self, q["method"].replace(".", "_"))(**q["params"]))
            except (KeyError, ValueError) as e:
                answer = dict(error=dict(code=-32005, message=str(e), data=dict(detail="the stand-in says so")))
            note = json.dumps(dict(jsonrpc="2.0", method="job.progress", params={})) + "\n"  # comes in between
            text = (note + json.dumps(dict(jsonrpc="2.0", id=q["id"], **answer)) + "\n").encode()
            try:
                line.sendall(text[:50])  # an answer may come in pieces
                time.sleep(0.001)
                line.sendall(text[50:])
            except OSError:
                return

    def listed(self):
        return self.stores[self.routes["surface"]]["surfaces"] if self.routes["surface"] else {}

    def ping(self):
        return dict(pong=True, pid=1, version="stand-in", protocolVersion=2)

    def state_get(self):
        stores = [dict(id=k, path=s["path"], hosted=bool(self.shared) and k == "mine", writable=True, available=os.path.exists(s["path"])) for k, s in self.stores.items()]
        return dict(author=self.shared, authorConfigured=True, project=dict(path=self.folder + self.project), stores=stores, routes=dict(self.routes), volume=dict(id=self.volume, voxelSize=UM), segmentationEditingEnabled=self.edited,
                    activeSurface=self.active and dict(id=self.active), focusPoi=dict(position=dict(self.focus)), viewers=self.viewers())

    def viewers(self):
        return [dict(surfName="xy plane")] + [dict(surfName="line_annotation_slice_1_line_current_cut")] * self.open_fibre

    @property
    def points(self):
        """The collections that are listed"""
        return self.dots.get(self.routes["point_collection"], {})

    def stores_create(self, path):
        if os.path.exists(path) or path in [s["path"] for s in self.stores.values()]:
            raise ValueError("A file already exists at that path, or the project knows such a store already")
        with sqlite3.connect(path) as d:
            d.executescript("CREATE TABLE objects(id INTEGER PRIMARY KEY, uuid BLOB, state INTEGER, version INTEGER, kind TEXT, name TEXT); CREATE TABLE object_tags(object_id INTEGER, tag TEXT)")
        return self.stores_attach(path)

    def stores_attach(self, path):
        with sqlite3.connect(path) as d:
            rows = d.execute("SELECT o.uuid, o.name, t.tag FROM objects o LEFT JOIN object_tags t ON t.object_id = o.id WHERE o.state = 0").fetchall()
        there = {str(uuid.UUID(bytes=u)): dict(id=str(uuid.UUID(bytes=u)), name=n, tags=[t] if t else []) for u, n, t in rows}
        self.stores["ours"] = dict(path=path, surfaces=there, seen=set(there))
        self.dots["ours"] = self.dots.get("ours", {})
        return dict(storeId="ours", readOnly=False, path=path)

    def stores_detach(self, storeId):
        assert not os.path.exists(self.stores[storeId]["path"]), "the real one crashes if it has shown surfaces of this store"
        del self.stores[storeId]
        self.routes = {k: None if v == storeId else v for k, v in self.routes.items()}
        return {}

    def kept(self, path, new, name, tags, kind="surface"):
        """An object of our store in the file, as far as we read it"""
        with sqlite3.connect(path) as d:
            one = d.execute("INSERT INTO objects(uuid, state, version, kind, name) VALUES(?, 0, 1, ?, ?)", (uuid.UUID(new).bytes, kind, name)).lastrowid
            d.executemany("INSERT INTO object_tags VALUES(?, ?)", [(one, t) for t in tags])

    def guard(self, store):
        assert not (self.open_fibre and store == self.routes["fiber"]), "the real one cannot save the open fibre any more"

    def objects_export(self, uuid, store, path):
        self.jobs["job-2"] = dict(path=path)
        if path.endswith(".json"):
            with sqlite3.connect(self.stores[store]["path"]) as d:
                name = d.execute("SELECT name FROM objects WHERE uuid = ?", (__import__("uuid").UUID(uuid).bytes,)).fetchone()[0]
            with open(path, "w") as f:
                json.dump({"uuid": uuid, "name": name, "points": self.dots[store][name]}, f)
            return dict(jobId="job-2")
        os.makedirs(path)
        with open(path + "/meta.json", "w") as f:
            json.dump(dict(format="tifxyz", uuid=uuid, name=self.stores[store]["surfaces"][uuid]["name"]), f)
        for c in ("x", "y", "z", "support"):
            tifffile.imwrite(f"{path}/{c}.tif", np.ones((3, 3), np.float32))
        return dict(jobId="job-2")

    def stores_route(self, kind, storeId):
        self.routes[kind] = storeId
        self.active = None if kind == "surface" else self.active
        return dict(routes=self.routes)

    def objects_import(self, kind, path, store, tags):
        self.guard(store)
        if kind == "point_collection":
            with open(path) as f:
                q = json.load(f)
            self.dots[store][q["name"]] = q["points"]
            self.jobs["job-3"] = dict(uuids=[q["uuid"]], existing=[], problems=[])
            return dict(jobId="job-3")
        with open(path + "/meta.json") as f:
            meta = json.load(f)
        shape = {tifffile.imread(f"{path}/{c}.tif").shape for c in "xyz"}
        if kind != "surface" or meta["format"] != "tifxyz" or len(shape) != 1:
            raise ValueError("not a surface")
        s, new = self.stores[store], meta["uuid"]
        report = dict(uuids=[], existing=[new], problems=[]) if new in s["seen"] else dict(uuids=[new], existing=[], problems=[])
        s["seen"].add(new)
        if store == "ours" and report["uuids"]:
            self.kept(s["path"], new, meta["name"], tags)
        points = np.stack([tifffile.imread(f"{path}/{c}.tif") for c in "xyz"], -1)
        about = dict(id=new, name=meta["name"], tags=tags, points=points[tifffile.imread(path + "/support.tif") > 0])
        threading.Timer(0.3, lambda: s["surfaces"].update({new: about})).start()  # listed a moment later
        self.jobs["job-1"] = report
        return dict(jobId="job-1")

    def job_status(self, jobId):
        return dict(state="succeeded", result=self.jobs[jobId], message="", label="import")

    def segments_list(self):
        return dict(segments=[{k: v for k, v in s.items() if k != "points"} for s in self.listed().values()], loading=False)

    def segments_activate(self, segmentId):
        if segmentId not in self.listed():
            raise ValueError("Segment not found")
        self.active = segmentId
        return dict(activated=True)

    def segments_delete(self, segmentId, confirm):
        assert confirm
        del self.listed()[segmentId]
        with sqlite3.connect(self.stores[self.routes["surface"]]["path"]) as d:
            d.execute("UPDATE objects SET state = 1, version = version + 1 WHERE uuid = ?", (uuid.UUID(segmentId).bytes,))
        return {}

    def points_list(self):
        self.late -= 1  # after VC3D has been opened, a moment later than the file
        return dict(collections=[dict(name=k, points=p) for k, p in self.points.items() if self.late < 0])

    def points_clear_collection(self, collection):
        if self.late >= 0:
            self.too_soon += 1
            raise ValueError("Unknown collection: " + collection)
        self.guard(self.routes["point_collection"])
        del self.points[collection]
        with sqlite3.connect(self.stores[self.routes["point_collection"]]["path"]) as d:
            d.execute("UPDATE objects SET state = 1, version = version + 1 WHERE state = 0 AND name = ?", (collection,))
        return {}

    def points_commit(self, collection, points):
        self.guard(self.routes["point_collection"])
        if collection not in self.points:
            self.kept(self.stores[self.routes["point_collection"]]["path"], str(uuid.uuid4()), collection, [], "point_collection")
        self.points.setdefault(collection, []).extend([p["x"], p["y"], p["z"]] for p in points)
        return {}

    def points_set_collection_color(self, collection, color):
        assert collection in self.points and len(color) == 3
        return {}

    def viewer_get_render_settings(self):
        return dict(highlightedSurfaceIds=list(self.lit))

    def viewer_set_render_settings(self, highlightedSurfaceIds):
        self.lit = highlightedSurfaceIds
        return {}

    def viewer_center_on_point(self, viewer, point):
        assert viewer == "segmentation"
        self.middle = point
        return {}


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    def until(what, seconds=20):
        end = time.time() + seconds
        while time.time() < end and not what():
            time.sleep(0.05)
        return bool(what())

    with tempfile.TemporaryDirectory(**LEFT) as folder:
        tl_vc3d.HOME, tl_vc3d.RECORDS, tl_vc3d.BEFORE = folder, folder + "/notes", folder + "/before.json"
        T.artificial_scroll(folder, seed=5, slip=(1.3, 2.7, 130, 200))
        chunks = T.chunks_of(folder)
        about = dict(scroll="a scroll", chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct=f"{VOLUME}-2.400um-y.zarr", surface="s-L2-x", level=1, z0=0, z1=400, chunk_layers=2)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        subprocess.run([sys.executable, T.SRC + "/tl_parts.py", folder, "--threads", "1"], check=True, capture_output=True)
        sl = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])
        live, address = tl_live.Live(folder), []

        # a fibre along one sheet: a line from piece to piece
        at = sl[:, 2:5]
        seed = at[np.argmin(np.abs(np.hypot(at[:, 1], at[:, 2]) - 190) + np.abs(at[:, 0] - 168) + 100 * np.abs(np.arctan2(at[:, 1], at[:, 2]) + 1.6))]
        at_all = at
        row, whole = live.around(*live.under(seed), 220), live.chunk(live.near(seed[0]))
        row = row[whole["layer"][row] == whole["layer"][row[0]]]
        row = whole["place"][row[np.argsort(whole["angle"][row])]]
        way = np.concatenate([a + np.arange(0, 1, 0.05)[:, None] * (b - a) for a, b in zip(row, row[1:])])
        scan = lambda p: ((np.asarray(p, float)[..., ::-1] + 0.5) * live.unit / UM - 0.5).tolist()
        fibre = lambda p: dict(line_points=scan(p), control_points=scan(p[[0, len(p) // 2, -1]]), hv_classification=dict(automatic_tag=None), branches=[], adjacent_branches=[])
        os.makedirs(folder + "/notes")
        store = folder + "/project.vcobj"
        keep(store, {"one": fibre(way)})
        vc3d = Stand(folder, store)
        with open(folder + "/notes/a.json", "w") as f:
            json.dump(dict(name="a", path=vc3d.place, pid=1, startedAt=5), f)
        with open(folder + "/notes/b.json", "w") as f:  # a VC3D that has crashed
            json.dump(dict(name="b", path=folder + "/nobody", pid=2, startedAt=9), f)
        bridge = tl_vc3d.Bridge()
        check("the VC3D that is still there is found by its note, and says where it keeps its fibres", bridge.about["version"] == "stand-in" and tl_vc3d.fibres_from(bridge) == (store, None))
        os.rename(folder + "/notes/a.json", folder + "/a.json")
        came = []
        late = threading.Thread(target=lambda: came.append(tl_vc3d.once_there()), daemon=True)
        late.start()
        time.sleep(1.5)
        early = bool(came)
        os.rename(folder + "/a.json", folder + "/notes/a.json")
        late.join(10)
        check("without a VC3D it says how to start one, and goes on when it is there", not early and came and came[0].about["version"] == "stand-in")
        names = [("Zoë Ann", True), ("zoe", False)]  # what is set in VC3D, or the login name if nothing is
        shared = [tl_vc3d.fibres_from(Asked(dict(stores=[dict(id="s", endpoint="ssh://h:1", hosted=True)], routes=dict(fiber="s"), author=a, authorConfigured=q))) for a, q in names]
        check(f"a store that others share, and how this annotator's fibres are called there: {shared}", [q[1] for q in shared] == ["Zo___Ann", "anon"] and shared[0][0] == "ssh://h:1")
        ours_, his = "a_b_20261229T153408369_000072.json", "b_20261229T153408369_000001.json"
        check("whose fibre it is", [tl_vc3d.mine(name, "a_b") for name in (ours_, his, f"{his} and {ours_}", "one.json")] == [True, False, True, True] and tl_vc3d.mine(his, None))
        try:
            bridge.ask("segments.activate", segmentId="nothing")
            said = ""
        except tl_vc3d.Trouble as e:
            said = str(e)
        check(f"an error is told: {said}", "Segment not found" in said and "stand-in says so" in said)

        done = []
        threading.Thread(target=lambda: done.append(tl_live.page(live, Picture(), 0, None, False, lambda url: address.append(url))), daemon=True).start()
        until(lambda: address)
        client = threading.Thread(target=tl_vc3d.follow, args=(address[0], None, 6, 2), kwargs=dict(dots=True, next_=3), daemon=True)
        client.start()
        ours = lambda: list(vc3d.stores.get("ours", dict(surfaces={}))["surfaces"].values())
        shown = lambda name: len(ours()) == 1 and name in ours()[0]["name"] and vc3d.active == ours()[0]["id"]
        check("a session that does not read the store gets the fibre handed over, and the sheet comes into VC3D", until(lambda: shown("one")))
        s = ours()[0]
        step = tl_segment.STEP * live.unit / 1000  # mm from one vertex to the next
        far = np.linalg.norm(s["points"][:, None] - np.array(scan(way))[None, ::10], axis=2).min(0) * UM / 1000
        check(f"it is the sheet with the fibre: {s['name']}, {len(s['points'])} vertices, {step:.2f} mm apart, the fibre {np.median(far):.2f} mm from the next one", np.median(far) < 0.8 * step and s["tags"] == [tl_vc3d.TAG])
        check("it lies in a store of ours, and nothing is written to the annotator's, in which a fibre is open", vc3d.routes == dict(surface="ours", point_collection="ours", fiber="mine") and vc3d.stores["mine"]["surfaces"].keys() == {"old"} and not any(q.get("store") == "mine" for _, q in vc3d.asked))
        our = lambda kind: vc3d.points.get(kind[0])
        until(lambda: our(tl_vc3d.DOTS) and our(tl_vc3d.NEXT))
        places = np.array([scan(q[:3]) for q in live.doubts()[:3]])
        check(f"the {len(places)} most doubtful places are in the list of points", len(places) and np.abs(np.array(our(tl_vc3d.NEXT)) - places).max() < 0.02)
        dots, at, line = np.array(our(tl_vc3d.DOTS)), np.array(fibre(way)["control_points"]), np.array(scan(way))
        near = np.linalg.norm(dots[:, None] - at[None], axis=2).argmin(1)  # each belongs to one of the points that were set
        course = [line[min(k + 4, len(line) - 1)] - line[max(k - 4, 0)] for k in (np.linalg.norm(line - q, axis=1).argmin() for q in at)]
        off = np.abs([(d - at[k]) @ course[k] / np.linalg.norm(course[k]) for d, k in zip(dots, near)])
        to = np.linalg.norm(dots[:, None] - s["points"][None], axis=2).min(1)
        check(f"{len(dots)} points show the sheet across the fibre at the points that were set: {off.max():.2f} voxels from their planes, {to.max() * UM / 1000:.2f} mm from the next vertex", set(near) == {0, 1, 2} and off.max() < 0.5 and to.max() * UM / 1000 < 0.8 * step)
        check("the flat view looks at the place", np.linalg.norm(np.array(scan(way)) - [vc3d.middle[k] for k in "xyz"], axis=1).min() * UM / 1000 < 0.1)

        first = s["id"]
        place = way[len(way) // 5]
        vc3d.focus = dict(zip("xyz", scan(place)))
        check("the focus point is moved: the sheet there comes, and the one before it goes", until(lambda: shown("focus") and ours()[0]["id"] != first))
        real, words = (tl_live.aside, tl_segment.make), io.StringIO()
        tl_live.aside, tl_segment.make = lambda *_: 1.7, lambda *a: dict(real[1](*a), apart=0.9)  # the surface runs beside the place
        with contextlib.redirect_stdout(words):
            vc3d.focus = dict(zip("xyz", scan(way[len(way) // 4])))
            aside = until(lambda: shown("focus, 1.7 mm beside") and "misses this place by 1.7 mm" in words.getvalue())
            tl_live.aside = lambda grid, at, unit, um: 0 if um > 1 else 0.9 / live.unit  # it goes through it, but would not do so by itself
            vc3d.focus = dict(zip("xyz", scan(place)))
            apart = until(lambda: shown("focus") and not shown("beside") and "with this number lie 0.9 mm beside this place" in words.getvalue())
        tl_live.aside, tl_segment.make = real
        check("where the surface runs beside the place, or most of its winding does, one is told: " + "; ".join(q.strip() for q in words.getvalue().splitlines() if "beside" in q), aside and apart)
        # a trace that leaves its sheet at its last point: somebody has to hear it now, and where. And a click where nothing is
        last = way[-1] + 40 * np.array([0, *way[-1][1:]]) / np.linalg.norm(way[-1][1:])
        last = at_all[np.linalg.norm(at_all - last, axis=1).argmin()]
        strays = np.concatenate([way[: 2 * len(way) // 3], way[2 * len(way) // 3] + np.linspace(0, 1, 40)[:, None] * (last - way[2 * len(way) // 3])])
        strays, words = dict(fibre(strays), control_points=scan(strays[[0, len(way) // 3, -1]])), io.StringIO()
        with contextlib.redirect_stdout(words):
            keep(store, {"one": fibre(way), "strays": strays})
            told = until(lambda: shown("strays") and "Point 3 of the fibre" in words.getvalue())
            name, stray = ours()[0]["name"], re.search(r"Point 3 of the fibre \(([-\d, ]+)\) lies ([\d.]+) mm beside this sheet, on winding (-?\d+) by the numbers: the trace has crossed layers there, or the numbers are wrong", words.getvalue())
            vc3d.focus = dict(zip("xyz", scan(last)))
            there = until(lambda: shown(f"winding {stray[3]} focus")) if stray else False
            vc3d.focus = dict(zip("xyz", scan([168, 0, 0])))
            stays = until(lambda: "no sheet, or too little of one, at this place; the one before stays" in words.getvalue()) and shown(f"winding {stray and stray[3]} focus")
            keep(store, {"one": fibre(way)})
            vc3d.focus = dict(zip("xyz", scan(place)))
            until(lambda: shown("focus") and np.linalg.norm(ours()[0]["points"] - scan(place), axis=1).min() * UM / 1000 < 0.1)
        check(f"a point of a fibre that does not lie on its sheet is named: {stray and stray[0]}; {name}", told and stray and np.abs(np.array(stray[1].split(", "), float) - scan(last)).max() < 1 and float(stray[2]) > 0.15 and name.endswith(f", point 3 lies {stray[2]} mm beside"))
        check("a click there shows that winding, and a click where nothing is says that this surface stays", there and stays)
        some = [dict(point=k, mm=mm, winding=w, off=off, at=[1, 2, k]) for k, mm, w, off in ((1, 0.05, 7, False), (2, 0.3, None, True), (3, 0.4, 7, False), (4, 0.9, 9, True))]
        said = [tl_vc3d.left_it(q) for q in ([], some[:1], some[2:3], some[:2], some)]
        check(f"nothing is said of points on their sheet; several are counted: {said[3:]}", said[:3] == [("", "")] * 3 and said[3][0].startswith(". Point 2 of the fibre (1, 2, 2) lies 0.3 mm beside this sheet, where no sheet was detected") and said[4][0].startswith(". 2 of 4 points of the fibre do not lie on this sheet. The furthest is point 4 (1, 2, 4): 0.9 mm beside this sheet, on winding 9 by the numbers") and said[4][1] == ", 2 points lie up to 0.9 mm beside")
        number = lambda: ours()[-1]["name"] if ours() else ""
        inner = at_all[np.argmin(np.abs(np.hypot(at_all[:, 1], at_all[:, 2]) - 130) + np.abs(at_all[:, 0] - 168) + 100 * np.abs(np.arctan2(at_all[:, 1], at_all[:, 2]) + 1.6))]
        was = number()
        vc3d.focus = dict(zip("xyz", scan(way[len(way) // 2])))
        time.sleep(0.5)  # the first one is being made
        vc3d.focus = dict(zip("xyz", scan(inner)))
        check("a click that comes while the sheet of the one before is made is not lost", until(lambda: len(ours()) == 1 and number() != was, 6))
        small = tl_vc3d.Desk(tl_vc3d.Bridge(), dict(volume=VOLUME, unit=live.unit))
        steps = []
        for i in range(8):  # of 7 µm each: they add up
            vc3d.focus = dict(vc3d.focus, x=vc3d.focus["x"] + 3)
            small.state, small.um = vc3d.state_get(), UM
            steps.append(bool(small.moved()))
        check(f"small steps of the focus point add up: {steps}", sum(steps) == 2 and not steps[0])
        time.sleep(1.5)
        second, vc3d.edited = ours()[0]["id"], True
        time.sleep(0.6)
        vc3d.focus = dict(zip("xyz", scan(way[-5])))
        time.sleep(2)
        check("while a surface is edited nothing is touched", ours()[0]["id"] == second)
        vc3d.edited, vc3d.volume = False, "20990101000000"
        vc3d.focus = dict(zip("xyz", scan(way[7])))
        time.sleep(2)
        check("nor while another volume is open", ours()[0]["id"] == second)
        vc3d.volume, vc3d.project = VOLUME, "/another.vcproj"
        time.sleep(0.6)
        vc3d.focus = dict(zip("xyz", scan(way[-9])))
        time.sleep(2)
        check("nor while another project is open", ours()[0]["id"] == second)
        vc3d.project, vc3d.routes["surface"] = "/project.vcproj", "mine"
        time.sleep(0.6)
        vc3d.focus = dict(zip("xyz", scan(way[9])))
        time.sleep(2)
        check("nor while somebody looks at the list of another store", ours()[0]["id"] == second and vc3d.routes["surface"] == "mine")
        vc3d.routes["surface"] = "ours"
        time.sleep(0.6)
        keep(store, {"one": fibre(way), "two": fibre(way[: len(way) // 2])})
        check("a second fibre is saved, and its sheet comes", until(lambda: shown("two") or ours()[0]["id"] == second and len([m for m in live.marks if m]) == 2))
        marks = [m["name"] for m in live.marks if m]
        keep(store, {"two": fibre(way[: len(way) // 2])})
        check(f"a fibre that goes takes its mark along: {marks}", until(lambda: [m["name"] for m in live.marks if m] == ["two.json"]) and len(marks) == 2)

        def noted(name):
            with open(f"{folder}/notes/{name}.json", "w") as f:
                json.dump(dict(name=name, path=vc3d.place, pid=3, startedAt=time.time()), f)

        project = lambda: json.load(open(folder + "/project.vcproj"))
        vc3d.write()
        before = project()["selections"]["surface"]
        vc3d.close()
        check("VC3D is closed first: its project file lists the annotator's own surfaces again", until(lambda: before == "ours" and project()["selections"] == dict(surface="mine", fiber="mine", point_collection="mine")) and len(project()["stores"]) == 2)
        keep(store, {"two": fibre(way[: len(way) // 2]), "three": fibre(way)})
        vc3d.routes["surface"], vc3d.active, vc3d.lit, vc3d.late = "mine", "old", ["old"], 4
        vc3d.open("second")
        noted("c")
        check("it is opened again: the fibre that came in meanwhile is shown", until(lambda: shown("three") and our(tl_vc3d.NEXT)))
        check("our points are cleared only when VC3D knows them", vc3d.late < 0 and not vc3d.too_soon)

        changed = ours()[0]["id"]  # a sheet of ours that the annotator edits is his from then on
        with sqlite3.connect(vc3d.stores["ours"]["path"]) as d:
            d.execute("UPDATE objects SET version = version + 1 WHERE uuid = ?", (uuid.UUID(changed).bytes,))
        vc3d.focus = dict(zip("xyz", scan(way[len(way) // 3])))
        check("a sheet of ours that the annotator has changed stays when the next one comes", until(lambda: len(ours()) == 2 and changed in [q["id"] for q in ours()]))
        def make(kind, name):
            """The annotator makes something while our store is the one for new things"""
            one = str(uuid.uuid4())
            vc3d.kept(vc3d.stores["ours"]["path"], one, name, ["his"], kind)
            if kind == "surface":
                vc3d.stores["ours"]["surfaces"][one] = dict(id=one, name=name, tags=["his"])
            else:
                vc3d.dots["ours"][name] = [[4, 4, 4]]
            return one

        grown, _ = make("surface", "grown by the annotator meanwhile"), make("point_collection", "set by the annotator meanwhile")
        vc3d.active, path = grown, vc3d.stores["ours"]["path"]
        tl_vc3d.Session(address[0]).ask("finish", {})
        client.join(20)
        mine, his = vc3d.stores["mine"]["surfaces"], vc3d.dots["mine"]
        home = lambda: vc3d.routes == dict(surface="mine", fiber="mine", point_collection="mine") and vc3d.lit == ["old"] and json.load(open(tl_vc3d.BEFORE)) == {}
        check("at the end the annotator's own lists are back. A fibre is open, so what he has made meanwhile stays where it is", done == [True] and not client.is_alive() and home() and mine.keys() == {"old"} and his == {"of the annotator": [[1, 2, 3]]} and {q["id"] for q in ours()} == {grown, changed} and vc3d.dots["ours"].keys() == {"set by the annotator meanwhile"})
        vc3d.open_fibre, sys.argv = False, ["tl_vc3d.py", "--undo", "--bridge", vc3d.place]
        vc3d.active = "old"
        tl_vc3d.main()
        check("the fibre is closed, and --undo brings it into the annotator's store", home() and until(lambda: mine.keys() == {"old", grown, changed}) and mine[grown]["tags"] == ["his"] and mine[changed]["tags"] == [] and his.keys() == {"of the annotator", "set by the annotator meanwhile"} and not ours() and vc3d.active == "old")

        new = lambda points=True: tl_vc3d.Desk(tl_vc3d.Bridge(vc3d.place), dict(volume=VOLUME, unit=live.unit), points=points)
        vc3d.dots["ours"].clear()
        desk, vc3d.open_fibre = new(), True  # one that is killed
        desk.look()
        desk.points(tl_vc3d.NEXT, [[4, 5, 6]])
        gone = make("surface", "a sheet of ours")
        desk.note(made=[gone])
        vc3d.active, vc3d.lit = gone, ["old", gone]
        there, desk = (len(vc3d.points), len(ours()), vc3d.routes["point_collection"]), new(points=False)
        desk.look()
        left, points = ours(), dict(vc3d.points)
        desk.end()
        check("after a session that was killed the next one takes out what it has left, and nothing else", there == (1, 1, "ours") and left == [] and points == {} and home() and vc3d.active == "old" and his.keys() == {"of the annotator", "set by the annotator meanwhile"})
        os.remove(path)
        desk = new()
        desk.look()
        desk.begin()
        there, _ = os.path.exists(path), desk.end()
        check("somebody has deleted our store: there is a new one", there and home())

        # a page in a browser solves instead of a session. The browser is played here: it asks for work and answers
        with open(folder + "/index.html", "w") as f:
            f.write("the page")
        sheets, had, gone, tabs, tops = tl_live.Sheets(live), [], set(), [], {}

        def tab(address, name):
            head = {"X-TurnLinks": "live"}
            while name not in gone:
                try:
                    with urllib.request.urlopen(urllib.request.Request(f"{address}/vc3d/next?{name}", headers=head)) as r:
                        q = json.loads(r.read())
                except OSError:  # the test is over
                    return
                if not q or name in gone:
                    continue
                sent = q["sent"]
                if q["what"] == "about":
                    r = dict(unit=live.unit, volume=VOLUME, um=UM, z0=0, z1=tops.get(name, 199), scroll="a scroll", pieces=1234)
                elif q["what"] == "doubts":
                    r = live.doubts()
                elif q["what"] == "reload":
                    r = True
                elif q["what"] == "fibres":
                    had.append((name, sorted(f["filename"] for f in sent["fibres"])))
                    some = sent["fibres"] or [dict(line_points=[[0, 0, 0]] * 4, filename="")]
                    at = [(v + 0.5) * UM / live.unit - 0.5 for v in reversed(some[-1]["line_points"][3])]
                    r = dict(came=len(sent["fibres"]), went=0, changed=5, at=None, last=dict(name=some[-1]["filename"], at=at, changed=5, cuts=[]))
                    if at[0] > 999:  # it lies in another part of the scroll: the page finds no sheet under it
                        r = dict(came=0, went=0, changed=0, at=None, last=None)
                else:
                    r = None if name == "fourth" and sent["point"][0] > page.about["z1"] + 20 or name == "fourth_again" and sent["point"][0] > 999 else sheets.make(**(dict(sent, point=way[3].tolist(), wide=4) if sent["point"][0] > 999 else sent))
                urllib.request.urlopen(urllib.request.Request(address + "/vc3d/answer", json.dumps(dict(id=q["id"], answer=r)).encode(), head)).close()
                if q["what"] == "reload":
                    with urllib.request.urlopen(address + "/") as r:
                        had.append((name, r.read()))
                    return tab(address, name + "_again")

        def opened(address):
            tabs.append(address.split("/?")[0])
            threading.Thread(target=tab, args=(tabs[-1], ("first", "web")[len(tabs) - 1]), daemon=True).start()

        tl_vc3d.MORE = None  # nothing from the web here
        opens, wait, tl_vc3d.time.sleep = Asked(*(dict(volume=v and dict(id=v)) for v in (None, "other", "20230206171837", "20230206171837", "20251211183505"))), tl_vc3d.time.sleep, lambda _: None
        with contextlib.redirect_stdout(io.StringIO()) as said:
            chosen = [tl_vc3d.page_for(name, opens) for name in ("", "pherc1447", folder)]
        tl_vc3d.time.sleep = wait
        check("a volume of Scroll 1 is open that it cannot use yet: it names the one to open instead", said.getvalue().count("Open 20260411134726 instead") == 1)
        check(f"the page for the volume that is open: {chosen[0]}", chosen == [tl_vc3d.PAGES["pherc0332"][1], tl_vc3d.PAGES["pherc1447"][1], folder] and not opens.has)
        listed = {name: ("20260102150214", tl_vc3d.SLABS + name, *planes) for name, *planes in (("low", 14784, 22264), ("middle", 21888, 29368), ("upper", 28992, 36472), ("top", 35136, 43000))}
        parts = [dict(volume=dict(id="20260102150214"), focusPoi=z and dict(position=dict(x=1, y=2, z=z))) for z in (None, 20000, 29100, 36000, 5000)]
        chosen = [tl_vc3d.page_for("", Asked(parts[0])).rsplit("/", 1)[1]]
        tl_vc3d.PAGES.update(listed)  # as from the list on the web
        chosen += [tl_vc3d.page_for("", Asked(q)).rsplit("/", 1)[1] for q in parts]
        check(f"of a scroll in parts the one at the focus point: {chosen}", chosen == ["pherc0139_best", "middle", "low", "middle", "top", "low"])
        tl_vc3d.webbrowser.open, vc3d.open_fibre, vc3d.shared = opened, False, "me"  # and others work in the same store
        page = tl_vc3d.Page(folder)
        with urllib.request.urlopen(tabs[0] + "/?vc3d") as r:
            check("the page comes from its folder", r.read() == b"the page")
        for bad in ("/../run.json", "/vc3d/next", "/nothing.bin"):
            try:
                urllib.request.urlopen(tabs[0] + bad)
                check(f"{bad} is refused", False)
            except urllib.error.HTTPError as e:
                check(f"{bad} is refused: {e.code}", e.code in (403, 404))
        threading.Thread(target=tl_vc3d.follow, args=(page, vc3d.place, 6, 2), daemon=True).start()
        check("the page is asked for the sheet of a fibre", until(lambda: len(ours()) == 1 and shown("three")))
        gone.add("first")
        threading.Thread(target=tab, args=(tabs[0], "second"), daemon=True).start()
        again = until(lambda: len(had) == 2)
        check(f"it is loaded again, and gets all fibres again: {had}", again and had[0][1] == had[1][1] and had[1][0] == "second")
        time.sleep(1)
        name, (his, next_, own) = ours()[0]["name"], [f"{who}_20261229T153408369_00000{i}" for i, who in enumerate(("him", "him", "me"))]
        old = {"two": fibre(way[: len(way) // 2]), "three": fibre(way)}
        keep(store, dict(old, **{his: fibre(way)}))
        came = until(lambda: len(had) == 3)
        time.sleep(1)
        check(f"a fibre of another annotator comes in, and the view stays where it is: {had[2:]}", came and had[2][1] == [his + ".json"] and ours()[0]["name"] == name)
        keep(store, dict(old, **{own: fibre(way[len(way) // 3 :]), his: fibre(way), next_: fibre(way)}))
        came = until(lambda: shown(own))
        check(f"his own is shown, if both come in at once: {[h[1] for h in had[3:]]}", came and [h[1] for h in had[3:]] == [[next_ + ".json"], [own + ".json"]])
        keep(store, old)
        came = until(lambda: len(had) == 6)
        check(f"the page is told when fibres go, too: {[h[1] for h in had[5:]]}", came and had[5][1] == [])
        gone.add("second")
        always, tl_vc3d.AWAY = tl_vc3d.AWAY, 0.5

        def closed():
            try:
                return page.ask("news") and False
            except tl_vc3d.Gone:
                return True

        check("it is noticed when the page is closed", until(closed))
        tl_vc3d.AWAY, tl_vc3d.SHUT = always, 0.5

        def waiting(name, home=None):  # a browser that asks for work, and then does nothing more
            one = socket.create_connection(("127.0.0.1", int(tabs[0].rsplit(":", 1)[1])))
            one.sendall(f"GET /vc3d/next?{name} HTTP/1.1\r\nHost: 127.0.0.1\r\nX-TurnLinks: live\r\n{f'Referer: {tabs[0]}/?{home}' + chr(13) + chr(10) if home else ''}\r\n".encode())
            return one

        with waiting("killed"):
            waits = until(lambda: page.which == "killed" and page.shut is None)
        vc3d.focus = dict(zip("xyz", scan(way[len(way) // 2])))  # a click meanwhile
        noticed = until(closed, 6)
        time.sleep(1.5)
        before = ours()[0]["name"]
        check("a browser that is killed while it waits is noticed at once", waits and noticed)
        threading.Thread(target=tab, args=(tabs[0], "third"), daemon=True).start()
        check(f"and the click counts when it is open again: {before}", until(lambda: shown("focus")) and "focus" not in before)
        met = page.which, len(had)
        check("a tab from before, which has not heard of the new one, gets no work and does not take over", page.next("first", seconds=1) == {} and (page.which, len(had)) == met and not closed())
        with waiting("first"):
            time.sleep(0.5)
        time.sleep(1.5)
        check("and that it is closed does not count", page.shut is None and not closed() and page.which == met[0])
        with waiting("yesterday", "vc3d=0ld0ne"):
            time.sleep(0.5)
        check("nor does a tab that is left from an earlier start, perhaps with another scroll", page.which == met[0] and "yesterday" in page.old)
        check("every start has an address of its own", re.fullmatch(r"http://127\.0\.0\.1:\d+/\?vc3d=[0-9a-f]{6}", page.address))
        urllib.request.urlopen(tabs[0] + "/?vc3d=0ld0ne").close()  # somebody loads this tab again
        with waiting("yesterday_again", "vc3d=0ld0ne"):
            check("until it is loaded again: now it is the page of this start", until(lambda: page.which == "yesterday_again"))
        page.old.discard(met[0])  # and the one that the test goes on with comes back
        until(lambda: page.which == met[0])
        gone.add("third")
        until(lambda: page.asks and not page.out)
        with waiting("dies"):  # one that dies in the middle of its work
            until(lambda: page.which == "dies")
            vc3d.focus = dict(zip("xyz", scan(way[len(way) // 4])))
            took = until(lambda: page.out)
            ours()[0]["name"] = "before"
        tl_vc3d.AWAY = 1
        noticed = until(closed, 6)
        tl_vc3d.AWAY = always
        check("a browser that dies in the middle of its work is noticed, too", took and noticed and not page.next("first", seconds=0) and page.which == "dies")
        threading.Thread(target=tab, args=(tabs[0], "after"), daemon=True).start()
        check(f"and the click is not lost: {ours()[0]['name']}", until(lambda: shown("focus")))
        gone.add("after")
        lines = tl_vc3d.known()
        check(f"a line for every volume that has a page: {lines[-1]}", len(lines) == len({q[0] for q in tl_vc3d.PAGES.values()}) and any("pherc0332, pherc0332_best" in q for q in lines))
        check("the highest and the lowest plane of a part belong to it", [tl_vc3d.within(z, dict(z0=10, z1=19)) for z in (9.4, 9.5, 19.4, 19.6)] == [False, True, True, False] and tl_vc3d.within(5, {}))

        class Parts(http.server.BaseHTTPRequestHandler):  # a list of further parts, and one of them as a zip file
            def log_message(self, *_):
                pass

            def do_GET(self):
                asked_for.append(self.path)
                if self.path.strip("/") not in PARTS:
                    return self.send_error(404)
                data = PARTS[self.path.strip("/")]
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        asked_for, zipped, middle = [], io.BytesIO(), way[len(way) // 2]
        with zipfile.ZipFile(zipped, "w") as z:
            z.writestr("high/index.html", "the other part")
        more = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Parts)
        threading.Thread(target=more.serve_forever, daemon=True).start()
        where, border = f"http://127.0.0.1:{more.server_port}/", scan(middle)[2] - 9
        PARTS = {"high.zip": zipped.getvalue(), "parts.json": json.dumps({VOLUME: [["high", border - 9, 9999, where + "high.zip"]]}).encode()}
        tl_vc3d.PAGES, tl_vc3d.MORE, tl_vc3d.KEPT = {"low": (VOLUME, folder, 0, border)}, where + "parts.json", folder + "/kept"
        tops["fourth"], count = middle[0] - 1, len(had)  # what is loaded ends below this place
        vc3d.focus = dict(zip("xyz", scan(way[3])))
        threading.Thread(target=tab, args=(tabs[0], "fourth"), daemon=True).start()
        until(lambda: len(had) > count)
        time.sleep(1.5)
        ours()[0]["name"] = "before"
        vc3d.focus = dict(zip("xyz", scan(middle)))
        came = until(lambda: "focus" in ours()[0]["name"])
        check(f"a click in another part loads that one: {asked_for}, {had[count:]}", came and asked_for == ["/parts.json", "/high.zip"] and ("fourth", b"the other part") in had and had[-1][0] == "fourth_again" and had[-1][1])
        check("and it stays for the next time", tl_vc3d.at_hand(where + "high.zip") == os.path.join(folder, "kept", "high") and len(asked_for) == 2)
        check("a newer version is fetched again", tl_vc3d.at_hand(where + "high.zip#2") == os.path.join(folder, "kept", "high_2") and len(asked_for) == 3 and not [q for q in os.listdir(folder + "/kept") if q.startswith("tmp")])
        os.makedirs(folder + "/scroll #1")
        with open(folder + "/scroll #1/own.zip", "wb") as f:
            f.write(zipped.getvalue())
        check("and one on this computer, whatever its folder is called", os.path.exists(tl_vc3d.at_hand(folder + "/scroll #1/own.zip") + "/index.html"))
        PARTS["bad.zip"] = b"this is no zip file"
        for bad in (where + "bad.zip", where + "none.zip", folder + "/none.zip"):
            try:
                tl_vc3d.at_hand(bad)
                check(f"{bad} is refused", False)
            except tl_vc3d.Trouble as e:
                check(f"{bad} is refused: {str(e)[:60]}", True)
        asked_for[2:] = []
        chosen = [tl_vc3d.part_at(VOLUME, z)[0] for z in (None, 5, border - 1, border + 99, -50, 99999)]
        check(f"the part with the most room around a place: {chosen}", chosen == ["high", "low", "high", "high", "low", "high"])
        line, about = [[5, 5, z] for z in range(90, 111)], dict(z0=0, z1=99, um=1.0, unit=1.0, volume="a")  # it reaches into the page, but only by VC3D's guess
        cases = [dict(line_points=line), dict(line_points=line, control_points=[dict(position=line[k]) for k in (12, 15, 18)])]
        cases += [dict(cases[1], coordinates=dict(volume_uuid=v)) for v in "ab"] + [dict(cases[1], coordinates=dict(scale_factor=2)), {}]
        far = [tl_vc3d.elsewhere(q, about) for q in cases]
        check(f"a fibre lies elsewhere by the points that somebody has set: {far}", far == [None, [105, 5, 5], [105, 5, 5], None, None, None])
        # and a fibre that is traced in a third part, of which the page has nothing to say
        PARTS["third.zip"], tl_vc3d.PAGES["third"], count = zipped.getvalue(), (VOLUME, where + "third.zip", scan([5000, 0, 0])[2], scan([6000, 0, 0])[2]), len(had)
        there, far = own[:-1] + "9", [[x, y, scan([5500, 0, 0])[2] + i] for i, (x, y, _) in enumerate(scan(way))]
        keep(store, dict(old, **{there: dict(fibre(way), line_points=far, control_points=[far[i] for i in (0, len(far) // 2, len(far) - 1)])}))
        came = until(lambda: shown(there))
        check(f"a fibre in another part loads that one, and its sheet is shown: {asked_for[2:]}", came and asked_for[2:] == ["/third.zip"] and had[-1][0] == "fourth_again_again" and there + ".json" in had[-1][1])
        gone.update(("fourth_again", "fourth_again_again"))
        more.shutdown()
        more.server_close()

        class Site(http.server.BaseHTTPRequestHandler):  # a site that can go on in the middle of a file, and that breaks off at /half.bin
            def log_message(self, *_):
                pass

            def do_GET(self):
                begin, name = int(self.headers.get("Range", "bytes=0-")[6:-1]), self.path.rsplit("/", 1)[1]
                asked.append(name)
                code = 404 if name not in ("index.html", "all.bin", "half.bin", "late.bin") else 429 if name == "late.bin" and asked.count(name) < 3 else 304 if self.headers.get("If-None-Match") == "one" else 206 if begin else 200
                self.send_response(code)
                more = {"Content-Length": len(DATA) - begin, "ETag": "one"} if code < 300 else {}
                for k, v in dict(more, **({"Content-Range": f"bytes {begin}-{len(DATA) - 1}/{len(DATA)}"} if begin else {})).items():
                    self.send_header(k, str(v))
                self.end_headers()
                if code < 300:
                    self.wfile.write(DATA[begin : begin + 100000 if name == "half.bin" else None])

        def get(name, **head):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"{tabs[1]}/{name}", headers=head)) as r:
                    return r.status, r.read(), r.headers
            except urllib.error.HTTPError as e:
                return e.code, e.read(), e.headers
            except http.client.IncompleteRead as e:
                return "broken off", e.partial, {}

        DATA, asked, tl_vc3d.PATIENCE = os.urandom(300000), [], (0.05, 0.05, 0.05)
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        tl_vc3d.Page(f"http://127.0.0.1:{site.server_port}/site/")
        whole, rest, same, half, none = get(""), get("all.bin", Range="bytes=200000-"), get("all.bin", **{"If-None-Match": "one"}), get("half.bin"), get("nothing.bin")
        check("files from the web are passed on", whole[:2] == (200, DATA) and whole[2]["ETag"] == "one" and whole[2]["Content-Type"].startswith("text/html"))
        check(f"the rest of one, too: {rest[0]}, {rest[2]['Content-Range']}", rest[0] == 206 and rest[1] == DATA[200000:] and rest[2]["Content-Range"] == "bytes 200000-299999/300000")
        check(f"one that the browser has: {same[0]}", same[0] == 304)
        check(f"one that breaks off, breaks off here, too: {half[0]}, {len(half[1])} bytes", half[0] == "broken off" and half[1] == DATA[:100000])
        check(f"one that is not there: {none[0]}", none[0] == 404)
        late = get("late.bin")
        check(f"one that comes when it is asked for a third time (429 before): {late[0]}", late[:2] == (200, DATA) and asked.count("late.bin") == 3)
        site.shutdown()
        site.server_close()
        off, page = get("all.bin"), get("")
        check(f"no web: {off[0]}, {page[1][:40]}", off[0] == page[0] == 502 and page[1].startswith(b"The page does not come from"))
        gone.add("web")
        live.close()
    print("vc3d:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
