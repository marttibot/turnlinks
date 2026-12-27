"""Reference surfaces (patches, segments) laid on a label file of any length, band of planes by band of planes.

Refs   holds the samples of all reference pieces, sorted by height. `lay` finds for every sample the label of the
       detected sheet under it, and on some samples (probes) the distance to the next detected sheets and the reference
       pieces that lie above it, with the number of detected sheets in between.
Field  holds the labelled points of one band.
Memory follows the band and the number of reference samples, not the length of the file.
"""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import common as C

NONE = -(10**6)
FAR = 24.0  # voxels searched for the next sheet
NEAR, WIDE = 0.7, 6.0  # pieces on top of each other: this many sheet spacings apart


class Field:
    """The labelled points of a band of planes."""

    def __init__(self, L, z0, z1, rng, step=1):
        self.L, self.cut = L, L.cut
        self.pos, self.nrm, self.lab = L.points(z0, z1, step)
        self.ok = len(self.pos) > 500
        if not self.ok:
            return
        self.tree = cKDTree(self.pos, leafsize=24, balanced_tree=False)
        self.grain = C.grain(self.pos, self.nrm, self.lab)
        self.side = C.side_reach(self.grain, L.voxel_um)
        i = rng.choice(len(self.pos), min(600, len(self.pos)), replace=False)
        g = self.next_sheets(self.pos[i], self.nrm[i])
        self.spacing = float(np.median(g[g < FAR])) if (g < FAR).any() else FAR / 3

    def _on_ray(self, i, p, n):
        """Heights at which the tangent planes of the points `i` cross the ray p + h n, nearby parallel points only."""
        v, m = self.pos[i] - p, self.nrm[i]
        c = m @ n
        h = v @ n
        q = (np.abs(c) > 0.6) & ((v**2).sum(1) - h**2 <= self.side**2)
        return (v[q] * m[q]).sum(1) / c[q]

    def next_sheets(self, p, n):
        """Distance to the next detected sheet inward and outward of each point (voxels, FAR = none seen)."""
        out = np.full((len(p), 2), FAR)
        for i, j in enumerate(self.tree.query_ball_point(p, FAR)):
            if len(j):
                h = self._on_ray(np.asarray(j), p[i], n[i])
                for k, s in enumerate((-1, 1)):
                    q = h[h * s > 3.0] * s
                    if len(q):
                        out[i, k] = min(q.min(), FAR)
        return out

    def sheets_between(self, p, n, h):
        """How many detected sheets apart are the sheet at p and the one at p + h n (nan: one of them is not
        detected)."""
        out, tol = np.full(len(p), np.nan), 0.35 * self.spacing
        for i in range(len(p)):
            j = self.tree.query_ball_point(p[i] + 0.5 * h[i] * n[i], 0.5 * h[i] + self.side + 1)
            if len(j):
                x = np.sort(self._on_ray(np.asarray(j), p[i], n[i]))
                x = x[(x > -tol) & (x < h[i] + tol)]
                if len(x):
                    part = np.r_[0, np.cumsum(np.diff(x) > 2.0)]
                    c = np.bincount(part, weights=x) / np.bincount(part)
                    a, b = np.abs(c).argmin(), np.abs(c - h[i]).argmin()
                    if abs(c[a]) <= tol and abs(c[b] - h[i]) <= tol:
                        out[i] = b - a
        return out


def bands(L, pad, most=4_000_000, per_plane=15_000):
    """(planes per band, thinning step). Dense files are thinned to about `per_plane` points per plane, at most 4 times
    (which changes no score by more than 0.2 points), and a band with its margins then holds at most `most` points."""
    per = L.count / max(L.z1 - L.z0, 1.0)
    step = int(np.clip(round(per / per_plane), 1, 4))
    return float(np.clip(most / max(per / step, 1.0) - 2 * pad, 16, 160)), step


