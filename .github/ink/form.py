#!/usr/bin/env python3
"""form.py OURS SHEETWALK CONFIG OUT [--windings 41 49]: closed windings of TurnLinks in the form in which sheetwalk reads ink.

OURS: a folder with windings/w+NNN (tifxyz), rows = planes of the scan. SHEETWALK: its published folder of the same scroll (windings, axis).
1. Which of our windings is which of its? Every 4th vertex of its windings asks for our surface within 63 um; the whole number that most of
   them give is the difference of the two counts.
2. Our windings that hold its windings FROM to TO, one after the other, each with the first 3 % of the next one (the program that joins them
   to one strip looks for this overlap), are laid flat by src/flatten.py, as our published flat files are, and written as
   sheetwalk reads them. number.tif says for every place its number and part of a turn in sheetwalk's count.
Nothing is moved along the normal, and no ink is looked at."""
import argparse, json, os, shutil, sys, time
from pathlib import Path
import numpy as np
import tifffile
from scipy import ndimage as ndi

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("ours"); ap.add_argument("other"); ap.add_argument("config"); ap.add_argument("out")
ap.add_argument("--windings", nargs=2, type=int, default=(41, 49)); ap.add_argument("--src", default="src")
a = ap.parse_args()
sys.path[:0] = [a.src + "/eval", a.src]
import flatten as F
import vesdata
from windings import Windings, turns_at, unit_of

t0 = time.time()
say = lambda *v: print(f"[{time.time() - t0:4.0f} s]", *v, flush=True)
MORE = 0.03  # of a turn, beyond one
about = json.load(open(a.config)); per, um = 2 ** vesdata.ct_level(about), vesdata.voxel_um(about)
low, high = a.windings
axis = np.array(sorted((p["z"], p["y"], p["x"]) for p in json.load(open(a.other + "/umbilicus.json"))["control_points"]), float)


def part(p):
    """sheetwalk's part of a turn, from its half plane outward, in [0, 1)"""
    y, x = (np.interp(p[..., 0], axis[:, 0], axis[:, k]) for k in (1, 2))
    return np.mod(np.arctan2(p[..., 1] - y, p[..., 2] - x) / (2 * np.pi), 1)


def read(folder):
    p = np.stack([tifffile.imread(f"{folder}/{c}.tif") for c in "zyx"], -1).astype(float)
    p[(p <= 0).any(-1)] = np.nan
    return p, round(1 / json.load(open(folder + "/meta.json"))["scale"][0])


def write(folder, p, name):
    """A tifxyz folder as sheetwalk reads it (z y x, -1 where there is nothing). The area in cm2"""
    os.makedirs(folder, exist_ok=True)
    one, other = p[1:, 1:] - p[:-1, :-1], p[1:, :-1] - p[:-1, 1:]
    cm2 = float(np.nansum(np.linalg.norm(np.cross(one, other), axis=-1))) / 2 * (um / 1e4) ** 2
    q = np.where(np.isfinite(p).all(-1, keepdims=True), p, -1).astype(np.float32); found = q[(q > 0).all(-1)]
    for k, c in enumerate("zyx"):
        tifffile.imwrite(f"{folder}/{c}.tif", q[..., k])
    box = [found.min(0)[::-1].tolist(), found.max(0)[::-1].tolist()]
    json.dump(dict(format="tifxyz", type="seg", uuid=name, name=name, scale=[1 / step, 1 / step], bbox=box, area_cm2=cm2, volume_uuid="20250821151825", scale_factor=1.0), open(folder + "/meta.json", "w"), indent=1)
    return cm2


W = Windings(a.ours + "/windings", about)
say(len(W.sheets), "windings of ours; voxel", um, "um, planes of the run", per, "apart")
P, U = [], []
for w in range(low, high + 1):
    p, _ = read(f"{a.other}/windings/w{w:03d}")
    f = part(p); run = np.broadcast_to(np.arange(p.shape[1]) / p.shape[1] * (1 + MORE), f.shape)
    ok = np.isfinite(p[..., 0]); ok[1::4] = ok[2::4] = ok[3::4] = False; ok[:, 1::4] = ok[:, 2::4] = ok[:, 3::4] = False
    P.append(p[ok]); U.append((f + np.round(run - f) + w)[ok])
P, U = np.concatenate(P), np.concatenate(U)
turns, _ = turns_at(W, ((P + 0.5) / per - 0.5).astype(np.float32), 63.36 / unit_of(about))
there = np.isfinite(turns)
way = 1 if np.std(np.mod(turns[there] - U[there] + .5, 1)) < np.std(np.mod(turns[there] + U[there] + .5, 1)) else -1
d = turns - way * U
m = np.angle(np.nanmean(np.exp(2j * np.pi * d))) / (2 * np.pi)
k, count = np.unique(np.round(d[there] - m), return_counts=True)
best = k[count.argmax()]
say(f"a surface of ours within 63 um at {100 * there.mean():.1f} % of its places; whole numbers between the counts:", {int(x): f"{100 * y / there.sum():.0f} %" for x, y in sorted(zip(k, count), key=lambda q: -q[1])[:6]})
sheets = []
for (w, x, more), folder in zip(W.sheets, W.folders):
    t = way * (w + more + W.way(np.nan_to_num(x.astype(float))) - m - best)
    p = (x.astype(float) + 0.5) * per - 0.5
    f = part(np.nan_to_num(p)); t = np.where(np.isfinite(p[..., 0]), np.round(t - f) + f, np.nan)
    if not np.isfinite(t).any() or np.nanpercentile(t, 98) < low or np.nanpercentile(t, 2) > high + 1 + MORE:
        continue
    g, step = read(folder); assert g.shape == p.shape
    s = tifffile.imread(folder + "/support.tif"); sheets.append((float(np.nanmedian(t)), os.path.basename(folder), g, t, s, step))
