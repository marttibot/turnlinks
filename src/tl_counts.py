#!/usr/bin/env python3
"""Where do other unrollings count another number of windings, all the way round?  Part of TurnLinks, MIT licence.

usage: tl_counts.py RUN

RUN is a run in which other unrollings have been looked up (turnlinks.py witness RUN NAME=FOLDER ... --look). Two unrollings can
agree on almost every sheet and still count differently: one of them has lost a winding, or has made two of one. Then their numbers
differ by the same step for everything outside of one place, all the way round the core and over a good part of the height.

This looks for such rings, and the program shows them as questions (tl_live.py --suggest, then P in the page): so many windings lie
between these two sheets by one unrolling, one more by another. A person counts at a few places round the core and knows. The answer
moves everything outside (Live.mark with all_round). It is not said who is right: in PHerc0332 a third of these questions, asked of
two unrollings, pointed to windings that we had lost, the others to windings that they had lost (docs/RESULTS.md)."""

import sys

import numpy as np

SECTORS = 12
OFFSETS = 41  # differences between two unrollings that are told apart, around the most common one
SURE = 500  # thousandths: a witness has a number here
FEW = 12  # pieces: fewer do not speak for a sector
SAME = 0.6  # share of the pieces of a sector that must have one difference
ROUND = 8  # sectors that must have the same difference, all others silent or of the same opinion but for OTHER of them
OTHER = 2
WIDE = 10  # windings: the ring in which a difference changes may be so wide


