"""Shared pieces of the evaluation: label files, the numbering cut, published meshes, sampling and matching.

Written independently of the solver. Nothing here reads the solver's internals: the only solver product used is the
label file described in docs/INTERFACE.md.

Units. Positions are z, y, x in voxels of the label file's pyramid level ("half-res", about 17-19 um).
Published tifxyz meshes hold x, y, z in level-0 voxels, so they are divided by 2**level.
Winding angles are in turns: 0 on the numbering cut, growing towards +y (image y points down).
"""

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import numpy as np
from scipy.spatial import cKDTree

S3 = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.environ.get(
    "TL_EVAL_STORE", os.path.normpath(os.path.join(HERE, "..", "..", "cache", "eval"))
)  # downloads go here
MESH_CACHE = os.environ.get("TL_MESH_CACHE", os.path.join(STORE, "meshes"))
METADATA = os.environ.get("TL_METADATA", os.path.join(STORE, "metadata.json"))
WRAP_NAME = r"^w(\d+)_"


# ------------------------------------------------------------------ small io
def fetch(url, tries=5):
    """Bytes behind a URL, None when it does not exist."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                raise
        except Exception:
            if i == tries - 1:
                raise
        time.sleep(0.5 * 2**i)


def cached(url, path):
    """Local copy of a URL."""
    if not os.path.exists(path):
        raw = fetch(url)
        if raw is None:
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    return path


# ------------------------------------------------------------------ the numbering cut
class Cut:
    """The half-line on which the label numbering jumps (docs/INTERFACE.md and the exporter).

    It starts at the last core point of the plane and runs in the direction `cut_deg` (0 = +x, 90 = +y; image y points
    down). Following one sheet across it from its v < 0 side to its v >= 0 side changes the label by `chirality`.
    `core` holds either one polyline [[x, y], ...] for all planes or rows [z, x1, y1, x2, y2, ...], interpolated in z.
    """

    def __init__(self, meta):
        core = meta["core"]
        if all(len(c) == 2 for c in core):
            rows = [[0.0] + [float(v) for p in core for v in p]]
        elif all(len(c) % 2 == 1 and len(c) >= 3 for c in core):
            rows = sorted([float(v) for v in c] for c in core)
        else:
            raise ValueError("unknown core layout")
        self.z = np.array([r[0] for r in rows])
        self.ox, self.oy = np.array([r[-2] for r in rows]), np.array([r[-1] for r in rows])
        self.rows = rows
        self.angle = float(np.deg2rad(meta.get("cut_deg", 0)))
        self.chirality = int(meta["chirality"])

    def origin(self, z):
        """(y, x) where the cut starts in plane z."""
        return np.interp(z, self.z, self.oy), np.interp(z, self.z, self.ox)

    def outward(self, p):
        """Direction (y, x) away from the core for points p (z, y, x) of one small region: from the nearest point of the
        core line of the nearest row. (The core is a flat line; its end alone, where the cut starts, would mislead
        beside it.)
        """
        r = self.rows[int(np.abs(self.z - np.median(p[:, 0])).argmin())]
        c = np.array(r[1:], float).reshape(-1, 2)[:, ::-1]  # y, x
        q = p[:, 1:].astype(float)
        a, d = c[:-1], np.diff(c, axis=0)
        if not len(d):
            return q - c[0]
        t = np.clip(((q[:, None] - a) * d).sum(-1) / np.maximum((d**2).sum(-1), 1e-9), 0, 1)
        v = q[:, None] - (a + t[..., None] * d)
        return v[np.arange(len(q)), (v**2).sum(-1).argmin(1)]

    def uv(self, z, y, x):
        """Coordinates along the cut (u) and across it (v, >= 0 after the cut)."""
        oy, ox = self.origin(np.asarray(z, float))
        X, Y = np.asarray(x, float) - ox, np.asarray(y, float) - oy
        c, s = np.cos(self.angle), np.sin(self.angle)
        return c * X + s * Y, -s * X + c * Y

    def turn(self, z, y, x):
        """Angle about the start of the cut, in turns, in [0, 1): 0 on the cut, growing towards v > 0."""
        u, v = self.uv(z, y, x)
        return np.mod(np.arctan2(v, u) / (2 * np.pi), 1.0)

    def crossings(self, p, q):
        """+1 where the straight step p -> q (z, y, x) passes the cut towards v >= 0, -1 the other way, else 0."""
        up, vp = self.uv(p[..., 0], p[..., 1], p[..., 2])
        uq, vq = self.uv(q[..., 0], q[..., 1], q[..., 2])
        change = (vp >= 0) != (vq >= 0)
        t = np.where(change, -vp / np.where(vq == vp, 1, vq - vp), 0)
        return np.where(change & (up + t * (uq - up) >= 0), np.where(vq >= 0, 1, -1), 0).astype(np.int32)


# ------------------------------------------------------------------ label files
class Frame:
    """Scan, prediction and numbering cut of a label file (its .json) or of a solver configuration, without any
    labels."""

    def __init__(self, meta):
        if isinstance(meta, str):
            with open(meta) as f:
                meta = json.load(f)
        meta = dict(meta)
        meta.setdefault("volume", meta.get("ct", ""))  # names used by solver configurations
        meta.setdefault("cut_deg", meta.get("cut", 0) or 0)
        self.meta = meta
        self.cut = Cut(meta)
        self.level = int(meta.get("level", 1))  # pyramid level inside the prediction store
        m = re.search(r"-L(\d+)-", meta.get("surface", ""))  # as in src/vesdata.py
        self.base_level = int(m.group(1)) if m else 0  # scan level the prediction was made on
        self.scan_level = self.base_level + self.level  # label voxel = 2**scan_level scan voxels
        self.scroll = meta["scroll"]
        m = re.search(r"(\d{14})-([\d.]+)um", meta["volume"])
        self.volume = m.group(1) if m else None
        um = re.search(r"([\d.]+)um", os.path.basename(meta["volume"].rstrip("/")))
        um = meta.get("voxel_um") or (um and um.group(1))  # as in src/vesdata.py
        self.voxel_um = float(um) * 2**self.scan_level if um else None
        m = re.search(r"volumes/([^/]+?)(\.zarr)?/?$", meta["volume"])
        self.volume_name = m.group(1) if m else None


class Labels(Frame):
    """A solver label file `<base>.npy` + `<base>.json`."""

    def __init__(self, base):
        base = re.sub(r"\.(npy|json)$", "", base)
        with open(base + ".json") as f:
            meta = json.load(f)
        if "cut_deg" not in meta and not str(meta.get("cut_direction", "+x")).startswith("+x"):
            raise ValueError(f"unknown cut direction {meta['cut_direction']}")
        super().__init__(meta)
        a = np.load(base + ".npy", mmap_mode="r")
        if a.ndim != 2 or a.shape[1] < 7 or a.dtype != np.float32 or not a.flags.c_contiguous:
            raise ValueError("expected float32 [N, 8]: z, y, x, nz, ny, nx, label, coherence")
        self.width, self.count = a.shape[1], len(a)
        self.stores = [(base + ".npy", a.offset, self.count, 0)]  # file, offset of the data, rows, first row number
        self.z0 = float(meta["z0"])
        self.z1 = self.z0 + float(meta["nz"])

    def _read(self, file, offset, a, b):
        """Rows a..b of a store. Plain reads instead of a memory map, so that the memory in use is what it seems."""
        return np.fromfile(file, np.float32, (b - a) * self.width, offset=offset + 4 * self.width * a).reshape(
            -1, self.width
        )

    def _rows(self, q, file):
        return q[:, :3], q[:, 3:6], np.round(q[:, 6]).astype(np.int32)

    def _blocks(self, size=500_000):
        """Blocks of rows with their z range, so that a band of a very long file is found without reading all of it. The
        files are written in order of height, so 40 short samples per block and a margin of 6 planes are enough."""
        if not hasattr(self, "_index"):
            self._index = []
            for file, offset, n, first in self.stores:
                for a in range(0, n, size):
                    b = min(n, a + size)
                    z = np.concatenate(
                        [
                            self._read(file, offset, i, min(b, i + 60))[:, 0]
                            for i in np.unique(np.linspace(a, max(a, b - 60), 40).astype(int))
                        ]
                    )
                    self._index.append((file, offset, first, a, b, float(z.min()) - 6, float(z.max()) + 6))
        return self._index

    def points(self, z0=-np.inf, z1=np.inf, step=1, rows=False):
        """(positions, normals, labels) with z0 <= z < z1, every `step`th; with rows=True also their row numbers."""
        out = []
        for file, offset, first, a, b, lo, hi in self._blocks():
            if hi < z0 or lo >= z1:
                continue
            s = (-a) % step
            q = self._read(file, offset, a, b)[s::step]
            m = np.flatnonzero((q[:, 0] >= z0) & (q[:, 0] < z1))
            if len(m):
                out.append((*self._rows(q[m], file), first + a + s + step * m))
        if not out:
            out = [
                (
                    np.zeros((0, 3), np.float32),
                    np.zeros((0, 3), np.float32),
                    np.zeros(0, np.int32),
                    np.zeros(0, np.int64),
                )
            ]
        out = [np.concatenate(k) for k in zip(*out)]
        return out if rows else out[:3]


class RunLabels(Labels):
    """The folder of a finished solver run, read directly (what exportpts.py would write): run.json, solve.cfg,
    solve.json and per chunk .nd (points: z, y, x, nz, ny, nx, sheetlet, coherence), .sl (sheetlets) and .lab (number,
    orientation)."""

    def __init__(self, run):
        with open(f"{run}/run.json") as f:
            r = json.load(f)
        with open(f"{run}/solve.json") as f:
            chirality = json.load(f)["chirality"]
        with open(f"{run}/solve.cfg") as f:
            cfg = [l.split() for l in f if l.strip()]
        core = [[float(v) for v in l[1:]] for l in cfg if l[0] == "core"]
        cut = [float(l[1]) for l in cfg if l[0] == "cut"]
        Frame.__init__(
            self,
            dict(
                scroll=r["scroll"],
                volume=r["ct"],
                surface=r["surface"],
                level=r["level"],
                core=core,
                cut_deg=cut[0] if cut else 0.0,
                chirality=chirality,
                voxel_um=r.get("voxel_um"),
            ),
        )
        self.stores, self.count, self.width, self._kept = [], 0, 8, {}
        for c in r["chunks"]:
            n = os.path.getsize(f"{run}/{c}.nd") // 32
            self.stores.append((f"{run}/{c}.nd", 0, n, self.count))
            self.count += n
        i = self._blocks()
        z = np.concatenate([self._read(q[0], q[1], q[3], q[4])[:, 0] for q in (i[0], i[-1], i[max(-2, -len(i))])])
        self.z0, self.z1 = float(np.floor(z.min())), float(np.floor(z.max()) + 1)

    def _rows(self, q, file):
        store = file[:-3]
        if store not in self._kept:
            while len(self._kept) > 2:
                self._kept.pop(next(iter(self._kept)))
            s = np.fromfile(store + ".sl", np.float32).reshape(-1, 14)
            self._kept[store] = (
                s[:, 2:5].copy(),
                s[:, 5:8].copy(),
                np.fromfile(store + ".lab", np.int32).reshape(-1, 4)[:, :2].copy(),
            )
        centre, normal, lab = self._kept[store]
        i = q[:, 6].astype(np.int64)
        sign = np.sign((q[:, 3:6] * normal[i]).sum(1)) * lab[i, 1]
        sign[sign == 0] = 1
        # a point on the other side of the numbering cut than its sheetlet's centre takes the label of that side
        number = lab[i, 0] + self.cut.chirality * self.cut.crossings(centre[i], q[:, :3])
        return q[:, :3], (q[:, 3:6] * sign[:, None]).astype(np.float32), number.astype(np.int32)


def open_labels(path):
    """A label file or the folder of a solver run."""
    return RunLabels(path.rstrip("/")) if os.path.isdir(path) else Labels(path)


# ------------------------------------------------------------------ published meshes
def tifxyz(prefix, cache=MESH_CACHE):
    """(rows, cols, 3) z, y, x in level-0 voxels, NaN where a node is missing. `prefix`: local folder or bucket path."""
    import tifffile

    out = []
    for a in "zyx":
        if os.path.isdir(prefix):
            fn = os.path.join(prefix, a + ".tif")
        else:
            p = prefix.rstrip("/") + "/"
            fn = cached(
                (p if p.startswith("http") else S3 + p) + a + ".tif",
                os.path.join(cache, re.sub(r"^https?://", "", p).replace("/", "_") + a + ".tif"),
            )
            if fn is None:
                raise FileNotFoundError(prefix)
        out.append(tifffile.imread(fn).astype(np.float32))
    g = np.stack(out, -1)
    g[~((g > 0).all(-1) & np.isfinite(g).all(-1))] = np.nan
    return g


def catalogue(path=METADATA):
    """The public bucket's own list of scrolls, volumes and segments (75 MB, fetched once)."""
    with open(cached(S3 + "metadata.json", path)) as f:
        return json.load(f)["samples"]


