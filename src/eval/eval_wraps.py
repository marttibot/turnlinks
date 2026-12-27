"""Scores a label file against published wrap meshes.

Definitions (docs/EVALUATION.md has them in full)
- The published surface is cut into small samples; every share is weighted by area.
- Covered: a labelled point lies within half a sheet spacing along the mesh normal (75 um sideways, more for thinned
  label files, see common.side_reach). Half a spacing is half of the smaller of the local distance to the next published
  trace and the median distance.
- Residual: label, moved to the sample's side of the numbering cut, minus the label implied by the published wrap number
  and the turns walked along the mesh. A perfect labelling has one residual everywhere.
- (a) global: wrong = covered area whose residual is not the commonest one of the whole scroll.
- (b) per wrap: the same with the commonest residual of each published wrap.
- (c) per piece: HerculeX's rule (hxrule.py).
- Jumps: changes of the residual along the winding direction that hold for at least 1 mm on both sides, per metre
  walked.
With corrections (src/eval/data) (a) and (b) are also given without the stretches where a published trace has slipped off
its sheet, and against the corrected numbers. Scores against the numbers as published are always printed first.
"""

import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from reference import Reference

LATERAL_UM = 75.0
HOLD_MM = 1.0
NONE = -(10**6)


def match_labels(s, L, half, pos, nrm, lab, side):
    """Label of every reference sample on the sample's own side of the cut (NONE where there is none), and the
    offset."""
    if not len(pos):
        return np.full(len(s["pos"]), NONE, np.int32), np.full(len(s["pos"]), np.nan)
    j, off = C.match(s["pos"], s["nrm"], cKDTree(pos), pos, nrm, half, side)
    hit = j >= 0
    out = np.full(len(j), NONE, np.int32)
    out[hit] = lab[j[hit]] - L.cut.chirality * L.cut.crossings(s["pos"][hit].astype(float), pos[j[hit]].astype(float))
    return out, off


def walk(s, residual, covered, voxel_um, spacing_um):
    """(jumps, metres walked) along the grid rows of the meshes."""
    hold = max(1, int(round(HOLD_MM * 1000 / spacing_um)))
    row = np.round(s["row"] * 100).astype(np.int64)
    order = np.lexsort((s["col"], row, s["mesh"]))
    keep = order[covered[order]]
    if not len(keep):
        return 0, 0.0
    line = s["mesh"][keep].astype(np.int64) * 10**7 + row[keep]
    value, p = residual[keep], s["pos"][keep]
    step = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=1)] * voxel_um / 1e6
    new = np.r_[True, np.diff(line) != 0]
    step[new] = 0
    step[step > 5e-3] = 0  # gaps over 5 mm are not walked
    # runs of equal residual inside a line; short ones are dropped, then equal neighbours are one run
    c = np.flatnonzero(new | np.r_[True, np.diff(value) != 0])
    n = np.diff(np.r_[c, len(value)])
    c = c[n >= hold]
    jumps = int(((np.diff(line[c]) == 0) & (np.diff(value[c]) != 0)).sum())
    return jumps, float(step.sum())


