#!/usr/bin/env python3
"""PHerc0332: labels against the team's 51 hand-traced lines, beside the team's own published fits on the same lines.

    python3 eval_0332.py prepare                      writes the solver config and prints the exact runs to make
    python3 eval_0332.py team                         per-line table of the published fits (from their score files)
    python3 eval_0332.py score LABELS.npy [--json OUT]
    python3 eval_0332.py check                        feeds the team's fit through this scorer as integer labels

The lines were traced by hand by the team (VC3D, October 2026). Each follows one sheet for about three turns. They lie
on windings about 49-53 of the fit, planes 1873-4417 of the scan at 4x downsampling (9.6 um), so this tests one zone
only. Lines, umbilicus and score files are fetched once from the team's public benchmark folder into TL_0332 (190 MB to
read, 5 MB kept).

Score of a line = share of its points on the line's main turn.
- Our labels: the label nearest to the point along the sheet normal (within half a sheet spacing, 75 um sideways, more
  for thinned files), with the numbering cut undone by counting the line's own passes over it. Main turn = the commonest
  result on that line.
- Team fits: points within half a winding of the line's median winding (their f05). Same meaning, continuous fit.
Both are centred per line, so a whole-turn error of a complete line stays invisible, to them and to us.
Points without a label are reported apart; `all points` counts them as failures.
"""

import argparse
import functools
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from refs import Field

BASE = "https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/"
DATA = os.environ.get("TL_0332", os.path.join(C.STORE, "p0332"))
LINE = "slice_lines/PHerc0332_vcslices.volpkg.json/dj_20261023T141346553_00%d.json"
STEP = 8  # the team scores every 8th point (about 66 um apart)
VOLUME = "PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr"
SURFACE = (
    "PHerc0332/representations/predictions/surfaces/20251211183505-surface-20260413222639-surface-m7-L2-th0.2.zarr"
)
FITS = {"MSEM6 (18 Nov)": "main", "WC21 (23 Nov)": "wc21", "FR20 (2 Dec)": "fr20"}


@functools.lru_cache(None)
def lines():
    """{line number: points z, y, x in scan level-0 voxels}"""
    path = f"{DATA}/lines.npz"
    if not os.path.exists(path):

        def get(n):
            p = json.loads(C.fetch(BASE + LINE % n))["line_points"]
            return np.array([q["position"] if isinstance(q, dict) else q for q in p], float)[::STEP, ::-1].astype(
                np.float32
            )

        with ThreadPoolExecutor(4) as ex:
            got = dict(zip(range(1001, 1052), ex.map(get, range(1001, 1052))))
        os.makedirs(DATA, exist_ok=True)
        np.savez_compressed(path, **{str(n): p for n, p in got.items()})
    with np.load(path) as f:
        return {int(n): f[n].astype(float) for n in sorted(f.files)}


def config():
    """Solver input. Label voxels are 8 scan voxels (19.19 um), as on the 9 um scrolls."""
    with open(C.cached(BASE + "umbilicus/umbilicus.json", f"{DATA}/umbilicus.json")) as f:
        u = json.load(f)["control_points"]  # planes at 4x downsampling
    core = sorted([round(c["z"] / 2, 1), round(c["x"] / 2, 1), round(c["y"] / 2, 1)] for c in u)
    return dict(
        scroll="PHerc0332",
        surface=SURFACE,
        ct=VOLUME,
        level=1,
        ct_mask_level=5,
        ct_mask_ratio=4,
        air=65,
        chirality=-1,
        cut=0,
        core=core,
    )


def prepare():
    c, out = config(), f"{DATA}/PHerc0332.json"
    with open(out, "w") as f:
        json.dump(c, f)
    z = np.array([[p[:, 0].min() / 8, p[:, 0].max() / 8] for p in lines().values()])
    print(f"config: {out}")
    print(f"51 lines lie in label planes {z[:, 0].min():.0f}-{z[:, 1].max():.0f}")
    print(
        "checked: chirality -1 (along growing angle the lines move inward by about 11 voxels of 9.6 um per turn, all"
        " six lines tried);"
    )
    print(
        "the material mask with air = 65 keeps 99.7 % of the line points and drops the solid margin of the surface"
        " prediction"
    )
    print("\nfull test (all 51 lines, 1,320 planes of 1971 x 1971):")
    print(f"  python3 turnlinks.py run {out} RUN_0332 --z0 912 --z1 2232 --stages sheets,orient,evidence,label")
    print("  python3 src/eval/eval_0332.py score RUN_0332")
    print("quick test (10 lines: 1008-1010 and 1044-1050; 168 planes):")
    print(f"  python3 turnlinks.py run {out} RUN_0332q --z0 1368 --z1 1536 --stages sheets,orient,evidence,label")
    print("  python3 src/eval/eval_0332.py score RUN_0332q")