def published_wraps(scroll, volume, name=WRAP_NAME, metadata=METADATA):
    """[(wrap number, segment name, bucket path)] of the meshes registered to a volume whose name matches."""
    index = os.path.join(HERE, "data", "published_wraps.json")
    if name == WRAP_NAME and os.path.exists(index):
        with open(index) as f:
            known = json.load(f).get(f"{scroll}/{volume}")
        if known is not None:
            return [(int(a), b, c) for a, b, c in known]
    out = []
    for seg in catalogue(metadata)[scroll]["segments"].values():
        m = re.search(name, seg.get("suffix") or "")
        paths = [
            o["path"]
            for d in seg["data"]
            if "tifxyz" in (d.get("type") or "")
            for o in d["origins"][:1]
            if f"-on-{volume}-" in o["path"]
        ]
        if m and paths:
            best = [p for p in paths if "-t2" in p] or paths
            out.append((int(m.group(1)), seg["suffix"], best[0]))
    return sorted(out)


def unwrap_angle(turn, ok):
    """Continuous angle (turns) over each connected part of a grid, and the part of every node (-1 where missing).

    Rows are unwrapped on their own; touching runs of neighbouring rows are then brought to the same whole turn.
    """
    rows, cols = turn.shape
    phi = np.full(turn.shape, np.nan)
    runs, by_row = [], [[] for _ in range(rows)]
    for r in range(rows):
        e = np.flatnonzero(np.diff(np.r_[0, ok[r].astype(np.int8), 0]))
        for s, t in zip(e[::2], e[1::2]):
            phi[r, s:t] = np.unwrap(turn[r, s:t], period=1.0)
            by_row[r].append(len(runs))
            runs.append((r, s, t))
    links = [[] for _ in runs]
    for r in range(rows - 1):
        for i in by_row[r]:
            for j in by_row[r + 1]:
                lo, hi = max(runs[i][1], runs[j][1]), min(runs[i][2], runs[j][2])
                if hi > lo:
                    k = int(np.round(np.median(phi[r, lo:hi] - phi[r + 1, lo:hi])))
                    links[i].append((j, k, hi - lo))
                    links[j].append((i, -k, hi - lo))
    part, shift = np.full(len(runs), -1), np.zeros(len(runs), int)
    n = 0
    for start in sorted(range(len(runs)), key=lambda i: runs[i][1] - runs[i][2]):
        if part[start] >= 0:
            continue
        part[start], stack = n, [start]
        while stack:  # widest contacts first
            i = stack.pop()
            for j, k, _ in sorted(links[i], key=lambda t: t[2]):
                if part[j] < 0:
                    part[j], shift[j] = n, shift[i] + k
                    stack.append(j)
        n += 1
    parts = np.full(turn.shape, -1)
    for i, (r, s, t) in enumerate(runs):
        phi[r, s:t] += shift[i]
        parts[r, s:t] = part[i]
    return phi, parts


