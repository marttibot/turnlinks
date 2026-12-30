#!/usr/bin/env python3
"""A place in the scan in two cuts, with the lines of one or more unrollings on it.  Part of TurnLinks, MIT licence.

    python3 src/tl_look.py CONFIG.json OUT.jpg X,Y,Z NAME=WINDINGS [NAME=WINDINGS ...] [--wide 3]

CONFIG: the scroll (configs/PHerc0139_2um.json ...). X,Y,Z: a place in voxels of the full scan, as VC3D shows it. WINDINGS: a folder of
tifxyz surfaces; @UM at its end is the size of a voxel of their positions, if meta.json does not say it. On the left the level cut, as in
VC3D's XY slice, on the right the upright one from the core outward, with the higher planes at the top; --wide: mm from edge to edge.
So one sees at a glance which sheet a winding follows, and where it leaves it. Only these few megabytes of the scan are read, from the
open-data bucket of the Vesuvius Challenge. src/find_switches.py --look makes such a picture of every place that it finds.

It needs numpy, scipy, tifffile, imagecodecs, numcodecs, requests and matplotlib, and nothing compiled."""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/eval", HERE]
import vesdata

FINE = 9.6  # um: the level of the scan whose voxels are nearest to this is shown
COLOURS = [("#ff8a1f", "#ffb36b"), ("#25c8ff", "#8fd9f2"), ("#7dff6a", "#b9f2b0"), ("#ff5fd2", "#f5a8df")]  # of every unrolling: the lines that matter, and its others
SECOND = "#3f7bff"  # the second line that matters of one unrolling


