"""compose2.py one FOLDER OUT.jpg [WIDTH] [CM_PER_ROW] [MB] : one whole scroll: a cut with all windings, and the papyrus as one sheet in rows; ticks say where a winding begins
compose2.py all OUT.jpg WIDTH HEIGHT MB COLUMNS NAME... : several scrolls at one scale, one below the other, or in columns"""
import sys, json, os, io, numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None; BG = (20, 21, 23); F = '/usr/share/fonts/opentype/inter/Inter-%s.otf'; P = os.environ.get('PICS', '.') + '/'; INK, GREY, DIM = (240, 238, 232), (196, 194, 188), (150, 148, 143)
def font(n, v): return ImageFont.truetype(F % n, round(v))
def name(h): return 'PHerc. ' + h['scroll'].replace('PHerc', '').lstrip('0')
def load(d):  # picture of the sheet, cropped to where there is papyrus; how many rows and columns were cut off
    h = json.load(open(d + '/hero.json')); c = cv2.imread(d + '/cut.png')[:, :, ::-1]; s = cv2.imread(d + '/sheet.png'); cv2.cvtColor(s, cv2.COLOR_BGR2RGB, s); m = cv2.inRange(s, (36, 0, 0), (255, 255, 255)); used = np.flatnonzero(m.any(0)); r = np.flatnonzero((m[:, ::7] > 0).mean(1) > .02)
    cc = h['cc'] = round(10 / h.get('px', .1)); m = m[r[0]:r[-1] + 1] > 0; full = cv2.blur(m.mean(0).astype(np.float32)[None], (4 * cc + 1, 1))[0]; ok = np.flatnonzero(full > .06); a, b = max(int(used[0]), int(ok[0]) - cc), min(int(used[-1]) + 1, int(ok[-1]) + 3 * cc)  # scraps at the rim are left out
    h['x0'], h['y0'] = a, int(r[0]); h['begins'] = {int(k) - 1: v for k, v in h['starts'].items() if int(k) > min(map(int, h['starts']))}; h['out'] = [k for k, v in sorted(h['begins'].items(), key=lambda q: q[1]) if v < a]; return h, c, s[r[0]:r[-1] + 1, a:b]
def small(a, f): return cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
def rows(s, W, per):  # per: columns of the sheet in a row
    out = []
    for q in range(0, s.shape[1], per): a = s[:, q:q + per]; f = W / per; b = cv2.resize(a, (max(1, round(a.shape[1] * f)), round(a.shape[0] * f)), interpolation=cv2.INTER_AREA); out.append((q, b))
    return out
def bar(g, x, y, l, t, k, fill=INK): g.rectangle((x, y, x + l, y + max(2, round(4 * k))), fill=fill); g.text((x + l / 2, y - round(7 * k)), t, font=font('Regular', 20 * k), fill=fill, anchor='mb')
def facts(h, s): return f"{h['turns']} windings, {round(h['cm2'] / 10) * 10:,} cm² of surface, {h['mm'] / 10:.1f} cm high, {s.shape[1] / h['cc'] / 100:.1f} m from the rim to the core"
def save(im, out, mb):  # as good as fits into so many megabytes
    for q in range(92, 40, -3):
        b = io.BytesIO(); im.save(b, 'JPEG', quality=q, subsampling=0 if q > 84 else 2, optimize=True, progressive=True)
        if b.tell() <= mb * 1e6: break
    open(out, 'wb').write(b.getvalue()); print(out, im.size, 'quality', q, round(b.tell() / 1e6, 2), 'MB')
def line(g, x, y, t, v, room):  # one line of small letters, smaller still if it does not fit
    while g.textlength(t, font=font('Regular', v)) > room: v *= .98
    g.text((x, y), t, font=font('Regular', v), fill=DIM, anchor='lm')
def note(names):
    alone = [json.load(open((n if os.path.exists(n) else P + n) + '/hero.json')) for n in names if not n.rstrip('/').endswith('_w')]; who = '' if len(alone) == len(names) else ', with sheetwalk as a witness' + (' (' + ', '.join(name(h) for h in alone) + ': without)' if alone else '')
    return f'Windings and surfaces: TurnLinks{who}. Papyrus: the scan itself, in false colour. Dark brown: no sheet was detected there; plain dark brown: the surface jumps there and is left out. Black wedges every four windings: seams of the drawing. Nobody has checked the windings. Scan and surface predictions: Vesuvius Challenge open data, CC BY-NC 4.0. No ink is shown.'
