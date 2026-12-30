#!/usr/bin/env python3
"""How likely is it that a closed winding has kept to its sheet? trust.tif, estimated anew.  Part of TurnLinks, MIT licence.

usage: tl_trust.py RUN SURFACES [--to FOLDER] [--threads 2]

SURFACES are the closed windings of RUN (tl_surfaces.py, which does this by itself if the run has a witness by then, see tl_witness.py).
trust.tif of every winding and strip is written anew, and with it the areas by trust in meta.json and surfaces.json. --to FOLDER leaves
all that as it is, and writes the new files of the windings only: FOLDER/windings/w+012/trust.tif.

Where does a winding slip from its sheet to the next one? Where it has lost the sheet for a moment, or where the numbers along one sheet
change. And another unrolling, the witness, will hardly slip at the same place. So for every cell of 0.75 mm four things are asked:

  near   of the vertices within 1 mm: how many rest on a detected sheet with this number (support.tif)?
  wide   the same within 5 mm
  torn   of all pairs of neighbouring pieces within 2 mm that lie on one and the same sheet: how many have two different numbers?
  same   of the pieces of this winding within 3.4 mm: for how many does the witness count as here? Its number differs from ours, and by
         the same all over a region where both follow the same sheets. Where the difference changes, one of the two has slipped, and
         nobody knows which: so trust is lower on both sides of such a border, and high again some millimetres away

One formula makes a percentage of them, without a witness of the first three. Its constants were fitted on PHerc0125, by patches of
sheet that neither unrolling has seen (docs/SURFACES.md).
"""

import argparse
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import tifffile
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tifxyz
import vesdata

CELL = 0.75  # mm
NEAR, WIDE, TORN, SAME = 1, 6, 2, 4  # cells to every side: squares of 2.2, 9.7, 3.7 and 6.7 mm
WITNESS = 3.5, 2.1, -17.1, 1.3, -2.6  # logistic: near, wide, torn, same, constant. Fitted on 18,401 patches of sheetvote in PHerc0125
ALONE = 3.6, 2.4, -18.9, 0.0, -1.9  # the same without a witness
USUAL = 0.83  # same, where the witness has nothing within reach: its mean on these patches
BESIDE = 10.0  # voxels of the run: so near to a vertex a piece of sheet lies on its winding
AROUND, REACH, FLAT, LEVEL = 25, 30.0, 1.5, 0.975  # of a piece: neighbours to ask, voxels to them, voxels beside its sheet; cosine of half their angle
FEW = 10  # pieces: a difference to the witness that fewer have on a whole winding is an error
NONE = -9999


def note(witnesses):
    """For meta.json: what trust.tif says"""
    asked = "; asked as well: " + ", ".join(witnesses) if witnesses else ""
    return f"how likely it is, in percent, that the turn has kept to its sheet here (an estimate{asked})"


def around(v, reach):
    """The sum over a square of so many cells to every side"""
    return ndi.uniform_filter(v.astype(np.float32), 2 * reach + 1, mode="constant") * (2 * reach + 1) ** 2


def pairs(place, normal, number, part, block=20000):
    """For every piece of sheet: how many neighbours it has on the same sheet, and how many of these have another number. part: of a turn,
    since the numbering cut; pairs across the cut do not count, because there the number has to change"""
    tree, out = cKDTree(place), np.zeros((len(place), 2), np.int32)
    for a in range(0, len(place), block):
        own = slice(a, a + block)
        far, i = tree.query(place[own], k=AROUND, distance_upper_bound=REACH)
        there = np.isfinite(far) & (far > 6)  # not the piece itself
        i = np.where(there, i, 0)
        mean = normal[i] * np.sign((normal[own, None] * normal[i]).sum(2, keepdims=True)) + normal[own, None]
        size = np.linalg.norm(mean, axis=2)
        beside = np.abs(((place[i] - place[own, None]) * mean).sum(2))
        there &= (size > 2 * LEVEL) & (beside < FLAT * size) & (np.abs(part[i] - part[own, None]) < 0.5)
        out[own] = np.stack([there.sum(1), (there & (number[i] != number[own, None])).sum(1)], 1)
    return out


