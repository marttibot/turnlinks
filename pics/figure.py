"""figure.py WINDINGS REG IMAGE.png OUT.png CX,CY,CZ(old) EX,EY,EZ HALF UM: two panels of the new volume, with the windings as they were, and led over by the registration"""
import glob, json, os, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
folder, reg, image, out = sys.argv[1:5]
c, e = (np.array([float(t) for t in q.split(',')]) for q in sys.argv[5:7]); e /= np.linalg.norm(e)
h, um = int(sys.argv[7]), float(sys.argv[8]); f = np.array([0, 0, 1.0]); n = np.cross(e, f)
q = json.load(open(reg)); m = np.linalg.inv(np.r_[np.array(q['transformation_matrix']), [[0, 0, 0, 1]]])[:3]
go = lambda p: p @ m[:, :3].T + m[:, 3]
C = go(c); S = 3
def cuts(x, C):
    p = x - C; u, v, w = p @ e, p @ f, p @ n
    near = np.isfinite(w) & (np.abs(u) < h + 60) & (np.abs(v) < h + 60) & (np.abs(w) < 60); got = []
    for i, j in zip(*np.nonzero(near[:-1, :-1])):
        pts = []
        for (a, b), (k, l) in (((i, j), (i, j + 1)), ((i, j + 1), (i + 1, j + 1)), ((i + 1, j + 1), (i + 1, j)), ((i + 1, j), (i, j))):
            s, t = w[a, b], w[k, l]
            if np.isfinite(s) and np.isfinite(t) and (s <= 0) != (t <= 0):
                r = s / (s - t); pts.append((u[a, b] + r * (u[k, l] - u[a, b]) + h + 0.5, v[a, b] + r * (v[k, l] - v[a, b]) + h + 0.5))
        if len(pts) == 2: got.append(pts)
    return got
im = Image.open(image).convert('L'); im = im.resize((im.width * S, im.height * S), Image.BICUBIC)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
data = []
for g in sorted(glob.glob(folder + '/**/x.tif', recursive=True)):
    d = os.path.dirname(g); x = np.stack([tifffile.imread(f'{d}/{k}.tif') for k in 'xyz'], -1).astype(float); x[~(x > 0).all(-1)] = np.nan
    if (np.abs(np.nan_to_num(x[..., 2], nan=1e9) - c[2]) < h + 80).any(): data.append((os.path.basename(d), x))
panels = []
for led, title in ((False, 'at the old x y z'), (True, 'led over by the registration')):
    p = Image.new('RGB', (im.width, im.height + 56), 'white'); p.paste(im.convert('RGB'), (0, 56)); d = ImageDraw.Draw(p)
    for name, x in data:
        k = int(name[1:].replace('+', '')); col = [(255, 110, 70), (90, 220, 255), (255, 215, 60)][k % 3]
        for a, b in cuts(go(x) if led else x, C):
            a, b = [(S * u, S * v + 56) for u, v in (a, b)]
            if min(a[1], b[1]) > 56: d.line([a, b], fill=col, width=4)
    d.rectangle([0, 0, p.width, 55], fill='white'); d.text((8, 9), title, fill='black', font=font(32))
    w = 1000 / um * S; d.line([(p.width - 30 - w, p.height - 34), (p.width - 30, p.height - 34)], fill='white', width=7); d.text((p.width - 30 - w / 2, p.height - 74), '1 mm', fill='white', font=font(28), anchor='ma')
    panels.append(p)
w = Image.new('RGB', (panels[0].width * 2 + 24, panels[0].height), 'white'); w.paste(panels[0], (0, 0)); w.paste(panels[1], (panels[0].width + 24, 0)); w.save(out); print(out, w.size, len(data))
