#!/usr/bin/env python3
"""count.py ANSWERS.csv [MORE.csv ...] [--key KEY.json] [--json OUT.json] : the readers' answers against the key.

ANSWERS.csv: name,answer,confidence (answer: A, B, neither or unsure; confidence 1 to 3), one file per reader. For each reader, and for
the places where two readers give the same letter: how often the controls are right, and at the test places the share of TurnLinks
among the answers A or B, with the exact 95 % interval (Clopper and Pearson), per scroll and together; then the same with
confidence 2 and 3 only, and at the places where the scan shows the sheets as clearly as at the controls (PLAN_ADDED.md). What counts
is fixed in PLAN.md: the share over all scrolls, for each reader."""
import argparse
import csv
import itertools
import json
import os
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAR = 12.0  # grey steps: the dark lines beside the sheet are this deep at every control ("depth" in the key, the median over the way)
SAYS = {"a": "A", "b": "B", "neither": "neither", "none": "neither", "n": "neither", "unsure": "unsure", "u": "unsure", "?": "unsure", "": "unsure"}


def exact(k, n, level=0.95):
    """Clopper-Pearson interval of k out of n"""
    if not n:
        return None
    tail = (1 - level) / 2
    above = lambda p: sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))  # chance of k or more
    below = lambda p: sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))  # chance of k or fewer

    def find(f, rising):
        a, b = 0.0, 1.0
        for _ in range(60):
            m = (a + b) / 2
            if (f(m) < tail) == rising:
                a = m
            else:
                b = m
        return (a + b) / 2

    return [0.0 if k == 0 else find(above, True), 1.0 if k == n else find(below, False)]


def read(file, key):
    out, strange = {}, []
    with open(file, newline="", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if not row or not row[0].strip() or row[0].strip().lower() == "name":
                continue
            name = os.path.basename(row[0].strip())
            name = name.rsplit(".", 1)[0] if name.lower().endswith((".jpg", ".png")) else name
            say = SAYS.get(row[1].strip().lower()) if len(row) > 1 else None
            if name not in key or say is None or name in out:
                strange.append(",".join(row))
                continue
            digits = "".join(c for c in row[2] if c.isdigit()) if len(row) > 2 else ""
            out[name] = (say, int(digits[0]) if digits else 1)
    return out, strange


def is_clear(k):
    """A test place where the scan shows the sheets as clearly as at the controls, on the ways of the two programs taken together"""
    depth = [d for d in k.get("depth") or [] if d == d]
    return bool(depth) and sum(depth) / len(depth) >= CLEAR


def tally(answers, key, sure=1):
    """answers: name -> (answer, confidence). Counts of the controls and of the test places, per scroll and together"""
    scrolls = sorted({k["scroll"] for k in key.values()})
    out = {}
    for part in [*scrolls, "all"]:
        r = dict(control=dict(right=0, wrong=0, neither=0, unsure=0), test=dict(turnlinks=0, sheetwalk=0, neither=0, unsure=0))
        for name, k in key.items():
            if name not in answers or part not in ("all", k["scroll"]):
                continue
            say, conf = answers[name]
            if conf < sure:
                continue
            if say in "AB":
                r[k["kind"]][("right" if say == k["right"] else "wrong") if k["kind"] == "control" else k[say]] += 1
            else:
                r[k["kind"]][say] += 1
        c, t = r["control"], r["test"]
        n, m = c["right"] + c["wrong"], t["turnlinks"] + t["sheetwalk"]
        r["control"].update(share_right=c["right"] / n if n else None, interval=exact(c["right"], n), share_right_of_all=c["right"] / (n + c["neither"] + c["unsure"]) if n else None)
        r["test"].update(share_turnlinks=t["turnlinks"] / m if m else None, interval=exact(t["turnlinks"], m), share_sheetwalk=t["sheetwalk"] / m if m else None, interval_sheetwalk=exact(t["sheetwalk"], m))
        out[part] = r
    return out


def show(title, res):
    pc = lambda v: "-" if v is None else f"{100 * v:.0f} %"
    span = lambda v: "" if v is None else f" ({100 * v[0]:.0f} to {100 * v[1]:.0f})"
    print(f"\n{title}\n  {'':6s}{'controls right':28s}{'neither/unsure':16s}{'TurnLinks':24s}{'sheetwalk':24s}neither/unsure")
    for part, r in res.items():
        c, t = r["control"], r["test"]
        print(f"  {part:6s}{str(c['right']) + ' of ' + str(c['right'] + c['wrong']) + ', ' + pc(c['share_right']) + span(c['interval']):28s}{str(c['neither']) + '/' + str(c['unsure']):16s}"
              f"{str(t['turnlinks']) + ', ' + pc(t['share_turnlinks']) + span(t['interval']):24s}{str(t['sheetwalk']) + ', ' + pc(t['share_sheetwalk']) + span(t['interval_sheetwalk']):24s}{t['neither']}/{t['unsure']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("answers", nargs="+")
    ap.add_argument("--key", default=HERE + "/key.json")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.key) as f:
        key = json.load(f)
    readers, out = {}, {}
    print(len(key), "images:", sum(k["kind"] == "test" for k in key.values()), "test places,", sum(k["kind"] == "control" for k in key.values()), "controls. Shares among the answers A or B, exact 95 % intervals")
    for i, file in enumerate(a.answers):
        name = os.path.splitext(os.path.basename(file))[0]
        name = name if name not in readers else f"{name}_{i + 1}"
        readers[name], strange = read(file, key)
        print(f"{name}: {len(readers[name])} answers, {len(key) - len(readers[name])} missing" + (f", {len(strange)} lines not understood: {strange[:5]}" if strange else ""))
    plain = {n: k for n, k in key.items() if k["kind"] == "control" or is_clear(k)}
    print(f"{sum(k['kind'] == 'test' for k in plain.values())} of the test places are as clear as the controls")
    for name, r in readers.items():
        out[name] = {"all answers": tally(r, key), "confidence 2 and 3": tally(r, key, 2), "clear places": tally(r, plain)}
        show(f"{name}, all answers   <- the main number: row all", out[name]["all answers"])
        show(f"{name}, confidence 2 and 3 only", out[name]["confidence 2 and 3"])
        show(f"{name}, places as clear as the controls", out[name]["clear places"])
    for (n1, r1), (n2, r2) in itertools.combinations(readers.items(), 2):
        both = [n for n in key if n in r1 and n in r2]
        letters = [n for n in both if r1[n][0] in "AB" and r2[n][0] in "AB"]
        same = {n: (r1[n][0], min(r1[n][1], r2[n][1])) for n in letters if r1[n][0] == r2[n][0]}
        print(f"\n{n1} and {n2}: the same answer at {sum(r1[n][0] == r2[n][0] for n in both)} of {len(both)}; both a letter at {len(letters)}, the same letter at {len(same)} of these"
              f" (controls {sum(key[n]['kind'] == 'control' for n in same)} of {sum(key[n]['kind'] == 'control' for n in letters)}, test places {sum(key[n]['kind'] == 'test' for n in same)} of {sum(key[n]['kind'] == 'test' for n in letters)})")
        pair = out[f"{n1} + {n2}"] = {"the same letter": tally(same, key), "the same letter, both with confidence 2 or 3": tally(same, key, 2), "the same letter, places as clear as the controls": tally(same, plain)}
        for title, res in pair.items():
            show(f"{n1} and {n2}, {title}", res)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
