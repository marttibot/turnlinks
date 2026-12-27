#!/usr/bin/env python3
"""Finds the turning sense of a scroll ("chirality" in the configuration) from the data.
Part of TurnLinks, MIT licence.

usage: tl_sense.py RUN [--blocks 6] [--curve] [--threads N] [--config CONFIG.json] [--json FILE] [--write]

RUN is a run folder after the stage "sheets". The outward sides (.ori) are found here if the run has none yet, and the
evidence (.wrel .den) is used if it is there. turnlinks.py sense makes the chunks too, if there are none.

The sense tells how the number of a sheet changes where it crosses the numbering cut towards growing angle: +1 = the
sheet runs clockwise on its way outward, -1 = counter-clockwise, in a picture with y pointing down. With the wrong sense
every sheet is two numbers off after each turn. Links must break for that on every turn, and this costs. So a few
chunks, spread over the height, are labelled with both senses, each chunk by itself: the right sense costs less.
The answer is "not decided" if the chunks disagree, or if the sums of their costs differ by less than 0.1 %. Fewer than
five chunks can agree by chance: then 1 % is needed.

--curve tries every whole number from -3 to +3. The curve has one valley only, because the cost is convex. Where whole
turns close firmly, its lowest point is the true sense, and the cost rises by some per cent with every step away from
it. The bend of the curve at a number measures the weight of the turns that close with this number. Its shares are
printed too; they should have a peak at the true sense. A flat valley without a peak means that few links hold whole
turns together: then the numbers of sheets on opposite sides of the scroll do not fit together well.

Nothing in RUN is changed, and the exit code is 0. Only --write puts the sense into RUN/run.json and RUN/solve.cfg, for
the label stage; it ends with exit code 1 if the sense is not decided.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tl_parts

INPUTS = (".sl", ".rel", ".wrel", ".den", ".ori")
LAYER = 24  # planes per window layer
WORDS = {
    -1: "-1, the sheet runs counter-clockwise on its way outward",
    1: "+1, the sheet runs clockwise on its way outward",
}


def spread(items, n):
    """n of the items at even distances, not the first and the last one if there are more."""
    n = min(n, len(items))
    return [items[int((i + 0.5) * len(items) / n)] for i in range(n)]


def write(run, sense):
    """Puts the sense into run.json and solve.cfg. Returns True if there was another one, or none, before."""
    with open(run + "/run.json") as f:
        info = json.load(f)
    if sense is None or sense == info.get("chirality"):
        return False
    with open(run + "/solve.cfg") as f:
        rest = "".join(line for line in f if not line.startswith("chirality"))
    new = {"solve.cfg": f"chirality {sense}\n" + rest, "run.json": json.dumps(dict(info, chirality=sense))}
    for name, text in new.items():
        with open(f"{run}/{name}.part", "w") as f:
            f.write(text)
        os.replace(f"{run}/{name}.part", f"{run}/{name}")
    return True


def compare(cost):
    """-1 against +1 in words."""
    a, b = cost[-1], cost[1]
    return "equal" if a == b else f"{'-1' if a < b else '+1'} cheaper by {100 * abs(a - b) / max(1, min(a, b)):.2f} %"


def verdict(blocks):
    """The sense that all blocks agree on, or None, and the reason. blocks: the costs {sense: cost} of each block."""
    total = {s: sum(b[s] for b in blocks) for s in blocks[0]}
    minus, plus = sum(b[-1] < b[1] for b in blocks), sum(b[1] < b[-1] for b in blocks)
    if minus and plus:
        return None, f"the blocks disagree, {minus} for -1 and {plus} for +1"
    lead = abs(total[1] - total[-1]) / max(1, min(total[1], total[-1]))
    least = 0.001 if minus + plus >= 5 else 0.01  # a few blocks can agree by chance
    if lead < least:
        return None, f"lead of {100 * lead:.2f} %, needed: {100 * least:g} %"
    if min(total, key=total.get) == 0:
        return None, "the lowest cost is at 0: whole turns do not close"
    return -1 if minus else 1, f"seen in {minus + plus} of {len(blocks)} blocks"


def outward(run, chunks, folder, threads):
    """The stage "orient" for a few chunks, in a folder of its own."""
    os.symlink(run + "/solve.cfg", folder + "/solve.cfg")
    for c in chunks:
        os.symlink(f"{run}/{c}.sl", f"{folder}/{c}.sl")
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(chunks=chunks), f)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    if subprocess.call([sys.executable, HERE + "/tl_orient.py", folder, "--procs", str(threads)], env=env):
        tl_parts.finish(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--blocks", type=int, default=6, help="chunks to try, spread over the height")
    ap.add_argument("--curve", action="store_true", help="costs for -3 ... +3 instead of -1 and +1")
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--config", help="warn if this configuration has the other sense (default: RUN/run.json)")
    ap.add_argument("--json", help="write all costs and the verdict to this file")
    ap.add_argument("--write", action="store_true", help="put the sense into RUN/run.json and RUN/solve.cfg")
    a = ap.parse_args()
    signal.signal(signal.SIGTERM, tl_parts.stop)
    signal.signal(signal.SIGINT, tl_parts.stop)
    if not os.path.exists(HERE + "/tl_label"):
        sys.exit("the programs are not built yet: run make")
    run = os.path.abspath(a.run)
    if not os.path.exists(run + "/run.json"):
        sys.exit(f"{a.run} has no finished sheets; turnlinks.py sense CONFIG.json {a.run} makes some")
    with open(run + "/run.json") as f:
        info = json.load(f)
    given = info
    if a.config:
        with open(a.config) as f:
            given = json.load(f)
        if given.get("scroll") != info.get("scroll"):
            sys.exit(f"{a.run} holds a run of {info.get('scroll')}, not of {given.get('scroll')}")
    with open(run + "/solve.cfg") as f:
        lines = "".join(line for line in f if not line.startswith("chirality"))
    count = {c: os.path.getsize(f"{run}/{c}.sl") // 56 for c in info["chunks"]}  # sheetlets, 14 x float32 each
    chunks = spread([c for c in count if count[c] > 0.1 * max(count.values())], a.blocks)  # not the nearly empty ones
    if not chunks:
        sys.exit(f"{a.run} has no sheetlets")
    senses = range(-3, 4) if a.curve else (-1, 1)
    jobs = min(a.threads, len(chunks) * len(senses))
    jobs = max(1, min(jobs, int(tl_parts.free_memory() / tl_parts.memory(max(count.values()), 1))))

    with tempfile.TemporaryDirectory(prefix="tl_sense_") as work, ThreadPoolExecutor(jobs) as pool:
        missing = [c for c in chunks if not os.path.exists(f"{run}/{c}.ori")]
        if missing:
            outward(run, missing, work, a.threads)

        def solve(chunk, sense):
            """Least cost of a chunk with this sense. tl_label writes beside its input: it gets a folder with links."""
            folder = f"{work}/{chunk}_{sense}"
            os.makedirs(folder)
            for kind in INPUTS:
                file = f"{work if kind == '.ori' and chunk in missing else run}/{chunk}{kind}"
                if os.path.exists(file):
                    os.symlink(file, f"{folder}/{chunk}{kind}")
            with open(folder + "/solve.cfg", "w") as f:
                f.write(f"chirality {sense}\n{lines}")
            args = [folder + "/solve.cfg", folder + "/solve.json", f"{folder}/{chunk}"]
            if tl_parts.call("tl_label", args, folder + "/log.txt", OMP_NUM_THREADS=str(max(1, a.threads // jobs))):
                return None
            with open(folder + "/solve.json") as f:
                return json.load(f)["cost"]

        scroll = info.get("scroll", a.run)
        print(f"{scroll}, {len(chunks)} of {len(count)} chunks: cost with each turning sense", flush=True)
        name = lambda s: f"{s:+d}" if s else "0"
        row = lambda title, values, text="": print(
            f"  {title:<13}" + "".join(f"{v:>10}" for v in values) + text, flush=True
        )
        row("planes", map(name, senses))
        results = {c: {s: pool.submit(solve, c, s) for s in senses} for c in chunks}
        blocks = []
        for c in chunks:
            cost = {s: results[c][s].result() for s in senses}
            if None in cost.values():
                pool.shutdown(cancel_futures=True)
                tl_parts.finish(1)
            layer = np.memmap(f"{run}/{c}.sl", np.float32, "r").reshape(-1, 14)[:, 0]
            z0, z1 = int(layer.min()) * LAYER, (int(layer.max()) + 1) * LAYER
            blocks.append(dict(chunk=c, z0=z0, z1=z1, cost=cost))
            row(f"{z0:5d}-{z1}", (f"{v:.0f}" for v in cost.values()), "   " + compare(cost))

    total = {s: sum(b["cost"][s] for b in blocks) for s in senses}
    row("sum", (f"{v:.0f}" for v in total.values()), "   " + compare(total))
    if a.curve:
        bend = np.diff(list(total.values()), 2)
        shares = [f"{100 * b / max(1, bend.sum()):.0f} %" for b in bend]
        row("bend", ["", *shares, ""], "   share of the turns that close with this number")
    sense, reason = verdict([b["cost"] for b in blocks])
    best = sense or min((-1, 1), key=total.get)
    rise = np.mean([(total[s] - total[best]) / abs(s - best) for s in senses if s != best]) / max(1, total[best])
    print(f"turning sense: {WORDS[sense] if sense else 'not decided'} ({reason})")
    print(f"the cost rises by {100 * rise:.2f} % per step away from {best:+d}")
    if min(total, key=total.get) != best:
        print(f"the lowest point of the curve is at {name(min(total, key=total.get))}")
    if sense and given.get("chirality") not in (None, sense):
        print(f"WARNING: the configuration has chirality {given['chirality']:+d}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(
                dict(scroll=info.get("scroll"), sense=sense, reason=reason, rise=rise, sum=total, blocks=blocks), f
            )
    if a.write:
        if sense is None:
            sys.exit('Look at a cross-section, and put "chirality": 1 or -1 into the configuration.')
        write(run, sense)


if __name__ == "__main__":
    main()