@functools.lru_cache(None)
def team_table():
    """{fit: {seed: {line: (points on the main turn, points)}}}"""
    out = {}
    for name, d in FITS.items():
        for s in (1, 2):
            with open(C.cached(f"{BASE}{d}/results/s{s}/scores_trim.json", f"{DATA}/{d}_s{s}.json")) as f:
                w = json.load(f)["slice"]["windows"]["all"]["per_line"]
            out.setdefault(name, {})[s] = {int(r["seq"][-4:]): (r["n05"], r["points"]) for r in w}
    return out


def team():
    t = team_table()
    print(
        "Team fits, share of line points within half a winding of the line's median (per cent, seed 1 / seed 2), all"
        " points counted"
    )
    print("line   " + "   ".join(f"{k:>16s}" for k in t))
    for k in sorted(next(iter(t.values()))[1]):
        print(
            f"{k}   "
            + "   ".join(f"{' / '.join(f'{100 * v[s][k][0] / v[s][k][1]:.1f}' for s in v):>16s}" for v in t.values())
        )
    print(
        "all    "
        + "   ".join(
            f"{' / '.join(f'{100 * sum(x[0] for x in v[s].values()) / sum(x[1] for x in v[s].values()):.2f}' for s in v):>16s}"
            for v in t.values()
        )
    )


def sheet_match(q, B, k=32):
    """Labelled point nearest to each line point along the labelled point's own normal (-1: none)."""
    depth = 0.5 * B.spacing
    d, j = B.tree.query(q, k=min(k, len(B.pos)), distance_upper_bound=float(np.hypot(depth, B.side)))
    ok = np.isfinite(d)
    j = np.where(ok, j, 0)
    v = B.pos[j] - q[:, None]
    h = np.abs((v * B.nrm[j]).sum(-1))
    ok &= (h <= depth) & ((v**2).sum(-1) - h**2 <= B.side**2)
    b, r = np.where(ok, h, np.inf).argmin(1), np.arange(len(q))
    return np.where(ok[r, b], j[r, b], -1)


def score(L, only=None, quiet=False):
    """Per line: points, labelled points, points on the main turn, changes of turn along the line."""
    rows, cut = [], L.cut
    for n, p in lines().items():
        q = p / 2**L.scan_level
        if (only is not None and n != only) or ((q[:, 0] >= L.z0) & (q[:, 0] < L.z1)).mean() < 0.99:
            continue  # lines partly outside the file are left out
        B = Field(L, q[:, 0].min() - 6, q[:, 0].max() + 6, np.random.default_rng(0))
        if not B.ok:
            continue
        j = sheet_match(q, B)
        hit = j >= 0
        r = dict(
            line=n, points=len(q), labelled=int(hit.sum()), main=0, jumps=0, spacing_um=B.spacing * L.voxel_um, hit=hit
        )
        if hit.any():
            walked = np.r_[0, np.cumsum(cut.crossings(q[:-1], q[1:]))]  # passes of the line itself over the cut
            u = B.lab[j[hit]] - cut.chirality * (cut.crossings(q[hit], B.pos[j[hit]].astype(float)) + walked[hit])
            v, c = np.unique(u, return_counts=True)
            r.update(
                main=int(c.max()),
                jumps=int((np.diff(u) != 0).sum()),
                offsets={int(a - v[c.argmax()]): int(b) for a, b in zip(v, c)},
            )
            r["on"] = np.zeros(len(q), bool)
            r["on"][hit] = u == v[c.argmax()]
        rows.append(r)
        if not quiet:
            print(
                f"  line {n}: {len(q)} points, labelled {100 * hit.mean():5.1f} %, on the main turn"
                f" {100 * r['main'] / max(hit.sum(), 1):5.1f} % of labelled, {100 * r['main'] / len(q):5.1f} % of all;"
                f" offsets {r.get('offsets')}",
                flush=True,
            )
    return rows