def one(d, out, W=6000, per=0, mb=5.9, got=None, most=float(os.environ.get('MOST_MP', 54))):  # per: centimetres of papyrus in a full row (0: what fills the picture best); beside the cut the rows are shorter
    h, c, s = got or load(d); k = W / 2400; pad = round(28 * k); L = round(640 * k); full = W - 2 * pad; tick = round(26 * k); gap = round(10 * k); head = round(86 * k); foot = round(44 * k); f = min(L / c.shape[1], L * 1.2 / c.shape[0]); below = lambda q: head + round(c.shape[0] * f * q) + round(84 * k)
    def lay(per, under):
        f0 = full / per / h['cc']; rh = round(s.shape[0] * f0); rs, q, y = [], 0, head
        while q < s.shape[1]: x0 = L + 2 * pad if y + round(10 * k) < under else pad; w = int((W - pad - x0) / f0); rs.append((q, x0, y, w)); q += w; y += tick + rh + gap
        return f0, rh, rs, max(y, under) + foot
    per, q = max(((p, q) for p in ([per] if per else range(120, 171, 2)) for q in (1, .95, .9, .85, .8, .75)), key=lambda t: (lambda f0, rh, rs, H: s.shape[1] * f0 * rh / (W * H) - abs(t[0] - 140) * .0015 - (1 - t[1]) * .12)(*lay(t[0], below(t[1]))))  # the cut a little smaller if the rows then fit better
    f0, rh, rs, H = lay(per, below(q))
    if W * H > most * 1.04e6: print(W, 'x', H, 'is too large for', mb, 'MB'); return one(d, out, int(round(W * (most * 1e6 / (W * H)) ** .5, -2)), per, mb, (h, c, s), most)  # a very long scroll: the whole picture smaller, rather than a poor JPEG
    f *= q; c = small(c, f); cm = full / per; rs = [(q, x0, y, w, cv2.resize(s[:, q:q + w], (max(1, round(min(w, s.shape[1] - q) * f0)), rh), interpolation=cv2.INTER_AREA)) for q, x0, y, w in rs]
    im = Image.new('RGB', (W, H), BG); g = ImageDraw.Draw(im); g.text((pad, round(46 * k)), name(h) + ', whole', font=font('SemiBold', 42 * k), fill=INK, anchor='lm'); g.text((L + 2 * pad, round(48 * k)), facts(h, s), font=font('Regular', 25 * k), fill=GREY, anchor='lm'); bar(g, W - pad - 10 * cm, round(60 * k), 10 * cm, '10 cm', k)
    im.paste(Image.fromarray(c), (pad + (L - c.shape[1]) // 2, head + round(10 * k))); y = head + c.shape[0] + round(52 * k); w1 = 10000 / h['um'] * f; bar(g, pad, y, w1, '1 cm', k); g.text((pad + w1 + round(20 * k), y + round(3 * k)), f"cut at half height: {h['in_plane']} windings,\neach in its colour (dim: no sheet detected)", font=font('Regular', 17 * k), fill=DIM, anchor='lm')
    st = sorted((v - h['x0'], a) for a, v in h['begins'].items())
    for q, x0, y, w, b in rs:
        last = -1e9
        for v, a in st:  # where a winding begins on the way inwards
            if q <= v < q + w:
                x = x0 + (v - q) * f0; g.line((x, y + round(4 * k), x, y + tick - round(2 * k)), fill=DIM, width=max(1, round(k)))
                if x - last > 46 * k and x < W - pad - 30 * k: g.text((x + round(5 * k), y + tick / 2), str(a), font=font('Regular', 15 * k), fill=DIM, anchor='lm'); last = x
        im.paste(Image.fromarray(b), (x0, y + tick))
    more = f" Small numbers: where a winding begins. Beyond winding {h['out'][-1]} there are only scraps, which are left out here." if len(h['out']) > 1 else ' Small numbers: where a winding begins.'
    line(g, pad, H - round(22 * k), (note([d]) if all('_' in q[0] for q in h['strips']) else note([d]).replace('Black wedges every four windings:', 'Black wedges every four windings, near the core every winding:')) + more, 14.5 * k, W - 2 * pad); save(im, out, mb)
def all_(out, W, Hmax, mb, cols, names):  # one scale for all the papyrus, one for all the cuts
    D = [load(P + n) for n in names]; k = W / 2400; pad = round(24 * k); head = round(46 * k); gap = round(6 * k); foot = round(34 * k); n = -(-len(D) // cols); cw = W // cols; best = None
    for C in range(round(150 * k), round(620 * k), 10):  # width of the cuts; then the papyrus as large as the height allows
        R = cw - C - 3 * pad
        if R < 200: break
        sc = min(min(C / c.shape[1], 1.15 * C / c.shape[0]) * 1e4 / h['um'] for h, c, _ in D)
        for per in range(50, 2000, 5):
            hs = [head + pad + max(c.shape[0] * sc * h['um'] / 1e4, sum(s.shape[0] * R / (per * h['cc']) + gap for _ in range(0, s.shape[1], per * h['cc']))) for h, c, s in D]
            if sum(max(hs[a:a + cols]) for a in range(0, len(D), cols)) + foot <= Hmax:
                v = (R / per) * sc ** .25
                if best is None or v > best[0]: best = (v, C, R, per, sc)
                break
    _, C, R, per, sc = best; cm = R / per; bands = []
    for a in range(0, len(D), cols):
        cells = []
        for i, (h, c, s) in list(enumerate(D))[a:a + cols]:
            rs = rows(s, R, per * h['cc']); c = small(c, sc * h['um'] / 1e4); high = sum(b.shape[0] + gap for _, b in rs); H = round(head + pad + max(high, c.shape[0])); im = Image.new('RGB', (cw, H), BG); g = ImageDraw.Draw(im); nm = name(h)
            g.text((pad, head * .56), nm, font=font('SemiBold', 29 * k), fill=INK, anchor='lm'); x = max(C + 2 * pad, pad + g.textlength(nm, font=font('SemiBold', 29 * k)) + round(18 * k)); g.text((x, head * .6), f"{h['turns']} windings, {round(h['cm2'] / 10) * 10:,} cm² of surface", font=font('Regular', 20 * k), fill=GREY, anchor='lm')
            if i == cols - 1: bar(g, cw - pad - 50 * cm, round(34 * k), 50 * cm, '50 cm', k * .9)
            im.paste(Image.fromarray(c), (pad + (C - c.shape[1]) // 2, head + max(0, (H - head - pad - c.shape[0]) // 2))); q = head
            for _, b in rs: im.paste(Image.fromarray(b), (C + 2 * pad, q)); q += b.shape[0] + gap
            cells.append(np.asarray(im)); print(nm, len(rs), 'rows', H)
        H = max(q.shape[0] for q in cells); band = np.full((H, W, 3), BG, np.uint8)
        for q, b in enumerate(cells): band[:b.shape[0], q * cw:(q + 1) * cw] = b
        bands += [band, np.full((max(1, round(1.5 * k)), W, 3), 46, np.uint8)]
    im = Image.new('RGB', (W, foot), BG); g = ImageDraw.Draw(im); line(g, pad, foot / 2, note(names) + f' All cuts at one scale ({C / sc:.1f} cm wide).', 13.5 * k, W - 2 * pad); bands.append(np.asarray(im)); print('cm in a row', per, 'cut', C, 'px'); save(Image.fromarray(np.vstack(bands)), out, mb)
def card(d, out):  # 1200 x 630, for a link: the cut, and rows from the middle of the sheet
    h, c, s = load(d); W, H = 1200, 630; b = Image.new('RGB', (W, H), BG); f = min(520 / c.shape[1], 560 / c.shape[0]); c = small(c, f); b.paste(Image.fromarray(c), (20 + (520 - c.shape[1]) // 2, (H - c.shape[0]) // 2)); x = 570; k = 2; hi = (H - 70 - 14 * (k - 1)) // k; f = hi / s.shape[0]; per = int((W - x) / f); m = max(0, int(s.shape[1] * .62) - per); y = 35
    for r in range(k): a = small(s[:, m + r * per:m + (r + 1) * per], f); b.paste(Image.fromarray(a), (x, y)); y += hi + 14
    b.save(out, quality=88, subsampling=0); print(out, b.size)
def half(d):  # the sheet at 0.2 mm a pixel is enough for the overview
    h = json.load(open(d + '/hero.json'))
    if h.get('px'): return
    s = cv2.imread(d + '/sheet.png'); s = cv2.resize(s, (s.shape[1] // 2, s.shape[0] // 2), interpolation=cv2.INTER_AREA); cv2.imwrite(d + '/sheet.png', s, [cv2.IMWRITE_PNG_COMPRESSION, 3]); h.update(px=.2, starts={k: v / 2 for k, v in h['starts'].items()}, sheet=s.shape[:2]); json.dump(h, open(d + '/hero.json', 'w'))
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'half': half(a[1])
    elif a[0] == 'card': card(a[1], a[2])
    elif a[0] == 'one': one(a[1], a[2], *(t(v) for t, v in zip((int, int, float), a[3:])))
    elif len(a[6:]) > 3: import wall; wall.wall(a[1], int(a[2]), float(a[4]), a[6:])
    else: all_(a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5]), a[6:])
