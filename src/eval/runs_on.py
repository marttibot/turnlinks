#!/usr/bin/env python3
"""On which of two sheets does the papyrus run on?  Used by whose_sheet.py and grain_runs_on.py.  Part of TurnLinks, MIT licence.

A sheet of papyrus is a layer of fibres that run along the winding for centimetres, each at a height of its own, brighter and darker
ones. So from top to bottom it has a pattern like a bar code, and this pattern goes on where the sheet goes on. Two unrollings follow
the same sheet up to some place, and beyond it two different ones. Which of the two has the pattern?

1. Both are laid flat around the place (tl_strip.py), piece of sheet by piece of sheet. On one side of a border they have the same
   pieces, on the other side each has pieces of its own. The border is followed up and down from the place (border()).
2. Three halves are cut out beside it, HALF mm wide, beginning GAP mm from it: the pieces that both have; those that only the first has;
   those that only the second has. Of the last two only that papyrus counts which is there in both.
3. In every half the scan is averaged along the fibres, at some depths of the sheet. That gives a profile from top to bottom. How the
   fibres slope is read from the half that both have.
4. together: how far does the profile of either half go up and down with that of the common one, at the same height? 1: they are the same.
             0: they know nothing of each other. The mean of all depths
   at once:  is this the height at which they fit best, to ONCE mm, among all within SHIFT mm up and down?
At a place where the two agree there is no border. There the line goes straight up and down, both halves are of the papyrus that both
have, and as much of the height counts as a border has, drawn by lot. So well does the papyrus run on where nobody doubts the sheet.
"""

import os
import sys
import threading
from collections import OrderedDict

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import lines_run_on as lines
import tl_strip
import vesdata
from vz import address

AROUND = lines.AROUND  # mm around a place are laid flat
GAP, HALF = 1.0, float(os.environ.get("TL_HALF", 3.0))  # mm: so far from the border the two halves begin (our own solver has looked at the fibres up to 0.9 mm from it), and as wide they are
ROW, COL = 0.5, 0.25  # mm: cells in which the pieces are counted when the border is followed
ASIDE = 5.0  # mm: so far to either side of the place it may go
LEAN = 2  # cells to the side from one row to the next at most
THERE = 0.5  # of a row of a half is papyrus at least
LEAST, HIGH = 4.0, 8.0  # mm of height: so much at least must be left at a border; and so much is taken where there is none
BY = 2  # so many pixels of a strip together are one here
SLOPES = np.arange(-24, 25) / 200  # the fibres may run up or down a little
FREE = 1.0, 0.5  # mm above and below a traced fibre, and to either side of its points, are left out (grain_runs_on.py)
SHIFT, ONCE = 0.5, 0.16  # mm
DEEP = {"middle": (0.0,), "inside": (-2.0, -1.5, -1.0), "inner half": (-1.0, -0.5, 0.0), "outer": (0.5, 1.0, 1.5), "outside": (1.0, 1.5, 2.0)}  # voxels of the scan, 0.037 mm, from the middle of a detected sheet; outward is positive
MEASURE = ("inside", "inner half", "outer"), (0.2, 2.5), True  # the depths; what is kept of a profile, in mm; and whether all depths together say how the fibres slope


class Kept:
    """An array whose last chunks stay in memory"""

    def __init__(self, array, many=150):
        self.array, self.many, self.shape, self.chunks = array, many, array.shape, array.chunks
        self.kept, self.lock = OrderedDict(), threading.Lock()

    def chunk(self, i):
        with self.lock:
            if i in self.kept:
                self.kept.move_to_end(i)
                return self.kept[i]
        c = self.array.chunk(i)
        with self.lock:
            self.kept[i] = c
            while len(self.kept) > self.many:
                self.kept.popitem(last=False)
        return c


