#!/usr/bin/env python3
"""PHerc0332: do a few counted fibres put our own numbers right, too, those from the scan alone?  Part of TurnLinks, MIT licence.

    python3 own_0332.py RUN OUT --part K [--counted 9 17 35] [--only] [--fibres FOLDER] [--mem GB] [--threads N] [--json FILE.json]

RUN is the solved PHerc0332 (turnlinks.py unpack PHerc0332 .../PHerc0332_solved_{1,2,3}.zip): numbered from the scan, without any fibre and
without another unrolling. Of the team's training fibres a fifth of those with a number is held back in part K, the same as in remake_0332.py.
All others are given as marks, without their numbers, as in a scroll where people have traced and nobody has counted (turnlinks.py marks OUT
FIBRES). Then the same again, and 9, 17 or 35 of them have one counted number each, in a table (--rings), chosen from the core to the rim as by
remake_0332.py --spread. --only: these few fibres alone are given, and no others. How many points of the held-back fibres have a wrong number,
before and after? Asked at the numbers of the pieces of sheet. One number is free for the whole scroll, where the count begins: as most points
of the fibres with a given number say, and where none is given, as most points of all numbered fibres that are not held back say."""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
sys.path[:0] = [HERE, SRC]
import benchmark_0332 as B
import counts
import remake_0332
import tl_live
import tl_numbered


def wrong(run, held, known):
    """For each held-back fibre the points with a wrong number, and all that lie on a piece of sheet"""
    live = tl_live.Live(run)
    given, test = counts.Points(live, known), counts.Points(live, held)
    value, many = np.unique(given.off(), return_counts=True)
    off = test.off() != value[many.argmax()]
    live.close()
    return {str(f): [int(off[test.fibre == f].sum()), int((test.fibre == f).sum())] for f in np.unique(test.fibre)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out", help="a folder for the trials; it is made anew for each")
    ap.add_argument("--part", type=int, choices=range(5), required=True)
    ap.add_argument("--counted", type=int, nargs="*", default=[9, 17, 35])
    ap.add_argument("--only", action="store_true", help="give the counted fibres alone")
    ap.add_argument("--fibres", help="a folder with other fibres")
    ap.add_argument("--mem", type=float, default=4)
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--json")
    a = ap.parse_args()
    team = {f: set(B.numbered(f)[2].tolist()) for f in ("train", "held")}
    names = sorted(team["train"])
    held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[a.part :: 5]]
    files = {os.path.basename(f): f for f in glob.glob((a.fibres or remake_0332.fetched()) + "/**/*.json", recursive=True)}
    files = {k: f for k, f in sorted(files.items()) if k not in team["held"] and k not in held}
    others, rows = sorted(set(files) & team["train"]), []

    def told(what, counted, given, said, q):
        rows.append(dict(what=what, counted=counted, fibres=given, rings=said, wrong=q))
        share = [w / n for w, n in q.values()]
        print(f"part {a.part}: {what}: {100 * np.mean(share):.1f} % of the points of a held-back fibre have a wrong number, {sum(v > 0.5 for v in share)} of {len(q)} fibres mostly; put right: {said}", flush=True)
        if a.json:
            with open(a.json, "w") as f:
                json.dump(dict(part=a.part, rows=rows), f)

    told("from the scan alone", 0, 0, [], wrong(a.run, held, others))
    for n in [0] * (not a.only) + a.counted:
        shutil.rmtree(a.out, ignore_errors=True)
        shutil.copytree(a.run, a.out, ignore=shutil.ignore_patterns("live"))  # with the times of the files: by them it knows that the state belongs to these numbers
        marks, table = a.out + "/fibres_given.json", a.out + "/table_given.csv"
        some = remake_0332.spread(set(others), n, [31, a.part]) if n else []  # the same as remake_0332.py --spread gives in this part
        given = {k: files[k] for k in (some if a.only else files)}
        with open(marks, "w") as f:
            json.dump(dict(type="vc3d_fiber_collection", point_collections=[dict(json.load(open(q)), filename=k) for k, q in given.items()]), f)
        said, rings = [], []
        if n:
            remake_0332.table_of(a.out, set(some), table)
            said, rings = tl_numbered.first(a.out, tl_numbered.from_files([table], more=[marks]))[0], ["--rings", table]  # only to keep what it says; the next line does it again
            said = [(q["winding"], q["more"], q["changed"]) for q in said]
        subprocess.run([sys.executable, "-W", "ignore", f"{SRC}/tl_marks.py", a.out, marks, *rings, "--mem", str(a.mem), "--threads", str(a.threads)], check=True)
        told(f"{len(given)} fibres" + (f", {n} of them counted" if n else ", nobody has counted"), n, len(given), said, wrong(a.out, held, some or others))


if __name__ == "__main__":
    main()
