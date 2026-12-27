"""The wrong-wrap rate as HerculeX defines it, in own code, so that their published control records can be read beside
ours.

Read from github.com/adambetka2/HerculeX: calibrate/unwrap/sheet_wrap_score.c (hx_wrap_classify, hx_wrap_modal) and, for
the way the reference is built, the earlier Python version of the same tools (calibration/unwrap/sheet_wrap_truth.py,
mesh_reference.py, sheet_wrap_score.py; release of November 2026, whose records are records/surface/wrap-study-*.json).

Their rule
- Reference vertices: the published meshes thinned to about 150 um, with a continuous winding W = unwrapped angle / 2 pi
  over each connected part of a mesh. The mesh NAMES are not used.
- Two mesh parts that lie within 40 um along the normal (160 um sideways) on at least 1000 vertex pairs, on 20 % of the
  smaller part, and agree on one whole-turn offset for 95 % of those pairs, share one winding frame ("group").
  Of coinciding vertices only the bigger part's are kept. A vertex with another sheet of its group, or an unlinked mesh,
  within 80 um along the normal is "unjudged".
- A vertex takes the detected sheet point nearest along the normal (within 40 um, 160 um sideways) that belongs to a
  piece of the size class. None: "missing".
- offset = round(W - winding of that point). The most common offset of each (piece, group) is right, any other is wrong.
- wrong rate = wrong / (right + wrong), in three size classes: all pieces, pieces >= 1 cm2 ("usable"), >= 4 cm2
  ("window").

What the rule cannot see: a piece that changes from one published mesh to the next gets a fresh offset for the next
mesh, unless the two meshes happen to be linked. Numbers are therefore kinder than one offset for the whole scroll.
"""

from collections import deque

import numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import common as C

NORMAL_UM, SIDE_UM, VERTEX_UM, USABLE_MM2, WINDOW_MM2, BLOB_MM2 = 40.0, 160.0, 150.0, 100.0, 400.0, 16.0
LINK_PAIRS, LINK_SHARE, LINK_AGREE = 1000, 0.2, 0.95
REACH = 4.0  # least distance (voxels) bridged between points of one piece; follows C.grain


# ---------------------------------------------------------------- reference
def on_sheet_pairs(p, n, q, tree, depth, side, k, batch=50_000):
    reach, a, b = float(np.hypot(depth, side)), [], []
    for s in range(0, len(p), batch):
        d, j = tree.query(p[s : s + batch], k=k, distance_upper_bound=reach)
        r, c = np.nonzero(np.isfinite(d))
        j = j[r, c]
        v = q[j] - p[s : s + batch][r]
        h = np.abs((v * n[s : s + batch][r]).sum(1))
        ok = (h <= depth) & (np.sqrt(np.maximum((v**2).sum(1) - h**2, 0)) <= side)
        a.append(r[ok] + s)
        b.append(j[ok])
    return np.concatenate(a), np.concatenate(b)


