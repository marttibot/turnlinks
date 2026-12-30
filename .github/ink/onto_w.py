"""onto_w.py OURS OTHER OUT [--windings A:B] [--threads 2] [--fine]: the closed windings of OURS (tifxyz with support.tif, as published) on the surfaces of OTHER, with the numbers of OURS.
The same steps as src/tl_onto.py, but the "pieces of sheet" are the vertices of OURS that rest on a detected sheet with their number, so no run is needed; and only a few windings are held in memory."""
import argparse, json, os, re, sys, time, shutil
import numpy as np, tifffile
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
SRC = os.environ.get('TL', '/home/claude/work/tree/src'); sys.path.insert(0, SRC)
import tl_onto as O, tl_witness as W, tl_surfaces, tifxyz
ap = argparse.ArgumentParser(); ap.add_argument('ours'); ap.add_argument('other'); ap.add_argument('out'); ap.add_argument('--name', default='sheetwalk'); ap.add_argument('--windings'); ap.add_argument('--threads', type=int, default=2); ap.add_argument('--every', type=int, default=2); ap.add_argument('--fine', action='store_true'); ap.add_argument('--z', help='planes of the full scan A:B'); ap.add_argument('--parts', type=int, default=2); ap.add_argument('--um', type=float)
a = ap.parse_args(); t0 = time.time(); say = lambda *v, **m: print(f'[{time.time() - t0:5.0f} s]', *v, **{**m, 'flush': True}); UM = O.UM
tl_surfaces.library(a.threads)
names = sorted((w for w in os.listdir(a.ours + '/windings') if re.fullmatch(r'w[+-]\d+', w)), key=lambda w: int(w[1:]))
meta = json.load(open(f'{a.ours}/windings/{names[len(names) // 2]}/meta.json')); scan = meta['voxel_size_um']; q = meta['numbering']; to = lambda v: (np.asarray(v, float) + 0.5) * (scan / UM) - 0.5
core = to(q['core_end'])  # z, x, y
about = dict(core=[list(c) for c in core], chirality=q['chirality'], cut=q['cut_deg'], ct=meta['source'].split('volume ')[1])
O.Other.__init__.__defaults__  # (none)
class Other(O.Other):
    def __init__(self, folder, um):
        W.Unrolling.scan, W.Unrolling.other = scan, None
        self.u = W.Unrolling(folder, um, UM, core, about['chirality']); self.all, self.kept = self.u.windings, {}
        self.cut = self.u.sense * float(about['cut']) / 360; self.begin = self.cut % 1 - self.u.seam + np.round(self.u.seam)
other = Other(a.other, a.um); say(f'{len(names)} windings of ours, {len(other.all)} of {a.name}, counted {"outward" if other.u.sign > 0 else "inward"}, they begin at {360 * other.u.seam * other.u.sense % 360:.0f} degrees')
zlow, zhigh = (to([float(v) for v in a.z.split(':')]) if a.z else (-1e9, 1e9))
def ours(w):
    grid, support, m = tifxyz.load(f'{a.ours}/windings/{w}'); grid = to(grid)
    if a.z:
        rows = np.flatnonzero((np.nanmedian(grid[..., 0], 1) >= zlow) & (np.nanmedian(grid[..., 0], 1) <= zhigh)) if np.isfinite(grid).any() else []
        if len(rows) < 3: return None, None, m, None
        s = slice(rows[0], rows[-1] + 1); return grid[s], support[s], m, s
    return grid, support, m, slice(None)