class Views(lines.Views):
    """Sheets laid flat, and the scan on them"""

    traced = np.zeros(0, int)  # the pieces beside the points of traced fibres

    @property
    def volumes(self):
        if "scan" not in self.__dict__:
            about = self.live.about  # the small copy of the community mirror, or the original
            url = f"{vesdata.VOLCOMP}/{about['scroll']}/volumes/{os.path.basename(about['ct'].rstrip('/'))}"
            if vesdata.fetch(url + "/zarr.json") is None:
                url = address(about["ct"].rstrip("/"))
            self.scan = Kept(vesdata.level(url, vesdata.ct_level(about) + 1))
        return [self.scan]

    def pictures(self, z, *views):
        """The scan on such sheets, near the place, and how much of a pixel of 0.08 mm is papyrus that counts"""
        table, mm, out = self.gather(z), tl_strip.STEP * self.live.unit / 1000, []
        near = [np.abs(v["col"] - v["shape"][1] / 2) * mm < ASIDE + GAP + HALF + 1 for v in views]
        self.look(table, np.unique(np.concatenate([v["mine"][n] for v, n in zip(views, near)])))
        for v, n in zip(views, near):
            p, weight = tl_strip.put(table["pictures"], table["picture"][v["mine"][n]], v["col"][n], v["row"][n], v["shape"])
            there = weight > 0
            if len(self.traced):
                on, fibre = n & np.isin(table["node"][v["mine"]], self.traced), np.zeros(v["shape"], bool)
                r, c = v["row"][on].astype(int), v["col"][on].astype(int)
                some = (r >= 0) & (r < v["shape"][0]) & (c >= 0) & (c < v["shape"][1])
                fibre[r[some], c[some]] = True
                there &= ~maximum_filter(fibre, [2 * int(f / mm) + 1 for f in FREE])
            there = there.astype(np.float32)
            h, w = (n // BY for n in there.shape)
            p, there = (q[: h * BY, : w * BY].reshape(h, BY, w, BY).mean((1, 3)) for q in (p[0] * there, there))
            out.append((p / np.maximum(there, 1e-6), there))
        table["picture"][:], table["pictures"] = -1, None  # the next place has other pieces
        return out


def only(v, w, same):
    """Of the pieces of one view those that the other has, too (same), or that it does not have"""
    some = np.isin(v["mine"], w["mine"]) == same
    return dict(v, **{n: v[n][some] for n in ("mine", "col", "row")})


def level(layer, ours, theirs, mm):
    """Each view has laid its sheet flat for itself, so the pieces that both have lie at other columns in the one than in the other: by a
    little, and layer by layer by another way. Both are moved by half of it. Answers the pieces that both have, those of the first alone
    and those of the second alone. layer: of every piece in the table"""
    _, i, j = np.intersect1d(ours["mine"], theirs["mine"], assume_unique=True, return_indices=True)
    off, at = ours["col"][i] - theirs["col"][j], layer[ours["mine"][i]]
    near = np.abs((ours["col"][i] + theirs["col"][j] - ours["shape"][1]) / 2) * mm < 2 * ASIDE
    first, last = min(layer[v["mine"]].min() for v in (ours, theirs)), max(layer[v["mine"]].max() for v in (ours, theirs))
    known = [(k, np.median(off[near & (at == k)])) for k in range(first, last + 1) if (near & (at == k)).sum() > 4]
    if not known:
        return None
    way = np.interp(np.arange(first, last + 1), *np.array(known).T)
    ours, theirs = (dict(v, col=(v["col"] + sign * way[layer[v["mine"]] - first] / 2).astype(np.float32)) for v, sign in ((ours, -1), (theirs, 1)))
    both = dict(ours, mine=ours["mine"][i], row=ours["row"][i], col=(ours["col"][i] + theirs["col"][j]) / 2)
    return both, only(ours, theirs, False), only(theirs, ours, False)


def border(common, first, second, mm):
    """Where do two unrollings part, row by row? The pieces that both have lie on one side, those of the one and of the other on the other side.
    Answers the border in mm from the place for every row of ROW mm, and the side on which they differ (1 right, -1 left). It is the way
    up and down from the place that has the fewest pieces on the wrong side and the most on the right one (dynamic programming)"""
    rows, cols = int(2 * AROUND / ROW), int(2 * (ASIDE + GAP + HALF + 1) / COL)

    def count(v):
        r, c = (v["row"] * mm / ROW).astype(int), np.floor((v["col"] - v["shape"][1] / 2) * mm / COL).astype(int) + cols // 2
        there = (r >= 0) & (r < rows) & (c >= 0) & (c < cols)
        n = np.bincount(r[there] * cols + c[there], minlength=rows * cols).reshape(rows, cols)
        return np.cumsum(np.pad(n, ((0, 0), (1, 0))), 1)

    common, first, second = count(common), count(first), count(second)
    wide, far = int((GAP + HALF) / COL), int(ASIDE / COL)
    ways = np.arange(-far, far + 1)
    within = lambda n, a, b: n[:, ways + cols // 2 + b] - n[:, ways + cols // 2 + a]
    step = 0.5 * np.abs(np.arange(-LEAN, LEAN + 1))[:, None]
    best = None
    for side in (1, -1):
        this, that = ((-wide, 0), (0, wide)) if side > 0 else ((0, wide), (-wide, 0))  # where both have the same; and where they differ
        cost = within(common, *that) + within(first, *this) + within(second, *this) - within(common, *this) - 0.5 * (within(first, *that) + within(second, *that))
        way, total = np.zeros(rows, int), 0.0
        for order in (range(rows // 2, rows), range(rows // 2, -1, -1)):  # from the place down, and up
            sofar, back = np.where(np.abs(ways) * COL <= 0.75, cost[order[0]], np.inf), []
            for r in order[1:]:
                ahead = np.pad(sofar, LEAN, constant_values=np.inf)
                moved = np.stack([ahead[LEAN - k : LEAN - k + len(ways)] for k in range(-LEAN, LEAN + 1)]) + step  # it comes from k cells further left
                back.append(moved.argmin(0))
                sofar = moved.min(0) + cost[r]
            at = int(sofar.argmin())
            total += sofar[at]
            for r, b in zip(order[:0:-1], back[::-1]):
                way[r] = at
                at -= int(b[at]) - LEAN
            way[order[0]] = at
        if best is None or total < best[0]:
            best = total, side, way
    return (best[2] - far) * COL, best[1]


def half(p, there, x0, side, slope, band, mm):
    """The profile of one half, from top to bottom, along lines with this slope through the border (x0, pixels from the middle, for every
    row): smoothed, less what is around it. And the rows in which there is papyrus enough"""
    rows = len(p)
    d = np.arange(round(GAP / mm), round((GAP + HALF) / mm)) + 0.5
    x = np.floor(p.shape[1] / 2 + x0[:, None] + side * d[None]).astype(int)
    y = np.arange(rows)[:, None] + np.round(slope * side * d).astype(int)[None]
    inside = (y >= 0) & (y < rows) & (x >= 0) & (x < p.shape[1])
    x, y = np.clip(x, 0, p.shape[1] - 1), np.clip(y, 0, rows - 1)
    w = there[y, x] * inside
    much, sheet = (p[y, x] * w).sum(1), w.sum(1)
    fine, coarse = (gaussian_filter1d(much, s / mm) / np.maximum(gaussian_filter1d(sheet, s / mm), 0.05 * len(d)) for s in band)
    return fine - coarse, sheet > THERE * len(d)


def agree(a, b, by, mm):
    """How far two profiles go up and down together, b moved down by so many pixels"""
    n = len(a[0])
    i = np.arange(max(0, -by), min(n, n - by))
    both = b[1][i] & a[1][i + by]
    if both.sum() * mm < LEAST:
        return np.nan
    p, q = a[0][i + by][both], b[0][i][both]
    p, q = p - p.mean(), q - q.mean()
    return float((p * q).sum() / max(np.sqrt((p * p).sum() * (q * q).sum()), 1e-9))


def fits(a, b, mm):
    """together, and at once: a, b: for every depth a profile and the rows that count"""
    r = int(SHIFT / mm)
    q = np.mean([[agree(p, o, s, mm) for s in range(-r, r + 1)] for p, o in zip(a, b)], 0)
    return (float(q[r]), float(abs(int(np.nanargmax(q)) - r) * mm <= ONCE)) if np.isfinite(q[r]) else (np.nan, np.nan)


def judge(pictures, x0, side, use, measure, mm):
    """pictures: depth -> those of the half that both have, of that which only the second has, only the first, and of the sheets beside the
    first, if they are asked. Answers how well each continues the common half, and the profiles; or None if too little is left"""
    depths, band, joint = measure
    known = {d: [(wave, on & use) for wave, on in (half(*pictures[d][0], x0, -side, s, band, mm) for s in SLOPES)] for d in depths}  # for every slope
    clear = np.zeros((len(depths), len(SLOPES)))
    for n, d in enumerate(depths):
        high = np.array([wave[on].var() if on.sum() * mm >= LEAST else 0 for wave, on in known[d]])
        clear[n] = high / max(high.max(), 1e-9)
    if not clear.any(1).all():
        return None
    best = [int(clear.sum(0).argmax())] * len(depths) if joint else clear.argmax(1)
    one = [known[d][k] for d, k in zip(depths, best)]

    def new(which, *there):  # the profiles of a half, where all of these have papyrus
        out = []
        for d, k in zip(depths, best):
            wave, on = half(pictures[d][which][0], np.prod([pictures[d][t][1] for t in there], 0), x0, side, SLOPES[k], band, mm)
            out.append((wave, on & use))
        return out

    second, first = new(1, 1, 2), new(2, 1, 2)
    said = dict(theirs=fits(one, second, mm), ours=fits(one, first, mm), left=float((first[0][1] & one[0][1]).sum() * mm), beside=[])
    if said["left"] < LEAST or not np.isfinite([said["theirs"][0], said["ours"][0]]).all():
        return None
    for t in range(3, len(pictures[depths[0]])):
        q = fits(one, new(2, 2, t), mm)[0], fits(one, new(t, 2, t), mm)[0]
        if np.isfinite(q).all():
            said["beside"].append(q)
    return said, (one, first)


def compare(views, z, ours, theirs, calm, measures, mm, beside=()):
    """What the papyrus says at one place, by one measure or more: for each what judge() answers. calm: a number for the lot, at a place where
    the two agree. beside: views of the sheets beside ours"""
    sheets = level(views.gather(z)["layer"], ours, theirs, mm / BY)
    if sheets is None:
        return [None] * len(measures)
    both, first, second = sheets
    if calm is None:
        (way, side), sheets = border(both, first, second, mm / BY), (both, second, first)
    else:
        way, side, sheets = np.zeros(int(2 * AROUND / ROW)), 1 if np.random.default_rng(calm).integers(2) else -1, (both, both, both)
    if min(len(v["mine"]) for v in sheets) < 20:
        return [None] * len(measures)
    pictures = {}
    for d in dict.fromkeys(d for m in measures for d in m[0]):
        tl_strip.PAPYRUS = DEEP[d]
        pictures[d] = views.pictures(z, *sheets, *beside)
    high = len(pictures[d][0][0])
    x0 = gaussian_filter1d(np.interp((np.arange(high) + 0.5) * mm / ROW - 0.5, np.arange(len(way)), way), 0.5 / mm) / mm
    use = np.ones(high, bool)
    if calm is not None:
        there = [half(*pictures[d][0], x0, q, 0.0, (0.2, 2.5), mm)[1] for q in (1, -1)]
        on = np.flatnonzero(there[0] & there[1])
        if not len(on):
            return [None] * len(measures)
        begin = on[0] + int(np.random.default_rng(calm + 1000).integers(max(on[-1] - on[0] - int(HIGH / mm), 0) + 1))
        use = (np.arange(high) >= begin) & (np.arange(high) < begin + int(HIGH / mm))
    return [judge(pictures, x0, side, use, m, mm) for m in measures]


def by_chance(kept, mm, times=3000):
    """The common half of one place, beside the continuation (ours) at another: together and at once, every pair"""
    rng, out = np.random.default_rng(0), []
    for _ in range(times if len(kept) > 1 else 0):
        i, j = rng.choice(len(kept), 2, replace=False)
        q = fits(kept[i][0], kept[j][1], mm)
        if np.isfinite(q[0]):
            out.append(q)
    return np.array(out) if out else np.zeros((1, 2))


def told(what, first, second, some, chance):
    """What came out for some places; every place counts by the height that is left. some: what judge() says, with "area" and "wide", names of
    the places that are not independent of each other"""
    if len(some) < 5:
        print(f"{what}: {len(some)} places, too few", flush=True)
        return dict(places=len(some))
    h, t = np.array([q["left"] for q in some]), np.array([[q[k] for k in ("theirs", "ours")] for q in some])  # place, theirs or ours, together or at once
    mean = lambda v, w=h: float((v * w).sum() / w.sum())

    def range_of(v, key, of=some, w=h):  # 95 %, from drawings of whole areas
        area, rng = np.array([q[key] for q in of]), np.random.default_rng(0)
        groups = [np.flatnonzero(area == n) for n in np.unique(area)]
        drawn = [np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))]) for _ in range(2000)]
        return np.quantile([mean(v[d], w[d]) for d in drawn], (0.025, 0.975)).round(3).tolist()

    gain = t[:, 1, 0] - t[:, 0, 0]
    out = dict(places=len(some), areas=len({q["area"] for q in some}), wide=len({q["wide"] for q in some}), height=round(float(np.median(h)), 1), chance=[round(float(v), 3) for v in chance])
    out.update(theirs=round(mean(t[:, 0, 0]), 3), ours=round(mean(t[:, 1, 0]), 3), lead=[round(mean(gain), 3), *range_of(gain, "wide")], lead_by_areas=range_of(gain, "area"))
    out.update(at_once=[round(mean(t[:, k, 1]), 3) for k in (0, 1)], better=[int((gain > 0).sum()), int((gain < 0).sum())])
    print(f"{what}: {out['places']} places in {out['areas']} areas, {out['height']:.0f} mm high (median): together {out['theirs']:+.3f} on {second}, {out['ours']:+.3f} on {first} (lead {out['lead'][0]:+.3f}, 95 % {out['lead'][1]:+.3f} to {out['lead'][2]:+.3f});"
          f" {first} fits better at {out['better'][0]}, {second} at {out['better'][1]}; at once {100 * out['at_once'][0]:.0f} and {100 * out['at_once'][1]:.0f} %; by chance {chance[0]:+.3f}, {100 * chance[1]:.0f} %", flush=True)
    pairs, of = [(q["left"], *v) for q in some for v in q["beside"]], [q for q in some for _ in q["beside"]]
    three = [q for q in some if len(q["beside"]) == 2]
    if len(pairs) > 5 and three:
        w, new, other = np.array(pairs).T
        best = sum(all(v[0] > v[1] for v in q["beside"]) for q in three)
        out.update(beside=[len(pairs), round(mean(new, w), 3), round(mean(other, w), 3)], beside_lead=range_of(new - other, "wide", of, w), best_of_three=[best, len(three)])
        print(f"  the sheets beside it, where both have papyrus ({len(pairs)}): {first} {out['beside'][1]:+.3f}, the next one {out['beside'][2]:+.3f} (lead 95 % {out['beside_lead'][0]:+.3f} to {out['beside_lead'][1]:+.3f}); of the three {first} fits best"
              f" at {best} of {len(three)} places ({100 * best / len(three):.0f} %)", flush=True)
    return out