def build_reference(wraps, voxel_um, z0, z1):
    """Vertices with frame, winding, duplicates removed and ambiguous ones flagged; meshes taken over z0 <= z < z1."""
    P, N, W, U, M, RC = [], [], [], [], [], []
    units = 0
    for i, w in enumerate(wraps):
        step_um = np.nanmedian(np.linalg.norm(np.diff(w.grid, axis=1), axis=-1)) * voxel_um
        t = max(1, int(round(VERTEX_UM / step_um)))
        g, ok, phi, part = w.grid[::t, ::t], w.ok[::t, ::t], w.phi[::t, ::t], w.part[::t, ::t]
        du, dv = np.full_like(g, np.nan), np.full_like(g, np.nan)
        with np.errstate(invalid="ignore"):
            f = g[:, 1:] - g[:, :-1]
            du[:, 1:-1] = np.where(
                np.isfinite(f[:, 1:] + f[:, :-1]),
                (f[:, 1:] + f[:, :-1]) / 2,
                np.where(np.isfinite(f[:, 1:]), f[:, 1:], f[:, :-1]),
            )
            du[:, 0], du[:, -1] = f[:, 0], f[:, -1]
            f = g[1:] - g[:-1]
            dv[1:-1] = np.where(
                np.isfinite(f[1:] + f[:-1]), (f[1:] + f[:-1]) / 2, np.where(np.isfinite(f[1:]), f[1:], f[:-1])
            )
            dv[0], dv[-1] = f[0], f[-1]
            n = np.cross(du, dv)
            l = np.linalg.norm(n, axis=-1)
            keep = ok & np.isfinite(l) & (l > 0) & (g[..., 0] >= z0) & (g[..., 0] < z1)
        if keep.sum() < 50:
            continue
        P.append(g[keep])
        N.append(n[keep] / l[keep][:, None])
        W.append(phi[keep])
        _, u = np.unique(part[keep], return_inverse=True)
        U.append(u + units)
        units += u.max() + 1
        M.append(np.full(keep.sum(), i))
        RC.append(np.argwhere(keep))
    p, n, wnd, unit, mesh = (
        np.concatenate(P).astype(float),
        np.concatenate(N),
        np.concatenate(W),
        np.concatenate(U),
        np.concatenate(M),
    )
    rc = np.concatenate(RC)
    depth, side = NORMAL_UM / voxel_um, SIDE_UM / voxel_um
    tree = cKDTree(p)
    a, b = on_sheet_pairs(p, n, p, tree, depth, side, 12)
    x = unit[a] != unit[b]
    a, b = a[x], b[x]
    size = np.bincount(unit, minlength=units)
    links = {}
    if len(a):
        step = np.round(wnd[a] - wnd[b]).astype(int)
        key = unit[a].astype(np.int64) * units + unit[b]
        for k in np.unique(key):
            q = key == k
            v, c = np.unique(step[q], return_counts=True)
            ua, ub = int(k // units), int(k % units)
            if (
                q.sum() >= LINK_PAIRS
                and q.sum() >= LINK_SHARE * min(size[ua], size[ub])
                and c.max() / q.sum() >= LINK_AGREE
            ):
                links.setdefault(ua, []).append((ub, int(v[c.argmax()])))
    rank = np.argsort(-size, kind="stable")
    order = np.empty(units, int)
    order[rank] = np.arange(units)
    duplicate = np.zeros(len(p), bool)
    duplicate[a[order[unit[b]] < order[unit[a]]]] = True
    group, offset, g = np.full(units, -1), np.zeros(units, int), 0
    for s in rank:
        if group[s] >= 0:
            continue
        group[s], queue = g, deque([s])
        while queue:
            u = queue.popleft()
            for v, d in links.get(u, []):  # W[u] - W[v] = d  ->  offset[v] = offset[u] + d
                if group[v] < 0:
                    group[v], offset[v] = g, offset[u] + d
                    queue.append(v)
        g += 1
    frame, level = group[unit], wnd + offset[unit]
    a, b = on_sheet_pairs(p, n, p, tree, 2 * depth, side, 16)
    h = np.abs(((p[b] - p[a]) * n[a]).sum(1))
    other = ((frame[a] == frame[b]) & (np.abs(level[a] - level[b]) > 0.5)) | ((frame[a] != frame[b]) & (h > depth))
    unclear = np.zeros(len(p), bool)
    unclear[a[other]] = True
    k = ~duplicate
    return dict(
        p=p[k],
        n=n[k],
        level=level[k],
        group=frame[k],
        unclear=unclear[k],
        mesh=mesh[k],
        rc=rc[k],
        groups=g,
        links=sum(len(v) for v in links.values()) // 2,
        vertex_mm2=(VERTEX_UM / 1000) ** 2,
    )


# ---------------------------------------------------------------- pieces of our labelling
@njit
def _pieces(p, u, v, n, sheet, cell, reach, depth, dot, start, items, dims, ci):
    parent = np.arange(len(p))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(p)):
        cz, cy, cx = ci[i]
        for z in range(max(0, cz - 1), min(dims[0], cz + 2)):
            for y in range(max(0, cy - 1), min(dims[1], cy + 2)):
                for x in range(max(0, cx - 1), min(dims[2], cx + 2)):
                    k = (z * dims[1] + y) * dims[2] + x
                    for q in range(start[k], start[k + 1]):
                        j = items[q]
                        if j <= i:
                            continue
                        a, b, c = p[j, 0] - p[i, 0], p[j, 1] - p[i, 1], p[j, 2] - p[i, 2]
                        d2 = a * a + b * b + c * c
                        if d2 > reach * reach:
                            continue
                        s = sheet[i]
                        if v[i] < 0 <= v[j] and u[i] > 0:  # the step passes the numbering cut
                            s += sheet[-1]
                        elif v[j] < 0 <= v[i] and u[i] > 0:
                            s -= sheet[-1]
                        if s != sheet[j]:
                            continue
                        if abs(n[i, 0] * n[j, 0] + n[i, 1] * n[j, 1] + n[i, 2] * n[j, 2]) < dot:
                            continue
                        if abs(a * n[i, 0] + b * n[i, 1] + c * n[i, 2]) > depth:
                            continue
                        ri, rj = find(i), find(j)
                        if ri != rj:
                            parent[max(ri, rj)] = min(ri, rj)
    for i in range(len(p)):
        parent[i] = find(i)
    return parent


