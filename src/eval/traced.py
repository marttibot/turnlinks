#!/usr/bin/env python3
"""Fibres that people have traced, and the links between them, against the winding numbers of a run.  Part of TurnLinks, MIT licence.

    python3 traced.py RUN FIBRES [--other NAME=RUN ...] [--give] [--order traced|doubtful|random:1 [--every 20]] [--numbers] [--json OUT.json]

FIBRES is the file that VC3D's "Export Fibers" writes, or a folder with files of single fibres ("type": "vc3d_fiber"). The team
publishes those of its annotators at https://dl.ash2txt.org/other/annotators/. A fibre stays on its sheet, however often it goes
round. So along it the winding number may only change at the cut where the counting begins anew. Every fibre is followed over the
pieces of sheet, with a point every half millimetre (one_sheet() in tl_marks.py), and the places are counted where the number
changes although it must not: for the numbers of RUN, for the other unrollings that have been looked up in it
(turnlinks.py witness RUN NAME=FOLDER ... --look), and with --other for the numbers of other runs with the same pieces.
The links are asked as well: where two fibres meet, people have said in VC3D that both lie on one winding, or on two neighbours.
Has the other fibre the number that it should have, seen from the first?

--give: then the fibres go in as marks, one after the other, as in turnlinks.py live, and everything is asked again; then the
links, too.
--order: which fibre first? Those that were traced first (VC3D writes the time into their names), any, or those that pass by the
most doubtful places of the run (tl_live.py --places). --every N asks after every N of them how often the number still changes.
--numbers: PHerc0332 only. There the team has counted the windings through the whole scroll and has given numbers to most of
its fibres, in two parts, "train" and "held" (anchors.py). This asks how many points of a fibre have the right number, with one
constant free for the whole scroll. With --give only the fibres of the first part are given, with their numbers.
"""

import argparse
import glob
import json
import os
import re
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import tl_live
import vesdata
from tl_marks import called, follow_line, links, nearest, one_sheet, voxel
from tl_marks import fibre as line_of
from tl_marks import fibres as fibres_in

LONG = 20  # points: a fibre of 1 cm or more
MANY = 12  # pieces of sheet beside a point
NEAR = 1.5  # mm: a fibre passes by a place


class Fibre:
    """The points of a traced fibre on the detected sheet, and the pieces of sheet beside each of them (look_up)"""

    def __init__(self, live, found):
        self.name = called(found)
        um = voxel(found, vesdata.voxel_um(live.about))
        at, self.lift = line_of(found, um)
        at = (at[:, ::-1] + 0.5) * um / live.unit - 0.5
        self.points = at[(at[:, 0] >= live.about["z0"] + 2) & (at[:, 0] < live.about["z1"] - 2)]
        self.turn, self.level, self.part, self.beside = [], None, "", [None] * len(self.points)

    def follow(self, number):
        """number(chunk, pieces, their place in `number`): the numbers of pieces and whether there is one. Answers for every
        point the number of the sheet, without the steps at the cut; and which points lie on one"""
        level, far = np.zeros((len(self.points), MANY), int), np.full((len(self.points), MANY), np.inf)
        for j, (c, k, away, node, steps) in enumerate(self.beside):
            n, there = number(c, k, node)
            level[j, : len(k)], far[j, : len(k)] = n - steps, np.where(there, away, np.inf)
        way = one_sheet(level, far)
        on = np.flatnonzero(way >= 0)
        return level[on, way[on]], on


def look_up(live, fibres):
    """Moves the points of all fibres onto the detected sheet, and finds the pieces beside them: from low to high planes, so that
    every chunk of the run is read only once or twice"""
    rows = lambda: [(fibres[i], j) for _, i, j in sorted((float(p[0]), i, j) for i, f in enumerate(fibres) for j, p in enumerate(f.points))]
    for f, j in rows():
        f.points[j] = live.onto(f.points[j : j + 1], f.lift)[0]
    for f in fibres:
        f.turn = follow_line(live.angle(f.points))
    for f, j in rows():
        c, k, far = live.beside(f.points[j])
        q = live.chunk(c)
        off = q["angle"][k] - f.turn[j]
        f.beside[j] = (c, k, far, q["node"][k], live.steps(f.turn[j] + off - np.round(off)))