class Wrap:
    """One published mesh in label-file voxels, rows roughly along z, with its continuous angle about the cut."""

    def __init__(self, number, name, grid, cut, scale):
        g = grid * scale
        ok = np.isfinite(g).all(-1)
        dz_r = np.nanmedian(np.abs(np.diff(g[..., 0], axis=0)))
        dz_c = np.nanmedian(np.abs(np.diff(g[..., 0], axis=1)))
        if dz_c > dz_r:
            g, ok = g.transpose(1, 0, 2), ok.T
        self.number, self.name, self.grid, self.ok = number, name, g, ok
        f = np.where(ok[..., None], g, 0)
        self.phi, self.part = unwrap_angle(cut.turn(f[..., 0], f[..., 1], f[..., 2]), ok)
        # one outward side for the whole mesh: the side facing away from the core on most of its area
        q = self.quads()
        n = np.cross(q["du"], q["dv"])
        away = (n[:, 1:] * cut.outward(q["mid"])).sum(1) if len(n) else np.zeros(1)
        self.sign = 1.0 if (away > 0).mean() >= 0.5 else -1.0

    def quads(self, z0=-np.inf, z1=np.inf):
        """Complete quads touching z0 <= z < z1: corner index and the bilinear patch's centre and tangents."""
        ok = self.ok[:-1, :-1] & self.ok[1:, :-1] & self.ok[:-1, 1:] & self.ok[1:, 1:]
        ok &= (self.part[:-1, :-1] == self.part[1:, 1:]) & (self.part[1:, :-1] == self.part[:-1, 1:])
        z = self.grid[..., 0]
        with np.errstate(invalid="ignore"):
            lo = np.fmin(np.fmin(z[:-1, :-1], z[1:, :-1]), np.fmin(z[:-1, 1:], z[1:, 1:]))
            hi = np.fmax(np.fmax(z[:-1, :-1], z[1:, :-1]), np.fmax(z[:-1, 1:], z[1:, 1:]))
            ok &= (hi >= z0) & (lo < z1)
        r, c = np.nonzero(ok)
        a, b, d, e = self.grid[r, c], self.grid[r, c + 1], self.grid[r + 1, c], self.grid[r + 1, c + 1]
        return dict(
            r=r, c=c, a=a, b=b, d=d, e=e, mid=(a + b + d + e) / 4, du=(b - a + e - d) / 2, dv=(d - a + e - b) / 2
        )

    def sample(self, cut, z0, z1, spacing):
        """Area samples about `spacing` voxels apart with z0 <= z < z1: position, outward normal, area (voxel^2),
        continuous angle (turns) and grid position."""
        q = self.quads(z0, z1)
        if not len(q["r"]):
            return None
        nu = max(1, int(np.round(np.median(np.linalg.norm(q["du"], axis=1)) / spacing)))
        nv = max(1, int(np.round(np.median(np.linalg.norm(q["dv"], axis=1)) / spacing)))
        u, v = np.meshgrid((np.arange(nu) + 0.5) / nu, (np.arange(nv) + 0.5) / nv, indexing="xy")
        u, v = u.ravel()[None, :, None], v.ravel()[None, :, None]
        a, b, d, e = (q[k][:, None, :] for k in "abde")
        p = a * (1 - u) * (1 - v) + b * u * (1 - v) + d * (1 - u) * v + e * u * v
        pu = (b - a) * (1 - v) + (e - d) * v
        pv = (d - a) * (1 - u) + (e - b) * u
        n = np.cross(pu, pv) * self.sign
        area = np.linalg.norm(n, axis=-1)
        r, c = q["r"], q["c"]
        f = lambda A: (
            A[r, c][:, None] * ((1 - u) * (1 - v))[..., 0]
            + A[r, c + 1][:, None] * (u * (1 - v))[..., 0]
            + A[r + 1, c][:, None] * ((1 - u) * v)[..., 0]
            + A[r + 1, c + 1][:, None] * (u * v)[..., 0]
        )
        phi = f(self.phi).ravel()
        p, n, area = p.reshape(-1, 3), n.reshape(-1, 3), area.ravel()
        keep = (p[:, 0] >= z0) & (p[:, 0] < z1) & (area > 0) & np.isfinite(phi)
        p, n, area, phi = p[keep], n[keep], area[keep], phi[keep]
        # the exact angle of the sample, on the whole turn that the grid gives
        t = cut.turn(p[:, 0], p[:, 1], p[:, 2])
        whole = np.round(phi - t)
        rows = (r[:, None] + v[0, :, 0][None]).ravel()[keep]
        cols = (c[:, None] + u[0, :, 0][None]).ravel()[keep]
        part = np.repeat(self.part[r, c], u.shape[1])[keep]
        gr = np.round(rows * nv - 0.5).astype(np.int32)  # the samples form a finer grid: its row, column
        gc = np.round(cols * nu - 0.5).astype(np.int32)
        return dict(
            part=part.astype(np.int32),
            gr=gr,
            gc=gc,
            pos=p.astype(np.float32),
            nrm=(n / area[:, None]).astype(np.float32),
            turns=whole.astype(np.int32),
            phi=(whole + t).astype(np.float64),
            area=(area / (nu * nv)).astype(np.float32),
            row=rows.astype(np.float32),
            col=cols.astype(np.float32),
        )