sheets.sort(key=lambda q: q[0])  # the innermost first
say("our windings", [(q[1], round(q[0], 2)) for q in sheets])
step = sheets[0][5]
# rows of the files: every winding begins at its own plane
first = [float(np.nanmedian(np.nanmedian(q[2][..., 0], 1) / step - np.arange(len(q[2])))) for q in sheets]
out = Path(a.out); shutil.rmtree(out, ignore_errors=True); (out / "windings").mkdir(parents=True)
for name in ("spiral-inputs.json", "umbilicus.json"):
    shutil.copy(f"{a.other}/{name}", out / name)
outermost_first = np.nanmedian(sheets[0][3][:, : sheets[0][3].shape[1] // 8]) > np.nanmedian(sheets[0][3][:, -sheets[0][3].shape[1] // 8 :])
say("columns of our files run", "inward" if outermost_first else "outward")
for i, (middle, name, g, t, s, _) in enumerate(sheets):
    if i + 1 < len(sheets):  # the first 3 % of the next one further out
        _, _, g2, t2, s2, _ = sheets[i + 1]
        by = int(round(first[i + 1] - first[i])); wide = int(np.ceil(MORE * g2.shape[1])) + 1
        take = slice(-wide - 1, -1) if outermost_first else slice(1, wide + 1)
        G, T, S = np.full((len(g), wide, 3), np.nan), np.full((len(g), wide), np.nan), np.zeros((len(g), wide), np.uint8)
        a0, b0 = max(0, by), min(len(g), by + len(g2))
        G[a0:b0], T[a0:b0], S[a0:b0] = g2[a0 - by : b0 - by, take], t2[a0 - by : b0 - by, take], s2[a0 - by : b0 - by, take]
        order = (lambda u, v: np.concatenate([v, u], 1)) if outermost_first else (lambda u, v: np.concatenate([u, v], 1))
        g, t, s = order(g, G), order(t, T), order(s, S)
    grid = np.nan_to_num(g[..., ::-1], nan=-1.0); ok = np.isfinite(g[..., 0]) & (s > 0); sure = ok & (s > 1)
    layers = np.stack([np.nan_to_num(t, nan=-99), s], -1).astype(np.float32)
    flat, tri, real, firm, before, after, under, closed = F.lay_whole(grid, ok, sure, layers, float(step), 10)
    used = np.concatenate([q[np.unique(w[o])] for q, w, o, *_ in ((flat, tri, real), *under)])
    lo = np.floor(used.min(0)).astype(int) - 1; size = np.ceil(used.max(0)).astype(int) + 2 - lo
    v = np.full((size[1], size[0], 5), np.nan, np.float32)
    for q, w, o, x, more in (*under, (flat, tri, real, grid, layers)):
        F.raster(q - lo, w, o, np.concatenate([x.reshape(-1, 3), more.reshape(-1, 2)], 1).astype(np.float32), v)
    good = np.isfinite(v[..., 0]) & ~F.walls(v[..., :3], step) & (v[..., 3] > -50)
    lab, n = ndi.label(good, np.ones((3, 3))); size_ = np.bincount(lab.ravel()); size_[0] = 0
    good &= (size_ > 0.002 * size_.sum())[lab]  # crumbs
    r, c = np.flatnonzero(good.any(1)), np.flatnonzero(good.any(0)); at = slice(r[0], r[-1] + 1), slice(c[0], c[-1] + 1)
    turn = -1 if outermost_first else 1  # sheetwalk's columns run outward
    p = np.where(good[at][..., None], v[at][..., 2::-1], np.nan)[:, ::turn]
    number = low + i  # one after the other; number.tif holds the count
    cm2 = write(f"{out}/windings/w{number:03d}", p, f"PHerc0125_turnlinks_{Path(a.out).name}_{name}")
    tifffile.imwrite(out / "windings" / f"w{number:03d}" / "number.tif", np.where(good[at], v[at][..., 3], np.nan)[:, ::turn].astype(np.float32))
    tifffile.imwrite(out / "windings" / f"w{number:03d}" / "support.tif", np.where(good[at], np.round(np.nan_to_num(v[at][..., 4])), 0)[:, ::turn].astype(np.uint8))
    say(f"w{number:03d}: ours {name}, its count {np.nanpercentile(t, 1):.2f} to {np.nanpercentile(t, 99):.2f}; {p.shape[1]} x {p.shape[0]}, {cm2:.0f} cm2, lengths wrong by {before[0]:.1%} -> {after[0]:.1%} (5 % by more than {after[1]:.1%}), {closed} slits closed")
