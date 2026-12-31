#!/usr/bin/env python3
"""Do the lines of writing run on where a traced fibre has put a sheet right?  Part of TurnLinks, MIT licence.

    python3 lines_run_on.py RUN FIBRES --json OUT.json [--places 400] [--rehearse]
    python3 lines_run_on.py RUN --made-up 40           # tries the measure on switches that it makes itself, with drawn lines

RUN is a solved scroll (turnlinks.py unpack) whose configuration names a 3D map of its ink; so far that is PHercParis4. FIBRES: as
for traced.py. A fibre that a person has traced stays on one sheet. Where the number under it changes, the unrolling goes over to
another sheet there, and whatever is written on the sheet breaks off. After the fibre has been taken in, does the writing go on?

1. Places: where the number changes along a fibre that keeps its number for 1 cm on either side. For the numbers of RUN, before any
   of the fibres, and for every other unrolling that has been looked up in it.
2. Before: the sheet through the fibre beside this place, 26 mm to either side, up and down, laid flat as this unrolling has it.
3. All fibres go in as marks, one after the other, as in `turnlinks.py live`.
4. After: the sheet through the same piece, as our numbers are now. One half of the two pictures shows the same papyrus. On the
   other side of the place there is another sheet now.
5. In either half the ink is averaged along straight lines, 16 mm wide, which gives a profile from top to bottom: lines of writing
   are its waves. Only those heights count at which the sheet has changed on one side of the place and not on the other. That is
   mostly one or two lines of writing, so a single place says little, and many are taken together, each by its height.
   together: do the waves of both halves go up and down together? 1: at the same heights. 0: they know nothing of each other
   apart:    by how many mm the new half has to be moved up or down to fit best
   written:  how strongly the profile of the half that stays repeats after 4 to 7 mm: is there writing at all?
By chance: the half that stays, beside the new half of another place.
Where nobody doubts: the same at places along the fibres where the number does not change for 2 cm on either side, at 10 mm of height
drawn by lot. So well do the lines of the two halves fit each other on one sheet, in the pictures of either.

No letter is read, and no picture is kept or shown. --rehearse: instead of the ink, lines that are drawn on every sheet at heights of
its own, by the numbers after all fibres; so everything is tried out before any ink is read.
"""

import argparse
import json
import multiprocessing
import os
import sys
import time

import numpy as np
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import tl_live
import tl_strip
import traced
import vesdata
from tl_marks import called, fibres as fibres_in, one_sheet

AROUND = 26.0  # mm around a place are laid flat
HALF = 16.0  # mm: as wide are the two halves
STAYS = 20  # points (1 cm) of a fibre on either side of a place without another change
BY = 4  # so many pixels of a strip together are one here
FINE, COARSE = 0.35, 4.0  # mm: what is kept of a profile lies between these
SLOPES = np.arange(-12, 13) / 100  # lines of writing may run up or down a little
LEAST = 8.0  # mm of height at which the sheet has changed on one side only
CHANGED, SAME, THERE = 0.6, 0.25, 0.5  # shares of a row of 16 mm: other pieces than before; the same ones; papyrus at all
CALM = 10  # mm of height at a place where nothing changes
SHIFT, MEET = 2.6, 1.0  # mm: so far a half is moved up and down; so near two lines meet
REPEAT = 4.0, 7.0  # mm from line to line
SURE = 0.3  # written: from here on we say that there is writing
OURS, OTHERS = "TurnLinks before them", "the others together"  # the numbers of RUN, before any fibre; all other unrollings
CALMLY = ", no change"  # places where the number does not change


class Nothing:
    """In the place of the scan, which is not needed here"""

    def __init__(self, like):
        self.shape = self.chunks = like.shape

    def chunk(self, _):
        return None


class As:
    """The session, but with other numbers"""

    def __init__(self, live, number):
        self.live, self.number = live, number

    def __getattr__(self, name):
        return getattr(self.live, name)


