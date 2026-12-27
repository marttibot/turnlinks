#!/usr/bin/env python3
"""Finds the turning sense of artificial scrolls whose sense is known.  Part of TurnLinks, MIT licence.

usage: test_sense.py          exit code 1 if a check fails

The scroll of test_join.py, with wrong and missing links, runs clockwise on its way outward: +1. Its mirror image runs
counter-clockwise: -1. In the third one no link leads across a ray from the core. No turn closes there, both senses cost
the same, and the answer must be "not decided". The commands are those of a user.
"""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
sys.path[:0] = [HERE, SRC]
from test_join import ROW, artificial_scroll, chunks_of, equal, label
from tl_sense import verdict

SIZE = 22  # windows per side of the artificial scroll


def sheetlets(folder, chunk):
    return np.fromfile(f"{folder}/{chunk}.sl", np.float32).reshape(-1, 14)


def mirror(folder):
    """Turns y round, so that the scroll runs the other way."""
    for c in chunks_of(folder):
        s = sheetlets(folder, c)
        s[:, 1] = (SIZE - 1 - s[:, 1] // ROW) * ROW + s[:, 1] % ROW
        s[:, [3, 6]] *= -1  # y of the centre and of the normal
        s.tofile(f"{folder}/{c}.sl")


def cut_open(folder):
    """Takes away the links that lead across the ray to the left of the core."""
    for c in chunks_of(folder):
        y, x = sheetlets(folder, c)[:, 3:5].T
        links = np.fromfile(f"{folder}/{c}.wrel", np.int32).reshape(-1, 3)
        a, b = links[:, 0], links[:, 1]
        across = (x[a] < 0) & (x[b] < 0) & ((y[a] < 0) != (y[b] < 0))
        links[~across].tofile(f"{folder}/{c}.wrel")


def configure(folder, sense):
    """What the configuration says about the sense; None = nothing."""
    given, chunks = {} if sense is None else dict(chirality=sense), chunks_of(folder)
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(scroll="artificial scroll", chunks=chunks, **given), f)
    with open(folder + "/solve.cfg", "w") as f:
        f.write("".join(f"{k} {v}\n" for k, v in given.items()) + "cut 0\ncore 0 0 0\n")


def find(folder, *options):
    """Runs the command; returns its exit code, its output, and what it writes with --json."""
    file = folder + ".json"
    cmd = [sys.executable, f"{HERE}/../turnlinks.py", "sense", folder, "--blocks", "3", "--threads", "1", *options]
    p = subprocess.run([*cmd, "--json", file], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if not os.path.exists(file):
        sys.exit(p.stdout)
    with open(file) as f:
        found = json.load(f)
    os.remove(file)
    return p.returncode, p.stdout, found


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as work:
        folder = work + "/scroll"
        truth = artificial_scroll(folder)
        files = lambda: sorted((f.name, f.stat().st_mtime_ns) for f in os.scandir(folder))
        for way, true, given in (("clockwise", 1, -1), ("counter-clockwise", -1, None)):
            if true < 0:
                mirror(folder)
            configure(folder, given)
            before = files()
            code, text, found = find(folder, "--curve")
            cost = np.array(list(found["sum"].values()))  # for -3 ... +3
            name = f"{way}: {found['sense']}, cost " + " ".join(f"{v:.0f}" for v in cost)
            check(name, code == 0 and found["sense"] == true and cost.argmin() - 3 == true)
            check("  one valley", (np.diff(cost, 2) > -0.2).all())
            check("  a warning only if the configuration is wrong", ("WARNING" in text) == (given == -true))
            check("  run folder unchanged", files() == before)

        # a run without a direction: the label stage refuses, --write finds the sense, and the numbers are right
        cmd = [sys.executable, f"{SRC}/tl_parts.py", folder, "--threads", "1"]
        refused = subprocess.run(cmd, capture_output=True, text=True)
        check("no label stage without a turning sense", refused.returncode == 1 and "chirality" in refused.stderr)
        find(folder, "--write")
        summary, numbers = label(folder)
        same = equal(numbers, truth)
        check(f"with --write: {100 * same:.2f} % true numbers (>= 99)", summary["chirality"] == -1 and same >= 0.99)

        for c in chunks_of(folder):  # as after the stage "sheets" alone: the outward sides are found again
            os.remove(f"{folder}/{c}.ori")
        again = np.array(list(find(folder, "--curve")[2]["sum"].values()))
        check("the same costs without the stage orient", np.allclose(again, cost, rtol=0.01))

        cut_open(folder)
        code, text, found = find(folder, "--write")
        check(f"no closed turn: {found['sense']}, {found['reason']}", found["sense"] is None and code == 1)
    # costs for -1 and +1 in each block, and the answer
    rule = [([(100, 110), (110, 105)], None), ([(1000, 1002)], None), ([(1000, 1002)] * 6, -1), ([(1000, 980)], 1)]
    for blocks, answer in rule:
        found, reason = verdict([{-1: a, 1: b} for a, b in blocks])
        check(f"costs {blocks[0]} ..., {len(blocks)} blocks: {found}, {reason}", found == answer)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
