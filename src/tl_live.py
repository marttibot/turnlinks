#!/usr/bin/env python3
"""Set a mark, and all winding numbers follow at once.  Part of TurnLinks, MIT licence.

usage: tl_live.py RUN [--marks MARKS.json ...] [--watch STORE|FILE.json|FOLDER] [--vc3d] [--um 9.6] [--port 8770] [--no-browser] [--fresh]
       tl_live.py RUN --marks MARKS.json ... --write [--um 9.6]
       tl_live.py RUN --try MARKS.json [--um 9.6]
       tl_live.py RUN --suggest 400
       tl_live.py RUN --places PLACES.json [--most 200] [--um 2.4]

RUN is a finished run, also a slab of a scroll. The solver keeps the solved problem in memory and shows a page in the
browser: a plane of the scan with every piece of sheet in the colour of its winding. Where the numbers are wrong, click on
the sheets one after the other from the core outward (or on places that lie on one sheet), and press Enter. The solver
finds the exact minimum of the cost with this mark, for the whole run, and only visits what lies around the change. So
this takes milliseconds to a second, also on a whole scroll.

- Point collections of VC3D can be loaded (--marks) and are saved (RUN/live/marks.json, in voxels of --um). With --watch
  FILE the marks are set in VC3D itself: whenever the file is saved, the collections that are new or changed are taken in.
  Fibres that are traced in VC3D are marks, too, and so are the links that people set between them: --watch STORE takes them in
  while one traces, from the object store in which VC3D keeps them (tl_store.py): a file (*.vcobj), or the address of one that a
  server keeps for several people (ssh://NAME@HOST:PORT, as it is pasted in VC3D). It is only read. --watch FILE does the same
  with the file that "Export Fibers" writes, whenever it is written again, --watch FOLDER with a folder of single fibres.
- --vc3d needs no page and no name of a store: it asks a VC3D that was started with --agent-bridge on this computer for its fibres,
  and shows the sheet that a new fibre has changed in VC3D itself (tl_vc3d.py).
- "Finish" writes the numbers of the run and RUN/marks_points.npy for the surfaces. --write does this at once, without a
  page. Ctrl-C ends without writing (exit code 3). The marks stay in RUN/live/marks.json, and the next session begins with
  them. --fresh begins without them.
- The sheet that the page shows laid flat can be saved as a surface for VC3D (S, tl_segment.py): RUN/live/surfaces.
- --try takes the collections of a file one by one, without a page, and tells how long each took. It changes nothing.
- --suggest N looks for corrections by itself, if other unrollings of the scroll have been looked up (tl_witness.py --look). At
  the N most doubtful places it takes the sheet over from every unrolling that has more of it, looks at what follows, and takes
  the mark away again. What makes the sheet more whole and does not tear others goes to RUN/live/suggestions.json, and the
  page shows one after the other (P): T takes it, P goes on. So a person only says yes or no. Before these come the rings in
  which another unrolling counts a winding more or fewer all the way round (tl_counts.py), as questions with places to count at.
- --places FILE writes the most doubtful places as points for VC3D, the heaviest first: there a traced fibre helps most. A place
  goes to VC3D and back through the clipboard, too: C in the page copies it for the field "Focus", and Ctrl + V in the page
  goes to a place that was copied there.
- A count that holds all the way round the core moves everything outside of it (O in the page; "all_round": true in the metadata
  of a collection, or a name that ends with "all round"). Count at several sides of the core before you say so.
"""

import argparse
import base64
import glob
import http.server
import json
import os
import queue
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from collections import OrderedDict
from contextlib import contextmanager

import cv2
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tl_links
import tl_parts
import tl_store
import tl_vc3d
import tl_witness
import vesdata
from tl_marks import BESIDE, HEIGHT, LINK, OURS, RECORD, SURE, WIDER, called, collections, fibres, follow_line, heaviest_link, keep_unmarked, links, nearest, one_sheet, own_depth, points_file, reach, set_by_people, set_points, sign, voxel, way_of

PULL = 24000.0  # of all wishes on one side of a winding that comes in all the way round, in weights of the strongest link
LIGHT = 12.0  # weight of the points of a traced fibre, in weights of the strongest link, as in tl_marks.py: nobody has looked at each of them. A mark that is set here weighs SURE
AROUND = 0.6  # mm: a mark also holds the pieces of the same sheet within this distance
LAYER = 24  # planes in one layer of windows
INNER = 8  # windings next to the core
WIDE = 8  # windings on either side of a count that holds all the way round: these are asked to stay or to come along
MUCH = 0.03  # of all pieces of sheet: a fibre that moves more than this is named, so that somebody looks at it
RUNG, APART = 4, 64  # layers: such a count, said at two heights, is asked in every fourth layer between them, if they are at most 29 mm apart
ACROSS, DOT, CUTS = 0.8, 0.05, 12  # mm: so far to either side the sheet is drawn across a fibre, so far apart are its points; at so many of the points that were set last
ROUGH = 0.3  # mm: the rough sheet runs so far from the piece that was clicked. Then it is worth a look where the others lie
NEXT = 0.15  # mm: so far beside a sheet the next one lies
NONE = -(2**15)  # no number
TILE = 512


