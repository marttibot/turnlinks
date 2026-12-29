"""Does the program name the links between two traced fibres that cannot be right? One flat sheet, one fibre round the scroll on its
front, one along the scroll on its back, or on the back of the sheet before."""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import tl_links


class Sheets:
    """What a run knows of the place: which way is out (along y). One voxel is 10 um"""

    unit, about = 10.0, {"ct": "scans/20260101000000-10.0um-test.zarr"}

    def __init__(self, there=True):
        self.there = there

    def beside(self, place):
        return "c0", np.zeros(int(self.there), int), np.zeros(int(self.there))

    def chunk(self, c):
        return {"normal": np.array([[0.0, 1.0, 0.0]])}


def fibre(points, name):
    return {"type": "vc3d_fiber", "filename": name, "line_points": np.asarray(points, float)[:, ::-1].tolist()}


t = np.arange(-100.0, 101.0)
ROUND = fibre(np.stack([np.full(201, 50.0), np.full(201, 100.0), t], 1), "round.json")


def said(y, more, live=None, slip=0.0):
    """A fibre along the scroll at this depth, linked with the other one. slip: so far along it the link lies beside the place"""
    along = fibre(np.stack([50 + t, np.full(201, y), np.zeros(201)], 1), "along.json")
    return tl_links.odd(live or Sheets(), along, ROUND, ("along.json", (50 + slip, y, 0), "round.json", (50, 100, 0), more))


assert said(108, 0) is None  # one winding: outside of the other one, on the back of the same sheet
assert said(92, 1) is None  # neighbours: inside, on the back of the sheet before
r = said(92, 0)
assert r and r["um"] == -80 and "inside" in r["text"] and np.allclose(r["place"], [50, 96, 0]), r
r = said(108, 1)
assert r and r["um"] == 80 and "outside" in r["text"], r
assert said(98.5, 0) is None  # too close to tell
r = said(150, 0)
assert r and "no closer than 0.5 mm" in r["text"], r
assert said(108, 0, slip=30) is None and said(92, 0, slip=30)["um"] == -80  # asked where the two come closest, not where the link lies
assert said(92, 0, Sheets(False)) is None  # nobody knows which way is out
other = fibre(np.stack([np.full(201, 90.0), np.full(201, 100.0), t], 1), "other.json")  # two fibres round the scroll, on one sheet
assert tl_links.odd(Sheets(), other, ROUND, ("other.json", (90, 100, 0), "round.json", (50, 100, 0), 0)) is None
print("odd links between fibres are named: ok")
