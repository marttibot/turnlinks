"""walls.py OURS=WINDINGS THEIRS=WINDINGS --patches PATCHES.zip --parts PART ... [--asked 24] [--least 40] --json OUT.json

Where two unrollings part, they do so along walls: surfaces through many windings, along a crack or a fold, on either side of which the two counts
differ by another number. At a wall one of the two crosses from sheet to sheet, in every winding. So all borders of a wall are one question, and the
papyrus is asked at many places of it. As a check from outside: patches of sheet that somebody else has traced and that go through the wall. On the
winding of which of the two do they stay?"""
import argparse, glob, gzip, json, multiprocessing, os, subprocess, sys, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path[:0] = ["src", "src/eval"]
import by_patches, runs_on, tl_strip, whose_sheet as W

NEAR = 0.8   # mm: two events of one wall
WIDE = 6     # pieces that agree on either side of an event, but for one in six
STRIP = 4.0  # mm to either side of a wall in which patches are asked
wrap = lambda x: x - np.round(x)


def own_numbers(folder):
    """The numbers of the part itself"""
    page = sorted(glob.glob(folder + "/**/index.html", recursive=True))[0]; t = open(page, encoding="utf-8").read(); head, _ = json.JSONDecoder().raw_decode(t[t.index("const A = ") + 10:]); n = head["pieces"]
    raw = gzip.open(os.path.dirname(page) + "/graph.bin").read(n * (2 if head.get("wide") else 1)); k = len(raw) // n
    return np.ascontiguousarray(np.frombuffer(raw, np.uint8).reshape(k, n).T).view("<i2" if k == 2 else "i1")[:, 0].astype(np.int16)


def events(part):
    """All places where the difference of the two counts changes along a sheet: (piece before, piece after, jump), with growing angle"""
    sure = (part.said[..., 1] >= W.SURE).all(1); apart = part.said[:, 0, 0].astype(int) - part.said[:, 1, 0]; out = []
    for by in (0, 1):
        k = np.flatnonzero(sure); k = k[np.lexsort((part.past[k], part.said[k, by, 0], part.layer[k]))]
        step = np.hypot(*np.diff(part.place[k, 1:], axis=0).T) * part.unit / 1000
        run = np.r_[0, np.cumsum((np.diff(part.layer[k]) != 0) | (np.diff(part.said[k, by, 0]) != 0) | (step > 1.0))]; d = apart[k]
        j = np.arange(WIDE - 1, len(k) - WIDE); j = j[run[j - WIDE + 1] == run[j + WIDE]]; j = j[d[j] != d[j + 1]]
        same = lambda v, a, b: np.mean([d[j + i] == v for i in range(a, b)], 0) >= 0.8
        j = j[same(d[j], 1 - WIDE, 1) & same(d[j + 1], 1, WIDE + 1)]
        out.append(np.stack([k[j], k[j + 1], d[j + 1] - d[j], np.full(len(j), by)], 1))
    return np.concatenate(out), apart, sure


def walls(part, ev):
    """The events that belong together: near each other, with the same jump"""
    at = (part.place[ev[:, 0]] + part.place[ev[:, 1]]) / 2; r = NEAR * 1000 / part.unit
    p = cKDTree(at).query_pairs(r, output_type="ndarray"); p = p[ev[p[:, 0], 2] == ev[p[:, 1], 2]]
    _, name = connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), (len(ev), len(ev))), directed=False)
    return name, at


