#!/usr/bin/env python3
"""The whole roll as one long sheet in the browser: scroll through it, with the place in the rolled-up scroll beside it.
Part of TurnLinks, MIT licence.

usage: roll.py FLAT OUT --ct CT_PICTURES [--ink INK_PICTURES] --page high|low [--px 0.05] [--to 0.1] [--ink-range 70:180]
               [--specks 0.1] [--title TEXT] [--note TEXT] [--outline OUTLINE.json]

FLAT          output of flatten.py --strips
CT_PICTURES   output of unroll_volume.py FLAT CT ... --strips --mean --page P
INK_PICTURES  the same for an ink prediction: --strips --depth=-60:20 --page P; without it the papyrus alone is shown
--page        as it was given to unroll_volume.py
--px, --to    millimetres per pixel of these pictures, and of the page
--ink-range   grey values of the ink pictures that are drawn as no ink and as full ink (for read_ink.py: 105:200)
--specks      spots of ink smaller than this, in mm2, are not drawn: they are noise of the prediction. 0 draws everything
--outline     lines on the sheet that a button shows and hides, from left_out.py; "#1510,lines" at the end of the address opens the page
              1510 mm from the outer end with the lines switched on
OUT/index.html needs the pictures beside it (OUT/*.webp) and nothing else. roll.html is its template.

Papyrus colours are drawn from the CT; they show the fibres, not the real colour. Predicted ink is drawn dark. Where no sheet was detected and
the surface only follows its neighbours (support 1), the picture is pale.
"""

import argparse
import glob
import json
import os
import sys

import cv2
import numpy as np
import tifffile

from flatten import crossing, turn_coordinate
from roll_open import Model

HERE = os.path.dirname(os.path.abspath(__file__))
DARK, LIGHT, INK = ((72, 108, 142), (170, 206, 228), (26, 24, 28))  # of the papyrus and of the ink; blue, green, red
PALE = 0.45  # opacity where no sheet was detected


