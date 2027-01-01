#!/usr/bin/env python3
"""PHerc0332: an unrolling that somebody else has made, corrected with the team's training fibres.  Part of TurnLinks, MIT licence.

    python3 remake_0332.py RUN NAME=WINDINGS OUT [--part K | --every STORE] [--share S | --spread N] [--rings | --table] [--until solve]
        [--mem GB] [--threads N]

This makes the correction again that docs/RESULTS.md asks on the team's benchmark, from the start, and asks it:

  1. The solved scroll RUN (PHerc0332 from the data repository, turnlinks.py unpack) is copied to OUT and solved once more, with
     the other unrolling as a witness (NAME=WINDINGS, for example scrollturns=FOLDER_OF_ITS_RELEASE): with weight 4 along its own
     sheets, but with none in the question how many sheets lie between two of them (--say 4 --across 0). That is what such an
     unrolling gets wrong, if anything: it follows a sheet for a long way, and loses one between two others.
  2. The fibres that the team trains its fits with are given as marks. They are fetched once from its server: hub_fibers_266, and
     of these all but the 22 that it holds back (anchors_held_records.json). To 172 of the 244 the team has given the number of
     their winding: so from each numbered fibre to the next one further out so many windings are given, too.
  3. Somebody who knows only these numbers counts from the core to the rim at all heights. Where his count and the numbers part by
     the same step at three heights or more, he says so once for all of them (held_back.py), at most twelve times.
  4. Closed windings, and these laid onto the surfaces of the other unrolling (tl_onto.py). And the other unrolling as it is, only
     with other numbers (its --renumbered): no vertex moves, and ours lie in its gaps.
  5. The team's four questions (benchmark_0332.py).

--part K holds back a fifth of the numbered training fibres, too (K from 0 to 4), and at the end asks at these: how many of their
points lie on a wrong winding, in the other unrolling and after the correction? --every STORE gives all fibres and links of a VC3D
store instead, also the fibres that the team holds back, and all its numbers: the best windings to use, but nothing is left to ask
them. --share S gives only this share of the fibres, chosen at random: how many does it take? --spread N gives N fibres, all of them
with a number and at least 3 cm long: the three innermost and the three outermost (two of fewer than twelve), the rest spread evenly
between. --rings is for few fibres: before they become marks, a winding that is missing or too many by their numbers is put right all
the way round (src/tl_numbered.py). This takes the place of step 3, whose counts at single heights need many fibres: of a few, one that
has left its sheet is enough to mislead them. --table does the same as anybody would: for each fibre only one whole number, the winding at its
middle, in a table for "turnlinks.py marks FIBRES --rings TABLE". A step that is done is not done again (--until solve: copies of OUT can go on from
there, each with other fibres). About 25 minutes on two CPU cores, 4 GB of memory."""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
sys.path[:0] = [HERE, SRC]


def fetched():
    """The team's training fibres of this scroll"""
    import common as C
    import eval_0332

    there, folder = eval_0332.BASE + "fibers/manual/hub_fibers_266/", eval_0332.DATA + "/hub_fibers_266"
    names = re.findall(r'href="([^"/]+\.json)"', C.fetch(there).decode())
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda n: C.cached(there + n, f"{folder}/{n}"), names))
    return folder


def hand_over(run, out):
    """A copy of the run in which marks may be written; what stays as it is comes as links"""
    os.makedirs(out)
    for f in glob.glob(os.path.abspath(run) + "/*"):
        name = os.path.basename(f)
        if os.path.isfile(f) and not name.startswith("marks"):
            (shutil.copy if name.endswith((".lab", ".json", ".cfg")) or name.startswith("state") else os.symlink)(f, f"{out}/{name}")