def load_wraps(scroll, volume, cut, level, name=WRAP_NAME):
    """Every published wrap of a volume as Wrap objects in label-file voxels."""
    return [Wrap(w, nm, tifxyz(p), cut, 1.0 / 2**level) for w, nm, p in published_wraps(scroll, volume, name)]


# ------------------------------------------------------------------ matching
def match(query, normal, tree, points, point_normals, depth, lateral, k=32, min_dot=0.5, batch=50_000):
    """For each query the labelled point nearest along the query's normal.

    A candidate must lie within `lateral` voxels sideways and `depth` voxels (scalar or per query) along the normal and
    have a normal within acos(min_dot). Returns its index (-1: none) and its signed offset along the normal.
    """
    depth = np.broadcast_to(np.asarray(depth, np.float32), len(query))
    index, offset = np.full(len(query), -1, np.int64), np.full(len(query), np.nan, np.float32)
    if not len(points):
        return index, offset
    k = min(k, len(points))
    for s in range(0, len(query), batch):
        q, n, d = query[s : s + batch], normal[s : s + batch], depth[s : s + batch]
        reach = float(np.hypot(d.max() if len(d) else 0, lateral))
        dist, j = tree.query(q, k=k, distance_upper_bound=reach)
        dist, j = dist.reshape(len(q), k), j.reshape(len(q), k)
        found = np.isfinite(dist)
        j = np.where(found, j, 0)
        v = points[j] - q[:, None, :]
        h = (v * n[:, None, :]).sum(-1)
        side2 = np.maximum((v**2).sum(-1) - h**2, 0)
        ok = found & (np.abs(h) <= d[:, None]) & (side2 <= lateral**2)
        if point_normals is not None:
            ok &= np.abs((point_normals[j] * n[:, None, :]).sum(-1)) >= min_dot
        cost = np.where(ok, np.abs(h), np.inf)
        b = cost.argmin(1)
        r = np.arange(len(q))
        hit = np.isfinite(cost[r, b])
        index[s : s + batch] = np.where(hit, j[r, b], -1)
        offset[s : s + batch] = np.where(hit, h[r, b], np.nan)
    return index, offset


