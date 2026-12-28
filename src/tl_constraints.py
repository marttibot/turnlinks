#!/usr/bin/env python3
"""Winding constraints for the team's spiral fitter (villa, spiral-fitting) from a labelled run: rays through the scroll
that say how many turns lie between their points.  Part of TurnLinks, MIT licence.

usage: tl_constraints.py RUN OUT.json [--dz 5.0] [--angles 24] [--piece 12] [--conf 950] [--support 0.6] [--level 0] [--um 0]

OUT.json is a VC3D point-collection file ("vc_pointcollections_json_version": "1"). Every collection holds up to --piece
points that follow each other on a ray, x y z in voxels of the scan at --level (0 = full resolution; the team's own files
for PHercParis4 use level 2), `wind_a` = our turn number (+1 per turn outward), relative within the collection. The next
piece begins with the last point of the one before. Pieces are short because the fit ties a whole collection together: one
wrong step spoils all that lies beyond it. Into an object store (collections have no uuid of their own):
    vc_object_ingest --db STORE --author NAME --derive-uuids NAMESPACE --volume-uuid ID --scale-factor 1 \\
        --point-collections OUT.json          (at --level 0; the scale factor is stored voxels per voxel of the volume)
or let `turnlinks.py fit-inputs` write this file and the commands.

How good are they? handmade.py says how often the step between two marked sheets of PHercParis4 is right, for steps between
sheets with a high confidence and for the others (docs/RESULTS.md).
"""

import argparse
import json
import os

import numpy as np

import vesdata
from tl_marks import points_file

HALF_WIDTH = 14  # voxels: sheetlets this close to a ray count
THICKNESS = 12  # voxels: ... and this close to its plane


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--dz", type=float, default=5.0, help="distance of the planes in mm")
    ap.add_argument("--angles", type=int, default=24, help="rays per plane")
    ap.add_argument("--piece", type=int, default=12, help="most points in one collection")
    ap.add_argument("--conf", type=int, default=950, help="smallest confidence of a point (0-1000)")
    ap.add_argument("--support", type=float, default=0.6, help="smallest support of a sheetlet (0-1)")
    ap.add_argument("--level", type=int, default=0, help="pyramid level of the scan whose voxels the points are given in")
    ap.add_argument("--um", type=float, default=0, help="label voxel in micrometres (default: from the volume name)")
    a = ap.parse_args()
    with open(a.run + "/run.json") as f:
        info = json.load(f)
    rows, cut, sense = [], 0.0, 1
    with open(a.run + "/solve.cfg") as f:
        for line in f:
            p = line.split()
            if p[0] == "core":
                rows.append([float(v) for v in p[1:]])
            if p[0] == "cut":
                cut = np.deg2rad(float(p[1]))
            if p[0] == "chirality":
                sense = int(float(p[1]))
    core_z, core_x, core_y = (np.array([r[i] for r in rows]) for i in (0, -2, -1))
    name = os.path.basename(info["surface"])
    made_on = int(name.split("-L")[1][0]) if "-L" in name else 0  # level that the surface prediction was made on
    ratio = 2 ** (made_on + info["level"])  # level-0 voxels per label voxel
    um = a.um or vesdata.voxel_um(info) * ratio
    step = a.dz * 1000 / um

    # reliable sheetlets near the planes: z, y, x, nz, ny, nx, number, plane
    near = []
    for c in info["chunks"]:
        s = np.fromfile(f"{a.run}/{c}.sl", np.float32).reshape(-1, 14)
        labels = np.fromfile(f"{a.run}/{c}.lab", np.int32).reshape(-1, 4)
        k = (labels[:, 2] >= a.conf) & (s[:, 9] >= a.support)
        s, labels = s[k], labels[k]
        plane = np.rint(s[:, 2] / step)
        k = np.abs(s[:, 2] - plane * step) < THICKNESS
        near.append(np.c_[s[k][:, 2:8], labels[k][:, 0], plane[k]])
    near = np.concatenate(near)

    collections, rays, n = {}, 0, 0
    for plane in np.unique(near[:, 7]):
        q = near[near[:, 7] == plane]
        X, Y = q[:, 2] - np.interp(q[:, 0], core_z, core_x), q[:, 1] - np.interp(q[:, 0], core_z, core_y)
        radius, angle = np.hypot(X, Y), np.arctan2(Y, X)
        for i in range(a.angles):
            t = cut + 2 * np.pi * (i + 0.5) / a.angles
            d = np.angle(np.exp(1j * (angle - t)))
            on_ray = (np.abs(d) * radius < HALF_WIDTH) & (np.cos(d) > 0)
            on_ray &= np.abs(q[:, 5] * np.cos(t) + q[:, 4] * np.sin(t)) > 0.7  # the ray crosses the sheet steeply
            p, sideways = q[on_ray], np.abs(d[on_ray]) * radius[on_ray]
            if len(p) < 3:
                continue
            p[:, 6] -= sense * np.floor((t - cut + d[on_ray]) / (2 * np.pi))  # pieces beyond the numbering cut
            p = p[np.lexsort((sideways, p[:, 6]))]
            p = p[np.r_[True, np.diff(p[:, 6]) != 0]]  # per turn the sheetlet nearest to the ray
            distance = np.hypot(
                p[:, 2] - np.interp(p[:, 0], core_z, core_x), p[:, 1] - np.interp(p[:, 0], core_z, core_y)
            )
            keep, farthest = np.ones(len(p), bool), -np.inf
            for k, v in enumerate(distance):  # numbers must rise outward along the ray
                if v <= farthest:
                    keep[k] = False
                else:
                    farthest = v
            p = p[keep]
            if len(p) < 3:
                continue
            rays += 1
            place = f"turnlinks_plane{int(plane * step * ratio / 2**a.level):05d}_angle{int(round(np.rad2deg(t))) % 360:03d}"
            for first in range(0, max(len(p) - 1, 1), a.piece - 1):
                part, points = p[first : first + a.piece], {}
                for v in part:
                    n += 1
                    xyz = [round(float((c + 0.5) * ratio / 2**a.level - 0.5), 1) for c in (v[2], v[1], v[0])]
                    points[str(n)] = dict(p=xyz, wind_a=float(v[6]))
                collections[str(len(collections) + 1)] = dict(
                    name=f"{place}_{first // (a.piece - 1) + 1}",
                    points=points,
                    metadata=dict(winding_is_absolute=False),
                    color=[0.2, 0.7, 1.0],
                )
    with open(a.out, "w") as f:
        json.dump(points_file(collections, vesdata.voxel_um(info) * 2**a.level, info), f)
    print(f"{n} points on {rays} rays, in {len(collections)} pieces of up to {a.piece}, planes every {a.dz} mm")
    if not rays:
        print("The planes lie at multiples of --dz. A run of small height needs a smaller one, for example --dz 0.5")


if __name__ == "__main__":
    main()