class Tally:
    """Collects samples band by band and turns them into the shares."""

    def __init__(self, L, spacing, side):
        self.L, self.spacing, self.side, self.parts, self.irregular = L, spacing, side, [], {}
        self.walks = {"published": [0, 0.0], "without_slips": [0, 0.0], "corrected": [0, 0.0]}
        self.has_fix = False

    def add(self, ref, half, pos, nrm, lab):
        s = ref.s
        got, off = match_labels(s, self.L, half, pos, nrm, lab, self.side)
        self.has_fix = ref.has_fix
        part = dict(
            wrap=s["wrap"].astype(np.int16),
            mm2=s["mm2"].astype(np.float32),
            got=got,
            expected=s["expected"],
            fix=s["fix"].astype(np.int8),
            known=s["known"],
            tile=(s["col"] // 4).astype(np.int16),
            z=s["pos"][:, 0].astype(np.float32),
            y=s["pos"][:, 1].astype(np.float32),
            x=s["pos"][:, 2].astype(np.float32),
            phi=s["phi"].astype(np.float32),
            off=np.abs(off).astype(np.float32),
        )
        self.parts.append(part)
        um = self.spacing * self.L.voxel_um
        cov = got != NONE
        for k, e, u in (
            ("published", got - s["expected"], cov),
            ("without_slips", got - s["expected"] - s["fix"], cov & ~s["slipped"]),
            ("corrected", got - s["expected"] - s["fix"], cov),
        ):
            if k == "published" or ref.has_fix:
                j, m = walk(s, e, u, self.L.voxel_um, um)
                self.walks[k][0] += j
                self.walks[k][1] += m
        return got

    def table(self):
        t = {k: np.concatenate([p[k] for p in self.parts]) for k in self.parts[0]}
        if self.has_fix:  # usual correction of each wrap over everything scored
            usual, _, _, _ = C.grouped_mode(
                t["wrap"], t["fix"].astype(int), t["mm2"].astype(float) * t["known"] + 1e-12
            )
            t["usual"] = usual.astype(np.int32)
            t["slipped"] = (t["fix"] != usual) | ~t["known"]
        return t

    def scores(self, t=None):
        t = t or self.table()
        w, cov = t["mm2"].astype(float), t["got"] != NONE
        every = np.ones(len(w), bool)
        out = dict(
            offset_um=round(float(np.nanmedian(t["off"])) * self.L.voxel_um, 1) if cov.any() else None,
            sideways_um=round(self.side * self.L.voxel_um, 1),
            turns_against_numbers=self.irregular,
        )
        out["published"] = self.shares(t, t["got"] - t["expected"], every, cov, "published")
        if self.has_fix:
            out["slipped_share"] = float(w[t["slipped"]].sum() / w.sum())
            out["without_slips"] = self.shares(
                t, t["got"] - t["expected"] - t["usual"], ~t["slipped"], cov, "without_slips"
            )
            out["corrected"] = self.shares(t, t["got"] - t["expected"] - t["fix"], every, cov, "corrected")
            p = self.shares(t, t["fix"].astype(np.int32), every, every, "corrected")
            out["perfect_against_published"] = dict(global_wrong=p["global_wrong"], per_wrap_wrong=p["per_wrap_wrong"])
        return out

    def shares(self, t, e, use, cov, walk_key):
        w = t["mm2"].astype(float)
        c = use & cov
        out = dict(area_cm2=float(w[use].sum() / 100), covered=float(w[c].sum() / max(w[use].sum(), 1e-9)))
        if not c.any():
            return out
        v, i = np.unique(e[c], return_inverse=True)
        a = np.bincount(i, weights=w[c])
        o = np.argsort(-a)
        out["global_offset"] = int(v[o[0]])
        out["global_wrong"] = float(1 - a[o[0]] / a.sum())
        block = np.floor(np.mod(t["phi"][c], 1) * 24).astype(np.int64) + 100 * (
            (t["z"][c] - t["z"].min()) // 128
        ).astype(np.int64)
        out["global_interval"] = interval(e[c] != v[o[0]], w[c], block)
        out["global_offsets"] = {int(v[k] - v[o[0]]): round(float(a[k] / a.sum()), 4) for k in o[:7]}
        mode, g, m, share = C.grouped_mode(t["wrap"][c].astype(int), e[c], w[c])
        out["per_wrap_wrong"] = float(w[c][e[c] != mode].sum() / w[c].sum())
        out["per_wrap_interval"] = interval(e[c] != mode, w[c], block)
        out["wraps"] = {
            int(a): dict(offset=int(b - v[o[0]]), wrong=round(float(1 - s), 4)) for a, b, s in zip(g, m, share)
        }
        j, m = self.walks[walk_key]
        out.update(jumps=j, metres=round(m, 2), jumps_per_metre=round(j / max(m, 1e-9), 3))
        return out


def interval(wrong, weight, block, seed=0, n=2000):
    """95 % interval of a share when whole blocks (1/24 turn by 128 planes, across all wraps) are drawn anew. Errors
    come in such patches, so single samples must not be treated as independent."""
    _, b = np.unique(block, return_inverse=True)
    bad, all_ = np.bincount(b, weights=weight * wrong), np.bincount(b, weights=weight)
    k = np.random.default_rng(seed).integers(0, len(all_), (n, len(all_)))
    r = bad[k].sum(1) / all_[k].sum(1)
    return [round(float(v), 4) for v in np.percentile(r, [2.5, 97.5])]


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def report(out):
    if out["sideways_um"] > LATERAL_UM + 0.1:
        print(f"  thinned labels: matched up to {out['sideways_um']:.0f} um sideways instead of {LATERAL_UM:.0f}")
    odd = out["turns_against_numbers"]
    if odd:
        print(
            "  turns counted along the spiral part from the wrap numbers at "
            + ", ".join(f"w{k:03d} ({v:+d})" for k, v in odd.items())
            + (
                ""
                if len(odd) < 4 and max(map(abs, odd.values())) < 2
                else "  -- UNUSUAL: check the core line before using (a)"
            )
        )
    cell = lambda r, k: (
        f"{100 * r[k + '_wrong']:5.2f}% ({100 * r[k + '_interval'][0]:.1f}-{100 * r[k + '_interval'][1]:.1f})"
    )
    print("  wrong turn against               area cm2   covered   (a) one offset     (b) one offset     lasting jumps")
    print("                                                        for the scroll     per wrap           per metre")
    for k, t in (
        ("published", "as published"),
        ("without_slips", "slipped stretches left out"),
        ("corrected", "corrected numbers, all area"),
    ):
        if k in out and "global_wrong" in out[k]:
            r = out[k]
            print(
                f"  {t:30s} {r['area_cm2']:9.1f}   {pct(r['covered']):>7s}   {cell(r, 'global'):16s}  "
                f" {cell(r, 'per_wrap'):16s}   {r['jumps_per_metre']:>10.2f}"
            )
    print("  in brackets: 95 % interval when patches of 1/24 turn by 128 planes are drawn anew")
    if "slipped_share" in out:
        p = out["perfect_against_published"]
        print(
            f"  Published traces run off their usual sheet on {pct(out['slipped_share'])} of the area (judged"
            " by the surface prediction)."
        )
        print(
            f"  Labels that follow the corrected reference exactly would score {pct(p['global_wrong'])} (a) and "
            f"{pct(p['per_wrap_wrong'])} (b) against the published numbers."
        )


def evaluate(L, wraps, z0, z1, spacing=4.0, corrections=None, points=None, band=64, log=None):
    """Tally over z0 <= z < z1. points: optional function (z0, z1) -> positions, normals, labels instead of the label
    file."""
    points = points or L.points
    mid = (z0 + z1) / 2
    side = C.side_reach(C.grain(*points(mid - 24, mid + 24)), L.voxel_um, LATERAL_UM)
    tally = Tally(L, spacing, side)
    start = np.arange(z0, z1, band)
    ref0 = Reference(L, wraps, z0, z1, None)
    tally.irregular = ref0.irregular
    for a in start:
        b = min(z1, a + band)
        ref = ref0.band(a, b, spacing, corrections)
        if ref is None:
            continue
        pad = side + 2
        tally.add(ref, ref.half, *points(a - pad, b + pad))
        if log:
            log(f"  z {a:.0f}-{b:.0f}: {len(ref.s['wrap'])} samples")
    return tally
