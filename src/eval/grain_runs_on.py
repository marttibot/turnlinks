#!/usr/bin/env python3
"""Does the papyrus itself run on where a traced fibre has put a sheet right?  Part of TurnLinks, MIT licence.

    python3 grain_runs_on.py RUN FIBRES --json OUT.json [--places 400]

RUN is a solved scroll (turnlinks.py unpack), FIBRES as for traced.py. The same places as in lines_run_on.py, but instead of the
writing the papyrus in the scan is asked. A sheet is a layer of fibres that run along the winding for centimetres, each at a height
of its own, brighter and darker ones. So from top to bottom it has a pattern of its own, like a bar code, and on the same sheet
this pattern is there on either side of any place. Where an unrolling goes over to another sheet, it breaks off.

1. Places: where the number changes along a traced fibre, for the numbers of RUN before any of the fibres, and for every other
   unrolling that has been looked up in it. (As in lines_run_on.py, which has the details of 1 to 4.)
2. Before: the sheet around this place, laid flat as this unrolling has it.
3. All fibres go in as marks, one after the other.
4. After: the same with our numbers as they are now. On one side of the place there is another sheet now, on the other the same.
5. On either side of the place the scan is averaged along straight lines, which gives a profile from top to bottom. Only those
   heights count at which the sheet has changed on one side and not on the other. The fibres that people have traced do not count,
   neither the one that led us here nor any other: FREE mm above and below each of them are left out. So what is compared is the
   papyrus between the fibres, at which nobody has looked.
   together: do the two profiles go up and down together at the same height? 1: they are the same. 0: they know nothing of each other
   at once:  is this the height at which they fit best, to 0.16 mm, among all within half a millimetre up and down?
By chance: the half that stays, beside the new half of another place.
The sheets beside it: the same with the next sheet inward and the next one outward.
Where nobody doubts: the same at places along the fibres where the number does not change for 2 cm on either side, at 10 mm of height
drawn by lot. So well does the papyrus run on where the sheet is the right one, as far as this measure can see.

The width of the two halves, their distance from the place, the depth and how fine a pattern counts were chosen beforehand, only at
places where no number changes (.github/grain/look.py).
"""

import argparse
import json
import multiprocessing
import os
import sys
import threading
import time
from collections import OrderedDict

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import lines_run_on as lines
import tl_live
import tl_strip
import traced
import vesdata
from lines_run_on import AROUND, CALMLY, OTHERS, OURS
from tl_marks import called
from tl_marks import fibres as fibres_in

HALF, GAP = 3.0, 1.0  # mm: as wide are the two halves; and so far do they keep from the place, on either side
DEPTHS = (-1.0, -0.5, 0.0)  # voxels of the volume (two of the run) from the middle of a sheet: its inner half, where the fibres run along
FINE, COARSE = 0.15, 1.5  # mm: what is kept of a profile lies between these
WIDER = 0.0  # mm: so much of the half that stays says how the fibres slope (0: as much as is compared)
NEAR = 0.0  # mm: the two may be moved so far up and down to fit
BY = 2  # so many pixels of a strip together are one here
SLOPES = np.arange(-24, 25) / 200  # the fibres may run up or down a little
FREE = 1.0, 0.5  # mm above and below a traced fibre, and to either side of its points
LEAST = 3.0  # mm of height that are left
PAPYRUS = 0.5  # of a row of a half
SHIFT, ONCE = 0.5, 0.16  # mm
SIDES = slice(int(AROUND - GAP - HALF), int(AROUND - GAP)), slice(int(AROUND + GAP), int(AROUND + GAP + HALF))  # the two halves in cells of 1 mm


class Kept:
    """An array whose last chunks stay in memory"""

    def __init__(self, array, many=150):
        self.array, self.many, self.shape, self.chunks = array, many, array.shape, array.chunks
        self.kept, self.lock = OrderedDict(), threading.Lock()

    def chunk(self, i):
        with self.lock:
            if i in self.kept:
                self.kept.move_to_end(i)
                return self.kept[i]
        c = self.array.chunk(i)
        with self.lock:
            self.kept[i] = c
            while len(self.kept) > self.many:
                self.kept.popitem(last=False)
        return c


