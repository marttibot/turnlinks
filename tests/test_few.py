#!/usr/bin/env python3
"""few() of src/eval/held_back.py on an artificial scroll in which every sheet outside of one radius has slipped by one number. Somebody has
the numbers of six short fibres, three inside and three outside, and of a seventh that lies on a wrong sheet by itself. He has to find the one
place where a winding is missing, say so all the way round and at every height, and leave the seventh alone. Where the numbers are right,
he has nothing to say."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402

sys.path[:0] = [T.SRC + "/eval", T.SRC]
import counts  # noqa: E402
import held_back  # noqa: E402
import tl_live  # noqa: E402

failed = []


def check(what, ok):
    print(("ok    " if ok else "WRONG ") + what, flush=True)
    failed.extend([] if ok else [what])


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    truth = T.artificial_scroll(folder, seed=5, slip=(-1, 7, 140, 1e9))
    chunks = T.chunks_of(folder)
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(chunks=chunks, core=[[0, 0, 0], [400, 0, 0]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1, z0=0, z1=400, chunk_layers=2), f)
    subprocess.run([sys.executable, T.SRC + "/tl_parts.py", folder, "--threads", "1"], check=True, capture_output=True)
    p = np.concatenate([np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14) for c in chunks])[:, 2:5]
    live = tl_live.Live(folder)
    node = np.concatenate([live.ids(c) for c in chunks])
    radius, angle = np.hypot(p[:, 1], p[:, 2]), live.angle(p)
    right = lambda: 100 * T.equal(np.asarray(live.number)[node], truth)

    def fibres(some):
        """Numbered points on pieces of one winding each: radius, side of the core, between which planes, and by how much its number is wrong"""
        points, at = counts.Points.__new__(counts.Points), []
        for k, (r, side, low, high, wrong) in enumerate(some):
            here = (np.abs((angle - side + 0.5) % 1 - 0.5) < 0.04) & (p[:, 0] > low) & (p[:, 0] < high)
            winding = truth[np.flatnonzero(here)[np.abs(radius[here] - r).argmin()]]
            at += [(i, winding + 40 + wrong, f"fibre {k}") for i in np.flatnonzero(here & (truth == winding))]
        i = np.array([q[0] for q in at])
        points.live, points.at, points.angle, points.node = live, p[i], angle[i], node[i]
        points.want, points.fibre = np.array([q[1] for q in at]), np.array([q[2] for q in at])
        return points

    given = [(60, 0.1, 0, 288, 0), (90, 0.4, 100, 288, 0), (120, 0.7, 40, 200, 0), (165, 0.2, 140, 288, 0), (185, 0.9, 20, 180, 0), (205, 0.55, 0, 240, 1), (225, 0.6, 0, 200, 0)]
    points, before = fibres(given), right()
    said, after = held_back.few(live, points, price=12), right()
    check(f"{len(points.at)} points of seven fibres: {len(said)} winding missing, {said[0]['more'] if said else 0:+d} at the number {said[0]['winding'] if said else 0}", len(said) == 1 and said[0]["more"] == 1)
    check(f"said at every height, {said[0]['changed'] if said else 0} numbers change; right {before:.1f} -> {after:.1f} %", after > before + 15 and after > 92)
    check("nothing more to say", not held_back.few(live, points, price=12) and right() == after)
    live.close()
print("few: " + ("ok" if not failed else "WRONG"))
sys.exit(bool(failed))
