#!/usr/bin/env python3
"""span_real.py RUN --part K : where a few counted fibres find a winding missing in our own numbers of PHerc0332, is it better to put it in at every
height, or only where the fibres say so? For the branch nine only; asked at the held-back fibres, sums alone are printed."""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import benchmark_0332 as B, counts, remake_0332, tl_live
import tl_numbered_span as N
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--part", type=int); a = ap.parse_args()
names = sorted(set(B.numbered("train")[2].tolist())); held = [names[i] for i in np.random.default_rng(29).permutation(len(names))[a.part :: 5]]; rest = set(names) - set(held)
live = tl_live.Live(a.run); test = counts.Points(live, held); every = counts.Points(live, names)  # never the 22 that the team holds back
def asked(pts):
    v, q = np.unique(pts.off(), return_counts=True); c = v[q.argmax()]; off = test.off() != c; w = [off[test.fibre == f].mean() for f in held if (test.fibre == f).any()]
    return round(100 * float(np.mean(w)), 1), sum(x > 0.5 for x in w)
def zones(pts, what):
    """Of all numbered points: by how much they are off, in six zones of windings and five of height; sums of points alone"""
    v, q = np.unique(pts.off(), return_counts=True); c = v[q.argmax()]; n, off, z = np.asarray(live.number)[every.node], every.off() - c, every.at[:, 0]
    print(f"part {a.part} {what}: share of all numbered points that are off by -1, 0, +1, in % (rows: windings from the core outward; columns: five heights)")
    edge = np.linspace(z.min(), z.max(), 6)
    for lo, hi in ((-50, -38), (-38, -20), (-20, -8), (-8, 2), (2, 12), (12, 30)):
        row = []
        for h in range(5):
            m = (n >= lo) & (n < hi) & (z >= edge[h]) & (z <= edge[h + 1]); row.append("   -    " if m.sum() < 150 else " ".join(f"{100 * np.mean(off[m] == d):.0f}" for d in (-1, 0, 1)))
        print(f"   {lo:4d} to {hi:3d}: " + " | ".join(row), flush=True)
print("heights", float(every.at[:, 0].min()), float(every.at[:, 0].max()))
for many in (9, 17, 35):
    some = remake_0332.spread(rest, many, [31, a.part]); pts = counts.Points(live, some); pts.__class__ = type("P", (counts.Points,), {}); price = pts.many()
    print(f"part {a.part} {many} given: before {asked(pts)}", flush=True)
    for spans in ((), ("here", "mid", "span")):
        N.SPANS = spans; N.LOG.clear(); N.ASK = lambda: asked(pts); said = N.few(live, pts, 12, price)
        print(f"part {a.part} {many} given: {'chosen by the given' if spans else 'every height'}: {asked(pts)} {[(q['winding'], q['more'], q['changed']) for q in said]} {N.LOG}", flush=True)
        if many == 35 and not spans: zones(pts, "35 given, after all steps at every height")
        for k in range(len(said)):
            live.undo()
            if many == 35 and not spans: zones(pts, f"35 given, {len(said) - k - 1} steps")
live.close()
