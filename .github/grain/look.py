"""Which measure of the papyrus itself knows a sheet again across a gap of some millimetres? Asked only at places where no number changes, to choose a measure
before it is used where one does. Numbers only."""
import itertools, multiprocessing, os, sys, threading, time
from collections import OrderedDict
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path[:0] = ["src", "src/eval"]
import tl_live, tl_strip, traced, vesdata
import lines_run_on as L
from tl_marks import called, fibres as fibres_in

BY = 2
DEPTHS = {"inner": (-1.0,), "a little inner": (-0.5,), "middle": (0.0,), "a little outer": (0.5,), "outer": (1.0,), "inner half": (-1.0, -0.5, 0.0)}
HALVES, GAPS, BANDS = (3.0, 6.0, 10.0), (1.0, 2.0), ((0.06, 0.5), (0.1, 0.8), (0.15, 1.5), (0.3, 4.0))
SLOPES = np.arange(-24, 25) / 200
REACH = 0.5  # mm
COMBOS = list(itertools.product(DEPTHS, HALVES, GAPS, BANDS))


class Kept:
    """An array whose last chunks stay in memory"""

    def __init__(self, array, many=260):
        self.array, self.many, self.shape, self.chunks, self.kept, self.lock = array, many, array.shape, array.chunks, OrderedDict(), threading.Lock()

    def chunk(self, i):
        with self.lock:
            if i in self.kept:
                self.kept.move_to_end(i)
                return self.kept[i]
        c = self.array.chunk(i)
        with self.lock:
            self.kept[i] = c
            while len(self.kept) > self.many: self.kept.popitem(last=False)
        return c


class Views(L.Views):
    @property
    def volumes(self):
        if "scan" not in self.__dict__:
            url, n, _ = vesdata.sources(self.live.about); self.scan = Kept(vesdata.level(url, n + 1))
        return [self.scan]


def picture(views, z, v):
    table = views.gather(z); views.look(table, np.unique(v["mine"]))
    p, w = tl_strip.put(table["pictures"], table["picture"][v["mine"]], v["col"], v["row"], v["shape"]); table["picture"][:], table["pictures"] = -1, None
    t = (w > 0).astype(np.float32); a, b = (n // BY for n in t.shape)
    p, t = (q[: a * BY, : b * BY].reshape(a, BY, b, BY).mean((1, 3)) for q in (p[0] * t, t))
    return p / np.maximum(t, 1e-6), t


def profile(p, t, side, slope, half, gap, band, mm):
    rows, m, near, far = len(p), p.shape[1] // 2, int(round(gap / mm)), int(round((gap + half) / mm))
    x = np.arange(m - far, m - near) if side == 0 else np.arange(m + near, m + far)
    at = np.arange(rows)[:, None] + np.round(slope * (x + .5 - m)).astype(int)[None]; inside = (at >= 0) & (at < rows); at = np.clip(at, 0, rows - 1)
    w = t[at, x] * inside; much, sheet = (p[at, x] * w).sum(1), w.sum(1)
    f = lambda s: gaussian_filter1d(much, s / mm) / np.maximum(gaussian_filter1d(sheet, s / mm), 0.05 * (far - near))
    return f(band[0]) - f(band[1]), sheet > 0.6 * (far - near)


def agree(a, b, on_a, on_b, by):
    n = len(a); i = np.arange(max(0, -by), min(n, n - by)); m = on_b[i] & on_a[i + by]
    if m.sum() < 40: return np.nan
    p, q = a[i + by][m], b[i][m]; p, q = p - p.mean(), q - q.mean()
    return float((p * q).sum() / max(np.sqrt((p * p).sum() * (q * q).sum()), 1e-9))


def one(k):
    views, places, number, mm = WORK; v = views.lie(places[k], number)
    if not v: return None
    out, side = {}, k % 2
    for depth, ds in DEPTHS.items():
        tl_strip.PAPYRUS = ds; p, t = picture(views, places[k][2], v)
        if (t > .5).mean() < 0.5: return None
        for half, gap, band in itertools.product(HALVES, GAPS, BANDS):
            many = [profile(p, t, side, s, half, gap, band, mm) for s in SLOPES]; j = int(np.argmax([q[o].var() if o.any() else 0 for q, o in many]))
            out[depth, half, gap, band] = (*many[j], *profile(p, t, 1 - side, SLOPES[j], half, gap, band, mm), SLOPES[j])
    return out


def main():
    global WORK
    t0 = time.time(); live = tl_live.Live(sys.argv[1]); mm = BY * tl_strip.STEP * live.unit / 1000
    fibres = [f for f in (traced.Fibre(live, q) for q in {called(f): f for f in fibres_in(sys.argv[2], live.about)}.values()) if len(f.points) > 1]
    traced.look_up(live, fibres); number = np.array(live.number); name, n = traced.ways(live, [])[0]
    _, _, calm = L.places_along(live, fibres, n, 2 * int(sys.argv[3])); live.close()
    views = Views(live); views.last = number; places = sorted((tuple(q[1:]) for q in calm), key=lambda p: p[2]); WORK = views, places, number, mm
    print(len(places), "places;", round(time.time() - t0), "s; other unrollings:", live.names, "; mm", mm, flush=True)
    with multiprocessing.get_context("fork").Pool(4) as pool: got = [q for q in pool.map(one, range(len(places)), chunksize=4) if q]
    print(len(got), "sheets;", round(time.time() - t0), "s", flush=True)
    rows, rng = [], np.random.default_rng(0); r = int(REACH / mm); pairs = [tuple(rng.choice(len(got), 2, replace=False)) for _ in range(600)]
    for c in COMBOS:
        def ask(i, j):
            a, b = got[i][c], got[j][c]; q = [agree(a[0], b[2], a[1], b[3], s) for s in range(-r, r + 1)]
            return (q[r], np.nanmax(q), abs(int(np.nanargmax(q)) - r) * mm) if np.isfinite(q).sum() > r else (np.nan,) * 3
        same = np.array([ask(i, i) for i in range(len(got))]); other = np.array([ask(i, j) for i, j in pairs])
        d = (np.nanmean(same[:, 0]) - np.nanmean(other[:, 0])) / np.sqrt((np.nanvar(same[:, 0]) + np.nanvar(other[:, 0])) / 2)
        rows.append((d, c, np.nanmean(same[:, 0]), np.nanmean(other[:, 0]), np.nanmean(same[:, 1]), np.nanmean(other[:, 1]), np.nanmean(same[:, 2] <= .16), np.nanmean(other[:, 2] <= .16), np.isfinite(same[:, 0]).sum()))
    for d, c, *v in sorted(rows, key=lambda q: -q[0])[:40] + sorted(rows, key=lambda q: -q[0])[-3:]:
        print(f"{d:5.2f}  {c[0]:15s} half {c[1]:4.0f} gap {c[2]:.0f} band {c[3][0]:.2f} to {c[3][1]:.1f}: at the same height {v[0]:+.2f} (others {v[1]:+.2f}), best within 0.5 mm {v[2]:+.2f} ({v[3]:+.2f}), best within 0.16 mm {100 * v[4]:.0f} % ({100 * v[5]:.0f} %); {v[6]} places")


if __name__ == "__main__":
    main()