def pieces_of(pos, nrm, lab, cut, reach, depth=1.75, dot=0.7):
    """Connected single-sheet pieces: points closer than `reach` with parallel normals, no step along the normal, and
    one label (after the cut rule)."""
    if not len(pos):
        return np.zeros(0, np.int64)
    lo = pos.min(0)
    c = ((pos - lo) // reach).astype(np.int32)
    dims = c.max(0).astype(np.int64) + 1
    key = (c[:, 0] * dims[1] + c[:, 1]) * dims[2] + c[:, 2]
    items = np.argsort(key, kind="stable")
    start = np.r_[0, np.cumsum(np.bincount(key, minlength=int(dims.prod())))]
    u, v = cut.uv(pos[:, 0], pos[:, 1], pos[:, 2])
    root = _pieces(
        pos.astype(np.float64),
        u,
        v,
        nrm,
        np.r_[lab.astype(np.int64), cut.chirality],
        reach,
        reach,
        depth,
        dot,
        start,
        items,
        dims,
        c,
    )
    return np.unique(root, return_inverse=True)[1]


def cell_area(pos, nrm, lab, piece, voxel_um, count, cell):
    """mm2 per piece: every cell a piece passes counts cell^2 / (|nx| + |ny| + |nz|), as in HerculeX. Their cells have
    6 voxels; for thinned labels they grow with the distance between the points. Turns of one piece count apart."""
    if not len(pos):
        return np.zeros(count)
    c = (pos // cell).astype(np.int64)
    c -= c.min(0)
    d = c.max(0) + 1
    turn = lab.astype(np.int64) - int(lab.min())
    key = (((piece.astype(np.int64) * (turn.max() + 1) + turn) * d[0] + c[:, 0]) * d[1] + c[:, 1]) * d[2] + c[:, 2]
    _, first = np.unique(key, return_index=True)
    spread = np.maximum(np.abs(nrm[first]).sum(1), 1.0)
    return np.bincount(piece[first], weights=(cell * voxel_um / 1000) ** 2 / spread, minlength=count)


class Claim:
    """Our labels as pieces over a band of any height, read slab by slab. `source(a, b)` gives position, normal, label
    and row number of the points with a <= z < b. Slabs overlap; pieces are joined through the shared points, so the
    result is that of one connected-component run over the whole band. Slab borders are multiples of the area cell."""

    def __init__(self, source, z0, z1, cut, voxel_um, one_piece=False, slab=60):
        self.source, self.cut, self.voxel_um = source, cut, voxel_um
        mid = (z0 + z1) / 2
        self.reach = max(REACH, C.grain(*source(mid - 24, mid + 24)[:3]))
        cell = 6.0 * max(1.0, np.ceil(self.reach / REACH - 0.25))  # 6, 12, 18 ..
        slab = np.ceil(slab / cell) * cell
        self.pad = int(np.ceil(max(self.reach, np.hypot(NORMAL_UM, SIDE_UM) / voxel_um)))
        self.lo, self.hi = z0 - self.pad, z1 + self.pad
        edges = np.arange(np.floor(self.lo / slab) * slab, self.hi, slab)
        self.slabs = [(a, a + slab) for a in edges]
        self.piece, self.area = [], np.zeros(1)
        if one_piece:
            for a, b in self.slabs:
                pos, nrm, lab, row = self.read(a, b)
                own = (pos[:, 0] >= a) & (pos[:, 0] < b)
                self.area += cell_area(pos[own], nrm[own], lab[own], np.zeros(own.sum(), int), voxel_um, 1, cell)
                self.piece.append(np.zeros(len(pos), np.int32))
            return
        used, links, areas, last = 0, [], [], None
        for a, b in self.slabs:
            pos, nrm, lab, row = self.read(a, b)
            piece = pieces_of(pos, nrm, lab, cut, self.reach) + used
            top = int(piece.max()) + 1 if len(piece) else used
            own = (pos[:, 0] >= a) & (pos[:, 0] < b)
            areas.append(cell_area(pos[own], nrm[own], lab[own], piece[own] - used, voxel_um, top - used, cell))
            if last is not None and len(piece):
                _, i, j = np.intersect1d(last[0], row, assume_unique=True, return_indices=True)
                links.append(np.unique(np.stack([last[1][i], piece[j]], 1), axis=0))
            tail = pos[:, 0] >= b - self.pad
            last, used = (row[tail], piece[tail]), top
            self.piece.append(piece.astype(np.int32))
        e = np.concatenate(links) if links else np.zeros((0, 2), int)
        n, name = connected_components(
            coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(used, used)), directed=False
        )
        self.piece = [name[p].astype(np.int32) for p in self.piece]
        self.area = np.bincount(name, weights=np.concatenate(areas), minlength=n)

    def read(self, a, b):
        return self.source(max(a - self.pad, self.lo), min(b + self.pad, self.hi))


# ---------------------------------------------------------------- the rule
def classify(ref, claim, floors, candidates=48, batch=40_000):
    """Per size class: 0 right, 1 wrong, 2 missing, 3 unjudged for every reference vertex."""
    voxel_um, cut = claim.voxel_um, claim.cut
    depth, side = NORMAL_UM / voxel_um, SIDE_UM / voxel_um
    n = len(ref["p"])
    label = np.full((len(floors), n), 2, np.int8)
    taken, delta = np.full((len(floors), n), -1, np.int64), np.zeros((len(floors), n), np.int32)
    for (a, b), piece in zip(claim.slabs, claim.piece):
        here = np.flatnonzero((ref["p"][:, 0] >= a) & (ref["p"][:, 0] < b))
        if not len(here) or not len(piece):
            continue
        pos, _, lab, _ = claim.read(a, b)
        winding = (cut.chirality * lab + cut.turn(pos[:, 0], pos[:, 1], pos[:, 2])).astype(np.float32)
        tree, before = None, None
        for c, floor in enumerate(floors):
            use = np.flatnonzero(claim.area[piece] >= floor)
            if not len(use):
                continue
            if before is None or len(use) != before:  # classes are nested
                tree, before = cKDTree(pos[use]), len(use)
            k = min(candidates, len(use))
            for s in range(0, len(here), batch):
                v = here[s : s + batch]
                p, nrm = ref["p"][v], ref["n"][v]
                d, j = tree.query(p, k=k, distance_upper_bound=float(np.hypot(depth, side)))
                d, j = d.reshape(len(p), k), j.reshape(len(p), k)
                ok = np.isfinite(d)
                jj = use[np.where(ok, j, 0)]
                w = pos[jj] - p[:, None]
                h = np.abs((w * nrm[:, None]).sum(-1))
                ok &= (h <= depth) & (np.maximum((w**2).sum(-1) - h**2, 0) <= side**2)
                best, r = np.where(ok, h, np.inf).argmin(1), np.arange(len(p))
                hit, node = ok[r, best], jj[r, best]
                taken[c, v] = np.where(hit, piece[node], -1)
                delta[c, v] = np.where(hit, np.round(ref["level"][v] - winding[node]), 0)
                label[c, v] = np.where(hit, 3, 2)
    for c in range(len(floors)):
        judged = np.flatnonzero((label[c] == 3) & ~ref["unclear"])
        if len(judged):
            key = taken[c, judged] * (int(ref["group"].max()) + 1) + ref["group"][judged]
            order = np.lexsort((delta[c, judged], key))
            kk, dd = key[order], delta[c, judged][order]
            s = np.flatnonzero(np.r_[True, (np.diff(kk) != 0) | (np.diff(dd) != 0)])
            count = np.diff(np.r_[s, len(kk)])
            o = np.lexsort((-count, kk[s]))  # most votes first; the smaller offset wins a tie
            first = np.r_[True, np.diff(kk[s][o]) != 0]
            name, mode = kk[s][o][first], dd[s][o][first]
            label[c, judged] = np.where(delta[c, judged] == mode[np.searchsorted(name, key)], 0, 1)
    return label


def blob_share(ref, label):
    """Share of judged vertices that are wrong and lie in wrong patches of at least 16 mm2 on their mesh's grid."""
    from scipy import ndimage as ni

    total, least = 0, BLOB_MM2 / ref["vertex_mm2"]
    for m in np.unique(ref["mesh"][label == 1]):
        q = ref["mesh"] == m
        rc = ref["rc"][q]
        g = np.zeros(rc.max(0) + 2, bool)
        g[rc[:, 0], rc[:, 1]] = label[q] == 1
        parts, n = ni.label(g, structure=np.ones((3, 3)))
        c = np.bincount(parts.ravel())[1:]
        total += int(c[c >= least].sum())
    return total / max(int((label < 2).sum()), 1)


def in_memory(pos, nrm, lab):
    """The source of a Claim for points held in arrays."""

    def read(a, b):
        i = np.flatnonzero((pos[:, 0] >= a) & (pos[:, 0] < b))
        return pos[i], nrm[i], lab[i], i

    return read


def score(ref, source, z0, z1, cut, voxel_um, one_piece=False):
    """Their three rows for our labels. one_piece: the whole labelling counts as a single piece (our actual claim)."""
    claim = Claim(source, z0, z1, cut, voxel_um, one_piece)
    floors = [0.0] if one_piece else [0.0, USABLE_MM2, WINDOW_MM2]
    out = {}
    for name, floor, label in zip(("all", "usable", "window"), floors, classify(ref, claim, floors)):
        n, right, wrong = len(label), int((label == 0).sum()), int((label == 1).sum())
        big = claim.area >= floor
        out[name] = dict(
            right=right / n,
            wrong=wrong / n,
            missing=float((label == 2).mean()),
            unjudged=float((label == 3).mean()),
            wrong_rate=wrong / max(right + wrong, 1),
            blob_wrong_rate=blob_share(ref, label),
            claimed_cm2=float(claim.area[big].sum() / 100),
            pieces=int(big.sum()),
        )
    out.update(largest_cm2=float(claim.area.max() / 100), link_um=round(claim.reach * voxel_um, 1))
    return out


def report(h):
    p = lambda x: f"{100 * x:.1f}%"
    print(
        f"  (c) HerculeX's rule, planes {h['z'][0]:.0f}-{h['z'][1]:.0f}: {h['vertices']} mesh vertices in {h['frames']}"
        f" frames, {h['links']} mesh links"
    )
    print("                                       wrong rate    right    wrong   missing  unjudged   pieces   area cm2")
    for k, t in (("pieces", "our connected sheets"), ("whole", "all labels as one piece")):
        for c, u in (
            (("all", "any size"), ("usable", ">= 1 cm2"), ("window", ">= 4 cm2")) if k == "pieces" else (("all", ""),)
        ):
            r = h[k][c]
            print(
                f"      {t:23s} {u:9s} {p(r['wrong_rate']):>8s} {p(r['right']):>8s} {p(r['wrong']):>8s} "
                f" {p(r['missing']):>8s}  {p(r['unjudged']):>8s}   {r['pieces']:6d}   {r['claimed_cm2']:8.1f}"
            )
    print(
        f"      largest connected sheet {h['pieces']['largest_cm2']:.1f} cm2; points up to {h['pieces']['link_um']:.0f}"
        " um apart are linked"
    )
