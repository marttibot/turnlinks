#!/usr/bin/env python3
"""The sheet around one place as a surface for VC3D, as the numbers are now.  Used by tl_live.py.  Part of TurnLinks, MIT licence.

usage: tl_segment.py RUN Z Y X FOLDER [--um 9.6] [--wide 60] [--high 12]

The closed windings (tl_surfaces.py) hang on a field through the whole scroll, and that takes its time. After a mark one wants
to go on with the sheet that has just been put right. So this program takes only the pieces of that sheet, as tl_strip.py lays
them flat, and makes a surface of them within seconds:

1. How far from the core does the sheet lie, at every height and angle? The middles of its pieces say it, and in a hole the
   sheets on either side. This is a rough sheet without holes.
2. At every vertex the pieces around say how far off they lie, each by its own plane. Pieces that do not fit to the others
   lose their weight.
3. Every vertex moves onto the surface points of its sheet, as the closed windings do.

RUN is a finished numbering; its solved state is not needed. Z Y X is a place on the sheet, in voxels of the run or of --um.
FOLDER gets x.tif y.tif z.tif (voxels of the full scan), support.tif (2 = a detected sheet with this number, 1 = a hole that
the surface goes over, at most 2 mm from the sheet, 0 = nothing) and meta.json. In tight folds, where a sheet turns back on
itself, the closed windings are better.
"""

import argparse
import json
import os
import sys
import time

import numba
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tifxyz
import tl_strip
import tl_surfaces

STEP = 10  # voxels between two vertices, as for the closed windings
NEAR, WIDTH = 24.0, 9.0  # voxels: pieces up to this far away have a say, with this width of a Gaussian
START, FIT = 8.0, 1.5  # voxels: how far the sheet may lie from the rough one, and its pieces from each other
BRIDGE = 2.0  # mm from the sheet, further into a hole there is no surface
REACH = 3.0  # voxels: surface points up to this far away pull a vertex
ROUGHLY, CLOSELY, AROUND = 1000, 20, 25.0  # so much more say have the pieces on the sheet around a place through which the surface has to go, within about AROUND voxels: for the rough sheet, and for the last voxels
NEARBY = 6.0  # mm to either side are enough to see where the surface would run without them
FINER = (3, 2, 12), (1, 1, 8), (0, 1, 6), (0, 0, 4)  # layers of windows, parts of 10 voxels, voxels: how closely the rough sheet follows its pieces
SAY = {0: 1.0, -1: 0.1, 1: 0.1, -2: 0.03, 2: 0.03}  # how much the pieces of a sheet and of those beside it say about where it lies
KINDS = {1: "field_only", 2: "detected"}


