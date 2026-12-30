"""small.py NAME ... : small/NAME/{hero.json, sheet.png, cut.png}: what the overview (compose2.py all, wall.py) needs of a scroll, the sheet at 1 mm a pixel, the cut at half size: small enough to be kept"""
import sys, os, json, shutil, cv2
for n in sys.argv[1:]:
    h = json.load(open(n + '/hero.json')); px = h.get('px', .1); f = px / 1.0; o = 'small/' + n; os.makedirs(o, exist_ok=True)
    s = cv2.imread(n + '/sheet.png'); c = cv2.imread(n + '/cut.png'); s = cv2.resize(s, (round(s.shape[1] * f), round(s.shape[0] * f)), interpolation=cv2.INTER_AREA); c = cv2.resize(c, (c.shape[1] // 2, c.shape[0] // 2), interpolation=cv2.INTER_AREA)
    cv2.imwrite(o + '/sheet.png', s, [cv2.IMWRITE_PNG_COMPRESSION, 9]); cv2.imwrite(o + '/cut.png', c, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    h.update(px=1.0, um=h['um'] * 2, starts={k: v * f for k, v in h['starts'].items()}, sheet=s.shape[:2], cut=c.shape[:2]); json.dump(h, open(o + '/hero.json', 'w')); shutil.copy(n + '/clean.log', o + '/clean.log'); print(n, s.shape, c.shape, sum(os.path.getsize(o + '/' + q) for q in os.listdir(o)) // 1000, 'kB', flush=True)
