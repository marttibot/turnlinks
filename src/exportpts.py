#!/usr/bin/env python3
"""Labelled surface points of a finished run as one file (format: docs/INTERFACE.md).  Part of TurnLinks, MIT licence.

usage: exportpts.py RUN OUT.npy [stride 1] [z0 z1]

Columns z, y, x, nz, ny, nx, label, confidence (float32; voxels of the surface level; normals point outward). OUT.json
holds the numbering cut and the volume. The programs here and in eval/ read a run folder directly and do not need
this file; it is meant for other tools.
"""

import json
import os
import sys

import numpy as np


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    run, out = sys.argv[1], sys.argv[2] + ".npy" * (not sys.argv[2].endswith(".npy"))
    stride = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    band = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else None
    with open(run + "/run.json") as f:
        info = json.load(f)
    with open(run + "/solve.json") as f:
        chirality = json.load(f)["chirality"]
    rows, angle = [], 0.0
    with open(run + "/solve.cfg") as f:
        for line in f:
            p = line.split()
            if p[0] == "core":
                rows.append([float(v) for v in p[1:]])
            if p[0] == "cut":
                angle = np.deg2rad(float(p[1]))
    core_z, core_x, core_y = (np.array([r[i] for r in rows]) for i in (0, -2, -1))  # where the numbering cut starts
    cos, sin = np.cos(angle), np.sin(angle)

    def along_across(z, y, x):
        """Position relative to the numbering cut."""
        X, Y = x - np.interp(z, core_z, core_x), y - np.interp(z, core_z, core_y)
        return cos * X + sin * Y, -sin * X + cos * Y

    part, count, lo, hi = out + ".part", 0, np.full(8, np.inf), np.full(8, -np.inf)
    with open(part, "wb") as f:
        for c in info["chunks"]:
            sheetlets = np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)
            labels = np.fromfile(f"{run}/{c}.lab", np.int32).reshape(-1, 4)
            if not os.path.getsize(f"{run}/{c}.nd"):  # no sheet in this chunk
                continue
            points = np.memmap(f"{run}/{c}.nd", np.float32, "r").reshape(-1, 8)
            for a in range(0, len(points), 4_000_000):
                n = np.array(points[a : a + 4_000_000][(-a) % stride :: stride])
                if band:
                    n = n[(n[:, 0] >= band[0]) & (n[:, 0] < band[1])]
                if not len(n):
                    continue
                i = n[:, 6].astype(int)
                q = sheetlets[i]
                # a point on the other side of the numbering cut than the centre of its sheetlet takes the number there
                ua, va = along_across(q[:, 2], q[:, 3], q[:, 4])
                ub, vb = along_across(n[:, 0], n[:, 1], n[:, 2])
                before, after = va >= 0, vb >= 0
                t = np.where(before != after, -va / np.where(vb == va, 1, vb - va), 0)
                crosses = (before != after) & (ua + t * (ub - ua) >= 0)
                step = np.where(crosses, np.where(after, 1, -1), 0)
                sign = np.sign((n[:, 3:6] * q[:, 5:8]).sum(1)) * labels[i, 1]
                sign[sign == 0] = 1
                P = np.empty((len(n), 8), np.float32)
                P[:, :3] = n[:, :3]
                P[:, 3:6] = n[:, 3:6] * sign[:, None]
                P[:, 6] = labels[i, 0] + chirality * step
                P[:, 7] = labels[i, 2] / 1000
                f.write(P.tobytes())
                count += len(P)
                lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
    whole = np.lib.format.open_memmap(out, "w+", np.float32, (count, 8))
    source = np.memmap(part, np.float32, "r").reshape(-1, 8)
    for a in range(0, count, 8_000_000):
        whole[a : a + 8_000_000] = source[a : a + 8_000_000]
    whole.flush()
    del whole, source
    os.remove(part)
    about = dict(
        scroll=info["scroll"],
        volume=info["ct"],
        surface=info["surface"],
        level=info["level"],
        core=rows,
        cut_deg=float(np.rad2deg(angle)),
        chirality=chirality,
        z0=int(lo[0]),
        nz=int(hi[0] - lo[0]) + 1,
        stride=stride,
        columns="z,y,x,nz,ny,nx,label,confidence",
    )
    with open(out.replace(".npy", ".json"), "w") as f:
        json.dump(about, f, indent=1)
    print(count, "points, labels", lo[6], hi[6])


if __name__ == "__main__":
    main()
