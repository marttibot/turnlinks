#!/usr/bin/env python3
"""tl_vc3d.py --page when VC3D has another volume of the same scan open: the copy that loads faster, or a reconstruction made later. The page has to
be found, its sheets have to belong to the volume that is open, and the fibres to the one of the page"""

import base64
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import tl_vc3d

OURS, AGAIN, FAST, OTHER = "20250101000000", "20261223000000", "20250101000000-2.4um-masked-fast-q1.zarr-4578df97", "20240101000000"


class Bridge:
    """As much of VC3D as a surface needs to come in"""

    def __init__(self, volume):
        self.volume, self.came = volume, []

    def ask(self, method, **what):
        if method == "state.get":
            return dict(volume=dict(id=self.volume, voxelSize=2.4), project=dict(path="/p.vcproj"), stores=[], routes=dict(surface="s", fiber="s", point_collection="s"))
        if method == "objects.import":
            with open(what["path"] + "/meta.json") as f:
                self.came.append(json.load(f))
            return dict(jobId="1")
        if method == "segments.list":
            return dict(loading=False, segments=[dict(id=q["uuid"], tags=[]) for q in self.came])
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
    fibres = staticmethod(lambda store: [dict(uuid=v[:14] + str(i), coordinates=dict(volume_uuid=v, scale_factor=1)) for i, v in enumerate((AGAIN, FAST, OURS, OTHER))])


def main():
    tl_vc3d.AGAIN, tl_vc3d.PAGES, tl_vc3d.BEFORE = {AGAIN: OURS}, {"one": (OURS, "where")}, os.devnull
    assert [tl_vc3d.scan_of(v) for v in (OURS, AGAIN, FAST, OTHER, None)] == [OURS, OURS, OURS, OTHER, ""]
    assert [tl_vc3d.part_at(v)[0] for v in (OURS, AGAIN, FAST, OTHER)] == ["one", "one", "one", None]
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
        meta = dict(uuid="old", coordinates=dict(volume_uuid=OURS, scale_factor=1))
        desk.show("winding 1", {"meta.json": base64.b64encode(json.dumps(meta).encode()).decode()}, [1, 1, 1])
        assert bridge.came[-1]["coordinates"] == dict(volume_uuid=volume, scale_factor=1), bridge.came
    for again, want in ((True, [OURS, OURS, OURS, OTHER]), (False, [AGAIN, FAST, OURS, OTHER])):
        page = Page(again=again)
        hand = tl_vc3d.Hand.__new__(tl_vc3d.Hand)
        hand.tool, hand.live, hand.store, hand.me, hand.stamp, hand.known = Store, page, "", None, None, {}
        hand.over()
        assert [q["coordinates"]["volume_uuid"] for q in page.had] == want, page.had
    print("same scan: ok")


if __name__ == "__main__":
    main()
