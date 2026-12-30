#!/usr/bin/env python3
"""tl_vc3d.py --page when VC3D has another volume of the same scan open: the copy that loads faster, or a reconstruction made later, in which the
planes lie elsewhere. The page has to be found, its sheets have to come to the right place in the volume that is open, and the fibres to that of the page"""

import array
import base64
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import tl_vc3d

STRETCH, START = 1.003, -2.0
OURS, AGAIN, FAST, OTHER = "20250101000000", "20261223000000", "20250101000000-2.4um-masked-fast-q1.zarr-4578df97", "20240101000000"


class Bridge:
    """As much of VC3D as a surface needs to come in"""

    def __init__(self, volume):
        self.volume, self.came, self.z, self.looked, self.focus = volume, [], None, None, dict(x=100, y=200, z=5000)

    def ask(self, method, **what):
        if method == "state.get":
            return dict(volume=dict(id=self.volume, voxelSize=2.4), focusPoi=dict(position=self.focus), project=dict(path="/p.vcproj"), stores=[], routes=dict(surface="s", fiber="s", point_collection="s"))
        if method == "objects.import":
            with open(what["path"] + "/meta.json") as f:
                self.came.append(json.load(f))
            with open(what["path"] + "/z.tif", "rb") as f:
                self.z = array.array("f", f.read()[8:-6]).tolist()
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
        self.about, self.had = dict(dict(volume=OURS, unit=2.4), **about), []

    def ask(self, what, sent):
        self.had += sent["fibres"]


class Store:
    """In place of tl_store.py: two fibres, traced in two volumes"""

    stamp, plain = staticmethod(lambda store: 1), staticmethod(lambda f, digits: dict(f))
    fibres = staticmethod(lambda store: [dict(uuid=v[:14] + str(i), coordinates=dict(volume_uuid=v, scale_factor=2), line_points=[[10, 20, 2000.0]], control_points=[dict(position=[10, 20, 2000.0])])
                                         for i, v in enumerate((AGAIN, FAST, OURS, OTHER))])


def main():
    tl_vc3d.AGAIN, tl_vc3d.PAGES, tl_vc3d.BEFORE, tl_vc3d.MORE = {AGAIN: (OURS, STRETCH, START)}, {"low": (OURS, "low", 0, 5005), "high": (OURS, "high", 4980, 9999)}, os.devnull, None
    assert [tl_vc3d.scan_of(v)[0] for v in (OURS, AGAIN, FAST, OTHER, None)] == [OURS, OURS, OURS, OTHER, ""]
    assert [tl_vc3d.part_at(v, 9000)[0] for v in (OURS, AGAIN, FAST, OTHER)] == ["high", "high", "high", None]
    # plane 5000 of the new volume is plane 4987 of ours, and there the lower part goes further
    assert [tl_vc3d.page_for("", Bridge(v)) for v in (OURS, AGAIN)] == ["high", "low"]
    for volume in (OURS, AGAIN, FAST, OTHER):
        bridge = Bridge(volume)
        for again in (True, False):  # a live session reads the fibres itself, and takes only those of its own volume
            desk = tl_vc3d.Desk(bridge, dict(volume=OURS, unit=2.4, again=again))
            desk.note = lambda **new: {}
            trouble = desk.look()
            assert (trouble == "") == (volume == OURS or again and volume != OTHER), (volume, again, trouble)
        desk = tl_vc3d.Desk(bridge, dict(volume=OURS, unit=2.4, again=True))
        desk.note = lambda **new: {}
        if desk.look():
            continue
        desk.store, desk.was = "s", dict(lit=[])
        desk.sweep = lambda **but: None
        desk.moved()
        bridge.focus = dict(x=100, y=200, z=5010)
        desk.look()
        a, b = (STRETCH, START) if volume == AGAIN else (1, 0)
        z, y, x = desk.moved()
        assert (y, x) == (200, 100) and abs(z - (5010 - b) / a) < 1e-6 and max(abs(v - w) for v, w in zip(desk.scan([z, y, x]), (100, 200, 5010))) < 0.01, (volume, z, y, x)
        meta, values = dict(uuid="old", coordinates=dict(volume_uuid=OURS, scale_factor=1), bbox=[[1, 2, 3000], [4, 5, 4000]]), array.array("f", [3000, -1, 4000])
        tiff = b"II*\0" + struct.pack("<I", 8 + 12) + values.tobytes() + b"\0" * 6  # as web/surface.js writes it
        desk.show("winding 1", {"meta.json": base64.b64encode(json.dumps(meta).encode()).decode(), "z.tif": base64.b64encode(tiff).decode()}, [3000, 1, 1])
        assert bridge.came[-1]["coordinates"] == dict(volume_uuid=volume, scale_factor=1), bridge.came
        want = [3000 * a + b, -1, 4000 * a + b]
        assert max(abs(v - w) for v, w in zip(bridge.z, want)) < 0.01 and abs(bridge.came[-1]["bbox"][1][2] - want[2]) < 0.01 and abs(bridge.looked["z"] - want[0]) < 0.01, (bridge.z, bridge.came, bridge.looked)
    for again, want in ((True, [OURS, OURS, OURS, OTHER]), (False, [AGAIN, FAST, OURS, OTHER])):
        page = Page(again=again)
        hand = tl_vc3d.Hand.__new__(tl_vc3d.Hand)
        hand.tool, hand.live, hand.store, hand.me, hand.stamp, hand.known = Store, page, "", None, None, {}
        hand.over()
        assert [q["coordinates"]["volume_uuid"] for q in page.had] == want, page.had
        z = [2000.0 if not again or k else (2000 - 2 * START) / STRETCH for k in range(4)]  # two units of these fibres make a voxel
        assert all(abs(q["line_points"][0][2] - v) < 0.01 and abs(q["control_points"][0]["position"][2] - v) < 0.01 and q["line_points"][0][:2] == [10, 20] for q, v in zip(page.had, z)), page.had
    print("same scan: ok")


if __name__ == "__main__":
    main()