def ways(live, others):
    """The numbers to be asked: [(name, number())]"""
    known, kept = {}, {}

    def said(c):
        if c not in known:
            if len(known) > 200:
                known.clear()
            known[c] = np.asarray(live.said(c)).astype(int)
        return known[c]

    def labels(folder, c):
        if (folder, c) not in kept:
            if len(kept) > 200:
                kept.clear()
            kept[folder, c] = np.fromfile(f"{folder}/{c}.lab", np.int32).reshape(-1, 4)[:, 0]
        return kept[folder, c]

    out = [("this run", lambda c, k, node: (np.asarray(live.number[node]).astype(int), np.ones(len(k), bool)))]
    out += [(name, lambda c, k, node, j=j: (said(c)[k, j, 0], said(c)[k, j, 1] > 0)) for j, name in enumerate(live.names)]
    return out + [(name, lambda c, k, node, d=d: (labels(d, c)[k], np.ones(len(k), bool))) for name, d in others]


def changes(name, fibres, number):
    """How often does the number change along the fibres?"""
    rows = []
    for f in fibres:
        level, on = f.follow(number)
        rows.append((len(f.points), len(on), int((np.diff(level) != 0).sum())))
    points, on, change = np.array(rows).T
    long = points >= LONG
    row = dict(name=name, points=int(points.sum()), found=int(on.sum()), changes=int(change.sum()), whole=int((change[long] == 0).sum()), long=int(long.sum()))
    every = 0.5 * row["found"] / max(row["changes"], 1)
    print(f"{name:24s} {100 * row['found'] / row['points']:4.0f} % of the points on a sheet, {row['changes']:5d} changes, one in every {every:.0f} mm, {row['whole']} of {row['long']} long fibres without any", flush=True)
    return row


def meetings(name, fibres, number, live, there):
    """Do the numbers of two fibres fit each other where people have linked them? In per cent of the links where both have a number"""
    fibre, rows, seen = {f.name: f for f in fibres}, [], {}
    for one, place, other, place2, more in there:
        ends = []
        for f, p in ((fibre[one], place), (fibre[other], place2)):
            if f.name not in seen:
                level, on = f.follow(number)
                seen[f.name] = dict(zip(on.tolist(), level.tolist()))
            i = nearest(f.points, [j in seen[f.name] for j in range(len(f.points))], p)
            ends += [] if i is None else [(seen[f.name][i], f.turn[i])]
        if len(ends) == 2:  # the numbers of both without the steps at the cut, seen from the first, on the shorter way round
            (n, s), (m, t) = ends
            m += int((live.steps(np.array([t])) - live.steps(np.array([s + (t - s) - np.round(t - s)])))[0])
            rows.append((more, m - n - more))
    kind, off = np.array(rows).T
    out = dict(name=name, links=len(there), found=len(rows))
    for key, some in (("one winding", kind == 0), ("neighbours", kind == 1)):
        out[key] = [int((off[some] == 0).sum()), int(some.sum())]
    print(f"{name:24s}" + ";".join(f"  {k}: right at {out[k][0]} of {out[k][1]} links, {100 * out[k][0] / max(out[k][1], 1):.0f} %" for k in ("one winding", "neighbours")), flush=True)
    return out


def right(name, fibres, number):
    """How many points of the fibres that the team has numbered have the right number? The one constant comes from those of the first part"""
    off = [(f.part, f.follow(number)[0] - f.level) for f in fibres if f.level is not None]
    value, many = np.unique(np.concatenate([d for p, d in off if p == "train"]), return_counts=True)
    out = dict(name=name)
    for part in ("train", "held"):
        d = np.concatenate([d for p, d in off if p == part]) - value[many.argmax()]
        out[part] = [round(100 * float(x), 1) for x in ((d == 0).mean(), (np.abs(d) == 1).mean(), (np.abs(d) > 1).mean())] + [len(d)]
    print(f"{name:24s}" + ";".join(f"  {p}: right {out[p][0]} %, one off {out[p][1]} %, more {out[p][2]} % of {out[p][3]} points" for p in ("train", "held")), flush=True)
    return out