class Scan:
    """The voxels of a scan at single places, at the level that is about FINE"""

    def __init__(self, about):
        from vz import Z

        um = vesdata.voxel_um(about)
        self.level = max(0, int(round(np.log2(FINE / um))))
        self.um, self.unit = um * 2**self.level, um * 2 ** vesdata.ct_level(about)
        self.array = Z(about["ct"], self.level, cache=False)

    def at(self, points):
        """The voxels nearest to these places (z y x in voxels of the run)"""
        i = np.round((points.reshape(-1, 3) + 0.5) * self.unit / self.um - 0.5).astype(np.int64)
        ok, out, size = ((i >= 0) & (i < self.array.shape)).all(1), np.zeros(len(i), np.float32), np.array(self.array.chunks)
        chunks, which = np.unique(i[ok] // size, axis=0, return_inverse=True)
        with ThreadPoolExecutor(8) as ex:
            blocks = list(ex.map(lambda c: self.array.chunk(tuple(int(v) for v in c)), chunks))
        some = np.flatnonzero(ok)
        for k, block in enumerate(blocks):
            m = some[which.ravel() == k]
            if block is not None:
                out[m] = block[tuple((i[m] - chunks[k] * size).T)]
        return out.reshape(points.shape[:-1])


class Cut:
    """A plane through a place. right, down: its directions in the picture, z y x"""

    def __init__(self, name, at, right, down, wide, unit):
        self.name, self.at, self.right, self.down = name, np.asarray(at, float), np.asarray(right, float), np.asarray(down, float)
        self.across, self.wide, self.unit = np.cross(self.right, self.down), wide, unit

    def places(self, um):
        """The place of every pixel of this size"""
        n = int(self.wide * 1000 / um) // 2
        s = np.arange(-n, n + 1) * um / self.unit
        return self.at + s[None, :, None] * self.right + s[:, None, None] * self.down

    def lines(self, x):
        """Where a surface (z y x at every vertex, NaN: none) crosses the plane: lines of points, mm to the right and mm down"""
        import contourpy

        way = x - self.at
        near = np.isfinite(way[..., 0]) & (np.abs(way) < 0.8 * self.wide * 1000 / self.unit).all(-1)
        rows, columns = np.flatnonzero(near.any(1)), np.flatnonzero(near.any(0))
        if len(rows) < 2 or len(columns) < 2:
            return []
        way = way[max(0, rows[0] - 1) : rows[-1] + 2, max(0, columns[0] - 1) : columns[-1] + 2]
        off, there = way @ self.across, np.isfinite(way[..., 0])
        if not (off[there] > 0).any() or not (off[there] <= 0).any():
            return []
        found = contourpy.contour_generator(z=np.ma.array(np.where(there, off, 0), mask=~there), corner_mask=False).lines(1e-6)
        spots = [ndi.map_coordinates(np.where(there, way @ v, 0), f[:, ::-1].T, order=1, mode="nearest") for f in found for v in (self.right, self.down)]
        return [np.stack(q, 1) * self.unit / 1000 for q in zip(spots[::2], spots[1::2])]


def cuts(at, out, wide, unit):
    """The two planes: level, and upright along the way outward (y x)"""
    y, x = np.asarray(out, float) / max(np.hypot(*out), 1e-9)
    return Cut("level: x to the right, y down", at, (0, 0, 1), (0, 1, 0), wide, unit), Cut("upright: outward to the right, higher planes at the top", at, (0, y, x), (-1, 0, 0), wide, unit)


def picture(file, scan, two, drawn, title):
    """drawn: for each of the cuts the lines [(points, colour, width, what to write on it, where: 0 at its right or upper end, a part of its
    length from the other end)]"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 6.1), dpi=110, facecolor="white")
    for ax, cut, lines in zip(axes, two, drawn):
        half = cut.wide / 2
        page = scan.at(cut.places(scan.um))
        low, high = np.percentile(page[page > 0], (2, 99.5)) if (page > 0).any() else (0, 1)
        ax.imshow(page, cmap="gray", vmin=low, vmax=max(high, low + 1), extent=(-half, half, half, -half), interpolation="bilinear")
        for points, colour, width, text, where in lines:
            ax.plot(points[:, 0], points[:, 1], color=colour, lw=width, solid_capstyle="round", alpha=0.95)
            inside = points[(np.abs(points) < 0.95 * half).all(1)]
            if text and len(inside) > 3:
                way = inside[np.argsort(inside[:, 1] - inside[:, 0])]  # from the right and upper end to the left and lower one
                ax.text(*way[0 if not where else -1 - int(where * len(way))], text, color="black", fontsize=8, ha="left" if where else "right", va="center", bbox=dict(boxstyle="round,pad=0.15", fc=colour, ec="none", alpha=0.9))
        ax.plot(0, 0, "o", ms=13, mfc="none", mec="white", mew=1.4)
        ax.plot([-0.93 * half, -0.93 * half + 0.5], [0.93 * half] * 2, color="white", lw=3)
        ax.text(-0.93 * half + 0.25, 0.9 * half, "0.5 mm", color="white", fontsize=9, ha="center", va="bottom")
        ax.set(xlim=(-half, half), ylim=(half, -half), xticks=[], yticks=[])
        ax.set_title(cut.name, fontsize=9.5)
    fig.suptitle(title, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(file)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("place", metavar="X,Y,Z")
    ap.add_argument("unrolling", nargs="+", metavar="NAME=WINDINGS")
    ap.add_argument("--wide", type=float, default=3.0, metavar="MM")
    a = ap.parse_args()
    from windings import Windings

    with open(a.config) as f:
        about = json.load(f)
    scan = Scan(about)
    at = (np.array([float(v) for v in a.place.split(",")])[::-1] + 0.5) * vesdata.voxel_um(about) / scan.unit - 0.5
    high = a.wide * 1000 / scan.unit
    drawn, two = ([], []), None
    for (light, _), one in zip(COLOURS, a.unrolling):
        name, _, folder = one.partition("=")
        w = Windings(folder, about, (at[0] - high, at[0] + high))
        two = two or cuts(at, w.u.from_core(at), a.wide, scan.unit)
        for number, x, _ in w.sheets:
            for lines, cut in zip(drawn, two):
                lines += [(q, light, 1.6, f"{name} {number * w.u.sign}", 0) for q in cut.lines(x)]
    picture(a.out, scan, two, drawn, f"{about['scroll']}, x y z {a.place.replace(',', ' ')}")
    print(f"{a.out}: " + ", ".join(f"{len(lines)} lines in the {cut.name.split(':')[0]} cut" for lines, cut in zip(drawn, two)))


if __name__ == "__main__":
    main()
