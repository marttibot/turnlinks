#!/usr/bin/env python3
"""Map of the unrolled scroll: every turn in its place, from the outside (top left) to the core, with surface patches of
any method drawn where they belong.  Part of TurnLinks, MIT licence.

usage: unrolled_map.py SURFACES OUT.png [--patches PATCHES.csv] [--rows 8] [--px 0.4] [--pictures FOLDER]

SURFACES   the surfaces of a run (its windings/ folder)
--patches  table from patch_turns.py: the meshes of the listed ATLAS patches are taken from $TL_PATCH_CACHE and drawn on
           the turn that the table gives
--pictures pictures that unroll_volume.py made of the same surfaces, for example an ink prediction, or the CT with --mean
--px       millimetres per pixel
Grey = a detected sheet, dark grey = the surface follows its neighbours only, black = nothing; coloured = patches, one colour
per patch.
"""

import argparse
import csv
import glob
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/eval", HERE]
import vesdata  # noqa: E402
FONT, YELLOW = cv2.FONT_HERSHEY_SIMPLEX, (0, 200, 255)
TITLE = 14  # pixels above every row, for the numbers of the turns


def read_turn(folder):
    """Grid of z y x in level-0 voxels (NaN where there is no surface; the first column is the outer end),
    support, and the contents of meta.json."""
    import tifffile

    meta = vesdata.about(folder)
    grid = np.stack([tifffile.imread(f"{folder}/{c}.tif").astype(np.float32) for c in "zyx"], -1)
    support = tifffile.imread(folder + "/support.tif")
    grid[support == 0] = np.nan
    return grid, support, meta


