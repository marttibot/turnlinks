#!/usr/bin/env python3
"""May a new fit of PHerc0332 take the place of an old one? This asks the program by which the team decides it, eval/promote.py of its data
set.  Part of TurnLinks, MIT licence.

    python3 promote.py NEW [NEW ...] --against OLD [OLD ...] [--out VERDICT.json]

    python3 promote.py T --against NTW                        arm T of docs/FIT.md against the team's present recipe
    python3 promote.py my_s1.json my_s2.json --against NTW    a fit of your own

NEW, OLD  the name of a fit, for both of its seeds: one of scores/ (T, NTW ...), or FR20 or WC21, which the team has published. Or score
          files, scores_trim.json as the team's scorer writes them: one for every seed, in the same order on both sides

The program and what it reads are fetched once from the data set and kept in cache/, not in this repository: the 51 lines (190 MB), the umbilicus,
and meta.json of the 597 held-back patches, which says where in the scroll a patch lies. Two of its files are changed before they run:

  promote.py     the folders of the team's workstation become the ones here
  slice_eval.py  the same; and it does not load PyTorch and the fitter, because of all that is in it only the reading of the lines is needed

So this needs no graphics card and no fitter. Above what the program says stands one line of ours, the first measure of docs/FIT.md: how many of a
held-back fibre's points lie on a wrong winding, in the mean of the fibres, NEW less OLD, and how far that moves if any one fibre is left out."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT + "/src/eval", ROOT + "/src"]
import common as C
from eval_0332 import BASE, DATA

COPY = DATA + "/promote/"  # the files of the data set, under the same names
LINES = "slice_lines/PHerc0332_vcslices.volpkg.json/"
PATCHES = "graph_patches/v1/band_graph_4000/"
WORKSTATION = "/media/djosey/nvme4/"


def get(name):
    """Local copy of a file of the data set"""
    if not C.cached(BASE + name, COPY + name):
        sys.exit(f"there is no {BASE}{name}")
    return COPY + name


def get_all(names):
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(get, names))


def score_files(names):
    """The files that these names stand for"""
    out = []
    for n in names:
        if n.endswith(".json"):
            out.append(n)
        elif os.path.exists(f"{HERE}/scores/{n}_s1.json"):
            out += [f for f in (f"{HERE}/scores/{n}_s{s}.json" for s in (1, 2)) if os.path.exists(f)]
        else:
            out += [get(f"{n.lower()}/results/s{s}/scores_trim.json") for s in (1, 2)]
    return out


def changed(name, to, changes):
    """A program of the data set, written into a folder with these changes. Each of the old texts must be in it once"""
    with open(get(name)) as f:
        text = f.read()
    for old, new in changes:
        if text.count(old) != 1:
            sys.exit(f"{BASE}{name} is not the one that we know: {text.count(old)} times {old!r}")
        text = text.replace(old, new)
    with open(f"{to}/{os.path.basename(name)}", "w") as f:
        f.write(text)


def first_measure(new, old):
    """The line that docs/FIT.md promises and the team's program does not have"""
    shares = []
    for path in new + old:
        with open(path) as f:
            shares.append({n: 100 * v["off"] / v["evaluated"] for n, v in json.load(f)["anchors_held"]["fibers"].items() if v["evaluated"]})
    names, k = sorted(set.intersection(*map(set, shares))), len(new)
    seeds = [[a[n] - b[n] for n in names] for a, b in zip(shares[:k], shares[k:])]
    mean = [sum(d) / k for d in zip(*seeds)]
    without = {n: (sum(mean) - m) / (len(names) - 1) for n, m in zip(names, mean)}
    low, high = min(without, key=without.get), max(without, key=without.get)
    say = ", ".join(f"{sum(d) / len(names):+.2f}" for d in seeds)
    print(f"{len(names)} held-back fibres, points on a wrong winding, new less old: {say}, mean {sum(mean) / len(names):+.2f} points. With one fibre left out")
    print(f"the mean lies between {without[low]:+.2f} (without {low}) and {without[high]:+.2f} (without {high})\n", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("new", nargs="+", metavar="NEW")
    ap.add_argument("--against", nargs="+", required=True, metavar="OLD")
    ap.add_argument("--out", metavar="VERDICT.json", help="writes the verdict with all its numbers")
    a = ap.parse_args()
    new, old = score_files(a.new), score_files(a.against)
    if len(new) != len(old):
        sys.exit(f"{len(new)} score files against {len(old)}: it takes one for every seed on both sides")

    with open(new[0]) as f:
        get_all(f"{PATCHES}{n}/meta.json" for n in json.load(f)["held_patches"]["patches"])
    if not os.path.isdir(COPY + LINES) or len(os.listdir(COPY + LINES)) < 51:  # their names stand in the listing of the server
        get_all(LINES + n for n in re.findall(r'href="([^"/]+\.json)"', C.fetch(BASE + LINES).decode()))
    with tempfile.TemporaryDirectory() as here:
        os.makedirs(here + "/dataset")
        shutil.copy(get("umbilicus/umbilicus.json"), here + "/dataset")
        fitter = "import flatten_spiral_checkpoint as fsc, sample_spiral\nfrom checkpoint_io import load_checkpoint_cpu\n"
        changed(
            "eval/slice_eval.py",
            here,
            [(f"D = '{WORKSTATION}spiral_0332'", f"D = {here!r}"), ("import numpy as np, torch\n", "import numpy as np\n"), (fitter, "")],
        )
        changed(
            "eval/promote.py",
            here,
            [(f"'{WORKSTATION}spiral_0332/work'", repr(here)), (f"f'{WORKSTATION}fibers/PHerc0332_vcslices.volpkg.json'", repr(COPY + LINES))],
        )
        out = os.path.abspath(a.out or here + "/verdict.json")
        command = [sys.executable, here + "/promote.py", "--cand", *new, "--ref", *old, "--patch-meta-dir", COPY + PATCHES, "--out", out]
        done = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=False)
    first_measure(new, old)
    print(done.stdout if a.out else done.stdout.replace(f"written {out}\n", ""), end="")
    sys.exit(done.returncode)


if __name__ == "__main__":
    main()