def begins_beside(x, known=None):
    """Our count and the team's begin at two sides of the core: by which part of a turn are they apart? From the points that somebody may know:
    those of fibres that are held back say nothing here, although it would change no whole number"""
    return np.angle(np.exp(2j * np.pi * (x if known is None or not known.any() else x[known])).mean()) / (2 * np.pi)


def numbered(live, fibres):
    """Gives the fibres of PHerc0332 the numbers that the team has counted"""
    import anchors
    import common as C

    p, winding, name = anchors.load()
    held = set()
    with open(C.cached(f"{anchors.BASE}anchors/anchors_held_records.json", f"{anchors.DATA}/anchors_held_records.json")) as f:
        held = {q["source_fiber"] for q in json.load(f)}
    angle = live.angle(p.astype(float))
    x = winding - live.sense * ((angle - live.cut) % 1)
    want = np.round(x - begins_beside(x, np.isin(name, [f.name for f in fibres if f.name not in held]))).astype(int)
    for f in fibres:
        some = np.flatnonzero(name == f.name)
        if not len(some) or not len(f.points):
            continue
        near = [int(np.linalg.norm(f.points - q, axis=1).argmin()) for q in p[some]]
        off = angle[some] - f.turn[near]
        level, many = np.unique(want[some] - live.steps(f.turn[near] + off - np.round(off)), return_counts=True)
        if many.max() > 0.6 * many.sum():
            f.level, f.part = int(level[many.argmax()]), "held" if f.name in held else "train"


def ordered(live, fibres, how):
    """The fibres in the order in which they are given"""
    if how == "traced":
        when = lambda f: (re.findall(r"\d{8}T\d+", f.name) or ["9"])[0]
        return sorted(fibres, key=when)
    rng = np.random.default_rng(int(how.split(":")[1]) if ":" in how else 0)
    some = [fibres[i] for i in rng.permutation(len(fibres))]
    if how != "doubtful":
        return some
    points, whose = np.concatenate([f.points for f in fibres]), np.repeat(np.arange(len(fibres)), [len(f.points) for f in fibres])
    tree, first = cKDTree(points), []
    for *place, _ in live.doubts(4000):  # at every place the fibre that passes closest, if it is not among the first ones yet
        near = np.array(tree.query_ball_point(place, NEAR * 1000 / live.unit), int)
        near = near[np.argsort(np.linalg.norm(points[near] - place, axis=1))]
        first += next(([i] for i in whose[near] if i not in first), [])
    return [fibres[i] for i in first] + [f for f in some if f not in [fibres[i] for i in first]]


