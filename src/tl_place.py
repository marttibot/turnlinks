#!/usr/bin/env python3
"""How heavy is a sheet at every place of the roll?  The last step of the count by mass.  Part of TurnLinks, MIT licence.

usage: tl_place.py RUN            prints the map: mass of a sheet by height, in units of "sheet_mass"
       tl_place.py RUN --count    writes the counts (.den) once more; the evidence stage does this by itself

One "sheet_mass" for a whole scan is not enough. In Scroll 1 the same papyrus is a quarter brighter at the lower end of
the scan than in the middle, and 15 % darker at the upper end, and near the rim the sheets are heavier than inside. With
one mass for all, too many sheets are counted where they are heavy and too few where they are light.

Sheets that touch show the mass of a sheet without any count: where the centres of two sheets are only 90 to 145 um apart
there is no room for a third one, so the papyrus between them is one sheet (tl_weigh.py). A scroll has millions of such
pairs. Their mean is taken in cells of about 3.7 x 2.5 x 2.5 mm, smoothed over the neighbours. Sheets that touch are
rather thin, so a typical sheet is taken to weigh "sheet_by_place" times as much. RUN/sheet_mass.npz keeps the map. None of
our configurations uses this: it looked better on slabs of Scroll 1, but was worse on the whole roll (docs/CHOICES.md).
"""

import json
import os
import sys

import numpy as np
from scipy import ndimage as ndi

CELL = np.array([192.0, 128.0, 128.0])  # voxels of the surface level, z y x
NEAR, FAR, GOOD, LEVEL = 4.7, 7.5, 0.35, 0.97  # distance of two sheets that touch, least support, cosine of their normals
FEW = 3.0  # so many pairs with the mean mass are added to every cell: where there are none, the mean counts


def touching(sheetlets, mass):
    """Middle and mass of all pairs of neighbours in a window that touch each other"""
    s = sheetlets
    i = np.flatnonzero((s[1:, :2] == s[:-1, :2]).all(1) & (mass[:-1] >= 0) & (np.minimum(s[1:, 9], s[:-1, 9]) > GOOD))
    a, b = s[i, 5:8], s[i + 1, 5:8]
    n = a + b
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    apart = np.abs(((s[i + 1, 2:5] - s[i, 2:5]) * n).sum(1))
    ok = (apart > NEAR) & (apart < FAR) & (np.abs((a * b).sum(1)) > LEVEL)
    return (s[i, 2:5] + s[i + 1, 2:5])[ok] / 2, mass[i][ok]


class Map:
    """The mean mass of the pairs around every place, in units of "sheet_mass" """

    def __init__(self, places, mass):
        self.mean, self.pairs = float(mass.mean()), len(mass)
        self.low = np.floor(places.min(0) / CELL) * CELL
        cell = ((places - self.low) / CELL).astype(int)
        shape = cell.max(0) + 1
        i = np.ravel_multi_index(cell.T, shape)
        self.many = np.bincount(i, minlength=shape.prod()).reshape(shape).astype(float)
        total = np.bincount(i, mass, shape.prod()).reshape(shape)
        smooth = lambda v: ndi.gaussian_filter(v, 1.0, mode="constant")
        self.value = (smooth(total) + FEW * self.mean) / (smooth(self.many) + FEW)

    def at(self, places):
        return ndi.map_coordinates(self.value, ((places - self.low) / CELL - 0.5).T, order=1, mode="nearest")

    def save(self, file):
        np.savez_compressed(file, low=self.low, cell=CELL, value=self.value.astype(np.float32), pairs=self.many.astype(np.int32))


def read(run, chunk):
    s = np.fromfile(f"{run}/{chunk}.sl", np.float32).reshape(-1, 14)
    m = f"{run}/{chunk}.mas"
    return s, np.fromfile(m, np.float32) if os.path.exists(m) else np.full(len(s), -1, np.float32)


def make_map(run, chunks):
    parts = [touching(*read(run, c)) for c in chunks]
    places, mass = (np.concatenate(v) for v in zip(*parts))
    if len(mass) < 1000:
        sys.exit(f'{run}: only {len(mass)} pairs of sheets that touch, too few for "sheet_by_place"')
    return Map(places, mass)


def count(run, info):
    """Every count is the mass between two sheets, divided by the mass of a sheet at this place."""
    from tl_evidence import beyond_core, write_counts

    here = make_map(run, info["chunks"])
    here.save(run + "/sheet_mass.npz")
    before = after = 0.0
    for c in info["chunks"]:
        s, mass = read(run, c)
        if len(s) < 2:
            continue
        middle = np.r_[(s[1:, 2:5] + s[:-1, 2:5]) / 2, s[-1:, 2:5]]
        mass = beyond_core(np.where(mass < 0, np.nan, mass), s, info)
        new = mass / (info["sheet_by_place"] * here.at(middle))
        write_counts(f"{run}/{c}", new)
        before, after = before + np.nansum(mass), after + np.nansum(new)
    v = np.repeat(here.value[here.many > 0], here.many[here.many > 0].astype(int))
    low, high = np.percentile(v, (5, 95))
    print(f"  the mass of a sheet by place: {here.pairs} pairs of sheets that touch, from {low:.2f} to {high:.2f} of the mean of the scan; {before:.0f} sheets counted, now {after:.0f}", flush=True)


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    run = os.path.abspath(sys.argv[1])
    with open(run + "/run.json") as f:
        info = json.load(f)
    if "--count" in sys.argv:
        if "sheet_by_place" not in info:
            sys.exit('the configuration has no "sheet_by_place"')
        return count(run, info)
    here = make_map(run, info["chunks"])
    print(f'{here.pairs} pairs of sheets that touch, mean mass {here.mean:.2f} of "sheet_mass"\nplanes: mass of a sheet there, mean')
    for i, (v, n) in enumerate(zip(here.value, here.many)):
        if n.sum() >= 1000:
            print(f"  {here.low[0] + i * CELL[0]:6.0f} to {here.low[0] + (i + 1) * CELL[0]:6.0f}: {(v * n).sum() / n.sum():.2f}")


if __name__ == "__main__":
    main()
