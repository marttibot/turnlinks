"""hero2.py FOLDER RUN SRC [PLANE of level 2] : the whole sheet (FOLDER/sheet.png, 0.1 mm a pixel) from the pictures of roll.py, and a cut through the scroll with all its windings (FOLDER/cut.png), both on the dark ground"""
import sys, json, glob, os, numpy as np, cv2, tifffile; from PIL import Image
N, RUN = sys.argv[1:3]; sys.path[:0] = [sys.argv[3]]; import vesdata as V
Image.MAX_IMAGE_PIXELS = None; BG = (20, 21, 23); B = N + '/page/'
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]; from sheet import lay; d, sheet, at = lay(B)
starts = {}  # winding -> column of the sheet at which it begins (at its outer or inner end, as the page runs)
from flatten import crossing, turn_coordinate
run = json.load(open(RUN + '/run.json')); top = run.get('page') or {1: 'high', -1: 'low'}[run['chirality']]
for s in d['strips']:
    f = f"{N}/flat/strips/{s['name']}"; meta = json.load(open(f + '/meta.json')); G = np.stack([tifffile.imread(f'{f}/{c}.tif').astype(np.float32) for c in 'xyz'], -1)
    if meta.get('normal_outward_sign', 1) < 0: G = G[:, ::-1]
    if top == 'high': G = G[::-1, ::-1]
    ok = G[..., 2] > 0; cell = meta['voxel_size_um'] / 1000 / meta['scale'][0] / d['mm']; tc = turn_coordinate(G, ok, meta)
    for k in meta['component_winding_ids']:
        for e in (k, k + 1):
            c = crossing(tc, G[..., 2], ok, e)
            if len(c) > 5: starts.setdefault(int(e), []).append(s['x'] + float(np.median(c[:, 2])) * cell)
starts = {k: float(np.median(v)) for k, v in sorted(starts.items())}
cv2.imwrite(N + '/sheet.png', sheet[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]); print('sheet', sheet.shape)
run = json.load(open(RUN + '/run.json')); g = V.sources(run)[0]; l = 2; ct = V.level(g, l); r = 2 ** l; um = V.voxel_um(run) * r; W = sorted(glob.glob(RUN + '/surfaces/windings/w*'), key=lambda f: int(os.path.basename(f)[1:])); M = [json.load(open(w + '/meta.json')) for w in W]
low, high = min(m['bbox'][0][2] for m in M), max(m['bbox'][1][2] for m in M); Z = int(sys.argv[4]) if len(sys.argv) > 4 else int((low + high) / 2 / r); plane = np.asarray(ct[Z:Z + 1, :, :])[0]; print('plane', plane.shape, 'voxel', um, 'heights', low, high); L = []
for w in W:
    k = int(os.path.basename(w)[1:]); z = tifffile.imread(w + '/z.tif'); s = tifffile.imread(w + '/support.tif'); zz = np.where(s > 0, z, np.nan)
    with np.errstate(all='ignore'): h = np.nanmedian(zz, 1)
    if not np.isfinite(h).any(): continue
    i = int(np.nanargmin(np.abs(h - (Z * r + r / 2))))
    if abs(h[i] - (Z * r + r / 2)) > 100: continue
    x, y = (tifffile.imread(f'{w}/{c}.tif')[i] for c in 'xy'); L.append((k, np.stack([(x + .5) / r - .5, (y + .5) / r - .5], 1), s[i]))
ks = np.array([q[0] for q in L]); lo, hi = ks.min(), ks.max(); col = cv2.applyColorMap(np.uint8((ks - lo) / (hi - lo) * 225 + 20)[None], cv2.COLORMAP_TURBO)[0]
P = np.concatenate([q[1][(q[2] > 0) & np.isfinite(q[1]).all(1) & (q[1][:, 0] > 0)] for q in L]); x0, y0 = (int(max(0, v - 20)) for v in P.min(0)); x1, y1 = (int(v + 20) for v in P.max(0)); S = max(2, min(4, int(np.ceil(2400 / (x1 - x0))))); p = plane[y0:y1, x0:x1]
big = cv2.resize(p, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); im = cv2.cvtColor((big * .75).astype(np.uint8), cv2.COLOR_GRAY2BGR); m = np.zeros(im.shape[:2], np.uint8); q = 2
for j, (k, q1, s) in enumerate(L):
    pts = (q1 - [x0, y0] + .5) * S - .5; good = (s > 0) & np.isfinite(pts).all(1) & (q1[:, 0] > 0); c = col[j].astype(float); c = c * .95 if j % 2 else c * .55 + 255 * .45
    for a in np.flatnonzero(good):
        cv2.circle(m, tuple(int(v) for v in pts[a]), 7 * S, 255, -1)
        if a + 1 < len(pts) and good[a + 1] and np.hypot(*(pts[a + 1] - pts[a])) < 12 * S:
            dim = .45 if s[a] == 1 and s[a + 1] == 1 else 1; cv2.line(im, tuple(int(round(v * 8)) for v in pts[a]), tuple(int(round(v * 8)) for v in pts[a + 1]), tuple(int(v * dim + 22 * (1 - dim)) for v in c), max(2, round(.65 * S * (.75 if dim < 1 else 1))), cv2.LINE_AA, 3)  # dim: no sheet was detected there
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (24 * S + 1, 24 * S + 1))); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = np.uint8(lab == 1 + st[1:, 4].argmax()) * 255
m = cv2.GaussianBlur(m, (0, 0), 3 * S)[..., None] / 255.; im = (im * m + np.array(BG)[::-1] * (1 - m)).astype(np.uint8); ys, xs = np.flatnonzero(m[..., 0].max(1) > .3), np.flatnonzero(m[..., 0].max(0) > .3); im = im[ys[0]:ys[-1], xs[0]:xs[-1]]; cv2.imwrite(N + '/cut.png', im)
json.dump(dict(plane=Z * r, um=um / S, in_plane=len(L), cut=im.shape[:2], sheet=sheet.shape[:2], turns=len(M), cm2=sum(m['area_cm2'] for m in M), seen=sum(m['area_cm2_by_support'].get('detected', 0) for m in M), mm=(high - low) * V.voxel_um(run) / 1000, scroll=run['scroll'], strips=at, starts=starts, top=top, z=[low, high]), open(N + '/hero.json', 'w')); print('cut', im.shape, um / S, 'um a pixel,', len(L), 'windings in this plane')