class Strip:
    """Picture of one turn. The columns of its grid are arc length, the rows are planes; both are scaled to px mm."""

    def __init__(self, folder, bottom, height_px, px):
        self.grid, self.support, meta = read_turn(folder)
        mm = meta["voxel_size_um"] / 1000  # per level-0 voxel
        self.cell = mm / meta["scale"][0]  # mm per column
        self.px, self.h = px, height_px
        self.w = max(1, int(round(self.grid.shape[1] * self.cell / px)))
        rows = np.flatnonzero(np.isfinite(self.grid[..., 0]).any(1))
        self.empty = len(rows) < 2
        if self.empty:
            return
        z = np.array([np.nanmedian(self.grid[r, :, 0]) for r in rows])
        step = (z[-1] - z[0]) / max(1, rows[-1] - rows[0])  # level-0 voxels per row
        self.row_mm, self.top = step * mm, (z[0] - rows[0] * step - bottom) * mm / px  # top = pixel of grid row 0
        value = np.where(self.support > 1, 150, 90 * (self.support > 0)).astype(np.float32)
        blur = max(1, int(round(px / self.cell)))
        if blur > 1:
            value = cv2.blur(value, (blur, blur))
        x, y = px / self.cell, px / self.row_mm  # grid cells per pixel
        to_grid = np.float32([[x, 0, 0.5 * x - 0.5], [0, y, (0.5 - self.top) * y - 0.5]])
        how = cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP
        grey = cv2.warpAffine(value, to_grid, (self.w, self.h), flags=how, borderValue=0)
        self.image = np.repeat(grey[..., None], 3, 2)

    def show(self, file):
        """Puts a picture in the place of the grey, if there is one."""
        fibres = cv2.imread(file, 0)
        if fibres is None:
            return
        size = self.w, max(1, int(round(len(self.grid) * self.row_mm / self.px)))
        fibres = cv2.resize(fibres, size, interpolation=cv2.INTER_AREA).astype(np.float32)
        plane, top = np.zeros((self.h, self.w), np.float32), int(round(self.top))
        first = max(0, top)
        fibres = fibres[max(0, -top) :][: self.h - first]
        plane[first : first + len(fibres)] = fibres
        self.image = np.repeat(np.where(self.image[..., 0] > 0, plane, 0)[..., None], 3, 2)

    def draw(self, points, colour):
        """Colours the places where points lie within 12 voxels of this turn; False if there are too few."""
        if not hasattr(self, "tree"):
            there = np.isfinite(self.grid[..., 0])
            self.tree, self.at = cKDTree(self.grid[there]), np.nonzero(there)
        distance, i = self.tree.query(points, distance_upper_bound=12.0)
        i = i[np.isfinite(distance)]
        if len(i) < 5:
            return False
        row, column = self.at[0][i], self.at[1][i]
        y = np.clip((self.top + (row + 0.5) * self.row_mm / self.px).astype(int), 0, self.h - 1)
        x = np.clip(((column + 0.5) * self.cell / self.px).astype(int), 0, self.w - 1)
        covered = np.zeros((self.h, self.w), np.uint8)
        covered[y, x] = 1
        covered = cv2.morphologyEx(covered, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        self.image[covered] = 0.35 * self.image[covered] + 0.65 * colour()
        return True


def patch_points(row):
    """Vertices of an ATLAS patch from the store of eval/patches.py; None if it is not there."""
    import patches

    file = f"{patches.CACHE}/{row['source']}/{row['name']}.npz"
    if not os.path.exists(file):
        file = next(iter(glob.glob(f"{patches.CACHE}/**/{row['name']}.npz", recursive=True)), None)
    if not file:
        return None
    points = patches._load(file).reshape(-1, 3)
    return points[np.isfinite(points[:, 0])]


def lay_out(strips, rows):
    """All turns one after the other in lines of equal width; a turn may go on in the next line."""
    total = sum(image.shape[1] for _, image in strips)
    width = int(np.ceil(total / rows)) + max(image.shape[1] for _, image in strips) // 2
    height = strips[0][1].shape[0] + TITLE
    lines, x = [np.zeros((height, width, 3), np.uint8)], 0
    for number, image in strips:
        done = 0
        while done < image.shape[1]:
            if x == width:
                lines.append(np.zeros((height, width, 3), np.uint8))
                x = 0
            n = min(image.shape[1] - done, width - x)
            lines[-1][TITLE:, x : x + n] = image[:, done : done + n]
            if done == 0:
                cv2.putText(lines[-1], f"{number:+d}", (x + 2, 11), FONT, 0.36, (0, 220, 255), 1, cv2.LINE_AA)
            x, done = x + n, done + n
    return np.vstack(lines), total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surfaces")
    ap.add_argument("out")
    ap.add_argument("--patches")
    ap.add_argument("--rows", type=int, default=8, help="lines of the map")
    ap.add_argument("--px", type=float, default=0.4)
    ap.add_argument("--pictures")
    ap.add_argument("--least", type=float, default=0.02, help="smallest patch in cm2")
    a = ap.parse_args()
    turns, bottom, top = [], 1e9, -1e9
    for folder in glob.glob(a.surfaces + "/windings/w*"):
        meta = vesdata.about(folder)
        turns.append((meta["winding"], folder))
        bottom, top = min(bottom, meta["bbox"][0][2]), max(top, meta["bbox"][1][2])
    if not turns:
        sys.exit("no surfaces in " + a.surfaces)
    mm = meta["voxel_size_um"] / 1000
    height_px = int((top - bottom) * mm / a.px) + 1
    on_turn = {}
    if a.patches:
        with open(a.patches) as f:
            for row in csv.DictReader(f):
                if row["good"] == "1" and float(row["cm2"]) >= a.least:
                    on_turn.setdefault(int(row["turn"]), []).append(row)

    rng = np.random.default_rng(4)

    def colour():
        hue = np.uint8([[[rng.uniform(0, 180), 190, 240]]])
        return cv2.cvtColor(hue, cv2.COLOR_HSV2BGR)[0, 0].astype(np.float32)

    strips, drawn, area = [], 0, 0.0
    for number, folder in sorted(turns, reverse=True):
        strip = Strip(folder, bottom, height_px, a.px)
        if strip.empty:
            continue
        name = os.path.basename(folder)
        if a.pictures:
            strip.show(f"{a.pictures}/{name}.png")
        for row in on_turn.get(number, []):
            points = patch_points(row)
            if points is not None and strip.draw(points, colour):
                drawn, area = drawn + 1, area + float(row["cm2"])
        strip.image[:, -1] = YELLOW  # end of the turn
        strips.append((number, np.clip(strip.image, 0, 255).astype(np.uint8)))

    image, total = lay_out(strips, a.rows)
    h, w = image.shape[:2]
    bar = int(50 / a.px)  # 5 cm
    cv2.rectangle(image, (w - bar - 12, h - 12), (w - 12, h - 7), (255, 255, 255), -1)
    cv2.putText(image, "5 cm", (w - bar - 12, h - 18), FONT, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(a.out, image)
    text = f"{a.out}: {len(strips)} turns, {total * a.px / 1000:.2f} m x {(top - bottom) * mm / 10:.1f} cm"
    print(text + (f", {drawn} patches, {area:.1f} cm2" if a.patches else ""))


if __name__ == "__main__":
    main()
