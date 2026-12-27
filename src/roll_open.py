"""The scroll in three dimensions, to be rolled open with a slider: one page for the browser that works without a network.
Part of TurnLinks, MIT licence.  roll.py writes it beside the long page, as open.html; roll_open.html is its template.

What is drawn is the surface itself: every point of the flat sheet knows its place in the scan. The part that is not
open yet keeps the shape it has in the scan and rolls along the table, so that the sheet leaves it where it touches."""

import base64
import json
import os
import warnings
import zlib

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STEP, MANY = (0.15, 1.5), 7000  # distance of the points along the sheet, mm, so that there are about so many; across it is twice that
PX, TILE, EDGE = 0.2, 2048, 8  # millimetres per pixel of the pictures; width of one picture, and its overlap on either side


def one_more(p):
    """The points with one more beside every edge, straight on, so that the picture and not the grid ends the sheet."""
    total, votes = np.zeros(p.shape), np.zeros(p.shape[:2])
    for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1)):
        on = 2 * np.roll(p, way, axis) - np.roll(p, 2 * way, axis)
        lines = [slice(None)] * 2
        lines[axis] = slice(0, 2) if way > 0 else slice(-2, None)
        on[tuple(lines)] = np.nan
        ok = np.isfinite(on[..., 2])
        total[ok] += on[ok]
        votes[ok] += 1
    return np.where((np.isnan(p[..., 2]) & (votes > 0))[..., None], total / np.maximum(votes, 1)[..., None], p).astype(np.float32)


