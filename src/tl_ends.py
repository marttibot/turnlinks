#!/usr/bin/env python3
"""A part of a scroll that counts like the whole.  Part of TurnLinks, MIT licence.

usage: tl_ends.py RUN [NAME] [--ties 10000]

RUN: some planes of a scroll, after tl_witness.py and before the numbers. NAME: the witness that knows the whole scroll, for example our
published closed windings (without it the first one).

Where a roll is broken, two pieces of it can hang together only above or below these planes. A witness is asked about neighbours, so
nothing here says how many windings lie between the two pieces, and a few weak hints decide: in one part of PHerc. 826 half of the sheets
came out four windings off. But the sheets go on beyond the first and the last plane, and there the whole scroll has a number for them.
So the pieces of sheet in the first and in the last layer of windows are tied to the number that they have in NAME, some thousand of them,
each as firmly as a clear link holds two neighbours. In between nothing is held, and a fibre moves what it moves.

This writes RUN/marks.bin, where the marks of people go, too: so it is for a run without any."""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
from tl_marks import RECORD

LAYER = 24  # planes in a layer of windows
CLEAR = 500  # of 1000: how sure the winding of a piece has to be in NAME


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--ties", type=int, default=10000)
    a = ap.parse_args()
    with open(a.run + "/run.json") as f:
        about = json.load(f)
    names = list(about.get("witnesses") or {})
    if not names or a.name and a.name not in names:
        sys.exit(f"this run has no witness {a.name or ''} (tl_witness.py)")
    if os.path.exists(a.run + "/marks_from.json"):
        sys.exit("this run has marks of people, they would be lost")
    j, chunk, index, number, top = names.index(a.name) if a.name else 0, [], [], [], -1
    for c in about["chunks"]:
        s = np.fromfile(f"{a.run}/{c}.sl", np.float32).reshape(-1, 14)
        said = np.fromfile(f"{a.run}/{c}.wit", np.int16).reshape(len(s), len(names), 2)[:, j]
        new = (s[:, 0] > top) & (s[:, 9] > 0.15)  # a layer that two chunks share counts once
        top = max(top, s[:, 0].max(initial=-1))
        end = (s[:, 2] < about["z0"] + LAYER) | (s[:, 2] >= about["z1"] - LAYER)
        i = np.flatnonzero(new & end & (said[:, 1] > CLEAR))
        chunk.append(np.full(len(i), int(c[1:]), np.int32))
        index.append(i.astype(np.int32))
        number.append(said[i, 0].astype(np.int32))
    chunk, index, number = (np.concatenate(v) for v in (chunk, index, number))
    if len(number) < 2:
        sys.exit("no piece of sheet at the ends has a clear winding there")
    some = np.random.default_rng(1).permutation(len(number))[: a.ties + 1]
    at = np.abs(2 * number[some] - number[some].min() - number[some].max()).argmin()  # from the middle none is far: a page keeps these steps in one byte
    hub, rest = some[at], np.delete(some, at)
    r = np.zeros(len(rest), RECORD)
    r["chunk_a"], r["a"], r["chunk_b"], r["b"], r["d"], r["weight"] = chunk[rest], index[rest], chunk[hub], index[hub], number[hub] - number[rest], 1
    r.tofile(a.run + "/marks.bin")
    print(f"{len(rest):,} of {len(number):,} pieces of sheet in the first and the last layer are tied to their windings in {names[j]}, {number.max() - number.min() + 1} windings")


if __name__ == "__main__":
    main()