def on_patches(part, about, zips):
    """The patch on which each piece of sheet lies, or -1"""
    try: p, n, patch, *_ = by_patches.vertices(zips, about, part.place[:, 0].min(), part.place[:, 0].max())
    except SystemExit: return np.full(len(part.place), -1)
    tree, out = cKDTree(p), np.full(len(part.place), -1)
    for s in np.array_split(np.arange(len(part.place)), len(part.place) // 100000 + 1):
        d, k = tree.query(part.place[s], k=4, distance_upper_bound=14)
        ok, k = np.isfinite(d), np.where(np.isfinite(d), k, 0); high = np.abs(((part.place[s][:, None] - p[k]) * n[k]).sum(2)); level = np.abs((part.normal[s][:, None] * n[k]).sum(2))
        cost = np.where(ok & (high < 2.5) & (level > 0.8), high + 0.04 * d, np.inf); b = cost.argmin(1); r = np.arange(len(s)); out[s] = np.where(np.isfinite(cost[r, b]), patch[k[r, b]], -1)
    return out


def votes(part, ev, name, at, patch, apart, sure, which):
    """Patches that go through a wall: for each, does it stay on one winding of ours, of theirs? -> [(cm2 or so, ours, theirs)]"""
    e = np.flatnonzero(name == which); have = np.flatnonzero(sure & (patch >= 0))
    if not len(have): return []
    d, k = cKDTree(at[e]).query(part.place[have], distance_upper_bound=STRIP * 1000 / part.unit); near = np.isfinite(d); have, k = have[near], e[k[near]]
    before, after = apart[ev[k, 0]], apart[ev[k, 1]]; side = np.where(apart[have] == before, 0, np.where(apart[have] == after, 1, -1)); out = []
    for p in np.unique(patch[have]):
        mine = have[patch[have] == p]; s = side[patch[have] == p]
        if min((s == 0).sum(), (s == 1).sum()) < 8: continue
        o = mine[0]; rel = [np.round(part.said[mine, u, 0] + part.past[mine] - part.said[o, u, 0] - part.past[o] - wrap(part.past[mine] - part.past[o])).astype(int) for u in (0, 1)]
        mode = lambda v: np.unique(v, return_counts=True)
        most = [[mode(r[s == q])[0][mode(r[s == q])[1].argmax()] for q in (0, 1)] for r in rel]
        out.append((int(min((s == 0).sum(), (s == 1).sum())), bool(most[0][0] == most[0][1]), bool(most[1][0] == most[1][1])))
    return out


WORK = ()


def at_place(j):
    views, asked, mm = WORK; w, k = asked[j]; part = views.session
    ours, theirs = views.at(k, 0), views.at(k, 1)
    if not ours or not theirs: return w, None
    q = runs_on.compare(views, float(part.place[k, 0]), ours, theirs, None, [runs_on.MEASURE], mm)[0]
    return w, q and (int(part.said[k, 0, 0]), round(q[0]["left"], 1), round(q[0]["theirs"][0], 3), round(q[0]["ours"][0], 3))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unrolling", nargs=2); ap.add_argument("--patches", nargs="+", default=[]); ap.add_argument("--parts", nargs="+", required=True); ap.add_argument("--asked", type=int, default=24); ap.add_argument("--least", type=int, default=40)
    ap.add_argument("--jobs", type=int, default=os.cpu_count()); ap.add_argument("--json"); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); t0, rng, table = time.time(), np.random.default_rng(0), []
    global WORK
    for address in a.parts:
        folder = W.fetched(address, "parts"); part = W.Part(folder); own = own_numbers(folder)
        if folder != address: subprocess.run(["rm", "-rf", folder], check=True)
        for u in a.unrolling:
            if u == "part": part.names.append("the part"); part.said = np.concatenate([part.said, np.stack([own, np.full(len(own), 1000, np.int16)], 1)[:, None]], 1)
            else: part.look_up(*u.split("=", 1))
        ev, apart, sure = events(part); name, at = walls(part, ev); many = np.bincount(name); big = [int(w) for w in np.argsort(-many) if many[w] >= a.least]
        patch = on_patches(part, part.about, a.patches) if a.patches else np.full(len(part.place), -1)
        asked = []
        for w in big:
            e = np.flatnonzero(name == w); e = rng.permutation(e)[: a.asked]
            asked += [(w, int(ev[q, rng.integers(2)])) for q in e]
        views, mm = W.Views(part), runs_on.BY * tl_strip.STEP * part.unit / 1000; WORK = views, asked, mm
        if a.dry: got = []
        else:
            with multiprocessing.get_context("fork").Pool(a.jobs) as pool: got = pool.map(at_place, range(len(asked)), chunksize=2)
        for w in big:
            e = np.flatnonzero(name == w); place = at[e]; v = votes(part, ev, name, at, patch, apart, sure, w); said = [q for u, q in got if u == w and q]
            row = dict(part=part.name, wall=w, seeds=[int(x) for x in ev[e[:: max(1, len(e) // 5)], 0][:5]], events=int(many[w]), jump=int(ev[e[0], 2]), windings=len(np.unique(part.said[ev[e, 0], 0, 0])), high=round(float(np.ptp(place[:, 0]) * part.unit / 1000), 1), middle=[round(float(x * 2 ** part.about["level"])) for x in np.median(place, 0)],
                       papyrus=said, patches=v, vote=[sum(q[1] and not q[2] for q in v), sum(q[2] and not q[1] for q in v), sum(q[1] and q[2] for q in v), sum(not q[1] and not q[2] for q in v)])
            if said:
                h, t, o = (np.array([q[i] for q in said]) for i in (1, 2, 3)); g = o - t; m = (g * h).sum() / h.sum(); s = np.sqrt((h**2 * (g - m) ** 2).sum()) / h.sum() if len(g) > 1 else 9
                row.update(ours=round(float((o * h).sum() / h.sum()), 3), theirs=round(float((t * h).sum() / h.sum()), 3), lead=round(float(m), 3), error=round(float(s), 3))
            table.append(row)
        print(f"{part.name}: {len(ev):,} events, {len(many)} walls, {len(big)} of at least {a.least} with {100 * sum(many[w] for w in big) / max(len(ev), 1):.0f} % of the events, {sum(1 for r in table if r['part'] == part.name and r['patches'])} of them with patches through them, {(patch >= 0).mean() * 100:.0f} % of the pieces on a patch; {(time.time() - t0) / 60:.0f} min", flush=True)
        for r in [r for r in table if r["part"] == part.name][:12]: print("   ", {k: v for k, v in r.items() if k not in ("part", "papyrus", "patches")}, flush=True)
    print("WALLS " + json.dumps(table), flush=True)
    if a.json: json.dump(table, open(a.json, "w"))


if __name__ == "__main__":
    main()
