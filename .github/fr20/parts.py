"""parts.py NAME=WINDINGS : the five parts of the numbered training fibres of PHerc. 332, drawn as in src/eval/remake_0332.py, asked of windings as they are"""
import json
import os
import sys

import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src", q) for q in ("eval", "")]
import benchmark_0332 as B
import remake_0332 as R

name, folder = sys.argv[1].split("=", 1)
names = sorted(set(B.numbered("train")[2].tolist()))
order, every = np.random.default_rng(29).permutation(len(names)), {}
for k in range(5):
    held = [names[i] for i in order[k::5]]
    q = R.wrong(folder, held)
    every.update(zip(held, q.tolist()))
    print(f"{name}, round {k + 1}: {100 * (q[:, 0] / q[:, 1]).mean():.1f} % ({100 * q[:, 0].sum() / q[:, 1].sum():.1f}), mostly on a wrong winding {(2 * q[:, 0] > q[:, 1]).sum()} of {len(held)}", flush=True)
v = np.array(list(every.values()))
print(f"{name}, all: {100 * (v[:, 0] / v[:, 1]).mean():.1f} % ({100 * v[:, 0].sum() / v[:, 1].sum():.1f}), mostly on a wrong winding {(2 * v[:, 0] > v[:, 1]).sum()} of {len(v)}")
print("EVERY", json.dumps({name: every}))
