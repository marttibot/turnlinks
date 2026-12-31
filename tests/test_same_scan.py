#!/usr/bin/env python3
"""tl_vc3d.py --page when VC3D has another volume of the same scroll open, or counts in the voxels of another one: the copy that loads faster, a new
reconstruction, a finer scan. The page has to be found, its sheets have to come to the right place there, and clicks and fibres to that of the page.
Up to 583a11a VC3D counts in the voxels of the volume that is shown, after that in those of the finest one of the project"""

import array
import base64
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import tl_vc3d

OURS, AGAIN, FAST, OTHER = "20250101000000", "20261223000000", "20250101000000-2.4um-masked-fast-q1.zarr-4578df97", "20240101000000"
FINE, LOOSE = "20260401000000", "20260402000000"  # two finer scans: one with a registration, and one without
BENT = "20260501000000"  # and one in which the upper part of the scroll, from plane 5405 of ours on, has turned a little
LEANS = [0.9998, 0.0003, 0, 1.5, -0.0002, 1.0001, 0, -0.7, 0, 0.0008, 1.003, -2.0]
TURNED = [2.1, 0.02, 0, 500, 0.02, -2.1, 0.01, 90000, 0.0002, -0.01, -2.1, 40000]  # upside down, and its voxels are smaller by 2.1
PART = [2.1, 0.02, 0.003, 490, 0.02, -2.1, 0.02, 89950, -0.004, -0.012, -2.1, 40020]  # the upper part of the scroll in BENT
BOTH = [*TURNED, 0, 0, 1, 5405, *PART]
LEAD = {OURS: None, FAST: None, AGAIN: LEANS, FINE: TURNED, LOOSE: None, BENT: BOTH}


def tiff(values):  # as web/surface.js writes it
    return base64.b64encode(b"II*\0" + struct.pack("<I", 8 + 4 * len(values)) + array.array("f", values).tobytes() + b"\0" * 6).decode()


class Bridge:
    """As much of VC3D as a surface needs to come in. base: in whose voxels it counts, if it says so"""

    def __init__(self, volume, base=None):
        self.volume, self.base, self.came, self.points, self.looked, self.focus = volume, base, [], None, None, dict(x=100, y=200, z=5000)

    def ask(self, method, **what):
        if method == "state.get":
            return dict(volume=dict(id=self.volume, voxelSize=2.4), umbilicus=self.base and dict(volume=self.base), focusPoi=dict(position=self.focus), project=dict(path="/p.vcproj"), stores=[], routes=dict(surface="s", fiber="s", point_collection="s"))
        if method == "objects.import":
            with open(what["path"] + "/meta.json") as f:
                self.came.append(json.load(f))
            got = []
            for k in "xyz":
                with open(what["path"] + f"/{k}.tif", "rb") as f:
                    got.append(array.array("f", f.read()[8:-6]).tolist())
            self.points = list(zip(*got))
            return dict(jobId="1")
        if method == "segments.list":
            return dict(loading=False, segments=[dict(id=q["uuid"], tags=[]) for q in self.came])
        if method == "viewer.center_on_point":
            self.looked = what["point"]
        return {}

    def wait(self, job):
        return dict(uuids=[self.came[-1]["uuid"]], problems=[])


class Page:
    def __init__(self, **about):
        self.about, self.had = dict(dict(volume=OURS, unit=2.4, um=2.4), **about), []

    def ask(self, what, sent):
        self.had += sent["fibres"]


def near(a, b, far=0.02):
    return len(a) == len(b) and max(abs(v - w) for v, w in zip(a, b)) < far


