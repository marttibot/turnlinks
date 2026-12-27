#!/usr/bin/env python3
"""PHercParis4 (Scroll 1): our turn numbers against two published results, and detected sheets that these leave out.

    python3 eval_paris4.py RUN [--reference newest|july|both] [--surfaces OUT/surfaces] [--json OUT.json]
                               [--figure OUT.png] [--missed OUT.csv] [--ink [NAME]] [--cache FOLDER]
    python3 eval_paris4.py RUN --save FOLDER       only writes the published results in the form of our own surfaces

RUN is the folder of a finished solver run on the 2.4 um scan 20260411134726. References, both in the open-data bucket:
  newest  segment 20260926044226-spiral-output-generation-19, one mesh with the turns w010 to w135 (September 2026),
          planes 2004 to 8869 at 19.2 um
  july    28 strips with the turns w010 to w129 (segments of 1 July 2026), planes 1505 to 8996
They give the same sheet the same number in the inner 40 turns, and less and less often further out. So neither of them
is the truth there.
Only the rows at the heights of the run are read: for 40 mm 0.3 GB of the newest mesh, and 3.8 of the 11.1 GB of July,
whose vertices lie four times closer. One vertex per 0.19 mm of both is kept (of July every 4th row and column, one
vertex in 16), 0.4 GB in TL_PARIS4 (default cache/eval/paris4) or in --cache FOLDER. Areas are true areas.

1. Our numbers. For every place of a published surface the nearest labelled point counts: at most 77 um away along the
   normal of the surface (two sheets usually lie 123 um apart) and 86 um beside it. "Same number": share of this area
   with the commonest difference between our number and the published one. Only this one constant is free for all turns,
   so that one sheet more or less anywhere shifts everything outside of it.
   "From turn to turn" needs no constant: where a window of the run holds two sheets that lie on neighbouring published
   turns, and nothing else was detected between them, our numbers should rise by one. Where a sheet lies between them
   that the published result leaves out (3.), they should rise by two.
2. The newest result against July: difference of their numbers where both have a surface, at most 58 um apart.
   Here and in 3. only heights count at which all published results used have a surface.
3. Sheets that a result leaves out. A detected sheet lies on a result if the result has a surface within 67 um. It is
   left out if it lies on none of its turns, but between two sheets that lie on neighbouring turns of the result, more
   than 77 um from both. This is a fact about coverage: such a sheet can also be a layer that has split off a sheet.
   Areas are estimated from the count of sheetlets, 0.23 mm2 for each. This was measured on our own surfaces and on the
   published turns directly beneath the sheets left out by either result; the three values agree to 1 %. What the
   surface prediction does not show is not in these areas.
   --surfaces puts our own finished surfaces of the same run through the same test. They are made from these sheetlets,
   so this tells how complete they are, not whether they are right.
   --missed writes a line for every such sheetlet: position (level-0 voxels of the scan), support, and for each result
   whether it lies on a turn, between two turns (the inner one is given, and the distances to both), or neither.
4. --ink samples a public 3D ink prediction along the normals of these sheets: `april` (2026, the default) or
   `september`, for 40 mm another 3.4 or 4.4 GB to read; or any volume with the voxels of the run, given by the address
   of this pyramid level.

--save writes FOLDER/newest and FOLDER/july for unroll_volume.py and other tools: one folder
windings/w+NNN per published turn (docs/SURFACES.md), cut to the heights of the run and 10 planes more on both sides,
with a vertex every 80 level-0 voxels in both directions (linear interpolation). A turn goes from the direction +x of
the core once around. The positions count from the centres of the voxels (docs/INTERFACE.md): in level-0 voxels 3.5 more
on every axis than the published numbers. This way both results fit the detected sheets; the best further shift is below
1 um on every axis.

Memory about 0.8 GB, whatever the height.
"""

import argparse
import ctypes
import glob
import io
import json
import os
import resource
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ni
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import common as C
import patches as P
from vesdata import fetch

SCROLL, SCAN = "PHercParis4", "20260411134726"
CACHE = os.environ.get("TL_PARIS4", os.path.join(C.STORE, "paris4"))
SEGMENTS = f"{C.S3}{SCROLL}/segments/"
NEWEST = SEGMENTS + "20260926044226-spiral-output-generation-19/mesh/intermediate/tifxyz_normalized/"
JULY = SEGMENTS + "{0}-w{1:03d}-{2:03d}/mesh/{0}-on-" + SCAN + "-2.4um.tifxyz/"
# first turn of every strip of July, and one after the last; the numbers of the segments follow each other
FIRST = (10, 28, 38, 46, 53, 59, 64, 69, 73, 77, 81, 85, 89, 92, 95, 98, 101, 104, 107, 110, 113, 116, 118, 120, 122)
FIRST += (124, 126, 128, 130)
STRIPS = [(20260701183124 + i, a, b - 1) for i, (a, b) in enumerate(zip(FIRST, FIRST[1:]))]
TURNS = dict(newest=(10, 136), july=(10, 130))  # first turn, and one after the last
LEVEL = dict(newest=2, july=0)  # the coordinates are voxels of this level of the scan
THIN = dict(newest=1, july=4)  # every such row and column is kept: one vertex per 0.19 mm in both
BLOCKS = 28  # the newest mesh is cut into so many blocks of columns
MARGIN = 32  # planes of the meshes needed above and below a part of the run
WINDOW, LAYER = 28, 24  # distance of the windows in the plane, and of their layers (docs/SETTINGS.md)
# area that a sheetlet in the middle of its window stands for. A sheet of any direction passes within half a window of
# one window centre per WINDOW x LAYER voxels; 6 % less because some pieces count twice (measured on three surfaces)
SHEETLET = 0.937 * WINDOW * LAYER
# distances in um; two neighbouring sheets of this scroll usually lie 123 um apart
NEAR, BESIDE = 76.8, 86.4  # our nearest labelled point counts up to here: along the mesh normal, and beside it
ON, AROUND = 67.2, 153.6  # a sheetlet lies on a turn up to here: along its normal, and beside it
SAME = 57.6  # two results have a surface at the same place up to here, along the normal
FULL = 76.8  # a sheet between two turns lies further than this from both
NONE, WIDE = -(10**4), 3 * 10**4  # no number of ours near; more than the range of all differences
CELL_MM, PARTS, MOST = 0.25, 9, 15  # cells of the map: height, and parts of a turn; differences told apart
ROWS = 13  # rows of the tables: w010-w019 ... w130-w135
GRID, BEYOND = 80, 10  # --save: level-0 voxels from vertex to vertex; planes more than the run on both sides
INK = dict(  # public ink predictions, at the pyramid level with the voxels of the run
    april="20260428123845-v3-78k-fullsup.zarr/3",
    september="20260926084000-student-v12A-25000-c7766be9-L1.zarr/2",
)
DEPTHS, SIDE = np.arange(-12, 9), np.arange(-8, 9, 4)  # voxels along the normal and beside it, for the ink
GROUPS = ((20, 60), (60, 100), (100, 136))  # turns of the ink table


