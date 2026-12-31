#!/usr/bin/env python3
"""Does the papyrus itself run on where a traced fibre has put a sheet right?  Part of TurnLinks, MIT licence.

    python3 grain_runs_on.py RUN FIBRES --json OUT.json [--places 400]
    python3 grain_runs_on.py RUN FIBRES --look     # only places where no number changes: which measure sees that a sheet runs on?

RUN is a solved scroll (turnlinks.py unpack), FIBRES as for traced.py. A fibre that a person has traced stays on one sheet. Where the
number under it changes, the unrolling goes over to another sheet there. So at these places people have said which sheet is the right
one, and what the papyrus says (runs_on.py) can be held against it.

1. Places: where the number changes along a fibre that keeps its number for 1 cm on either side. For the numbers of RUN, before any of
   the fibres, and for every other unrolling that has been looked up in it. (The same places as in lines_run_on.py.)
2. All fibres go in as marks, one after the other, as in `turnlinks.py live`.
3. The sheet around the place is laid flat as that unrolling has it and as TurnLinks has it now, and the papyrus is asked which of the
   two runs on. The traced fibres do not count, neither the one that led us here nor any other: 1 mm above and below each of them is
   left out. They run on because a person has followed them. What is compared is the papyrus between them.
The sheets beside it: the same with the next sheet inward and the next one outward, in our numbers.
Where nobody doubts: places along the fibres where the number does not change for 2 cm on either side.
"""

import argparse
import json
import multiprocessing
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import runs_on
import tl_live
import tl_strip
import traced
from lines_run_on import CALMLY, OTHERS, OURS, places_along
from tl_marks import called
from tl_marks import fibres as fibres_in

WORK = ()  # for at_place(): the views, the places, the numbers before the fibres and after them, the measures, mm of a pixel


def at_place(k):
    """Place k of WORK, in a process of its own"""
    views, places, first, last, measures, mm = WORK
    name, calm, place, by = places[k]
    before, after = views.lie(place, first if by is None else last, by), views.lie(place, last)
    if not before or not after:
        return name, None
    beside = [v for step in (-1, 1) if (v := views.beside(place, last, step))]
    said = runs_on.compare(views, place[2], after, before, calm, measures, mm, beside)
    q, um = views.live.chunk(place[0]), views.live.unit
    part, turn = views.live.sense * (float(q["angle"][place[1]]) - views.live.cut) % 1, int(views.last[q["node"][place[1]]])
    for v in said:
        if v:
            v[0].update(area=f"{int(place[2] * um // 30000)} {int(8 * part)} {turn // 5}", wide=f"{int(place[2] * um // 50000)} {int(4 * part)}")
    return name, said if any(said) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres")
    ap.add_argument("--places", type=int, default=400, help="at most so many places of every unrolling")
    ap.add_argument("--look", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count(), help="processes that lay sheets flat")
    ap.add_argument("--json")
    a = ap.parse_args()
    t0 = time.time()
    since = lambda: f"{(time.time() - t0) / 60:.0f} min"
    live = tl_live.Live(a.run)
    mm = runs_on.BY * tl_strip.STEP * live.unit / 1000
    found = {called(f): f for f in fibres_in(a.fibres, live.about)}
    fibres = [f for f in (traced.Fibre(live, q) for q in found.values()) if len(f.points) > 1]
    traced.look_up(live, fibres)
    print(f"{len(fibres)} fibres, {sum(len(f.points) for f in fibres) / 2000:.1f} m; {since()}", flush=True)
    views, places, first, given = runs_on.Views(live), [], np.array(live.number), {}
    views.traced = np.unique([int(node[np.argmin(far)]) for f in fibres for _, _, far, node, _ in f.beside if len(far)])
    for j, (name, number) in enumerate(traced.ways(live, [])):
        many, some, others = places_along(live, fibres, number, a.places)
        name, by = name if j else OURS, j - 1 if j else None
        places += [] if a.look else [(name, None, tuple(q[1:]), by) for q in some]
        places += [(name + CALMLY, n, tuple(q[1:]), by) for n, q in enumerate(others)]
        print(f"{name}: the number changes at {many} places along them that count; {len(some)} of them are looked at, and {len(others)} where it does not change; {since()}", flush=True)
    if not a.look:
        given, _ = traced.give(live, fibres, False)
        given.update(left=traced.changes("after all fibres", fibres, traced.ways(live, [])[0][1])["changes"])
    views.last = last = np.array(live.number)
    live.close()
    places.sort(key=lambda p: p[2][2])  # from low to high: every process has a few bands of the height
    global WORK
    measures = runs_on.TRIED if a.look else [runs_on.MEASURE, runs_on.PLAIN]
    WORK = views, places, first, last, measures, mm
    with multiprocessing.get_context("fork").Pool(a.jobs) as pool:
        got = pool.map(at_place, range(len(places)), chunksize=max(1, -(-len(places) // (16 * a.jobs))))
    if a.look:
        return runs_on.choose([q for _, q in got if q], measures, mm)
    names = list(dict.fromkeys(name for name, _ in got))
    enough = {n: [sum(m == n and q is not None for m, q in got), sum(m == n for m, _ in got)] for n in names}
    print("places that can be asked: " + ", ".join(f"{n} {v[0]} of {v[1]}" for n, v in enough.items()) + f"; {since()}", flush=True)

    def tell(what, some, i):
        q = [q[i] for n, q in got if q and n in some and q[i]]
        return runs_on.told(what, "TurnLinks after them", what.removesuffix(CALMLY), [v[0] for v in q], runs_on.by_chance([v[1] for v in q], mm, measures[i][-1]).mean(0))

    out = dict(measure=measures[0], given={k: v for k, v in given.items() if k != "course"}, enough=enough)
    for i, key in enumerate(("places", "plain")):
        print("The measure of the plan:" if not i else "For comparison, with one slope for all and nothing looked for up or down:", flush=True)
        told = {name: tell(name, [name], i) for name in names}
        for more in ("", CALMLY):
            told[OTHERS + more] = tell(OTHERS + more, [n for n in names if n != OURS + more and n.endswith(CALMLY) == bool(more)], i)
        if not i:
            out.update(told)
        out[key] = [[n, round(q[i][0]["left"], 1), q[i][0]["wide"], *(round(v, 3) for k in ("theirs", "ours") for v in q[i][0][k]), [[round(w, 2) for w in v] for v in q[i][0]["beside"]]] for n, q in got if q and q[i]]  # without saying where they are
    print("NUMBERS " + json.dumps(out), flush=True)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
