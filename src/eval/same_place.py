#!/usr/bin/env python3
"""Do the registrations lead to the same papyrus? Asked of the scans themselves.  Part of TurnLinks, MIT licence.

    python3 same_place.py [VOLUME ...]        volumes of tl_vc3d.OTHERS, for example 20261223220532; none: all of them

tl_vc3d.py leads every place from the scan in which a scroll was solved to the one that is open in VC3D, through a matrix. This cuts blocks of
0.8 mm out of the first scan, at random places in the papyrus, looks up where they lie in the second one, and compares: how alike are the two
(1: the same), and how far would one have to be moved to fit best? The last number has steps of a voxel of about 19 um. The way back through
the matrix is asked as well: it must not fit. Needs the web, a minute for a scan and no GPU; for the reconstructions of December 2026 also
pip install vc-delta3d."""

import argparse
import glob
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import tl_vc3d
import vesdata
from vz import BUCKET

UM, SIDE, FAR = 19.2, 42, 10  # size of a voxel in which the scans are compared, the side of a block in them, and how far one is moved
PLACES, LOTS = 60, 12  # so many places are wanted of every scan, and so many times as many are tried
AWAY = 1.5, 12  # mm from the core
CLEAR = 0.5  # so alike two blocks must be before their distance means anything


class Scan:
    def __init__(self, scroll, name):
        self.um = float(re.search(r"([\d.]+)um", name)[1])
        self.level = max(0, round(np.log2(UM / self.um)))
        self.per = 2**self.level
        self.voxels = vesdata.level(f"{BUCKET}{scroll}/volumes/{name}", self.level)

    def block(self, low, high):
        """The voxels of a box (z y x, cut at the edges of the scan), and where it begins; None, if nothing is left"""
        low = np.maximum(np.floor(low).astype(int), 0)
        high = np.minimum(np.ceil(high).astype(int) + 1, self.voxels.shape)
        if (high - low < 3).any():
            return None, low
        return np.asarray(self.voxels[tuple(map(slice, low, high))]).astype(np.float32), low


def compare(ours, other, matrix, place):
    """place: x y z in voxels of our scan. How alike the two are there, how alike after the best shift, and its length in um. None: one of
    the two shows no papyrus there"""
    middle = (np.array(place)[::-1] + 0.5) / ours.per - 0.5
    a, low = ours.block(middle - SIDE / 2, middle + SIDE / 2)
    if a is None or min(a.shape) < SIDE or (a > 0).mean() < 0.9 or a.std() < 4:
        return None
    grid = np.stack(np.meshgrid(*(np.arange(n) + k for n, k in zip(a.shape, low)), indexing="ij"), -1).reshape(-1, 3)
    m = np.array(matrix).reshape(3, 4)
    there = ((grid + 0.5) * ours.per - 0.5)[:, ::-1] @ m[:, :3].T + m[:, 3]
    there = (there[:, ::-1] + 0.5) / other.per - 0.5
    if (there.min(0) < 1).any() or (there.max(0) > np.array(other.voxels.shape) - 2).any():
        return None
    b, low = other.block(there.min(0) - 1, there.max(0) + 1)
    if b is None or (b > 0).mean() < 0.8:
        return None
    size = ours.um * ours.per
    finer = other.um * other.per / size
    b = ndi.gaussian_filter(b, 0.5 / finer) if finer < 0.7 else b
    b = ndi.map_coordinates(b, (there - low).T, order=1, mode="nearest").reshape(a.shape)
    a, b = ((v - v.mean()) / max(v.std(), 1e-6) for v in (a, b))
    here = float((a * b).mean())
    soft = np.prod(np.meshgrid(*map(np.hanning, a.shape), indexing="ij"), 0)
    f = np.fft.rfftn(a * soft).conj() * np.fft.rfftn(b * soft)
    peak = np.fft.irfftn(f / (np.abs(f) + 1e-3 * np.abs(f).max()), a.shape)  # phase correlation: high at the shift that fits
    near = np.stack(np.meshgrid(*[np.arange(-FAR, FAR + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    shift = near[peak[tuple(near.T)].argmax()]
    of_a, of_b = (tuple(slice(max(0, k), n + min(0, k)) for k, n in zip(way * shift, a.shape)) for way in (-1, 1))
    after = float((a[of_a] * b[of_b]).mean())
    return (here, after, float(np.linalg.norm(shift)) * size) if after > here else (here, here, 0.0)


def ask(ours, other, matrix, about):
    """Random places round the core of the scroll, until enough of them show papyrus in both scans"""
    core, unit, out = np.array([c[:3] for c in about["core"]], float), 2 ** vesdata.ct_level(about), []

    def one(i):
        rng = np.random.default_rng(i)
        z = rng.uniform(*np.percentile(core[:, 0], (4, 96)))
        r, turn = rng.uniform(*AWAY) * 1000 / (unit * ours.um), rng.uniform(0, 2 * np.pi)
        x, y = (np.interp(z, core[:, 0], core[:, k]) + r * way(turn) for k, way in ((1, np.cos), (2, np.sin)))
        place = [(v + 0.5) * unit - 0.5 for v in (x, y, z)]
        return compare(ours, other, tl_vc3d.holds(matrix, place), place)

    with ThreadPoolExecutor(8) as pool:
        for lot in range(LOTS):
            out += [v for v in pool.map(one, range(lot * PLACES, (lot + 1) * PLACES)) if v]
            if len(out) >= PLACES or lot > 4 and len(out) < 3:
                break
    return np.array(out).reshape(-1, 3)


def said(found):
    if not len(found):
        return "no papyrus there"
    clear = found[found[:, 1] > CLEAR]
    text = f"{len(found)} places, alike {np.median(found[:, 0]):.2f}, after the best shift {np.median(found[:, 1]):.2f}"
    if len(clear) > len(found) / 2:
        text += f"; the shift: {np.median(clear[:, 2]):.0f} um, nine in ten within {np.percentile(clear[:, 2], 90):.0f}"
    return text


def volumes(scroll):
    """The scans of a scroll in the open data: their names, by their numbers"""
    page = vesdata.fetch(f"{BUCKET}?list-type=2&delimiter=/&prefix={scroll}/volumes/") or b""
    return {name[:14]: name for name in re.findall(r"<Prefix>[^<]*/volumes/([^</]+)/</Prefix>", page.decode())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("volume", nargs="*")
    configs = []
    for f in sorted(glob.glob(os.path.join(HERE, "..", "..", "configs", "*.json"))):
        with open(f) as g:
            configs.append(json.load(g))
    for volume in ap.parse_args().volume or tl_vc3d.OTHERS:
        base, matrix = tl_vc3d.scan_of(volume)
        about = next(c for c in configs if base in c["ct"])
        scroll = about["ct"].split("/")[0]
        names = volumes(scroll)
        if volume not in names:
            print(f"{volume} of {scroll} is not in the open data", flush=True)
            continue
        ours, other = Scan(scroll, names[base]), Scan(scroll, names[volume])
        matrix = matrix or [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
        print(f"{volume} of {scroll}, {other.um} um, from {base}, {ours.um} um: {said(ask(ours, other, matrix, about))}", flush=True)
        print(f"    the way back instead: {said(ask(ours, other, tl_vc3d.inverse(matrix), about))}", flush=True)


if __name__ == "__main__":
    main()
