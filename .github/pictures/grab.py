"""grab.py VOLUME/LEVEL FOLDER SRC : one level of the scan as files, 64 at a time, so that 25 processes need not wait for the same pieces one after the other"""
import sys, os, numpy as np; from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = [sys.argv[3]]; import vesdata as V, vz
url = vz.address(sys.argv[1]).rstrip('/'); out = sys.argv[2]; a = V.Array(url); os.makedirs(out, exist_ok=True)
for m in ('/zarr.json', '/.zarray'):
    b = V.fetch(url + m)
    if b is not None: open(out + m, 'wb').write(b); break
def one(i):
    k = a.key(i); b = V.fetch(k)
    if b is None: return 0
    f = out + k[len(url):]; os.makedirs(os.path.dirname(f), exist_ok=True); open(f + '.part', 'wb').write(b); os.replace(f + '.part', f); return len(b)
grid = [tuple(i) for i in np.ndindex(*(-(-s // o) for s, o in zip(a.shape, a.outer)))]
with ThreadPoolExecutor(16) as e: q = list(e.map(one, grid))
print(a.shape, a.outer, len(grid), 'pieces,', sum(v > 0 for v in q), 'there,', round(sum(q) / 1e6), 'MB')

# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
