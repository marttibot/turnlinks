#!/usr/bin/env python3
"""Some planes of a finished run as a run folder of their own, with the numbers as they are.  Part of TurnLinks, MIT licence.

usage: tl_cut.py RUN OUT --z0 A --z1 B

Surfaces and pages of a whole roll take hours. For some planes they take minutes: cut them out, and all tools for a finished
run work on OUT (turnlinks.py run ... is not needed again). Nothing is copied but the numbers, the rest are links into RUN, so
RUN has to stay. Whole chunks are taken, so OUT can be up to a chunk higher than asked for. turnlinks.py live RUN --planes A:B
does this by itself when a session ends.
"""

import argparse
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
LAYER = 24  # planes in a layer of windows
SHARED = ".sl .nd .rel .wrel .ori .den .mas .wit .see .ok".split()


def cut(run, out, z0, z1):
    """Makes the folder, answers the planes that it holds"""
    run, out = os.path.abspath(run), os.path.abspath(out)
    with open(run + "/run.json") as f:
        about = json.load(f)
    first = [int(c[1:]) for c in about["chunks"]]
    high = about.get("chunk_layers", 8)
    keep = [i for i, a in enumerate(first) if a * LAYER < z1 and (a + high) * LAYER > z0]
    if not keep:
        raise SystemExit(f"{run} has no planes from {z0} to {z1}")
    os.makedirs(out, exist_ok=True)
    chunks = [about["chunks"][i] for i in keep]
    low, top = first[keep[0]] * LAYER, min(about["z1"], (first[keep[-1]] + high) * LAYER)
    about.update(chunks=chunks, z0=low, z1=top, layers=[first[keep[0]], first[keep[-1]] + high], cut_from=run)
    for name in [c + x for c in chunks for x in SHARED] + ["solve.cfg", "mask.npz", "afield.npz"]:
        if os.path.exists(f"{run}/{name}"):
            if os.path.lexists(f"{out}/{name}"):
                os.remove(f"{out}/{name}")
            os.symlink(os.path.realpath(f"{run}/{name}"), f"{out}/{name}")
    for name in [c + ".lab" for c in chunks] + ["solve.json"]:
        shutil.copyfile(f"{run}/{name}", f"{out}/{name}")
    if os.path.exists(run + "/marks_points.npy"):
        p = np.load(run + "/marks_points.npy", mmap_mode="r")
        np.save(out + "/marks_points.npy", p[(p[:, 0] >= low) & (p[:, 0] < top + LAYER)])
    state = {}
    if os.path.exists(run + "/stages.json"):
        with open(run + "/stages.json") as f:
            state = {k: v for k, v in json.load(f).items() if k not in ("surfaces", "eval", "live")}
        state["request"] = dict(state["request"], z0=low, z1=top)
    for name, v in (("run.json", about), ("stages.json", state)):
        with open(f"{out}/{name}", "w") as f:
            json.dump(v, f)
    return low, top


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--z0", type=int, required=True, help="first plane, voxels of the surface level")
    ap.add_argument("--z1", type=int, required=True, help="end plane")
    a = ap.parse_args()
    print("%s holds planes %d to %d. Its surfaces: python3 %s/tl_surfaces.py %s %s/surfaces" % (a.out, *cut(a.run, a.out, a.z0, a.z1), HERE, a.out, a.out))


if __name__ == "__main__":
    main()
