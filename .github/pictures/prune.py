"""prune.py RUN OUT : the strips of a run with only those windings that are among its windings (scraps that were taken out of surfaces/windings are still in the strips) -> OUT/strips"""
import sys, json, glob, os, numpy as np, tifffile
RUN, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]; os.makedirs(OUT + '/strips', exist_ok=True); W = {int(os.path.basename(f)[1:]): f for f in glob.glob(RUN + '/surfaces/windings/w*')}
for f in sorted(glob.glob(RUN + '/surfaces/strips/w*')):
    m = json.load(open(f + '/meta.json')); ids = m['component_winding_ids']; keep = [k for k in ids if k in W]
    if keep == ids: os.symlink(f, f'{OUT}/strips/{os.path.basename(f)}'); continue
    if not keep: print(os.path.basename(f), 'has none of the windings'); continue
    c = [r for k, r in zip(ids, m['winding_column_ranges']) if k in W]; a, b = min(r[0] for r in c), max(r[1] for r in c); n = f'w{min(keep):+04d}_w{max(keep):+04d}'; os.makedirs(f'{OUT}/strips/{n}'); out = np.ones(b - a, bool)
    for r in c: out[r[0] - a:r[1] - a] = False
    for k in ('x', 'y', 'z', 'support', 'trust'):
        if os.path.exists(f'{f}/{k}.tif'): v = tifffile.imread(f'{f}/{k}.tif')[:, a:b].copy(); v[:, out] = -1 if k in 'xyz' else 0; tifffile.imwrite(f'{OUT}/strips/{n}/{k}.tif', v)
    s = {}; [s.update({q: s.get(q, 0) + v}) for k in keep for q, v in json.load(open(W[k] + '/meta.json'))['area_cm2_by_support'].items()]
    m.update(name=n, component_winding_ids=keep, winding_column_ranges=[[r[0] - a, r[1] - a] for r in c], area_cm2_by_support=s, area_cm2=sum(s.values())); m.pop('seams', None); json.dump(m, open(f'{OUT}/strips/{n}/meta.json', 'w'), indent=1); print(os.path.basename(f), '->', n)