class Model:
    """Collects the strips of the long page, smaller."""

    def __init__(self, voxel_mm, mm, length):
        """Size of a voxel of the scan, size of a pixel of the page, about how long the sheet is; all in mm"""
        self.voxel, self.mm, self.parts = voxel_mm, mm, []
        along = min(max(length / MANY, STEP[0]), STEP[1])
        self.step = along, 2 * along

    def add(self, grid, turn, cell, tone, ink, there, guess):
        """grid: x, y, z of the flat strip, turned as on the page; turn: its turn numbers with their fractions; cell: the
        step of both in pixels of the page (mm wide each). tone, ink, there, guess: pictures of the strip: papyrus 0..1,
        ink 0..1 or None, is there a surface, is it only a guess."""
        step = [max(1, round(s / (cell * self.mm))) for s in self.step]
        points = grid[step[1] // 2 :: step[1], step[0] // 2 :: step[0]].astype(np.float32) * self.voxel
        points[grid[step[1] // 2 :: step[1], step[0] // 2 :: step[0], 2] <= 0] = np.nan
        edge = np.full((points.shape[0] + 2, points.shape[1] + 2, 3), np.nan, np.float32)
        edge[1:-1, 1:-1] = points
        points = one_more(one_more(edge))
        k, small = self.mm / PX, []
        weight = cv2.resize(there.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        for picture in (tone * (1 - 0.6 * guess) + 0.95 * 0.6 * guess, (tone * 0 if ink is None else ink) * (1 - 0.5 * guess)):
            small.append(cv2.resize((picture * there).astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) / weight.clip(1e-3))
        paper = np.where(weight > 0.5, 40 + 215 * small[0].clip(0, 1), 0)  # 0: no papyrus
        n = len(turn)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # columns without a point
            number = np.nanmedian(np.where(grid[..., 2] > 0, turn, np.nan)[n // 2 - n // 8 : n // 2 + n // 8 + 1, step[0] // 2 :: step[0]], axis=0)
        self.parts.append(dict(points=points, number=np.pad(number, 1, mode="edge"), first=[(step[0] // 2 - step[0]) * cell, (step[1] // 2 - step[1]) * cell], step=[s * cell for s in step],
                               paper=paper.astype(np.uint8), ink=(255 * small[1].clip(0, 1) * (weight > 0.5)).astype(np.uint8)))

    def write(self, file, strips, core, outer_first, title, note, link):
        """strips: x, y (pixels of the page) and turns of every strip, in the order of add; core: z x y rows in voxels."""
        for p, s in zip(self.parts, strips):
            p.update(at=(s["x"], s["y"]), turns=s["turns"])
        parts = sorted(self.parts, key=lambda p: p["at"][0])
        everything = np.concatenate([p["points"].reshape(-1, 3) for p in parts])
        middle = np.nanmean(np.nanpercentile(everything, [0.1, 99.9], axis=0), axis=0)
        reach = float(np.nanmax(np.abs(np.nan_to_num(everything - middle))))
        unit = max(reach, 1) / 32000
        width = max(p["at"][0] * self.mm + p["paper"].shape[1] * PX for p in parts)
        height = max(p["at"][1] * self.mm + p["paper"].shape[0] * PX for p in parts)
        columns, rows = int(np.ceil(width / PX)) + 1, int(np.ceil(height / PX)) + 1
        sheet = np.zeros((2, rows, columns + 2 * EDGE), np.uint8)
        packed, meshes = [], []
        for p in parts:
            x, y = (round(v * self.mm / PX) for v in p["at"])
            for whole, one in zip(sheet, (p["paper"], p["ink"])):
                x0, y0 = max(x, 0), max(y, 0)
                one = one[y0 - y : y0 - y + rows - y0, x0 - x : x0 - x + columns - x0]
                part = whole[y0 : y0 + one.shape[0], EDGE + x0 : EDGE + x0 + one.shape[1]]
                np.maximum(part, one, out=part)
            q = p["points"] - middle
            lost = np.isnan(q[..., 2])
            q = np.where(lost[..., None], -32768, np.rint(np.nan_to_num(q) / unit)).astype(np.int16)
            number = np.where(np.isfinite(p["number"]), np.floor(p["number"]), 9999).astype(int)
            number = [[int(c), int(number[c])] for c in range(len(number)) if number[c] != 9999 and (c == 0 or number[c] != number[c - 1])]
            meshes.append(dict(number=number, rows=q.shape[0], cols=q.shape[1], u=round((p["at"][0] + p["first"][0]) * self.mm, 3), v=round((p["at"][1] + p["first"][1]) * self.mm, 3),
                               du=round(p["step"][0] * self.mm, 5), dv=round(p["step"][1] * self.mm, 5), turns=p["turns"]))
            for c in range(3):
                d = np.diff(q[..., c].astype(np.int32), axis=1, prepend=0).astype(np.uint16)
                packed += [(d & 255).astype(np.uint8).tobytes(), (d >> 8).astype(np.uint8).tobytes()]
        pictures = []
        for whole in sheet[: 2 if sheet[1].any() else 1]:
            pictures.append([])
            for x in range(0, columns, TILE - 2 * EDGE):
                one = np.zeros((rows, TILE), np.uint8)
                part = whole[:, x : x + TILE]
                one[:, : part.shape[1]] = part
                ok, data = cv2.imencode(".webp", one, [cv2.IMWRITE_WEBP_QUALITY, 55])
                pictures[-1].append(base64.b64encode(data.tobytes()).decode())
        way = self.way(parts, core, middle, width, outer_first)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # rows without a point
            high = np.concatenate([np.stack([(p["at"][1] + p["first"][1] + np.arange(len(p["points"])) * p["step"][1]) * self.mm,
                                             np.nanmedian(p["points"][..., 2], axis=1) - middle[2]], 1) for p in parts])  # height on the page, in the scan
        high = high[np.isfinite(high[:, 1])]
        sign = float(np.sign(np.cov(high.T)[0, 1]))
        down = [sign, round(float(np.median(high[:, 0] - sign * high[:, 1])), 3)]
        data = dict(title=title, note=note, link=link, unit=unit, voxel=self.voxel, middle=[round(float(v), 3) for v in middle], reach=round(reach, 1),
                    width=round(width, 1), height=round(height, 1), px=PX, tile=TILE, edge=EDGE, rows=rows, strips=meshes, way=way, down=down, normal=self.inward(parts, core), outer=bool(outer_first))
        with open(os.path.join(HERE, "roll_open.html")) as f:
            page = f.read()
        page = page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
        page = page.replace("/*POINTS*/", base64.b64encode(zlib.compress(b"".join(packed), 9)).decode()).replace("/*PICTURES*/null", json.dumps(pictures))
        with open(file, "w") as f:
            f.write(page)
        points = sum(int(m["rows"] * m["cols"]) for m in meshes)
        print(f"{file}: {points / 1e3:.0f} thousand points, {len(pictures[0])} pictures, {os.path.getsize(file) / 1e6:.1f} MB", flush=True)

    def inward(self, parts, core):
        """Sign of the cross product (along the page, down the page) that points to the core."""
        votes = 0.0
        for p in parts:
            a, b, q = p["points"][1:-1, 2:] - p["points"][1:-1, :-2], p["points"][2:, 1:-1] - p["points"][:-2, 1:-1], p["points"][1:-1, 1:-1]
            normal = np.cross(a, b)
            to = np.stack([np.interp(q[..., 2] / self.voxel, core[:, 0], core[:, k]) * self.voxel for k in (1, 2)], -1) - q[..., :2]
            votes += np.nansum(np.sign((normal[..., :2] * to).sum(-1)))
        return 1 if votes > 0 else -1

    def way(self, parts, core, middle, width, outer_first):
        """How the rest of the roll lies on the table when the sheet is open up to a place: for every `step` mm the point of the
        roll that touches (x, y), the direction of the sheet there (degrees), how far the roll must be lifted, its width, and
        where its middle lies."""
        place, where = [], []
        for p in parts:
            n = len(p["points"])
            band = p["points"][max(0, n // 2 - 3) : n // 2 + 4, :, :2] - middle[:2]
            with np.errstate(all="ignore"):
                line = np.array([np.nanmedian(band[:, c], axis=0) if np.isfinite(band[:, c]).any() else [np.nan, np.nan] for c in range(band.shape[1])])
            u = (p["at"][0] + p["first"][0] + np.arange(len(line)) * p["step"][0]) * self.mm
            ok = np.isfinite(line[:, 0])
            place.append(u[ok]), where.append(line[ok])
        place, where = np.concatenate(place), np.concatenate(where)
        if not outer_first:  # opened from the outer end, which is on the right
            place = width - place
        order, step = np.argsort(place), max(0.1, width / MANY)
        s = np.arange(0, width + step, step)
        curve = np.stack([np.interp(s, place[order], where[order, k]) for k in (0, 1)], 1)
        end = np.stack([np.interp(middle[2] / self.voxel, core[:, 0], core[:, k]) * self.voxel - middle[k - 1] for k in (1, 2)])

        def smooth(v, sigma):
            return cv2.GaussianBlur(np.asarray(v, np.float64).reshape(len(v), -1), (1, 0), 0, sigmaY=max(sigma, 0.3), borderType=cv2.BORDER_REPLICATE)[:, :]

        size = 2 * smooth(np.hypot(*(curve - end).T), 120 / step)[:, 0]
        size = np.maximum(size, 2 * smooth(np.hypot(*(curve - end).T), 3 / step)[:, 0])

        def even(v, share):
            """Smooth over a share of the width of the roll"""
            sigma = np.log2(np.maximum(share * size / step, 0.3))
            steps = np.arange(np.floor(sigma.min()), np.ceil(sigma.max()) + 1)
            layers, i = np.stack([smooth(v, 2.0**k) for k in steps]), np.clip(sigma - steps[0], 0, len(steps) - 1)
            low, n = np.minimum(i.astype(int), max(len(steps) - 2, 0)), np.arange(len(s))
            t = (i - low)[:, None]
            return (1 - t) * layers[low, n] + t * layers[np.minimum(low + 1, len(steps) - 1), n]

        curve = even(curve, 0.02)
        along = np.gradient(curve, axis=0)
        angle = even(np.unwrap(np.arctan2(along[:, 1], along[:, 0])), 0.1)[:, 0]
        inside = end - curve
        side = np.sign(np.median(np.cos(angle) * inside[:, 1] - np.sin(angle) * inside[:, 0]))
        lift, mid = np.zeros(len(s)), np.zeros(len(s))
        for i in range(len(s)):
            rest = curve[i : i + max(3, int(3.5 * size[i] / step))] - curve[i]  # about one turn
            out = np.cos(angle[i]) * rest[:, 0] + np.sin(angle[i]) * rest[:, 1]
            mid[i] = (out.min() + out.max()) / 2
            up = side * (np.cos(angle[i]) * rest[:, 1] - np.sin(angle[i]) * rest[:, 0])
            lift[i] = max(0.0, -up.min())
        lift, mid = even(lift, 0.06)[:, 0], even(mid, 0.06)[:, 0]
        return dict(step=round(step, 4), side=float(side), x=np.round(curve[:, 0], 2).tolist(), y=np.round(curve[:, 1], 2).tolist(), angle=np.round(np.degrees(angle), 1).tolist(),
                    lift=np.round(lift, 2).tolist(), size=np.round(size, 1).tolist(), mid=np.round(mid, 1).tolist())