class Refs:
    def __init__(self, cut, voxel_um, scale, spacing=5.0):
        """scale: label voxels per scan voxel of the meshes. spacing: distance of the samples in label voxels."""
        self.cut, self.voxel_um, self.scale, self.spacing = cut, voxel_um, scale, spacing
        self.pieces, self.parts = [], []

    def add(self, source, name, grid, z0=-np.inf, z1=np.inf, least_cm2=0.02, tile=None):
        """Adds every connected part of a mesh as one piece. tile: side of the cells (label voxels) that get their own
        sheet spacing and registration; None = the whole piece is one cell."""
        node = np.nanmedian(np.linalg.norm(np.diff(grid, axis=1), axis=-1)) * self.scale
        k = max(1, int(round(self.spacing / node))) if np.isfinite(node) and node > 0 else 1
        g = grid[::k, ::k]
        if np.isfinite(g[..., 0]).sum() < 12:
            return 0
        w = C.Wrap(0, name, g, self.cut, self.scale)
        s = w.sample(self.cut, z0, z1, self.spacing)
        if s is None:
            return 0
        mm2 = s["area"].astype(np.float64) * (self.voxel_um / 1000) ** 2
        area, n = np.bincount(s["part"], weights=mm2), 0
        for q in np.flatnonzero(area >= 100 * least_cm2):
            m = np.flatnonzero(s["part"] == q)
            number = len(self.pieces)
            t = max(1, int(round(tile / (node * k)))) if tile else 10**6
            r, c = (s["row"][m] // t).astype(int), (s["col"][m] // t).astype(int)
            mid = m[np.argmin(((s["pos"][m] - np.median(s["pos"][m], 0)) ** 2).sum(1))]
            self.pieces.append(
                dict(
                    source=source,
                    name=name,
                    part=int(q),
                    cm2=area[q] / 100,
                    centre=s["pos"][mid].astype(float),
                    centre_turns=int(s["turns"][mid]),
                    phi=(float(s["phi"][m].min()), float(s["phi"][m].max())),
                    z=(float(s["pos"][m, 0].min()), float(s["pos"][m, 0].max())),
                )
            )
            self.parts.append(
                dict(
                    pos=s["pos"][m],
                    nrm=s["nrm"][m],
                    turns=s["turns"][m].astype(np.int16),
                    phi=s["phi"][m].astype(np.float32),
                    mm2=mm2[m].astype(np.float32),
                    piece=np.full(len(m), number, np.int32),
                    row=r.astype(np.int32),
                    col=c.astype(np.int32),
                    gr=s["gr"][m],
                    gc=s["gc"][m],
                )
            )
            n += 1
        return n

    def finish(self, probes=25, seed=0):
        """Sorts the samples by height and picks the probes (about `probes` per cell)."""
        for k in self.parts[0] if self.parts else ():
            setattr(self, k, np.concatenate([p[k] for p in self.parts]))
        self.parts = None
        if not self.pieces:
            return self
        o = np.argsort(self.pos[:, 0], kind="stable")
        for k in ("pos", "nrm", "turns", "phi", "mm2", "piece", "row", "col", "gr", "gc"):
            setattr(self, k, getattr(self, k)[o])
        key = (self.piece.astype(np.int64) * 10**4 + self.row) * 10**4 + self.col
        self.cell_key, self.cell = np.unique(key, return_inverse=True)
        self.cell_piece = (self.cell_key // 10**8).astype(int)
        n = np.bincount(self.cell)
        self.probe = np.random.default_rng(seed).random(len(self.cell)) < probes / n[self.cell]
        return self

    def lay(self, L, stack=True, seed=0, log=lambda t: None):
        """Fills here (label under each sample, on its own side of the cut), off (distance along the normal), gap
        (probes) and stacked = (lower sample, upper sample, distance, detected sheets apart)."""
        n, rng = len(self.pos), np.random.default_rng(seed)
        self.here, self.off = np.full(n, NONE, np.int32), np.full(n, np.nan, np.float32)
        self.gap, self.width = np.full(n, np.nan, np.float32), np.full(n, np.nan, np.float32)
        z, pad, pile = self.pos[:, 0], 26.0, []
        step, thin = bands(L, pad)
        for a in np.arange(L.z0, L.z1, step):
            i0, i1 = np.searchsorted(z, (a, min(a + step, L.z1)))
            if i1 <= i0:
                continue
            F = Field(L, a - pad, a + step + pad, rng, thin)
            if not F.ok:
                continue
            s = slice(i0, i1)
            j, off = C.match(self.pos[s], self.nrm[s], F.tree, F.pos, F.nrm, 0.5 * F.spacing, F.side)
            hit = np.flatnonzero(j >= 0)
            self.here[i0 + hit] = F.lab[j[hit]] - self.cut.chirality * self.cut.crossings(
                self.pos[s][hit].astype(float), F.pos[j[hit]].astype(float)
            )
            self.off[s], self.width[s] = off, F.spacing
            q = i0 + np.flatnonzero(self.probe[s])
            self.gap[q] = F.next_sheets(self.pos[q], self.nrm[q]).min(1)
            if stack and len(q):
                pile.append(self._stacked(F, q, np.searchsorted(z, a - 45), np.searchsorted(z, a + step + 45)))
            log(f"  planes {a:.0f}-{a + step:.0f}: {i1 - i0} samples, {len(F.pos) / 1e6:.1f} M points")
        self.stacked = np.concatenate(pile) if pile else np.zeros((0, 4))
        # spacing of each cell, tolerance of half a spacing, and the number of the unrolled sheet
        o = np.isfinite(self.gap)
        self.cell_gap = _median(self.cell[o], self.gap[o], len(self.cell_key))
        whole = _median(self.piece[o], self.gap[o], len(self.pieces))
        self.cell_gap = np.where(np.isfinite(self.cell_gap), self.cell_gap, whole[self.cell_piece])
        local = np.fmin(self.cell_gap[self.cell], self.width)
        self.hit = (self.here > NONE) & (np.abs(self.off) <= 0.5 * local)
        self.on = self.hit & (np.abs(self.off) <= 0.2 * local)
        self.flat = np.where(self.hit, self.here - self.cut.chirality * self.turns, NONE)
        self.seen = np.isfinite(self.width)  # samples inside the planes of the label file
        return self

    def follow(self, use=None, least_cm2=0.01):
        """Cuts every piece into stretches that lie on one and the same detected sheet. Where a mesh drifts from one
        sheet to the next, the distance `off` to the sheet under it jumps by a whole spacing between neighbouring
        samples; along one sheet it changes smoothly. Only positions of detected points are used, never their labels: a
        change of number inside a stretch is an error of the labels, one between two stretches can be a slide of the
        mesh. Sets stretch (-1: none or smaller than `least_cm2`)."""
        n, use = len(self.pos), self.hit if use is None else use & self.hit
        width = np.fmin(self.cell_gap[self.cell], self.width)
        key = (self.piece.astype(np.int64) << 40) | (self.gr.astype(np.int64) << 20) | self.gc.astype(np.int64)
        order = np.argsort(key)
        k, a, b = key[order], [], []
        for step in (1, 1 << 20):  # next column, next row of the sample grid
            j = np.searchsorted(k, k + step)
            ok = (j < n) & (k[np.minimum(j, n - 1)] == k + step)
            i, j = order[ok], order[j[ok]]
            ok = use[i] & use[j]
            i, j = i[ok], j[ok]
            ok = np.abs(self.off[j] - self.off[i]) <= 0.35 * np.fmin(width[i], width[j])
            a.append(i[ok])
            b.append(j[ok])
        a, b = np.concatenate(a), np.concatenate(b)
        _, name = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(n, n)), directed=False)
        area = np.bincount(name, weights=self.mm2 * use) / 100
        self.stretch = np.where(use & (area[name] >= least_cm2), name, -1)
        return self

    def stretch_numbers(self):
        """Per stretch: piece, commonest number, its share, area in cm2; and for every sample whether it is on that
        number."""
        q = np.flatnonzero(self.stretch >= 0)
        on = np.zeros(len(self.pos), bool)
        if not len(q):
            return np.zeros(0, int), np.zeros(0, int), np.zeros(0), np.zeros(0), on
        w = self.mm2[q].astype(float) / 100
        mode, g, m, s = C.grouped_mode(self.stretch[q], self.flat[q], w)
        on[q] = self.flat[q] == mode
        first = np.unique(self.stretch[q], return_index=True)[1]
        return self.piece[q[first]], m, s, np.bincount(np.searchsorted(g, self.stretch[q]), weights=w), on

    def _stacked(self, F, i, r0, r1):
        """Rays from the samples i outward to other pieces that lie NEAR-WIDE sheet spacings above."""
        p, n, s = self.pos[i], self.nrm[i], F.spacing
        T = cKDTree(self.pos[r0:r1])
        found = []
        for t in np.arange(NEAR * s, WIDE * s + 1, 2.0):
            d, j = T.query(p + n * t, k=min(6, r1 - r0), distance_upper_bound=0.75 * self.spacing + 1.5)
            r, c = np.nonzero(np.isfinite(d.reshape(len(p), -1)))
            j = r0 + j.reshape(len(p), -1)[r, c]
            other = self.piece[j] != self.piece[i[r]]
            r, j = r[other], j[other]
            m = self.nrm[j]
            c = (m * n[r]).sum(1)
            h = ((self.pos[j] - p[r]) * m).sum(1) / np.where(np.abs(c) > 0.6, c, np.nan)
            side = np.linalg.norm(p[r] + n[r] * h[:, None] - self.pos[j], axis=1)
            q = (side <= 0.75 * self.spacing) & (h >= NEAR * s) & (h <= WIDE * s)
            found.append(np.column_stack([r[q], j[q], h[q], side[q]]))
        f = np.concatenate(found)
        if not len(f):
            return np.zeros((0, 4))
        f = f[np.lexsort((f[:, 3], self.piece[f[:, 1].astype(int)], f[:, 0]))]  # one crossing per ray and piece
        key = f[:, 0] * 10**7 + self.piece[f[:, 1].astype(int)]
        f = f[np.r_[True, np.diff(key) != 0]]
        r = f[:, 0].astype(int)
        return np.column_stack([i[r], f[:, 1], f[:, 2], F.sheets_between(p[r], n[r], f[:, 2])])

    # ------------------------------------------------------------ summaries
    def main_numbers(self, use=None):
        """Per piece: commonest number (by area), its share, area judged, area seen; over the samples `use`."""
        use = self.hit if use is None else use & self.hit
        n, w = len(self.pieces), self.mm2.astype(float) / 100
        seen, judged = np.bincount(self.piece, weights=w * self.seen, minlength=n), np.bincount(
            self.piece[use], weights=w[use], minlength=n
        )
        number, share = np.full(n, NONE), np.zeros(n)
        if use.any():
            _, g, m, s = C.grouped_mode(self.piece[use], self.flat[use], w[use] + 1e-12)
            number[g], share[g] = m, s
        return number, share, judged, seen

    def stack_table(self):
        """Rays between stacked pieces: lower and upper sample, distance in sheet spacings, detected sheets apart, step
        of our numbers (nan: no label)."""
        if not len(self.stacked):
            return None
        a, b = self.stacked[:, 0].astype(int), self.stacked[:, 1].astype(int)
        ok = self.hit[a] & self.hit[b]
        d = (
            self.here[b]
            - self.here[a]
            - self.cut.chirality * self.cut.crossings(self.pos[a].astype(float), self.pos[b].astype(float))
        )
        return dict(
            a=a, b=b, h=self.stacked[:, 2] / self.width[a], sheets=self.stacked[:, 3], step=np.where(ok, d, np.nan)
        )