def grain(pos, nrm, lab, places=24, k=8, seed=0):
    """Distance (voxels) within which a labelled point has eight others on its own sheet (same label, parallel normal,
    less than 1.75 voxels off its plane). About 4 for a full export, 8 at stride 4. Search distances follow it."""
    out = []
    for c in np.random.default_rng(seed).integers(0, max(len(pos), 1), places if len(pos) > k else 0):
        i = np.flatnonzero((np.abs(pos - pos[c]) < 44).all(1))
        p, n, l = pos[i], nrm[i], lab[i]
        q = np.flatnonzero((np.abs(p - pos[c]) < 12).all(1))[:150]
        d, j = cKDTree(p).query(p[q], k=min(200, len(i)), distance_upper_bound=30)
        ok = np.isfinite(d) & (d > 0)
        j = np.where(ok, j, 0)
        ok &= (l[j] == l[q][:, None]) & (np.abs((n[j] * n[q][:, None]).sum(-1)) > 0.7)
        ok &= np.abs(((p[j] - p[q][:, None]) * n[q][:, None]).sum(-1)) <= 1.75
        d = np.sort(np.where(ok, d, np.inf), axis=1)
        out.append(d[:, k - 1] if d.shape[1] >= k else np.full(len(q), np.inf))
    return float(min(np.median(np.concatenate(out)), 30.0)) if out else 4.0