def give(live, fibres, numbers, ask=None):
    """All fibres as marks; with numbers: only those of the first part, and each is counted against the one before. Answers what came
    of it, and where every fibre runs, for the links. ask: (after so many of them, what to ask then)"""
    times, busy, missed, steps, last, t0, lines, course = [], [], 0, 0, None, time.time(), {}, []  # busy: the times of those that changed a number
    for k, f in enumerate(fibres):
        if ask and k % ask[0] == 0:
            course.append((k, len(busy), sum(len(q.points) for q in fibres[:k]) / 2, ask[1](f"after {k}")["changes"]))
        if numbers and f.part != "train":
            continue
        answers = [live.mark(f.points, None, name=f.name, traced=True, seconds=300)]
        if answers[0] and not answers[0]["stopped"]:
            lines[f.name] = f.points, answers[0]["way"], answers[0]["hold"]
        if numbers and f.name in lines:
            _, way, hold = lines[f.name]
            on = np.flatnonzero(np.array(way) >= 0)
            j = int(on[len(on) // 2])
            here = f.points[j], f.level, f.turn[j], way[j], (*hold, j)
            if last:  # the sheets between the two, on the shorter way round; the two fibres are tied as wholes, like two that are linked
                count = here[1] - last[1] + int(live.steps(np.array([here[2]]))[0] - live.steps(np.array([last[2]]))[0])
                a, b = (live.angle(q[0][None])[0] for q in (last, here))
                count -= int(live.steps(np.array([a + (b - a) - np.round(b - a)]))[0] - live.steps(np.array([a]))[0])
                answers.append(live.mark([last[0], here[0]], [0, count], name=f.name, seconds=300, nodes=[last[3], here[3]], holds=[last[4], here[4]]))
            last = here
        for r in answers:
            if r and not r["stopped"]:
                times.append(r["all_seconds"])
                busy += [times[-1]] if r["changed"] > 0 else []
                missed, steps = missed + len(r["missed"]), steps + r["steps"]
    half, nine = np.percentile(busy or [0], (50, 90)).tolist()
    out = dict(marks=len(times), seconds=time.time() - t0, all_median=float(np.median(times)), all_longest=float(max(times)), changed=len(busy))
    out.update(changed_median=half, changed_nine_in_ten=nine, missed=missed, steps=steps, course=course)
    print(f"{len(times)} marks in {out['seconds']:.0f} s, {out['all_median']:.2f} s in the median, {out['all_longest']:.0f} s at most; {len(busy)} changed something"
          f" ({half:.2f} s in the median, nine in ten within {nine:.1f} s); {missed} of {steps} steps not kept", flush=True)
    return out, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("fibres", help="traced fibres from VC3D: the file with all of them, or a folder with files of single ones")
    ap.add_argument("--other", nargs="*", default=[], metavar="NAME=RUN")
    ap.add_argument("--give", action="store_true")
    ap.add_argument("--order", help="traced, doubtful or random:N (default: as in the file)")
    ap.add_argument("--every", type=int, help="with --give: ask after every so many fibres")
    ap.add_argument("--numbers", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    live = (tl_live.Live if a.give else tl_live.Numbered)(a.run)
    files = sorted(glob.glob(a.fibres + "/**/*.json", recursive=True)) if os.path.isdir(a.fibres) else [a.fibres]
    found = {called(f): f for file in files for f in fibres_in(file, live.about)}
    fibres = [f for f in (Fibre(live, q) for q in found.values()) if len(f.points) > 1]
    look_up(live, fibres)
    there = links([found[f.name] for f in fibres], vesdata.voxel_um(live.about), live.unit)
    print(f"{len(fibres)} fibres, {sum(len(f.points) for f in fibres) / 2000:.1f} m, {len(there)} links between them", flush=True)
    if a.numbers:
        numbered(live, fibres)
    ask, others = right if a.numbers else changes, [q.split("=", 1) for q in a.other]
    out = dict(fibres=len(fibres), before=[ask(name, fibres, number) for name, number in ways(live, others)])
    joined = bool(there) and not a.numbers
    if joined:
        out["links"] = [meetings(name, fibres, number, live, there) for name, number in ways(live, others)]
    if a.give:
        ours = ways(live, [])[0][1]
        some = ordered(live, fibres, a.order) if a.order else fibres
        out["given"], lines = give(live, some, a.numbers, a.every and (a.every, lambda name: ask(name, fibres, ours)))
        out["after"] = ask("after these marks", fibres, ours)
        if joined:
            out["links_after"] = [meetings("after these marks", fibres, ours, live, there)]
            t0 = time.time()
            answers = [r for r in (live.meet(*q, lines) for q in there if q[0] in lines and q[2] in lines) if r and not r["stopped"]]
            out["given_links"] = dict(marks=len(answers), seconds=time.time() - t0, changed=sum(r["changed"] > 0 for r in answers))
            print(f"{len(answers)} links in {time.time() - t0:.0f} s, {max(r['all_seconds'] for r in answers):.0f} s at most; {out['given_links']['changed']} changed something", flush=True)
            out["links_after"].append(meetings("and with the links", fibres, ours, live, there))
            out["after_links"] = ask("and with the links", fibres, ours)
        live.close()
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f)


if __name__ == "__main__":
    main()
