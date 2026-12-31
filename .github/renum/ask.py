"""ask.py OUT NAME=FOLDER [K] : a run of remake_0332.py (--part K), asked in four ways: the unrolling as it is; our closed windings on its surfaces; its own surfaces
renumbered; and the same with ours in the gaps. With K at the fibres that were held back, without K by the team's benchmark."""
import glob
import json
import os
import subprocess
import sys

import numpy as np

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src")
sys.path[:0] = [SRC + "/eval", SRC]
import benchmark_0332 as B
import remake_0332 as R

out, (name, _, folder) = sys.argv[1], sys.argv[2].partition("=")
alone = out + "/alone"
os.makedirs(alone, exist_ok=True)
for d in glob.glob(os.path.abspath(out) + "/renumbered/w*"):
    if not d.endswith("_gap") and not os.path.exists(alone + "/" + os.path.basename(d)):
        os.symlink(d, alone + "/" + os.path.basename(d))
ways = {name: folder, "corrected": out + "/onto/windings", "renumbered": alone, "and-gaps": out + "/renumbered"}
print({k: len(glob.glob(v + "/*/z.tif")) for k, v in ways.items()}, "folders", flush=True)
print(subprocess.run(f"grep -v ',[+]0,' {out}/renumbered/renumbered.csv | grep -v TurnLinks | wc -l; grep -c TurnLinks {out}/renumbered/renumbered.csv", shell=True, capture_output=True, text=True).stdout.split(), "pieces with another number, gaps", flush=True)
if len(sys.argv) > 3:
    names = sorted(set(B.numbered("train")[2].tolist()))
    held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[int(sys.argv[3]) :: 5]]
    every = {}
    for who, where in ways.items():
        q = R.wrong(where, held)
        every[who] = dict(zip(held, q.tolist()))
        print(f"{who:12s} {100 * (q[:, 0] / q[:, 1]).mean():5.1f} % ({100 * q[:, 0].sum() / q[:, 1].sum():.1f}), mostly on a wrong winding {(2 * q[:, 0] > q[:, 1]).sum()} of {len(held)}", flush=True)
    print("EACH", json.dumps(every))
else:
    subprocess.run([sys.executable, SRC + "/eval/benchmark_0332.py", *(f"{k}={v}" for k, v in ways.items()), "--json", out + "/ways.json"], check=True)
    q = json.load(open(out + "/ways.json"))
    for k in ways:
        v = [100 * w / n for w, n in q[k]["per_fibre"].values()]
        i = int(np.argmax([100 * w / n for w, n in q[name]["per_fibre"].values()]))
        print(f"{k:12s} the worst fibre {v[i]:.1f} %, the mean of the others {np.mean(np.delete(v, i)):.2f} %")
