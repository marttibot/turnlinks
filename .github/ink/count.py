#!/usr/bin/env python3
"""count.py NAME OUT SHEETWALK BENCH [--strip 41 50]: the rows test of sheetwalk (bench/ink_rows.py --across 40) on a joined strip, and
where in the scroll each of its places lies. Prints numbers only; the pictures stay on this machine and go with it.

The papyrus that is judged is the same for every set: from the inner end of sheetwalk's winding 41 to the outer end of its 49, and the
heights that lie 8 to 166 mm below the upper edge of its own strip. Both are read from the geometry alone."""
import argparse, json, sys
from pathlib import Path
import numpy as np
import tifffile
from PIL import Image

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("name"); ap.add_argument("out"); ap.add_argument("other"); ap.add_argument("bench")
ap.add_argument("--strip", nargs=2, type=int, default=(41, 49)); ap.add_argument("--range", nargs=2, type=float, default=(41.0, 50.03))
ap.add_argument("--z", nargs=2, type=int); ap.add_argument("--mm", nargs=2, type=float, default=(8, 166))
a = ap.parse_args()
sys.path[:0] = [a.bench]
import ink_rows as R
from scipy.ndimage import distance_transform_edt
from sheetwalk import cli, reading

Image.MAX_IMAGE_PIXELS = None
WIDE, TALL = 40.0, 21000.0
scroll = cli.open_scroll("PHerc0125")
axis = np.array(sorted((p["z"], p["y"], p["x"]) for p in json.load(open(a.other + "/umbilicus.json"))["control_points"]), float)


def part(p):
    y, x = (np.interp(p[..., 0], axis[:, 0], axis[:, k]) for k in (1, 2))
    return np.mod(np.arctan2(p[..., 1] - y, p[..., 2] - x) / (2 * np.pi), 1)


def filled(v):
    return v[tuple(distance_transform_edt(~np.isfinite(v), return_distances=False, return_indices=True))]


def strip(folder, windings):
    """For every pixel of the joined strip: is there papyrus, its number with the part of a turn, its height. Joined as the ink is"""
    out = Path(folder); cli.counted(scroll, out)
    pixel, by = reading.PIXEL, reading.smaller(scroll, out, a.z, windings, reading.PIXEL)
    sense, size, kept = reading.facts(out)["spiral_outward_sense"], pixel / scroll.facts["voxel_size_um"], {}
    for n, place in reading.places(out, windings):
        points, step = reading.between(place, a.z)
        shape = tuple((int((k - 1) * step / size) + 1) // by for k in points.shape[:2])
        r, c = (((np.arange(k) * by + (by - 1) / 2) * size / step) for k in shape)
        ok = np.isfinite(points[..., 0])
        if (place / "number.tif").exists():
            T = tifffile.imread(place / "number.tif").astype(float)
            z = reading.read_surface(place)[0][..., 0]
            T = T[((z >= a.z[0]) & (z < a.z[1])).any(1)] if a.z else T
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
    J = {k: v.astype(np.float32) for k, v in reading.joined(scroll, out, kept, a.z, pixel * by).items()}
    t = J["T"] * 16 + 38; f = np.arctan2(J["s"] - .5, J["c"] - .5) / (2 * np.pi)
    return J["there"] > .5, np.round(t - f) + f, J["z"] * TALL, pixel * by / 1000


# the heights: from sheetwalk's own strip
there, T, z, mm = strip(a.other, [41, 49] if not a.z else list(a.strip))
height = lambda at: float(np.median(z[max(int(at / mm) - 3, 0) : int(at / mm) + 4][there[max(int(at / mm) - 3, 0) : int(at / mm) + 4]]))
if a.z:
    a.mm = (0, len(z) * mm)
top, end = height(a.mm[0]) if a.mm[0] else (z[there].max() if z[there][:1000].mean() > z[there][-1000:].mean() else z[there].min()), height(min(a.mm[1], (len(z) - 8) * mm))
print(f"heights that are judged: {top:.0f} to {end:.0f}, a pixel of the strip {mm * 1000:.1f} um", flush=True)
if Path(a.out).resolve() != Path(a.other).resolve():
    there, T, z, mm = strip(a.out, list(a.strip))
title = "w%03d-w%03d" % tuple(a.strip)
file = lambda what: Path(a.out) / "read" / f"{title}_{what}.png"
papyrus, R.MM = R.small(file("papyrus")); papyrus = papyrus > 0
print("strip", papyrus.shape, "geometry", there.shape, "pixel", round(R.MM * 1000, 2), flush=True)
h, w = min(len(papyrus), len(there)), min(papyrus.shape[1], there.shape[1])
papyrus, there, T, z = papyrus[:h, :w], there[:h, :w], T[:h, :w], z[:h, :w]
row = np.array([np.median(z[k][there[k]]) if there[k].sum() > 200 else np.nan for k in range(h)])
ok = np.isfinite(row); row = np.interp(np.arange(h), np.flatnonzero(ok), row[ok]); down = row[-1] < row[0]
begin, stop = (int(np.argmin(np.abs(row - v))) for v in (top, end)); rows = slice(min(begin, stop), max(begin, stop))
column = np.array([np.median(T[rows, k][there[rows, k]]) if there[rows, k].sum() > 200 else np.nan for k in range(w)])
ok = np.isfinite(column); column = np.interp(np.arange(w), np.flatnonzero(ok), column[ok])
inside = np.flatnonzero((column >= a.range[0]) & (column <= a.range[1])); left0 = int(inside[0]); cut = slice(left0, int(inside[-1]) + 1)
print(f"rows {rows.start} to {rows.stop} ({rows.start * R.MM:.1f} to {rows.stop * R.MM:.1f} mm), columns {cut.start} to {cut.stop} of {w}, count {column[cut.start]:.2f} to {column[cut.stop - 1]:.2f}", flush=True)
answer = dict(name=a.name, mm=R.MM, rows=[rows.start, rows.stop], columns=[cut.start, cut.stop], papyrus_cm2=float(papyrus[rows, cut].sum() * R.MM**2 / 100))
for what in ("ink",):  # the control is read alone, and its picture has the same name
    ink = 1 - R.small(file(what))[0][:h, :w] / 255
    for how, r, c in (("same papyrus", rows, cut), ("8 to 166 mm from its own edge, whole strip", slice(int(a.mm[0] / R.MM), int(min(a.mm[1] / R.MM, h))), slice(0, w))):
        found, chance = R.across(R.pieces(ink[:, c], papyrus[:, c], r, WIDE))
        places = []
        for left, share, distance, slope, own in found:
            k = c.start + int((left + WIDE / 2) / R.MM); at = slice(max(k - 40, 0), k + 41); m = there[r][:, at]
            places.append([round(float(v), 4) for v in (left, share, distance, slope, own, np.median(T[r][:, at][m]) if m.any() else np.nan)])
        q = np.array(places); star = q[:, 1] > q[:, 4]
        answer[f"{what}, {how}"] = dict(places=places, most=float(max(chance)))
        print(f"{a.name}, {how}: rows stand out at {int(star.sum())} of {len(q)} places ({100 * star.mean():.0f} %), beyond every place by chance at {int((q[:, 1] > max(chance)).sum())}; share that repeats, mean {q[:, 1].mean():.4f}, by chance {q[:, 4].mean():.4f}", flush=True)
print("NUMBERS " + json.dumps(answer))