# ------------------------------------------------------------------ reading the meshes
def read_rows(url, z0, z1, thin):
    """Rows of a tifxyz that touch the planes z0 to z1 (voxels of the mesh), every `thin`th row and column: [rows,
    columns, 3] z, y, x, NaN where a vertex is missing. The files are plain TIFF, so only these bytes are read."""
    import tifffile

    with tifffile.TiffFile(io.BufferedReader(P._Http(url + "z.tif"))) as f:
        page = f.pages[0]
        if page.dtype != np.float32 or page.compression != 1 or not page.is_contiguous:
            raise ValueError(f"{url}: not a plain float32 TIFF")
        (rows, wide), start = page.shape, page.dataoffsets[0]

    def part(job):
        axis, a, b = job
        raw = fetch(f"{url}{axis}.tif", start + 4 * wide * a, start + 4 * wide * b)
        return np.frombuffer(raw, "<f4").reshape(-1, wide)[::thin, ::thin].copy()

    with ThreadPoolExecutor(6) as ex:
        look = 16 * thin  # first a look at every such row
        z = np.concatenate(list(ex.map(part, [("z", r, r + 1) for r in range(0, rows, look)])))
        near = np.flatnonzero((z.max(1) >= z0) & (np.where(z > 0, z, np.inf).min(1) < z1))
        if not len(near):
            return np.zeros((0, z.shape[1], 3), np.float32)
        a, b = look * max(near[0] - 1, 0), min(look * (near[-1] + 1), rows)
        n = max(2**20 // (wide * thin), 1) * thin  # rows per request: 4 MB
        grid = np.empty((len(range(a, b, thin)), z.shape[1], 3), np.float32)
        jobs = [(c, r, min(r + n, b)) for c in "zyx" for r in range(a, b, n)]
        for (c, r, _), v in zip(jobs, ex.map(part, jobs)):
            grid[(r - a) // thin : (r - a) // thin + len(v), :, "zyx".index(c)] = v
    grid[(grid <= 0).any(-1)] = np.nan
    return grid


def piece(which, k, z0, z1, folder):
    """Strip k of July or block k of the newest mesh. It is fetched when the cache does not hold these planes."""
    path = lambda i: f"{folder}/{which}_{i:02d}.npz"
    if os.path.exists(path(k)):
        with np.load(path(k)) as f:
            if f["z"][0] <= z0 and f["z"][1] >= z1:
                return f["grid"]
    if which == "july":
        print("  fetching w{:03d}-{:03d} of July".format(*STRIPS[k][1:]), file=sys.stderr, flush=True)
        got = {k: read_rows(JULY.format(*STRIPS[k]), z0, z1, THIN[which])}
    else:
        print("  fetching the newest mesh", file=sys.stderr, flush=True)
        whole = read_rows(NEWEST, z0, z1, THIN[which])
        got = {i: whole[:, a : b + 1] for i, a, b in blocks(whole.shape[1])}
    os.makedirs(folder, exist_ok=True)
    for i, grid in got.items():
        np.savez_compressed(path(i) + ".tmp.npz", grid=grid, z=[z0, z1])
        os.replace(path(i) + ".tmp.npz", path(i))
    return got[k]


def blocks(wide):
    """(number, first column, last column) of the blocks of the newest mesh; neighbours share a column."""
    cut = np.linspace(0, wide - 1, BLOCKS + 1).round().astype(int)
    return list(zip(range(BLOCKS), cut, cut[1:]))


def newest_turns(folder):
    """Running turn by column of the newest mesh, right to about a tenth of a turn: from the columns of each winding."""
    with open(C.cached(NEWEST + "meta.json", f"{folder}/newest_meta.json")) as f:
        meta = json.load(f)
    b = meta["winding_bounds"]
    b = sorted((json.loads(b) if isinstance(b, str) else b), key=lambda w: w["column_begin"])
    shape = meta["grid_shape"]
    wide = (json.loads(shape) if isinstance(shape, str) else shape)[1]
    middle, turn = [(w["column_begin"] + w["column_end"]) / 2 for w in b], [w["winding"] + 0.5 for w in b]
    half = (turn[-1] - turn[0]) / (len(b) - 1) / 2  # half a turn, with its sign
    middle, turn = [b[0]["column_begin"], *middle, b[-1]["column_end"]], [turn[0] - half, *turn, turn[-1] + half]
    return np.interp(np.arange(wide), middle, turn)


def july_turns(w, first, last):
    """The same for a strip of July. A complete row of it runs from the outer end of its last turn to the inner end of
    its first one. None if there is no such row."""
    rows = np.flatnonzero(w.ok.any(1))
    a, b = w.ok[rows].argmax(1), w.ok.shape[1] - 1 - w.ok[rows, ::-1].argmax(1)
    span = w.phi[rows, a] - w.phi[rows, b]
    rows = rows[(w.part[rows, a] == w.part[rows, b]) & (np.abs(span - (last + 1 - first)) < 0.1)]
    if not len(rows):
        return None
    r = rows[len(rows) // 2]
    c = np.flatnonzero(w.ok[r])
    return np.interp(np.arange(w.ok.shape[1]), c, last + 1 + w.phi[r, c] - w.phi[r, c[0]])


def whole_turns(w, turn, seam):
    """By connected part of a mesh: the whole turn to add to its angle, so that this comes next to `turn` (about the
    running turn of every column or vertex). seam: angle at which the numbers change."""
    return np.round(ni.median(np.where(w.ok, turn - (w.phi - seam), 0), w.part, np.arange(w.part.max() + 1)))


# ------------------------------------------------------------------ results as area samples
def samples(L, w, turn, seam, z0, z1):
    """Area samples of a mesh between two planes, one per cell, sorted by height: pos (label voxels), nrm (outward), cm2
    (true area), turn (running turn: 57.25 is a quarter turn into w057), want (the number that we should have there, up
    to one constant). turn: about the running turn of every column or vertex; seam: angle at which the numbers change.
    """
    s = w.sample(L.cut, z0, z1, np.inf)
    if s is None or not len(s["pos"]):
        return []
    whole, o = whole_turns(w, turn, seam)[s["part"]], np.argsort(s["pos"][:, 0], kind="stable")
    return [
        dict(
            pos=s["pos"][o],
            nrm=s["nrm"][o].astype(np.float16),
            cm2=(s["area"][o] * (L.voxel_um / 1e4) ** 2).astype(np.float32),
            turn=(s["phi"] - seam + whole)[o].astype(np.float32),
            want=(s["turns"] + whole)[o].astype(np.int16),
        )
    ]


def rows_at(grid, z0, z1):
    """Rows of a mesh that touch z0 <= z < z1, and one more on both sides."""
    r = np.flatnonzero(((grid[..., 0] >= z0) & (grid[..., 0] < z1)).any(1))
    return grid[max(r[0] - 1, 0) : r[-1] + 2] if len(r) else grid[:0]


def published(L, which, z0, z1, folder):
    """A published result between two planes (label voxels), as a list of samples."""
    # as everywhere in these tools: label voxel = voxel of the mesh * scale. Both meshes fit our sheetlets to 0.1 voxel
    # this way, and lie 0.2 to 0.3 voxels off with the half-voxel shift of docs/INTERFACE.md
    scale, out = 2.0 ** (LEVEL[which] - L.scan_level), []
    seam = -L.cut.angle / (2 * np.pi)  # both change their numbers in the direction +x from the core
    if which == "newest":
        columns = newest_turns(folder)
        cut = blocks(len(columns))
    for k in range(len(STRIPS) if which == "july" else BLOCKS):
        whole = piece(which, k, (L.z0 - MARGIN) / scale, (L.z1 + MARGIN) / scale, folder)
        grid = rows_at(whole, z0 / scale, z1 / scale)
        if min(grid.shape[:2]) < 2:
            continue
        w = C.Wrap(k, which, grid, L.cut, scale)
        if which == "newest":
            turn = columns[cut[k][1] : cut[k][2] + 1]
        else:
            turn = july_turns(w, *STRIPS[k][1:])
            if turn is None:  # at the end of a strip. Over 40 mm of height a column stays within 0.15 of its turn
                turn = july_turns(C.Wrap(k, which, whole[::8], L.cut, scale), *STRIPS[k][1:])
            if turn is None:
                print("  w{:03d}-{:03d} of July has no complete row at these heights".format(*STRIPS[k][1:]))
                continue
        out += samples(L, w, turn, seam, z0, z1)
    return out


def finished(L, folder, z0, z1):
    """Our own surfaces of a run (the folder `surfaces`) between two planes, as a list of samples."""
    import tifffile

    ratio, out = 2**L.scan_level, []
    for path in sorted(glob.glob(f"{folder}/windings/w[+-]*")):
        grid = np.stack([tifffile.imread(f"{path}/{c}.tif").astype(np.float32) for c in "zyx"], -1)
        grid[(grid <= 0).any(-1) | (tifffile.imread(f"{path}/support.tif") == 0)] = np.nan
        grid = rows_at((grid - (ratio - 1) / 2) / ratio, z0, z1)  # docs/INTERFACE.md
        if min(grid.shape[:2]) < 2 or not np.isfinite(grid).any():
            continue
        w = C.Wrap(0, "ours", grid, L.cut, 1.0)
        f = np.where(w.ok[..., None], w.grid, 0)
        turn = int(os.path.basename(path)[1:]) + L.cut.turn(f[..., 0], f[..., 1], f[..., 2])
        out += samples(L, w, turn, 0.0, z0, z1)
    return out


def slab(S, z0, z1):
    """The samples of all meshes with z0 <= z < z1."""
    if not S:
        S = [{k: np.zeros((0, 3) if k in ("pos", "nrm") else 0) for k in ("pos", "nrm", "cm2", "turn", "want")}]
    cut = [slice(*np.searchsorted(s["pos"][:, 0], (z0, z1))) for s in S]
    return {k: np.concatenate([s[k][c] for s, c in zip(S, cut)]) for k in S[0]}


def heights(results):
    """Least and greatest height at which all these results have a surface."""
    low = [min((s["pos"][0, 0] for s in S), default=np.inf) for S in results]
    high = [max((s["pos"][-1, 0] for s in S), default=-np.inf) for S in results]
    return max(low), min(high)


# ------------------------------------------------------------------ our numbers on them
def differences(L, q, tree, pos, nrm, number):
    """Number of the labelled point nearest to every sample of a slab minus the wanted one, NONE where no point is near.
    Right numbers have the same difference everywhere."""
    out = np.full(len(q["pos"]), NONE, np.int64)
    k, _ = C.match(q["pos"], q["nrm"].astype(np.float32), tree, pos, nrm, NEAR / L.voxel_um, BESIDE / L.voxel_um)
    hit = np.flatnonzero(k >= 0)
    # the labelled point can lie on the other side of the numbering cut
    cross = L.cut.crossings(q["pos"][hit].astype(float), pos[k[hit]].astype(float))
    out[hit] = number[k[hit]] - L.cut.chirality * cross - q["want"][hit]
    return out


def add_up(key, cm2):
    """(different keys, cm2 of each)."""
    key, i = np.unique(key, return_inverse=True)
    return key, np.bincount(i, cm2)


def cells(L, which, q, off):
    """The samples of a slab added up by cell of the map and by difference."""
    first, end = TURNS[which]
    wide = (end - first) * PARTS
    row = ((q["pos"][:, 0] - L.z0) * L.voxel_um / 1000 / CELL_MM).astype(np.int64)
    column = np.clip(((q["turn"] - first) * PARTS).astype(np.int64), 0, wide - 1)
    return add_up((row * wide + column) * WIDE + off - NONE, q["cm2"])


def area_map(which, key, cm2):
    """cm2 as [height, part of a published turn, difference]. Column MOST is the commonest difference, the free
    constant; MOST + 1 is one too many and so on. Larger differences are in the outer columns, places without a number
    of ours in the last one."""
    if not len(key):
        sys.exit(f"{NAMES[which]}: no surface at the heights of this run; choose the other --reference")
    cell, off, wide = key // WIDE, key % WIDE + NONE, (TURNS[which][1] - TURNS[which][0]) * PARTS
    constant, _, _ = C.weighted_mode(off[off != NONE], cm2[off != NONE])
    kind = np.where(off == NONE, 2 * MOST + 1, np.clip(off - constant, -MOST, MOST) + MOST)
    shape = (int(cell.max()) // wide + 1, wide, 2 * MOST + 2)
    return np.bincount((cell * shape[2] + kind).astype(np.int64), cm2, int(np.prod(shape))).reshape(shape)


def newest_minus_july(L, a, b):
    """The samples a of July added up by row of the tables and by difference: running turn of the newest result (samples
    b) at the same place minus that of July, NONE where it has no surface."""
    k, _ = C.match(
        a["pos"],
        a["nrm"].astype(np.float32),
        cKDTree(b["pos"]),
        b["pos"],
        b["nrm"].astype(np.float32),
        SAME / L.voxel_um,
        AROUND / L.voxel_um,
        k=16,
    )
    d, i = np.full(len(k), NONE, np.int64), np.flatnonzero(k >= 0)
    d[i] = np.round(b["turn"][k[i]] - a["turn"][i])
    return add_up(tens(a["turn"]) * WIDE + d - NONE, a["cm2"])


# ------------------------------------------------------------------ detected sheets and the turns of a result
def sheetlets(L, run, chunk, final):
    """The sheetlets of a chunk, sorted by window and by height in the window. The last layer is left to the next chunk,
    which has it too."""
    s = np.fromfile(f"{run}/{chunk}.sl", np.float32).reshape(-1, 14)
    label = np.fromfile(f"{run}/{chunk}.lab", np.int32).reshape(-1, 4)
    q = np.flatnonzero(final | (s[:, 0] < s[:, 0].max()))
    q = q[np.lexsort((s[q, 8], s[q, 1], s[q, 0]))]
    return dict(
        window=s[q, 0].astype(np.int64) * 2**24 + s[q, 1].astype(np.int64),
        height=s[q, 8] * L.voxel_um,
        middle=np.abs(s[q, 8]) <= WINDOW / 2,
        pos=s[q, 2:5],
        nrm=s[q, 5:8] * label[q, 1:2],  # outward
        support=s[q, 9],
        number=label[q, 0],
    )


def compare(L, w, S):
    """How the sheetlets of a chunk lie to a result S. Per sheetlet: turn (running turn of the surface that it lies on,
    or of the inner one of the two neighbouring turns that it lies between at a full distance from both, else NaN),
    between (it lies between two), inside and outside (distances to these two in um). And the places where two sheetlets
    of a window lie on neighbouring turns, with none between them on a turn: turn, sheetlets between them, those of them
    at a full distance from both, step of our numbers outward."""
    z, on, around = w["pos"][:, 0], ON / L.voxel_um, AROUND / L.voxel_um
    p = slab(S, z.min() - around - 1, z.max() + around + 1)
    k, _ = C.match(w["pos"], w["nrm"], cKDTree(p["pos"]), p["pos"], p["nrm"].astype(np.float32), on, around, k=16)
    turn, h, i = np.full(len(k), np.nan, np.float32), w["height"], np.flatnonzero(k >= 0)
    turn[i] = p["turn"][k[i]]
    a, b = i[:-1], i[1:]
    rise = np.round(turn[b] - turn[a])
    q = (w["window"][a] == w["window"][b]) & (np.abs(rise) == 1)
    a, b, rise = a[q], b[q], rise[q].astype(np.int64)
    many = b - a - 1
    place = np.repeat(np.arange(len(a)), many)  # the sheetlets between, with their place
    i = np.arange(len(place)) - np.repeat(np.cumsum(many) - many, many) + a[place] + 1
    below, above = h[i] - h[a[place]], h[b[place]] - h[i]
    full = (below > FULL) & (above > FULL)
    i, place, below, above = i[full], place[full], below[full], above[full]
    outward, inner = rise[place] > 0, np.minimum(turn[a], turn[b])
    out = dict(turn=turn, between=np.zeros(len(turn), bool), inside=np.zeros(len(turn)), outside=np.zeros(len(turn)))
    out["turn"][i], out["between"][i] = inner[place], True
    out["inside"][i], out["outside"][i] = np.where(outward, below, above), np.where(outward, above, below)
    cross = L.cut.crossings(w["pos"][a].astype(float), w["pos"][b].astype(float))
    step = rise * (w["number"][b] - w["number"][a] - L.cut.chirality * cross)
    return out, dict(turn=inner, many=many, left=np.bincount(place, minlength=len(a)), step=step)


def tens(turn, rows=ROWS):
    """Row of a running turn in the tables: 0 for w010-w019, 1 for w020-w029 and so on; NaN goes to the last row."""
    k = np.nan_to_num((np.asarray(turn, float) - 10) // 10, nan=rows - 1)
    return np.clip(k, 0, rows - 1).astype(np.int64)


def count_places(p):
    """Counts by 10 turns: places; those with nothing between, and of these the ones where our numbers rise by one;
    those with a sheet left out; those with just this sheet between, and of these the ones where ours rise by two."""
    alone, one = p["many"] == 0, (p["many"] == 1) & (p["left"] == 1)
    kinds = (p["many"] >= 0, alone, alone & (p["step"] == 1), p["left"] > 0, one, one & (p["step"] == 2))
    return np.stack([np.bincount(tens(p["turn"][q]), minlength=ROWS) for q in kinds], 1)


def kinds_of(w, lie, known):
    """({kind: which sheetlets}, running turn of the place in the first of the known results that has a turn there).
    Kinds: ("on", result) on one of its turns, ("left", result) left out by it, "both" for all known results together,
    and ("left", result, other) left out by a result but on a turn of another one. Only sheetlets in the middle of their
    window, so that no place counts twice."""
    kinds, at = {("detected",): w["middle"]}, np.full(len(w["middle"]), np.nan)
    for r in known[::-1]:
        at = np.where(np.isfinite(lie[r]["turn"]), lie[r]["turn"], at)
    for r, d in lie.items():
        kinds["on", r] = w["middle"] & np.isfinite(d["turn"]) & ~d["between"]
        kinds["left", r] = w["middle"] & d["between"]
    if len(known) > 1:
        for k in ("on", "left"):
            kinds[k, "both"] = np.logical_and.reduce([kinds[k, r] for r in known])
    for r in [k[1] for k in kinds if k[0] == "left"]:
        for other in lie:
            if other != r and not (r == "both" and other in known):
                kinds["left", r, other] = kinds["left", r] & kinds["on", other]
    return kinds, at


def table_of_left(w, lie, q):
    """One row per sheetlet q: z, y, x (label voxels), support, and for every result: 1 on a turn, 2 between two, 0
    neither; the turn that it lies on or the inner one of the two; distances to the two in um."""
    columns = [w["pos"][q], w["support"][q, None]]
    for d in lie.values():
        state = np.where(d["between"], 2, np.isfinite(d["turn"]))
        columns.append(np.stack([state, np.floor(d["turn"]), d["inside"], d["outside"]], 1)[q])
    return np.concatenate(columns, 1).astype(np.float32)


# ------------------------------------------------------------------ published results in the form of our own surfaces
def meshes(L, which, folder):
    """The meshes of a published result: (address, first and last turn, about the running turn of every column,
    function that gives the columns a to b)."""
    scale = 2.0 ** (LEVEL[which] - L.scan_level)
    planes = (L.z0 - MARGIN) / scale, (L.z1 + MARGIN) / scale
    if which == "newest":
        turns = newest_turns(folder)

        def columns(a, b):
            near = [(k, c) for k, c, d in blocks(len(turns)) if c < b and d > a]
            grid = [piece(which, k, *planes, folder) for k, _ in near]
            grid = np.concatenate([*(g[:, :-1] for g in grid[:-1]), grid[-1]], 1)  # neighbours share a column
            return grid[:, a - near[0][1] : b - near[0][1]]

        yield NEWEST, TURNS[which][0], TURNS[which][1] - 1, turns, columns
        return
    for k, strip in enumerate(STRIPS):
        grid = piece(which, k, *planes, folder)
        turns = july_turns(C.Wrap(k, which, grid[::8], L.cut, scale), *strip[1:]) if len(grid) > 16 else None
        if turns is None:
            print("  w{:03d}-{:03d} of July has no complete row at these heights".format(*strip[1:]))
            continue
        yield JULY.format(*strip), *strip[1:], turns, lambda a, b: grid[:, a:b]


def resample(grid, axis):
    """A grid of positions (level-0 voxels in the first three channels) with vertices GRID apart on average along an
    axis, by linear interpolation. Next to a missing vertex nothing is interpolated."""
    step = np.nanmean(np.linalg.norm(np.diff(grid[..., :3], axis=axis), axis=-1))
    last = grid.shape[axis] - 1
    x = np.linspace(0, last, max(round(last * step / GRID), 1) + 1)
    i = np.minimum(x.astype(int), last - 1)
    f = (x - i).reshape([-1 if k == axis else 1 for k in range(grid.ndim)])
    return np.take(grid, i, axis) * (1 - f) + np.take(grid, i + 1, axis) * f


def box(there):
    """The rows and the columns of a grid in which there is anything."""
    r, c = (np.flatnonzero(there.any(k)) for k in (1, 0))
    return (slice(r[0], r[-1] + 1), slice(c[0], c[-1] + 1)) if len(r) else (slice(0), slice(0))


def save_windings(L, which, folder, out):
    """Writes out/windings/w+NNN for every turn of a published result, cut to the heights of the run and BEYOND planes
    on both sides."""
    import tifffile

    scale, ratio = 2.0 ** (LEVEL[which] - L.scan_level), 2**L.scan_level
    seam, um, count, total = -L.cut.angle / (2 * np.pi), L.voxel_um / ratio, 0, 0.0
    low, high = ((z + 0.5) * ratio - 0.5 for z in (L.z0 - BEYOND, L.z1 + BEYOND))
    for address, first, last, turns, columns in meshes(L, which, folder):
        for n in range(first, last + 1):
            near = np.flatnonzero((turns > n - 0.4) & (turns < n + 1.4))
            a, b = near[0], near[-1] + 1
            grid = columns(a, b)
            if len(grid) < 3:
                continue
            w = C.Wrap(n, which, grid, L.cut, scale)
            turn = w.phi - seam + whole_turns(w, turns[a:b], seam)[w.part]
            # level-0 voxels counted from their centres (docs/INTERFACE.md), and the running turn
            p = np.concatenate([np.where(w.ok[..., None], (w.grid + 0.5) * ratio - 0.5, np.nan), turn[..., None]], -1)
            # a strip of July can end a few degrees beside the seam: its first and last turn end where it ends
            wanted = lambda p: (p[..., 0] >= low) & (p[..., 0] < high) & (np.clip(p[..., 3] // 1, first, last) == n)
            p = p[box(wanted(p))]
            if min(p.shape[:2]) < 3:
                continue
            p, sign = resample(resample(p, 0), 1), -w.sign  # the sign is for x, y, z and that of the mesh for z, y, x
            if np.nanmean(np.diff(p[..., 0], axis=0)) < 0:
                p, sign = p[::-1], -sign
            if np.nanmean(np.diff(p[..., 3], axis=1)) > 0:
                p, sign = p[:, ::-1], -sign
            there = wanted(p)
            p, there = p[box(there)][..., :3], there[box(there)]
            p = np.where(there[..., None], np.round(p * 8) / 8, np.nan)
            cross = np.cross(p[1:, 1:] - p[:-1, :-1], p[1:, :-1] - p[:-1, 1:])
            cm2 = float(np.nansum(np.linalg.norm(cross, axis=-1)) / 2 * (um / 1e4) ** 2)
            name, xyz = f"w{n:+04d}", p[there][:, ::-1]
            path = f"{out}/windings/{name}"
            os.makedirs(path, exist_ok=True)
            for k, axis in enumerate("zyx"):
                data = np.where(there, p[..., k], -1).astype(np.float32)
                tifffile.imwrite(f"{path}/{axis}.tif", data, compression="zlib", predictor=3)
            tifffile.imwrite(path + "/support.tif", 2 * there.astype(np.uint8), compression="zlib")
            meta = dict(format="tifxyz", type="seg", uuid=name, scale=[1 / GRID] * 2)
            meta.update(bbox=[xyz.min(0).tolist(), xyz.max(0).tolist()], area_cm2=cm2, voxel_size_um=um, source=address)
            meta.update(winding=n, scroll=SCROLL, label_voxel_in_level0_voxels=ratio, normal_outward_sign=int(sign))
            meta["layout"] = dict(columns="outermost end first", rows="increasing z")
            meta["normal_note"] = "sign * cross(dP/dcolumn, dP/drow) in (x, y, z) points away from the scroll core"
            with open(path + "/meta.json", "w") as f:
                json.dump(meta, f, indent=1)
            count, total = count + 1, total + cm2
    print(f"{out}: {count} turns of {NAMES[which]}, {total:.0f} cm2")


# ------------------------------------------------------------------ all of a run
def give_back():
    """Returns freed memory to the system. Without this the use would grow with the height of the run, because small
    results that are kept lie between large arrays that are not."""
    try:
        ctypes.CDLL(None).malloc_trim(0)
    except (AttributeError, OSError, TypeError):  # only glibc has it
        pass


def sections(L, run, most=300):
    """(first plane, last plane, chunks) of parts of the run, so that memory does not grow with its height."""
    if not os.path.isdir(run):  # an exported label file has no sheetlets
        return [(a, min(a + most, L.z1), []) for a in np.arange(L.z0, L.z1, most)]
    with open(f"{run}/run.json") as f:
        chunks = np.array(json.load(f)["chunks"])
    start = np.array([LAYER * int(c[1:]) for c in chunks])
    part = (start - start[0]) // most
    first = np.r_[L.z0, start[1:][np.diff(part) > 0], L.z1]
    return [(a, b, chunks[part == k].tolist()) for a, b, k in zip(first, first[1:], np.unique(part))]


def evaluate(L, run, known, folder, surfaces=None, log=lambda t: None):
    """Everything that is measured on a run. known: names of the published results to use; the first one gives the place
    in the tables. Returns a dict: map (area_map per published result), places (count_places); and only from heights
    where every published result has a surface: planes (least and greatest of these heights), surface (cm2 per result),
    other (newest_minus_july), cm2 (detected sheet by kind, see kinds_of, and by 10 turns), left (table_of_left), picked
    (sheetlets for the ink by kind)."""
    parts, results = sections(L, run), [*known, *(["ours"] if surfaces else [])]
    numbers, planes, surface, other, places, cm2, left, picked = [], [], [], [], [], [], [], []
    unit = SHEETLET * (L.voxel_um / 1e4) ** 2  # cm2
    for z0, z1, chunks in parts:
        S = {r: published(L, r, z0 - MARGIN, z1 + MARGIN, folder) for r in known}
        if surfaces:
            S["ours"] = finished(L, surfaces, z0 - MARGIN, z1 + MARGIN)
        low, high = heights([S[r] for r in known])
        planes += [(max(low, z0), min(high, z1))] if low < high else []
        for a in np.arange(z0, z1, 48):
            b = min(a + 48, z1)
            q, points = {r: slab(S[r], a, b) for r in results}, L.points(a - 6, b + 6)
            tree = cKDTree(points[0])
            numbers.append({r: cells(L, r, q[r], differences(L, q[r], tree, *points)) for r in known})
            q = {r: slab(S[r], max(a, low), min(b, high)) for r in results}
            surface.append({r: q[r]["cm2"].sum(dtype=float) for r in results})
            if len(known) > 1:
                other.append(newest_minus_july(L, q["july"], slab(S["newest"], a - 10, b + 10)))
            del points, tree
            log(f"  planes {a:.0f}-{b:.0f}")
        for c in chunks:
            w = sheetlets(L, run, c, c == parts[-1][2][-1])
            w["middle"] &= (w["pos"][:, 0] >= low) & (w["pos"][:, 0] < high)
            found = {r: compare(L, w, S[r]) for r in results}
            lie = {r: d for r, (d, _) in found.items()}
            kinds, at = kinds_of(w, lie, known)
            row = tens(at, ROWS + 1)  # the last one: no published turn near
            places.append({r: count_places(found[r][1]) for r in known})
            cm2.append({k: np.bincount(row[q], minlength=ROWS + 1) * unit for k, q in kinds.items()})
            some = np.logical_or.reduce([kinds["left", r] for r in results])
            left.append(table_of_left(w, lie, np.flatnonzero(some)))
            picked.append({k: pick(w, at, kinds[k], k[0] == "on") for k in ink_kinds(known)})
            log(f"  sheetlets {c}")
        del S
        give_back()
    total = lambda rows: {k: sum(r[k] for r in rows) for k in rows[0]} if rows else None
    joined = lambda rows: (
        {k: [np.concatenate(v) for v in zip(*(r[k] for r in rows))] for k in rows[0]} if rows else None
    )
    return dict(
        map={r: area_map(r, *v) for r, v in joined(numbers).items()},
        planes=(min(p[0] for p in planes), max(p[1] for p in planes)) if planes else None,
        surface=total(surface),
        other=[np.concatenate(v) for v in zip(*other)] if other else None,
        places=total(places),
        cm2=total(cm2),
        left=np.concatenate(left) if left else None,
        picked=joined(picked),
    )


def ink_kinds(known):
    """The sheets that are compared in the ink prediction: on a turn of every published result, and left out."""
    both = ["both"] if len(known) > 1 else []
    return [("on", (both or known)[0]), *(("left", r) for r in known + both)]


def pick(w, at, q, many):
    """Position, outward normal and turn of sheetlets, every 10th where there are many."""
    i = np.flatnonzero(q)[:: 10 if many else 1]
    return w["pos"][i], w["nrm"][i], at[i]


# ------------------------------------------------------------------ the public ink prediction
def ink_profiles(volume, sets, log=lambda t: None):
    """Mean of an ink prediction (0-255) at DEPTHS along the outward normal for every set of sheetlets (positions,
    normals, ..), each sampled at 5 x 5 places. The volume is read once, in blocks of 512 x 512 x 128 voxels."""
    from zarrs import Array

    ink, size, reach = Array(*volume.rsplit("/", 1), threads=4, keep_mb=100), np.array([128, 512, 512]), 18
    pos, nrm = (np.concatenate([s[i] for s in sets]).astype(np.float32) for i in (0, 1))
    kind = np.repeat(np.arange(len(sets)), [len(s[0]) for s in sets])
    u = np.stack([0 * nrm[:, 0], -nrm[:, 2], nrm[:, 1]], 1)  # two directions along the sheet
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-6)
    v = np.cross(nrm, u)
    s, t, d = (k.ravel()[:, None].astype(np.float32) for k in np.meshgrid(SIDE, SIDE, DEPTHS, indexing="ij"))
    depth = np.tile(np.arange(len(DEPTHS)), len(SIDE) ** 2)
    total, count = np.zeros((2, len(sets) * len(DEPTHS)))
    lo, hi = (pos.min(0) - reach) // size * size, pos.max(0) + reach
    for y in np.arange(lo[1], hi[1], size[1]):
        for x in np.arange(lo[2], hi[2], size[2]):
            for z in np.arange(lo[0], hi[0], size[0]):  # last, so that a chunk is fetched once for its two halves
                corner = np.array([z, y, x]).astype(int)
                q = np.flatnonzero(((pos > corner - reach) & (pos < corner + size + reach)).all(1))
                if not len(q):
                    continue
                block = ink[tuple(slice(a, a + n) for a, n in zip(corner, size))]
                for i in np.array_split(q, len(q) // 4000 + 1):
                    p = pos[i, None] + s * u[i, None] + t * v[i, None] + d * nrm[i, None]
                    p = np.rint(p).astype(np.int32) - corner
                    ok = ((p >= 0) & (p < block.shape)).all(-1)
                    key = (kind[i, None] * len(DEPTHS) + depth)[ok]
                    total += np.bincount(key, block[tuple(p[ok].T)], len(total))
                    count += np.bincount(key, minlength=len(total))
            log(f"  ink prediction: blocks at y {y:.0f} x {x:.0f}")
    return (total / np.maximum(count, 1)).reshape(len(sets), -1)


# ------------------------------------------------------------------ tables
NAMES = dict(newest="the newest result", july="the July strips", both="both", ours="our surfaces")


def pct(x):
    return f"{100 * x:.1f} %"


def head(r):
    return NAMES[r].removeprefix("the ")


def turns_of(k):
    """Text and ends of a row of the tables."""
    a, b = 10 * k + 10, min(10 * k + 19, TURNS["newest"][1] - 1)
    return f"turns {a:03d}-{b:03d}", [a, b]


def shares(cm2):
    """The score of an area that is given by difference (columns of area_map)."""
    numbered = max(cm2[:-1].sum(), 1e-9)
    return dict(
        published_cm2=cm2.sum(),
        numbered=cm2[:-1].sum() / max(cm2.sum(), 1e-9),
        same=cm2[MOST] / numbered,
        one_off=(cm2[MOST - 1] + cm2[MOST + 1]) / numbered,
        commonest=int(cm2[:-1].argmax()) - MOST,
    )


def number_table(L, which, A):
    """Prints and returns how our numbers agree with those of a published result: all, by 10 turns, by height."""
    rows = {"all": [("all", {}, A.sum((0, 1)))], "by_turn": [], "by_height": []}
    for k, a in enumerate(np.add.reduceat(A.sum(0), np.arange(0, A.shape[1], 10 * PARTS))):
        rows["by_turn"].append((turns_of(k)[0], dict(turns=turns_of(k)[1]), a))
    cut = np.linspace(0, len(A), max(round(len(A) * CELL_MM / 5), 1) + 1).round().astype(int)
    for a, b in zip(cut, cut[1:]):
        mm = [round(L.z0 * L.voxel_um / 1000 + CELL_MM * int(k), 1) for k in (a, b)]
        if A[a:b].any():
            rows["by_height"].append(("{:.0f} to {:.0f} mm".format(*mm), dict(mm=mm), A[a:b].sum((0, 1))))
    print(f"\nOur numbers against {NAMES[which]}, w{TURNS[which][0]:03d} to w{TURNS[which][1] - 1:03d}")
    print("                     cm2   with a number of ours   same number   one off   commonest difference")
    for text, r, a in sum(rows.values(), []):
        r.update(shares(a))
        off = f"{r['commonest']:+d}" if r["commonest"] else "0"
        print(
            f"  {text:16s} {r['published_cm2']:6.0f} {pct(r['numbered']):>23s} {pct(r['same']):>13s}"
            f" {pct(r['one_off']):>9s} {off:>22s}"
        )
    by_turn, by_height = ([r for _, r, _ in rows[k]] for k in ("by_turn", "by_height"))
    return dict(all=rows["all"][0][1], by_turn=by_turn, by_height=by_height)


def step_table(which, count):
    """Prints and returns the steps of our numbers from one published turn to the next, from count_places."""
    print(f"\nFrom one turn of {NAMES[which]} to the next, where a window of the run holds a sheet on both")
    print("                    places   nothing else between:   a sheet between that is left out:")
    print("                                 ours rise by one     share of places   ours rise by two")
    out = []
    for k in [None, *np.flatnonzero(count[:, 0])]:
        n, alone, by_one, left, one, by_two = (float(v) for v in (count.sum(0) if k is None else count[k]))
        r = dict(places=n, alone=alone, rise_by_one=by_one / max(alone, 1), left_out=left / max(n, 1))
        r.update(over_left_out=one, rise_by_two=by_two / max(one, 1))
        text = "all"
        if k is not None:
            text, r["turns"] = turns_of(int(k))
        share = [pct(r[c]) for c in ("rise_by_one", "left_out", "rise_by_two")]
        print(f"  {text:16s} {n:7.0f} {share[0]:>23s} {share[1]:>19s} {share[2]:>18s}")
        out.append(r)
    return dict(all=out[0], by_turn=out[1:])


def other_table(key, cm2, low=-2, high=5):
    """Prints and returns how the numbers of the newest result differ from those of July at the same places."""
    row, d = key // WIDE, key % WIDE + NONE
    heads = [f"<= {low}", *("same" if k == 0 else f"{k:+d}" for k in range(low + 1, high)), f">= +{high}"]
    print("\nNumber in the newest result minus number in July, at places where both have a surface")
    print("                   July cm2   both there   " + "".join(f"{t:>9s}" for t in heads))
    out, there = [], d != NONE
    for k in [*range((TURNS["july"][1] - 10) // 10), None]:
        q = row == k if k is not None else row >= 0
        a, v = cm2[q].sum(dtype=float), np.bincount(
            np.clip(d[q & there], low, high) - low, cm2[q & there], high - low + 1
        )
        r = dict(
            july_cm2=a, both=v.sum() / max(a, 1e-9), difference=dict(zip(heads, (v / max(v.sum(), 1e-9)).round(4)))
        )
        text = "all"
        if k is not None:
            text, r["turns"] = turns_of(k)
        out.append(r)
        print(
            f"  {text:16s} {a:8.1f} {pct(r['both']):>12s}   "
            + "".join(f"{pct(x):>9s}" for x in r["difference"].values())
        )
    return dict(all=out[-1], by_turn=out[:-1])


def left_table(cm2, surface, first):
    """Prints and returns how much of the detected sheet lies on the turns of each result, and between two of them."""
    names, rows = [k[1] for k in cm2 if k[0] == "left" and len(k) == 2], []
    print("\nDetected sheets and the turns of each result, cm2 (about: from the count of sheetlets)")
    print("  on: on one of its turns.   out: left out, between two neighbouring turns and on none")
    print("                   detected   " + "   ".join(f"{head(r):>15s}" for r in names))
    print("                              " + "   ".join(f"{'on':>7s} {'out':>7s}" for r in names))
    for k in [*range(ROWS + 1), slice(None)]:
        r = {"_".join(key): float(np.sum(v[k])) for key, v in cm2.items() if len(key) < 3}
        text = "all" if isinstance(k, slice) else "elsewhere"
        if text != "all" and k < ROWS:
            text, r["turns"] = turns_of(k)
        print(f"  {text:16s} {r['detected']:8.0f}   ", end="")
        print("   ".join(f"{r['on_' + n]:7.0f} {r['left_' + n]:7.1f}" for n in names))
        rows.append(r)
    print(
        "  surface in all              " + "   ".join(f"{surface.get(n, np.nan):15.0f}" for n in names if n in surface)
    )
    print(f"  Turns by {NAMES[first]}, where it has one near; elsewhere: no published turn near.")
    shared = {}
    for key, v in cm2.items():
        if len(key) == 3:
            shared.setdefault(key[1], {})[key[2]] = float(v.sum() / max(cm2[key[:2]].sum(), 1e-9))
    for r, others in shared.items():
        text = ", ".join(f"{pct(x)} on {NAMES[o]}" for o, x in others.items())
        print(f"  Of the sheets left out by {NAMES[r]} lie: {text}")
    return dict(all=rows[-1], by_turn=rows[:ROWS], elsewhere=rows[ROWS], surface=surface, left_out_lies_on=shared)


def ink_table(L, volume, picked, log=lambda t: None):
    """Prints and returns the depth profiles of an ink prediction by groups of turns."""
    if volume in INK:
        volume = f"{SCROLL}/representations/predictions/ink-3d/{SCAN}-ink3d-{INK[volume]}"
    rows, sets = [(g, k) for g in GROUPS for k in picked], []
    for (a, b), k in rows:
        q = (picked[k][2] >= a) & (picked[k][2] < b)
        sets.append([v[q] for v in picked[k]])
    profile, out = ink_profiles(volume, sets, log), []
    print(f"\n{os.path.basename(os.path.dirname(volume))}")
    print(f"mean (0-255) at depths along the outward normal of the sheets, in voxels of {L.voxel_um:.1f} um")
    print(" " * 45 + "".join(f"{d:4d}" for d in DEPTHS))
    for ((a, b), (kind, r)), s, v in zip(rows, sets, profile):
        text = "on a turn of " + NAMES[r] if kind == "on" else "left out by " + NAMES[r]
        print(f"  w{a:03d}-{b - 1:03d} {text:29s}{len(s[0]):6d}" + "".join(f"{x:4.0f}" for x in v))
        out.append(dict(turns=[a, b - 1], sheets=f"{kind} {r}", sheetlets=len(s[0]), mean=v.round(2).tolist()))
    return dict(volume=volume, depth_um=(DEPTHS * L.voxel_um).round(1).tolist(), profiles=out)


def write_left(L, left, results, path):
    """The table of the sheets that are left out as csv; positions in level-0 voxels."""
    ratio = 2**L.scan_level
    with open(path, "w") as f:
        f.write("z,y,x,support" + "".join(f",{r},{r}_turn,{r}_um_inside,{r}_um_outside" for r in results) + "\n")
        for v in (v for k in range(0, len(left), 10**5) for v in left[k : k + 10**5].tolist()):  # saves memory
            line = [f"{ratio * x + (ratio - 1) / 2:.1f}" for x in v[:3]] + [f"{v[3]:.2f}"]
            for state, turn, inside, outside in zip(*(v[k::4] for k in range(4, 8))):
                line += [("neither", "on", "between")[int(state)], f"{turn:.0f}" if state else ""]
                line += [f"{inside:.0f}", f"{outside:.0f}"] if state == 2 else ["", ""]
            f.write(",".join(line) + "\n")


# ------------------------------------------------------------------ picture
def draw(L, maps, path):
    """Map of the differences, one panel per published result: published turn across, height down. 2400 pixels wide,
    meant to be shown at half this size. A cell has the colour that covers most of its published area."""
    import cv2

    rgb = lambda *text: [tuple(int(t[i : i + 2], 16) for i in (4, 2, 0)) for t in text]  # to the order of OpenCV
    few, right, many = rgb("004d40", "00806a", "00b894"), rgb("257de0"), rgb("f47230", "c2410c", "7a2208")
    colours, ink, soft, line = [*few, *right, *many, *rgb("dedede")], *rgb("191919", "666666", "c2c2c2")
    rows = max(len(A) for A in maps.values())
    left, top, tall, gap = 96, 208, min(max(round(700 / rows), 1), 4), 150

    def write(text, x, y, size=26, colour=soft, at=0.0):  # at: 0 left, 0.5 middle, 1 right end at x
        if hasattr(cv2, "FontFace"):  # since OpenCV 5
            font = cv2.FontFace("uni")
            wide = cv2.getTextSize((0, 0), text, (0, 0), font, size)[2]
            cv2.putText(image, text, (int(x - at * wide), int(y)), colour, font, size)
        else:
            wide = cv2.getTextSize(text, 0, size / 32, 2)[0][0]
            cv2.putText(image, text, (int(x - at * wide), int(y)), 0, size / 32, colour, 2, cv2.LINE_AA)
        return int(x + (1 - at) * wide)

    image = np.full((top + len(maps) * (rows * tall + gap) - 20, 2400, 3), 255, np.uint8)
    title = "two published results" if len(maps) > 1 else "a published result"
    write(f"Scroll 1: our turn numbers against {title}", left, 52, 40, ink)
    x = write("Ours minus published:", left, 109) + 24
    names = ("-3 or less", "-2", "-1", "same", "+1", "+2", "+3 or more", "no number of ours")
    for colour, text in zip(colours, names):
        cv2.rectangle(image, (x, 86), (x + 44, 112), colour, -1)
        x = write(text, x + 56, 109) + 44
    for i, (which, A) in enumerate(maps.items()):
        y0, (first, end) = top + i * (rows * tall + gap), TURNS[which]
        groups = np.split(A, [MOST - 2, MOST - 1, MOST, MOST + 1, MOST + 2, MOST + 3, 2 * MOST + 1], axis=2)
        area = np.stack([g.sum(2) for g in groups], 2)
        near = ni.uniform_filter1d(area, 3, axis=0)  # for single cells between two rows of the mesh
        area = np.where(area.sum(2, keepdims=True) > 0, area, near)
        cell = np.array(colours, np.uint8)[area.argmax(2)]
        cell[area.sum(2) == 0] = 255
        cell = cv2.resize(cell, None, fx=2, fy=tall, interpolation=cv2.INTER_NEAREST)
        image[y0 : y0 + len(cell), left : left + cell.shape[1]] = cell
        r = shares(A.sum((0, 1)))
        text = f"{head(which).capitalize()}, w{first:03d} to w{end - 1:03d}: a number of ours on {pct(r['numbered'])}"
        write(f"{text} of the area, {pct(r['same'])} of this the same", left, y0 - 20, 28, ink)
        for t in range(first, end, 10):
            x = left + 2 * PARTS * (t - first)
            cv2.line(image, (x, y0 + len(cell)), (x, y0 + len(cell) + 10), line, 2)
            write(f"w{t:03d}", x, y0 + len(cell) + 38, at=0.5 if t > first else 0)
        low, step = L.z0 * L.voxel_um / 1000, 10 if tall > 1 else 20
        for mm in range(int(np.ceil(low / step)) * step, int(low + len(A) * CELL_MM) + 1, step):
            y = y0 + int((mm - low) / CELL_MM * tall)
            cv2.line(image, (left - 10, y), (left, y), line, 2)
            write(str(mm), left - 16, y + 9, at=1)
        write("mm", left - 16, y0 + 9, at=1)
    text = "Across: published turn from the core outward, all drawn equally wide. Down: height in the scan. "
    text += "One constant is free for all turns together."
    write(text, left, y0 + len(cell) + 84)
    cv2.imwrite(path, image, [cv2.IMWRITE_PNG_COMPRESSION, 9])


# ------------------------------------------------------------------
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("run"), a.add_argument("--reference", choices=("newest", "july", "both"), default="both")
    a.add_argument("--surfaces"), a.add_argument("--json"), a.add_argument("--figure"), a.add_argument("--missed")
    a.add_argument("--ink", nargs="?", const="april"), a.add_argument("--cache", default=CACHE), a.add_argument(
        "--save"
    )
    o = a.parse_args()
    t0, log = time.time(), lambda t: print(t, file=sys.stderr, flush=True)
    L, run = C.open_labels(o.run), o.run.rstrip("/")
    if (L.scroll, L.volume) != (SCROLL, SCAN):
        sys.exit(f"the published results lie on scan {SCAN} of {SCROLL}, this run on {L.volume} of {L.scroll}")
    known = ["newest", "july"] if o.reference == "both" else [o.reference]
    if o.save:
        for r in known:
            save_windings(L, r, o.cache, f"{o.save}/{r}")
        return
    R = evaluate(L, run, known, o.cache, o.surfaces, log)
    print(f"{SCROLL}, planes {L.z0:.0f}-{L.z1:.0f} ({(L.z1 - L.z0) * L.voxel_um / 1000:.1f} mm)")
    out = dict(test="paris4", scroll=SCROLL, volume=SCAN, run=os.path.abspath(run), z=[L.z0, L.z1], voxel_um=L.voxel_um)
    for r in known:
        out[r] = number_table(L, r, R["map"][r])
        if R["places"]:
            out[r]["steps"] = step_table(r, R["places"][r])
    out["shared_z"] = R["planes"]
    if R["planes"] and R["planes"][1] - R["planes"][0] < L.z1 - L.z0 - 1:
        print(
            "\nBelow: only planes {:.0f}-{:.0f}, where all published results used have a surface".format(*R["planes"])
        )
    if R["other"]:
        out["newest_minus_july"] = other_table(*R["other"])
    if R["cm2"]:
        out["detected_sheets"] = left_table(R["cm2"], R["surface"], known[0])
        if o.missed:
            write_left(L, R["left"], [*known, *(["ours"] if o.surfaces else [])], o.missed)
    if o.figure:
        draw(L, R["map"], o.figure)

    def save():
        if o.json:
            with open(o.json, "w") as f:
                json.dump(out, f, indent=1, default=float)

    save()  # the ink prediction is a long download, so everything else is saved before
    if o.ink and R["cm2"]:
        out["ink"] = ink_table(L, o.ink, R["picked"], log)
        save()
    print(f"  {time.time() - t0:.0f} s, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB")


if __name__ == "__main__":
    main()
