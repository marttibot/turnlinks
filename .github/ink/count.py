#!/usr/bin/env python3
"""count.py NAME OUT SHEETWALK BENCH --strip FROM TO --range A B [--rehearse]: the rows test of sheetwalk (bench/ink_rows.py --across 40) on a
joined strip of the windings FROM to TO in OUT, and where in the scroll each of its places lies. Prints numbers only; the pictures stay on
this machine and go with it.

The papyrus that is judged is the same for every set, and is read from the geometry alone: from the inner end of sheetwalk's winding 41 to
the outer end of its 49, at the heights that lie 8 to 166 mm below the upper edge of its own whole strip. A set is read in two halves that
share a winding, on two machines; a place counts in the half in which its middle lies (A to B, in sheetwalk's count).
--rehearse: instead of the ink that was read, random spots that are written as if they had been read. It tries this program out before the
hours of reading begin."""
import argparse, json, sys
from pathlib import Path
import numpy as np
import tifffile
from PIL import Image

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("name"); ap.add_argument("out"); ap.add_argument("other"); ap.add_argument("bench")
ap.add_argument("--strip", nargs=2, type=int, required=True); ap.add_argument("--range", nargs=2, type=float, required=True)
ap.add_argument("--rehearse", action="store_true")
a = ap.parse_args()
sys.path[:0] = [a.bench]
import ink_rows as R
from scipy.ndimage import distance_transform_edt, gaussian_filter
from sheetwalk import cli, reading

Image.MAX_IMAGE_PIXELS = None
WIDE, TALL, MM, ALL = 40.0, 21000.0, (8, 166), (41.0, 50.03)
WHOLE, HALF = reading.STRIP, 7.6e7  # pixels of a strip: so that half a strip has pixels as large as the whole one
scroll = cli.open_scroll("PHerc0125")
axis = np.array(sorted((p["z"], p["y"], p["x"]) for p in json.load(open(a.other + "/umbilicus.json"))["control_points"]), float)


def part(p):
    y, x = (np.interp(p[..., 0], axis[:, 0], axis[:, k]) for k in (1, 2))
    return np.mod(np.arctan2(p[..., 1] - y, p[..., 2] - x) / (2 * np.pi), 1)


def filled(v):
    return v[tuple(distance_transform_edt(~np.isfinite(v), return_distances=False, return_indices=True))]