def small(file, k, keep=None):
    """A grey picture, made smaller by the factor k. keep: a function that changes it before."""
    image = cv2.imread(file, 0)
    if image is None:
        sys.exit("cannot read " + file)
    return cv2.resize(keep(image) if keep else image, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


def strokes(ink, least):
    """The connected spots of a yes-or-no picture that have at least so many pixels."""
    _, label, size, _ = cv2.connectedComponentsWithStats(np.asarray(ink, np.uint8), connectivity=8)
    good = size[:, cv2.CC_STAT_AREA] >= least
    good[0] = False
    return good[label]


def without_specks(ink, level, least):
    """The ink picture without spots over `level` that have fewer than `least` pixels; strokes keep their soft edges."""
    if least <= 0:
        return ink
    return ink * cv2.dilate(strokes(ink > level, least).astype(np.uint8), np.ones((3, 3), np.uint8))


def brightness(ct, mask):
    """The CT values of a sheet from 0 to 1; slow changes of brightness are taken out."""
    ct = ct.astype(np.float32)
    weight = cv2.blur(mask.astype(np.float32), (75, 75))
    slow = cv2.blur(np.where(mask, ct, 0).astype(np.float32), (75, 75)) / np.maximum(weight, 1e-3)
    low, high = np.percentile(ct[mask], [2, 98])
    return np.clip((ct - slow) / max(high - low, 1) * 1.1 + 0.55, 0, 1)


def papyrus(tone, there, ink):
    """Colours for the brightness of a sheet, with the ink drawn dark (both 0 to 1). The last channel is opacity."""
    out = np.array(DARK, np.float32) * (1 - tone[..., None]) + np.array(LIGHT, np.float32) * tone[..., None]
    if ink is not None:
        out = out * (1 - 0.93 * ink[..., None]) + np.array(INK, np.float32) * 0.93 * ink[..., None]
    return np.dstack([out.clip(0, 255).astype(np.uint8), there])


def lines_on_page(lines, shape, cell, mirror, upside_down):
    """Closed lines in steps of the grid (column, row) as one SVG path in pixels of the picture"""
    path = ""
    for line in lines:
        c, r = np.array(line, float).T
        c, r = shape[1] - 1 - c if mirror else c, shape[0] - 1 - r if upside_down else r
        path += "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in zip((c + 0.5) * cell, (r + 0.5) * cell)) + "Z"
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flat")
    ap.add_argument("out")
    ap.add_argument("--ct", required=True)
    ap.add_argument("--ink")
    ap.add_argument("--page", choices=["high", "low"], required=True)
    ap.add_argument("--px", type=float, default=0.05)
    ap.add_argument("--to", type=float, default=0.1)
    ap.add_argument("--ink-range", default="70:180")
    ap.add_argument("--specks", type=float, default=0.1)
    ap.add_argument("--quality", type=int, default=50)
    ap.add_argument("--title")
    ap.add_argument("--note", default="")
    ap.add_argument("--outline", metavar="OUTLINE.json", help="lines to draw on the sheet on demand, from left_out.py")
    a = ap.parse_args()
    folders, weak_strong = [], tuple(map(float, a.ink_range.split(":")))
    for f in glob.glob(a.flat + "/strips/w*"):
        with open(f + "/meta.json") as g:
            meta = json.load(g)
        if meta.get("flattened", {}).get("length_error_after", [0])[0] > 0.1:  # scraps around the core
            print(f"{os.path.basename(f)} is left out: its lengths are still wrong after flattening")
        elif os.path.exists(f"{a.ct}/{os.path.basename(f)}.png"):
            folders.append((max(meta["component_winding_ids"]), f, meta))
    if not folders:
        sys.exit("no strips with pictures in " + a.flat)
    marked = dict(label="", strips={})
    if a.outline:
        with open(a.outline) as f:
            marked = json.load(f)
    folders.sort(key=lambda t: -t[0])
    os.makedirs(a.out, exist_ok=True)
    strips, area, sides, pale, model = [], 0.0, [], False, None
    long = sum(tifffile.imread(f + "/z.tif").shape[1] * m["voxel_size_um"] / 1000 / m["scale"][1] for _, f, m in folders)  # mm
    for _, f, meta in folders:
        name, k = os.path.basename(f), a.px / a.to
        there = small(f"{a.ct}/{name}.mask.png", k)
        ink = small(f"{a.ink}/{name}.png", k, lambda v: without_specks(v, np.mean(weak_strong), a.specks / a.px**2)) if a.ink and os.path.exists(f"{a.ink}/{name}.png") else None
        ink = None if ink is None else np.clip((ink.astype(np.float32) - weak_strong[0]) / (weak_strong[1] - weak_strong[0]), 0, 1)
        tone = brightness(small(f"{a.ct}/{name}.png", k), there > 127)
        picture = papyrus(tone, there, ink)
        grid = np.stack([tifffile.imread(f"{f}/{c}.tif").astype(np.float32) for c in "xyz"], -1)
        guess = tifffile.imread(f + "/support.tif") == 1 if os.path.exists(f + "/support.tif") else np.zeros(grid.shape[:2], bool)
        trust = tifffile.imread(f + "/trust.tif").astype(np.float32) if os.path.exists(f + "/trust.tif") else None
        if meta.get("normal_outward_sign", 1) < 0:  # the same turns and mirrors as in unroll_volume.py --page
            grid, guess, trust = grid[:, ::-1], guess[:, ::-1], None if trust is None else trust[:, ::-1]
        if a.page == "high":
            grid, guess, trust = grid[::-1, ::-1], guess[::-1, ::-1], None if trust is None else trust[::-1, ::-1]
        ok, size = grid[..., 2] > 0, (picture.shape[1], picture.shape[0])
        guess = cv2.GaussianBlur(cv2.resize(guess.astype(np.float32), size, interpolation=cv2.INTER_LINEAR), (0, 0), 0.3 / a.to)
        picture[..., 3] = picture[..., 3] * (1 - (1 - PALE) * guess)
        pale |= bool((guess > 0.5).any())
        cell = meta["voxel_size_um"] / 1000 / meta["scale"][0] / a.to  # pixels per step of the grid
        rows, cols = np.nonzero(ok)
        plane = np.linalg.lstsq(np.stack([rows, np.ones(len(rows))], 1), grid[..., 2][ok], rcond=None)[0]  # z = plane[0] * row + plane[1]
        left, right = np.percentile(cols, [0.2, 99.8]) * cell
        turn, ends = turn_coordinate(grid, ok, meta), {}
        for side, at in (("low", min(meta["component_winding_ids"])), ("high", max(meta["component_winding_ids"]) + 1)):
            ends[side] = crossing(turn, grid[..., 2], ok, at)[:, [0, 2]] * [1, cell]  # scan plane, column of the picture
        core = np.array(sorted(meta["numbering"]["core_end"]), float)
        model = model or Model(meta["voxel_size_um"] / 1000, a.to, long)
        model.add(grid, turn, cell, tone, ink, there > 127, guess)
        path = []
        for c in range(int(cols.min()), int(cols.max()) + 1, max(1, int(1.6 / a.to / cell))):  # a point every 1.6 mm
            r = np.flatnonzero(ok[:, c])
            if len(r):
                x, y, z = grid[r[np.abs(r - len(ok) / 2).argmin()], c]
                dx, dy = x - np.interp(z, core[:, 0], core[:, 1]), y - np.interp(z, core[:, 0], core[:, 2])
                path.append([float(c * cell), dx * meta["voxel_size_um"] / 1000, dy * meta["voxel_size_um"] / 1000])
                if trust is not None:
                    path[-1].append(float(trust[r, c].mean()))
        path = np.array(path)
        known, columns = np.where(ok, turn, np.nan), np.unique(cols)
        some = len(columns) // 4 + 1  # is the outer end of the strip on the left? Its turn numbers tell
        sides.append((len(columns), bool(np.nanmedian(known[:, columns[:some]]) > np.nanmedian(known[:, columns[-some:]]))))
        area += sum(meta["area_cm2_by_support"].values())
        if max(picture.shape) > 16383:  # the largest WebP picture
            sys.exit(f"{name} is {picture.shape[1]} x {picture.shape[0]} pixels, too large for a WebP file: use a larger --to")
        cv2.imwrite(f"{a.out}/{name}.webp", picture, [cv2.IMWRITE_WEBP_QUALITY, a.quality])
        strips.append(dict(name=name, w=picture.shape[1], h=picture.shape[0], left=left, right=right, turns=meta["component_winding_ids"],
                           z=plane.tolist(), cell=cell, path=np.round(path, 1).tolist(), ends=ends))
        if marked["strips"].get(name):
            mirror = (meta.get("normal_outward_sign", 1) < 0) != (a.page == "high")
            strips[-1]["outline"] = lines_on_page(marked["strips"][name], ok.shape, cell, mirror, a.page == "high")
        print(f"{name}: {picture.shape[1]} x {picture.shape[0]}, {os.path.getsize(f'{a.out}/{name}.webp') / 1e6:.1f} MB", flush=True)
    places = list(strips)  # in the order of the model
    turned = max(sides)[1]  # as the widest strip says: a scrap can say anything
    if not turned:  # the outer end is on the right of every strip
        strips.reverse()
    middle = np.mean([s["z"][0] * s["h"] / s["cell"] / 2 + s["z"][1] for s in strips])
    x, before, joined = 0.0, None, 0
    for s in strips:  # side by side, with the same height of the scroll on the same line
        s["x"] = x - s["left"]
        if before is not None:  # joined where both cross the cut, if they share enough planes
            one, two = (before["ends"]["low"], s["ends"]["high"]) if turned else (before["ends"]["high"], s["ends"]["low"])
            low, high = (max(one[0, 0], two[0, 0]), min(one[-1, 0], two[-1, 0])) if len(one) > 20 and len(two) > 20 else (0, 0)
            next_to = max(before["turns"]) + 1 == min(s["turns"]) or min(before["turns"]) == max(s["turns"]) + 1
            if next_to and high - low > 5 / a.to / s["cell"] * abs(s["z"][0]):  # 5 mm
                planes = np.linspace(low, high, 200)
                s["x"] = before["x"] + np.median(np.interp(planes, *one.T) - np.interp(planes, *two.T))
                joined += 1
        x, before = s["x"] + s["right"] + 0.5 / a.to, s
        s["y"] = -(middle - s["z"][1]) / s["z"][0] * s["cell"]
    print(f"{joined} of {len(strips) - 1} pairs of strips joined at the cut", flush=True)
    top = min(s["y"] for s in strips)
    height = max(s["y"] + s["h"] for s in strips) - top
    over = np.zeros((40, 2400, 3), np.uint8) + np.array([213, 219, 222], np.uint8)
    for s in strips:
        s["x"], s["y"] = round(s["x"], 1), round(s["y"] - top, 1)
        image = cv2.imread(f"{a.out}/{s['name']}.webp", cv2.IMREAD_UNCHANGED).astype(np.float32)
        image[..., :3] *= image[..., 3:] / 255
        kx, ky = over.shape[1] / x, over.shape[0] / height
        x0, y0, w, h = int(max(s["x"], 0) * kx), int(s["y"] * ky), max(1, int(s["w"] * kx)), max(1, int(s["h"] * ky))
        image = cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA)[: over.shape[0] - y0, : over.shape[1] - x0]
        part = over[y0 : y0 + image.shape[0], x0 : x0 + image.shape[1]]
        part[:] = (part * (1 - image[..., 3:] / 255) + image[..., :3]).clip(0, 255).astype(np.uint8)
        for key in ("left", "right", "z", "cell", "ends"):
            del s[key]
    cv2.imwrite(a.out + "/overview.webp", over, [cv2.IMWRITE_WEBP_QUALITY, 80])
    turns = sorted({t for s in strips for t in s["turns"]}, reverse=True)
    title = a.title or f"{folders[0][2]['scroll']}, unrolled"
    model.write(a.out + "/open.html", places, core, turned, title, a.note, "index.html")
    data = dict(title=title, note=a.note, strips=strips, W=round(x), H=round(height), mm=a.to,
                turns=turns, area=round(area), outer=bool(turned), ink=bool(a.ink), pale=pale, outline=marked["label"])
    with open(os.path.join(HERE, "roll.html")) as f:
        page = f.read().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    with open(a.out + "/index.html", "w") as f:
        f.write(page)
    print(f"{a.out}/index.html: {len(turns)} turns, {x * a.to / 1000:.1f} m, {area:.0f} cm2")


if __name__ == "__main__":
    main()
