"""lines.py WINDINGS REG IMAGE.jpg OUT.png CX,CY,CZ(old) EX,EY,EZ HALF: the plane of the new volume through a place, with the windings as they were, and carried over"""
import glob, json, os, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw
folder, reg, image, out = sys.argv[1:5]
c, e = (np.array([float(t) for t in q.split(',')]) for q in sys.argv[5:7]); e /= np.linalg.norm(e)
h = int(sys.argv[7]); f = np.array([0, 0, 1.0]); n = np.cross(e, f)
q = json.load(open(reg)); m = np.linalg.inv(np.r_[np.array(q['transformation_matrix']), [[0, 0, 0, 1]]])[:3]
go = lambda p: p @ m[:, :3].T + m[:, 3]
C = go(c)
def cuts(x, C):
    """Where a grid of points runs through the plane: pieces of lines, in pixels"""
    p = x - C; u, v, w = p @ e, p @ f, p @ n
    near = np.isfinite(w) & (np.abs(u) < h + 60) & (np.abs(v) < h + 60) & (np.abs(w) < 60)
    out = []
    for i, j in zip(*np.nonzero(near[:-1, :-1])):
        pts = []
        for (a, b), (k, l) in (((i, j), (i, j + 1)), ((i, j + 1), (i + 1, j + 1)), ((i + 1, j + 1), (i + 1, j)), ((i + 1, j), (i, j))):
            s, t = w[a, b], w[k, l]
            if np.isfinite(s) and np.isfinite(t) and (s <= 0) != (t <= 0):
                r = s / (s - t); pts.append((u[a, b] + r * (u[k, l] - u[a, b]) + h, v[a, b] + r * (v[k, l] - v[a, b]) + h))
        if len(pts) == 2: out.append(pts)
    return out
S = 2
im = Image.open(image).convert('L'); im = im.resize((im.width * S, im.height * S), Image.BICUBIC)
panels = []
names = sorted(glob.glob(folder + '/**/x.tif', recursive=True))
data = []
for g in names:
    d = os.path.dirname(g); x = np.stack([tifffile.imread(f'{d}/{k}.tif') for k in 'xyz'], -1).astype(float); x[~(x > 0).all(-1)] = np.nan
    if (np.abs(np.nan_to_num(x[..., 2], nan=1e9) - c[2]) < h + 80).any(): data.append((os.path.basename(d), x))
for carried in (False, True):
    p = im.convert('RGB'); d = ImageDraw.Draw(p)
    for name, x in data:
        k = int(name[1:].replace('+', '')); col = [(255, 90, 60), (90, 220, 255), (255, 215, 60)][k % 3]
        for a, b in cuts(go(x) if carried else x, C): d.line([tuple(S * t for t in a), tuple(S * t for t in b)], fill=col, width=2)
    panels.append(p)
w = Image.new('RGB', (panels[0].width * 2 + 12, panels[0].height), 'white'); w.paste(panels[0], (0, 0)); w.paste(panels[1], (panels[0].width + 12, 0)); w.save(out); print(out, w.size, len(data))
