"""sheet.py : the strips of a page (roll.py) as one picture on the dark ground. Where the surface jumps, thin places are left out of it; black, they looked like strokes of writing: they get a plain brown (GAP).
Large holes and the seams between the strips stay dark.   sheet.py FOLDER OUT.jpg X Y W H : a look at a part"""
import sys, os, json, numpy as np, cv2; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
Image.MAX_IMAGE_PIXELS = None; BG, GAP = (20, 21, 23), (84, 71, 56)
def gaps(m, mm):  # m: where there is papyrus; mm: size of a pixel. Places without it that are less than 5 mm high, or less than 1.6 mm wide in every direction
    p = max(8, round(8 / mm)); M = cv2.copyMakeBorder(m.astype(np.uint8), p, p, p, p, cv2.BORDER_CONSTANT, value=0); h, r = (int(v / mm / 2) * 2 + 1 for v in (5, 1.6))
    c = cv2.morphologyEx(M, cv2.MORPH_CLOSE, np.ones((h, 1), np.uint8)) | cv2.morphologyEx(M, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    n, lab, st, _ = cv2.connectedComponentsWithStats((c == 0).astype(np.uint8), connectivity=4); few = st[:, 4] * mm * mm < 100; few[0] = few[lab[0, 0]] = False; c |= few[lab].astype(np.uint8)  # what is left of them, if it is less than 1 cm2
    q = round(15 / mm); return (c[p:-p, p:-p] > 0) & ~m & (cv2.blur(M.astype(np.float32), (q, q))[p:-p, p:-p] > .5)  # not between loose scraps
def lay(B):  # B: the folder of the page -> what the page knows, the picture (RGB), the places of the strips
    t = open(B + '/index.html', encoding='utf-8').read(); d = json.JSONDecoder().raw_decode(t[t.index('const D = ') + 10:])[0]; sheet = np.zeros((d['H'], d['W'], 3), np.uint8); sheet[:] = BG; at = []
    S = sorted(d['strips'], key=lambda s: s['x']); e = ThreadPoolExecutor(int(os.environ.get('OMP_NUM_THREADS', 2)))  # read side by side, laid one after the other
    def load(s): a = np.asarray(Image.open(f"{B}/{s['name']}.webp").convert('RGBA')); return a, cv2.dilate(gaps(a[..., 3] > 40, d['mm']).astype(np.uint8), np.ones((5, 5), np.uint8))
    for s, (a, G) in zip(S, e.map(load, S)):
        x, y = int(round(s['x'])), int(round(s['y'])); x0 = max(0, -x); x1 = min(a.shape[1], d['W'] - x); y1 = min(a.shape[0], d['H'] - y); at.append((s['name'], x, y, a.shape[1], a.shape[0]))
        g = G[:y1, x0:x1] > 0; v = sheet[y:y + y1, x + x0:x + x1]; v[g & (v == BG).all(-1)] = GAP
        q = a[:y1, x0:x1].astype(np.float32); m = q[..., 3:] / 255; v[:] = (q[..., :3] * m + v * (1 - m)).astype(np.uint8)
    return d, sheet, at
if __name__ == '__main__':
    d, s, at = lay(sys.argv[1]); x, y, w, h = map(int, sys.argv[3:7]); Image.fromarray(s[y:y + h, x:x + w]).save(sys.argv[2], quality=88); print(s.shape, 'share of the papyrus that is plain brown: %.3f' % ((s == GAP).all(-1).sum() / (s != BG).any(-1).sum()))