def side_reach(g, voxel_um, least_um=75.0):
    """Sideways tolerance (voxels) of a match: 75 um, or more when the label file is thinned out."""
    return max(least_um / voxel_um, 0.8 * g)


# ------------------------------------------------------------------ weighted counting
def weighted_mode(value, weight):
    """(most common integer, its weight, total weight)."""
    if not len(value):
        return 0, 0.0, 0.0
    lo = int(value.min())
    c = np.bincount((value - lo).astype(np.int64), weights=weight)
    k = int(c.argmax())
    return lo + k, float(c[k]), float(c.sum())


def grouped_mode(group, value, weight):
    """Per group (integers) the most common value by weight. Returns (mode of each row's group, group ids, mode,
    share)."""
    g, inv = np.unique(group, return_inverse=True)
    lo, span = int(value.min()), int(value.max() - value.min()) + 1
    key = inv.astype(np.int64) * span + (value - lo)
    u, kinv = np.unique(key, return_inverse=True)
    w = np.bincount(kinv, weights=weight)
    ug, uv = u // span, u % span + lo
    order = np.lexsort((w, ug))
    last = np.r_[ug[order][1:] != ug[order][:-1], True]
    best = order[last]
    total = np.bincount(ug, weights=w)
    mode = uv[best]
    return mode[inv], g, mode, w[best] / total
