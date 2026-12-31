"""How is level 1 of the published prediction made from level 0? How fast is the network here? And how many sheets are there on a straight way, before and after?"""
import json, os, sys, time
import numpy as np
sys.path[:0] = ["src"]
from vz import Z
import vesdata
import fuller_mask as F
import torch

print(os.popen("lscpu | grep -E 'Model name|^CPU\\(s\\)|amx|avx512_bf16' | cut -c1-160").read()[:700], torch.__version__, torch.backends.mkldnn.is_available())
torch.set_num_threads(os.cpu_count())
net, how = F.network(torch)
print("weights:", sum(p.numel() for p in net.parameters()), how)
for name in sys.argv[1:]:
    cfg = json.load(open(f"configs/{name}.json"))
    m0, m1 = Z(cfg["surface"], 0, cache=False), Z(cfg["surface"], 1, cache=False)
    scan = Z(cfg["ct"], vesdata.ct_level(cfg) - 1, cache=False)
    print(name, m0.shape, m1.shape, scan.shape, m0.chunks, scan.chunks)
    if "core" in cfg:
        core = np.array([[r[0], np.mean(r[1::2]), np.mean(r[2::2])] for r in cfg["core"]])
    else:
        q = 2.0 ** vesdata.ct_level(cfg); core = np.array([[c[k] / q for k in "zyx"] for c in cfg["umbilicus"]["control_points"]])
    z = int(np.median(core[:, 0])); y, x = (int(np.interp(z, core[:, 0], core[:, k])) for k in (1, 2))
    lo = np.array([z // 96 * 96, (y - 96) // 96 * 96, (x + 100) // 96 * 96]); n = 192
    b1 = m1.read(*[(int(v), int(v) + n) for v in lo]); b0 = m0.read(*[(2 * int(v), 2 * int(v) + 2 * n) for v in lo])
    print("values of level 0:", np.unique(b0)[:12], " of level 1:", np.unique(b1)[:20], "marked", round((b0 > 0).mean(), 4), round((b1 > 0).mean(), 4))
    eight = (b0 > 0).reshape(n, 2, n, 2, n, 2).sum((1, 3, 5))
    dice = lambda p, q: 2 * (p & q).sum() / max(p.sum() + q.sum(), 1)
    print("level 1 > 0 is like: " + ", ".join(f"at least {k} of 8 {dice(b1 > 0, eight >= k):.4f}" for k in range(1, 9)) + f", every other voxel {dice(b1 > 0, b0[::2, ::2, ::2] > 0):.4f}")
    runs = lambda m, axis: float((np.diff(np.pad(m.astype(np.int8), [(1, 1) if k == axis else (0, 0) for k in range(3)]), axis=axis) == 1).sum() / m.shape[(axis + 1) % 3] / m.shape[(axis + 2) % 3])
    say = lambda what, m: print(f"  {what:46s} marked {m.mean():.3f}; sheets met on a way of {m.shape[2]} voxels along x {runs(m, 2):.2f}, along y {runs(m, 1):.2f}")
    say("published, level 0", b0 > 0); say("published, level 1", b1 > 0)
    for k in (1, 2, 3, 4, 5): say(f"level 1 again: at least {k} of 8", eight >= k)
    E, S, K = F.EDGE, F.SIDE, F.KEPT
    big = [(2 * int(v) - E, 2 * int(v) + 2 * n + E) for v in lo]; t = time.time(); m, v = m0.read(*big) > 0, scan.read(*big); print("read", round(time.time() - t, 1), "s")
    for F.BF16 in (False, True):
        w = tuple(slice(0, S) for _ in range(3)); F.answer(torch, net, how, v[w], m[w]); t = time.time()
        for _ in range(3): a = F.answer(torch, net, how, v[w], m[w])
        print("a cube:", round((time.time() - t) / 3, 2), "s", "bfloat16" if F.BF16 else "float32")
        times = locals().setdefault("times", {}); times[F.BF16] = (time.time() - t) / 3
    F.BF16 = times[True] < times[False]
    new, tnet, tcut = np.zeros([2 * n] * 3, bool), 0, 0
    for c in np.ndindex(*[2 * n // K] * 3):
        w = tuple(slice(q * K, q * K + S) for q in c); t = time.time(); a = F.answer(torch, net, how, v[w], m[w]); tnet += time.time() - t; t = time.time()
        new[tuple(slice(q * K, (q + 1) * K) for q in c)] = F.parted(a, v[w] > 0)[E:-E, E:-E, E:-E]; tcut += time.time() - t
    print(f"network {tnet:.0f} s, valleys {tcut:.0f} s for {(2 * n // K) ** 3} cubes")
    say("fuller, level 0", new); eight = new.reshape(n, 2, n, 2, n, 2).sum((1, 3, 5))
    for k in (1, 2, 3, 4, 5): say(f"fuller, level 1: at least {k} of 8", eight >= k)
    print("of the published voxels", round((new & (b0 > 0)).sum() / (b0 > 0).sum(), 3), "are in the fuller one")
