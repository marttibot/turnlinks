#!/usr/bin/env python3
"""tl_vc3d.py: a fibre that is saved in VC3D, or a focus point that is moved there, brings the sheet into VC3D.  Part of TurnLinks, MIT licence.

VC3D is a stand-in here: it answers the calls that we make as apps/VC3D/agent_bridge/SPEC.md of the team's villa describes them, and
is as strict: a surface is listed only a moment after its import, no identity comes twice into a store, and only the surfaces of
the store that is chosen for them are listed."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE) + "/src"]
import test_join as T
import tl_live
import tl_segment
import tl_vc3d
from test_live import Picture, keep

VOLUME, UM = "20250101000000", 2.4


class Stand:
    """A VC3D that is running, with a project and a volume open"""

    def __init__(self, folder, fibres):
        self.folder, self.asked, self.jobs, self.edited = folder, [], {}, False
        self.stores = {"mine": dict(path=fibres, surfaces={"old": dict(id="old", name="of the annotator", tags=[])}, seen=set())}
        self.routes, self.active, self.volume = dict(surface="mine", fiber="mine", point_collection="mine"), "old", VOLUME
        self.points = {"of the annotator": [[1, 2, 3]]}
        self.focus = dict(x=1.0, y=1.0, z=1.0)
        self.place = folder + "/bridge"
        self.door = socket.socket(socket.AF_UNIX)
        self.door.bind(self.place)
        self.door.listen(4)
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            line, _ = self.door.accept()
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
            line.sendall(text[:50])  # an answer may come in pieces
            time.sleep(0.001)
            line.sendall(text[50:])

    def listed(self):
        return self.stores[self.routes["surface"]]["surfaces"] if self.routes["surface"] else {}

    def ping(self):
        return dict(pong=True, pid=1, version="stand-in", protocolVersion=2)

    def state_get(self):
        stores = [dict(id=k, path=s["path"], hosted=False, writable=True, available=True) for k, s in self.stores.items()]
        return dict(project=dict(path=self.folder + "/project.vcproj"), stores=stores, routes=dict(self.routes), volume=dict(id=self.volume, voxelSize=UM), segmentationEditingEnabled=self.edited,
                    activeSurface=self.active and dict(id=self.active), focusPoi=dict(position=dict(self.focus)))

    def stores_create(self, path):
        if os.path.exists(path):
            raise ValueError("A file already exists at that path")
        open(path, "w").close()
        return self.stores_attach(path)

    def stores_attach(self, path):
        self.stores["ours"] = dict(path=path, surfaces={}, seen=set())
        return dict(storeId="ours", readOnly=False, path=path)

    def stores_route(self, kind, storeId):
        self.routes[kind] = storeId
        self.active = None if kind == "surface" else self.active
        return dict(routes=self.routes)

    def objects_import(self, kind, path, store, tags):
        with open(path + "/meta.json") as f:
            meta = json.load(f)
        shape = {tifffile.imread(f"{path}/{c}.tif").shape for c in "xyz"}
        if kind != "surface" or meta["format"] != "tifxyz" or len(shape) != 1:
            raise ValueError("not a surface")
        s, new = self.stores[store], meta["uuid"]
        report = dict(uuids=[], existing=[new], problems=[]) if new in s["seen"] else dict(uuids=[new], existing=[], problems=[])
        s["seen"].add(new)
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
        return {}

    def points_clear_collection(self, collection):
        del self.points[collection]
        return {}

    def points_commit(self, collection, points):
        self.points.setdefault(collection, []).extend([p["x"], p["y"], p["z"]] for p in points)
        return {}

    def points_set_collection_color(self, collection, color):
        assert collection in self.points and len(color) == 3
        return {}

    def viewer_set_render_settings(self, highlightedSurfaceIds):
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

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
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
        check("the VC3D that is still there is found by its note, and says where it keeps its fibres", bridge.about["version"] == "stand-in" and tl_vc3d.fibres_from(bridge) == store)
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
        check(f"it is the sheet with the fibre: {s['name']}, {len(s['points'])} vertices, {step:.2f} mm apart, the fibre {np.median(far):.2f} mm from the next one", np.median(far) < 0.8 * step and s["tags"] == ["turnlinks"])
        check("it lies in a store of ours, and the annotator's has what it had", vc3d.routes["surface"] == "ours" and vc3d.stores["mine"]["surfaces"].keys() == {"old"} and not any(q.get("store") == "mine" for _, q in vc3d.asked))
        until(lambda: tl_vc3d.DOTS[0] in vc3d.points and tl_vc3d.NEXT[0] in vc3d.points)
        places = np.array([scan(q[:3]) for q in live.doubts()[:3]])
        check(f"the {len(places)} most doubtful places are in the list of points", len(places) and np.abs(np.array(vc3d.points[tl_vc3d.NEXT[0]]) - places).max() < 0.02)
        dots, at, line = np.array(vc3d.points[tl_vc3d.DOTS[0]]), np.array(fibre(way)["control_points"]), np.array(scan(way))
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
        second, vc3d.edited = ours()[0]["id"], True
        time.sleep(0.6)
        vc3d.focus = dict(zip("xyz", scan(way[-5])))
        time.sleep(2)
        check("while a surface is edited nothing is touched", ours()[0]["id"] == second)
        vc3d.edited, vc3d.volume = False, "20990101000000"
        vc3d.focus = dict(zip("xyz", scan(way[7])))
        time.sleep(2)
        check("nor while another volume is open", ours()[0]["id"] == second)
        vc3d.volume = VOLUME
        time.sleep(0.6)
        keep(store, {"one": fibre(way), "two": fibre(way[: len(way) // 2])})
        check("a second fibre is saved, and its sheet comes", until(lambda: shown("two") or ours()[0]["id"] == second and len([m for m in live.marks if m]) == 2))
        marks = [m["name"] for m in live.marks if m]
        keep(store, {"two": fibre(way[: len(way) // 2])})
        check(f"a fibre that goes takes its mark along: {marks}", until(lambda: [m["name"] for m in live.marks if m] == ["two.json"]) and len(marks) == 2)

        tl_vc3d.Session(address[0]).ask("finish", {})
        client.join(20)
        check("at the end the annotator's own list and surface are back", done == [True] and not client.is_alive() and vc3d.routes["surface"] == "mine" and vc3d.active == "old" and json.load(open(tl_vc3d.BEFORE)) == {} and vc3d.points == {"of the annotator": [[1, 2, 3]]})
        vc3d.routes["surface"], vc3d.active = "ours", None  # as after a session that was killed
        tl_vc3d.Desk.keep({folder + "/project.vcproj": "mine"})
        vc3d.stores["ours"]["surfaces"]["else"] = dict(id="else", name="somebody has grown it here", tags=[])
        desk = tl_vc3d.Desk(tl_vc3d.Bridge(vc3d.place), dict(volume=VOLUME, unit=live.unit))
        desk.look()
        desk.begin()
        left = [q["id"] for q in ours()]
        desk.end()
        check("after a session that was killed the old list comes back as well, and what others have put into our store stays", vc3d.routes["surface"] == "mine" and left == ["else"])
        live.close()
    print("vc3d:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
