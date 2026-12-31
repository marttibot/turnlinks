"""Does level 1 of the published surface prediction, which a run reads, still hold the sheets of its level 0? For some boxes of every scroll: how
level 1 is made, and how many sheets a straight way meets in either."""
import glob, json, sys
import numpy as np
from scipy.ndimage import gaussian_filter
sys.path[:0] = ["src"]
from vz import Z
import vesdata

N, BOXES = 96, 8  # voxels of level 1; places in a scroll
runs = lambda m, axis: int((np.diff(np.pad(m.astype(np.int8), [(1, 1) if k == axis else (0, 0) for k in range(3)]), axis=axis) == 1).sum())
total = {}
for f in sorted(glob.glob("configs/PHerc*.json")):
    cfg = json.load(open(f)); name = f.split("/")[-1][:-5]
    if cfg["level"] != 1: print(name, "reads level", cfg["level"]); continue
    m0, m1 = Z(cfg["surface"], 0, cache=False, workers=24), Z(cfg["surface"], 1, cache=False, workers=24)
    if "core" in cfg: core = np.array(sorted([r[0], np.mean(r[1::2]), np.mean(r[2::2])] for r in cfg["core"]))
    else:
        q = 2.0 ** vesdata.ct_level(cfg); core = np.array(sorted([c[k] / q for k in "zyx"] for c in cfg["umbilicus"]["control_points"]))
    rng, seen, tries, d = np.random.default_rng(0), 0, 0, {}
    while seen < BOXES and tries < 60:
        tries += 1
        z = rng.uniform(core[0, 0] + 100, core[-1, 0] - 100); y, x = (np.interp(z, core[:, 0], core[:, k]) for k in (1, 2)); a, r = rng.uniform(0, 2 * np.pi), rng.uniform(80, 700)
        lo = [int(z), int(y + r * np.sin(a)), int(x + r * np.cos(a))]
        if min(lo) < 0 or any(v + N > s for v, s in zip(lo, m1.shape)): continue
        b1 = m1.read(*[(v, v + N) for v in lo]) > 0
        if b1.mean() < 0.12: continue
        seen += 1; b0 = m0.read(*[(2 * v, 2 * v + 2 * N) for v in lo]) > 0; eight = b0.reshape(N, 2, N, 2, N, 2).sum((1, 3, 5))
        axis = 1 if abs(np.sin(a)) > abs(np.cos(a)) else 2  # the way that crosses the sheets more steeply, near enough
        def add(key, v): d[key] = d.get(key, 0) + v
        add("level 0", runs(b0, axis) / 4); add("level 1", runs(b1, axis)); add("n", 1)
        for k in range(1, 7): add(f">={k}", runs(eight >= k, axis)); add(f"same {k}", 2 * (b1 & (eight >= k)).sum() / max(b1.sum() + (eight >= k).sum(), 1))
        add("nearest", 2 * (b1 & b0[::2, ::2, ::2]).sum() / max(b1.sum() + b0[::2, ::2, ::2].sum(), 1)); add("marked 0", b0.mean()); add("marked 1", b1.mean())
        one = np.zeros(b0.shape, bool)
    if not seen: print(name, "no box"); continue
    n = d["n"]; base = d["level 0"]
    print(f"{name:14s} {n} boxes; sheets met, level 0 = 100: level 1 {100 * d['level 1'] / base:.0f}; again from level 0, at least k of 8: " + ", ".join(f"{k}: {100 * d[f'>={k}'] / base:.0f}" for k in range(1, 7))
          + f"; level 1 is like: " + ", ".join(f"{k}: {d[f'same {k}'] / n:.3f}" for k in range(1, 7)) + f", every other voxel {d['nearest'] / n:.3f}; marked {d['marked 0'] / n:.3f} and {d['marked 1'] / n:.3f}", flush=True)
