#!/usr/bin/env python3
"""Links between two traced fibres that somebody should look at again.  Part of TurnLinks, MIT licence.

    python3 tl_links.py RUN FIBRES [--out FILE.json]        (turnlinks.py live RUN --links FIBRES FILE.json)

In VC3D people link two fibres where they meet, and say whether both lie on one winding or on two neighbouring ones. A fibre along the
scroll lies on the back of its sheet, one round the scroll on the front. So on one winding the fibre along the scroll runs outside of
the other one, and on neighbouring windings inside, on the back of the sheet before. This does not depend on any winding number, only
on which way is out, and that is what the pieces of sheet of a run know. And two fibres that cross should come close to each other.

FIBRES as for "turnlinks.py marks": the object store of VC3D, or its export. FILE.json: the odd ones as points for VC3D. A live
session that watches the store names such a link as soon as it has been set."""

import argparse
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vesdata
from tl_marks import LIFT, OURS, called, fibre, fibres, links, points_file, voxel

NEAR, ODD = 600.0, 30.0  # um: so far along both fibres is looked for where they come closest; on the wrong side by more than this
APART = 300.0, 1500.0  # um: farther from each other than this where they come closest, two that cross, two that run the same way


def line(found, scan, unit):
    """The points of a fibre, z y x, in voxels of the run"""
    um = voxel(found, scan)
    return (np.asarray(found["line_points"], float).reshape(-1, 3)[:, ::-1] + 0.5) * um / unit - 0.5


def beside(points, place, unit):
    """The stretch of a fibre at a place, along the fibre: it can pass there more than once"""
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))] * unit
    i = int(np.linalg.norm(points - place, axis=1).argmin())
    return points[np.abs(way - way[i]) <= NEAR]


def outward(live, place):
    """Which way is out at this place, by the pieces of sheet around it; None: there is none"""
    c, k, far = live.beside(place)
    if not len(k):
        return None
    n = live.chunk(c)["normal"][k[np.argsort(far)[:8]]].mean(0)
    return n / max(np.linalg.norm(n), 1e-6)


def odd(live, one, other, link):
    """What is wrong with this link, in words for the one who has set it; None, if nothing is. one, other: the fibres as VC3D has
    them; link: as links() in tl_marks.py gives it"""
    scan = vesdata.voxel_um(live.about)
    along = [fibre(f, voxel(f, scan))[1] == LIFT[1] for f in (one, other)]
    a, b = (beside(line(f, scan, live.unit), np.array(p), live.unit) for f, p in ((one, link[1]), (other, link[3])))
    if along[1]:
        a, b = b, a
    d, j = cKDTree(b).query(a)
    i = int(d.argmin())
    a, b, apart = a[i], b[j[i]], d[i] * live.unit
    place = [float(v) for v in (a + b) / 2]
    if apart > APART[along[0] == along[1]]:
        return dict(text=f"the two fibres come no closer than {apart / 1000:.1f} mm to each other there", um=round(apart), place=place)
    if along[0] == along[1]:
        return None
    n = next((n for n in (outward(live, p) for p in ((a + b) / 2, a, b)) if n is not None), None)  # there can be air between them
    out = 0 if n is None else float((a - b) @ n) * live.unit  # so far outside of the fibre round the scroll runs the one along it
    if not (out > ODD if link[4] else out < -ODD):
        return None
    how, said = ("outside", "two neighbouring windings") if link[4] else ("inside", "one winding")
    return dict(text=f"it says {said}, but the fibre along the scroll runs {abs(out):.0f} µm {how} of the other one", um=round(out), place=place)


def check(live, file):
    """All links of a file that are odd: [(name, name, what odd() says)], the clearest first, and how many links there are"""
    some = {called(f): f for f in fibres(file, live.about)}
    there = links(list(some.values()), vesdata.voxel_um(live.about), live.unit)
    out = [(q[0], q[2], odd(live, some[q[0]], some[q[2]], q)) for q in sorted(there, key=lambda q: q[1][0])]  # so every chunk of the run is read once
    return sorted([q for q in out if q[2]], key=lambda q: -abs(q[2]["um"])), len(there)


def write(live, file, where, um):
    """The odd links of a file, on the screen and as points for VC3D"""
    out, there = check(live, file)
    print(f"{there} links between two fibres, {len(out)} to look at again")
    f, all_ = live.unit / um, {}
    for k, (one, other, r) in enumerate(out):
        p = [round((float(v) + 0.5) * f - 0.5, 1) for v in r["place"][::-1]]
        print(f"  {one} and {other}: {r['text']}, at {', '.join(f'{v:.0f}' for v in p)}")
        all_[str(k + 1)] = dict(
            name=f"{OURS} look again: {one} and {other}",
            points={str(k + 1): dict(p=p, wind_a=None, creation_time=0)},
            metadata=dict(winding_is_absolute=False),
            color=[1, 0.35, 0.2],
        )
    if where:
        with open(where, "w") as g:
            json.dump(points_file(all_, um, live.about), g)
    return out


def main():
    import tl_live

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres")
    ap.add_argument("--out", metavar="FILE.json")
    ap.add_argument("--um", type=float, help="voxel size of the positions in FILE.json (default: that of the scan)")
    a = ap.parse_args()
    live = tl_live.Numbered(a.run)
    write(live, a.fibres, a.out, a.um or vesdata.voxel_um(live.about))


if __name__ == "__main__":
    main()