class Trust:
    """What a run knows about its pieces of sheet: number, place, how torn the numbers are, and how much further the witnesses count"""

    def __init__(self, run, threads=2):
        with open(run + "/run.json") as f:
            about = json.load(f)
        heard = all(os.path.exists(f"{run}/{c}.wit") for c in about["chunks"])
        self.names = list(about.get("witnesses") or {}) if heard else []
        core = np.array([[c[0], c[-1], c[-2]] for c in about["core"]], float)

        def read(chunk):
            sheet = np.fromfile(f"{run}/{chunk}.sl", np.float32).reshape(-1, 14)
            number = np.fromfile(f"{run}/{chunk}.lab", np.int32).reshape(-1, 4)[:, 0]
            ok, further = number != NONE, np.zeros((len(number), 0), np.int16)
            if self.names:
                said = np.fromfile(f"{run}/{chunk}.wit", np.int16).reshape(len(number), len(self.names), 2)
                further = np.where(said[..., 1] > 0, said[..., 0] - number[:, None], NONE).astype(np.int16)
            place, normal, number = sheet[ok, 2:5], sheet[ok, 5:8], number[ok]
            y, x = (place[:, i] - np.interp(place[:, 0], core[:, 0], core[:, i]) for i in (1, 2))
            part = ((np.arctan2(y, x) - np.radians(float(about.get("cut", 0)))) / (2 * np.pi)) % 1
            normal = normal / (np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9)
            return number, place, pairs(place, normal, number, part) if len(place) else np.zeros((0, 2), np.int32), further[ok]

        with ThreadPoolExecutor(threads) as pool:
            number, place, torn, further = (np.concatenate(v) for v in zip(*pool.map(read, about["chunks"])))
        order = np.argsort(number, kind="stable")
        self.number, self.place, self.torn, self.further = number[order], place[order], torn[order], further[order]

    def shares(self, k, grid, support, step):
        """near, wide, torn and same for every cell of winding k, and the vertices to a side of a cell. grid: z y x in voxels of the run,
        support: 0 where there is nothing; step: mm between two vertices"""
        size, (rows, columns) = max(1, round(CELL / step)), support.shape
        in_cells = lambda v: np.add.reduceat(np.add.reduceat(v.astype(np.float32), np.arange(0, rows, size), 0), np.arange(0, columns, size), 1)
        there, found = in_cells(support > 0), in_cells(support == 2)
        near, wide = (around(found, r) / np.maximum(around(there, r), 1) for r in (NEAR, WIDE))
        # every piece of sheet with this number goes to the cell of the nearest vertex
        mine, vertex = slice(*np.searchsorted(self.number, (k, k + 1))), np.flatnonzero(support)
        far, i = cKDTree(grid.reshape(-1, 3)[vertex]).query(self.place[mine], distance_upper_bound=BESIDE)
        on = np.isfinite(far)
        row, column = np.divmod(vertex[i[on]], columns)
        cell = row // size * there.shape[1] + column // size
        many = lambda which, weight=None: np.bincount(cell[which], weight, there.size).reshape(there.shape)
        all_, other = (around(many(slice(None), v), TORN) for v in self.torn[mine][on].T)
        torn, both, whole = other / np.maximum(all_, 1), np.zeros_like(there), np.zeros_like(there)

        def here_and_around(which):
            """Pieces here times pieces around. "Here" is the cell and those beside it, and a little of all around, for a cell in a hole"""
            wider = around(many(which), SAME)
            return (around(many(which), NEAR) + 0.01 * wider) * wider

        for further in self.further[mine][on].T:
            whole += here_and_around(further != NONE)
            for value, n in zip(*np.unique(further, return_counts=True)):
                if value != NONE and n >= FEW:
                    both += here_and_around(further == value)
        return near, wide, torn, np.where(whole > 1e-6, both / np.maximum(whole, 1e-6), USUAL), size

    def percent(self, k, grid, support, step):
        """trust.tif of winding k, 0 where there is nothing"""
        *shares, size = self.shares(k, grid, support, step)
        *weight, constant = WITNESS if self.names else ALONE
        sure = 1 / (1 + np.exp(-sum(w * v for w, v in zip(weight, shares)) - constant))
        sure = np.repeat(np.repeat(sure, size, 0), size, 1)[: support.shape[0], : support.shape[1]]
        return np.where(support > 0, np.clip(np.round(100 * sure), 1, 100), 0).astype(np.uint8)


def again(run, surfaces, to=None, threads=2):
    """Writes trust.tif anew for the finished closed windings of a run"""
    trust = Trust(run, threads)
    with open(run + "/run.json") as f:
        ratio = 2 ** vesdata.ct_level(json.load(f))

    def load(folder):
        grid, support, meta = tifxyz.load(folder)
        return grid, np.where(np.isfinite(grid[..., 0]), 1 if support is None else support, 0), meta

    def one(folder):
        grid, support, meta = load(folder)
        step = meta["voxel_size_um"] / meta["scale"][0] / 1000
        percent = trust.percent(meta["winding"], ((grid + 0.5) / ratio - 0.5).astype(np.float32), support, step)
        if to:
            os.makedirs(f"{to}/windings/{meta['name']}", exist_ok=True)
            return tifxyz.write(f"{to}/windings/{meta['name']}/trust.tif", percent)
        areas = tifxyz.put_trust(folder, grid, support, percent, meta, note(trust.names))
        return f"{meta['winding']:+d}", areas, code(grid[support > 0]), percent[support > 0]

    code = lambda p: np.round(16 * p).astype(np.int64) @ np.array([1, 2**21, 2**42])  # the three coordinates of a vertex as one number
    with ThreadPoolExecutor(threads) as pool:
        done = list(pool.map(one, sorted(glob.glob(surfaces + "/windings/*/"))))
    if to:
        return
    names, areas, vertex, value = zip(*done)
    vertex, first = np.unique(np.concatenate(vertex), return_index=True)
    value = np.concatenate(value)[first]
    for folder in sorted(glob.glob(surfaces + "/strips/*/")):  # every vertex of a strip is one of a winding, if that has not been left out
        grid, support, meta = load(folder)
        percent, own = tifffile.imread(folder + "trust.tif").copy(), code(grid[support > 0])
        i = np.minimum(np.searchsorted(vertex, own), len(vertex) - 1)
        percent[support > 0] = np.where(vertex[i] == own, value[i], percent[support > 0])
        tifxyz.put_trust(folder, grid, support, percent, meta, note(trust.names))
    with open(surfaces + "/surfaces.json") as f:
        report = json.load(f)
    for name, by in zip(names, areas):
        report["by_turn"][name].update(by)
    report.update({name: round(sum(r[name] for r in report["by_turn"].values()), 2) for name in tifxyz.STEPS})
    with open(surfaces + "/surfaces.json", "w") as f:
        json.dump(report, f, indent=1)
    print("trust of " + ", ".join(f"{a} to {b} %: {report[name]:,.0f} cm2" for name, (a, b) in tifxyz.STEPS.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("surfaces")
    ap.add_argument("--to", help="write the new trust.tif of the windings into this folder, and change nothing else")
    ap.add_argument("--threads", type=int, default=min(16, os.cpu_count()), help="each takes about 100 MB")
    a = ap.parse_args()
    again(a.run, a.surfaces.rstrip("/"), a.to, a.threads)


if __name__ == "__main__":
    main()
