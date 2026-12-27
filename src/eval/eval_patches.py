#!/usr/bin/env python3
"""Scores labels on scrolls without published wraps, against independently traced single-sheet patches.

    python3 eval_patches.py LABELS.npy [SCROLL] [--z Z0 Z1] [--sources atlas15k,atlas30k] [--json OUT] [--list]

Fetches the ATLAS patches of the scroll once (patches.py can do it beforehand) and reads the label file band by band: a
file of 150 million points needs about 1.2 GB. THESE PATCHES COME FROM ANOTHER AUTOMATIC METHOD, not from people, and
they jump sheets themselves where sheets are pressed together. Four tests:

1. One patch, one number. Purity = share of the covered patch area whose number (after undoing the numbering cut) is the
   commonest one of its patch. Given apart by the distance to the nearest detected sheet. Covered: a labelled point
   within half a sheet spacing along the patch normal and 75 um sideways (more for thinned files). A patch counts only
   if it lies on the detected sheets: within 0.2 spacings on at least 55 % of its covered area (a surface laid at
   random: 40 %). "One sheet": the same after cutting every patch where the patch itself passes from one detected sheet
   to the next (refs.follow, uses positions only); what is left are changes of the number along one sheet. Controls:
   discs of the same sizes cut out of one labelled sheet (must give 100 %) and the same patches turned about the core by
   a random angle (chance level).
2. One surface, one number. ATLAS-30K lists pairs of patches on one continuous surface with their distance along it.
   Pairs whose straight distance is at least 85 % of that way are linked, and the numbering cut is undone along the
   straight line. Linked patches must carry the same number; chains of links must carry one number throughout.
3. Patches on top of each other. Where a ray from one patch along its normal meets another patch 1.5-6 sheet spacings
   further out, the two must have different numbers, rising outward, and the step should be the number of detected
   sheets between them. The same number means that sheets have collapsed into one. Needs no truth about either patch.
4. The same for direct neighbours, 0.7-1.5 spacings apart.
"""

import argparse
import json
import os
import resource
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import patches as P
import refs as R
from hxrule import pieces_of

GAPS_UM = (0, 90, 120, 160, 1e9)  # classes of the distance to the nearest other sheet
STRAIGHT = 0.85


def line(name, share, judged, cm2, one=None):
    """One row of the purity table; arrays over patches. one: (area on the number of its stretch, area in stretches)."""
    j, a = judged.sum(), cm2.sum()
    r = dict(
        patches=len(cm2),
        cm2=float(a),
        covered=float(j / max(a, 1e-9)),
        purity=float((share * judged).sum() / max(j, 1e-9)),
        clean=float((share[judged > 0] >= 0.98).mean()) if (judged > 0).any() else 0.0,
    )
    if one is not None:
        r["one_sheet"] = float(one[0].sum() / max(one[1].sum(), 1e-9))
    print(
        f"  {name:46s} {r['patches']:7d} {a:9.2f} {100 * r['covered']:8.1f}% {100 * r['purity']:8.1f}%"
        f" {100 * r['clean']:12.1f}%"
        + (f" {100 * r['one_sheet']:9.1f}%" if one is not None else "")
    )
    return r


def controls(L, T, use, most=160, seed=1):
    """Purity of discs cut from one labelled sheet, and of patches turned at random; on up to `most` patches."""
    rng = np.random.default_rng(seed)
    pick = np.sort(rng.choice(use, min(most, len(use)), replace=False)) if len(use) else []
    order = sorted(pick, key=lambda k: T.pieces[k]["centre"][0])
    out = {}
    z = np.array([T.pieces[k]["centre"][0] for k in order])
    per = L.count / max(L.z1 - L.z0, 1)
    step = max(1, int(np.ceil(per * 220 / 3e6)))  # thinned out, so that a disc's whole height fits in memory
    done, rows = np.zeros(len(order), bool), dict(pure=[], turned=[])
    for i in range(len(order)):
        if done[i]:
            continue
        g = np.flatnonzero((z >= z[i]) & (z < z[i] + 24) & ~done)
        done[g] = True
        F = R.Field(L, z[i] - 100, z[i] + 124, rng, step)
        if not F.ok:
            continue
        for a in g:
            k = order[a]
            m = np.flatnonzero(T.piece == k)
            mm2 = T.mm2[m].astype(float)
            rows["pure"].append(_judge(F, *_disc(F, z[i], mm2.sum(), L.voxel_um, rng)))
            rows["turned"].append(_judge(F, *_turn(T, m, rng)))
    for k, q in rows.items():
        q = np.array([r for r in q if r is not None])
        if len(q):
            out[k] = (q[:, 0], q[:, 1], q[:, 2])
    return out