def strip(folder, windings, pixels):
    """For every pixel of the joined strip: is there papyrus, its number with the part of a turn, its height. Joined as the ink is"""
    reading.STRIP, out = pixels, Path(folder); cli.counted(scroll, out)
    pixel, by = reading.PIXEL, reading.smaller(scroll, out, None, windings, reading.PIXEL)
    sense, size, kept = reading.facts(out)["spiral_outward_sense"], pixel / scroll.facts["voxel_size_um"], {}
    for n, place in reading.places(out, windings):
        points, step = reading.between(place, None)
        shape = tuple((int((k - 1) * step / size) + 1) // by for k in points.shape[:2])
        r, c = (((np.arange(k) * by + (by - 1) / 2) * size / step) for k in shape)
        ok = np.isfinite(points[..., 0])
        if (place / "number.tif").exists():
            T = tifffile.imread(place / "number.tif").astype(float)
        else:
            f = np.where(ok, part(np.nan_to_num(points)), np.nan)
            run = np.broadcast_to(np.arange(points.shape[1]) / points.shape[1] * 1.03, f.shape)
            T = f + np.round(run - f) + n
        def line(v):
            v = filled(v); i, j = np.clip(r.astype(int), 0, len(v) - 2), np.clip(c.astype(int), 0, v.shape[1] - 2)
            e, w = (r - i)[:, None], (c - j)[None]; i, j = i[:, None], j[None]
            return (1 - e) * ((1 - w) * v[i, j] + w * v[i, j + 1]) + e * ((1 - w) * v[i + 1, j] + w * v[i + 1, j + 1])
        near = ok[np.clip(np.round(r).astype(int), 0, len(ok) - 1)[:, None], np.clip(np.round(c).astype(int), 0, ok.shape[1] - 1)[None]]
        t = line(T)
        pics = dict(there=near, T=(t - 38) / 16, c=np.cos(2 * np.pi * t) / 2 + .5, s=np.sin(2 * np.pi * t) / 2 + .5, z=line(points[..., 0]) / TALL)
        kept[n] = {k: reading.upright(v.astype(np.float32), sense) for k, v in pics.items()}
    J = {k: v.astype(np.float32) for k, v in reading.joined(scroll, out, kept, None, pixel * by).items()}
    t = J["T"] * 16 + 38; f = np.arctan2(J["s"] - .5, J["c"] - .5) / (2 * np.pi)
    return J["there"] > .5, np.round(t - f) + f, J["z"] * TALL, pixel * by


there, T, z, um = strip(a.other, [41, 49], WHOLE)  # the heights that are judged
def height(mm):
    k = int(mm / um * 1000); k = slice(max(k - 3, 0), k + 4); return float(np.median(z[k][there[k]]))
top, end = height(MM[0]), height(MM[1])
print(f"sheetwalk's strip is {there.shape[1] * um / 1e4:.1f} cm long and {len(there) * um / 1e4:.1f} cm high, pixels of {um:.1f} um; judged are the heights {top:.0f} to {end:.0f}", flush=True)
there, T, z, um = strip(a.out, list(a.strip), HALF)
files = f"{a.out}/read/w{a.strip[0]:03d}-w{a.strip[1]:03d}_"
if a.rehearse:
    Path(a.out, "read").mkdir(exist_ok=True); spots = gaussian_filter(np.random.default_rng(1).random(there.shape), 6)
    reading.save(there * (0.5 + 0.4 * np.random.default_rng(2).random(there.shape)).astype(np.float32), files + "papyrus.png", um, True)
    reading.save(np.where(there, 1 - np.clip((spots - .5) * 20, 0, 1), 1).astype(np.float32), files + "ink.png", um)
papyrus, R.MM = R.small(files + "papyrus.png"); papyrus = papyrus > 0
by = max(round(4 * reading.PIXEL / um), 1); there, T, z = (v[by // 2 :: by, by // 2 :: by] for v in (there, T, z))
print("strip", papyrus.shape, "geometry", there.shape, f"pixel {R.MM * 1000:.2f} um; both say papyrus or none at", end=" ")
h, w = min(len(papyrus), len(there)), min(papyrus.shape[1], there.shape[1])
papyrus, there, T, z = papyrus[:h, :w], there[:h, :w], T[:h, :w], z[:h, :w]
print(f"{100 * (papyrus == there).mean():.1f} %", flush=True)


def along(v, axis_):
    """The middle value of every row or column, with those between where one has too little"""
    v, ok = (v, there) if axis_ == 1 else (v.T, there.T)
    m = np.array([np.median(p[q]) if q.sum() > 200 else np.nan for p, q in zip(v, ok)]); good = np.isfinite(m)
    return np.interp(np.arange(len(m)), np.flatnonzero(good), m[good])


row, column = along(z, 1), along(T, 0)
begin, stop = sorted(int(np.argmin(np.abs(row - v))) for v in (top, end)); rows = slice(begin, stop)
inside = np.flatnonzero((column >= ALL[0]) & (column <= ALL[1])); cut = slice(int(inside[0]), int(inside[-1]) + 1)
print(f"rows {begin} to {stop} ({begin * R.MM:.1f} to {stop * R.MM:.1f} mm), columns {cut.start} to {cut.stop} of {w}, count {column[cut.start]:.2f} to {column[cut.stop - 1]:.2f}", flush=True)
ink = 1 - R.small(files + "ink.png")[0][:h, :w] / 255
found, chance = R.across(R.pieces(ink[:, cut], papyrus[:, cut], rows, WIDE))
places = []
for left, share, distance, slope, own in found:
    k = cut.start + int((left + WIDE / 2) / R.MM); at = slice(max(k - 40, 0), k + 41); m = there[rows][:, at]
    middle = float(np.median(T[rows][:, at][m])) if m.any() else float(column[k])
    if a.range[0] <= middle < a.range[1]:
        places.append([round(float(v), 4) for v in (left, share, distance, slope, own, middle)])
q = np.array(places); star = q[:, 1] > q[:, 4]
print(f"{a.name}: rows stand out at {int(star.sum())} of {len(q)} places ({100 * star.mean():.0f} %); share that repeats, mean {q[:, 1].mean():.4f}, by chance {q[:, 4].mean():.4f}", flush=True)
print("NUMBERS " + json.dumps(dict(name=a.name, rehearsal=a.rehearse, mm=R.MM, rows=[begin, stop], columns=[cut.start, cut.stop], papyrus_cm2=round(float(papyrus[rows, cut].sum() * R.MM**2 / 100), 1), places=places)))
