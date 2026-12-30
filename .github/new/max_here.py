"""max_here.py CONFIG TRANSFORM STRIPS OUT : the windings of max-unroll, made in the reconstruction of 23 December 2026, in the scan of CONFIG. TRANSFORM leads
from the scan of CONFIG to that reconstruction (x y z). Only used to ask them; they are not passed on."""
import glob, json, os, re, subprocess, sys
import numpy as np, tifffile
sys.path[:0] = ['src']
import vesdata
config, transform, source, out = sys.argv[1:5]
about, q = json.load(open(config)), json.load(open(transform)); M = np.array(q['transformation_matrix'], float); A, b = M[:, :3], M[:, 3]; back = np.linalg.inv(A)
um, um2 = vesdata.voxel_um(about), float(re.search(r'-([\d.]+)um', q['fixed_volume'])[1]); per = 2 ** vesdata.ct_level(about)
core = (np.array([[c[-2], c[-1], c[0]] for c in about['core']], float) + 0.5) * per - 0.5; there = core @ A.T + b  # x y z
new = dict(scroll=about['scroll'], surface=about['scroll'] + '/x-m7-L0-th0.2.zarr', ct=f"{about['scroll']}/volumes/{q['fixed_volume']}", level=1); two = 2 ** vesdata.ct_level(new); assert abs(vesdata.voxel_um(new) - um2) < 1e-6
new['core'] = [[(v + 0.5) / two - 0.5 for v in (z, x, y)] for x, y, z in there[np.argsort(there[:, 2])]]; json.dump(new, open('there.json', 'w'))
subprocess.run([sys.executable, 'src/eval/max_unroll.py', 'there.json', source, 'there'], check=True)
for d in sorted(glob.glob('there/windings/w*')):
    p = np.stack([tifffile.imread(f'{d}/{c}.tif') for c in 'xyz'], -1).astype(float); ok = p[..., 2] > 0; p = np.where(ok[..., None], (p - b) @ back.T, -1); o = f'{out}/{os.path.basename(d)}'; os.makedirs(o); m = json.load(open(d + '/meta.json'))
    for k, c in enumerate('xyz'): tifffile.imwrite(f'{o}/{c}.tif', p[..., k].astype(np.float32), compression='zlib')
    json.dump(dict(m, voxel_size_um=um, scale=[s * um / um2 for s in m['scale']]), open(o + '/meta.json', 'w'))
print(len(os.listdir(out)), 'windings in the scan of', config)