def _judge(F, pos, nrm, turns, mm2):
    """(share on the main number, judged cm2, cm2) of one surface."""
    if len(pos) < 20:
        return None
    k = np.linspace(0, len(pos) - 1, 25).astype(int)
    near = float(np.median(F.next_sheets(pos[k], nrm[k]).min(1)))
    j, _ = C.match(pos, nrm, F.tree, F.pos, F.nrm, 0.5 * min(near, F.spacing), F.side)
    hit = np.flatnonzero(j >= 0)
    if not len(hit):
        return 0.0, 0.0, mm2.sum() / 100
    v = F.lab[j[hit]] - F.cut.chirality * (
        F.cut.crossings(pos[hit].astype(float), F.pos[j[hit]].astype(float)) + turns[hit]
    )
    _, a, b = C.weighted_mode(v, mm2[hit])
    return a / b, b / 100, mm2.sum() / 100


def _disc(F, z, mm2, voxel_um, rng):
    """A disc of this area cut out of one connected labelled sheet around a random point near plane z."""
    radius = np.sqrt(mm2 / np.pi) / (voxel_um / 1000)
    near = np.flatnonzero(np.abs(F.pos[:, 0] - z - 12) < 12)
    c = near[rng.integers(len(near))]
    i = np.array(F.tree.query_ball_point(F.pos[c], radius))
    q = pieces_of(F.pos[i], F.nrm[i], F.lab[i], F.cut, max(4.0, F.grain))
    i = i[q == q[np.flatnonzero(i == c)[0]]]
    p = F.pos[i] + F.nrm[i] * rng.normal(0, 0.3, (len(i), 1)).astype(np.float32)
    turns = F.cut.crossings(np.broadcast_to(F.pos[c].astype(float), p.shape), p.astype(float))
    return p, F.nrm[i], turns, np.full(len(i), mm2 / len(i))


def _turn(T, m, rng):
    """The samples m of a patch turned about the end of the core by a random angle."""
    a = rng.uniform(0.1, 0.9)
    p, n = T.pos[m].astype(float), T.nrm[m].astype(float)
    oy, ox = T.cut.origin(p[:, 0])
    c, d = np.cos(2 * np.pi * a), np.sin(2 * np.pi * a)
    y, x = p[:, 1] - oy, p[:, 2] - ox
    q = np.stack([p[:, 0], oy + c * y + d * x, ox + c * x - d * y], 1)
    v = np.stack([n[:, 0], c * n[:, 1] + d * n[:, 2], c * n[:, 2] - d * n[:, 1]], 1)
    turns = np.round(T.phi[m] + a - T.cut.turn(q[:, 0], q[:, 1], q[:, 2])).astype(int)
    return q.astype(np.float32), v.astype(np.float32), turns, T.mm2[m].astype(float)