# 1. the vertices of ours on detected sheets as pieces: what do they say of the other one's count?
cache = a.out + '/pieces.npz'; os.makedirs(a.out + '/windings', exist_ok=True)
if os.path.exists(cache): d = np.load(cache); place, number, further, sure = (d[k] for k in ('place', 'number', 'further', 'sure'))
else:
    P, N, K = [], [], []
    for w in names:
        g, s, _, _ = ours(w)
        if g is None: continue
        n = O.normals(g); e = a.every; m = (s[::e, ::e] == 2) & np.isfinite(n[::e, ::e]).all(-1); P.append(g[::e, ::e][m].astype(np.float32)); N.append(n[::e, ::e][m].astype(np.float32)); K.append(np.full(m.sum(), int(w[1:]), np.int32))
    P, N, K = np.concatenate(P), np.concatenate(N), np.concatenate(K); order = np.argsort(P[:, 0], kind='stable'); P, N, K = P[order], N[order], K[order]; say(f'{len(P) / 1e6:.1f} million places on detected sheets')
    said, sr = np.zeros(len(P), np.int16), np.zeros(len(P), np.int16); step = 300.0; lo = P[0, 0]; V = {}
    for low in np.arange(lo, P[-1, 0] + 1, step):  # a band of planes at a time
        i, j = np.searchsorted(P[:, 0], (low, low + step))
        if j <= i: continue
        v = other.u.vertices(low - 14, low + step + 14)
        if v is None: continue
        tree = cKDTree(v[0], balanced_tree=False, compact_nodes=False)
        for b in range(i, j, 400000): e = min(j, b + 400000); said[b:e], sr[b:e] = W.ask(other.u, v, tree, P[b:e], N[b:e], about['cut'] / 360)
        del v, tree
    ok = sr > 0; say(f'{100 * ok.mean():.0f} % of them lie on a surface of {a.name}'); place, number, further, sure = P[ok], K[ok], (said[ok] - K[ok]).astype(np.int16), sr[ok] / np.float32(1000)
    order = np.argsort(number, kind='stable'); place, number, further, sure = place[order], number[order], further[order], sure[order]; np.savez(cache, place=place, number=number, further=further, sure=sure)
u_, c_ = np.unique(further, return_counts=True); say('the other count less ours:', {int(x): f'{100 * y / len(further):.1f} %' for x, y in zip(u_, c_) if y > 0.005 * len(further)})
map_ = O.Map(place, number, further, sure, np.zeros(len(place), bool), other=other, say=say)
np.savez_compressed(a.out + '/map.npz', field=map_.field.astype(np.int16), low=map_.low, top=map_.top)
# 2. winding by winding, kept on the disk
some = names if not a.windings else [w for w in names if int(a.windings.split(':')[0]) <= int(w[1:]) <= int(a.windings.split(':')[1])]; tmp = a.out + '/tmp'; os.makedirs(tmp, exist_ok=True); before, seen, there = None, np.zeros(2), {}
for w in some:
    k = int(w[1:]); grid, support, m, s = ours(w)
    if grid is None: continue
    i = slice(*np.searchsorted(number, (k, k + 1))); pieces = place[i], further[i], sure[i]
    grid = O.filled(grid, support == 2, k, pieces, other, map_, a.threads); done = O.lay(grid, k, pieces, other, map_, before, a.threads)
    if done is None: continue
    fine = done[0].astype(np.float32); np.save(f'{tmp}/{k}.fine.npy', fine); np.save(f'{tmp}/{k}.on.npy', done[1]); before = O.side_of(fine, other, done[1]); seen += done[1].sum(), np.isfinite(fine).all(-1).sum(); there[k] = w
    if len(there) % 5 == 0: say(f'{len(there)} of {len(some)} windings, {100 * seen[0] / seen[1]:.0f} % of them on a surface of {a.name}')
# 3. windings without a surface of the other one give way (squeezed() of tl_onto.py, with the sides made when they are needed)
sides = {}
def fine_of(k): return np.load(f'{tmp}/{k}.fine.npy')
def side(k):
    if k not in there: return None
    if k not in sides:
        while len(sides) > 2: sides.pop(next(iter(sides)))
        sides[k] = O.side_of(fine_of(k), other)
    return sides[k]
