"""clean.py FOLDER RUN SRC : the calmest windows of 10 x 5 cm on the flat strips (FOLDER/flat/strips): share of the window that lies on a detected sheet with trust of at least 80 percent.
Writes FOLDER/clean.json: for each strip its best window, and the best five of the scroll (winding in the middle, planes, place on the strip)"""
import sys, json, glob, os, numpy as np, tifffile, cv2
N, RUN = sys.argv[1:3]; sys.path[:0] = [sys.argv[3]]; from flatten import turn_coordinate
out = []
for f in sorted(glob.glob(N + '/flat/strips/w*')):
    m = json.load(open(f + '/meta.json')); G = np.stack([tifffile.imread(f'{f}/{c}.tif').astype(np.float32) for c in 'xyz'], -1); s = tifffile.imread(f + '/support.tif'); t = tifffile.imread(f + '/trust.tif'); there = s > 0
    cell = m['voxel_size_um'] / 1000 / m['scale'][0]; w, h = int(100 / cell), int(50 / cell)
    if s.shape[1] < w + 4 or s.shape[0] < h + 4: continue
    seen, good = ((q).astype(np.float32) for q in (s == 2, (s == 2) & (t >= 80))); box = lambda a: cv2.boxFilter(a, -1, (w, h), normalize=True, borderType=cv2.BORDER_CONSTANT)
    A, B, C = box(good), box(seen), box(there.astype(np.float32)); I = A[h // 2 + 1:s.shape[0] - h // 2 - 1, w // 2 + 1:s.shape[1] - w // 2 - 1]; r, c = np.unravel_index(I.argmax(), I.shape); r += h // 2 + 1; c += w // 2 + 1
    q = np.s_[r - h // 2:r + h // 2, c - w // 2:c + w // 2]; ok = there[q]; tc = turn_coordinate(G, there, m)[q]; z = G[q][..., 2][ok]
    out.append(dict(strip=os.path.basename(f), good=round(float(A[r, c]), 3), seen=round(float(B[r, c]), 3), there=round(float(C[r, c]), 3), windings=[round(float(v), 2) for v in np.nanpercentile(tc[ok], [1, 50, 99])], planes=[int(v) for v in np.percentile(z, [1, 50, 99])], centre=[int(v) for v in G[r, c]], row=int(r), col=int(c), whole=dict(good=round(float(good.sum() / max(1, there.sum())), 3), seen=round(float(seen.sum() / max(1, there.sum())), 3), cm2=round(float(there.sum()) * cell ** 2 / 100, 1))))
best = sorted(out, key=lambda q: -q['good'])[:5]; json.dump(dict(best=best, strips=out), open(N + '/clean.json', 'w'), indent=1)
for b in best: print(b['strip'], 'good', b['good'], 'seen', b['seen'], 'windings', b['windings'], 'planes', b['planes'], 'centre xyz', b['centre'])
