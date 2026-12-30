#!/usr/bin/env python3
"""A run whose first stages were shared among several machines (src/tl_share.py) must be the same as a run on one: every piece of sheet, all
evidence, every number. And no chunk may be made twice."""

import filecmp
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src")]
from test_run import SENSE, TOOL, artificial  # noqa: E402
from tl_share import parts  # noqa: E402


def call(*command, env):
    said = subprocess.run([sys.executable, *command], env=env, capture_output=True, text=True)
    assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
    return said.stdout


def main():
    for first, last, layers, n in ((0, 9, 2, 3), (77, 480, 8, 16), (5, 6, 8, 4), (3, 420, 4, 20), (10, 19, 8, 9)):
        cut, whole = parts(first, last, layers, n), [k for k in range(first, last, layers) if min(last, k + layers + 1) - k > 1 or k == first]
        made = [k for low, end in cut for k in range(low, end, layers) if min(end, k + layers + 1) - k > 1 or k == low]
        assert made == whole and len(cut) <= n and all(min(end, k + layers + 1) == min(last, k + layers + 1) for low, end in cut for k in range(low, end, layers) if k in whole and k < end - 1), (cut, made, whole)
    with tempfile.TemporaryDirectory() as t:
        config, env = t + "/config.json", dict(os.environ, VZ_CACHE=t + "/cache", THIN="1")
        with open(config, "w") as f:
            json.dump(dict(artificial(t), chirality=SENSE, settings=dict(TILT=5)), f)
        call(TOOL, "run", config, t + "/one", "--layers", "2", "--stages", "sheets,orient,evidence,label", env=env)
        shares = json.loads(call(os.path.join(HERE, "..", "src", "tl_share.py"), config, "2", "--layers", "2", env=env))
        os.makedirs(t + "/joined")
        for q in shares:
            part = f"{t}/part{q['part']}"
            call(TOOL, "run", config, part, "--z0", str(q["z0"]), "--z1", str(q["z1"]), "--layers", "2", "--stages", "sheets,orient,evidence", env=env)
            for f in glob.glob(part + "/c*") + [part + "/mask.npz"]:
                shutil.copy2(f, t + "/joined")
        made = {f: os.stat(f).st_mtime_ns for f in glob.glob(t + "/joined/c*") if f.endswith((".ok", ".sl", ".wrel"))}
        assert sum(q["chunks"] for q in shares) == len([f for f in made if f.endswith(".ok")]), shares
        call(TOOL, "run", config, t + "/joined", "--layers", "2", "--stages", "sheets,orient,evidence,label", env=env)
        assert len(shares) == 2 and made and made == {f: os.stat(f).st_mtime_ns for f in made}, "a chunk was made twice"
        one, joined = (sorted(os.path.basename(f) for f in glob.glob(f"{t}/{k}/c*") if not f.endswith(".ok")) for k in ("one", "joined"))
        assert one == joined and any(f.endswith(".lab") for f in one), (one, joined)
        links = lambda k, f: np.unique(np.fromfile(f"{t}/{k}/{f}", np.int32).reshape(-1, 4 if f.endswith(".rel") else 3), axis=0, return_counts=True)  # their order depends on the threads
        same = lambda f: all(map(np.array_equal, links("one", f), links("joined", f))) if f.endswith("rel") else filecmp.cmp(f"{t}/one/{f}", f"{t}/joined/{f}", shallow=False)
        other = [f for f in one if not same(f)]
        assert not other, other
        costs = [json.load(open(f"{t}/{k}/solve.json")) for k in ("one", "joined")]
        assert costs[0]["cost"] == costs[1]["cost"] and costs[1]["proven_minimum"], costs
        # the numbers in parts, too: solved on three machines, then joined on a fourth
        tool, cut = os.path.join(HERE, "..", "src", "tl_parts.py"), ["--mem", "0", "--part-chunks", "1", "--threads", "2"]
        call(tool, t + "/one", *cut, env=env)
        for k in range(3):
            shutil.copytree(t + "/joined", f"{t}/machine{k}", ignore=shutil.ignore_patterns("*.lab", "solve.json", "parts", "state*"))
            call(tool, f"{t}/machine{k}", *cut, "--only", f"{k}/3", env=env)
            assert not os.path.exists(f"{t}/machine{k}/solve.json")
            for d in glob.glob(f"{t}/machine{k}/parts/part_*"):
                shutil.copytree(d, f"{t}/solved/{os.path.basename(d)}", ignore=shutil.ignore_patterns("*.sl", "*.rel", "*.wrel", "*.ori", "*.den", "log.txt"))
        many = len(os.listdir(t + "/solved"))
        assert many == len([f for f in one if f.endswith(".sl")]) > 3, os.listdir(t + "/solved")
        said = call(tool, t + "/machine0", *cut, "--solved", t + "/solved", env=env)
        other = [f for f in one if f.endswith(".lab") and not filecmp.cmp(f"{t}/one/{f}", f"{t}/machine0/{f}", shallow=False)]
        costs = [json.load(open(f"{t}/{k}/solve.json")) for k in ("one", "machine0")]
        assert not other and costs[0]["cost"] == costs[1]["cost"] and f"{many} parts" in costs[1]["solved"], (other, costs, said)
    print(f"a run shared among machines: ok, {len(one)} files of {len(shares)} parts are the same as from one machine, and so are the numbers of {many} parts from 3 machines")


if __name__ == "__main__":
    main()