class Views(lines.Views):
    """Sheets laid flat, and the scan on them"""

    traced = np.zeros(0, int)  # the pieces beside the points of all fibres

    @property
    def volumes(self):
        if "scan" not in self.__dict__:
            url, n, _ = vesdata.sources(self.live.about)
            self.scan = Kept(vesdata.level(url, n + 1))
        return [self.scan]

    def pictures(self, z, *views):
        """The scan on such sheets, near the place, and how much of a pixel of 0.08 mm is papyrus that counts"""
        table, mm, out = self.gather(z), tl_strip.STEP * self.live.unit / 1000, []
        near = [np.abs(v["col"] - v["shape"][1] / 2) * mm < GAP + max(HALF, WIDER) + 1 for v in views]
        self.look(table, np.unique(np.concatenate([v["mine"][n] for v, n in zip(views, near)])))
        for v, n in zip(views, near):
            p, weight = tl_strip.put(table["pictures"], table["picture"][v["mine"][n]], v["col"][n], v["row"][n], v["shape"])
            on = n & np.isin(table["node"][v["mine"]], self.traced)
            fibre = np.zeros(v["shape"], bool)
            r, c = v["row"][on].astype(int), v["col"][on].astype(int)
            some = (r >= 0) & (r < v["shape"][0]) & (c >= 0) & (c < v["shape"][1])
            fibre[r[some], c[some]] = True
            fibre = maximum_filter(fibre, [2 * int(f / mm) + 1 for f in FREE])
            there = ((weight > 0) & ~fibre).astype(np.float32)
            h, w = (n // BY for n in there.shape)
            p, there = (q[: h * BY, : w * BY].reshape(h, BY, w, BY).mean((1, 3)) for q in (p[0] * there, there))
            out.append((p / np.maximum(there, 1e-6), there))
        table["picture"][:], table["pictures"] = -1, None  # the next place has other pieces
        return out


def profile(p, there, side, slope, mm, half=None):
    """One half, from top to bottom, along lines with this slope through the place: smoothed, less what is around it. And the rows in
    which there is papyrus enough"""
    rows, m, near, far = len(p), p.shape[1] // 2, round(GAP / mm), round((GAP + (half or HALF)) / mm)
    x = np.arange(m - far, m - near) if side == 0 else np.arange(m + near, m + far)
    at = np.arange(rows)[:, None] + np.round(slope * (x + 0.5 - m)).astype(int)[None]
    inside = (at >= 0) & (at < rows)
    at = np.clip(at, 0, rows - 1)
    w = there[at, x] * inside
    much, sheet = (p[at, x] * w).sum(1), w.sum(1)
    kept = lambda sigma: gaussian_filter1d(much, sigma / mm) / np.maximum(gaussian_filter1d(sheet, sigma / mm), 0.05 * (far - near))
    return kept(FINE) - kept(COARSE), sheet > PAPYRUS * (far - near)


def agree(a, b, on_a, on_b, by, mm):
    """How far two profiles go up and down together, b moved down by so many pixels"""
    n = len(a)
    i = np.arange(max(0, -by), min(n, n - by))
    both = on_b[i] & on_a[i + by]
    if both.sum() * mm < LEAST:
        return np.nan
    p, q = a[i + by][both], b[i][both]
    p, q = p - p.mean(), q - q.mean()
    return float((p * q).sum() / max(np.sqrt((p * p).sum() * (q * q).sum()), 1e-9))


def fits(a, b, mm):
    """together, and at once"""
    r, near = int(SHIFT / mm), round(NEAR / mm)
    q = np.array([agree(a[0], b[0], a[1], b[1], s, mm) for s in range(-r, r + 1)])
    return (float(np.nanmax(q[r - near : r + near + 1])), float(abs(int(np.nanargmax(q)) - r) * mm <= ONCE)) if np.isfinite(q[r]) else (np.nan, np.nan)


def judge(stays, before, after, others, good, common, side, mm, fibre=True):
    """As in lines_run_on.py. Answers what the two halves have in common, and their profiles; or None if too little is left. fibre: the
    place itself lies on a traced fibre, and is left out"""
    at = np.arange(len(stays[0]))
    row = np.minimum((at * mm).astype(int), len(good) - 1)
    clear = np.abs(at * mm - AROUND) > FREE[0] if fibre else True
    good, common = good[row] & clear, common[row] & clear
    best, slope = 0.0, None
    for s in SLOPES:
        wave, on = profile(*stays, 1 - side, s, mm, WIDER)
        on = on & common
        if on.sum() * mm >= LEAST and wave[on].var() > best:
            best, slope = wave[on].var(), s
    if slope is None:
        return None
    wave, on = profile(*stays, 1 - side, slope, mm)
    one = wave, on & common
    both = before[1] * after[1]

    def new(p, there):
        wave, on = profile(p, there, side, slope, mm)
        return wave, on & good

    first, last = new(before[0], both), new(after[0], both)
    out = dict(before=fits(one, first, mm), after=fits(one, last, mm), left=float(last[1].sum() * mm), beside=[])
    if not np.isfinite(out["after"][0]) or not np.isfinite(out["before"][0]):
        return None
    for p, there in others:  # the new sheet and the one beside it, where both have papyrus
        both_ = there * after[1]
        q = fits(one, new(after[0], both_), mm)[0], fits(one, new(p, both_), mm)[0]
        if np.isfinite(q).all():
            out["beside"].append(q)
    return out, (one, last)


def look(views, name, calm, place, before, after, others, mm):
    """One place, as in lines_run_on.py"""
    found = lines.heights(before, after, mm / BY, calm, SIDES, LEAST)
    if found is None:
        return None
    q, um = views.live.chunk(place[0]), views.live.unit
    part = views.live.sense * (float(q["angle"][place[1]]) - views.live.cut) % 1
    turn = int(views.last[q["node"][place[1]]])
    both = np.isin(after["mine"], before["mine"])
    stays = dict(after, **{n: after[n][both] for n in ("mine", "col", "row")})
    a, b, c, *more = views.pictures(place[2], stays, before, after, *others)
    said = judge(a, b, c, more, *found, mm)
    area = dict(area=int(place[2] * um // 30000) * 8000 + int(8 * part) * 1000 + turn // 5 + 500, wide=int(place[2] * um // 50000) * 4 + int(4 * part))
    return said and (dict(said[0], name=name, **area), said[1])


WORK = ()  # for at_place(): the views, the places, the numbers before the fibres and after them, mm of a pixel


def at_place(k):
    """Place k of WORK, in a process of its own"""
    views, places, first, last, mm = WORK
    name, calm, place, by = places[k]
    before, after = views.lie(place, first if by is None else last, by), views.lie(place, last)
    if not before or not after:
        return name, None
    others = [v for step in (-1, 1) if (v := views.beside(place, last, step))]
    return name, look(views, name, calm, place, before, dict(after, known=views.known(place[2], after, by)), others, mm)


def by_chance(kept, mm, times=3000):
    """The half that stays of one place beside the new half of another"""
    rng, out = np.random.default_rng(0), []
    for _ in range(times if len(kept) > 1 else 0):
        i, j = rng.choice(len(kept), 2, replace=False)
        q = fits(kept[i][0], kept[j][1], mm)
        if np.isfinite(q[0]):
            out.append(q)
    return [round(float(v), 3) for v in np.mean(out, 0)] if out else [0.0, 0.0]


def told(name, some, chance):
    """What came out for the places of one unrolling; every place counts by the height that is left"""
    if len(some) < 5:
        print(f"{name:36s} {len(some)} places: too few", flush=True)
        return dict(places=len(some))
    h = np.array([q["left"] for q in some])
    t = np.array([[q[k] for k in ("before", "after")] for q in some])  # place, before or after, together or at once
    mean = lambda v, w=h: float((v * w).sum() / w.sum())

    def range_of(v, key, of=some, w=h):  # 95 %, from drawings of whole areas
        area, rng = np.array([q[key] for q in of]), np.random.default_rng(0)
        groups = [np.flatnonzero(area == n) for n in np.unique(area)]
        drawn = [np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))]) for _ in range(2000)]
        return np.quantile([mean(v[d], w[d]) for d in drawn], (0.025, 0.975)).round(3).tolist()

    gain, once = t[:, 1, 0] - t[:, 0, 0], t[:, 1, 1] - t[:, 0, 1]
    out = dict(places=len(some), areas=len({q["area"] for q in some}), wide=len({q["wide"] for q in some}), height=float(np.median(h)), chance=chance)
    out.update(together=[round(mean(t[:, k, 0]), 3) for k in (0, 1)], gain=[round(mean(gain), 3), *range_of(gain, "area")], gain_wide=range_of(gain, "wide"))
    out.update(at_once=[round(mean(t[:, k, 1]), 3) for k in (0, 1)], at_once_gain=[round(mean(once), 3), *range_of(once, "wide")], better=[int((gain > 0).sum()), int((gain < 0).sum())])
    print(f"{name:36s} {out['places']:4d} places in {out['areas']:3d} areas, {out['height']:.0f} mm high (median): together {out['together'][0]:+.3f} -> {out['together'][1]:+.3f} (gain {out['gain'][0]:+.3f}, {out['gain'][1]:+.3f} to {out['gain'][2]:+.3f};"
          f" by wide areas {out['gain_wide'][0]:+.3f} to {out['gain_wide'][1]:+.3f}), better at {out['better'][0]}, worse at {out['better'][1]}; at once {100 * out['at_once'][0]:.0f} -> {100 * out['at_once'][1]:.0f} %", flush=True)
    pairs = [(q["left"], *v) for q in some for v in q["beside"]]
    of, three = [q for q in some for _ in q["beside"]], [q for q in some if len(q["beside"]) == 2]
    if len(pairs) > 5 and three:
        w, new, other = np.array(pairs).T
        best = sum(all(v[0] > v[1] for v in q["beside"]) for q in three)
        out.update(beside=[len(pairs), round(mean(new, w), 3), round(mean(other, w), 3)], beside_lead=range_of(new - other, "wide", of, w), best_of_three=[best, len(three)])
        print(f"{'':36s} beside it, where both have papyrus ({len(pairs)}): our sheet {out['beside'][1]:+.3f}, the next one {out['beside'][2]:+.3f} (lead by wide areas {out['beside_lead'][0]:+.3f} to {out['beside_lead'][1]:+.3f}); of the three ours fits best"
              f" at {best} of {len(three)} places ({100 * best / len(three):.0f} %)", flush=True)
    print(f"{'':36s} by chance: together {chance[0]:+.3f}, at once {100 * chance[1]:.0f} %", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres")
    ap.add_argument("--places", type=int, default=400, help="at most so many places of every unrolling")
    ap.add_argument("--jobs", type=int, default=os.cpu_count(), help="processes that lay sheets flat")
    ap.add_argument("--json")
    a = ap.parse_args()
    t0 = time.time()
    since = lambda: f"{(time.time() - t0) / 60:.0f} min"
    tl_strip.PAPYRUS = DEPTHS
    live = tl_live.Live(a.run)
    mm = BY * tl_strip.STEP * live.unit / 1000
    found = {called(f): f for f in fibres_in(a.fibres, live.about)}
    fibres = [f for f in (traced.Fibre(live, q) for q in found.values()) if len(f.points) > 1]
    traced.look_up(live, fibres)
    print(f"{len(fibres)} fibres, {sum(len(f.points) for f in fibres) / 2000:.1f} m; {since()}", flush=True)
    views, places, first = Views(live), [], np.array(live.number)
    views.traced = np.unique([int(node[np.argmin(far)]) for f in fibres for _, _, far, node, _ in f.beside if len(far)])
    for j, (name, number) in enumerate(traced.ways(live, [])):
        many, some, others = lines.places_along(live, fibres, number, a.places)
        name, by = name if j else OURS, j - 1 if j else None
        places += [(name, None, tuple(q[1:]), by) for q in some] + [(name + CALMLY, n, tuple(q[1:]), by) for n, q in enumerate(others)]
        print(f"{name}: the number changes at {many} places along them that count; {len(some)} of them are looked at, and {len(others)} where it does not change; {since()}", flush=True)
    given, _ = traced.give(live, fibres, False)
    after = traced.changes("after all fibres", fibres, traced.ways(live, [])[0][1])
    views.last = last = np.array(live.number)
    live.close()
    places.sort(key=lambda p: p[2][2])  # from low to high: every process has a few bands of the height
    global WORK
    WORK = views, places, first, last, mm
    with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
        got = pool.map(at_place, range(len(places)), chunksize=max(1, -(-len(places) // (16 * a.jobs))))
    names = list(dict.fromkeys(name for name, _ in got))
    enough = {n: [sum(m == n and q is not None for m, q in got), sum(m == n for m, _ in got)] for n in names}
    print("places with enough height to compare: " + ", ".join(f"{n} {v[0]} of {v[1]}" for n, v in enough.items()) + f"; {since()}", flush=True)
    of = lambda some: ([q[0] for n, q in got if q and n in some], by_chance([q[1] for n, q in got if q and n in some], mm))
    out = {name: told(name, *of([name])) for name in names if enough[name][0]}
    for more in ("", CALMLY):
        out[OTHERS + more] = told(OTHERS + more, *of([n for n in names if n != OURS + more and n.endswith(CALMLY) == bool(more)]))
    out.update(given={k: v for k, v in given.items() if k != "course"}, left=after["changes"], enough=enough)
    out["places"] = [[q["name"], round(q["left"], 1), q["wide"], *(round(q[k][n], 2) for k in ("before", "after") for n in (0, 1)), [[round(w, 2) for w in v] for v in q["beside"]]] for _, q in got if q for q in [q[0]]]  # without saying where they are
    print("NUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
