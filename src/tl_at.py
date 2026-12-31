#!/usr/bin/env python3
"""On which winding of the scroll does a place lie?  Part of TurnLinks, MIT licence.

python3 turnlinks.py at SCROLL PLACES.csv [--out OUT.csv] [--pairs] [--alone] [--windings FOLDER] [--volume ID] [--level N] [--within 63]

SCROLL: PHerc0125, PHercParis4 (Scroll 1), ... : the name of a configuration in configs/. Its closed windings are fetched once (30 to 170 MB)
and kept in ~/.cache/turnlinks, or where the environment variable TURNLINKS_CACHE says. --windings: another folder with one tifxyz surface
per winding, of whatever program. --alone: our windings from the scan alone, for a fair test against marks of people (Scroll 1, PHerc0139,
PHerc0332, PHerc1447); the best ones, which are taken without it, know the fibres, lines and patches that the team has published.

PLACES.csv: x, y, z of one place in a line, in voxels of the full scan; under a header the columns named x, y, z, else the first three. All
columns are written out again, and behind them for every place
  winding   the number of the winding, as its folder is called; it grows by one from sheet to sheet outward. Empty: no surface near by
  turns     the same counted along the sheet: a sheet has grown by 1 when it has gone round once, without a jump
  um        how far the place lies from the surface, outward
  detected  1: the surface lies on a detected sheet there; 0: it bridges a gap between its neighbours
  trust     how likely it is that the winding is still on its sheet there, in per cent (docs/SURFACES.md)
  second    1: another winding is within the distance, too, so the sheets are pressed together there

--pairs: two places in a line (x1, y1, z1, x2, y2, z2, or the first six columns), and behind them how many windings the second one lies
further out ("apart", counted at one side of the roll, so that the cut where a new number begins does no harm), and the values of both.

--volume: the places are voxels of another scan of this scroll, for example 20261223220532 (the list is in tl_vc3d.py). --level: they are
voxels of this level of the scan, 2 to the power of N times larger. --within: how far from a place a surface may lie, um.

In a program of your own:
  import sys; sys.path.insert(0, "src"); import tl_at
  scroll = tl_at.Scroll("PHerc0125")
  found = scroll.at(places)             # an array of x y z; found["winding"], found["turns"], found["um"] ... are arrays
  apart = scroll.apart(first, second)   # two arrays of x y z: whole numbers, NaN without an answer"""

import argparse
import csv
import glob
import json
import os
import re
import sys
import urllib.request
import zipfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "eval")]
import tl_vc3d
import tl_witness
import vesdata
import windings

DATA = "https://raw.githubusercontent.com/marttibot/turnlinks-data/main/"
BEST = dict(  # the zip files whose names are not just SCROLL_best_windings.zip
    PHerc0125=["_1", "_2", "_trust"], PHerc0191=["_1", "_2"], PHerc0268=["_1", "_2"], PHerc0800=["_1", "_2"], PHerc0826=["", "_trust"], PHercParis4=["_1", "_2"]
)
ALONE = dict(PHercParis4=["_1", "_2"], PHerc0139=["_1", "_2"], PHerc0332=[""], PHerc1447=[""])
FILE = re.compile(r"[\w.-]+/(windings/w[+-]?\d+)/((?:x|y|z|support|trust)\.tif|meta\.json)")
COLUMNS = ("winding", "turns", "um", "detected", "trust", "second")


def say(*what):
    print(*what, file=sys.stderr, flush=True)


