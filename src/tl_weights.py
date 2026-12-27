#!/usr/bin/env python3
"""Weights of the same-sheet relations: shared surface points, distance at the cut, and the fibre pattern.
Part of TurnLinks, MIT licence.

usage: tl_weights.py CHUNK_PREFIX PAIRS.tex [--kappa 1] [--apart 1] [--only H|V]      (tl_evidence.py calls rate())

Writes PREFIX.wrel: int32 a, int32 b, float32 weight. Weight = agreement of the shared points (0..1) x exp(kappa x
log-likelihood ratio of the fibre comparison). Pieces of windows that share no points get a relation of their own when
they meet at the cut and their fibres agree; `apart` scales its weight.
"""

import argparse

import numpy as np

# one record of tl_texture, see struct Pair there
PAIR = np.dtype(
    [
        ("a", "i4"),
        ("b", "i4"),
        ("similarity", "f4"),
        ("gap", "f4"),
        ("clarity_a", "f4"),
        ("clarity_b", "f4"),
        ("main", "f4"),
        ("side", "f4"),
    ]
)
POINTS = 10  # column of a .sl record


def fibre_llr(similarity, clarity):
    """Log-likelihood ratio "same sheet" : "neighbouring sheet", from the similarity of the strips on both sides of the
    cut and from the similarity inside the pieces (how clear the fibres are). Straight-line fit to the two Gaussians
    measured on the undisputed wraps of PHerc0139."""
    q = np.clip(clarity, 0.15, 0.7)
    return np.clip((18 * q - 0.7) * (similarity - 0.08 - 0.345 * q), -3, 3)


def rate(prefix, tex, kappa=1.0, apart=1.0, select=None):
    """-> records (a, b, w) and a few counts. select: optional function (pairs, sheetlets) -> pairs to use."""
    pairs = np.fromfile(tex, PAIR)
    sheetlets = np.fromfile(prefix + ".sl", np.float32).reshape(-1, 14)
    relations = np.fromfile(prefix + ".rel", np.int32).reshape(-1, 4).astype(np.int64)
    count, points = len(sheetlets), sheetlets[:, POINTS]
    if select is not None:
        pairs = pairs[select(pairs, sheetlets)]
    clarity = np.minimum(pairs["clarity_a"], pairs["clarity_b"])
    llr = np.where(pairs["similarity"] > -1, fibre_llr(pairs["similarity"], clarity), 0)
    # pairs sorted by one key per unordered pair of sheetlets
    pair_key = np.minimum(pairs["a"], pairs["b"]).astype(np.int64) * count + np.maximum(pairs["a"], pairs["b"])
    order = np.argsort(pair_key, kind="stable")
    pair_key, llr, gap = pair_key[order], llr[order], np.abs(pairs["gap"][order])

    if not len(pair_key):  # no strips to compare in this chunk: one pair that fits nothing
        pair_key, llr, gap = np.array([-1]), np.zeros(1), np.full(1, 99.0)

    # relations with shared points: many points, a large share of the smaller piece, no rival
    a, b, shared, rival = relations.T
    share = shared / np.minimum(points[a], points[b])
    weight = (
        np.minimum(1, shared / 20)
        * (0.3 + 0.7 * np.minimum(1, share / 0.4))
        * (1 - 0.9 * np.minimum(1, rival / shared))
    )
    key = np.minimum(a, b) * count + np.maximum(a, b)
    j = np.minimum(np.searchsorted(pair_key, key), len(pair_key) - 1)
    has_fibres = pair_key[j] == key
    weight = weight * np.exp(kappa * np.where(has_fibres, llr[j], 0))

    # windows without shared points: only pieces that lie close at the cut and whose fibres agree
    new = ~np.isin(pair_key, key) & (gap < 3) & (llr > 0.3)
    new_weight = apart * np.clip((1.5 - 0.7 * gap[new] + llr[new]) / 3, 0, 1)
    keep, keep_new = weight > 0.03, new_weight > 0.03
    out = np.empty(keep.sum() + keep_new.sum(), np.dtype([("a", "i4"), ("b", "i4"), ("w", "f4")]))
    out["a"] = np.r_[a[keep], (pair_key[new] // count)[keep_new]]
    out["b"] = np.r_[b[keep], (pair_key[new] % count)[keep_new]]
    out["w"] = np.r_[weight[keep], new_weight[keep_new]]
    return out, dict(
        relations=len(relations),
        kept=int(keep.sum()),
        with_fibres=float(has_fibres.mean()),
        added=int(keep_new.sum()),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prefix")
    ap.add_argument("tex")
    ap.add_argument("--kappa", type=float, default=1, help="weight of the fibre evidence")
    ap.add_argument("--apart", type=float, default=1, help="weight of relations without shared points")
    ap.add_argument("--only", choices=["H", "V"], help="use pairs inside one window layer (H) or across layers (V)")
    a = ap.parse_args()
    select = None
    if a.only:
        select = lambda p, s: (s[p["a"], 0] == s[p["b"], 0]) == (a.only == "H")
    records, counts = rate(a.prefix, a.tex, a.kappa, a.apart, select)
    records.tofile(a.prefix + ".wrel")
    print(counts)


if __name__ == "__main__":
    main()