def choose(tried, measures, mm):
    """Which measure tells the sheet that runs on from the next one, inward or outward, at the same place? tried: for places where nobody
    doubts, what compare() answers with the sheets beside it. clear: the mean lead over the next sheet, in standard deviations of the lead"""
    for i, (depths, band, joint) in enumerate(measures):
        some = [q[i] for q in tried if q[i]]
        pairs = np.array([(q[0]["left"], *v) for q in some for v in q[0]["beside"]]).reshape(-1, 3)
        if len(some) < 5 or len(pairs) < 5:
            continue
        h, same, other = np.array([q[0]["left"] for q in some]), np.array([q[0]["ours"] for q in some]), by_chance([q[1] for q in some], mm, 1000)
        lead = pairs[:, 1] - pairs[:, 2]
        print(f"MEASURE {' + '.join(depths)} | {band[0]:.2f} to {band[1]:.1f} | {'joint' if joint else 'each'} | clear {lead.mean() / lead.std():.3f}, lead {lead.mean():+.3f}, the sheet {pairs[:, 1].mean():+.3f}, the next one {pairs[:, 2].mean():+.3f}, another place {other[:, 0].mean():+.3f},"
              f" the sheet is ahead at {100 * (lead > 0).mean():.0f} %, at once {100 * same[:, 1].mean():.0f} % ({100 * other[:, 1].mean():.0f} %); {len(some)} places, {len(pairs)} pairs, {np.median(h):.0f} mm high", flush=True)