def _median(group, value, n):
    """Median of value per group 0..n-1, nan where a group is empty."""
    out = np.full(n, np.nan)
    o = np.lexsort((value, group))
    g, v = group[o], value[o]
    s = np.flatnonzero(np.r_[True, np.diff(g) != 0]) if len(g) else np.zeros(0, int)
    c = np.diff(np.r_[s, len(g)])
    if len(s):
        out[g[s]] = (v[s + (c - 1) // 2] + v[s + c // 2]) / 2
    return out


def stack_report(T, near, wide):
    """Prints and returns the test of pieces on top of each other. Every pair of pieces has one vote: its commonest
    result."""
    S, title = T.stack_table(), f"  pieces on top of each other, {near:g}-{wide:g} sheet spacings apart"
    if S is None:
        print(title + ": none")
        return None
    r = (S["h"] >= near) & (S["h"] < wide)
    q = r & np.isfinite(S["step"])
    n = len(T.pieces)
    key = T.piece[S["a"]].astype(np.int64) * n + T.piece[S["b"]]
    if not q.any():
        print(title + f": {len(np.unique(key[r]))} pairs, none with labels on both")
        return None
    key, step, sheets, a = key[q], S["step"][q].astype(int), S["sheets"][q], S["a"][q]
    one = lambda v: np.ones(len(v))
    _, k, m, _ = C.grouped_mode(key, step, one(key))
    share = lambda c: float(np.mean(c)) if len(c) else None
    out = dict(
        pairs=len(k),
        rays=int(len(key)),
        pairs_same=share(m == 0),
        rays_same=share(step == 0),
        pairs_reversed=share(m < 0),
        rays_reversed=share(step < 0),
    )
    f = np.isfinite(sheets) & (sheets >= 1)
    e = (step - np.nan_to_num(sheets)).astype(int)
    out.update(counted=int(f.sum()), equal=share(e[f] == 0), smaller=share(e[f] < 0), larger=share(e[f] > 0))
    print(title + f": {out['pairs']} pairs with labels on both ({out['rays']} rays)")
    print(
        f"    same number (bad) {100 * out['pairs_same']:.2f} % of the pairs, {100 * out['rays_same']:.2f} % of the"
        f" rays; falling outward (bad) {100 * out['pairs_reversed']:.2f} % / {100 * out['rays_reversed']:.2f} %"
    )
    if f.any():
        _, _, m2, _ = C.grouped_mode(key[f], e[f], one(key[f]))
        out["pairs_equal"] = share(m2 == 0)
        print(
            f"    step = detected sheets between them on {100 * out['equal']:.1f} % of {out['counted']} rays,"
            f" {100 * out['pairs_equal']:.1f} % of the pairs; smaller on {100 * out['smaller']:.1f} % of the rays"
            f" (sheets merged), larger on {100 * out['larger']:.1f} % (numbers skipped)"
        )
    first = {int(v): i for i, v in list(enumerate(key))[::-1]}
    out["bad"] = [
        dict(
            lower=T.pieces[int(v // n)]["name"],
            upper=T.pieces[int(v % n)]["name"],
            step=int(s),
            at=np.round(T.pos[a[first[int(v)]]], 0).astype(int).tolist(),
        )
        for v, s in zip(k, m)
        if s <= 0
    ][:200]
    return out