class Numbered:
    """A finished run to look at: its pieces of sheet and their numbers, of all chunks or of those around a plane"""

    def __init__(self, run, around=None):
        """around: a plane, and so many mm above and below it"""
        self.run, self.folder = os.path.abspath(run), os.path.abspath(run) + "/live"
        with open(self.run + "/run.json") as f:
            self.about = json.load(f)
        self.unit = vesdata.voxel_um(self.about) * 2 ** vesdata.ct_level(self.about)
        self.layers, self.chunks = self.about.get("chunk_layers", 8), self.about["chunks"]
        if around:
            z, planes = around[0], around[1] * 1000 / self.unit + LAYER
            self.chunks = [c for c in self.chunks if z - planes < (int(c[1:]) + self.layers + 1) * LAYER and int(c[1:]) * LAYER < z + planes]
        self.names = tl_witness.names(self.about)  # other unrollings that have been looked up
        self.pull, self.light = PULL * heaviest_link(self.run), LIGHT * heaviest_link(self.run)
        self.core = np.array([[c[0], c[-2], c[-1]] for c in self.about["core"]], float)
        self.sense, self.cut, self.reach = self.about["chirality"], float(self.about.get("cut", 0)) / 360, reach(self.about)
        self.kept, self.marks, self.relations, self.lock, self.room = OrderedDict(), [], [], threading.RLock(), 4
        self.plane_links, self.news, self.line = (None, None), dict(turn=0), None
        self.flat = None  # the sheet that the page shows laid flat
        self.load()

    def load(self):
        parts = [np.fromfile(f"{self.run}/{c}.lab", np.int32).reshape(-1, 4)[:, 0] for c in self.chunks]
        self.first = dict(zip(self.chunks, np.r_[0, np.cumsum([len(p) for p in parts])].tolist()))
        self.number = np.concatenate(parts) if parts else np.zeros(0, np.int32)

    def ids(self, c):
        """Where the pieces of a chunk stand in `number`"""
        return self.first[c] + np.arange(os.path.getsize(f"{self.run}/{c}.lab") // 16, dtype=np.int32)

    # ---- pieces of sheet
    def pieces(self, c):
        """The table of one chunk, and where its pieces lie"""
        s = np.fromfile(f"{self.run}/{c}.sl", np.float32).reshape(-1, 14)
        place = s[:, 2:5].copy()
        return s, dict(place=place, angle=self.angle(place), layer=s[:, 0].astype(int), node=self.ids(c))

    def links(self, c):
        """The clear links of one chunk, and what is needed to compare the numbers of their ends"""
        links = np.fromfile(f"{self.run}/{c}.wrel", np.int32).reshape(-1, 3)
        weight = links[:, 2].view(np.float32)
        some = weight > 0.2
        return dict(self.pieces(c)[1], links=links[some, :2].copy(), weight=weight[some].copy())

    def chunk(self, c):
        """The pieces of one chunk; the last ones that were asked for are kept"""
        with self.lock:
            if c in self.kept:
                self.kept.move_to_end(c)
                return self.kept[c]
            s, q = self.pieces(c)
            side = np.fromfile(f"{self.run}/{c}.lab", np.int32).reshape(-1, 4)[:, 1:2]
            normal = s[:, 5:8] / np.linalg.norm(s[:, 5:8], axis=1, keepdims=True) * side
            good = np.flatnonzero(s[:, 9] > 0.15)
            self.kept[c] = dict(q, normal=normal.astype(np.float32), good=good, tree=cKDTree(q["place"][good], balanced_tree=False, compact_nodes=False), support=s[:, 9].copy())
            while len(self.kept) > self.room:
                self.kept.popitem(last=False)
            return self.kept[c]

    @contextmanager
    def along(self, many=64):
        """While a long line is worked in, the chunks on its way stay in memory: it is gone along several times"""
        with self.lock:
            self.room, before = max(self.room, many), self.room
            try:
                yield
            finally:
                self.room = before
                while len(self.kept) > self.room:
                    self.kept.popitem(last=False)

    def lately(self):
        """What the last answer of a live session has changed: places in `number`, and the numbers that they had before"""
        return np.zeros((2, 0), np.int32)

    def said(self, c):
        """What the other unrollings say about every piece of a chunk: its number there, and how sure that is"""
        return tl_witness.said(self.run, c, self.about)

    def angle(self, p):
        """Angle round the core in turns, without the whole ones"""
        x = p[:, 2] - np.interp(p[:, 0], self.core[:, 0], self.core[:, 1])
        y = p[:, 1] - np.interp(p[:, 0], self.core[:, 0], self.core[:, 2])
        return np.arctan2(y, x) / (2 * np.pi)

    def steps(self, angle):
        return self.sense * np.floor(angle - self.cut).astype(np.int64)

    def near(self, z):
        """The chunk that holds a plane best"""
        middle = [(int(c[1:]) + self.layers / 2) * LAYER for c in self.chunks]
        return self.chunks[int(np.argmin([abs(m - z) for m in middle]))]

    def beside(self, point, lift=0.0, high=HEIGHT):
        """The pieces of sheet at a point: the chunk, the pieces, and how far the point lies from the middle of each, in voxels; a
        little is added for what lies beside it. lift: so far outside of its sheet the point is expected"""
        c = self.near(point[0])
        q = self.chunk(c)
        d, k = q["tree"].query(point, k=min(12, len(q["good"])), distance_upper_bound=BESIDE + 2)
        k = q["good"][k[np.isfinite(d)]]
        if not len(k):
            return c, k, np.zeros(0)
        way = point - q["place"][k]
        h = (way * q["normal"][k]).sum(1)
        beside, h = np.sqrt(np.maximum((way * way).sum(1) - h * h, 0)), np.abs(h - lift)
        good = h < high
        return c, k[good], (h + 0.05 * beside)[good]

    def under(self, point, lift=0.0, high=HEIGHT):
        """The piece of sheet under a point: (chunk, piece) or None"""
        c, k, cost = self.beside(point, lift, high)
        return (c, int(k[cost.argmin()])) if len(k) else None

    def along_line(self, points):
        """The angle along a line of points, and what lies beside each. Kept for the last line: a fibre is asked before and after its mark"""
        if self.line is None or not np.array_equal(self.line[0], points):
            self.line = np.array(points), follow_line(self.angle(points)), [self.beside(p, high=self.reach) for p in points]
        return self.line[1:]

    def follow(self, points):
        """The same for a line of points along one sheet, half a millimetre from one to the next, as a traced fibre has them"""
        there = []
        for t, (c, k, cost) in zip(*self.along_line(points)):
            q = self.chunk(c)
            off = q["angle"][k] - t
            there.append((c, k, cost, np.asarray(self.number[q["node"][k]]) - self.steps(t + off - np.round(off))))
        level, cost = np.zeros((len(points), 12), int), np.full((len(points), 12), np.inf)
        for j, (_, k, far, number) in enumerate(there):
            level[j, : len(k)], cost[j, : len(k)] = number, far
        return [(c, int(k[i])) if i >= 0 else None for (c, k, _, _), i in zip(there, one_sheet(level, cost, self.reach))]

    def parts(self, points):
        """Where the number of the sheet under such a line changes although it must not: [point before, point, by how much]"""
        out, last, was = [], None, None
        for j, (t, found) in enumerate(zip(self.along_line(points)[0], self.follow(points))):
            if found is None:
                continue
            q, off = self.chunk(found[0]), self.chunk(found[0])["angle"][found[1]] - t
            now = int(self.number[q["node"][found[1]]]) - int(self.steps(t + off - np.round(off)))
            if was not in (None, now):
                out.append([last, j, now - was])
            last, was = j, now
        return out

    def slip(self, points):
        """The place to look at on such a line: where the number of its sheet changes although it must not, else its middle"""
        points = np.asarray(points, float)
        return points[next((j for _, j, _ in self.parts(points)), len(points) // 2)].tolist()

    def depth(self, points, usual):
        """How far outside of the detected surface this traced fibre runs: own_depth() in tl_marks.py"""
        height, beside = np.zeros((len(points), WIDER[0])), np.full((len(points), WIDER[0]), np.inf)
        with self.along():
            for j, p in enumerate(points):
                q = self.chunk(self.near(p[0]))
                d, k = q["tree"].query(p, k=min(WIDER[0], len(q["good"])), distance_upper_bound=WIDER[1])
                k = q["good"][k[np.isfinite(d)]]
                way = p - q["place"][k]
                height[j, : len(k)] = (way * q["normal"][k]).sum(1)
                beside[j, : len(k)] = np.sqrt(np.maximum((way * way).sum(1) - height[j, : len(k)] ** 2, 0))
        return own_depth(height, beside, usual)

    def fibre_onto(self, points, usual):
        """The points of a traced fibre, moved onto its sheet from the height at which it runs"""
        return self.onto(points, self.depth(points, usual))

    def onto(self, points, lift):
        """Points that lie so far outside of their sheet, moved onto it"""
        out = np.array(points, float)
        with self.along():
            for p in out:
                found, way = self.under(p, lift), np.array([0, p[1] - np.interp(p[0], self.core[:, 0], self.core[:, 2]), p[2] - np.interp(p[0], self.core[:, 0], self.core[:, 1])])
                p -= lift * (self.chunk(found[0])["normal"][found[1]] if found else way / max(np.linalg.norm(way), 1e-3))
        return out

    def around(self, c, i, radius):
        """Pieces of the same sheet around one, by the numbers as they are now"""
        q = self.chunk(c)
        k = q["good"][q["tree"].query_ball_point(q["place"][i], radius, return_sorted=True)]
        off = np.abs((q["place"][k] - q["place"][i]) @ q["normal"][i])
        n, turn = np.asarray(self.number[q["node"][k]]), q["angle"][k] - q["angle"][i]
        sheet = n - self.steps(q["angle"][i] + turn - np.round(turn))
        same = sheet == self.number[q["node"][i]] - self.steps(q["angle"][i : i + 1])[0]
        return k[(off < 3 + 0.08 * radius) & same]


class Live(Numbered):
    """A finished run whose numbers follow every mark at once."""

    def __init__(self, run, threads=1):
        self.threads = threads
        super().__init__(run)

    def load(self):
        """Starts the solver, which goes on from the solved state of the run"""
        for name, value in self.about.get("settings", {}).items():  # of this scroll, from its configuration
            os.environ.setdefault(name, str(value))
        begin = tl_parts.begin(self.run)
        if begin is None:
            sys.exit(f"{self.run} has no state of a solve in one piece. Number the run first: turnlinks.py run CONFIG {self.run} --stages label --redo")
        os.makedirs(self.folder, exist_ok=True)
        env = dict(os.environ, OMP_NUM_THREADS=str(self.threads), START=begin, LIVE=self.folder)
        for name in ("MARKS", "KEEP", "CHECKPOINT", "INIT"):
            env.pop(name, None)
        if os.path.exists(self.run + "/marks.bin"):  # marks that "turnlinks.py marks" has taken in count further
            env["MARKS"] = self.run + "/marks.bin"
        command = [HERE + "/tl_label", self.run + "/solve.cfg", self.folder + "/solve.json"]
        command += [f"{self.run}/{c}" for c in self.chunks]
        self.solver = subprocess.Popen(command, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True)  # Ctrl-C is for us alone
        line = self.solver.stdout.readline()
        if not line:
            sys.exit("the solver ended")
        self.ready = json.loads(line)
        self.number = np.memmap(self.folder + "/numbers", np.int32, "r")
        self.innermost = self.began = int(np.percentile(self.number[:: max(1, len(self.number) // 100000)], 0.1))
        self.inner = np.flatnonzero(self.number < self.began + INNER)
        self.inner_was, self.shift = np.array(self.number[self.inner]), 0

    def ids(self, c):
        return np.fromfile(f"{self.folder}/{c}.id", np.int32)

    # ---- marks
    def mark(self, points, numbers=None, weight=None, name="", source="", most=0, seconds=0, all_round=False, parts=None, nodes=None, traced=False, holds=None):
        """points: z y x in voxels of the run, in the order in which they were set. numbers: of their sheets, up to one level
        for all; None = all lie on one sheet. Answers what has changed, or None if fewer than two points lie on a sheet.
        "steps": so many counts from one point to the next; "missed": those that the numbers do not follow, although they were
        asked to: [first point, second point, wanted, what the numbers say]. nodes: the pieces that were clicked on, by their place
        in `number` (-1 = not known); else the piece under every point is taken.
        most, seconds: a mark that raises the cost by more than this (in weights of a link), or whose search takes longer, is not
        set, and the answer says "stopped". all_round: this count holds all the way round the core (see go_along). parts: so many
        points belong to the first line of this mark, so many to the second ...: the same said at several heights, in one search.
        traced: the points are those of a fibre that was traced, one every half millimetre. Nobody has looked at each of them, so it is
        followed from piece to piece (one_sheet in tl_marks.py), and a point that seems to lie on the next sheet is left out. "way" in
        the answer: the piece at every point, by its place in `number`, -1 = none; "hold": what ties the fibre together (to_one).
        holds: the two points lie on two such fibres, and this is their "hold": then they are tied to each other as wholes."""
        t0, weight = time.time(), weight or (self.light if traced else SURE)
        with self.along() if traced else self.lock:
            points, firm, said, lost, first, at, pairs = np.array(points, float), [], [], 0, 0, [], []
            wanted = np.zeros(len(points), int) if numbers is None else np.round(np.asarray(numbers, float)).astype(int)
            for many in parts or [len(points)]:
                line, some = points[first : first + many], wanted[first : first + many]
                turn, groups, first = follow_line(self.angle(line)), [], first + many
                under = self.follow(line) if traced else map(self.under, line)
                for j, (found, t, w) in enumerate(zip(under, turn, some), first - many):  # for every point the pieces of its sheet
                    # around it: chunk, piece, the number that it should have (up to one level for all)
                    if nodes is not None and nodes[j] >= 0:
                        found = self.clicked(points, j, int(nodes[j]), found)
                    if found is None:
                        lost += 1
                        continue
                    c, i = found
                    a, near = self.chunk(c)["angle"], self.around(c, i, AROUND * 1000 / self.unit)
                    near = [i, *near[near != i]]
                    groups.append([(c, int(k), int(w + self.steps(t + (a[k] - t) - np.round(a[k] - t)))) for k in near])
                    at.append((j, w, groups[-1][0][2], int(self.chunk(c)["node"][i])))
                if len(groups) < 2:
                    continue
                pairs += list(zip(at[-len(groups) :], at[1 - len(groups) :]))
                if traced:
                    firm += self.to_one(groups)
                elif holds and len(groups) == 2:  # not at this place, where a link that contradicts the scan would tear one of them
                    firm += [tuple((*hub[:2], g[0][2] - wants[j] + hub[2]) for g, (hub, wants, j) in zip(groups, holds))] * LINK
                else:  # every group hangs together, and every piece on one of the next group
                    firm += [(g[0], e) for g in groups for e in g[1:]]
                    firm += [(g[i % len(g)], h[i % len(h)]) for g, h in zip(groups, groups[1:]) for i in range(max(len(g), len(h)))]
                said.append([g[0] for g in groups])
            if not firm:
                return None
            r = np.array([(int(c[1:]), i, int(d[1:]), k, w - v, weight) for (c, i, v), (d, k, w) in firm], RECORD)
            along = np.concatenate([r[:0], *(self.go_along(q) for q in (said + self.between(said) if all_round else []))])
            before = np.array(self.number) if len(along) else None
            for t in (*r, *along):
                self.solver.stdin.write("+ " + " ".join(str(v) for v in t) + "\n")
            answer = self.named(self.ask(f"go {most} {seconds}", len(firm)))
            if answer["stopped"]:
                return dict(answer, all_seconds=time.time() - t0)
            self.relations.append(np.concatenate([r, along]))
            numbers = None if numbers is None else [float(v) for v in numbers]
            self.marks.append(dict(points=points.tolist(), numbers=numbers, name=name, source=source, all_round=bool(all_round), parts=parts, traced=traced))
            torn = self.parts(points) if traced else []  # while the tables on its way are here
        about = dict(mark=len(self.marks) - 1, ties=len(firm), lost=lost, all_seconds=time.time() - t0, steps=len(pairs), missed=[])
        off = {q[0]: int(self.number[q[3]]) - q[2] for q in at}
        for p, q in pairs if not traced else []:
            if off[q[0]] != off[p[0]]:
                about["missed"].append([p[0], q[0], int(q[1] - p[1]), int(q[1] - p[1] + off[q[0]] - off[p[0]])])
        if traced:
            about["missed"] = [[i, j, 0, by] for i, j, by in torn]  # and not every single piece that stays with another sheet
            about["way"] = [-1] * len(points)
            for j, _, _, node in at:
                about["way"][j] = node
            about["hold"] = firm[0][0], {j: w for j, _, w, _ in at}
        if len(along) and answer["changed"]:
            about["planes"] = self.extent(before)
        return dict(answer, **about, along=len(along))

    def to_one(self, groups):
        """The pieces of a fibre, each tied to one of them, in its middle, that has the number of most of the others. So the fibre keeps
        together: from piece to piece, two marks that contradict each other would tear it at its weakest place (tie() in tl_marks.py)"""
        once = {}
        for g in groups:
            for c, k, w in g:
                once.setdefault((c, k), w)
        all_ = [(c, k, w) for (c, k), w in once.items()]
        level = np.array([int(self.number[self.chunk(c)["node"][k]]) - w for c, k, w in all_])
        place = np.array([self.chunk(c)["place"][k] for c, k, _ in all_], float)
        value, count = np.unique(level, return_counts=True)
        usual = np.flatnonzero(level == value[count.argmax()])
        hub = usual[np.linalg.norm(place[usual] - np.median(place[usual], axis=0), axis=1).argmin()]
        return [(all_[hub], e) for j, e in enumerate(all_) if j != hub] or [(all_[hub], all_[hub])]  # a fibre on one piece only

    def meet(self, one, place, other, there, more, lines, source=""):
        """A link that somebody has set in VC3D between two traced fibres (links() in tl_marks.py), as a mark: at these two places both
        lie on one winding, or the other one so many further out. lines: of every fibre by its name the points, and the "way" and the
        "hold" of its own mark (None: it was taken in by "turnlinks.py marks"): so each end is tied to where the fibre runs, not to the
        nearest sheet. None: one of the two is on no sheet there"""
        points, nodes, holds = [], [], []
        for name, p in ((one, place), (other, there)):
            line, way, hold = lines[name]
            i = nearest(line, [k >= 0 for k in way], p)
            if i is None:
                return None
            points.append(line[i])
            nodes.append(way[i])
            holds.append(hold and (*hold, i))
        return self.mark(points, [0, more] if more else None, name=f"{one} and {other}", source=source, nodes=nodes, holds=holds if all(holds) else None)

    def clicked(self, points, j, node, found):
        """The piece that somebody has clicked on: (chunk, piece). If the one under the point has another number, the point moves
        to the middle of the piece, so that it is found again when the mark comes from a file"""
        c = self.near(points[j, 0])
        q = self.chunk(c)
        i = np.flatnonzero(q["node"] == node)
        if not len(i):
            return found
        here = (c, int(i[0]))
        if found is None or not self.together(here, found):
            place = q["place"][here[1]]
            again = self.under(place)
            if again is not None and self.together(here, again):
                points[j] = place
        return here

    def together(self, one, other):
        """Do two pieces close to each other have the same number, over the cut as well?"""
        (a, i), (b, j) = one, other
        a, b = self.chunk(a), self.chunk(b)
        s, t = a["angle"][i], b["angle"][j]
        t = s + (t - s) - np.round(t - s)
        return int(self.number[a["node"][i]]) - self.steps(np.array([s]))[0] == int(self.number[b["node"][j]]) - self.steps(np.array([t]))[0]

    def lately(self):
        file = self.folder + "/changed"
        v = np.fromfile(file, np.int32).reshape(-1, 2) if os.path.exists(file) else np.zeros((0, 2), np.int32)
        return v[np.argsort(v[:, 0], kind="stable")].T

    def extent(self, before):
        """Between which planes numbers have changed, by chunks, all but 1 % of them at either end"""
        other = before + self.shift != self.number
        many = np.array([np.count_nonzero(other[i[i >= 0]]) for i in (self.ids(c) for c in self.chunks)])
        there = np.flatnonzero((np.cumsum(many) > 0.01 * many.sum()) & (np.cumsum(many) - many < 0.99 * many.sum()))
        return [int(self.chunks[there[0]][1:]) * LAYER, (int(self.chunks[there[-1]][1:]) + self.layers) * LAYER]

    def go_along(self, points):
        """For a count that holds all the way round. points: (chunk, piece, the number that it should have). Between two of them
        there is a winding more, or fewer, than the numbers say. Then every piece of this layer that lies on one of the next windings
        outside of the second wants to move by as much, and every piece on one of the next windings inside of the first wants to stay.
        These are light wishes: together they are heavier than what holds the wrong count, but one of them gives way to a later
        mark. What lies further away hangs on these windings and follows by itself; so several such counts in one scroll do not
        speak against each other. How far this goes up and down the scroll, and where between the two sheets the winding goes in,
        is left to the solver."""
        c = points[0][0]
        q = self.chunk(c)
        k = np.flatnonzero((q["layer"] == q["layer"][points[0][1]]) & (q["support"] > 0.12))
        now, wish = np.asarray(self.number[q["node"][k]]).astype(int), np.zeros(len(k), int)
        asked, free = np.zeros(len(k), bool), np.zeros(len(k), bool)
        at = [(int(self.number[self.chunk(d)["node"][i]]), w) for d, i, w in points]
        for (n, w), (m, v) in zip(at, at[1:]):
            more = (v - w) - (m - n)
            if more and m > n:
                wish[now >= m] += more
                asked |= (now > n - WIDE) & (now <= n) | (now >= m) & (now < m + WIDE)
                free |= (now > n) & (now < m)  # nobody knows between which of these the winding comes in
        asked &= ~free
        k, now, wish = k[asked], now[asked], wish[asked]
        if not wish.any() or wish.all():
            return np.zeros(0, RECORD)
        inside, weight = wish == 0, np.zeros(len(k))
        for some in (inside, ~inside):  # both sides pull with the same force
            weight[some] = min(self.pull / some.sum(), SURE)
        r, ground = np.zeros(len(k), RECORD), points[0]
        r["chunk_a"], r["a"], r["chunk_b"], r["b"] = int(c[1:]), ground[1], int(c[1:]), k
        r["d"], r["weight"] = now + wish - at[0][0], weight
        return r[k != ground[1]]

    def between(self, said):
        """What somebody says of two heights, all the way round and of about the same winding, is asked between them as well: every
        few layers, at the pieces with the same numbers that lie nearest to the straight way from the one place to the other. Nobody has
        looked there, so these are wishes, and no ties. said: for every height the pieces under its points, as for go_along()"""
        lines, out = [], []
        for at in said:
            there = [(self.chunk(c), i, w) for c, i, w in at]
            lines.append([(int(q["layer"][i]), *map(float, q["place"][i][1:]), int(self.number[q["node"][i]]), w) for q, i, w in there])
        more = lambda line: [q[4] - p[4] - (q[3] - p[3]) for p, q in zip(line, line[1:])]
        lines.sort(key=lambda line: line[0][0])
        for a, b in zip(lines, lines[1:]):
            low, high = a[0][0], b[0][0]
            if len(a) != len(b) or more(a) != more(b) or not any(more(a)) or abs(a[0][3] - b[0][3]) > 3 or not 0 < high - low <= APART:
                continue
            for layer in range(low + RUNG, high - RUNG // 2, RUNG):
                t, c, at = (layer - low) / (high - low), self.near((layer + 0.5) * LAYER), []
                q = self.chunk(c)
                k = np.flatnonzero((q["layer"] == layer) & (q["support"] > 0.12))
                number, place = np.asarray(self.number[q["node"][k]]), q["place"][k]
                for p, r, (*_, n, w) in zip(a, b, a if t < 0.5 else b):
                    some = np.flatnonzero(number == n)
                    if not len(some):
                        break
                    far = ((place[some, 1:] - [p[1] + (r[1] - p[1]) * t, p[2] + (r[2] - p[2]) * t]) ** 2).sum(1)
                    at.append((c, int(k[some[far.argmin()]]), w))
                if len(at) == len(a):
                    out.append(at)
        return out

    def undo(self, k=None):
        """Takes a mark away again, the last one if none is named"""
        with self.lock:
            there = [i for i, m in enumerate(self.marks) if m]
            k = there[-1] if k is None and there else k
            if k not in there:
                return None
            self.marks[k] = self.relations[k] = None
            return dict(self.named(self.ask(f"- {k}")), mark=k)

    def loosen(self, first, many):
        """These relations of RUN/marks.bin do not count any more: they are those of a mark that "turnlinks.py marks" has taken in"""
        with self.lock:
            return self.named(self.ask(f"x {first} {many}"))

    def named(self, answer):
        """The solver knows differences only, and moves the smaller side. On the page the windings are counted from the core: if nearly
        all pieces next to it have moved by one, then it is everything else that has another number. "first": what the innermost
        winding is called in `number` now; "moved": so many pieces have another number, counted from there"""
        now = np.asarray(self.number[self.inner]) - self.inner_was
        step, many = np.unique(now, return_counts=True)
        was = self.innermost
        if len(now) and many.max() > 0.9 * len(now):
            self.innermost = self.began + int(step[many.argmax()])
        self.shift, moved = self.innermost - was, answer["changed"]
        if self.shift:
            node, before = self.lately()
            moved = len(self.number) - int(np.count_nonzero(np.asarray(self.number)[node] - before == self.shift))
        return dict(answer, first=self.innermost, moved=moved)

    def effect(self, points, look=dict, seconds=8):
        """What a mark "one sheet" on these points would do: it is set, looked at (look() answers a dict) and taken away at once"""
        with self.lock:
            file = self.folder + "/changed"
            kept = open(file, "rb").read() if os.path.exists(file) else b""
            answer = self.mark(points, None, seconds=seconds)
            if answer and not answer["stopped"]:
                answer.update(look())
                self.undo(answer["mark"])
            with open(file, "wb") as f:  # what the last mark has changed is still known
                f.write(kept)
            return answer

    def ask(self, line, firm=None):
        """firm: so many of the relations of the mark are its own, the others are wishes"""
        self.solver.stdin.write(line + "\n")
        self.solver.stdin.flush()
        answer = json.loads(self.solver.stdout.readline())
        many = len(answer["broken"])
        answer["broken"] = many if firm is None else sum(k < firm for k in answer["broken"])
        answer["not_along"] = many - answer["broken"]
        return answer

    def quit(self):
        """Gives up the mark that is being searched for, from another thread"""
        self.solver.stdin.write("stop\n")
        self.solver.stdin.flush()

    def save(self, file, um=None):
        """All marks as point collections of VC3D, in voxels of um (default: those of the run)"""
        um, out = um or self.unit, {}
        f = self.unit / um
        for i, m in enumerate(self.marks):
            first = 0
            for j, many in enumerate(m["parts"] or [len(m["points"])] if m else []):  # every line of a mark is a collection of its own
                p = [[(v + 0.5) * f - 0.5 for v in q[::-1]] for q in m["points"][first : first + many]]
                w = m["numbers"][first : first + many] if m["numbers"] else [None] * many
                first += many
                points = {str(k + 1): dict(p=q, wind_a=v, creation_time=0) for k, (q, v) in enumerate(zip(p, w))}
                about = dict(metadata=dict(winding_is_absolute=False, source=m["source"]), color=[1, 0.8, 0.2])
                for way in ("all_round", "traced"):
                    if m[way]:
                        about["metadata"][way] = True
                if m["parts"]:
                    about["metadata"]["part_of"] = m["name"] or f"live{i + 1}"
                out[str(len(out) + 1)] = dict(about, name=(m["name"] or f"live{i + 1}") + (f", {j + 1}" if m["parts"] else ""), points=points)
        with open(file + ".part", "w") as f:
            json.dump(points_file(out, um, self.about), f)
        os.replace(file + ".part", file)
        return len(out)

    def close(self, write=False):
        """Ends the solver. write: the numbers go to the .lab files of the run, those without marks stay in RUN/unmarked"""
        with self.lock:
            if write:
                keep_unmarked(self.run)
            self.solver.stdin.write("write\n" if write else "quit\n")
            self.solver.stdin.flush()
            code = self.solver.wait()
            if write and code == 0:
                os.replace(self.folder + "/solve.json", self.run + "/solve.json")
                tl_parts.note(self.run + "/solve.json", f"in one piece, then {sum(m is not None for m in self.marks)} marks, one after the other")
            return code

    # ---- for the page
    def cut_by(self, z):
        """The pieces that a plane cuts: chunk, its table, which of them"""
        c = self.near(z)
        q = self.chunk(c)
        return c, q, np.flatnonzero((q["layer"] == int(z // LAYER)) & (q["support"] > 0.12))

    def others(self, z, by):
        """The numbers that another unrolling gives to them, NONE where it has no surface"""
        c, _, k = self.cut_by(z)
        said = self.said(c)[k, by].astype(np.int32)
        return np.where(said[:, 1] > 0, said[:, 0], NONE)

    def before(self, z):
        """The numbers that they had before the last answer"""
        _, q, k = self.cut_by(z)
        node, (place, old) = q["node"][k], self.lately()
        out = np.asarray(self.number)[node].astype(np.int32)
        if len(place):
            at = np.minimum(np.searchsorted(place, node), len(place) - 1)
            out = np.where(place[at] == node, old[at], out)
        return out

    def plane(self, z):
        """All pieces that a plane cuts: x, y, half their length along the sheet (x, y), and their place in `number`"""
        _, q, k = self.cut_by(z)
        if not len(k):
            return np.zeros((0, 4), np.float32), np.zeros(0, np.int32)
        p, n = q["place"][k], q["normal"][k]
        flat = np.maximum((n[:, 1:] ** 2).sum(1), 0.05)
        at = p[:, 1:] - n[:, 1:] * ((z - p[:, 0]) * n[:, 0] / flat)[:, None]  # where the sheet meets the plane
        half = 13 / np.maximum(np.abs(n[:, 1:]).max(1) / np.sqrt(flat), 0.7)
        way = np.stack([-n[:, 1], n[:, 2]], 1) / np.sqrt(flat)[:, None] * half[:, None]  # x, y
        return np.concatenate([at[:, ::-1], way], 1).astype(np.float32), q["node"][k]

    def apart(self, q, a, b, number):
        """Do the two ends of these links have different numbers, over the cut as well? And the step of the cut at the other end"""
        off = q["angle"][b] - q["angle"][a]
        there = self.steps(q["angle"][a] + off - np.round(off))
        return number[q["node"][a]] - self.steps(q["angle"][a]) != number[q["node"][b]] - there, there

    def breaks(self, c, z=None):
        """Links along a sheet whose two ends have different numbers: their middle, z y x, and their weight"""
        if z is not None and self.plane_links[0] != c:  # those of the plane that the page shows are kept
            self.plane_links = c, self.links(c)
        q = self.links(c) if z is None else self.plane_links[1]
        a, b, w = q["links"][:, 0], q["links"][:, 1], q["weight"]
        if z is not None:
            some = (q["layer"][a] == int(z // LAYER)) & (q["layer"][b] == int(z // LAYER))
            a, b, w = a[some], b[some], w[some]
        bad, there = self.apart(q, a, b, np.asarray(self.number))
        return self.rows(c, q, a[bad], b[bad], w[bad], there[bad], z is None)

    def rows(self, c, q, a, b, w, there, asked):
        """The middle of links and their weight. asked: what do the other unrollings say? The more of them have one sheet here, the
        more it counts"""
        if asked and self.names:
            said = self.said(c).astype(np.int32)
            k, sure = said[..., 0], said[..., 1] / 1000
            one = k[a] - self.steps(q["angle"][a])[:, None] == k[b] - there[:, None]
            w = w * (0.2 + (one * np.minimum(sure[a], sure[b])).sum(1))
        return np.c_[(q["place"][a] + q["place"][b]) / 2, w].astype(np.float32)

    def doubts(self, most=400):
        """Places where many neighbouring pieces of one sheet have two numbers, the heaviest first: [z, y, x, weight]"""
        return heaviest([self.breaks(c) for c in self.chunks], most)

    def tears(self, most=30):
        """Where the last answer has torn a sheet: such places again, but only of links whose ends had one number before"""
        return heaviest(self.torn(), most)

    def torn(self):
        """These links, chunk by chunk: their middle, z y x, and their weight"""
        node, before = self.lately()
        now, rows = np.array(self.number), []
        old, other = now.copy(), np.zeros(len(now), bool)
        old[node], other[node] = before, True
        for c in self.chunks:
            i = self.ids(c)
            if not other[i[i >= 0]].any():
                continue
            q = self.links(c)
            a, b = q["links"].T
            some = np.flatnonzero(other[q["node"][a]] | other[q["node"][b]])
            a, b, w = a[some], b[some], q["weight"][some]
            bad, there = self.apart(q, a, b, now)
            bad &= ~self.apart(q, a, b, old)[0]
            rows.append(self.rows(c, q, a[bad], b[bad], w[bad], there[bad], True))
        return rows


def heaviest(rows, most, cell=60.0):
    """The cells where most of the weight lies, no two of them close together: [z, y, x, weight]. rows: tables z y x weight"""
    rows = np.concatenate([*rows, np.zeros((0, 4), np.float32)])
    if not len(rows):
        return []
    key, back = np.unique((rows[:, :3] // cell).astype(np.int64), axis=0, return_inverse=True)
    back = back.ravel()
    heavy = np.bincount(back, rows[:, 3])
    middle = np.stack([np.bincount(back, rows[:, i] * rows[:, 3]) for i in range(3)], 1) / heavy[:, None]
    out = []
    for i in np.argsort(-heavy):
        if all(np.abs(middle[i] - o[:3]).max() > 1.5 * cell for o in out):
            out.append([*middle[i], heavy[i]])
        if len(out) == most:
            break
    return out


class Written(Live):
    """The numbers as they are written in a run, without a solver: enough to list the doubtful places"""

    load, ids = Numbered.load, Numbered.ids

    def close(self, write=False):
        return 0


class Scan:
    """Tiles of the CT as JPEG. Blocks of the scan stay in memory, so the next planes come at once"""

    def __init__(self, about, folder):
        self.url, self.level, _ = vesdata.sources(about)
        self.um = vesdata.voxel_um(about) * 2**self.level  # of a voxel of the run
        self.arrays, self.blocks, self.lock, self.folder = {}, OrderedDict(), threading.Lock(), folder + "/tiles"
        os.makedirs(self.folder, exist_ok=True)

    def array(self, n):
        if n not in self.arrays:
            self.arrays[n] = vesdata.level(self.url, n, threads=max(4, os.cpu_count()))
        return self.arrays[n]

    def levels(self):
        """The steps of coarseness that the scan has, seen from the run: 1 = half as fine, -1 = twice as fine"""
        have, size = [], self.array(self.level).shape[2]
        for k in (3, 2, 1, 0, -1, -2, -3):
            try:
                there = self.array(self.level + k).shape[2] if self.level + k >= 0 else 0
            except (OSError, ValueError, KeyError, TypeError, AttributeError, SystemExit):
                continue
            if abs(there * 2.0**k / size - 1) < 0.02:  # a store without this level may answer with the nearest one
                have.append(k)
        return have

    def tile(self, coarser, z, row, column):
        """coarser: levels above that of the run (-2 = four times finer); z: plane of the run"""
        n = self.level + coarser
        name = f"{self.folder}/{coarser}_{z}_{row}_{column}.jpg"
        if os.path.exists(name):
            with open(name, "rb") as f:
                return f.read()
        a = self.array(n)
        plane = int(np.clip(round((z + 0.5) / 2.0**coarser - 0.5), 0, a.shape[0] - 1))
        deep, low = 32, plane // 32 * 32
        key = (n, low, row, column)
        with self.lock:
            block = self.blocks.get(key)
        if block is None:
            box = [slice(low, min(low + deep, a.shape[0]))] + [slice(TILE * i, min(TILE * (i + 1), s)) for i, s in zip((row, column), a.shape[1:])]
            if row < 0 or column < 0 or any(b.start >= b.stop for b in box):
                return None
            block = np.asarray(a[tuple(box)])
            with self.lock:
                self.blocks[key] = block
                while len(self.blocks) > 16:
                    self.blocks.popitem(last=False)
        picture = block[plane - low]
        full = np.zeros((TILE, TILE), np.uint8)
        full[: picture.shape[0], : picture.shape[1]] = picture
        data = cv2.imencode(".jpg", full, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
        with open(name + f".{threading.get_ident()}", "wb") as f:
            f.write(data)
        os.replace(name + f".{threading.get_ident()}", name)
        return data


def suggest(live, most, more=0.04, few=12, torn=100, cost=1500):
    """Takes sheets over from the other unrollings at the most doubtful places, each by itself and only for a moment. Answers those
    that make the sheet more whole and tear at most `torn` more links along other sheets, the best first: place, whose sheet, how
    much of it is there now, in the other unrolling, and after the take, the change of the torn links, and how many numbers change.
    What raises the cost of the whole by more than `cost` is given up at once: that takes the longest and was never good.
    They are places to look at, not answers: docs/RESULTS.md says how often they are right"""
    import tl_strip

    high = (live.about["z1"] - live.about["z0"] + LAYER) * live.unit / 2000
    strips, out, t0 = tl_strip.Strips(live, wide=45, high=min(6, high)), [], time.time()
    places = live.doubts(most)
    for i, (z, y, x, _) in enumerate(places):
        found, best = live.under(np.array([z, y, x])), None
        whole = strips.whole(*found, float(z)) if found else []
        for by in range(len(live.names) if whole and whole[0] is not None else 0):
            if (whole[by + 1] or 0) < whole[0] + more:
                continue
            points = strips.taken(*found, float(z), by)
            r = live.mark(points, None, most=cost, seconds=60) if len(points) >= few else None
            if not r or r["stopped"]:
                continue
            after = strips.whole(*found, float(z))[0] or 0
            live.undo()
            if r["changed"] and r["torn"] < torn and after > whole[0] and (best is None or r["torn"] < best["torn"]):
                best = dict(place=[float(z), float(y), float(x)], by=by, name=live.names[by], now=whole[0], there=whole[by + 1], after=after, torn=r["torn"], changed=r["changed"])
        if best:
            out.append(best)
        if i % 25 == 24 or i == len(places) - 1:
            print(f"  {i + 1} of {len(places)} doubtful places, {len(out)} suggestions, {time.time() - t0:.0f} s", flush=True)
    return sorted(out, key=lambda q: q["torn"])


def counts(live, most=8, seconds=180):
    """Where other unrollings count a winding more or fewer all the way round (tl_counts.py), as questions for the page: places to count
    at, and how many numbers would change if they were right. They say nothing about who is right"""
    import tl_counts

    out = []
    for q in tl_counts.questions(live)[:most]:
        places, lines = tl_counts.places(live, q), tl_counts.heights(live, q)
        if not places or not lines:
            continue
        r = answer(live, q["more"], lines, seconds=seconds)
        if r and not r["stopped"]:
            live.undo()
        change = {k: r[k] for k in ("changed", "torn")} if r and not r["stopped"] else {}
        out.append(dict(names=q["names"], more=q["more"], planes=q["planes"], places=places, heights=lines, **change))
        print(f"  {' and '.join(q['names'])}: {q['more']:+d}, planes {q['planes'][0]} to {q['planes'][1]}, {len(places)} places to count at", *([f"{change['changed']:,} numbers would change"] if change else []), flush=True)
    return out


def places(live, file, most, um):
    """The most doubtful places as points for VC3D, the heaviest first: there a traced fibre helps most. Answers how many"""
    f, points = live.unit / um, {}
    for k, (z, y, x, _) in enumerate(live.doubts(most)):
        points[str(k + 1)] = dict(p=[round((float(v) + 0.5) * f - 0.5, 1) for v in (x, y, z)], wind_a=None, creation_time=0)
    one = dict(name=OURS + " doubtful places", points=points, metadata=dict(winding_is_absolute=False), color=[1, 0.35, 0.2])
    with open(file, "w") as f:
        json.dump(points_file({"1": one}, um, live.about), f)
    return len(points)


def answer(live, more, lines, **how):
    """Takes the count of another unrolling: `more` windings than the run has, at all these heights, all the way round (tl_counts.heights)"""
    points, numbers = [p for q in lines for p in q["points"]], [n for q in lines for n in (0, q["has"] + more)]
    return live.mark(points, numbers, all_round=True, parts=[2] * len(lines), **how)


def known(ideas, names):
    """The suggestions of unrollings that this run knows, with their places among them"""
    ideas = [q for q in ideas if set(q.get("names") or [q["name"]]) <= set(names)]
    return [q if "places" in q else dict(q, by=names.index(q["name"])) for q in ideas]


class Flat:
    """The sheet that the page shows laid flat (tl_strip.py), read in the background; after a mark it is made again"""

    def __init__(self, live):
        self.live, self.strips, self.place, self.share, self.count, self.last, self.by, self.whole = live, None, None, 0.0, 0, None, None, []
        self.lock, self.turn = threading.Lock(), 0

    def show(self, point, by=None):
        """Begins to read the sheet through a place, by our numbers or as another unrolling has it. Answers False if there is none"""
        found = self.live.under(np.array(point, float))
        if found:
            self.place, self.by = (*found, float(point[0])), by
            self.after()
        return bool(found)

    def take(self, column):
        """Takes over a part of the sheet as another unrolling has it, as a mark "one sheet"; then our own numbers are shown again"""
        if self.by is None or not self.last:
            return None
        points, name = self.strips.points(self.last, column), self.live.names[self.by]
        answer = self.live.mark(points, None, name=f"as {name} has it", source=name) if len(points) > 1 else None
        self.by = None
        self.after()
        return answer and dict(answer, points=len(points))

    def effect(self, column):
        """What take() would do: how whole our sheet would be, and the numbers in its plane"""
        points = self.strips.points(self.last, column) if self.by is not None and self.last else []
        look = lambda: dict(whole=self.strips.whole(*self.place)[0], numbers=np.asarray(self.live.number)[self.live.plane(int(self.place[2]))[1]].tolist())
        return self.live.effect(points, look) if len(points) > 1 else None

    def surface(self):
        """Saves the sheet that the page shows, as our numbers are now, as a surface for VC3D (tl_segment.py)"""
        import tl_segment

        if not self.place or self.strips is None:
            return None
        folder, k = self.live.folder + "/surfaces", 1
        os.makedirs(folder, exist_ok=True)
        there = [f.rsplit("_", 1) for f in os.listdir(folder)]
        k = max([int(b) for a, b in there if a.endswith(f"_z{int(self.place[2]):05d}") and b.isdigit()], default=0) + 1
        r = tl_segment.make(self.strips, *self.place, f"{folder}/w{{winding}}_z{int(self.place[2]):05d}_{k}")
        return r and {key: v for key, v in r.items() if key != "columns_at"}

    def after(self):
        """The numbers have changed"""
        if self.place:
            self.share, self.turn = 0.0, self.turn + 1
            threading.Thread(target=self.make, args=(self.turn,), daemon=True).start()

    def make(self, turn):
        with self.lock:
            place, by = self.place, self.by
            if turn != self.turn:
                return  # something else has been asked for in the meantime
            if self.strips is None:
                import tl_strip

                about = self.live.about
                high = (about["z1"] - about["z0"] + LAYER) * self.live.unit / 2000  # of a low run
                self.strips = tl_strip.Strips(self.live, high=min(12, high))
            strip = self.strips.lay(*place, said=lambda v: setattr(self, "share", 0.97 * v), by=by)
            whole = self.strips.whole(*place) if self.live.names else []
            if turn == self.turn:
                self.last, self.whole, self.share, self.count = strip, whole, 1.0, self.count + 1

    def answer(self):
        """The strip for the page: a line of JSON, filled up to 4 bytes, then the pictures, where there is sheet, and the way"""
        s = self.last
        if s is None:
            return json.dumps(dict(count=self.count, rows=0, by=self.by, whole=self.whole)).encode() + b"\n"
        head = dict(count=self.count, rows=s["there"].shape[0], columns=s["there"].shape[1], pictures=len(s["pictures"]), way=len(s["path"]), by=self.by, whole=self.whole, winding=s["winding"], turns=s["turns"], wide=s["wide"], lit=1)
        head.update(step=2, down=self.strips.down, outward=self.strips.outward, z=self.place[2])
        text = json.dumps(head).encode()
        text += b" " * (-(len(text) + 1) % 4) + b"\n"
        return text + s["path"].astype(np.float32).tobytes() + s["pictures"].tobytes() + s["there"].astype(np.uint8).tobytes() + s["lit"].astype(np.uint8).tobytes()


class Sheets:
    """The sheet through a place as a surface for VC3D, for a program beside this one (tl_vc3d.py)"""

    def __init__(self, live):
        self.live, self.strips, self.lock = live, None, threading.Lock()

    def make(self, point, wide=60.0, high=12.0, cuts=(), fibre=None, points=()):
        """wide, high: mm on either side of the place. Answers what tl_segment.py says about it and its files, {name: base64}; or
        None if there is no sheet. cuts: points of a fibre and its way there (set_points); then the answer says, too, where the sheet
        runs across the fibre at each of them, x y z in voxels of the full scan. fibre: the name of a mark that lies on the sheet. The
        surface goes through its points, too. points: those that somebody has set on this fibre (points_of); then the answer says how
        far the sheet runs beside each of them (leaves)"""
        import tifxyz
        import tl_segment
        import tl_strip

        about = self.live.about
        with self.lock:
            size = float(wide), min(float(high), (about["z1"] - about["z0"] + LAYER) * self.live.unit / 2000)  # of a low run
            if self.strips is None or (self.strips.wide, self.strips.high) != size:
                self.strips, self.nearby = tl_strip.Strips(self.live, *size), tl_strip.Strips(self.live, min(size[0], tl_segment.NEARBY), size[1])
            point = np.array(point, float)
            place, files = self.live.under(point) or self.live.under(point, high=2 * HEIGHT), {}  # somebody may click on the edge of a sheet
            mark = next((m for m in reversed(self.live.marks) if m and fibre and m["name"] == fibre), None)
            through = [q for q in self.live.follow(np.array(mark["points"], float)) if q] if mark else ()
            with tempfile.TemporaryDirectory() as folder:
                r = tl_segment.make(self.strips, *place, float(point[0]), folder + "/sheet", through) if place else None
                for name in sorted(os.listdir(r.pop("folder"))) if r else []:
                    with open(f"{folder}/sheet/{name}", "rb") as f:
                        files[name] = base64.b64encode(f.read()).decode()
                if r:
                    (grid, support, _), um = tifxyz.load(folder + "/sheet"), vesdata.voxel_um(about)
                    most = tl_segment.lay(self.nearby, *place, float(point[0]), None) if r["apart"] > ROUGH else None  # where a number lies on two sheets: the surface without this place, with most of the pieces
                    r["apart"] = aside(np.where(most["support"][..., None] > 0, most["place"].astype(float), np.nan), point, 1, 1) * self.live.unit if most else 0
                    r.update(files=files, aside=aside(grid, point, self.live.unit, um), across=across(grid, np.array(cuts), self.live.unit, um, tl_segment.STEP))
                    at = r.pop("columns_at")
                    r["leaves"] = leaves(self.live, grid, support, at, points, np.array(mark["points"], float), point, um) if mark and len(points) else []
        return r


def points_of(live, found, first, scan):
    """Every point that somebody has set on a traced fibre: z y x moved onto the sheet as the others of the fibre are (first: the first one
    of these), how far round the core the fibre has come there, in turns, and z y x as it was set. pointsOf() in web/for_vc3d.js"""
    line, p = (set_by_people(found)[:, ::-1] + 0.5) * voxel(found, scan) / live.unit - 0.5, set_points(found, scan, live.unit)[:, :3]
    if not len(p) or len(line) < 2:
        return []
    turn = follow_line(live.angle(np.r_[[first], line]))[1:]
    near = [int(np.linalg.norm(line - q, axis=1).argmin()) for q in p]
    return np.c_[live.onto(p, live.depth(*way_of(found, scan, live.unit))), turn[near], p].round(4).tolist()


def leaves(live, grid, support, at, points, line, place, um):
    """The points that somebody has set on a fibre, as far as a surface shows their side of the core at their height: how far it runs beside
    each of them in mm, which winding is there (None: no sheet was found), and whether the fibre has left the sheet ("off"). grid: z y x of
    the vertices in voxels of um; support: what they rest on; at: of every column its number and how far round it is; points: points_of();
    line: the points of the mark of this fibre; place: where the surface was asked for. leaves() in web/for_vc3d.js"""
    import tl_segment

    def full(c, k):  # the number of a piece, and how far round it is
        q = live.chunk(c)
        return float(live.number[q["node"][k]]) + live.sense * (float(q["angle"][k]) - live.cut) % 1

    def pieces(p):  # under a point, the nearest one first
        c, some, far = next((q for q in (live.beside(p), live.beside(p, high=2 * HEIGHT)) if len(q[1])), (None, [], np.zeros(0)))
        return [full(c, int(some[k])) for k in np.argsort(far, kind="stable")]

    out, step, at = [], tl_segment.STEP * live.unit, np.asarray(at)
    with live.along():
        near1 = lambda d: d - np.round(d)
        way, on = live.along_line(line)[0], live.follow(line)
        start = lambda q, t: full(*q) - live.sense * (t + near1(live.chunk(q[0])["angle"][q[1]] - t))
        far = np.linalg.norm(line - place, axis=1)
        seed = live.under(place) or live.under(place, high=2 * HEIGHT)
        if far.min() * live.unit < 1000 and seed:  # the number and the turn of its sheet are this much more than the way round that the fibre has come
            here = start(seed, way[far.argmin()])
        else:  # the place is one of another fibre: the number that most of the points have
            some = np.array([start(q, t) for q, t in zip(on, way) if q])
            if not len(some):
                return out
            value, many = np.unique(np.round(some - some[0]), return_counts=True)
            here = some[0] + value[many.argmax()]
        there = np.isfinite(grid[..., 0])
        high = np.array([row[some][0] if some.any() else np.inf for row, some in zip(grid[..., 0], there)])
        for j, (z, y, x, t, *own) in enumerate(points):
            p, turn = np.array([z, y, x]), here + live.sense * t
            middle = (p + 0.5) * live.unit / um - 0.5
            i = int(np.abs(high - middle[0]).argmin())
            some = np.flatnonzero(there[i] & (np.abs(at - turn) < 0.15))
            if np.abs(high[i] - middle[0]) * um >= step or not len(some):  # above or below it, or it does not reach so far
                continue
            v = (grid[i, some] + 0.5) * um / live.unit - 0.5
            off = np.abs(near1(live.angle(np.c_[np.full(len(some), z), v[:, 1:]]) - t))
            c, radius = some[off.argmin()], np.hypot(*(p[k] - np.interp(z, live.core[:, 0], live.core[:, 3 - k]) for k in (1, 2)))
            if off.min() * 2 * np.pi * radius * live.unit >= 1.5 * step:  # it has a hole there
                continue
            w = 3 + int(np.ceil(np.linalg.norm(grid[i, c] - middle) * um / step))
            mm = aside(grid[max(i - w, 0) : i + w + 1, max(c - w, 0) : c + w + 1], p, live.unit, um)
            found, same = pieces(np.array(own)) + pieces(p), lambda v: round(v - turn) == 0  # as a click there finds them, and as the fibre is followed
            k = int(np.linalg.norm(line - p, axis=1).argmin())
            near = next((on[k + d] for d in (0, -1, 1, -2, 2) if 0 <= k + d < len(on) and on[k + d]), None)
            parted = near is not None and not same(full(*near))  # for some millimetres around it the numbers have the fibre on another sheet
            off = not any(map(same, found)) and (parted or mm > NEXT and support[i, c] == 2)
            found = [full(*near)] if parted else found
            out.append(dict(point=j + 1, mm=round(mm, 3), winding=int(np.floor(found[0])) - live.innermost + 1 if found else None, off=bool(off), at=[round((v + 0.5) * live.unit / um - 0.5) for v in reversed(own)]))
    return out


def aside(grid, place, unit, um):
    """How far a surface runs from a place z y x in voxels of unit, in mm. grid: as for across()"""
    d = grid - ((place + 0.5) * unit / um - 0.5)
    far, t = np.linalg.norm(d, axis=-1), np.arange(9) / 8
    i, j = np.unravel_index(np.nanargmin(far), far.shape)
    least, w = far[i, j], np.stack([1 - t, t])
    for c in (d[a : a + 2, b : b + 2] for a in (max(i - 1, 0), i) for b in (max(j - 1, 0), j)):  # and inside the four cells around that vertex
        if c.shape[:2] == (2, 2):
            least = np.fmin(least, np.linalg.norm(np.einsum("as,bt,abk->stk", w, w, c), axis=-1).min())  # NaN: a cell with a corner that is not there
    return float(least * um / 1000)


def across(grid, cuts, unit, um, step):
    """Where a surface runs in the planes across a fibre, as lines of points. grid: z y x in voxels of um; cuts: points of the fibre and
    its way there, in voxels of unit. Only the part of the surface around each point, not the next winding of the same one"""
    out, n = [], int(np.ceil(ACROSS * 1000 / (step * unit)))
    for q in cuts:
        middle, line = (q[:3] + 0.5) * unit / um - 0.5, []
        far = np.linalg.norm(grid - middle, axis=-1)
        i, j = np.unravel_index(np.nanargmin(far), far.shape)
        if far[i, j] * um > 1.5 * step * unit:  # the fibre has left this part of the sheet
            continue
        g = grid[max(i - n, 0) : i + n + 1, max(j - n, 0) : j + n + 1]
        d = (g - middle) @ q[3:]
        for a, b, p, r in ((d[:-1], d[1:], g[:-1], g[1:]), (d[:, :-1], d[:, 1:], g[:, :-1], g[:, 1:])):  # where the lines of the grid go through the plane
            k = a * b < 0
            t = (a[k] / (a[k] - b[k]))[:, None]
            line.append(p[k] * (1 - t) + r[k] * t)
        line = np.concatenate(line)
        if len(line) > 1:
            line = line[np.argsort((line - line.mean(0)) @ np.linalg.svd(line - line.mean(0), full_matrices=False)[2][0])]
            for a, b in zip(line, line[1:]):
                gap = np.linalg.norm(b - a) * um / 1000
                if gap < 1.5 * step * unit / 1000:
                    out.append(a + np.arange(0, 1, DOT / max(gap, DOT))[:, None] * (b - a))
    return np.concatenate(out)[:, ::-1].round(2).tolist() if out else []


class Handed:
    """Fibres that a program beside VC3D hands over (tl_vc3d.py), where we cannot read its store ourselves: VC3D runs on Windows,
    and we in WSL. They go into a folder, RUN/live/vc3d, and that one is watched"""

    def __init__(self, live, um):
        self.live, self.um, self.folder, self.lock, self.begun = live, um, live.folder + "/vc3d", threading.Lock(), False

    def take(self, fibres, there):
        """fibres: new and changed ones. there: the ids of all that there are"""
        name = lambda q: re.sub(r"[^\w-]", "_", str(q)) + ".json"
        with self.lock:
            os.makedirs(self.folder, exist_ok=True)
            for f in fibres:
                with open(self.folder + "/part", "w") as out:
                    json.dump(f, out)
                os.replace(self.folder + "/part", f"{self.folder}/{name(f['uuid'])}")
            for file in set(os.listdir(self.folder)) - {name(q) for q in there}:
                os.remove(f"{self.folder}/{file}")
            if not self.begun:
                self.begun, self.live.news["file"] = True, "vc3d"
                threading.Thread(target=watch, args=(self.live, self.folder, self.um), daemon=True).start()
        return dict(taken=len(fibres))


def page(live, scan, port, um=None, browser=True, ready=None):
    """Serves the page until "Finish" or Ctrl-C. Only this computer can reach it. ready: called with its address; it answers a
    thread that ends after the page does"""
    done, answers, found, flat, sheets, handed = queue.Queue(), [], {}, Flat(live), Sheets(live), Handed(live, um or live.unit)
    live.flat = flat
    ideas, file = [], live.folder + "/suggestions.json"
    if os.path.exists(file):
        with open(file) as f:
            ideas = known(json.load(f), live.names)

    def look():
        found["doubts"] = live.doubts()

    threading.Thread(target=look, daemon=True).start()
    first, last = [int(c[1:]) for c in (live.chunks[0], live.chunks[-1])]
    about = dict(scroll=live.about.get("scroll", ""), unit=live.unit, z0=first * LAYER, z1=(last + live.layers) * LAYER - 1)
    about.update(size=scan.array(scan.level).shape, core=live.core.tolist(), pieces=live.ready["ready"], tile=TILE)
    about["levels"] = scan.levels()
    if os.path.exists(live.run + "/marks_taken.json"):  # by "turnlinks.py marks"
        with open(live.run + "/marks_taken.json") as f:
            about["taken"] = len(json.load(f))
    about["witnesses"], about["cut"], about["sense"] = live.names, live.cut, live.sense
    about["um"] = um if um and um != live.unit else vesdata.voxel_um(live.about)  # of the volume that is open in VC3D
    about["volume"] = vesdata.frame(live.about["ct"]).get("coordinates", {}).get("volume_uuid")

    class Answer(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def send(self, data, kind="application/json", code=200, keep=False):
            data = json.dumps(data).encode() if kind == "application/json" else data
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "max-age=86400" if keep else "no-store")
            self.end_headers()
            self.wfile.write(data)

        def mine(self):  # no other page may talk to this one
            return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

        def do_GET(self):
            what, *rest = self.path.split("?")[0].strip("/").split("/")
            if not self.mine():
                return self.send({}, code=403)
            if what in ("numbers", "before", "breaks"):  # not while a mark is only tried
                with live.lock:
                    return self.numbers(what, int(rest[0]))
            if what == "":
                about.update(first=live.innermost, watch=live.news.get("file"), news=live.news["turn"])
                with open(HERE + "/live.html", encoding="utf-8") as f:
                    text = f.read().replace("/*ABOUT*/null", json.dumps(about))
                return self.send(text.encode(), "text/html; charset=utf-8")
            if what == "ct":
                data = scan.tile(*(int(v) for v in rest[:4]))
                return self.send(data or b"", "image/jpeg", 200 if data else 404, keep=True)
            if what == "plane":
                shape, node = live.plane(int(rest[0]))
                return self.send(np.int32(len(node)).tobytes() + shape.tobytes() + node.tobytes(), "application/octet-stream")
            if what == "others":
                return self.send(live.others(int(rest[1]), int(rest[0])).astype(np.int32).tobytes(), "application/octet-stream")
            if what == "doubts":
                return self.send(found.get("doubts"))
            if what == "tears":
                return self.send(live.tears())
            if what == "suggestions":
                return self.send(ideas)
            if what == "about":
                return self.send(dict(about, first=live.innermost, watch=live.news.get("file")))
            if what == "news":  # from a file that is being watched
                return self.send(live.news)
            if what == "marks":
                return self.send(dict(marks=live.marks, answers=answers[-1:]))
            if what == "flat":  # how far the reading is, or the strip
                return self.send(flat.answer(), "application/octet-stream") if rest else self.send(dict(share=flat.share, count=flat.count))
            self.send({}, code=404)

        def numbers(self, what, z):
            data = live.breaks(live.near(z), z)[:, 2:0:-1] if what == "breaks" else live.before(z) if what == "before" else np.asarray(live.number)[live.plane(z)[1]]
            return self.send(data.astype(np.float32 if what == "breaks" else np.int32).tobytes(), "application/octet-stream")

        def do_POST(self):
            if not self.mine() or self.headers.get("X-TurnLinks") != "live":
                return self.send({}, code=403)
            sent = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
            what = self.path.strip("/")
            if what == "mark":
                r = live.mark(sent["points"], sent.get("numbers"), name=str(sent.get("name") or ""), all_round=bool(sent.get("all_round")), parts=sent.get("parts"), nodes=sent.get("nodes"), traced=bool(sent.get("traced")))
            elif what == "quit":
                live.quit()
                r = {}
            elif what == "undo":
                r = live.undo(sent.get("mark"))
            elif what == "flat":
                r = dict(there=flat.show(sent["point"], sent.get("by")))
            elif what == "take":
                r = flat.take(float(sent["column"]))
            elif what == "effect":  # a take that is only tried
                r = flat.effect(float(sent["column"]))
                return self.send(r and dict(r, gone=r["stopped"]))
            elif what == "surface":
                return self.send(flat.surface())
            elif what == "fibres":
                return self.send(handed.take(sent["fibres"], sent["there"]))
            elif what == "sheet":
                return self.send(sheets.make(sent["point"], sent.get("wide", 60), sent.get("high", 12), sent.get("cuts", ()), sent.get("fibre"), sent.get("points", ())))
            elif what == "save":
                r = dict(saved=live.save(live.folder + "/marks.json", um), file=live.folder + "/marks.json")
            elif what == "finish":
                r = dict(saved=live.save(live.folder + "/marks.json", um), run=live.run)
                self.send(r)
                return done.put(True)
            else:
                return self.send({}, code=404)
            if r and "seconds" in r:
                r["gone"] = r["stopped"]
                answers.append(r)
                live.save(live.folder + "/marks.json", um)
                if r["changed"] and what != "take":
                    flat.after()
            self.send(r)

    try:
        server = tl_vc3d.Server(("127.0.0.1", port), Answer)
    except OSError:  # the port is taken, perhaps by another session
        server = tl_vc3d.Server(("127.0.0.1", 0), Answer)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"open {url} in a browser. Ctrl-C ends without writing", flush=True)
    if browser:
        webbrowser.open(url)
    also = ready and ready(url)
    try:
        done.get()
        time.sleep(0.3)  # for the last answer
        return True
    except KeyboardInterrupt:
        return False
    finally:
        server.shutdown()
        server.server_close()
        if also:
            also.join(10)


def watch(live, place, um):
    """Takes in what is new or changed in a file of point collections or of traced fibres, whenever it is saved, or in all files of a
    folder; and the links between two of these fibres. What "turnlinks.py marks" has taken in from there counts already; it goes out
    when it is not there any more"""
    known, stamps, there, lines, scan, trouble = {}, {}, {}, {}, vesdata.voxel_um(live.about), None
    odd = []  # links that somebody should look at again: the two fibres, and why
    source, before, most = tl_store.where(place), {}, [0, None, ""]  # most: of the marks that came last the heaviest, how many pieces it has changed, where, and its name
    last = [None]  # the newest mark: its name, a place on it and how many pieces it has changed
    if os.path.exists(live.run + "/marks_taken.json"):
        with open(live.run + "/marks_taken.json") as f:
            before = {key: v for key, v in json.load(f).items() if v[0] == source or v[0].startswith(source + os.sep)}

    def heavy(r, at, name):
        if r and r["changed"] > most[0]:
            most[:] = r["changed"], [float(v) for v in at], name
        if r:
            last[0] = dict(name=name, at=[float(v) for v in at], changed=r["changed"])
        return r

    def line(f):
        """The points of a fibre, and where it runs"""
        with live.along():
            p = live.fibre_onto(*way_of(f, scan, live.unit))
            old = sign(f) in before or not len(p)
            at, r = None if old else live.slip(p), None if old else live.mark(p, name=called(f), source=source, traced=True)
            way = r["way"] if r else [-1 if q is None else int(live.chunk(q[0])["node"][q[1]]) for q in live.follow(p)]
            if r:  # the place to look at, or the nearest one of the fibre that lies on a sheet
                heavy(r, p[min((j for j, node in enumerate(way) if node >= 0), key=lambda j: np.linalg.norm(p[j] - at))], called(f))
                last[0].update(cuts=set_points(f, scan, live.unit)[-CUTS:].round(4).tolist(), points=points_of(live, f, p[0], scan))
        lines[called(f)] = p, way, r and r["hold"]
        return called(f), len(p), r

    def points(q):
        p, w, whole, name = q
        w = by_line(live, p, w) if whole else w
        return name, len(p), heavy(live.mark(p, w if len(set(w)) > 1 else None, name=name, source=source, all_round=holds_all_round(name, {})), p[len(p) // 2], name)

    def link(q):
        for name in (q[0], q[2]):
            if name not in lines:  # it was taken in before this session
                line(some[name])
        wrong = tl_links.odd(live, some[q[0]], some[q[2]], q)
        if wrong:
            odd.append([f"{q[0]} and {q[2]}", wrong["text"]])
            print(f"  Look at this link again: {odd[-1][0]}: {odd[-1][1]}", flush=True)
        return f"{q[0]} and {q[2]}, linked", 2, heavy(live.meet(*q, lines, source), q[1], f"{q[0]} and {q[2]}")

    while True:
        files, new = sorted(glob.glob(place + "/**/*.json", recursive=True)) if os.path.isdir(place) else [place], False
        for file in files + [f for f in stamps if f not in files]:
            try:
                now = tl_store.stamp(file) if file in files else None
                if now in (stamps.get(file, 0), ()):  # as it was, or not there yet
                    continue
                q = fibres(file, live.about) if now else []
                there[file], stamps[file], new, trouble = (q, [] if q or not now else collections(file, um, live.unit)), now, True, None
            except (OSError, ValueError, KeyError, sqlite3.Error) as e:  # it is being written, or a server does not answer
                if tl_store.served(file) and trouble != str(e):
                    trouble = str(e)
                    print(f"  {file}: {e}; it is tried again and again", flush=True)
        if new:
            most[:], last[0] = (0, None, ""), None
            odd.clear()
            some, came, went, was, first, t0 = {called(f): f for q, _ in there.values() for f in q}, 0, 0, np.array(live.number), live.innermost, time.time()
            now = {sign(f): (line, f) for f in some.values()}
            now.update({sign((q[3], *q[:2])): (points, q) for _, found in there.values() for q in found if len(q[0]) > 1})
            now.update({sign(q): (link, q) for q in links(list(some.values()), scan, live.unit)})
            for key in [k for k in known if k not in now]:  # first out, then in: a fibre that has been changed is both
                k = known.pop(key)
                went += k is not None and live.undo(k) is not None
            for key in [k for k in before if k not in now]:
                _, at, many = before.pop(key)
                went += bool(many and live.loosen(at, many))

            def news(left):  # for the page; left: so many are still to come
                moved = int(np.count_nonzero(was + (live.innermost - first) != live.number))
                if moved and live.flat:
                    live.flat.after()
                live.news = dict(turn=live.news["turn"] + 1, file=os.path.basename(source), came=came, went=went, left=left, changed=moved, seconds=time.time() - t0, first=live.innermost, torn=0, at=most[1], much=[most[2], most[0]] if most[0] > MUCH * len(live.number) else None, odd=odd[-1] if odd else None, last=last[0])

            fresh, shown = [key for key in now if key not in known and key not in before], time.time()
            known.update({key: None for key in now if key in before})
            for i, key in enumerate(fresh):
                how, q = now[key]
                name, many, r = how(q)
                known[key], came = r and r["mark"], came + bool(r)
                if r:
                    print(tell(name, many, r), flush=True)
                if time.time() - shown > 4:
                    news(len(fresh) - i - 1)
                    shown = time.time()
            live.save(live.folder + "/marks.json", um)
            if came or went:
                news(0)
                print(f"  {live.news['file']}: {came} in, {went} out, {live.news['changed']:,} pieces of sheet have another number", flush=True)
        time.sleep(0.5)


def holds_all_round(name, about):
    """Does this mark hold all the way round? The page says so in the file; in VC3D the name of the collection can end with it"""
    return bool(about.get("all_round")) or name.lower().rstrip().endswith("all round")


def tell(name, many, r):
    lost = f" ({r['lost']} of them on no sheet)" if r.get("lost") else ""
    text = f"  {name}: {many} points{lost}, {1000 * r['seconds']:.0f} ms, {r['changed']:,} pieces of sheet have another number"
    return text + (f", {r['broken']} of {r['ties']} ties not kept" if r["broken"] else "")


def by_line(live, p, w):
    """Numbers counted through the whole scroll go up by one where a sheet passes an angle of 0. As counts from one point to the next, along a line
    that crosses this side of the core, they must not"""
    return w - live.sense * np.floor(follow_line(live.angle(p)))


def take(live, file, um, talk=False, but=None):
    """All collections of a file, one after the other. but: not those that came from this file"""
    times, marks, traced, scan, about = [], [], fibres(file, live.about), vesdata.voxel_um(live.about), {}
    if not traced and not tl_store.is_one(file):
        with open(file) as f:
            about = {c.get("name", ""): c["metadata"] for c in json.load(f).get("collections", {}).values()}
    found = collections(file, um, live.unit, scan=scan, onto=live.fibre_onto, traced=traced)
    for p, w, absolute, name in found:
        said, w = about.get(name, {}), by_line(live, p, w) if absolute else w
        if len(p) < 2 or not live.about["z0"] <= p[:, 0].mean() < live.about["z1"] or but and said.get("source", "") == but:
            continue
        whole = said.get("part_of")
        if whole and marks and marks[-1]["whole"] == whole:  # the same count at several heights is one mark
            marks[-1]["lines"].append((p, w))
        else:
            marks.append(dict(name=whole or name, whole=whole, source=said.get("source", ""), all_round=holds_all_round(name, said), traced=bool(traced or said.get("traced")), lines=[(p, w)]))

    def add(name, many, r):
        if r:
            times.append(r["seconds"])
            if talk:
                print(tell(name, many, r), flush=True)
        return r

    lines = {}
    for m in marks:
        p, w = (np.concatenate(v) for v in zip(*m["lines"]))
        name, parts = m["name"], [len(q) for q, _ in m["lines"]] if m["whole"] else None
        r = add(name, len(p), live.mark(p, w if len(set(w)) > 1 else None, name=name, source=m["source"], all_round=m["all_round"], parts=parts, traced=m["traced"]))
        if r and m["traced"]:
            lines[name] = p, r["way"], r["hold"]
    for q in links([f for f in traced if called(f) in lines], scan, live.unit):
        add(f"{q[0]} and {q[2]}, linked", 2, live.meet(*q, lines))
    if times:
        print(f"{len(times)} marks of {file}: {1000 * np.median(times):.0f} ms in the median, {1000 * max(times):.0f} ms at most, {sum(times):.1f} s for all", flush=True)


def beside(url, place, **more):
    """Shows in VC3D what comes in, in a thread beside the page"""

    def run():
        try:
            tl_vc3d.follow(url, place, **more)
        except (tl_vc3d.Trouble, OSError) as e:
            print(f"  VC3D: {e}", flush=True)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--marks", nargs="*", default=[], help="point collections or fibres of VC3D to begin with")
    ap.add_argument("--watch", help="the object store of VC3D, or point collections or fibres that are being edited, or a folder of such files")
    ap.add_argument("--vc3d", nargs="?", const="", metavar="SOCKET", help="show in a running VC3D what its new fibres change, without a page. VC3D has to be started with --agent-bridge")
    ap.add_argument("--dots", action="store_true", help="with --vc3d: show the sheet also as points across the new fibre, in the tab where fibres are traced")
    ap.add_argument("--next", type=int, default=0, metavar="N", help="with --vc3d: put the N most doubtful places into VC3D's list of points")
    ap.add_argument("--um", type=float, help="voxel size of the positions in these files and in the saved one (default: that of the run)")
    ap.add_argument("--port", type=int, default=8770, help="0 = any free one")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--fresh", action="store_true", help="leave the marks of the last session out")
    ap.add_argument("--write", action="store_true", help="take the marks in and write the numbers, without a page")
    ap.add_argument("--try", dest="test", help="take the collections of a file one by one, without a page, and change nothing")
    ap.add_argument("--suggest", type=int, metavar="N", help="look for rings where another unrolling counts otherwise, and for corrections at the N most doubtful places, for the page")
    ap.add_argument("--links", nargs=2, metavar=("STORE", "FILE"), help="write the links between traced fibres that somebody should look at again as points for VC3D, without a page")
    ap.add_argument("--places", metavar="FILE", help="write the most doubtful places as points for VC3D, without a page: there a traced fibre helps most")
    ap.add_argument("--most", type=int, default=200, help="so many places")
    ap.add_argument("--threads", type=int, default=1, help="of the solver, while it loads")
    a = ap.parse_args()
    if a.vc3d is not None and not a.watch:
        try:
            a.watch, _ = tl_vc3d.fibres_from(tl_vc3d.Bridge(a.vc3d or None))
        except tl_vc3d.Trouble as e:
            sys.exit(str(e))
    if a.watch and tl_store.is_one(a.watch):
        tl_store.check(a.watch)
    last = os.path.abspath(a.run) + "/live/marks.json"
    if a.links:
        live = Numbered(a.run)
        tl_links.write(live, *a.links, a.um or vesdata.voxel_um(live.about))
        return 0
    if a.places and not a.marks and (a.fresh or not os.path.exists(last)):  # no marks have to be worked in
        live = Written(a.run)
        print(f"{places(live, a.places, a.most, a.um or vesdata.voxel_um(live.about))} places, the most doubtful first: {a.places}")
        return 0
    live = Live(a.run, a.threads)
    um = a.um or live.unit
    print(f"{live.ready['ready']:,} pieces of sheet are ready after {live.ready['seconds']:.0f} s", flush=True)
    if a.test:
        take(live, a.test, um, talk=True)
        return live.close() != 4
    if a.suggest is not None:
        if not live.names:
            sys.exit(f"no other unrolling has been looked up: turnlinks.py witness {a.run} NAME=FOLDER --look")
        if os.path.exists(last) and not a.fresh:
            take(live, last, um)
        ideas = counts(live) + (suggest(live, a.suggest) if a.suggest else [])
        with open(live.folder + "/suggestions.json", "w") as f:
            json.dump(ideas, f)
        live.close()
        rings = sum("places" in q for q in ideas)
        print(f"{rings} questions about the count and {len(ideas) - rings} suggestions. Look at them: turnlinks.py live {a.run}, then press P")
        return 0
    if os.path.exists(last) and not a.fresh:
        take(live, last, um, but=a.watch and tl_store.where(a.watch))
    for file in a.marks:
        take(live, file, um)
    if a.places:
        many = places(live, a.places, a.most, a.um or vesdata.voxel_um(live.about))
        live.close()
        print(f"{many} places, the most doubtful first: {a.places}")
        return 0
    if a.watch:
        live.news["file"] = os.path.basename(tl_store.where(a.watch))
        threading.Thread(target=watch, args=(live, a.watch, um), daemon=True).start()
    show = None if a.vc3d is None else lambda url: beside(url, a.vc3d or None, dots=a.dots, next_=a.next)
    if not a.write and not page(live, Scan(live.about, live.folder), a.port, um, not a.no_browser and not show, show):
        live.quit()  # if a mark is being searched for
        live.close()
        print(f"ended without writing; the marks are in {last}", flush=True)
        return 3
    many = live.save(last, um)
    if live.close(write=True):
        sys.exit("the numbers could not be written")
    print(f"the numbers of the run keep to {many} marks now, saved in {last}", flush=True)
    return subprocess.call([sys.executable, HERE + "/tl_marks.py", live.run, *([last] if many else []), "--solved"]) if many or os.path.exists(live.run + "/marks_from.json") else 0


if __name__ == "__main__":
    sys.exit(main())