def differences(run):
    """[witness][chunk, sector, ring, difference]: pieces of sheet. The rings are the windings of the run from the core, `low` is
    the number of the innermost, `base` the most common difference of every witness."""
    names, number = run.names, run.number
    some = number[:: max(1, len(number) // 200000)]
    low, high = int(np.percentile(some, 0.1)), int(np.percentile(some, 99.9))
    rings = high - low + 1
    table = np.zeros((len(names), len(run.chunks), SECTORS, rings, OFFSETS), np.int32)
    base = None
    for step in (0, 1):  # first the most common difference, from some of the chunks
        for i, c in enumerate(run.chunks if step else run.chunks[:: max(1, len(run.chunks) // 8)]):
            node = run.ids(c)
            said = run.said(c)
            place = np.fromfile(f"{run.run}/{c}.sl", np.float32).reshape(-1, 14)[:, 2:5]
            n = np.where(node >= 0, number[node], low - 1) - low
            inside = (n >= 0) & (n < rings)
            sector = np.floor((run.angle(place) % 1) * SECTORS).astype(int) % SECTORS
            for k in range(len(names)):
                good = inside & (said[:, k, 1] > SURE)
                d = said[good, k, 0].astype(int) - (n[good] + low)
                if not step:
                    base = [[] for _ in names] if base is None else base
                    base[k].append(d)
                    continue
                d = d - base[k] + OFFSETS // 2
                keep = (d >= 0) & (d < OFFSETS)
                np.add.at(table[k, i], (sector[good][keep], n[good][keep], d[keep]), 1)
        if not step:
            base = [int(np.bincount(np.concatenate(b) + 30000).argmax()) - 30000 if sum(map(len, b)) else 0 for b in base]
    return table, low, base


def closed(table):
    """For one witness and one chunk, [sector, ring, difference]: the difference that holds all the way round at every ring, else NaN"""
    sums = table.copy()
    sums[:, 1:] += table[:, :-1]
    sums[:, :-1] += table[:, 1:]
    many, best = sums.sum(2), sums.argmax(2)
    says = (many >= FEW) & (sums.max(2) >= SAME * many)
    out = np.full(sums.shape[1], np.nan)
    for r in range(len(out)):
        v = best[says[:, r], r]
        if len(v) >= ROUND:
            most = np.bincount(v)
            if most.max() >= ROUND and len(v) - most.max() <= OTHER:
                out[r] = most.argmax() - OFFSETS // 2
    return out


def changes(row):
    """[(ring, ring, step)]: between these two rings the difference changes by this step"""
    out, last = [], None
    for r in np.flatnonzero(np.isfinite(row)):
        if last is not None and row[r] != row[last] and r - last <= WIDE:
            out.append((int(last), int(r), int(row[r] - row[last])))
        last = r
    return out


def questions(run, least=3.0):
    """Rings in which another unrolling has windings more or fewer, over at least so many mm of height: [dict(names, more, inner,
    outer (numbers of the run), planes, chunks)], first those with more, and of these first what most unrollings say."""
    if not run.names:
        return []
    table, low, _ = differences(run)
    high, groups = run.layers * 24, []
    for k, name in enumerate(run.names):
        open_ = []
        for i, c in enumerate(run.chunks):
            for a, b, more in changes(closed(table[k, i])):
                near = [g for g in open_ if g["more"] == more and i - g["last"] <= 2 and a <= g["b"] + 1 and b >= g["a"] - 1]
                if near:
                    g = near[0]
                    g.update(a=a, b=b, last=i)
                else:
                    g = dict(name=name, more=more, a=a, b=b, last=i, rows=[])
                    open_.append(g)
                g["rows"].append((i, a, b))
        groups += open_
    found = []
    for g in groups:
        planes = [int(run.chunks[g["rows"][0][0]][1:]) * 24, int(run.chunks[g["rows"][-1][0]][1:]) * 24 + high]
        if (planes[1] - planes[0]) * run.unit / 1000 < least or len(g["rows"]) < 2:
            continue
        found.append(dict(names=[g["name"]], more=g["more"], planes=planes, rows={i: (a + low, b + low) for i, a, b in g["rows"]}))
    out = []
    for g in sorted(found, key=lambda g: g["planes"][0] - g["planes"][1]):  # the same question from several unrollings is one
        for o in out:
            both = [i for i in g["rows"] if i in o["rows"] and g["rows"][i][0] < o["rows"][i][1] and g["rows"][i][1] > o["rows"][i][0]]
            if o["more"] == g["more"] and len(both) >= 0.5 * len(g["rows"]) and g["names"][0] not in o["names"]:
                o["names"] += g["names"]
                break
        else:
            out.append(g)
    # Those that count more come first: where a program has lost a winding, it is wrong, and that happens more often than that it
    # counts one twice. Then those that several unrollings ask, then the high ones.
    return sorted(out, key=lambda g: (g["more"] < 0, -len(g["names"]), g["planes"][0] - g["planes"][1]))


def places(run, question, many=4):
    """Where to count for a question: one place in every quarter round the core, [dict(points, has, counts)]: a point on the inner and
    one on the outer sheet, z y x, on one ray and in one plane, the number of windings between them in the run, and in every other
    unrolling that has both sheets. The clearest places, where the sheets between the two are detected and lie apart, and where the
    first unrolling that asks does count otherwise."""
    parts = sorted(question["rows"])
    middle, best = parts[len(parts) // 2], [None] * many
    for i in np.unique(np.linspace(0, len(parts) - 1, 6).round().astype(int)):
        for k, place in enumerate(_clearest(run, question, parts[i], many, 60)):
            if place and (best[k] is None or place[0] - 0.02 * abs(parts[i] - middle) > best[k][0]):
                best[k] = place[0] - 0.02 * abs(parts[i] - middle), *place[1:]
    return [dict(points=w[1], has=w[2], counts=w[3]) for w in sorted((w for w in best if w), key=lambda w: -w[0])]


def heights(run, question, every=10.0):
    """The answer to a question, if the other unrolling is right: such a place about every so many mm of the height over which the two
    count differently. Said of one height only, the solver has to find out how far up and down it goes, and stops too early."""
    parts = sorted(question["rows"])
    wide = (question["planes"][1] - question["planes"][0]) * run.unit / 1000
    many = min(len(parts), max(2, int(round(wide / every))))
    out = []
    for i in np.unique(((np.arange(many) + 0.5) / many * len(parts)).astype(int)):
        for near in (0, 1, -1):  # a clear place, or one beside
            found = [p for p in _clearest(run, question, parts[i + near], 4, 25) if p] if 0 <= i + near < len(parts) else []
            if found:
                best = max(found, key=lambda p: p[0])
                out.append(dict(points=best[1], has=best[2]))
                break
    return out


def _clearest(run, question, i, many, tries):
    """The clearest place in every one of `many` parts of the way round, in one chunk: [(score, points, windings between them, and how
    many the other unrollings have) or None]"""
    rng, k, best = np.random.default_rng(i), run.names.index(question["names"][0]), [None] * many
    a, b = question["rows"][i]
    c = run.chunks[i]
    q, all_ = run.chunk(c), run.said(c).astype(int)
    said = all_[:, k]
    n, p, turn = np.asarray(run.number)[q["node"]], q["place"], q["angle"] % 1
    clear = q["support"] > 0.3
    inner, outer = (np.flatnonzero(clear & (n == v) & (said[:, 1] > SURE)) for v in (a, b))
    for part in range(many if len(inner) and len(outer) else 0):
        some = inner[(turn[inner] * many).astype(int) == part]
        for g in rng.permutation(some)[:tries]:
            far = outer[q["layer"][outer] == q["layer"][g]]
            off = turn[far] - turn[g]
            far = far[np.abs(off - np.round(off)) < 0.02]
            if not len(far):
                continue
            h = far[np.linalg.norm(p[far, 1:] - p[g, 1:], axis=1).argmin()]
            if said[h, 0] - said[g, 0] != b - a + question["more"]:
                continue
            z = (q["layer"][g] + 0.5) * 24
            ends = [_on_plane(p[v], q["normal"][v], z) for v in (g, h)]
            way = ends[1] - ends[0]
            length = np.linalg.norm(way)
            rest = p - ends[0]
            along = rest @ way / length**2
            side = np.linalg.norm(rest - along[:, None] * way, axis=1)
            there = clear & (q["layer"] == q["layer"][g]) & (along > 0) & (along < 1) & (side < 12)
            full = len(set(n[there]) - {a, b}) / max(1, b - a - 1)  # so many of the sheets between them are detected here
            apart = length / (b - a) * run.unit  # um from sheet to sheet: under 180 they are hard to tell apart, over 300 the ray runs aslant
            score = full + 0.5 * min(1, apart / 180) - 0.5 * max(0, apart / 300 - 1)
            if best[part] is not None and score <= best[part][0]:
                continue
            found = [run.under(e) for e in ends]  # a click there must find these two sheets
            if all(f is not None and run.number[run.chunk(f[0])["node"][f[1]]] == v for f, v in zip(found, (a, b))):
                counts = {name: int(all_[h, j, 0] - all_[g, j, 0]) for j, name in enumerate(run.names) if min(all_[g, j, 1], all_[h, j, 1]) > SURE}
                best[part] = (score, [e.tolist() for e in ends], int(b - a), counts)
    return best


def _on_plane(p, normal, z):
    """Where the sheet of a piece meets the plane z"""
    flat = max(0.05, normal[1] ** 2 + normal[2] ** 2)
    return np.array([z, *(p[1:] - normal[1:] * ((z - p[0]) * normal[0] / flat))])


def main():
    import tl_live

    run = tl_live.Numbered(sys.argv[1])
    first = int(np.percentile(run.number[:: max(1, len(run.number) // 100000)], 0.1))
    for g in questions(run):
        a, b = g["rows"][sorted(g["rows"])[len(g["rows"]) // 2]]
        z = [v * run.unit / 1e4 for v in g["planes"]]
        print(f"{' and '.join(g['names'])}: {g['more']:+d} between our windings {a - first + 1} and {b - first + 1}, from {z[0]:.1f} to {z[1]:.1f} cm of height, planes {g['planes'][0]}-{g['planes'][1]}, in {len(g['rows'])} parts")


if __name__ == "__main__":
    sys.exit(main())
