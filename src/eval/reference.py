"""The published wraps as a numbered reference: area samples, expected labels, corrections and zones."""

import json

import numpy as np

import common as C
import traces as R


def turn_labels(wraps, chirality):
    """({index of a wrap: label it has on turn 0 of its own angle}, direction).

    Published wraps are successive stretches of one spiral, each about one turn long: the end of a wrap overlaps the
    start of the next one (0.0-0.25 turns). So the number of whole turns between two consecutive wraps follows from
    where they start and end, and the label a published trace implies is base + chirality * (whole turns walked on it).
    Wrap numbers are used for the order only. They are not turn counts: PHerc0139 w050 is a piece of 0.45 turns that
    completes the turn begun by w049, so from w051 on the numbers run one ahead of the turns. That is no tracing error.
    direction = +1 when the numbers grow outward."""
    order = sorted(range(len(wraps)), key=lambda i: wraps[i].number)
    ends = []
    for i in order:  # first and last angle of every grid row, against its height
        w = wraps[i]
        r = w.ok.sum(1) > 4
        f = np.where(w.ok, w.phi, np.nan)[r]
        z = np.nanmedian(np.where(w.ok, w.grid[..., 0], np.nan)[r], axis=1)
        o = np.argsort(z)
        ends.append((z[o], np.nanmin(f, 1)[o], np.nanmax(f, 1)[o]))
    radius = [
        np.nanmean(np.hypot(w.grid[..., 1] - np.nanmean(w.grid[..., 1]), w.grid[..., 2] - np.nanmean(w.grid[..., 2])))
        for w in wraps
    ]
    numbers = [w.number for w in wraps]
    direction = 1 if len(wraps) < 2 or np.corrcoef(numbers, radius)[0, 1] >= 0 else -1
    along = direction * chirality  # +1: the next wrap goes on at growing angle
    base = {order[0]: direction * numbers[order[0]]}
    for (i, (z, s, e)), (j, (z2, s2, e2)) in zip(zip(order, ends), zip(order[1:], ends[1:])):
        q = (z >= z2[0]) & (z <= z2[-1])
        n = along
        if q.any():
            if along > 0:  # start of the next wrap + n = end of this one - overlap
                n = np.ceil(e[q] - np.interp(z[q], z2, s2) - 0.6)
            else:  # end of the next wrap + n = start of this one + overlap
                n = np.floor(s[q] - np.interp(z[q], z2, e2) + 0.6)
            v, c = np.unique(n.astype(int), return_counts=True)
            n = int(v[c.argmax()])
        missing = numbers[j] - numbers[i] - 1  # numbers without a mesh count one turn each
        base[j] = base[i] + chirality * (n + along * missing)
    return base, direction