class Views(tl_strip.Strips):
    """Sheets laid flat: first only which pieces lie where, and later the ink on them"""

    def __init__(self, live, drawn=None):
        super().__init__(live, AROUND, AROUND)
        self.session, self.drawn = live, drawn  # drawn: numbers, by which lines are drawn in the place of ink
        self.last = drawn  # the numbers after all fibres

    @property
    def volumes(self):
        if self.drawn is not None:
            return []
        if "ink" not in self.__dict__:
            url, k = self.live.about["ink"].rsplit("/", 1)
            self.ink = vesdata.Array(f"{url}/{int(k) + 1}")
        return [Nothing(self.ink), self.ink]

    def lie(self, place, number=None, by=None):
        """The sheet through a piece: which pieces belong to it, and where they lie"""
        c, k, z = place
        table = self.gather(z)
        at = self.seed(table, c, k)
        self.live = self.session if number is None else As(self.session, number)
        q = None if at is None else self.sheet(table, at, z, by)
        self.live = self.session
        return q and {n: q[n] if n == "shape" else np.asarray(q[n], np.int32 if n == "mine" else np.float32) for n in ("mine", "col", "row", "shape")}

    def known(self, z, v, by):
        """Of which pieces of such a sheet does another unrolling say anything at all?"""
        return np.ones(len(v["mine"]), bool) if by is None else self.gather(z)["said"][v["mine"], by, 1] > 0

    def draw(self, table, which):
        """Lines on every sheet, 5.3 mm apart, at heights that change slowly along it and differ from those of the sheets beside it; a third
        of every line is left out"""
        new = which[table["picture"][which] < 0]
        z = table["place"][new, 0][:, None] + (np.arange(2 * tl_strip.HIGH) + 0.5 - tl_strip.HIGH)[None] * tl_strip.STEP * (-1 if self.down else 1)
        turn = (np.asarray(self.drawn)[table["node"][new]] + table["past"][new])[:, None]
        line = z * self.live.unit / 5300 + 0.37 * turn + 0.4 * np.sin(2.2 * turn)
        kept = np.mod(np.sin(78.233 * np.floor(line) + np.floor(turn * 100)) * 43758.5453, 1) > 0.33
        out = np.zeros((len(new), 2, 2 * tl_strip.HIGH, 2 * tl_strip.WIDE), np.uint8)
        out[:, 1] = (180 * ((np.mod(line, 1) < 0.45) & kept))[..., None]
        before = table["pictures"] if table["pictures"] is not None else out[:0]
        table["picture"][new] = np.arange(len(new)) + len(before)
        table["pictures"] = np.concatenate([before, out])

    def pictures(self, z, *views):
        """The ink of such sheets, 0 to 1, and where there is papyrus, in pixels of 0.15 mm"""
        table, out = self.gather(z), []
        (self.look if self.drawn is None else self.draw)(table, np.unique(np.concatenate([v["mine"] for v in views])))
        for v in views:
            ink, weight = tl_strip.put(table["pictures"][:, 1:], table["picture"][v["mine"]], v["col"], v["row"], v["shape"])
            ink, there = np.clip((ink[0] - 70) / 110, 0, 1) * (weight > 0), (weight > 0).astype(np.float32)
            h, w = (n // BY for n in ink.shape)
            out.append([p[: h * BY, : w * BY].reshape(h, BY, w, BY).mean((1, 3)) for p in (ink, there)])
        table["picture"][:], table["pictures"] = -1, None  # the next place has other pieces
        return out


def places_along(live, fibres, number, most, seed=0):
    """Where the number changes along the fibres: [fibre, chunk, piece, plane] of the piece beside it on the side where it stays longer. And
    some places where it does not: (how many of the first, those that are looked at, the others)"""
    out, calm = [], []
    for i, f in enumerate(fibres):
        if len(f.points) < 2 * STAYS:
            continue
        level, far = np.zeros((len(f.points), traced.MANY), int), np.full((len(f.points), traced.MANY), np.inf)
        for j, (c, k, away, node, steps) in enumerate(f.beside):
            n, there = number(c, k, node)
            level[j, : len(k)], far[j, : len(k)] = n - steps, np.where(there, away, np.inf)
        way = one_sheet(level, far)
        on = np.flatnonzero(way >= 0)
        if len(on) < 2 * STAYS:
            continue
        ends = np.r_[0, np.flatnonzero(np.diff(level[on, way[on]])) + 1, len(on)]
        long = np.diff(ends)
        for a, b, at in zip(long, long[1:], ends[1:]):
            if min(a, b) >= STAYS:
                j = int(on[at - 1] if a >= b else on[at])
                c, k = f.beside[j][:2]
                out.append((i, c, int(k[way[j]]), float(f.points[j][0])))
        for a, b in zip(ends, ends[1:]):  # one in every 4 cm of a fibre that keeps its number
            for at in range(a + 2 * STAYS, b - 2 * STAYS, 4 * STAYS):
                j = int(on[at])
                c, k = f.beside[j][:2]
                calm.append((i, c, int(k[way[j]]), float(f.points[j][0])))
    lots = np.random.default_rng(seed)
    some, others = lots.permutation(len(out))[:most], lots.permutation(len(calm))[: most // 2]
    return len(out), [out[k] for k in sorted(some)], [calm[k] for k in sorted(others)]


def cells(v, mm, of=None):
    """Rows and columns of 1 mm: how many pieces have their middle in each. of: only these pieces"""
    side = int(2 * AROUND)
    r, c = (np.clip(np.floor(v[n] * mm).astype(int), 0, side - 1) for n in ("row", "col"))
    return np.bincount(r * side + c, None if of is None else of.astype(float), side * side).reshape(side, side)


def heights(before, after, mm, calm=None):
    """At which heights (1 mm each) has the sheet changed on one side of the place and not on the other? Answers these, those at which the
    half that stays can be used, and the side that has changed: 0 left, 1 right; or None. after["known"]: the pieces of which the
    unrolling before says anything. calm: a number for the lot, at a place where nothing should have changed: then 10 mm of the height at
    which this is so"""
    asked = cells(after, mm, after["known"])
    there, was = asked > 0, cells(before, mm) > 0
    share = cells(after, mm, after["known"] & ~np.isin(after["mine"], before["mine"])) / np.maximum(asked, 1)
    m, h = int(AROUND), int(HALF)
    halves = slice(m - h, m), slice(m, m + h)
    changed = np.array([(share[:, s] * there[:, s]).sum(1) / np.maximum(there[:, s].sum(1), 1) for s in halves])
    full = np.array([np.minimum(there[:, s].mean(1), was[:, s].mean(1)) for s in halves])
    if calm is not None:
        lots = np.random.default_rng(calm)
        side = int(lots.integers(2))
        same = (changed.max(0) <= SAME) & (full.min(0) >= THERE)
        begins = [i for i in range(len(same) - CALM + 1) if same[i : i + CALM].all()]
        if not begins:
            return None
        at = begins[int(lots.integers(len(begins)))]
        return (np.arange(len(same)) >= at) & (np.arange(len(same)) < at + CALM), same, side
    side = int(changed[1].sum() > changed[0].sum())
    stays = (changed[1 - side] <= SAME) & (full[1 - side] >= THERE)
    good = (changed[side] >= CHANGED) & (full[side] >= THERE) & stays
    return (good, stays, side) if good.sum() >= LEAST else None


def waves(ink, there, side, slope, mm):
    """The profile of one half, from top to bottom, along lines with this slope through the place: smoothed, less what is around it"""
    rows, m, h = len(ink), ink.shape[1] // 2, int(HALF / mm)
    x = np.arange(m - h, m) if side == 0 else np.arange(m, m + h)
    at = np.arange(rows)[:, None] + np.round(slope * (x + 0.5 - m)).astype(int)[None]
    inside = (at >= 0) & (at < rows)
    at = np.clip(at, 0, rows - 1)
    much, sheet = (ink[at, x] * inside).sum(1), (there[at, x] * inside).sum(1)
    kept = lambda sigma: gaussian_filter1d(much, sigma / mm) / np.maximum(gaussian_filter1d(sheet, sigma / mm), 0.05 * h)
    return kept(FINE) - kept(COARSE)


def fit(a, b, on_a, on_b, by=0):
    """How far two profiles go up and down together, b moved down by so many pixels: over the heights on_b, where a counts, too"""
    at = np.flatnonzero(on_b)
    to = at + by
    fine = (to >= 0) & (to < len(a))
    fine[fine] = on_a[to[fine]]
    if fine.sum() < 0.75 * len(at):
        return np.nan
    p, q = a[to[fine]], b[at[fine]]
    return float((p * q).sum() / max(np.sqrt((p * p).sum() * (q * q).sum()), 1e-9))


def judge(ink, there, good, stays, side, mm):
    """One view: the profiles of the half that stays and of the other one, and what they have in common"""
    at = np.minimum((np.arange(len(ink)) * mm).astype(int), len(good) - 1)
    good, stays = good[at], stays[at]
    slope = max(SLOPES, key=lambda s: waves(ink, there, 1 - side, s, mm)[stays].var())
    one, other = (waves(ink, there, s, slope, mm) for s in (1 - side, side))
    fits = np.array([fit(one, other, stays, good, s) for s in shifts(mm)])
    again = [fit(one, one, stays, stays, s) for s in range(int(REPEAT[0] / mm), int(REPEAT[1] / mm) + 1)]
    return dict(together=fit(one, other, stays, good), apart=float(shifts(mm)[np.nanargmax(fits)] * mm) if np.isfinite(fits).any() else np.nan,
                written=float(np.nanmax(again)) if np.isfinite(again).any() else 0.0, slope=float(slope)), (one, stays, other, good)


WORK = ()  # for at_place(): the views, the places, the numbers before the fibres and after them, mm of a pixel


def shifts(mm):
    return np.arange(-int(SHIFT / mm), int(SHIFT / mm) + 1)


def told(name, rows, chance):
    """What came out for the places of one unrolling, all of them and those with writing on the half that stays"""
    out = {}
    for what, some in (("all", rows), ("with writing", [q for q in rows if q["after"]["written"] >= SURE and q["before"]["written"] >= SURE])):
        if len(some) < 5:
            continue
        area, high = np.array([q["area"] for q in some]), np.array([q["height"] for q in some], float)
        t = np.array([[q[k]["together"] for k in ("before", "after")] for q in some])
        near = np.array([[abs(q[k]["apart"]) <= MEET for k in ("before", "after")] for q in some])
        mean = lambda v, d=slice(None): float((v[d] * high[d]).sum() / high[d].sum())
        rng, names = np.random.default_rng(0), np.unique(area)
        groups = [np.flatnonzero(area == n) for n in names]
        drawn = [np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))]) for _ in range(2000)]
        gain = [mean(t[:, 1] - t[:, 0], d) for d in drawn]
        more = [float(near[d, 1].mean() - near[d, 0].mean()) for d in drawn]
        r = out[what] = dict(places=len(some), areas=len(names), height=float(np.median(high)), together=[round(mean(t[:, k]), 3) for k in (0, 1)], gain=[round(mean(t[:, 1] - t[:, 0]), 3), *np.quantile(gain, (0.025, 0.975)).round(3).tolist()],
                             meet=near.sum(0).tolist(), meet_gain=[round(float(near[:, 1].mean() - near[:, 0].mean()), 3), *np.quantile(more, (0.025, 0.975)).round(3).tolist()])
        print(f"{name:34s} {what:13s} {r['places']:4d} places in {r['areas']:4d} areas, {r['height']:.0f} mm high (median); together {r['together'][0]:+.2f} -> {r['together'][1]:+.2f} (gain {r['gain'][0]:+.2f}, {r['gain'][1]:+.2f} to {r['gain'][2]:+.2f});"
              f" lines meet within {MEET:.0f} mm at {r['meet'][0]} -> {r['meet'][1]} ({100 * r['meet'][0] / len(some):.0f} -> {100 * r['meet'][1] / len(some):.0f} %)", flush=True)
    print(f"{'':34s} by chance: together {chance[0]:+.2f}, within {MEET:.0f} mm {100 * chance[1]:.0f} %", flush=True)
    return dict(out, chance=chance)