def surface_pairs(T, pairs, number, judged):
    """Test 2. Returns the summary and the links that disagree."""
    at = {}
    for i, p in enumerate(T.pieces):
        if (
            p["source"] == "atlas30k"
            and judged[i] > 0.01
            and (p["name"] not in at or p["cm2"] > T.pieces[at[p["name"]]]["cm2"])
        ):
            at[p["name"]] = i
    e = [(at[a], at[b], d) for a, b, d in pairs if a in at and b in at]
    if not e:
        return None
    a, b = np.array([x[0] for x in e]), np.array([x[1] for x in e])
    way = np.array([x[2] for x in e])
    centre = np.array([p["centre"] for p in T.pieces])
    here = number + T.cut.chirality * np.array([p["centre_turns"] for p in T.pieces])  # number at the patch centre
    straight = np.linalg.norm(centre[a] - centre[b], axis=1) * T.voxel_um / 1000
    link = straight >= STRAIGHT * way
    a, b, way = a[link], b[link], way[link]
    x = T.cut.crossings(centre[a], centre[b])
    off = here[b] - here[a] - T.cut.chirality * x
    w = np.minimum(judged[a], judged[b])
    out = dict(pairs=len(pairs), both_labelled=len(e), linked=int(link.sum()))
    if not len(a):
        return out
    out.update(
        links_equal=float((off == 0).mean()),
        links_equal_by_area=float(w[off == 0].sum() / w.sum()),
        off_by_one=float((np.abs(off) == 1).mean()),
        median_mm=float(np.median(way)),
    )
    # chains of links: passes over the cut summed along a spanning tree
    links = {}
    for i, j, k in zip(a.tolist(), b.tolist(), x.tolist()):
        links.setdefault(i, []).append((j, k))
        links.setdefault(j, []).append((i, -k))
    passes, chain = {}, {}
    for s in links:
        if s in passes:
            continue
        passes[s], chain[s], todo = 0, s, [s]
        while todo:
            i = todo.pop()
            for j, k in links[i]:
                if j not in passes:
                    passes[j], chain[j] = passes[i] + k, s
                    todo.append(j)
    out["loops_that_do_not_close"] = int(
        sum(passes[j] - passes[i] != k for i, j, k in zip(a.tolist(), b.tolist(), x.tolist()))
    )
    i = np.array(sorted(chain))
    c = np.array([chain[k] for k in i])
    v = here[i] - T.cut.chirality * np.array([passes[k] for k in i])
    turn = np.array([T.cut.turn(*centre[k]) for k in i]) + np.array([passes[k] for k in i])
    mode, g, m, _ = C.grouped_mode(c, v, judged[i] + 1e-12)
    size = np.array([(c == k).sum() for k in g])
    span = np.array([np.ptp(turn[c == k]) for k in g])
    big = np.isin(c, g[size >= 3])
    out.update(
        chains=len(g),
        chains_of_3=int((size >= 3).sum()),
        largest_chain=int(size.max()),
        longest_turns=float(span.max()),
        chains_over_half_turn=int((span > 0.5).sum()),
        patches_in_chains=int(big.sum()),
        on_main_number=(
            float((judged[i][big] * (v == mode)[big]).sum() / max(judged[i][big].sum(), 1e-9)) if big.any() else None
        ),
    )
    wide = np.isin(c, g[span > 0.5])
    if wide.any():
        out["on_main_number_over_half_turn"] = float(
            (judged[i][wide] * (v == mode)[wide]).sum() / judged[i][wide].sum()
        )
    print(
        f"  one surface, one number: {out['linked']} linked pairs of ATLAS-30K patches ({out['both_labelled']} pairs"
        f" with labels on both, {out['pairs']} in the table), median way {out['median_mm']:.1f} mm"
    )
    print(
        f"    same number on {100 * out['links_equal']:.1f} % of the links ({100 * out['links_equal_by_area']:.1f} % by"
        f" area), off by one on {100 * out['off_by_one']:.1f} %"
    )
    if big.any():
        print(
            f"    {out['chains_of_3']} chains of three or more patches ({out['patches_in_chains']} patches, longest"
            f" {out['longest_turns']:.2f} turns): {100 * out['on_main_number']:.1f} % of the area on the chain's main"
            " number"
            + (
                f"; {100 * out['on_main_number_over_half_turn']:.1f} % in the {out['chains_over_half_turn']} chains"
                " over more than half a turn"
                if wide.any()
                else ""
            )
        )
    if out["loops_that_do_not_close"]:
        print(
            f"    {out['loops_that_do_not_close']} links contradict their chain (a surface that returns to itself:"
            " ATLAS has jumped a sheet there)"
        )
    bad = np.flatnonzero(off != 0)
    out["bad"] = [
        [T.pieces[a[k]]["name"], T.pieces[b[k]]["name"], int(off[k]), round(float(way[k]), 1)] for k in bad[:200]
    ]
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("labels"), a.add_argument("scroll", nargs="?"), a.add_argument("--z", type=float, nargs=2)
    a.add_argument("--sources", default="atlas15k,atlas30k"), a.add_argument("--json"), a.add_argument(
        "--list", action="store_true"
    )
    a.add_argument(
        "--spacing", type=float, help="distance of the samples in label voxels (default 4; 8 above 400 planes)"
    )
    o = a.parse_args()
    t0, log = time.time(), lambda t: print(t, file=sys.stderr, flush=True)
    L = C.open_labels(o.labels)
    if o.scroll and o.scroll != L.scroll:
        sys.exit(f"the label file is for {L.scroll}, not {o.scroll}")
    if o.z:
        L.z0, L.z1 = max(L.z0, o.z[0]), min(L.z1, o.z[1])
    f, sources = 2**L.scan_level, o.sources.split(",")
    T = R.Refs(L.cut, L.voxel_um, 1.0 / f, o.spacing or (8.0 if L.z1 - L.z0 > 400 else 4.0))
    for src, name, g in P.load(L.scroll, L.volume_name, L.z0 * f, L.z1 * f, sources):
        T.add(src, name, g, L.z0, L.z1)
    if not T.pieces:
        print("no public patches in these planes")
        if o.json:
            with open(o.json, "w") as h:
                json.dump(dict(test="patches", scroll=L.scroll, z=[L.z0, L.z1], all=None), h)
        return
    log(f"{len(T.pieces)} patches after {time.time() - t0:.0f} s")
    T.finish().lay(L, log=log).follow()
    number, share, judged, cm2 = T.main_numbers()
    on = np.bincount(T.piece[T.on], weights=T.mm2[T.on], minlength=len(cm2)) / 100 / np.maximum(judged, 1e-9)
    gap = T.cell_gap * L.voxel_um  # one cell per patch
    seen = cm2 > 0.01
    use = seen & (on >= 0.55)
    source = np.array([p["source"] for p in T.pieces])
    print(
        f"{L.scroll}, planes {L.z0:.0f}-{L.z1:.0f}, {L.count / 1e6:.1f} M points: patches of another automatic method; "
        f"sheets lie {np.nanmedian(T.width) * L.voxel_um:.0f} um apart (median)"
    )
    if (seen & ~use).any():
        print(
            f"  left out, not on the detected sheets: {(seen & ~use).sum()} patches, {cm2[seen & ~use].sum():.2f} cm2"
        )
    print(f"  {'':46s} patches       cm2   covered   purity  >= 98 % pure  one sheet")
    w, on_number = T.mm2 / 100.0, T.stretch_numbers()[4]
    ones = [np.bincount(T.piece[q], weights=w[q], minlength=len(cm2)) for q in (on_number, T.stretch >= 0)]
    row = lambda n, q: line(n, share[q], judged[q], cm2[q], [x[q] for x in ones])
    out = dict(
        test="patches",
        scroll=L.scroll,
        z=[L.z0, L.z1],
        voxel_um=L.voxel_um,
        labels=os.path.abspath(o.labels),
        points=L.count,
        left_out=int((seen & ~use).sum()),
    )
    out["all"] = row("all patches", use)
    for s in sources:
        if (use & (source == s)).any() and len(sources) > 1:
            out[s] = row("  " + s, use & (source == s))
    for lo, hi in zip(GAPS_UM[:-1], GAPS_UM[1:]):
        q = use & (gap >= lo) & (gap < hi)
        if q.any():
            out[f"gap_{lo}"] = row(
                f"  nearest sheet {'below' if lo == 0 else 'above' if hi > 1e8 else str(lo) + ' to'}"
                f" {lo if hi > 1e8 else hi} um",
                q,
            )
    for k, q in controls(L, T, np.flatnonzero(use)).items():
        out[k] = line(
            dict(pure="control: discs of one labelled sheet (100 %)", turned="control: same patches turned at random")[
                k
            ],
            *q,
        )
    if "atlas30k" in sources:
        try:
            out["surface_pairs"] = surface_pairs(
                T, P.atlas30_pairs(L.scroll), np.where(use, number, R.NONE), np.where(use, judged, 0)
            )
        except ImportError:
            print("  (pairs of patches on one surface need pyarrow: skipped)")
    out["stacked"] = R.stack_report(T, 1.5, 6.0)
    out["neighbours"] = R.stack_report(T, 0.7, 1.5)
    if o.list:
        for k in sorted(np.flatnonzero(use), key=lambda k: (share[k] - 1) * judged[k])[:40]:
            q = T.hit & (T.piece == k)
            v, w = np.unique(T.flat[q], return_counts=True)
            print(
                f"    {T.pieces[k]['name']:38s} {judged[k]:.3f} cm2  purity {100 * share[k]:5.1f} %  nearest sheet"
                f" {gap[k]:3.0f} um  z y x {np.round(T.pieces[k]['centre'], 0).astype(int).tolist()}  numbers"
                f" {dict(zip(v.tolist(), (w / w.sum()).round(2).tolist()))}"
            )
    out.update(
        seconds=round(time.time() - t0), peak_gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
    )
    print(f"  {out['seconds']} s, peak memory {out['peak_gb']} GB")
    if o.json:
        out["patches"] = [
            dict(
                name=p["name"],
                source=p["source"],
                centre=np.round(p["centre"], 1).tolist(),
                cm2=round(float(c), 4),
                judged=round(float(j), 4),
                share=round(float(s), 4),
                number=int(n),
                gap_um=round(float(g), 1),
                used=bool(u),
            )
            for p, c, j, s, n, g, u in zip(T.pieces, cm2, judged, share, number, gap, use)
        ]
        with open(o.json, "w") as h:
            json.dump(out, h, default=float)


if __name__ == "__main__":
    main()
