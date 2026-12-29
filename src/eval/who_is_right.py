#!/usr/bin/env python3
"""Two unrollings of Scroll 1 count differently: who is right? The marks of people decide.  Part of TurnLinks, MIT licence.

usage: who_is_right.py CONFIG FOLDER ours=OUT/surfaces other=WINDINGS [more=...] [--apart 2] [--json OUT.json] [--csv SHEETS.csv]

FOLDER    of `handmade.py fetch`: lines across the sheets on which people have numbered every sheet
results   like in handmade.py; the first one is compared with every other one
--apart   two marks of one line at most so many sheets apart are compared (default 2)
--csv     the marked sheets on which only the first result has a surface, with their coordinates in the scan

1. On how many marked sheets does a result have no surface within 63 um?
2. From one marked sheet to the next one: does the number stay the same, rise by one, or by more (a sheet counted twice)?
3. Where the first result counts more or less than another one between two marks: with whom do the people agree? The
   range in brackets holds 90 % of the values when whole lines are drawn again at random.
"""

import argparse
import collections
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handmade as H  # noqa: E402


def sheet_numbers(lines, core, sense, result):
    """For every line the number of every marked sheet, followed round the core (nan: no surface within 63 um), and the
    winding of the result on it"""
    number, _ = result.at(np.concatenate([p for _, p, _ in lines]).astype(np.float32))
    out, winding, at = [], [], 0
    for _, p, _ in lines:
        a = H.turns_round(core, p)
        a = np.concatenate([a[:1], a[0] + np.cumsum(np.diff(a) - np.round(np.diff(a)))])
        winding.append(number[at : at + len(p)])
        out.append(np.asarray(H.sheet_number(winding[-1], a, result.cut, sense), float))
        at += len(p)
    return out, winding


def steps(lines, numbers):
    """What a result counts from one marked sheet to the next: {0: ..., 1: ..., 2: ...}"""
    count = collections.Counter()
    for (_, _, w), n in zip(lines, numbers):
        ok = np.isfinite(n[1:]) & np.isfinite(n[:-1]) & (np.diff(w) == 1)
        count.update(np.diff(n)[ok].astype(int).tolist())
    return count


def differ(lines, ours, theirs, apart):
    """{more or less: pairs of marks, on so many lines, people agree with the first result, with the other one}, and the
    share of the first result in all decided cases, with its range"""
    out, by_line = {k: dict(pairs=0, lines=set(), ours=0, theirs=0) for k in ("more", "less")}, collections.defaultdict(lambda: np.zeros(2))
    for i, ((_, _, w), a, b) in enumerate(zip(lines, ours, theirs)):
        both = np.flatnonzero(np.isfinite(a) & np.isfinite(b))
        for s, p in enumerate(both):
            for q in both[s + 1 :]:
                true = w[q] - w[p]
                if not 1 <= true <= apart or a[q] - a[p] == b[q] - b[p]:
                    continue
                r = out["more" if a[q] - a[p] > b[q] - b[p] else "less"]
                r["pairs"] += 1
                r["lines"].add(i)
                r["ours"] += int(a[q] - a[p] == true)
                r["theirs"] += int(b[q] - b[p] == true)
                by_line[i] += a[q] - a[p] == true, b[q] - b[p] == true
    for r in out.values():
        r["lines"] = len(r["lines"])
    sides = np.array(list(by_line.values())).reshape(-1, 2)
    if sides.sum():
        drawn = sides[np.random.default_rng(0).integers(0, len(sides), (2000, len(sides)))].sum(1)
        drawn = drawn[drawn.sum(1) > 0]  # a draw in which no case is decided says nothing
        share = drawn[:, 0] / drawn.sum(1)
        out["share"] = [float(sides[:, 0].sum() / sides.sum()), *(float(v) for v in np.percentile(share, [5, 95]))]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("folder")
    ap.add_argument("results", nargs="+", metavar="NAME=RESULT")
    ap.add_argument("--apart", type=int, default=2)
    ap.add_argument("--json")
    ap.add_argument("--csv")
    a = ap.parse_args()
    with open(a.config) as f:
        config = json.load(f)
    core, sense = np.array([[c[0], c[-2], c[-1]] for c in config["core"]], float), config["chirality"]
    lines = H.load_lines(a.folder)
    sources = [H.open_result(t, config) for t in a.results]
    found = {name: sheet_numbers(lines, core, sense, r) for name, r in sources}
    first, others = sources[0][0], [name for name, _ in sources[1:]]
    numbers = {name: n for name, (n, _) in found.items()}
    marks = sum(len(w) for _, _, w in lines)
    out = dict(lines=len(lines), marks=marks, apart=a.apart, without={}, steps={}, differ={})
    print(f"{marks} marked sheets on {len(lines)} lines")
    for name, n in numbers.items():
        out["without"][name] = int(sum((~np.isfinite(v)).sum() for v in n))
        c = steps(lines, n)
        total = sum(c.values())
        out["steps"][name] = dict(steps=total, same=c[0], one=c[1], more=sum(v for k, v in c.items() if k > 1))
        print(f"{name}: no surface on {out['without'][name]}; {total} steps to the next sheet:", end=" ")
        print(f"the same number {c[0]}, one {c[1]} ({100 * c[1] / total:.1f} %), more {out['steps'][name]['more']}")
    alone = [(i, j) for i, n in enumerate(numbers[first]) for j in np.flatnonzero(np.isfinite(n)) if all(np.isnan(numbers[o][i][j]) for o in others)]
    nobody = [(i, j) for i, n in enumerate(numbers[first]) for j in np.flatnonzero(np.isnan(n)) if all(np.isnan(numbers[o][i][j]) for o in others)]
    out.update(only_first=len(alone), nobody=len(nobody))
    print(f"no other result has a surface on {len(alone) + len(nobody)} marked sheets; {first} has one on {len(alone)} of them")
    for name in others:
        out["differ"][name] = differ(lines, numbers[first], numbers[name], a.apart)
        for k in ("more", "less"):
            r = out["differ"][name][k]
            who = f"people agree with {first} {r['ours']} times, with {name} {r['theirs']} times"
            print(f"{first} counts {k} than {name}: {r['pairs']} pairs of marks on {r['lines']} lines; {who}")
        if "share" in out["differ"][name]:
            share = " ".join(f"{100 * v:.0f}" for v in out["differ"][name]["share"])
            print(f"    all cases that are decided: {first} is right in {share} % (share, and its range)")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            table = csv.writer(f)
            table.writerow(["line", "sheet_on_the_line", "winding", "x", "y", "z"])
            for i, j in alone:
                name, p, w = lines[i]
                table.writerow([name, int(w[j]), int(found[first][1][i][j]), *(round(float(v) * 8 + 3.5) for v in p[j][::-1])])
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