def fetched(scroll, alone=False):
    """The folder with the closed windings of a scroll, from our data repository"""
    if alone and scroll not in ALONE:
        raise SystemExit(f"windings from the scan alone are published for {', '.join(ALONE)}")
    home = os.environ.get("TURNLINKS_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "turnlinks")
    folder = os.path.join(home, scroll + ("_alone" if alone else "_best"))
    done = folder + "/complete"
    if not os.path.exists(done):
        os.makedirs(folder, exist_ok=True)
        for part in (ALONE if alone else BEST).get(scroll, [""]):
            name = f"{scroll}{'' if alone else '_best'}_windings{part}.zip"
            say(f"fetching {name}, once")
            try:
                urllib.request.urlretrieve(DATA + name, folder + "/part.zip")
            except urllib.error.HTTPError as e:
                raise SystemExit(f"there are no published windings of {scroll} ({DATA + name}: {e}); give your own with --windings FOLDER") from None
            with zipfile.ZipFile(folder + "/part.zip") as box:
                for item in box.namelist():
                    if m := FILE.fullmatch(item):
                        os.makedirs(f"{folder}/{m[1]}", exist_ok=True)
                        with open(f"{folder}/{m[1]}/{m[2]}", "wb") as f:
                            f.write(box.read(item))
            os.remove(folder + "/part.zip")
        with open(done, "w"):
            pass
    return folder + "/windings"


def configuration(scroll, folder=None):
    """What configs/ says about the scan in which these windings lie. A scroll with several scans has a configuration for each"""
    files = sorted(glob.glob(os.path.join(HERE, "..", "configs", scroll + "*.json")))
    if not files:
        raise SystemExit(f"there is no configs/{scroll}.json")
    said = {}
    for f in files:
        with open(f) as g:
            said[os.path.basename(f)[:-5]] = json.load(g)
    text = ""
    for meta in glob.glob((folder or "") + "/*/meta.json")[:1]:
        with open(meta) as g:
            text = g.read()  # it names the volume, as "volume_uuid" or in "source"
    fits = [q for q in said.values() if volume_of(q) and volume_of(q) in text]
    return (fits or [said.get(scroll) or next(iter(said.values()))])[0]


def volume_of(about):
    found = re.search(r"(?:^|/)(\d{14})[-.]", about["ct"])
    return found[1] if found else None


class Scroll:
    """The closed windings of a scroll, asked for places of the scan"""

    def __init__(self, scroll, folder=None, alone=False, about=None):
        self.folder = folder or fetched(scroll, alone)
        self.about = about or configuration(scroll, self.folder)
        self.unit = 2 ** vesdata.ct_level(self.about)  # voxels of the scan in one of the run
        self.um = windings.unit_of(self.about)  # and its size
        self.volume = volume_of(self.about)

    def here(self, places, volume=None, level=0):
        """Places x y z of a scan, or of a level of it -> z y x in voxels of the run"""
        p = np.asarray(places, float).reshape(-1, 3)
        p = p * 2**level + (2**level - 1) / 2
        if volume and volume != self.volume:
            base, lead = tl_vc3d.scan_of(volume)  # the matrix leads from the scan of our windings to that one, so here the way back
            if base != self.volume:
                raise SystemExit(f"no way is known from volume {volume} to {self.volume}, in which these windings lie")
            if lead:
                way = np.array(tl_vc3d.inverse(lead))
                p = np.where(p @ way[12:15] < way[15], *((p @ m[:, :3].T + m[:, 3]).T for m in (way[:12].reshape(3, 4), way[16:].reshape(3, 4)))).T \
                    if len(way) > 12 else p @ way.reshape(3, 4)[:, :3].T + way.reshape(3, 4)[:, 3]
        return ((p + 0.5) / self.unit - 0.5)[:, ::-1]

    def at(self, places, volume=None, level=0, within=windings.HIGH):
        """What is said about every place: a dictionary with an array for each of COLUMNS, and "way", the part of a turn since the cut"""
        p = self.here(places, volume, level)
        ok = np.isfinite(p).all(1)
        out = {k: np.full(len(p), np.nan) for k in (*COLUMNS, "way")}
        if not ok.any():
            return out
        w = windings.Windings(self.folder, self.about, (p[ok, 0].min(), p[ok, 0].max()))
        found = {}
        turns, two = windings.turns_at(w, p[ok], within / self.um, found)
        way = w.way(p[ok])
        number, detected, trust = (np.full(len(turns), np.nan) for _ in range(3))
        which, row, column = found["cell"].T
        for m in np.unique(which[which >= 0]):
            k = np.flatnonzero(which == m)
            number[k] = tl_witness.number(os.path.basename(w.folders[m]))
            for name, into in (("support", detected), ("trust", trust)):
                file = f"{w.folders[m]}/{name}.tif"
                if os.path.exists(file):
                    into[k] = tifffile.imread(file)[row[k], column[k]]
        there = np.isfinite(turns)
        out["way"][ok] = way
        out["turns"][ok] = turns
        out["winding"][ok] = number
        out["um"][ok] = found["far"] * self.um
        out["detected"][ok] = np.where(np.isfinite(detected), detected == 2, np.nan)
        out["trust"][ok] = trust
        out["second"][ok] = np.where(there, two, np.nan)
        return out

    def apart(self, first, second, **more):
        """How many windings the second place of every pair lies further out than the first, both seen from one side of the roll"""
        n = len(np.asarray(first).reshape(-1, 3))
        found = self.at(np.concatenate([np.asarray(first, float).reshape(-1, 3), np.asarray(second, float).reshape(-1, 3)]), **more)
        return apart(found, slice(0, n), slice(n, None))


def apart(found, a, b):
    turns, way = (found[k][b] - found[k][a] for k in ("turns", "way"))
    return np.round(turns - (way - np.round(way))) + 0.0  # never -0


def read(file, pairs):
    """The lines of the table, its header (or None), and the columns in which the places are"""
    if file != "-" and not os.path.isfile(file):
        raise SystemExit(f"{file} is not there")
    with sys.stdin if file == "-" else open(file, newline="", encoding="utf-8-sig") as f:
        text = f.read()
    lines = [q for q in text.splitlines() if q.strip() and not q.lstrip().startswith("#")]
    if not lines:
        raise SystemExit(f"{file} holds no places")
    rows = list(csv.reader(lines)) if "," in lines[0] else [q.split() for q in lines]
    need = ["x1", "y1", "z1", "x2", "y2", "z2"] if pairs else ["x", "y", "z"]

    def number(v):
        try:
            float(v)
            return True
        except ValueError:
            return False

    head = None if all(number(v) for v in rows[0][: len(need)]) else [v.strip() for v in rows.pop(0)]
    low = [v.lower() for v in head or []]
    where = [low.index(v) for v in need] if set(need) <= set(low) else list(range(len(need)))
    try:
        places = np.array([[float(r[k]) if r[k].strip() else np.nan for k in where] for r in rows])
    except (ValueError, IndexError) as e:
        raise SystemExit(f"{file}: a line without {', '.join(need)} ({e})") from None
    return rows, head, places


def written(name, v):
    if not np.isfinite(v):
        return ""
    text = f"{v:.3f}" if name == "turns" else f"{v:.1f}" if name == "um" else f"{v:.0f}"
    return text.removeprefix("-") if float(text) == 0 else text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scroll")
    ap.add_argument("places")
    ap.add_argument("--out", help="write the table here; else it is printed")
    ap.add_argument("--pairs", action="store_true")
    ap.add_argument("--alone", action="store_true")
    ap.add_argument("--windings", metavar="FOLDER")
    ap.add_argument("--volume", metavar="ID")
    ap.add_argument("--level", type=int, default=0)
    ap.add_argument("--within", type=float, default=windings.HIGH, metavar="UM")
    a = ap.parse_args()
    rows, head, places = read(a.places, a.pairs)
    scroll = Scroll(os.path.splitext(os.path.basename(a.scroll))[0], a.windings, a.alone)
    say(f"{len(rows):,} {'pairs' if a.pairs else 'places'}, voxels of volume {a.volume or scroll.volume}" + (f", level {a.level}" if a.level else ""))
    found = scroll.at(places.reshape(-1, 3), a.volume, a.level, a.within)
    if a.pairs:
        first, second = slice(0, None, 2), slice(1, None, 2)
        more = [("apart", apart(found, first, second))] + [(f"{k}_{n}", found[k][s]) for n, s in ((1, first), (2, second)) for k in ("winding", "um", "detected", "trust", "second")]
    else:
        more = [(k, found[k]) for k in COLUMNS]
    out = open(a.out, "w", newline="") if a.out else sys.stdout
    table = csv.writer(out, lineterminator="\n")
    if head is None:
        head = (["x1", "y1", "z1", "x2", "y2", "z2"] if a.pairs else ["x", "y", "z"]) + [f"column_{k + 1}" for k in range(6 if a.pairs else 3, len(rows[0]))]
    table.writerow(head + [k for k, _ in more])
    for i, r in enumerate(rows):
        table.writerow(r + [""] * (len(head) - len(r)) + [written(k.split("_")[0], v[i]) for k, v in more])
    if a.out:
        out.close()
    say(f"an answer for {np.isfinite(more[0][1]).sum():,} of them" + (f", in {a.out}" if a.out else ""))


if __name__ == "__main__":
    main()
