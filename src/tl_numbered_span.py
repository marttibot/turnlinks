#!/usr/bin/env python3
"""A few fibres with the number of their winding put the count of a whole scroll right.  Part of TurnLinks, MIT licence.

usage: tl_numbered.py SCROLL FIBRES [FIBRES ...] --choose 9 [--long 30] [--windings FOLDER]
       tl_numbered.py RUN NUMBERED [NUMBERED ...] [FIBRES] [--um 9.6] [--long 28] [--most 12]

Where an unrolling is wrong, it has mostly lost a winding or counted one twice, and everything outside of that place is off by one. A
fibre further out whose winding somebody knows says so. But as a mark of its own it only tears the sheet beside itself a little: that
costs less than to move all the others. So this takes all numbered fibres together, before they become marks. From the core outward: by
how much are the numbers of RUN off along each of them? Where that changes, a winding is missing or too many between the last fibre
before and the first one after. This is said all the way round the core and at every height, as somebody can say it in the page of
"turnlinks.py live" with the key O, and all numbers follow. A fibre that is off by itself, while those further in and further out agree
with each other, has left its sheet: it moves nothing. What does not make more of the given points right is taken back.

NUMBERED says which windings fibres lie on, counted through the whole scroll. Where the count begins does not matter. It can be
- a table (*.csv) with a row for every fibre: in the column "fibre" its name, and in "winding" the winding at the place x, y, z of this row (voxels
  of the scan; without a place: in the middle of the fibre). --choose writes such a table. The fibres themselves have to be in FIBRES, a store of
  VC3D or its export. Along the fibre the number goes on by itself. It is that of a closed winding, which is the same once round the scroll, and the
  next one begins where the run has its cut ("cut" in its configuration).
- records as the Vesuvius Challenge team makes them for its spiral fit of PHerc. 332 (anchors_train_records.json): a list of
  {"p": [x, y, z], "w_cont": 23.41, "source_fiber": "NAME"}. w_cont grows along the sheet, by one for every time round.
- point collections of VC3D whose winding numbers are absolute; each collection counts as one fibre. Whole numbers, which go up by one where
  the sheet passes an angle of 0 on its way outward, the side of the core towards x, as in the files of the team.
--um is the voxel size of the positions in the last two, if the file does not say it ("voxel_size_um") and it is not that of the surface level.
--long: so many millimetres of fibre have to say that a winding is missing (28; that is 60 points of the team, which lie 0.47 mm apart).
--most: so many windings are put right at most.

It writes RUN/marks_all_round.bin and changes nothing else. "turnlinks.py marks RUN FIBRES --rings NUMBERED" does this first, then takes in
the fibres and the numbers as marks, finds all numbers again with both and makes the surfaces. How few fibres are enough? docs/RESULTS.md, "How many fibres
does it take?", and src/eval/remake_0332.py --spread 9 --rings to ask it again.

--choose 9: which fibres is it worth to count the windings of? SCROLL is one of those whose closed windings are published (PHerc1451, PHercParis4
...; src/tl_at.py, which fetches them once), FIBRES what people have traced there: a store of VC3D (*.vcobj), its export or single files. Names
so many of them that are at least --long mm long: the two or three innermost and outermost, and the others spread evenly between. For
each: on which winding it lies by our count, its length in cm, and a place in its middle to go to in VC3D. Where somebody counts another
number there, put it into the first column, and empty this column where nobody has counted. Then the table is ready for --rings."""

import argparse
import heapq
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tl_at
import tl_live
import vesdata
from tl_live import LAYER
from tl_marks import called, fibre, fibres, numbered_in, voxel, wanted

SPANS, LOG, ASK = (), [], None
STEP = 12.0  # points: so many must agree that the count changes at a winding
LONG = 28.0  # mm of fibre: so much has to say that a winding is missing or too many all the way round, 60 points of the records of the team
FILE = "/marks_all_round.bin"  # of a run: relations that are said before any mark, tl_marks.py takes them in


