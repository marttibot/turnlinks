#!/usr/bin/env python3
"""Do the places of one reconstruction of a scan fit another one?  Part of TurnLinks, MIT licence.

    python3 src/eval/frames.py WINDINGS_IN_THE_FIRST WINDINGS_IN_THE_SECOND

In December 2026 the scans of the prize scrolls were reconstructed again ("vctomo"), and nothing says whether a surface or a fibre from before
still lies on its sheet there. Given two unrollings of the scroll, one made in each (folders with one tifxyz folder per winding, positions in
voxels of the same size), this finds the shift that lays the surfaces of the first on those of the second, and how it grows along the height.
It is measured along the normals of the sheets, which point in all directions, so what the two unrollings do differently averages out."""

import glob
import os
import sys

import numpy as np
import tifffile
from scipy.spatial import cKDTree


def points(folder, normals=False):
    """All places x y z of the surfaces in a folder, with their normals if asked for"""
    out = []
    for f in sorted(glob.glob(folder + "/*/z.tif")):
        x = np.stack([tifffile.imread(os.path.join(os.path.dirname(f), c + ".tif")) for c in "xyz"], -1).astype(np.float32)
        x[x[..., 2] <= 0] = np.nan
        if normals:
            if min(x.shape[:2]) < 2:
                continue
            n = np.cross(np.gradient(x, axis=0), np.gradient(x, axis=1))
            x = np.concatenate([x, n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)], -1)
        x = x.reshape(-1, x.shape[-1])
        out.append(x[np.isfinite(x).all(1)])
    if not out:
        sys.exit(f"there is no tifxyz folder in {folder}")
    return np.concatenate(out)


def shift(first, second, most=300000):
    """x y z that has to be added to a place of the first, in the middle of the height and by how much more at the upper end; the share of
    places that then have a surface of the second within 4 voxels along the normal, and how far that is (median)"""
    a = first[np.random.default_rng(0).permutation(len(first))[:most]].astype(float)
    at, n = a[:, :3], a[:, 3:]
    tree, (low, high) = cKDTree(second), np.percentile(at[:, 2], [0.5, 99.5])
    h, s = ((at[:, 2] - (low + high) / 2) / ((high - low) / 2))[:, None], np.zeros(6)
    for i in range(14):
        p = at + s[:3] + s[3:] * h
        d, k = tree.query(p, k=12, distance_upper_bound=24, workers=-1)
        way = second[np.minimum(k, len(second) - 1)] - p[:, None]
        along = (way * n[:, None]).sum(2)
        side = np.sqrt(np.maximum((way * way).sum(2) - along**2, 0))
        cost = np.where(np.isfinite(d) & (side < 14), np.abs(along) + 0.1 * side, np.inf)
        r = along[np.arange(len(p)), cost.argmin(1)]
        good = np.isfinite(cost.min(1)) & (np.abs(r) < (7 if i < 7 else 4))
        s += np.linalg.lstsq(np.c_[n, n * h][good], r[good], rcond=None)[0]
    return s[:3], s[3:], (low, high), good.mean(), np.median(np.abs(r[good]))


def main():
    if len(sys.argv) != 3 or not all(map(os.path.isdir, sys.argv[1:])):
        sys.exit(__doc__)
    middle, more, (low, high), share, near = shift(points(sys.argv[1], True), points(sys.argv[2]))
    say = lambda v: " ".join(f"{x:+.1f}" for x in v)
    print(f"to add to x y z of the first, voxels: {say(middle)} in the middle, {say(middle - more)} at plane {low:.0f}, {say(middle + more)} at plane {high:.0f}")
    print(f"then {100 * share:.0f} % of its places have a surface of the second within 4 voxels along the normal, {near:.1f} away (median)")


if __name__ == "__main__":
    main()
