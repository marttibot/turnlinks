"""plane.py VOLUME OUT.jpg CX,CY,CZ EX,EY,EZ FX,FY,FZ HALF [LEVEL]: a plane of a volume, one pixel per voxel of the level"""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import vesdata
from PIL import Image
from scipy.ndimage import map_coordinates
v, out = sys.argv[1:3]
c, e, f = (np.array([float(t) for t in q.split(',')]) for q in sys.argv[3:6])
e /= np.linalg.norm(e); f /= np.linalg.norm(f)
h, k = int(sys.argv[6]), int(sys.argv[7]) if len(sys.argv) > 7 else 0
a = vesdata.level(v, k)
g = np.arange(-h, h + 1) * 2.0 ** k
p = c + g[None, :, None] * e + g[:, None, None] * f
q = (p[..., ::-1] + 0.5) / 2.0 ** k - 0.5
lo, hi = np.floor(q.min((0, 1))).astype(int) - 2, np.ceil(q.max((0, 1))).astype(int) + 3
im = np.zeros(q.shape[:2]); b = 128
for z in range(lo[0] // b, hi[0] // b + 1):
    for y in range(lo[1] // b, hi[1] // b + 1):
        for x in range(lo[2] // b, hi[2] // b + 1):
            s = np.array([z, y, x]) * b
            m = ((q >= s) & (q < s + b)).all(-1)
            if m.any():
                l = np.maximum(s - 1, 0)
                t = a[l[0]:s[0] + b + 1, l[1]:s[1] + b + 1, l[2]:s[2] + b + 1].astype(np.float32)
                im[m] = map_coordinates(t, (q[m] - l).T, order=1, mode='nearest')
Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(out)
print(out, im.shape, im.mean())
