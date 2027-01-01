#!/usr/bin/env python3
"""src/tl_at.py on a made-up roll: places on its sheets, a little beside them, in between and far away; pairs of places, also across the cut where
a new number begins; tables with and without a header; places in another level and in another scan"""

import csv
import io
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "src", "eval")]
import marked_pairs  # noqa: E402
import tifxyz  # noqa: E402
import tl_at  # noqa: E402
import tl_numbered  # noqa: E402
import tl_vc3d  # noqa: E402

APART, UNIT, FIRST, LAST = 10.0, 8.0, 60, 72  # voxels of the run from sheet to sheet (192 um); voxels of the scan in one of the run; sheets
VOLUME, OTHER = "20260101000000", "20260102000000"
ABOUT = dict(core=[[0, 1000, 1000], [300, 1000, 1000]], chirality=1, ct=f"x/{VOLUME}-2.400um-y.zarr", surface="s-L2-x", level=1)


def place(turns, z, out=0.0):
    """x y z in voxels of the scan, on the sheet that has gone round so often, or further out (voxels of the run)"""
    a, r = 2 * np.pi * np.asarray(turns), APART * np.asarray(turns) + out
    return (np.stack(np.broadcast_arrays(1000 + r * np.cos(a), 1000 + r * np.sin(a), z), -1) + 0.5) * UNIT - 0.5