def between(run, files, to):
    """From each numbered fibre to the next one further out so many windings, as a file of marks; how many fibres have a number"""
    import traced
    from tl_live import Numbered

    live = Numbered(run)
    found = {traced.called(f): f for file in files for f in traced.fibres_in(file, live.about)}
    fibres = [f for f in (traced.Fibre(live, q) for q in found.values()) if len(f.points) > 1]
    traced.look_up(live, fibres)
    traced.numbered(live, fibres)
    fibres = sorted((f for f in fibres if f.level is not None), key=lambda f: (f.level, f.name))
    number = lambda c, k, node: (np.asarray(live.number[node]).astype(int), np.ones(len(k), bool))
    counts, last, step = {}, None, lambda angle: int(live.steps(np.array([angle]))[0])
    for f in fibres:
        _, on = f.follow(number)
        if not len(on):
            continue
        j = int(on[len(on) // 2])
        here = f.points[j], f.level, f.turn[j]
        if last:  # the sheets between the two, on the shorter way round
            a, b = (live.angle(q[0][None])[0] for q in (last, here))
            count = here[1] - last[1] + step(here[2]) - step(last[2]) - step(a + (b - a) - np.round(b - a)) + step(a)
            points = {str(2 * len(counts) + i + 1): dict(p=[float(v) for v in q[0][::-1]], wind_a=float(w)) for i, (q, w) in enumerate(((last, 0), (here, count)))}
            counts[str(len(counts) + 1)] = dict(name="count to " + f.name, metadata=dict(winding_is_absolute=False), points=points)
        last = here
    with open(to, "w") as f:
        json.dump(dict(vc_pointcollections_json_version="1", voxel_size_um=live.unit, collections=counts), f)
    return len(fibres)


def count_round(run, given):
    """The person who counts from the core to the rim, step 3"""
    import counts
    import held_back
    from tl_live import Live

    live = Live(run)
    said = held_back.rings(live, counts.Points(live, given), 12)
    live.save(run + "/round.json")
    live.close(write=True)
    return said


def rings_first(run, given):
    """Where a winding is missing or too many by these numbered fibres, said all the way round and at every height, before they become marks
    (src/tl_numbered.py)"""
    import counts
    import tl_numbered

    return tl_numbered.first(run, lambda live: counts.Points(live, given), price=60)[0]


def table_of(run, given, to):
    """What somebody writes down who has counted on which winding each of these fibres lies: one whole number, for the place in its middle"""
    import anchors
    import vesdata
    from tl_live import Live
    from tl_marks import wanted

    live = Live(run)
    p, winding, name = anchors.load()
    whole, per, rows = wanted(winding, live.angle(p), live), live.unit / vesdata.voxel_um(live.about), ["winding,x,y,z,fibre"]
    live.close()
    for k in sorted(given):
        i = np.flatnonzero(name == k)
        if len(i):
            x, y, z = ((p[i[len(i) // 2]] + 0.5) * per - 0.5)[::-1]
            rows.append(f"{whole[i[len(i) // 2]]},{x:.0f},{y:.0f},{z:.0f},{k}")
    with open(to, "w") as f:
        f.write("\n".join(rows) + "\n")
    return f"{len(rows) - 1} fibres with one number each"


def spread(names, many, seed):
    """So many of these fibres from the core to the rim, chosen() in src/tl_numbered.py. Only fibres with at least 60 numbered points, 3 cm"""
    import benchmark_0332 as B
    import tl_numbered

    _, winding, name = B.numbered("train")
    return tl_numbered.chosen({f: float(np.median(winding[name == f])) for f in names if (name == f).sum() >= 60}, many, seed)


def wrong(folder, held, known=None):
    """Per fibre of these the points on a wrong winding, and all: as fibres() in benchmark_0332.py, the constant from the other ones, or
    from these alone (known)"""
    import benchmark_0332 as B
    from windings import Windings

    with open(os.path.join(SRC, "..", "configs", "PHerc0332.json")) as f:
        w = Windings(folder, json.load(f))
    p, want, name = B.numbered("train")
    off = B.wrong_by(w.ask(p)[0] + w.way(p) - want, ~np.isin(name, held) if known is None else np.isin(name, known))
    return np.array([(off[name == f].sum(), (name == f).sum()) for f in held])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("other", metavar="NAME=WINDINGS")
    ap.add_argument("out")
    ap.add_argument("--fibres", help="a folder with other fibres")
    ap.add_argument("--part", type=int, choices=range(5))
    ap.add_argument("--every", metavar="STORE", help="all fibres and links of this VC3D store, also the fibres that the team holds back, and all its numbers: windings to use, not to test")
    ap.add_argument("--share", type=float, default=1, help="give only this share of the fibres, chosen at random; a smaller share is a part of a larger one (1)")
    ap.add_argument("--spread", type=int, metavar="N", help="give only N fibres, all with the number of their winding, spread from the core to the rim")
    ap.add_argument("--rings", action="store_true", help="for few fibres: before they become marks, where a winding is missing or too many by their numbers, say so all the way round and at every height (instead of step 3)")
    ap.add_argument("--table", action="store_true", help="the same with one whole number for each fibre, in a table, as anybody would give them to turnlinks.py marks --rings")
    ap.add_argument("--until", choices=("solve",), help="stop after this step, before any fibre is given")
    ap.add_argument("--mem", type=float, default=4)
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--across", type=float, default=0, help="weight of the other unrolling from one sheet to the next (0)")
    a = ap.parse_args()
    import benchmark_0332 as B

    out, (name, _, folder) = os.path.abspath(a.out), a.other.partition("=")
    steps = out + "/remade.json"
    done = json.load(open(steps)) if os.path.exists(steps) else {}

    def step(what, do):
        if what not in done:
            print(f"[{what}]", flush=True)
            done[what] = do() or "done"
            with open(steps, "w") as f:
                json.dump(done, f)

    def call(program, *more, **env):
        subprocess.run([sys.executable, "-W", "ignore", f"{SRC}/{program}", *map(str, more)], check=True, env=dict(os.environ, **env))

    if not os.path.isdir(out):
        hand_over(a.run, out)
    team = {f: set(B.numbered(f)[2].tolist()) for f in ("train", "held")}
    names = sorted(team["train"])
    held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[a.part :: 5]] if a.part is not None else []
    files = {} if a.every else {os.path.basename(f): f for f in glob.glob((a.fibres or fetched()) + "/**/*.json", recursive=True)}
    files = {k: f for k, f in sorted(files.items()) if k not in team["held"] and k not in held}
    if a.share < 1:
        some = np.random.default_rng([31, a.part or 0]).permutation(len(files))[: round(a.share * len(files))]
        files = {k: files[k] for k in np.array(list(files))[np.sort(some)].tolist()}
    if a.spread:
        files = {k: files[k] for k in spread(set(files) & team["train"], a.spread, [31, a.part or 0])}
    marks, counts, table = a.every or out + "/fibres_given.json", out + "/counts_given.json", out + "/table_given.csv"

    def give():
        if a.every:
            return f"all fibres and links of the store, {between(out, [marks], counts)} of them with a number"
        some = [dict(json.load(open(f)), filename=k) for k, f in files.items()]
        with open(marks, "w") as f:
            json.dump(dict(type="vc3d_fiber_collection", point_collections=some), f)
        return f"{len(some)} fibres, {between(out, list(files.values()), counts)} of them with a number"

    step("witness", lambda: call("tl_witness.py", out, f"{name}={os.path.abspath(folder)}", "--say", 4, "--across", a.across))
    step("solve", lambda: call("tl_parts.py", out, "--threads", a.threads, "--mem", a.mem, INIT=out))
    if a.until:
        return
    step("fibres", give)
    print(done["fibres"], flush=True)
    if a.table:
        import tl_numbered

        step("table", lambda: table_of(out, set(files), table))
        step("rings", lambda: tl_numbered.first(out, tl_numbered.from_files([table], more=[marks]))[0])  # only to keep what it says; the next step does it again
        print(done["table"], done["rings"], flush=True)
        step("marks", lambda: call("tl_marks.py", out, marks, "--rings", table, "--mem", a.mem, "--threads", a.threads))
    else:
        if a.rings and not a.every:
            step("rings", lambda: rings_first(out, set(files)))
            print(done["rings"], flush=True)
        step("marks", lambda: call("tl_marks.py", out, marks, counts, *["--all-round"] * a.rings, "--mem", a.mem, "--threads", a.threads))
        if not a.rings:
            step("counts", lambda: count_round(out, None if a.every else set(files)))
        step("points", lambda: call("tl_marks.py", out, marks, counts, "--solved"))
    step("surfaces", lambda: call("tl_surfaces.py", out, out + "/surfaces", "--threads", a.threads, "--strip", 0))
    step("onto", lambda: shutil.rmtree(out + "/renumbered", ignore_errors=True) or call("tl_onto.py", out, name, "--to", out + "/onto", "--renumbered", out + "/renumbered", "--threads", a.threads))
    if held:
        given = sorted(set(files) & team["train"]) if a.share < 1 or a.spread else None
        asked = {who: wrong(where, held, known) for who, where, known in ((name, folder, None), ("corrected", out + "/onto/windings", given), ("renumbered", out + "/renumbered", given))}
        with open(out + "/part.json", "w") as f:
            json.dump({who: {n: v for n, v in zip(held, q.tolist())} for who, q in asked.items()}, f)
        for who, q in asked.items():
            print(f"{who:14s} the {len(held)} fibres of part {a.part}: {100 * (q[:, 0] / q[:, 1]).mean():.1f} % of the points on a wrong winding (of all points {100 * q[:, 0].sum() / q[:, 1].sum():.1f} %)", flush=True)
    if not a.every:  # else it would have been given what it is asked
        call("eval/benchmark_0332.py", f"{name}={folder}", f"corrected={out}/onto/windings", f"renumbered={out}/renumbered", "--json", out + "/benchmark.json")


if __name__ == "__main__":
    main()
