#!/usr/bin/env python3
"""PHerc0332: what if somebody miscounts one of the few fibres whose windings put the whole scroll right?  Part of TurnLinks, MIT licence.

    python3 miscounted_0332.py OUT OTHER --part K [--spread 9] [--right] [--fibres FOLDER] [--json FILE.json]

OUT is the run that remake_0332.py RUN NAME=WINDINGS OUT --part K --until solve leaves: another unrolling as a witness, and no fibre given yet.
Nine numbered fibres are chosen as in remake_0332.py --spread 9 --table, from the core to the rim, with one whole number for each. First all
nine numbers are right, then each of them in turn is one too high, and one too low: nineteen tables (--right: only the first). What does the step
say that puts windings right all the way round (few() in src/tl_numbered.py), whom does it name as miscounted, and how many points of the fibres
that are held back in this part have a wrong number afterwards? Asked at the numbers of the pieces of sheet, before the fibres become marks: that
takes seconds for each table instead of half an hour."""

import argparse
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import benchmark_0332 as B
import counts
import remake_0332
import tl_live
import tl_numbered


def asked(run, table, fibres, held):
    """What is said with this table, whose numbers the others contradict (and of which fibres one or the other has to be wrong), and for each held-back
    fibre how many of its points have a wrong number before it is said, how many afterwards, and all"""
    def wrong():
        value, many = np.unique(given.off(), return_counts=True)  # the count may begin elsewhere: as most points of the given fibres say
        off = test.off() != value[many.argmax()]
        return [int(off[test.fibre == f].sum()) for f in those]

    live = tl_live.Live(run)
    given, test = tl_numbered.from_files([table], more=[fibres])(live), counts.Points(live, held)
    those = np.unique(test.fibre)
    before, said, after = wrong(), tl_numbered.few(live, given, 12, given.many()), wrong()
    usual, order = tl_numbered.along(live, given)
    live.close()
    ways = tl_numbered.lone(order, usual)
    alone = [str(f) for f in ways[0] if all(f in q for q in ways)]
    either = [str(f) for f in order if any(f in q for q in ways) and str(f) not in alone]
    return [[q["winding"], q["more"], q["changed"]] for q in said], alone, either, {str(f): [b, w, int((test.fibre == f).sum())] for f, b, w in zip(those, before, after)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("other", help="only a name")
    ap.add_argument("--part", type=int, choices=range(5), required=True)
    ap.add_argument("--spread", type=int, default=9)
    ap.add_argument("--right", action="store_true", help="only with the right numbers")
    ap.add_argument("--fibres", help="a folder with other fibres")
    ap.add_argument("--json")
    a = ap.parse_args()
    names, files = sorted(set(B.numbered("train")[2].tolist())), a.fibres or remake_0332.fetched()
    held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[a.part :: 5]]
    there = {n for n in names if n not in held and os.path.exists(f"{files}/{n}")}
    some = remake_0332.spread(there, a.spread, [31, a.part])  # the same as remake_0332.py --spread gives in this part
    fibres, table, rows = a.run + "/fibres_given.json", a.run + "/table_given.csv", []
    with open(fibres, "w") as f:
        json.dump(dict(type="vc3d_fiber_collection", point_collections=[dict(json.load(open(f"{files}/{n}")), filename=n) for n in some]), f)
    remake_0332.table_of(a.run, some, table)
    with open(table, newline="") as f:
        right = sorted(csv.DictReader(f), key=lambda q: int(q["winding"]))
    for which, more in [(None, 0), *((k, d) for k in range(0 if a.right else len(right)) for d in (1, -1))]:
        with open(table, "w", newline="") as f:
            w = csv.DictWriter(f, list(right[0]))
            w.writeheader()
            w.writerows(dict(q, winding=int(q["winding"]) + more * (k == which)) for k, q in enumerate(right))
        said, *these, wrong = asked(a.run, table, fibres, held)
        named, either = ([[q["fibre"].removesuffix(".json") for q in right].index(f) for f in some] for some in these)  # as places in the table, from the core outward
        rows.append(dict(miscounted=which, by=more, said=said, named=named, either=either, wrong=wrong))
        mean, mostly = ([f(q) for q in zip(*((b / n, w / n) for b, w, n in wrong.values()))] for f in (lambda q: f"{100 * np.mean(q):.1f}", lambda q: str(sum(v > 0.5 for v in q))))
        print(f"{a.other}, part {a.part}: {'all numbers right' if which is None else f'number {which + 1} of {len(right)} from the core is off by {more:+d}'}: {said}, names {[k + 1 for k in named]}{f' or one of {[k + 1 for k in either]}' if either else ''}; "
              f"of the held-back points {' -> '.join(mean)} % wrong, {' -> '.join(mostly)} of {len(wrong)} fibres mostly", flush=True)
        if a.json:
            with open(a.json, "w") as f:
                json.dump(dict(other=a.other, part=a.part, windings=[int(q["winding"]) for q in right], rows=rows), f)


if __name__ == "__main__":
    main()