def pieces(live, p, angle):
    """For many points: the piece of sheet under each (its place in live.number, -1 = none) and what its steps at the cut add"""
    node, add = np.full(len(p), -1), np.zeros(len(p), np.int64)
    chunk = np.array([live.chunks.index(live.near(z)) for z in np.unique(p[:, 0] // 24) * 24 + 12], int)
    which = chunk[np.searchsorted(np.unique(p[:, 0] // 24), p[:, 0] // 24)]
    for c in np.unique(which):
        q, i = live.chunk(live.chunks[c]), np.flatnonzero(which == c)
        d, k = q["tree"].query(p[i], k=10, distance_upper_bound=16)
        ok, k = np.isfinite(d), q["good"][np.where(np.isfinite(d), k, 0)]
        way = p[i][:, None] - q["place"][k]
        h = np.abs((way * q["normal"][k]).sum(2))
        cost = np.where(ok & (h < 2.2), h + 0.05 * np.sqrt(np.maximum((way * way).sum(2) - h * h, 0)), np.inf)
        best, row = cost.argmin(1), np.arange(len(i))
        good = np.isfinite(cost[row, best])
        k = k[row, best]
        off = q["angle"][k] - angle[i]
        node[i[good]] = q["node"][k[good]]
        add[i] = live.steps(angle[i] + off - np.round(off))
    return node, add


class Points:
    """Points with the number of their winding, each on the piece of sheet under it, and the number that this piece should have"""

    def __init__(self, live, p, winding, name):
        self.live, p = live, np.asarray(p, np.float32)
        angle = live.angle(p)
        self.node, _ = pieces(live, p, angle)
        ok = self.node >= 0
        self.at, self.angle, self.node, self.fibre = p[ok], angle[ok], self.node[ok], np.asarray(name)[ok]
        self.want = wanted(winding, angle, live)[ok]

    def off(self):
        return self.want - np.asarray(self.live.number)[self.node]

    def agree(self):
        """Share of the points with the right number; one constant for all is free"""
        return float(np.unique(self.off(), return_counts=True)[1].max() / len(self.at))

    def many(self, long=LONG):
        """How many of these points are so many millimetres of fibre? At least three"""
        step = [np.linalg.norm(np.diff(self.at[self.fibre == f], axis=0), axis=1) for f in np.unique(self.fibre)]
        step = np.concatenate(step)[np.concatenate(step) > 0] if step else []
        return max(3, round(long * 1000 / (float(np.median(step)) * self.live.unit))) if len(step) else 3

    def count(self, near, price=None):
        """What somebody finds who counts along these points: for every number of the run by how much it is off, with as few changes as
        pay. price: so many points have to say it"""
        n, off = np.asarray(self.live.number)[self.node[near]], self.off()[near]
        low, steps = n.min(), np.arange(off.min(), off.max() + 1)
        cost = np.zeros((n.max() - low + 1, len(steps)))
        for k, o in zip(n - low, off):
            cost[k] += steps != o
        price, best, back = price or max(STEP, 0.02 * len(near)), cost[0].copy(), []
        for row in cost[1:]:
            j = int(best.argmin())
            back.append(np.where(best <= best[j] + price, np.arange(len(steps)), j))
            best = np.minimum(best, best[j] + price) + row
        way = [int(best.argmin())]
        for b in reversed(back):
            way.append(int(b[way[-1]]))
        return low, steps[np.array(way[::-1])]


def along(live, points):
    """By how much most points of each fibre are off, and the fibres from the core outward"""
    n, off, usual, middle = np.asarray(live.number)[points.node], points.off(), {}, {}
    for f in np.unique(points.fibre):
        v, m = np.unique(off[points.fibre == f], return_counts=True)
        usual[f], middle[f] = int(v[m.argmax()]), float(np.median(n[points.fibre == f]))
    return usual, sorted(usual, key=middle.get)


def lone(order, usual, few=3, most=6, tries=600):
    """Fibres, fewer than that side by side, that are off by themselves: those further in and those further out agree with each other. They
    have left their sheet, or somebody has miscounted, and that is no reason to move all others. As few of them as possible. Mostly there is one
    way to explain the numbers like this, but where a winding is missing right beside such a fibre there can be two: [fibres of the one, of the other].
    Many fibres that contradict each other could be explained in more ways than anybody can try: then those nearest to the core go first"""
    def runs_without(out):
        runs = []
        for k, f in enumerate(order):
            if k not in out and runs and usual[order[runs[-1][-1]]] == usual[f]:
                runs[-1].append(k)
            elif k not in out:
                runs.append([k])
        value = [usual[order[q[0]]] for q in runs]
        return runs, [k for k in range(1, len(runs) - 1) if len(runs[k]) < few and value[k - 1] == value[k + 1]]

    ways, seen, todo = [], {()}, [(0, ())]
    while todo and len(ways) < most and tries and not (ways and todo[0][0] > len(ways[0])):
        out, tries = heapq.heappop(todo)[1], tries - 1  # the fewest left out first
        runs, off = runs_without(out)
        if not off:
            ways.append(out)
        sure = [k for k in off if min(len(runs[k - 1]), len(runs[k + 1])) >= few]  # its neighbours are too many to be wrong
        for some in [sure] if sure else [[k] for k in off]:  # else of two side by side either can be the one that is off
            more = tuple(sorted({*out, *(f for k in some for f in runs[k])}))
            if more not in seen:
                seen.add(more)
                heapq.heappush(todo, (len(more), more))
    while not ways:
        runs, off = runs_without(out)
        if off:
            out = (*out, *runs[off[0]])
        else:
            ways.append(out)
    return [[order[k] for k in sorted(q)] for q in ways]


def everywhere(live, points, p, q, every=96, span=None):
    """From the point p to the point q it is so many windings by the numbers that people have given. The same at every height of the
    scroll, as marks: two pieces of sheet with the numbers of these two, near the same side of the core, and that count"""
    n, m = (int(live.number[points.node[k]]) for k in (p, q))
    more, at, node, count = int(points.off()[q] - points.off()[p]), [], [], []
    near, step = lambda turn: np.abs(turn - np.round(turn)), lambda v: int(live.steps(np.array([v]))[0])
    for z in np.arange(int(live.chunks[0][1:]) * LAYER + every / 2, (int(live.chunks[-1][1:]) + live.layers) * LAYER, every):
        if span and not span[0] - every / 2 <= z <= span[1] + every / 2:
            continue
        c = live.chunk(live.near(z))
        k = np.flatnonzero((c["layer"] == int(z // LAYER)) & (c["support"] > 0.3))
        number, angle = np.asarray(live.number[c["node"][k]]), c["angle"][k]
        a, b = np.flatnonzero(number == n), np.flatnonzero(number == m)
        if len(a) and len(b):
            a = a[near(angle[a] - points.angle[p]).argmin()]
            b = b[near(angle[b] - angle[a]).argmin()]
            s, t = float(angle[a]), float(angle[b])  # on the shorter way round
            at += [c["place"][k[a]], c["place"][k[b]]]
            node += [int(c["node"][k[a]]), int(c["node"][k[b]])]
            count += [0, m - n + more - step(s + (t - s) - np.round(t - s)) + step(s)]
    return at, node, count


def steps(live, points, out, price):
    """Where the count changes from one fibre to the next, if these are left out, the one with the most points behind it first: [(so many points,
    the number at which it changes, the last point before, the first one after)]"""
    n, off, found = np.asarray(live.number)[points.node], points.off(), []
    near = np.flatnonzero(~np.isin(points.fibre, out))
    low, way = points.count(near, max(price, 0.02 * len(near)))
    for j in np.flatnonzero(np.diff(way)) + 1 + low:
        inner, outer = near[(n[near] < j) & (off[near] == way[j - low - 1])], near[(n[near] >= j) & (off[near] == way[j - low])]
        if len(inner) and len(outer):
            found.append((min(len(inner), len(outer)), int(j), int(inner[n[inner].argmax()]), int(outer[n[outer].argmin()])))
    return sorted(found, key=lambda q: -q[0])


def put(live, points, p, q, span=None):
    """Says all the way round how many windings lie between these two points, by their numbers: wishes alone, no ties. None, if no sheet has them"""
    at, node, count = everywhere(live, points, p, q, span=span)
    return live.mark(at, count, weight=1e-3, all_round=True, parts=[2] * (len(at) // 2), nodes=node) if at else None


def against(live, points, p, q):
    """How much speaks against this in the scan: by so much the least cost of all numbers would rise, for the length of the way round the core (there
    are as many pieces of sheet inside of it as its square)"""
    r = put(live, points, p, q)
    if not r:
        return np.inf
    live.undo()
    return r["cost"] / np.sqrt(max(1, len(live.number) - r["moved"]))


def few(live, points, most=12, price=60):
    """Takes all numbered fibres together, from the core outward: by how much are the numbers of the run off along each of them? Where
    that changes, with at least so many points behind it, a winding is missing or too many between the last fibre before and the first one
    after, and this is said all the way round and at every height. Not for fibres that are off by themselves (lone). If there are two ways to
    explain the numbers, the one with fewer such places, else the one against which less speaks in the scan. What does not make more of the points
    right is taken back"""
    said, vain, name = [], set(), points.fibre
    while len(points.at) and len(said) < most:
        usual, order = along(live, points)
        ways = [steps(live, points, out, price) for out in lone(order, usual)]
        ways = [found for found in ways if len(found) == min(map(len, ways))]  # those that need the fewest places; it may be none
        ways = [q for q in ([v for v in found if (name[v[2]], name[v[3]]) not in vain] for found in ways) if q]
        if not ways:
            break
        same = [q for q in ways[0] if all(q[1:] in [v[1:] for v in found] for found in ways)]  # whichever fibres are left out
        one = same[0] if same else ways[0][0] if len(ways) == 1 else min((found[0] for found in ways), key=lambda q: against(live, points, *q[2:]))
        _, j, p, q = one
        off, before, r = points.off(), points.agree(), put(live, points, p, q)
        if r and SPANS:
            n = None
            live_right, asked_ = points.agree(), ASK() if ASK else None
            live.undo()
            n, o = np.asarray(live.number)[points.node], points.off()
            outer = points.at[(n >= j) & (o == o[q]), 0]
            ways2 = {"every": (live_right, None, asked_)}
            for name2, span in (("here", (points.at[q, 0],) * 2), ("mid", (float(np.median(outer)),) * 2), ("span", tuple(np.percentile(outer, [5, 95])))):
                if name2 not in SPANS:
                    continue
                r2 = put(live, points, p, q, span)
                if r2:
                    ways2[name2] = (points.agree(), span, ASK() if ASK else None)
                    live.undo()
            best = max(ways2, key=lambda k: (round(ways2[k][0], 4), k == "every"))
            LOG.append((j, int(off[q] - off[p]), best, {k: (round(100 * v[0], 1), v[2]) for k, v in ways2.items()}))
            r = put(live, points, p, q, ways2[best][1])
        if r and points.agree() > before:
            said.append(dict(winding=j, between=[str(name[p]), str(name[q])], more=int(off[q] - off[p]), changed=int(r["changed"]), right=[round(100 * before, 1), round(100 * points.agree(), 1)]))
        else:
            vain.add((name[p], name[q]))
            if r:
                live.undo()
    return said


def first(run, points, most=12, price=None, long=LONG):
    """few() on a finished run, which stays as it is. points(live): the numbered points. price: so many of them have to say that a winding is
    missing (default: as many as make so many mm of fibre). The relations go into the FILE of the run"""
    live = tl_live.Live(run)
    points = points(live)
    price = int(price or points.many(long))
    about = dict(points=len(points.at), fibres=len(np.unique(points.fibre)), price=price, innermost=live.innermost)
    said = few(live, points, most, price)
    about["right"] = round(100 * points.agree(), 1) if len(points.at) else 0
    n = np.sort(np.asarray(live.number)[points.node])
    about["sees"] = [int(n[price - 1]), int(n[-price])] if len(n) >= 2 * price else None  # with fewer points further in, or further out, nobody would find it
    usual, order = along(live, points)
    alone, *others = lone(order, usual)
    about["either"], last, about["alone"] = [[str(f) for f in order if f in q and not all(f in v for v in (alone, *others))] for q in (alone, *others) if others], 0, []
    for f in order:
        last = last if f in alone else usual[f]
        about["alone"] += [[str(f), usual[f] - last]] * (f in alone and all(f in q for q in others))  # whose numbers the others contradict
    some = [r for m, r in zip(live.marks, live.relations) if m]
    live.close()
    if os.path.exists(run + FILE):
        os.remove(run + FILE)
    if some:
        np.concatenate(some).tofile(run + FILE)
    return said, about


def from_files(files, um=None, more=()):
    """points(live) of these files. more: files in which the fibres of a table may be"""
    def points(live):
        some = [(np.zeros((0, 3), np.float32), np.zeros(0), np.zeros(0, str)), *(numbered_in(f, um or live.unit, live.unit, live.angle, live, [*files, *more]) for f in files)]
        return Points(live, *(np.concatenate([q[k] for q in some]) for k in range(3)))

    return points


def tell(said, about):
    """In words"""
    if not about["points"]:
        return print("  no point that says which winding of the whole scroll it lies on is on a sheet of this run", flush=True)
    print(f"  {about['points']} numbered points of {about['fibres']} fibres on the sheets of this run; {about['price']} have to say that a winding is missing or too many", flush=True)
    for q in said:
        many, (inner, outer) = abs(q["more"]), q["between"]
        what = f"{many} winding{'s' * (many > 1)} {'missing' if q['more'] > 0 else 'too many'} at winding {q['winding'] - about['innermost'] + 1}"
        where = f"between {inner} and {outer}" if inner != outer else f"on the way along {inner}"
        print(f"  {what}, {where}: said all the way round, {q['changed']} numbers follow, {q['right'][0]} -> {q['right'][1]} % of the points are right", flush=True)
    if said:
        beside = list(dict.fromkeys(f for q in said for f in q["between"]))
        print(f"  no other fibre can contradict one that lies right beside such a place. To be sure, count again: {', '.join(beside)}", flush=True)
    for name, more in about["alone"]:
        print(f"  {name}: its number is {abs(more)} too {'high' if more > 0 else 'low'}, if those further in and further out are right. Count there again, or give another fibre beside it; as it is, it holds only right beside this one", flush=True)
    if about["either"]:
        print(f"  either {', or '.join(' and '.join(q) for q in about['either'])} must be wrong: count these again", flush=True)
    if not about["sees"]:
        return print("  that is too little: give more fibres, or longer ones, spread from the core to the rim", flush=True)
    low, high = (n - about["innermost"] + 1 for n in about["sees"])
    print(f"  what is wrong between winding {low} and winding {high} can be found with them; for the rest give a fibre further in, or further out", flush=True)
    if not said:
        print(f"  no winding is missing or too many between them ({about['right']} % of the points are right)", flush=True)


def chosen(winding, many, seed=0, near=1.5):
    """So many names out of {name: winding}, from the core to the rim, as somebody would choose them who has to count for each. The three
    innermost and the three outermost (two of fewer than twelve): what is wrong further in, or further out, than all that are given nobody
    can find, and one alone may have left its sheet. For the rest as many evenly spaced windings between these, and for each a name at
    random among those that lie within 1.5 windings of it, else the nearest"""
    left = dict(sorted(winding.items()))
    order, ends, rng = sorted(left, key=left.get), 3 if many >= 12 else 2, np.random.default_rng(seed)
    if len(order) <= many:
        return sorted(order)
    some, rest = order[:ends] + order[-ends:], many - 2 * ends
    low, high = left[order[ends - 1]], left[order[-ends]]
    for f in some:
        del left[f]
    for w in low + (np.arange(rest) + 1) / (rest + 1) * (high - low):
        mixed = rng.permutation(list(left)).tolist()
        far = np.abs([left[f] - w for f in mixed])
        some.append(mixed[int(np.flatnonzero(far <= max(near, far.min()))[0])])
        del left[some[-1]]
    return sorted(some)


def choose(scroll, files, many, long=30.0, within=250.0):
    """Fibres whose windings are worth counting: [(name, winding, length in mm, x, y, z in the middle, voxels of the scan)] from the core outward.
    scroll: a tl_at.Scroll. A fibre that somebody has traced runs along one sheet, whether our windings follow it or not. So they only say
    about how far out it lies: the winding next to most of it, up to so many um away, and that at the place. Only fibres that are so many mm long"""
    scan, rows, found = vesdata.voxel_um(scroll.about), {}, {called(f): f for file in files for f in fibres(file, scroll.about)}
    lines = {k: (fibre(f, voxel(f, scan))[0] + 0.5) * voxel(f, scan) / scan - 0.5 for k, f in found.items()}
    lines = {k: p for k, p in lines.items() if 0.5 * (len(p) - 1) >= long}
    if not lines:
        return []
    said, first = scroll.at(np.concatenate(list(lines.values())), within=within), 0
    for name, p in lines.items():
        winding, turns, way = (said[k][first : first + len(p)] for k in ("winding", "turns", "way"))
        first += len(p)
        if np.isfinite(winding).mean() > 0.2:
            sheet = np.round(turns - np.unwrap(2 * np.pi * way) / (2 * np.pi))  # the same all along one of our windings, and its way on behind the cut
            value, points = np.unique(sheet[np.isfinite(sheet)], return_counts=True)
            most = np.flatnonzero(sheet == value[points.argmax()])
            j = int(most[np.abs(most - len(p) / 2).argmin()])
            rows[name] = float(np.nanmedian(winding)), float(winding[j]), 0.5 * (len(p) - 1), *np.round(p[j]).astype(int).tolist()
    return sorted(((k, *rows[k][1:]) for k in chosen({k: r[0] for k, r in rows.items()}, many)), key=lambda q: q[1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("numbered", nargs="+")
    ap.add_argument("--um", type=float, help="voxel size of the positions of points (default: that of the surface level)")
    ap.add_argument("--long", type=float, default=LONG, help="so many mm of fibre have to say that a winding is missing or too many")
    ap.add_argument("--most", type=int, default=12)
    ap.add_argument("--choose", type=int, metavar="N", help="name N traced fibres whose windings are worth counting")
    ap.add_argument("--windings", metavar="FOLDER", help="with --choose: other closed windings than the published ones")
    a = ap.parse_args()
    if a.choose:
        scroll = tl_at.Scroll(a.run, a.windings)
        print("winding,cm,x,y,z,fibre")
        for name, winding, long, *place in choose(scroll, a.numbered, a.choose, max(a.long, 30)):
            print(f"{winding:.0f},{long / 10:.1f},{','.join(map(str, place))},{name}", flush=True)
        return tl_at.say(f"The places x, y, z are voxels of volume {scroll.volume}: open this one in VC3D. The windings are ours. Count them there, and empty those that you have not counted.")
    tell(*first(os.path.abspath(a.run), from_files(a.numbered, a.um), a.most, long=a.long))


if __name__ == "__main__":
    main()