class Corrections:
    """How many sheets off its number each tile of each trace runs, judged by the surface prediction. Reads the .npz of a run or
    the compact .json shipped in data/ (per wrap and slab: runs of tiles, "first-last=correction")."""

    def __init__(self, path):
        if path.endswith(".json"):
            with open(path) as f:
                d = json.load(f)
            self.tile, self.slab, rows = d["tile_columns"], d["slab"], []
            self.volume, self.level = d["volume"], d["level"]
            for w, slabs in d["wraps"].items():
                for z, text in slabs.items():
                    for run in text.split():
                        span, v = run.split("=")
                        a, _, b = span.partition("-")
                        t = np.arange(int(a), int(b or a) + 1)
                        rows.append(
                            np.column_stack(
                                [np.full(len(t), int(z)), np.full(len(t), int(w)), t, np.full(len(t), int(v))]
                            )
                        )
            z, w, t, v = np.concatenate(rows).T
        else:
            d = np.load(path)
            self.tile, self.slab = int(d["tile_columns"]), int(d["slab"])
            self.volume, self.level = str(d["volume"]), int(d["level"])
            z, w, t, v = d["rows"][:, [0, 1, 2, 5]].astype(np.int64).T
        self.z0s = np.unique(z).astype(int)
        key = z.astype(np.int64) * 10**7 + w * 10**4 + t
        o = np.argsort(key)
        self.key, self.value = key[o], v[o].astype(np.int32)

    def at(self, z, wrap, col):
        """(correction, known) for samples."""
        i = np.clip(np.searchsorted(self.z0s, z, "right") - 1, 0, len(self.z0s) - 1)
        slab = self.z0s[i]
        # planes just outside the checked range take the nearest slab
        near = (z >= slab - self.slab // 2) & (z < slab + self.slab + self.slab // 2)
        key = slab.astype(np.int64) * 10**7 + wrap.astype(np.int64) * 10**4 + (col // self.tile).astype(np.int64)
        j = np.clip(np.searchsorted(self.key, key), 0, len(self.key) - 1)
        ok = near & (self.key[j] == key)
        return np.where(ok, self.value[j], 0).astype(np.int32), ok


def irregular(wraps, base, direction):
    """{wrap number: turns by which the count departs from the numbering at this wrap}. One or two short pieces are
    normal; many entries, or entries above 1, mean that the core line or a mesh is wrong and the turn count must not be
    trusted.
    """
    o = sorted(range(len(wraps)), key=lambda i: wraps[i].number)
    d = {
        wraps[j].number: (base[j] - base[i]) * direction - (wraps[j].number - wraps[i].number) for i, j in zip(o, o[1:])
    }
    return {k: int(v) for k, v in d.items() if v}


class Reference:
    """Area samples of every wrap with the label that the published traces imply, see turn_labels (+ one free
    constant)."""

    def __init__(self, labels, wraps, z0, z1, spacing=4.0, corrections=None):
        self.labels, self.z0, self.z1 = labels, z0, z1
        base, direction = turn_labels(wraps, labels.cut.chirality)
        self.irregular = irregular(wraps, base, direction)
        inside = [i for i, w in enumerate(wraps) if ((w.grid[..., 0] >= z0) & (w.grid[..., 0] < z1)).any()]
        self.meshes, self.base = [wraps[i] for i in inside], [base[i] for i in inside]
        self.has_fix = False
        if spacing:
            self._fill(z0, z1, spacing, corrections)

    def band(self, z0, z1, spacing, corrections=None):
        """The same numbering, sampled in one band only; None where no wrap reaches it."""
        r = object.__new__(Reference)
        r.__dict__.update(self.__dict__)
        r.z0, r.z1 = z0, z1
        return r if r._fill(z0, z1, spacing, corrections) else None

    def _fill(self, z0, z1, spacing, corrections):
        cut, L = self.labels.cut, self.labels
        rows = []
        for i, w in enumerate(self.meshes):
            s = w.sample(cut, z0, z1, spacing)
            if s is None or not len(s["pos"]):
                continue
            s["expected"] = (self.base[i] + cut.chirality * s["turns"]).astype(np.int32)
            s["wrap"], s["mesh"] = np.full(len(s["pos"]), w.number, np.int32), np.full(len(s["pos"]), i, np.int32)
            rows.append(s)
        if not rows:
            return False
        s = self.s = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
        s["mm2"] = s["area"].astype(np.float64) * (L.voxel_um / 1000) ** 2
        n = len(s["wrap"])
        s["fix"], s["known"], s["slipped"] = np.zeros(n, np.int32), np.zeros(n, bool), np.zeros(n, bool)
        self.has_fix = corrections is not None
        if self.has_fix:
            v, s["known"] = corrections.at(s["pos"][:, 0], s["wrap"], s["col"])
            s["fix"] = v
            usual, _, _, _ = C.grouped_mode(s["wrap"], s["fix"], s["mm2"] * s["known"] + 1e-12)
            s["slipped"] = (s["fix"] != usual) | ~s["known"]
        gap, self.spacing = self.neighbour_gap()
        self.half = 0.5 * np.minimum(gap, self.spacing)
        return True

    def neighbour_gap(self, planes=3):
        """Distance to the nearest other trace along the normal (voxels), per sample, and its median over the reference.
        Traces closer than 2.5 voxels are the same sheet and are skipped."""
        s = self.s
        out = np.full(len(s["wrap"]), np.nan, np.float32)
        got = {}
        for z in np.linspace(self.z0, self.z1, planes + 2)[1:-1]:
            lines = [R.slice_line(w.grid, w.ok, w.phi, float(z)) for w in self.meshes]
            keep = [i for i, l in enumerate(lines) if np.isfinite(l[:, 0]).sum() > 6]
            if not keep:
                continue
            top = max(np.nanmax(lines[i][:, :2]) for i in keep) + 80
            T = R.Traces([lines[i] for i in keep], (top, top), cell=16.0)
            for i in keep:
                l = lines[i]
                j = np.flatnonzero(np.isfinite(l[:, 0]))
                p, n, arc, _ = R.base_curve(l, 1.0, smooth=6.0, step=8.0)
                col = np.interp(arc, np.r_[0, np.cumsum(np.hypot(*np.diff(l[j, :2], axis=0).T))], j)
                g = np.full(len(p), np.inf)
                for side in (1, -1):
                    t, o, _ = T.cast(p, n * side, 60.0, 8)
                    g = np.minimum(g, np.where((o >= 0) & (t > 2.5), t, np.inf).min(1))
                got.setdefault(i, []).append((col, np.where(np.isfinite(g), g, np.nan)))
        every = np.concatenate([g for v in got.values() for _, g in v]) if got else np.array([np.nan])
        med = float(np.nanmedian(every)) if np.isfinite(every).any() else 9.0
        for i, v in got.items():
            c, g = np.concatenate([a for a, _ in v]), np.concatenate([b for _, b in v])
            ok = np.isfinite(g)
            m = s["mesh"] == i
            if ok.sum() > 3:
                o = np.argsort(c[ok])
                out[m] = np.interp(s["col"][m], c[ok][o], g[ok][o])
        return np.where(np.isfinite(out), out, med), med