def give_way(k, inward):
    fine, on = fine_of(k), np.load(f'{tmp}/{k}.on.npy'); own = np.isfinite(fine).all(-1) & ~on
    if not own.any(): return
    s, normal = np.nonzero(own), np.nan_to_num(O.normals(fine)); p = fine[s].astype(float); n = other.outward(p, normal[s])
    def ask(j, low, high): q = side(j); return O.above(p, n, q, a.threads, low, high) if q is not None else np.full(len(p), np.nan)
    most, least = np.nan_to_num(ask(k + 1, -O.UP, 30) - O.LEAST, nan=np.inf), np.full(len(p), -np.inf)
    if not inward:
        least = np.nan_to_num(ask(k - 1, -30, O.UP) + O.LEAST, nan=-np.inf); tight = least > most; least[tight] = most[tight] = (least[tight] + most[tight]) / 2
    move = np.clip(0, least, most)
    if np.abs(move).max() < 0.05: return
    flat = np.zeros(own.shape); flat[s] = np.minimum(move, 0) if inward else np.maximum(move, 0)
    soft = (ndi.gaussian_filter(flat, 1.5) / np.maximum(ndi.gaussian_filter(own.astype(float), 1.5), 1e-3))[s]
    move = np.clip(np.minimum(move, soft) if inward else np.where(move >= 0, np.maximum(move, soft), move), least, most)
    fine[s] = p + move[:, None] * n; np.save(f'{tmp}/{k}.fine.npy', fine.astype(np.float32)); sides.pop(k, None)
for k in sorted(there, reverse=True): give_way(k, True)
say('given way inward')
for k in sorted(there): give_way(k, False)
say('given way outward')
# 4. written
e, report = 1 if a.fine else 2, {}
for k, w in sorted(there.items()):
    _, support, m, s = ours(w); fine = (fine_of(k)[::e, ::e] + 0.5) * (UM / scan) - 0.5; on = np.load(f'{tmp}/{k}.on.npy')[::e, ::e]; ok = np.isfinite(fine).all(-1)
    tr = f'{a.ours}/windings/{w}/trust.tif'; trust = tifffile.imread(tr)[s] if os.path.exists(tr) else None; twice = (lambda v: np.repeat(np.repeat(v, 2, 0), 2, 1)[:ok.shape[0], :ok.shape[1]]) if a.fine else (lambda v: v[:ok.shape[0], :ok.shape[1]])
    sup = np.where(ok, np.maximum(twice(support), 1), 0).astype(np.uint8); sup[ok & on & (sup != 2)] = 4; z, y, x = np.moveaxis(np.nan_to_num(fine), -1, 0)
    gone = ('format', 'type', 'uuid', 'name', 'scale', 'bbox', 'area_vx2', 'area_cm2', 'area_cm2_by_support', 'area_cm2_by_trust', 'voxel_size_um', 'coordinates', 'winding_column_ranges'); more = {key: v for key, v in m.items() if key not in gone}; more['on_the_surfaces_of'] = a.name; more['support_note'] = more.get('support_note', '').replace(', 0 outside', f', 4 on a surface of {a.name}, 0 outside')
    r = tifxyz.save(f'{a.out}/windings/{w}', x, y, z, sup, O.KINDS, 1 / m['scale'][0] / (2 if a.fine else 1), m['voxel_size_um'], more, twice(trust) if trust is not None else None, a.parts); report[k] = dict(area_cm2=round(r['area_cm2'], 3), **r['area_cm2_by_support'])
json.dump(dict(turns=len(report), area_cm2=round(sum(r['area_cm2'] for r in report.values()), 1), on_the_surfaces_of=a.name, share_on=round(float(seen[0] / seen[1]), 4), by_turn=report), open(a.out + '/surfaces.json', 'w'), indent=1); shutil.rmtree(tmp)
say(f"{len(report)} closed windings, {sum(r['area_cm2'] for r in report.values()):,.0f} cm2, {100 * seen[0] / seen[1]:.0f} % of them on a surface of {a.name}: {a.out}")