@numba.njit(fastmath=True, nogil=True, cache=True)
def heights(row, col, place, normal, more, order, first, cells, base, side, z, step, start):
    """How far the pieces around lie from every vertex, along `side`: where most of them agree, and how much there is to it.
    row, col: of the pieces, in voxels from the first vertex. more: more_say() for them. order, first: pieces by cells of NEAR
    voxels. start: how far off a piece may lie, in voxels. Answers the way to go, how much there is, and how much more say it has"""
    rows, columns = base.shape[:2]
    out, much, say = np.zeros((rows, columns), np.float32), np.zeros((rows, columns), np.float32), np.ones((rows, columns), np.float32)
    h, w, m = np.empty(4096), np.empty(4096), np.empty(4096)
    for r in range(rows):
        for c in range(columns):
            n, v, u = 0, r * step, c * step
            a, b = int(v // NEAR), int(u // NEAR)
            for i in range(max(a - 1, 0), min(a + 2, cells[0])):
                for j in range(max(b - 1, 0), min(b + 2, cells[1])):
                    for e in range(first[i * cells[1] + j], first[i * cells[1] + j + 1]):
                        k = order[e]
                        far = (row[k] - v) ** 2 + (col[k] - u) ** 2
                        up = side[r, c, 0] * normal[k, 1] + side[r, c, 1] * normal[k, 2]
                        if far > NEAR**2 or up < 0.3 or n == len(h):
                            continue
                        off = (place[k, 0] - z[r]) * normal[k, 0] + (place[k, 1] - base[r, c, 0]) * normal[k, 1] + (place[k, 2] - base[r, c, 1]) * normal[k, 2]
                        h[n], w[n], m[n], n = off / up, np.exp(-far / (2 * WIDTH**2)), more[k], n + 1
            best = 0.0  # where do most of them lie together? Nearer to the rough sheet counts more
            for i in range(n):
                total = some = whole = 0.0
                for k in range(n):
                    q = w[k] * np.exp(-(((h[k] - h[i]) / FIT) ** 2))
                    total, some, whole = total + q * m[k] * h[k], some + q * m[k], whole + q
                if some * np.exp(-((h[i] / start) ** 2)) > best:
                    best, out[r, c], much[r, c], say[r, c] = some * np.exp(-((h[i] / start) ** 2)), total / some, whole, some / whole
    return out, much, say


def smooth(v, times=2):
    """Over the neighbours in height (3 layers) and along the sheet"""
    for _ in range(times):
        v = tl_strip.box(tl_strip.box(v, 0, 3), 1, 1)
    return v


def more_say(table, through, hold):
    """How much say every piece has in where the sheet lies: more for those on the sheet around the pieces through which the surface
    has to go. As in web/surface.js"""
    out = np.ones(len(table["place"]))
    for k in through:
        off = table["place"] - table["place"][k]
        some = np.flatnonzero((np.abs(off) <= 3 * AROUND).all(1))
        up = np.abs(off[some] @ table["normal"][k])
        far = np.sqrt(np.maximum((off[some] ** 2).sum(1) - up**2, 0))
        out[some] = np.maximum(out[some], np.where(up < 3 + far / 8, 1 + hold * np.exp(-((far / AROUND) ** 2)), 1))
    return out


def lay_base(live, table, q, more):
    """A rough sheet that also goes over holes: for every layer of windows and every part of a turn its distance from the core.
    The pieces of the sheet itself decide where there are any, else those of the sheets on either side: this sheet lies between
    them. Where a number lies on two sheets, it goes with the one that somebody has clicked. more: more_say(). Answers what
    `Strips.way` answers: layers, parts of a turn, the way along the sheet, positions (y, x)"""
    off, here, wide = q["off"], q["here"], q["wide"]
    mine = np.flatnonzero(here & (np.abs(off) < wide))
    layers = np.arange(table["layer"][mine].min(), table["layer"][mine].max() + 1)
    from_core = np.hypot(*(table["place"][:, k] - np.interp(table["place"][:, 0], live.core[:, 0], live.core[:, j]) for k, j in ((1, 2), (2, 1))))
    count = max(8, int(2 * wide * 2 * np.pi * np.median(from_core[mine]) / 10))
    bins = np.linspace(-wide, wide, count + 1)
    parts = []
    for t, weight in SAY.items():
        some = np.flatnonzero(here & (np.abs(off - t) < wide) & (table["layer"] >= layers[0]) & (table["layer"] <= layers[-1]))
        key = (table["layer"][some] - layers[0]) * count + np.clip(np.digitize(off[some] - t, bins) - 1, 0, count - 1)
        parts.append((key, np.full(len(some), t), weight * (np.ones(len(some)) if t else more[some]), from_core[some]))
    key, t, weight, far = (np.concatenate(v) for v in zip(*parts))
    r = gap = None
    for _ in range(3):  # after the first time without those that lie on another sheet
        w = weight if r is None else weight / (1 + ((far - r.ravel()[key] - t * gap.ravel()[key]) / 4) ** 4)
        s0, s1, s2, r0, r1 = (smooth(np.bincount(key, v, len(layers) * count).reshape(len(layers), count)) for v in (w, w * t, w * t * t, w * far, w * t * far))
        s2, r1 = s2 + 0.05, r1 + 0.05 * tl_surfaces.PITCH  # where nothing else is known, sheets lie PITCH voxels apart
        gap = np.clip((s0 * r1 - s1 * r0) / np.maximum(s0 * s2 - s1 * s1, 1e-9), 1.5, 40)
        r, sure = (r0 - gap * s1) / np.maximum(s0, 1e-9), s0 > 1e-3
        for wide_ in (2, 4, 8, 16, 32, 64, 1000):  # what is still open, from ever further around
            if sure.all():
                break
            near = [(min(wide_, len(layers)), 0), (min(5 * wide_, count), 1)]
            a, b = r * sure, sure.astype(float)
            for far_, axis in near:
                a, b = tl_strip.box(a, axis, far_), tl_strip.box(b, axis, far_)
            new = ~sure & (b > 0)
            r[new], gap[new] = (a / np.maximum(b, 1e-9))[new], tl_surfaces.PITCH
            sure = sure | new
    for tall, long, reach in FINER:  # and closer to the single pieces, where there are enough of them
        off = far - r.ravel()[key] - t * gap.ravel()[key]
        w = weight / (1 + (off / reach) ** 4)
        more, much = (np.bincount(key, v, len(layers) * count).reshape(len(layers), count) for v in (w * off, w))
        for axis, n in ((0, tall), (1, long), (0, tall), (1, long)):
            more, much = tl_strip.box(more, axis, n), tl_strip.box(much, axis, n)
        r += more / (much + 0.1)
    centre, height = (bins[:-1] + bins[1:]) / 2, (layers + 0.5) * tl_surfaces.LAYER
    angle = 2 * np.pi * (live.cut + live.sense * (q["turns"] + centre))
    axis = [np.interp(height, live.core[:, 0], live.core[:, j])[:, None] for j in (2, 1)]
    place = lambda r: np.stack([a + r * way for a, way in zip(axis, (np.sin(angle), np.cos(angle)))], -1)  # y x
    steps = np.hypot(*np.moveaxis(np.diff(place(ndi.gaussian_filter(r, 1, mode="nearest")), axis=1), -1, 0))
    steps = ndi.gaussian_filter1d(steps, 3, axis=0, mode="nearest")  # the way along the sheet must not differ much from layer to layer
    length = np.cumsum(np.concatenate([np.zeros((len(layers), 1)), steps], 1), 1)
    length -= np.array([np.interp(0, centre, v) for v in length])[:, None]
    return layers, centre, length, place(r)


def rough(way, z, s):
    """The smoothed middles of the pieces as a sheet: positions (y, x) at the heights z and the ways s along the sheet"""
    layers, _, length, middle = way
    at = np.clip((z + 0.5) / tl_surfaces.LAYER - 0.5 - layers[0], 0, len(layers) - 1)
    low = np.minimum(at.astype(int), max(len(layers) - 2, 0))
    part = (at - low)[:, None, None]
    rows = {k: np.stack([np.interp(s, length[k], middle[k, :, m]) for m in (0, 1)], 1) for k in np.unique(np.r_[low, np.minimum(low + 1, len(layers) - 1)])}
    low_row, high_row = (np.stack([rows[k] for k in np.minimum(low + i, len(layers) - 1)]) for i in (0, 1))
    there = (s >= max(length[k][0] for k in rows)) & (s <= min(length[k][-1] for k in rows))
    return ((1 - part) * low_row + part * high_row).astype(np.float32), there


def steady(off, sure):
    """The heights over about a millimetre around, without those that stand alone"""
    out = np.zeros_like(off)
    for k in range(4):
        w = sure / (1 + ((off - out) / 3) ** 4) if k else sure
        some, much = (ndi.gaussian_filter(v, 3, mode="nearest") for v in (w * off, w))
        out = some / (much + 0.02)
    return out


def points_of(live, table, mine, low, high):
    """The surface points of these pieces between two heights: position and normal, outward"""
    out, chunk = [(np.zeros((0, 3), np.float32),) * 2], table["chunk"][mine]
    for c in np.unique(chunk):
        file, piece = f"{live.run}/c{c:05d}.nd", table["piece"][mine[chunk == c]]
        if not os.path.exists(file):
            return None  # a run that was packed without its points
        p = np.memmap(file, np.float32, "r").reshape(-1, 8)
        side = np.zeros((int(max(piece.max(), p[:, 6].max(initial=0))) + 1, 3), np.float32)
        side[piece] = table["normal"][mine[chunk == c]]
        n = side[p[:, 6].astype(np.int32)]
        some = np.flatnonzero((n != 0).any(1) & (p[:, 0] > low) & (p[:, 0] < high))
        p, n = np.array(p[some, :6]), n[some]
        out.append((p[:, :3], p[:, 3:] * np.where((p[:, 3:] * n).sum(1) < 0, -1, 1)[:, None].astype(np.float32)))
    return [np.concatenate(v) for v in zip(*out)]


def by_cells(row, col, size):
    """Places in a plane by cells of NEAR voxels: their order, where every cell begins, and the number of cells each way"""
    cells = np.array([int(v // NEAR) + 1 for v in size])
    a, b = (np.floor(v / NEAR).astype(np.int64) for v in (row, col))
    use = np.flatnonzero((a >= 0) & (a < cells[0]) & (b >= 0) & (b < cells[1]))
    key = a[use] * cells[1] + b[use]
    return use[np.argsort(key, kind="stable")], np.r_[0, np.cumsum(np.bincount(key, minlength=cells.prod()))].astype(np.int64), cells


def onto_points(p, side, points):
    """Moves the vertices onto the surface points of the sheet, as tl_surfaces.py does. Answers how much there was to move them"""
    if tl_surfaces.lib is None:
        tl_surfaces.library(os.cpu_count())
    outward = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)).astype(np.float64)
    outward /= np.maximum(np.linalg.norm(outward, axis=-1, keepdims=True), 1e-9)
    outward *= np.where((outward[..., 1:] * side).sum(-1) < 0, -1, 1)[..., None]
    order, first, n, low = tl_surfaces.boxes(points[0], tl_surfaces.BESIDE)
    sheet = [np.ascontiguousarray(v[order], np.float32) for v in points]
    vertex, normal = np.ascontiguousarray(p.reshape(-1, 3)), np.ascontiguousarray(outward.reshape(-1, 3), np.float32)
    (shift, weight, own), one = np.empty((3, len(vertex)), np.float32), np.zeros(len(vertex), np.int32)
    boxes = np.zeros(len(sheet[0]), np.int32), first, *map(int, n), low, tl_surfaces.BESIDE, tl_surfaces.BESIDE
    tl_surfaces.lib.surf_snap(len(vertex), vertex, normal, np.full(len(vertex), REACH, np.float32), one, *sheet, *boxes, shift, weight, own)
    level = np.maximum(np.hypot(outward[..., 1], outward[..., 2]), 0.5)  # moved inside the plane, so that a row keeps its height
    shift, weight = shift.reshape(level.shape), np.minimum(weight, 1).reshape(level.shape)
    p[..., 1:] += (tl_surfaces.spread_shift(shift, weight) / level**2)[..., None] * outward[..., 1:]
    return weight


def lay(strips, chunk, piece, z, through=()):
    """The surface of the sheet through one piece, as wide and as high as the strips are: positions (z y x) by rows of one height and
    columns along the sheet, outward; what every vertex rests on; and the turn of every column and of the piece. None if there is
    too little of the sheet. through: more pieces (chunk, piece) through which it has to go; None: it goes where most of them lie,
    even if that is not through this piece"""
    live = strips.live
    with strips.lock:
        table = strips.gather(float(z))
        at = strips.seed(table, chunk, piece)
        q = None if at is None else strips.sheet(table, at, z)
    if q is None or len(q["mine"]) < 10:
        return None
    half, planes = (v * 1000 / live.unit for v in (strips.wide, strips.high))
    height = np.arange(np.ceil(max(z - planes, live.about["z0"]) / STEP), np.floor(min(z + planes, live.about["z1"] - 1) / STEP) + 1) * STEP
    s = np.arange(-np.floor(half / STEP), np.floor(half / STEP) + 1) * STEP
    nodes = {int(live.ids(c)[k]) for c, k in through or ()}
    go = [] if through is None else np.unique([at, *np.flatnonzero(np.isin(table["node"], list(nodes)))])
    way = lay_base(live, table, q, more_say(table, go, ROUGHLY))
    most = lay_base(live, table, dict(q, wide=q["wide"] * min(1, NEARBY / strips.wide)), np.ones(len(q["off"])))  # the rough sheet without the clicked piece
    middle = np.searchsorted(most[1], 0)
    apart = np.linalg.norm(most[3][table["layer"][at] - most[0][0], max(middle - 20, 0) : middle + 20] - table["place"][at, 1:], axis=1).min()
    base, there = rough(way, height, s)
    mine = np.flatnonzero(q["here"] & (np.abs(q["off"]) < q["wide"]))
    ways = strips.along(*way[:3], table["layer"][mine], q["off"][mine])
    mine, ways = (v[np.abs(ways) < half + NEAR] for v in (mine, ways))
    along = ndi.gaussian_filter1d(np.gradient(base, axis=1), 1.5, axis=1)  # y x, the way outward along the sheet
    along /= np.maximum(np.linalg.norm(along, axis=-1, keepdims=True), 1e-6)
    side = live.sense * np.stack([-along[..., 1], along[..., 0]], -1)  # outward across the sheet
    row, col = (table["place"][mine, 0] - height[0]).astype(np.float64), ways - s[0]
    for k in np.flatnonzero(np.isin(mine, go)):  # where the rough sheet has to turn aside for the sheet that was clicked, it stands across it: there that sheet says which way is outward
        way_, far, r, c = table["normal"][mine[k], 1:], int(np.ceil(2 * AROUND / STEP)), int(np.floor(row[k] / STEP + 0.5)), int(np.floor(col[k] / STEP + 0.5))
        if np.linalg.norm(way_) < 40 / 127 or not (0 <= r < len(height) + far and 0 <= c < len(s) + far):
            continue
        some = slice(max(r - far, 0), r + far + 1), slice(max(c - far, 0), c + far + 1)
        e = np.exp(-((np.arange(len(height))[some[0], None] * STEP - row[k]) ** 2 + (np.arange(len(s))[None, some[1]] * STEP - col[k]) ** 2) / AROUND**2)[..., None]
        new = (1 - e) * side[some] + e * way_ / np.linalg.norm(way_)
        side[some] = new / np.maximum(np.linalg.norm(new, axis=-1, keepdims=True), 1e-6)
    sheet = row, col, *(table[k][mine].astype(np.float64) for k in ("place", "normal")), more_say(table, go, CLOSELY)[mine], *by_cells(row, col, (len(height) * STEP, len(s) * STEP))
    off, much, say = heights(*sheet, base, side, height, STEP, START)
    base = base + steady(off, np.minimum(much / 0.5, 1) * say * there)[..., None] * side  # where two sheets have this number, on one of them
    off, much, say = heights(*sheet, base, side, height, STEP, START / 2)
    found = np.minimum(much / 0.5, 1) * there
    if (found > 0.5).sum() < 20:
        return None
    flat = base + tl_surfaces.spread_shift(off, found, say)[..., None] * side
    p = np.concatenate([np.broadcast_to(height[:, None, None], (*flat.shape[:2], 1)), flat], -1).astype(np.float32)
    points = points_of(live, table, mine, height[0] - STEP, height[-1] + STEP)
    if points is not None and len(points[0]):
        found = np.where(onto_points(p, side, points) > 0.5, 1, np.minimum(found, 0.5)) * there
    near = ndi.distance_transform_edt(found <= 0.5) * STEP * live.unit / 1000 < BRIDGE
    support = np.where(there & near, np.where(found > 0.5, 2, 1), 0).astype(np.uint8)
    turn = q["turns"] + np.interp(s, way[2][len(way[2]) // 2], way[1])
    return dict(place=p, support=support, turn=turn, here=float(q["turns"]), pieces=len(mine), apart=float(apart))


def make(strips, chunk, piece, z, folder, through=()):
    """Writes the surface of the sheet through one piece; {winding} in the name of the folder is filled in. Answers what is in it, and
    the turn of every column (columns_at), or None if there is too little of the sheet"""
    t0, live, found = time.time(), strips.live, lay(strips, chunk, piece, z, through)
    if found is None:
        return None
    p, support, turn = (found[k] for k in ("place", "support", "turn"))
    r, c = np.flatnonzero(support.any(1)), np.flatnonzero(support.any(0))
    rows, columns = slice(r[0], r[-1] + 1), slice(c[-1], c[0] - 1 if c[0] else None, -1)  # the outermost end first, as in the closed windings
    p, support, turn, roll = p[rows, columns], support[rows, columns], turn[columns], tl_surfaces.Roll(live.run)
    number, many = int(np.floor(found["here"])), sum(m is not None for m in live.marks)
    about = dict(winding=number, turns=[round(float(v), 3) for v in turn[[0, -1]]])
    if hasattr(live, "innermost"):  # a live session: its page calls the innermost winding 1
        about["winding_shown"] = number - live.innermost + 1
    more = dict(
        source=f"TurnLinks segment, numbers {roll.name}{f' and {many} marks' if many else ''}, volume {roll.volume}",
        scroll=roll.scroll,
        layout=dict(columns="outermost end first", rows="increasing z"),
        normal_outward_sign=-1 if roll.sense > 0 else 1,
        support_note="2 detected sheet with this number, 1 a hole that the surface goes over, 0 nothing",
        **about,
    )
    folder = folder.replace("{winding}", f"{number:+04d}")
    gz, gy, gx = np.moveaxis(roll.full(p.astype(np.float64)), -1, 0)
    meta = tifxyz.save(folder, gx, gy, gz, support, KINDS, roll.ratio * STEP, roll.um, more)
    size = dict(area_cm2=round(meta["area_cm2"], 2), detected_cm2=round(meta["area_cm2_by_support"]["detected"], 2))
    return dict(about, folder=folder, columns_at=turn, pieces=found["pieces"], apart=round(found["apart"] * live.unit / 1000, 3), rows=p.shape[0], columns=p.shape[1], **size, seconds=round(time.time() - t0, 2))


def main():
    import tl_live

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("place", type=float, nargs=3, help="z y x")
    ap.add_argument("folder", help="{winding} in its name is filled in")
    ap.add_argument("--um", type=float, help="voxel size of the place (default: that of the run)")
    ap.add_argument("--wide", type=float, default=60, help="mm on either side")
    ap.add_argument("--high", type=float, default=12, help="mm above and below")
    a = ap.parse_args()
    unit = tl_live.Numbered(a.run, (-1e9, 0)).unit
    place = (np.array(a.place) + 0.5) * (a.um or unit) / unit - 0.5
    live = tl_live.Numbered(a.run, (place[0], a.high))
    found = live.under(place) if live.chunks else None
    if not found:
        sys.exit("no sheet at this place")
    out = make(tl_strip.Strips(live, a.wide, a.high), *found, place[0], a.folder)
    if out is None:
        sys.exit("too little of the sheet at this place")
    out.pop("columns_at")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
