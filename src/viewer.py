#!/usr/bin/env python3
"""One HTML page to look around in an unrolled scroll: cross-section above, the whole sheet below. Pointing at one shows
the place on the other.  Part of TurnLinks, MIT licence.

usage: viewer.py SURFACES OUT.html [--pictures FOLDER] [--ct ZARR --ct-level N] [--px 0.25] [--levels 40] [--step 1.2]
                 [--title TEXT] [--note TEXT]

SURFACES   the surfaces of a run (its windings/ folder)
--pictures what the sheet shows: pictures that unroll_volume.py made of the same surfaces, for example of the CT with --mean.
           Without them: grey where a sheet was detected, dark grey where the surface follows its neighbours only
--ct       Zarr group of the CT, drawn behind the cross-sections; --ct-level = its pyramid level
--px       millimetres per pixel of the sheet
--levels   number of cross-sections, spread evenly over the height
--step     millimetres between the points of a line in the cross-section
--note     a sentence under the title: where the data come from, and their licence
The page has no outside parts and works offline. viewer.html is its template.
"""

import argparse
import base64
import glob
import html
import json
import os
import sys

import cv2
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata  # noqa: E402

TILE = 1600  # pixels per picture of the sheet


def base64_text(data):
    return base64.b64encode(data).decode()


def jpeg(image, quality):
    return base64_text(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes())