def main():
    rng = np.random.default_rng(0)
    turns, z = rng.uniform(FIRST + 0.02, LAST - 0.02, 4000), rng.uniform(45, 185, 4000)
    beside = rng.uniform(-2, 2, 4000)
    with tempfile.TemporaryDirectory() as t:
        for n in range(FIRST, LAST):
            p = place(n + np.linspace(0, 1, 400), np.arange(40, 200, 10.0)[:, None])
            support = np.full(p.shape[:2], 2, np.uint8)
            support[:, :100] = 1  # no sheet was detected in the first quarter of every winding
            tifxyz.save(f"{t}/w/w{n:+04d}", p[..., 0], p[..., 1], p[..., 2], support, {1: "gap", 2: "detected"}, 10 * UNIT, 2.4, {})
            tifffile.imwrite(f"{t}/w/w{n:+04d}/trust.tif", np.full(p.shape[:2], n, np.uint8))
        scroll = tl_at.Scroll("made up", t + "/w", about=ABOUT)
        assert scroll.volume == VOLUME and scroll.unit == UNIT and abs(scroll.um - 19.2) < 1e-9
        found = scroll.at(place(turns, z, beside))
        assert (found["winding"] == np.floor(turns)).all(), "every place lies on its winding"
        assert np.abs(found["turns"] - turns - np.round(np.median(found["turns"] - turns))).max() < 0.01, "and the turns grow along the sheet"
        assert np.abs(found["um"] - beside * 19.2).max() < 2, np.abs(found["um"] - beside * 19.2).max()
        edge = np.abs(turns % 1 - 0.25) > 0.01
        assert (found["detected"] == (turns % 1 > 0.25))[edge].all() and (found["trust"] == np.floor(turns)).all() and not found["second"].any()
        nothing = scroll.at(np.concatenate([place(65.3, 100, 5.0)[None], place(20.3, 100)[None], [[np.nan] * 3]]))
        assert all(np.isnan(v).all() for k, v in nothing.items() if k != "way"), "between two sheets, near the core and nowhere there is no winding"
        wide = scroll.at(place(65.3, 100, 4.8)[None], within=130)
        assert wide["winding"][0] == 65 and wide["second"][0] == 1, wide
        # pairs: the second place 0 to 3 sheets further out, up to 0.2 of a turn beside the first, on either side of the cut
        a = rng.uniform(FIRST + 0.3, LAST - 4.3, 3000)
        more, round_it = rng.integers(0, 4, 3000), rng.uniform(-0.2, 0.2, 3000)
        first, second = place(a, 100.0), place(a + more + round_it, 110.0)
        assert (scroll.apart(first, second) == more).all() and (scroll.apart(second, first) == -more).all(), "the cut must not count"
        assert (np.floor(a + round_it) != np.floor(a)).sum() > 200, "some of them lie across the cut"
        # other levels and scans
        assert (scroll.at((place(turns, z) - 1.5) / 4, level=2)["winding"] == np.floor(turns)).all()
        tl_vc3d.OTHERS[OTHER] = (VOLUME, "0 0.5 0 7 0.5 0 0 -3 0 0 0.5 11")  # from the scan of the windings to the other one, as VC3D needs it
        there = place(turns, z)[:, [1, 0, 2]] * 0.5 + [7, -3, 11]
        assert np.allclose(there[0], tl_vc3d.through(tl_vc3d.scan_of(OTHER)[1], place(turns, z)[0])), "the same place as VC3D would show it"
        assert (scroll.at(there, volume=OTHER)["winding"] == np.floor(turns)).all()
        height = place(turns, z)[:, 2]
        middle, far = float(np.median(height)), np.abs(height - np.median(height)) > 30
        tl_vc3d.OTHERS[OTHER] = (VOLUME, f"0 0.5 0 7 0.5 0 0 -3 0 0 0.5 11 {middle} 0 0.5 0 19 0.5 0 0 -40 0 0 0.5 12")  # the upper part has moved
        there += np.where(height[:, None] < middle, 0, [12, -37, 1])
        assert (scroll.at(there, volume=OTHER)["winding"] == np.floor(turns))[far].all() and far.sum() > 100, "either side is led back by its own matrix"

        # which fibres are worth counting? They run round the roll, rising a little, one in ten 80 um beside our winding; one in ten is short
        traced, middle = [], FIRST + 0.5 + (LAST - FIRST - 1.5) * np.arange(60) / 60
        for k in range(60):
            s = np.linspace(-0.5, 0.5, 200)
            p = place(middle[k] + (0.03 if k % 10 == 7 else 0.2) * s * (-1) ** k, rng.uniform(70, 150) + 40 * s, 4.2 * (k % 10 == 3))
            traced.append(dict(type="vc3d_fiber", filename=f"fibre {k:02d}", line_points=p.tolist()))
        with open(t + "/fibres.json", "w") as f:
            json.dump(dict(type="vc3d_fiber_collection", point_collections=traced), f)
        some = tl_numbered.choose(scroll, [t + "/fibres.json"], 9, 10)
        names, counted = [int(q[0][-2:]) for q in some], [q[1] for q in some]
        everyone = [int(q[0][-2:]) for q in tl_numbered.choose(scroll, [t + "/fibres.json"], 99, 10)]
        assert everyone == [k for k in range(60) if k % 10 != 7], everyone
        assert len(set(names)) == 9 and names == sorted(names) and {0, 1, 58, 59} < set(names) and np.diff(middle[names]).max() < 5, names
        assert counted == np.floor(middle[names]).tolist() and (scroll.at([q[3:] for q in some], within=250)["winding"] == counted).all(), counted
        assert all(10 < q[2] < 20 for q in some), some

        def asked(text, *more):
            with open(t + "/places.csv", "w") as f:
                f.write(text)
            sys.argv = ["tl_at.py", "x", t + "/places.csv", "--windings", t + "/w", *more]
            keep, sys.stdout, tl_at.configuration = (sys.stdout, tl_at.configuration), io.StringIO(), lambda *_: ABOUT
            try:
                tl_at.main()
                return list(csv.reader(io.StringIO(sys.stdout.getvalue())))
            finally:
                sys.stdout, tl_at.configuration = keep

        p, q = place(61.6, 100), place(63.55, 120)
        out = asked("name,z,y,x,note\n" + "".join(f"{n},{v[2]},{v[1]},{v[0]},{n}!\n" for n, v in (("a", p), ("b", q), ("c", [1, 1, 900]))))
        assert out[0] == ["name", "z", "y", "x", "note", *tl_at.COLUMNS] and [r[5] for r in out[1:]] == ["61", "63", ""] and out[1][4] == "a!" and out[1][8:] == ["1", "61", "0"], out
        assert tl_at.written("um", -0.01) == "0.0" and tl_at.written("apart", -0.0) == "0" and tl_at.written("um", -0.4) == "-0.4" and tl_at.written("um", np.nan) == ""
        out = asked("# places\n" + " ".join(map(str, p)) + "\n" + " ".join(map(str, q)) + "\n")
        assert out[0][:4] == ["x", "y", "z", "winding"] and [r[3] for r in out[1:]] == ["61", "63"], out
        out = asked(",".join(map(str, [*p, *q])) + "\n" + ",".join(map(str, [*q, *p])) + "\n", "--pairs")
        assert out[0][6:9] == ["apart", "winding_1", "um_1"] and [r[6] for r in out[1:]] == ["2", "-2"] and out[1][7] == "61", out
        # rows of marks as people set them in VC3D: pairs of them, the answers, and how many are right
        row = lambda b: {str(k): dict(p=list(place(b + k, 100.0)), wind_a=float(k)) for k in range(8)}  # noqa: E731
        with open(t + "/marks.json", "w") as f:
            json.dump(dict(collections={str(n): dict(name=f"row {n}", points=row(FIRST + 0.5 + n / 3)) for n in range(6)}), f)
        sys.argv = ["marked_pairs.py", "make", t + "/pairs.csv", "--marks", t + "/marks.json", "--most", "3"]
        marked_pairs.main()
        with open(t + "/pairs.csv") as f:
            answer = asked(f.read(), "--pairs", "--out", t + "/answer.csv")
        assert answer == []
        said, sys.argv = io.StringIO(), ["marked_pairs.py", "score", t + "/answer.csv"]
        keep, sys.stdout = sys.stdout, said
        marked_pairs.main()
        sys.stdout = keep
        assert "108 pairs   100 %   right 100.0 %" in said.getvalue(), said.getvalue()
    # the windings that are fetched: the files whose names the program makes up have to be the ones in the data repository
    listed = subprocess.run([sys.executable, os.path.join(HERE, "..", "turnlinks.py"), "at", "--help"], capture_output=True, text=True, check=True).stdout
    assert "PLACES.csv" in listed and json.dumps(sorted(tl_at.BEST))
    print("the winding of any place: ok")


if __name__ == "__main__":
    main()
