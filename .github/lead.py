"""Does every registration in tl_vc3d.OTHERS lead to the same papyrus? Blocks of 0.8 mm are cut out of our scan at random places, the same places are
looked up in the other one through its matrix, and the two are compared: how alike they are (1: the same), and how far apart they still lie."""
import glob, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import ndimage as ndi
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path[:0] = [ROOT + "/src"]
import tl_vc3d, vesdata
from vz import BUCKET
N, MANY, FIND = 42, 60, 10  # voxels of a block at about 19 um, places, voxels that a block may lie off
rng = np.random.default_rng(7); configs = [json.load(open(f)) for f in sorted(glob.glob(ROOT + "/configs/*.json"))]


def volumes(scroll):
    page = vesdata.fetch(f"{BUCKET}?list-type=2&delimiter=/&prefix={scroll}/volumes/") or b""
    return {m[:14]: m for m in re.findall(r"<Prefix>[^<]*/volumes/([^</]+)/</Prefix>", page.decode())}


class Scan:
    def __init__(self, scroll, name):
        self.um = float(re.search(r"([\d.]+)um", name)[1]); self.n = max(0, round(np.log2(19.2 / self.um))); self.url = f"{BUCKET}{scroll}/volumes/{name}"
        self.a = vesdata.level(self.url, self.n); self.per = 2**self.n; self.name = name

    def read(self, low, high):
        low, high = np.maximum(np.floor(low).astype(int), 0), np.minimum(np.ceil(high).astype(int) + 1, self.a.shape)
        return (None, low) if (high - low < 3).any() else (np.asarray(self.a[tuple(slice(i, j) for i, j in zip(low, high))]).astype(np.float32), low)


def compare(ours, other, m, p):
    """p: x y z in voxels of our scan. None: not in the other one. Else how alike before and after a shift, and the shift, um"""
    c = (np.array(p)[::-1] + 0.5) / ours.per - 0.5; half = N / 2
    a, low = ours.read(c - half, c + half)
    if a is None or min(a.shape) < N or (a > 0).mean() < 0.9 or a.std() < 4:
        return None
    grid = np.stack(np.meshgrid(*(np.arange(s) + l for s, l in zip(a.shape, low)), indexing="ij"), -1).reshape(-1, 3); full = (grid + 0.5) * ours.per - 0.5
    q = full[:, ::-1] @ np.array(m).reshape(3, 4)[:, :3].T + np.array(m).reshape(3, 4)[:, 3]; there = (q[:, ::-1] + 0.5) / other.per - 0.5
    if (there.min(0) < 1).any() or (there.max(0) > np.array(other.a.shape) - 2).any():
        return None
    b, lo = other.read(there.min(0) - 1, there.max(0) + 1)
    if b is None or (b > 0).mean() < 0.8:
        return None
    s = other.um * other.per / (ours.um * ours.per); b = ndi.gaussian_filter(b, 0.5 / s) if s < 0.7 else b
    b = ndi.map_coordinates(b, (there - lo).T, order=1, mode="nearest").reshape(a.shape)
    norm = lambda v: (v - v.mean()) / max(v.std(), 1e-6)
    a, b = norm(a), norm(b); here = float((a * b).mean()); w = np.ix_(*[np.hanning(k) for k in a.shape]); w = w[0] * w[1] * w[2]
    f = np.fft.rfftn(a * w).conj() * np.fft.rfftn(b * w); r = np.fft.irfftn(f / (np.abs(f) + 1e-3 * np.abs(f).max()), a.shape)
    near = np.stack(np.meshgrid(*[np.arange(-FIND, FIND + 1)] * 3, indexing="ij"), -1).reshape(-1, 3); k = near[r[tuple(near.T)].argmax()]
    best = max(((float((a[tuple(slice(max(0, -d), s_ - max(0, d)) for d, s_ in zip(k, a.shape))] * b[tuple(slice(max(0, d), s_ + min(0, d)) for d, s_ in zip(k, a.shape))]).mean()), tuple(k)), (here, (0, 0, 0))))
    return here, best[0], np.linalg.norm(best[1]) * ours.um * ours.per


def one(volume, base, text):
    about = next(c for c in configs if base in c["ct"]); scroll = about["ct"].split("/")[0]; names = volumes(scroll); m = [float(v) for v in text.split()] or [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
    if volume not in names:
        return f"{volume} {scroll}: not in the open data ({len(names)} volumes)"
    ours, other = Scan(scroll, names[base]), Scan(scroll, names[volume]); core = np.array([[c[0], c[1], c[2]] for c in about["core"]], float); unit = 2 ** vesdata.ct_level(about); out = {"as it is": [], "the other way round": []}
    z = np.linspace(*np.percentile(core[:, 0], (4, 96)), 4000); x, y = (np.interp(z, core[:, 0], core[:, i]) for i in (1, 2))
    for way, lead in (("as it is", m), ("the other way round", tl_vc3d.inverse(m))):
        def ask(i):
            r, a, k = np.random.default_rng(i).uniform(1.5, 12) * 1000 / (unit * ours.um), np.random.default_rng(i + 9999).uniform(0, 2 * np.pi), np.random.default_rng(i + 5555).integers(0, len(z))
            try:
                return compare(ours, other, lead, [(v + 0.5) * unit - 0.5 for v in (x[k] + r * np.cos(a), y[k] + r * np.sin(a), z[k])])
            except Exception as e:  # noqa: BLE001
                return repr(e)[:80]
        with ThreadPoolExecutor(8) as pool:
            for lot in range(0, 40 * MANY, MANY):
                got = list(pool.map(ask, range(lot, lot + MANY))); out[way] += [g for g in got if isinstance(g, tuple)]; bad = [g for g in got if isinstance(g, str)]
                if len(out[way]) >= MANY or (way != "as it is" and lot >= 5 * MANY) or (lot >= 12 * MANY and len(out[way]) < 3):
                    break
        if bad: print("  ", volume, way, len(bad), "not read:", bad[0], flush=True)
    said = f"{volume} {scroll} ({other.um} um, ours {base} {ours.um} um)"
    for way, g in out.items():
        g = np.array(g).reshape(-1, 3); good = g[:, 1] > 0.5 if len(g) else []
        said += f" | {way}: {len(g)} places" + (f", alike {np.median(g[:, 0]):.2f}, after a shift {np.median(g[:, 1]):.2f}; shift {np.median(g[good, 2]) if good.any() else np.nan:.0f} um, 90 % within {np.percentile(g[good, 2], 90) if good.any() else np.nan:.0f} ({good.sum()} clear)" if len(g) else "")
    return said


t0 = time.time(); some = sys.argv[1:] or list(tl_vc3d.OTHERS)
for v in some:
    try:
        print(one(v, *tl_vc3d.OTHERS[v]), f"[{time.time() - t0:.0f} s]", flush=True)
    except Exception as e:  # noqa: BLE001
        print(v, "FAILED", repr(e)[:300], flush=True)