def compare(rows):
    t = team_table()
    n, lab, main = (sum(r[k] for r in rows) for k in ("points", "labelled", "main"))
    print(
        f"\n{len(rows)} lines, {n} points, {100 * lab / n:.1f} % labelled; sheets"
        f" {np.median([r['spacing_um'] for r in rows]):.0f} um apart"
    )
    print(
        f"  our labels            {100 * main / max(lab, 1):.1f} % of the labelled points on the line's main turn,"
        f" {100 * main / n:.1f} % of all points"
    )
    for k, v in t.items():
        w = np.array([v[s][r["line"]] for s in v for r in rows]).sum(0)
        print(f"  team {k:16s} {100 * w[0] / w[1]:.1f} % of all points of these lines (mean of two seeds)")
    path = f"{DATA}/fr20_s1_lines.npz"  # winding residuals of FR20 seed 1 at every point, see _FitAsLabels
    if lab and os.path.exists(path):
        with np.load(path) as f:
            seq, off = f["seq"] % 10000, np.abs(f["res"]) >= 0.5
        fit = [~off[seq == r["line"]] for r in rows]
        d = np.array([r["on"][r["hit"]].mean() - q[r["hit"]].mean() for r, q in zip(rows, fit) if r["labelled"]])
        same = np.concatenate([q[r["hit"]] for r, q in zip(rows, fit)]).mean()
        b = np.random.default_rng(0).choice(d, (4000, len(d))).mean(1)
        print(
            f"  on our labelled points only: FR20 (seed 1) {100 * same:.1f} %, ours minus FR20 {100 * d.mean():+.1f}"
            f" points, mean over lines (95 % interval {100 * np.percentile(b, 2.5):+.1f} to"
            f" {100 * np.percentile(b, 97.5):+.1f}; neighbouring lines share planes, so really wider)"
        )
    fits = {k: float(np.divide(*np.array([v[s][r["line"]] for s in v for r in rows]).sum(0)[:2])) for k, v in t.items()}
    return dict(
        test="lines",
        scroll="PHerc0332",
        lines=len(rows),
        points=n,
        labelled=lab / n,
        main_of_labelled=main / max(lab, 1),
        main_of_all=main / n,
        team=fits,
    )


class _FitAsLabels:
    """The team's fit (FR20 seed 1) as integer labels at the line points, in the label-file convention. Needs the
    winding residuals of that fit, fr20_s1_lines.npz (seq, res), made once from the public checkpoint; not needed for
    scoring.
    """

    def __init__(self):
        c = config()
        self.cut = C.Cut(dict(core=c["core"], cut_deg=0.0, chirality=c["chirality"]))
        self.scan_level, self.voxel_um, self.z0, self.z1 = 3, 2.399 * 8, 900.0, 2260.0
        with np.load(f"{DATA}/fr20_s1_lines.npz") as f:
            seq, res = f["seq"] % 10000, f["res"]
        self.res = {n: res[seq == n] for n in lines()}

    def only(self, n):
        p = lines()[n] / 8
        walked = np.r_[0, np.cumsum(self.cut.crossings(p[:-1], p[1:]))]
        t = np.gradient(p, axis=0)
        m = np.stack([np.zeros(len(p)), t[:, 2], -t[:, 1]], 1)
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        lab = np.round(self.res[n]).astype(np.int32) + self.cut.chirality * walked + 50
        self.points = lambda a, b, step=1: (p.astype(np.float32)[::step], m.astype(np.float32)[::step], lab[::step])
        return self


def check():
    """Each line's points carry the team's rounded winding as label; the scorer must return the team's f05."""
    F, t, worst, tot = _FitAsLabels(), team_table()["FR20 (2 Dec)"][1], 0, np.zeros(3)
    for n in lines():
        r = score(F.only(n), only=n, quiet=True)[0]
        worst = max(worst, abs(r["main"] / r["points"] - t[n][0] / t[n][1]))
        tot += r["main"], t[n][0], r["points"]
    print(
        f"team fit through this scorer: {100 * tot[0] / tot[2]:.2f} %; published by the team:"
        f" {100 * tot[1] / tot[2]:.2f} %; largest difference on one line {100 * worst:.2f} points"
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=("prepare", "team", "score", "check")), a.add_argument(
        "labels", nargs="?"
    ), a.add_argument("--json")
    o = a.parse_args()
    if o.what != "score":
        dict(prepare=prepare, team=team, check=check)[o.what]()
        sys.exit()
    L = C.open_labels(o.labels)
    rows = score(L)
    if not rows:
        sys.exit("no line lies in this band")
    out = compare(rows)
    if o.json:
        with open(o.json, "w") as f:
            json.dump(
                dict(
                    out,
                    z=[L.z0, L.z1],
                    voxel_um=L.voxel_um,
                    labels=os.path.abspath(o.labels),
                    per_line=[{k: v for k, v in r.items() if k not in ("hit", "on")} for r in rows],
                ),
                f,
                indent=1,
            )
