"""look.py SCROLL CT WINDINGS HEIGHTS HALF : cuts through the scan around the innermost windings of another unrolling, into the log: where is the axis?
WINDINGS: tifxyz folders w001 ... in voxels of the scan / 4. HEIGHTS: first:last:step in voxels of the scan. HALF: half the width of a picture, mm"""
import base64, glob, json, os, sys, numpy as np, tifffile, cv2
sys.path[:0] = ['src', 'src/eval']
import vesdata as V
from vz import address
ct, folder, heights, half = sys.argv[1], sys.argv[2], range(*map(int, sys.argv[3].split(':'))), float(sys.argv[4])
L, F = 3, 4; a = V.level(address(ct), L); q = 2 ** L; um = 2.399 * q; r = int(half * 1000 / um); print('level', L, a.shape, um, 'um')
W = {}
for d in sorted(glob.glob(folder + '/w*')):
    k = int(d[-3:]); m = json.load(open(d + '/meta.json')); f = 1 / m.get('scale_factor', 1)
    if k > 45: continue
    x, y, z = (tifffile.imread(f'{d}/{c}.tif').astype(np.float32) for c in 'xyz'); ok = z > 0; W[k] = np.where(ok, x * f, np.nan), np.where(ok, y * f, np.nan), np.where(ok, z * f, np.nan)
last = None
for z in heights:
    P = {}
    for k, (x, y, zz) in W.items():
        with np.errstate(all='ignore'):
            near = np.abs(zz - z) < 45
        if near.sum() > 12: P[k] = np.stack([x[near], y[near]], 1)
    if not P: print('no winding at', z); continue
    first = sorted(P)[:3]; c = np.concatenate([P[k] for k in first]); c = (c.min(0) + c.max(0)) / 2 if last is None or len(c) > 60 else last; last = c
    i, j, k0 = int(c[1] / q), int(c[0] / q), int(z / q); y0, x0 = max(0, i - r), max(0, j - r); p = np.asarray(a[k0:k0 + 1, y0:y0 + 2 * r, x0:x0 + 2 * r])[0]
    im = cv2.cvtColor(cv2.convertScaleAbs(p, alpha=1.3), cv2.COLOR_GRAY2BGR); s = 900 / max(im.shape[:2]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    ks = sorted(P); col = cv2.applyColorMap(np.uint8(np.linspace(20, 245, max(len(ks), 2)))[None], cv2.COLORMAP_TURBO)[0]
    for n, k in enumerate(ks[:10]):
        for u, v in P[k]: cv2.circle(im, (int((u / q - x0) * s), int((v / q - y0) * s)), 1, tuple(int(t) for t in col[min(n * len(col) // 10, len(col) - 1)]), -1)
    for g in range(0, 2 * r, max(1, round(2000 / um))):  # a mark every 2 mm, with its place in voxels of the scan
        t = int(g * s); cv2.line(im, (t, 0), (t, 8), (0, 255, 255), 1); cv2.line(im, (0, t), (8, t), (0, 255, 255), 1); cv2.putText(im, str((x0 + g) * q), (t + 2, 18), 0, .34, (0, 255, 255), 1); cv2.putText(im, str((y0 + g) * q), (10, t + 4), 0, .34, (0, 255, 255), 1)
    cv2.putText(im, f'z {z}  innermost {ks[:4]}', (300, 890), 0, .6, (255, 255, 255), 1)
    b = base64.b64encode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 72])[1].tobytes()).decode(); print('PICTURE', f'cut_{z:06d}.jpg', im.shape, len(b)); print('\n'.join(b[t:t + 4000] for t in range(0, len(b), 4000))); print('END OF PICTURE', flush=True)