def main():
    lead = {k: m and " ".join(map(str, m)) for k, m in LEAD.items()}
    tl_vc3d.OTHERS = {AGAIN: (OURS, lead[AGAIN]), FINE: (OURS, lead[FINE]), BENT: (OURS, " ".join(map(str, [*TURNED, 5405, *PART])))}
    tl_vc3d.PAGES, tl_vc3d.BEFORE, tl_vc3d.MORE = {"low": (OURS, "low", 0, 5005), "high": (OURS, "high", 4980, 9999)}, os.devnull, None
    assert [tl_vc3d.scan_of(v)[0] for v in (OURS, AGAIN, FAST, FINE, LOOSE, OTHER, None)] == [OURS, OURS, OURS, OURS, LOOSE, OTHER, ""]
    assert tl_vc3d.scan_of(BENT) == (OURS, BOTH)
    assert near(tl_vc3d.through(tl_vc3d.inverse(TURNED), tl_vc3d.through(TURNED, [1234, 5678, 9012])), [1234, 5678, 9012], 1e-6)
    for z, m in ((5400, TURNED), (5410, PART)):  # each side has its own matrix, there and back
        place = tl_vc3d.through(BOTH, [1234, 5678, z])
        assert near(place, tl_vc3d.through(m, [1234, 5678, z]), 1e-9) and near(tl_vc3d.through(tl_vc3d.inverse(BOTH), place), [1234, 5678, z], 1e-6)
        assert near(tl_vc3d.through(tl_vc3d.inverse(tl_vc3d.inverse(BOTH)), [1234, 5678, z]), place, 1e-6)
    assert [tl_vc3d.part_at(v, 9000)[0] for v in (OURS, AGAIN, FAST, FINE, OTHER)] == ["high", "high", "high", "high", None]

    # what VC3D shows, in whose voxels it counts (None: an old one that does not say so), and the matrix that leads there from ours
    cases = [(OURS, None, None), (OURS, OURS, None), (AGAIN, AGAIN, LEANS), (FAST, FAST, None), (FINE, FINE, TURNED), (OURS, FINE, TURNED), (AGAIN, FINE, TURNED), (AGAIN, OURS, None), (OURS, LOOSE, None), (AGAIN, LOOSE, LEANS),
             (BENT, BENT, BOTH)]
    for shown, base, m in cases:
        place = tl_vc3d.through(m, [1500, 2500, 5400])
        bridge, state = Bridge(shown, base), (shown, base)
        bridge.focus = dict(zip("xyz", place))
        assert tl_vc3d.page_for("", bridge) == "high", state
        bridge.focus = dict(zip("xyz", tl_vc3d.through(m, [1500, 2500, 4900])))
        assert tl_vc3d.page_for("", bridge) == "low", state
        desk = tl_vc3d.Desk(bridge, dict(volume=OURS, unit=4.8, um=2.4, again=True))
        desk.note = lambda **new: {}
        assert desk.look() == "", state
        hint = desk.unplaced()
        assert bool(hint) == (shown == AGAIN and base in (OURS, FINE)), (state, hint)
        if hint:  # the matrix for VC3D leads from the volume that is shown to the one in whose voxels it counts
            to = [float(v) for v in hint.split("matrix ")[1].replace("/", " ").split()]
            assert near(tl_vc3d.through(to, tl_vc3d.through(LEANS, [1500, 2500, 5400])), place), (state, hint)
        desk.store, desk.was = "s", dict(lit=[])
        desk.sweep = lambda **but: None
        desk.moved()
        bridge.focus = dict(zip("xyz", place))
        desk.look()
        at = desk.moved()
        assert near([(v + 0.5) * 2 - 0.5 for v in reversed(at)], [1500, 2500, 5400]) and near(desk.scan(at), place) and near(desk.scan(at, open_=False), [1500, 2500, 5400]), (state, at)
        points = [[1500, 2500, 5400], [-1, -1, -1], [1520, 2500, 5410]]
        meta = dict(uuid="old", scale=[0.05, 0.05], voxel_size_um=2.4, area_vx2=100.0, coordinates=dict(volume_uuid=OURS, scale_factor=1), bbox=[[1500, 2500, 5400], [1520, 2500, 5410]])
        desk.show("winding 1", dict({f"{k}.tif": tiff([p[i] for p in points]) for i, k in enumerate("xyz")}, **{"meta.json": base64.b64encode(json.dumps(meta).encode()).decode()}), at)
        came, want = bridge.came[-1], [tl_vc3d.through(m, p) if p[2] > 0 else p for p in points]
        assert came["coordinates"] == dict(volume_uuid=base or shown, scale_factor=1), (state, came)
        assert all(near(p, q) for p, q in zip(bridge.points, want)) and near([bridge.looked[k] for k in "xyz"], place), (state, bridge.points, want)
        assert near(came["bbox"][0], [min(v) for v in zip(want[0], want[2])]) and near(came["bbox"][1], [max(v) for v in zip(want[0], want[2])]), (state, came)
        size = abs(np.linalg.det(np.reshape(m[:12], (3, 4))[:, :3])) ** (1 / 3) if m else 1  # of a voxel of ours, in voxels there
        assert near(came["scale"], [0.05 / size] * 2, 1e-4) and abs(came["voxel_size_um"] * size - 2.4) < 1e-3 and abs(came["area_vx2"] - 100 * size**2) < 0.5, (state, came)

        # fibres, traced in several volumes. Those that VC3D binds to a volume without a registration belong to the one that is shown
        some = [dict(uuid=v, voxel_size_um=1.2, coordinates=dict(volume_uuid=v, scale_factor=2), line_points=[[2 * c for c in tl_vc3d.through(LEAD.get(v), [10, 20, 2000])]], control_points=[dict(position=[2 * c for c in tl_vc3d.through(LEAD.get(v), [10, 20, 2000])])]) for v in (OURS, AGAIN, FAST, FINE, LOOSE, OTHER, BENT)]
        for q, other in zip(some, (FINE, OURS, OTHER, AGAIN, OURS, OURS, AGAIN)):  # each is linked to another one, that may have been traced elsewhere
            q["branches"] = [dict(target_uuid=other, branch_file=other + ".json", control_point_position=list(q["line_points"][0]), branch_control_point_position=[2 * c for c in tl_vc3d.through(LEAD.get(other), [10, 20, 2000])])]
        if base == LOOSE:
            for q in (some[4]["line_points"][0], some[4]["control_points"][0]["position"], some[4]["branches"][0]["control_point_position"]):
                q[:] = [2 * c for c in tl_vc3d.through(m, [10, 20, 2000])]
        store = type("Store", (), dict(stamp=staticmethod(lambda store: 1), plain=staticmethod(lambda f, digits: json.loads(json.dumps(f))), fibres=staticmethod(lambda store: some)))
        for again in (True, False):  # a live session reads the fibres itself, and takes only those of its own volume
            page, hand = Page(again=again), tl_vc3d.Hand.__new__(tl_vc3d.Hand)
            hand.tool, hand.live, hand.store, hand.me, hand.stamp, hand.known, hand.frame = store, page, "", None, None, {}, (desk.open, desk.matrix)
            hand.over()
            ours = [q["uuid"] for q in page.had if q["coordinates"]["volume_uuid"] == OURS]
            assert ours == ([OURS, AGAIN, FAST, FINE] + [LOOSE] * (base == LOOSE) + [BENT] if again else [OURS]), (state, again, ours)
            for q in page.had if again else ():
                if q["uuid"] in ours:
                    per = q["coordinates"]["scale_factor"]
                    assert near([v / per for v in q["line_points"][0]], [10, 20, 2000]) and near([v / per for v in q["control_points"][0]["position"]], [10, 20, 2000]) and (per == 2 or "voxel_size_um" not in q), (state, q)
                    link = q["branches"][0]
                    its = next(w["coordinates"]["scale_factor"] for w in page.had if w["uuid"] == link["target_uuid"])
                    assert near([v / per for v in link["control_point_position"]], [10, 20, 2000]) and near([v / its for v in link["branch_control_point_position"]], [10, 20, 2000] if link["target_uuid"] in ours else tl_vc3d.through(LEAD.get(link["target_uuid"]), [10, 20, 2000])), (state, link)
    for shown, base in ((OTHER, None), (OTHER, OTHER), (LOOSE, LOOSE)):  # another scroll, and a scan of this one that nothing links to ours
        desk = tl_vc3d.Desk(Bridge(shown, base), dict(volume=OURS, unit=2.4, um=2.4, again=True))
        assert "please choose it" in desk.look()
    # a live session: its surfaces stay in the voxels of its own volume, and VC3D leads them over by itself. Only the places have to be led
    for shown, base, ok, bound, m in ((OURS, None, True, OURS, None), (AGAIN, None, False, None, None), (AGAIN, AGAIN, False, None, None), (OURS, FINE, True, OURS, TURNED), (AGAIN, FINE, True, OURS, TURNED), (OURS, LOOSE, True, LOOSE, None), (OTHER, OTHER, False, None, None)):
        desk = tl_vc3d.Desk(Bridge(shown, base), dict(volume=OURS, unit=2.4))
        desk.note = lambda **new: {}
        assert (desk.look() == "") == ok and desk.matrix == m and (not ok or desk.open == bound), (shown, base, desk.open, desk.matrix)
    desk = tl_vc3d.Desk(Bridge(OTHER, OTHER), dict(unit=2.4))  # one that does not know its volume
    desk.note = lambda **new: {}
    assert desk.look() == "" and desk.open == OTHER and desk.matrix is None
    print("same scan: ok")


if __name__ == "__main__":
    main()
