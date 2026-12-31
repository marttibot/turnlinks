"""Why does the test see no lines of writing, not even where nobody doubts the sheet? Asked only at places where no number changes. Numbers only."""
import multiprocessing, os, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path[:0] = ["src", "src/eval"]
import tl_live, tl_strip, traced
import lines_run_on as L
from tl_marks import called, fibres as fibres_in

SCALES = {"70 to 180": lambda v: np.clip((v - 70) / 110, 0, 1), "as it is": lambda v: v / 255, "20 to 80": lambda v: np.clip((v - 20) / 60, 0, 1), "over 128": lambda v: (v > 128).astype(np.float32)}
MM = None


def raw(views, z, v):
    """The ink of one sheet as the map has it, 0 to 255, and where there is papyrus: pixels of 0.15 mm"""
    table = views.gather(z)
    views.look(table, np.unique(v["mine"]))
    ink, weight = tl_strip.put(table["pictures"][:, 1:], table["picture"][v["mine"]], v["col"], v["row"], v["shape"])
    ink, there = ink[0] * (weight > 0), (weight > 0).astype(np.float32)
    h, w = (n // L.BY for n in ink.shape)
    ink, there = (p[: h * L.BY, : w * L.BY].reshape(h, L.BY, w, L.BY).mean((1, 3)) for p in (ink, there))
    table["picture"][:], table["pictures"] = -1, None
    return ink / np.maximum(there, 1e-6), there


def ask(ink, there, scale):
    """How far do the profiles of two bands of 4 mm go together, by their distance; the same with every band turned upside down against the
    other; and along the lines instead of across them"""
    out = {}
    v = SCALES[scale](ink)
    for way in ("rows", "columns"):
        a, t = (v, there) if way == "rows" else (v.T, there.T)
        n = int(4 / MM); bands = range(0, a.shape[1] // n)
        prof, good = [], []
        for b in bands:
            much, sheet = (a[:, b * n:(b + 1) * n] * t[:, b * n:(b + 1) * n]).sum(1), t[:, b * n:(b + 1) * n].sum(1)
            f = lambda s: gaussian_filter1d(much, s / MM) / np.maximum(gaussian_filter1d(sheet, s / MM), 0.05 * n)
            prof.append(f(L.FINE) - f(L.COARSE)); good.append(sheet > 0.5 * n)
        for d in range(1, 9):
            r = []
            for b in bands:
                if b + d >= len(prof): break
                m = good[b] & good[b + d]
                if m.sum() * MM < 15: continue
                p, q = prof[b][m], prof[b + d][m]; k = np.sqrt((p * p).sum() * (q * q).sum())
                if k > 1e-6: r.append((p * q).sum() / k)
            out[way, d] = float(np.mean(r)) if r else np.nan
    return out


def one(k):
    views, places, number = WORK
    place = places[k]
    v = views.lie(place, number)
    if not v: return None
    ink, there = raw(views, place[2], v)
    t = there > 0.5
    if t.mean() < 0.4: return None
    return dict(papyrus=float(t.mean()), mean=float(ink[t].mean()), over70=float((ink[t] > 70).mean()), over128=float((ink[t] > 128).mean()), most=float(ink[t].max()), z=int(place[2] // 500), got={s: ask(ink, there, s) for s in SCALES})


def main():
    global WORK, MM
    t0 = time.time(); live = tl_live.Live(sys.argv[1]); MM = L.BY * tl_strip.STEP * live.unit / 1000
    fibres = [f for f in (traced.Fibre(live, q) for q in {called(f): f for f in fibres_in(sys.argv[2], live.about)}.values()) if len(f.points) > 1]
    traced.look_up(live, fibres); number = np.array(live.number)
    name, n = traced.ways(live, [])[0]
    _, _, calm = L.places_along(live, fibres, n, 2 * int(sys.argv[3]))
    live.close(); print(len(calm), "places,", round(time.time() - t0), "s; ink:", live.about["ink"], "MM", MM, "sense", live.sense, flush=True)
    views = L.Views(live); views.last = number
    print("the map", views.volumes[1].shape, views.volumes[1].chunks, "down", views.down, "outward", views.outward)
    places = sorted((tuple(q[1:]) for q in calm), key=lambda p: p[2]); WORK = views, places, number
    with multiprocessing.get_context("fork").Pool(4) as pool: got = [q for q in pool.map(one, range(len(places)), chunksize=5) if q]
    print(len(got), "sheets with papyrus;", round(time.time() - t0), "s")
    for key in ("papyrus", "mean", "over70", "over128", "most"): print(f"{key:8s}", np.quantile([q[key] for q in got], [0, .1, .25, .5, .75, .9, 1]).round(4))
    full = np.argsort([-q["over70"] for q in got])
    for what, some in (("all", got), ("the half with more ink", [got[k] for k in full[: len(full) // 2]]), ("the tenth with most", [got[k] for k in full[: max(5, len(full) // 10)]])):
        for s in SCALES:
            for way in ("rows", "columns"):
                print(f"{what:24s} {s:10s} {way:8s} " + " ".join(f"{4 * d}mm {np.nanmean([q['got'][s][way, d] for q in some]):+.2f}" for d in range(1, 9)))
    print("ink over 70 by height (500 planes):", {z: round(float(np.mean([q["over70"] for q in got if q["z"] == z])), 4) for z in sorted({q["z"] for q in got})})


if __name__ == "__main__":
    main()