def ct_planes(group, level, planes, lo, hi):
    """The CT behind every cross-section, cut to the box lo..hi (x, y in level-0 voxels), as JPEG texts."""
    import vesdata as V

    array, q, out = V.level(group, level, threads=12), 2.0**level, []
    y, x = slice(int(lo[1] / q), int(hi[1] / q) + 1), slice(int(lo[0] / q), int(hi[0] / q) + 1)
    for z in planes:
        plane = array[int(z / q) : int(z / q) + 1, y, x][0].astype(np.float32)
        papyrus = plane[plane > 0]
        dark, bright = np.percentile(papyrus, [3, 99.5]) if len(papyrus) else (0, 1)
        grey = np.clip((plane - dark) / max(bright - dark, 1) * 200, 0, 220).astype(np.uint8)
        k = min(1, 1100 / grey.shape[1])
        out.append(jpeg(cv2.resize(grey, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), 60))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surfaces")
    ap.add_argument("out")
    ap.add_argument("--pictures")
    ap.add_argument("--ct")
    ap.add_argument("--ct-level", type=int, default=3)
    ap.add_argument("--px", type=float, default=0.25)
    ap.add_argument("--levels", type=int, default=40)
    ap.add_argument("--step", type=float, default=1.2)
    ap.add_argument("--title")
    ap.add_argument("--note", default="")
    ap.add_argument("--quality", type=int, default=62, help="JPEG quality of the sheet")
    a = ap.parse_args()
    turns = []
    for folder in glob.glob(a.surfaces + "/windings/w*"):
        turns.append((vesdata.about(folder), folder))
    if not turns:
        sys.exit("no surfaces in " + a.surfaces)
    turns.sort(key=lambda t: t[0]["winding"])
    metas = [m for m, _ in turns]
    um = metas[0]["voxel_size_um"]
    cell = um / 1000 / metas[0]["scale"][0]  # mm per column of a grid
    every = max(1, int(round(a.step / cell)))  # columns between two points of a line
    lo, hi = np.min([m["bbox"][0] for m in metas], 0), np.max([m["bbox"][1] for m in metas], 0)  # x, y, z
    one = np.array([(lo[2] + hi[2]) / 2])
    planes = np.linspace(lo[2], hi[2], a.levels + 2)[1:-1] if a.levels > 1 else one
    height = int(round((hi[2] - lo[2]) * um / 1000 / a.px)) + 1  # of the sheet, pixels
    fine = 60000 / max(hi[0] - lo[0], hi[1] - lo[1])  # positions are stored as uint16: 0 = none, else 1 + fine * place

    table, lines, strips, left, area = [], [[] for _ in planes], [], 0, 0.0
    for meta, folder in turns:
        # the files begin at the outer end of a turn; here the core is on the left, so every turn begins at its inner end
        grid = np.stack([tifffile.imread(f"{folder}/{c}.tif") for c in "xyz"], -1).astype(np.float32)[:, ::-1]
        support = tifffile.imread(folder + "/support.tif")[:, ::-1]
        ok = support > 0
        if not ok.any():
            continue
        rows = np.flatnonzero(ok.any(1))
        z_of = np.array([np.median(grid[r, ok[r], 2]) for r in rows])
        columns = np.arange(0, grid.shape[1], every)
        width = int(round(grid.shape[1] * cell / a.px))
        area += meta["area_cm2"]
        for line, z in zip(lines, planes):
            r, near = rows[np.abs(z_of - z).argmin()], np.abs(z_of - z).min() < 40
            there = ok[r, columns] & near
            points = np.zeros((len(columns), 2), np.uint16)
            points[there] = np.rint((grid[r, columns][there][:, :2] - lo[:2]) * fine + 1)
            line.append(points)

        fibres = cv2.imread(f"{a.pictures}/{os.path.basename(folder)}.png", 0) if a.pictures else None
        if fibres is None:
            fibres = np.where(ok, 170, 0).astype(np.uint8)
        else:
            fibres = fibres[:, ::-1]
            dark, bright = np.percentile(fibres[fibres > 0], [2, 99.7]) if fibres.any() else (0, 1)
            fibres = np.where(fibres > 0, np.clip((fibres - dark) / max(bright - dark, 1) * 215 + 25, 1, 255), 0).astype(np.uint8)
        step = (z_of[-1] - z_of[0]) / max(1, rows[-1] - rows[0])  # level-0 voxels per row
        top = int(round((z_of[0] - rows[0] * step - lo[2]) * um / 1000 / a.px))
        size = width, max(1, int(round(len(grid) * step * um / 1000 / a.px)))
        fibres = cv2.resize(fibres, size, interpolation=cv2.INTER_AREA)
        clear = cv2.resize(np.where(support > 1, 1.0, 0.5 * ok).astype(np.float32), size, interpolation=cv2.INTER_AREA)
        fibres = (fibres * clear).astype(np.uint8)  # dark where no sheet was detected
        first = max(0, top)
        fibres = fibres[max(0, -top) :][: height - first]
        strip = np.zeros((height, width), np.uint8)
        strip[first : first + len(fibres)] = fibres
        strips.append(strip)
        table.append(dict(w=meta["winding"], x=left, n=len(columns), W=width))
        left += width

    sheet = np.hstack(strips)
    tiles = [jpeg(sheet[:, i : i + TILE], a.quality) for i in range(0, sheet.shape[1], TILE)]
    cuts = ct_planes(a.ct, a.ct_level, planes, lo, hi) if a.ct else []
    points = base64_text(np.concatenate([np.concatenate(line) for line in lines]).astype("<u2").tobytes())
    data = dict(
        scroll=metas[0]["scroll"],
        turns=table,
        z=[round(float((z - lo[2]) * um / 10000), 2) for z in planes],  # cm
        zy=[round(float((z - lo[2]) * um / 1000 / a.px), 1) for z in planes],  # pixels
        H=height,
        W=left,
        px=a.px,
        step=a.step,
        box=[float(hi[0] - lo[0]), float(hi[1] - lo[1])],
        F=fine,
        um=um,
        area=round(area),
        points=sum(t["n"] for t in table),
        k=every * cell,  # mm between two points of a line
        tile=TILE,
    )
    script = f'const D={json.dumps(data)},P64="{points}",TILES={json.dumps(tiles)},CUTS={json.dumps(cuts)};'
    with open(HERE + "/viewer.html") as f:
        page = f.read().replace("/*DATA*/", script)
    page = page.replace("{{TITLE}}", html.escape(a.title or f"{metas[0]['scroll']} unrolled")).replace("{{NOTE}}", html.escape(a.note))
    with open(a.out, "w") as f:
        f.write(page)
    print(
        f"{a.out}: {len(table)} turns, {left * a.px / 1000:.2f} m, {area:.0f} cm2, {len(planes)} cross-sections", end=""
    )
    print(f", {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