def by_chance(kept, mm, times=3000):
    """The half that stays of one place beside the new half of another"""
    rng, fits, near = np.random.default_rng(0), [], []
    for _ in range(times if len(kept) > 1 else 0):
        i, j = rng.choice(len(kept), 2, replace=False)
        q = np.array([fit(kept[i][0], kept[j][2], kept[i][1], kept[j][3], s) for s in shifts(mm)])
        if np.isfinite(q[len(q) // 2]):
            fits.append(q[len(q) // 2])
            near.append(abs(shifts(mm)[np.nanargmax(q)] * mm) <= MEET)
    return [round(float(np.mean(fits)), 3), round(float(np.mean(near)), 3)] if near else [0.0, 0.0]


def look(views, name, calm, place, before, after, mm):
    """One place: what the two views (Views.lie) of it have to say, and their profiles; or None if there is nothing to compare. calm: as for
    heights(). "area": 3 cm of height, an eighth of a turn of one winding. Places in it are not independent of each other"""
    found = heights(before, after, mm / BY, calm)
    if found is None:
        return None
    q = views.live.chunk(place[0])
    turn = float(views.last[q["node"][place[1]]]) + views.live.sense * (float(q["angle"][place[1]]) - views.live.cut) % 1
    row = dict(name=name, height=int(found[0].sum()), area=int(place[2] * views.live.unit // 30000) * 10000 + int(8 * turn) + 4000)
    for key, (ink, there) in zip(("before", "after"), views.pictures(place[2], before, after)):
        row[key], profiles = judge(ink, there, *found, mm)
    return row, profiles


def made_up(live, many, mm):
    """Switches of our own making: from one angle on, within 5 mm of height, all numbers of a run are one too high. Before: these. After:
    the true ones. The lines are drawn by the true ones, so afterwards they must meet, and before only by chance"""
    number, rng, out = np.array(live.number), np.random.default_rng(1), []
    views = Views(live, drawn=number)
    for _ in range(many):
        c = live.chunks[int(rng.integers(1, len(live.chunks) - 1))]
        q = live.chunk(c)
        k = int(rng.choice(q["good"]))
        z, angle = float(q["place"][k, 0]), float(q["angle"][k])
        wrong, tall = number.copy(), 5000 / live.unit
        for d in live.chunks:
            p = live.chunk(d)
            on = np.mod(p["angle"] - angle, 1)
            some = (np.abs(p["place"][:, 0] - z) < tall) & (on > 1e-6) & (on < 0.3)
            wrong[p["node"][some]] += 1
        before, after = views.lie((c, k, z), wrong), views.lie((c, k, z), number)
        if before and after:
            after["known"] = views.known(z, after, None)
            out.append(look(views, "made up", None, (c, k, z), before, after, mm))
    return [q for q in out if q]


def at_place(k):
    """The same for place k of WORK, in a process of its own"""
    views, places, first, last, mm = WORK
    name, calm, place, by = places[k]
    before, after = views.lie(place, first if by is None else last, by), views.lie(place, last)
    if not before or not after:
        return name, None
    return name, look(views, name, calm, place, before, dict(after, known=views.known(place[2], after, by)), mm)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres", nargs="?")
    ap.add_argument("--places", type=int, default=400, help="at most so many places of every unrolling")
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count(), help="processes that lay sheets flat")
    ap.add_argument("--made-up", type=int, metavar="N")
    ap.add_argument("--json")
    a = ap.parse_args()
    t0 = time.time()
    since = lambda: f"{(time.time() - t0) / 60:.0f} min"
    if a.made_up:
        live = tl_live.Numbered(a.run)
        mm = BY * tl_strip.STEP * live.unit / 1000
        found = made_up(live, a.made_up, mm)
        rows, out = [q for q, _ in found], dict(made_up=told("made up", [q for q, _ in found], by_chance([p for _, p in found], mm)))
    else:
        live = tl_live.Live(a.run)
        mm = BY * tl_strip.STEP * live.unit / 1000
        found = {called(f): f for f in fibres_in(a.fibres, live.about)}
        fibres = [f for f in (traced.Fibre(live, q) for q in found.values()) if len(f.points) > 1]
        traced.look_up(live, fibres)
        print(f"{len(fibres)} fibres, {sum(len(f.points) for f in fibres) / 2000:.1f} m; {since()}", flush=True)
        views, places, first = Views(live), [], np.array(live.number)
        for j, (name, number) in enumerate(traced.ways(live, [])):
            many, some, others = places_along(live, fibres, number, a.places)
            name, by = name if j else OURS, j - 1 if j else None
            places += [(name, None, tuple(q[1:]), by) for q in some] + [(name + CALMLY, n, tuple(q[1:]), by) for n, q in enumerate(others)]
            print(f"{name}: the number changes at {many} places along them that count; {len(some)} of them are looked at, and {len(others)} where it does not change; {since()}", flush=True)
        given, _ = traced.give(live, fibres, False)
        after = traced.changes("after all fibres", fibres, traced.ways(live, [])[0][1])
        views.last = last = np.array(live.number)
        live.close()
        views.drawn = last if a.rehearse else None
        places.sort(key=lambda p: p[2][2])  # from low to high: every process has a few bands of the height
        global WORK
        WORK = views, places, first, last, mm
        with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
            got = pool.map(at_place, range(len(places)), chunksize=max(1, -(-len(places) // (4 * a.jobs))))
        names = list(dict.fromkeys(name for name, _ in got))
        enough = {n: [sum(m == n and q is not None for m, q in got), sum(m == n for m, _ in got)] for n in names}
        print(f"places with {LEAST:.0f} mm of height or more to compare: " + ", ".join(f"{n} {v[0]} of {v[1]}" for n, v in enough.items()) + f"; {since()}", flush=True)
        rows = [q[0] for _, q in got if q]
        print(f"{'drawn lines' if a.rehearse else 'the ink'} on {len(rows)} places", flush=True)
        of = lambda some: ([q[0] for n, q in got if q and n in some], by_chance([q[1] for n, q in got if q and n in some], mm))
        out = {name: told(name, *of([name])) for name in names if enough[name][0]}
        for more in ("", CALMLY):
            out[OTHERS + more] = told(OTHERS + more, *of([n for n in names if n != OURS + more and n.endswith(CALMLY) == bool(more)]))
        out.update(given={k: v for k, v in given.items() if k != "course"}, left=after["changes"], enough=enough, rehearsal=a.rehearse)
    short = lambda q: [round(q[k], 2) for k in ("together", "apart", "written")]
    out["places"] = [[q["name"], q["height"], *short(q["before"]), *short(q["after"])] for q in rows]  # without saying where they are
    print("NUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
