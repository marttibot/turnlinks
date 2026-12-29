// The sheet that is laid flat as a surface for VC3D, made in the page.  Part of TurnLinks, MIT licence.
// The same steps as in src/tl_segment.py, without the last one: the page does not have the single points of the sheets.
const EVERY = 10, NEAR = 24, WIDTH = 9, START = 8, FIT = 1.5, BRIDGE = 2, PITCH = 8;  // voxels, but BRIDGE in mm
const ROUGHLY = 1000, CLOSELY = 20, AROUND = 25, NEARBY = 6;  // so much more say have the pieces on the sheet around a place through which the surface has to go, within about AROUND voxels: for the rough sheet, and for the last voxels. NEARBY mm to either side are enough to see where it would run without them
const FINER = [[3, 2, 12], [1, 1, 8], [0, 1, 6], [0, 0, 4]], SAY = [[0, 1], [-1, 0.1], [1, 0.1], [-2, 0.03], [2, 0.03]];
const clip = (v, low, high) => Math.min(high, Math.max(low, v));
const sums = (key, v, size) => { const out = new Float64Array(size); for (let i = 0; i < key.length; i++) out[key[i]] += v[i]; return out; };

function gauss(a, n, m, sigma, axis) {  // as in scipy: to 4 sigma, the edge goes on
  const far = Math.floor(4 * sigma + 0.5), w = []; let all = 0;
  for (let i = -far; i <= far; i++) { w.push(Math.exp(-i * i / (2 * sigma * sigma))); all += w[i + far]; }
  const out = new Float64Array(a.length), stride = axis ? 1 : m, long = axis ? m : n, lines = axis ? n : m;
  for (let l = 0; l < lines; l++) {
    const at = axis ? l * m : l;
    for (let i = 0; i < long; i++) { let s = 0; for (let k = -far; k <= far; k++) s += w[k + far] * a[at + clip(i + k, 0, long - 1) * stride]; out[at + i * stride] = s / all; }
  }
  return out;
}
const gauss2 = (a, n, m, sigma) => gauss(gauss(a, n, m, sigma, 0), n, m, sigma, 1);
function between(x, xs, ys, at, count) {  // linear, xs rises; the ends go on
  let a = 0, b = count - 1;
  if (x <= xs[at]) return ys(0); if (x >= xs[at + b]) return ys(b);
  while (b - a > 1) { const c = (a + b) >> 1; if (xs[at + c] <= x) a = c; else b = c; }
  const f = (x - xs[at + a]) / Math.max(1e-12, xs[at + b] - xs[at + a]); return ys(a) * (1 - f) + ys(b) * f;
}

function moreSay(some, through, hold) {  // how much say every piece has in where the sheet lies: more for those on the sheet around the pieces through which the surface has to go. As in src/tl_segment.py
  const out = new Float64Array(some.length).fill(1);
  for (const q of through) some.forEach((i, j) => {
    const dz = Q.z[i] - Q.z[q], dy = Q.y[i] - Q.y[q], dx = Q.x[i] - Q.x[q]; if (Math.max(Math.abs(dz), Math.abs(dy), Math.abs(dx)) > 3 * AROUND) return;
    const up = Math.abs(dz * Q.nz[q] + dy * Q.ny[q] + dx * Q.nx[q]) / 127, far = Math.sqrt(Math.max(0, dz * dz + dy * dy + dx * dx - up * up)); if (up < 3 + far / 8) out[j] = Math.max(out[j], 1 + hold * Math.exp(-((far / AROUND) ** 2)));
  });
  return out;
}

function roughSheet(seed, z, wideMm, highMm, through) {  // how far from the core the sheet lies, for every layer of windows and part of a turn
  const k = numberOf(), past = i => { const p = A.sense * (turnOf(i) - A.cut); return p - Math.floor(p); }, t0 = k[seed] + past(seed), o = coreAt(Q.z[seed]);
  const planes = highMm * 1000 / A.unit, half = wideMm * 1000 / A.unit, wide = 1.25 * Math.min(half / Math.max(1, 2 * Math.PI * Math.hypot(Q.x[seed] - o[0], Q.y[seed] - o[1])), 1.5);
  const some = [], off = [], far = [], own = []; let l0 = Infinity, l1 = -1;
  for (let i = 0; i < A.pieces; i++) {
    if (Math.abs(Q.z[i] - z) >= planes + 14 || small.of[i] < 0) continue; const d = k[i] - t0;  // small scraps have no picture, and no say
    if (d < -wide - 3 || d > wide + 2) continue;
    const f = d + past(i); if (Math.abs(f) >= wide + 2) continue; const c = coreAt(Q.z[i]);
    some.push(i); off.push(f); far.push(Math.hypot(Q.x[i] - c[0], Q.y[i] - c[1]));
    if (Math.abs(f) < wide) { own.push(some.length - 1); l0 = Math.min(l0, Q.layer[i]); l1 = Math.max(l1, Q.layer[i]); }
  }
  if (own.length < 10) return null;
  const middle = own.map(j => far[j]).sort((a, b) => a - b), n = l1 - l0 + 1, m = Math.max(8, Math.floor(4 * wide * Math.PI * (middle[(own.length - 1) >> 1] + middle[own.length >> 1]) / 2 / 10)), step = 2 * wide / m;
  const key = [], t = [], weight = [], r_ = [], more = moreSay(some, through, ROUGHLY);  // where a number lies on two sheets, the surface goes with the one that somebody has clicked
  for (const [say, w] of SAY) for (let j = 0; j < some.length; j++) {
    const f = off[j] - say, l = Q.layer[some[j]]; if (Math.abs(f) >= wide || l < l0 || l > l1) continue;
    key.push((l - l0) * m + clip(Math.floor((f + wide) / step), 0, m - 1)); t.push(say); weight.push(say ? w : w * more[j]); r_.push(far[j]);
  }
  const N_ = n * m, box = (a, axis, reach) => smooth(a, n, m, axis, reach); let r = null, gap = null;
  const twice = v => { let a = sums(key, v, N_); for (let i = 0; i < 2; i++) a = box(box(a, 0, 3), 1, 1); return a; };
  for (let round = 0; round < 3; round++) {  // after the first time without those that lie on another sheet
    const w = weight.map((v, j) => r ? v / (1 + ((r_[j] - r[key[j]] - t[j] * gap[key[j]]) / 4) ** 4) : v);
    const s0 = twice(w), s1 = twice(w.map((v, j) => v * t[j])), s2 = twice(w.map((v, j) => v * t[j] * t[j])), r0 = twice(w.map((v, j) => v * r_[j])), r1 = twice(w.map((v, j) => v * t[j] * r_[j]));
    r = new Float64Array(N_); gap = new Float64Array(N_); const sure = new Float64Array(N_); let open = 0;
    for (let q = 0; q < N_; q++) {
      const a = s2[q] + 0.05, b = r1[q] + 0.05 * PITCH;
      gap[q] = clip((s0[q] * b - s1[q] * r0[q]) / Math.max(s0[q] * a - s1[q] * s1[q], 1e-9), 1.5, 40); r[q] = (r0[q] - gap[q] * s1[q]) / Math.max(s0[q], 1e-9); sure[q] = s0[q] > 1e-3 ? 1 : 0; open += 1 - sure[q];
    }
    for (const reach of [2, 4, 8, 16, 32, 64, 1000]) {  // what is still open, from ever further around
      if (!open) break;
      let a = r.map((v, q) => v * sure[q]), b = sure; for (const [axis, f] of [[0, Math.min(reach, n)], [1, Math.min(5 * reach, m)]]) { a = box(a, axis, f); b = box(b, axis, f); }
      for (let q = 0; q < N_; q++) if (!sure[q] && b[q] > 0.5) { r[q] = a[q] / b[q]; gap[q] = PITCH; }
      for (let q = 0; q < N_; q++) if (!sure[q] && b[q] > 0.5) { sure[q] = 1; open--; }
    }
  }
  for (const [tall, long, reach] of FINER) {  // and closer to the single pieces, where there are enough of them
    const d = r_.map((v, j) => v - r[key[j]] - t[j] * gap[key[j]]), w = weight.map((v, j) => v / (1 + (d[j] / reach) ** 4));
    let more = sums(key, w.map((v, j) => v * d[j]), N_), much = sums(key, w, N_);
    for (const [axis, f] of [[0, tall], [1, long], [0, tall], [1, long]]) { more = box(more, axis, f); much = box(much, axis, f); }
    for (let q = 0; q < N_; q++) r[q] += more[q] / (much[q] + 0.1);
  }
  const at = a => { const out = [new Float64Array(N_), new Float64Array(N_)]; for (let l = 0; l < n; l++) { const c = coreAt((A.layer0 + l0 + l + 0.5) * LAYER); for (let b = 0; b < m; b++) { const v = 2 * Math.PI * (A.cut + A.sense * (t0 - wide + (b + 0.5) * step)); out[0][l * m + b] = c[1] + a[l * m + b] * Math.sin(v); out[1][l * m + b] = c[0] + a[l * m + b] * Math.cos(v); } } return out; };
  const [ey, ex] = at(gauss2(r, n, m, 1)), [y, x] = at(r); let steps_ = new Float64Array(n * (m - 1));
  for (let l = 0; l < n; l++) for (let b = 1; b < m; b++) steps_[l * (m - 1) + b - 1] = Math.hypot(ey[l * m + b] - ey[l * m + b - 1], ex[l * m + b] - ex[l * m + b - 1]);
  steps_ = gauss(steps_, n, m - 1, 3, 0); const long = new Float64Array(N_);
  for (let l = 0; l < n; l++) { for (let b = 1; b < m; b++) long[l * m + b] = long[l * m + b - 1] + steps_[l * (m - 1) + b - 1]; const c = (m - 1) / 2, a = Math.floor(c), mid = long[l * m + a] * (1 - c + a) + long[l * m + Math.min(m - 1, a + 1)] * (c - a); for (let b = 0; b < m; b++) long[l * m + b] -= mid; }
  const along = (l, f) => { const p = clip((f + wide) / step - 0.5, 0, m - 1.001), a = Math.floor(p), h = p - a; return long[l * m + a] * (1 - h) + long[l * m + a + 1] * h; };
  return { mine: own.map(j => some[j]), off: own.map(j => off[j]), l0, n, m, step, wide, y, x, long, along, planes, half, t0 };
}

function heights(R_, C_, row, col, piece, more, cells, order, first, by, bx, sy, sx, height, start) {  // how far the pieces around lie from every vertex: where most of them agree. more: moreSay(). Answers the shift, how much there is, and how much more say it has
  const off = new Float64Array(R_ * C_), much = new Float64Array(R_ * C_), say = new Float64Array(R_ * C_).fill(1), h = new Float64Array(4096), w = new Float64Array(4096), m = new Float64Array(4096);
  for (let r = 0; r < R_; r++) for (let c = 0; c < C_; c++) {
    const q = r * C_ + c, v = r * EVERY, u = c * EVERY, a = Math.floor(v / NEAR), b = Math.floor(u / NEAR); let n = 0;
    for (let i = Math.max(a - 1, 0); i < Math.min(a + 2, cells[0]); i++) for (let j = Math.max(b - 1, 0); j < Math.min(b + 2, cells[1]); j++) for (let e = first[i * cells[1] + j]; e < first[i * cells[1] + j + 1]; e++) {
      const k = order[e], p = piece[k], d = (row[k] - v) ** 2 + (col[k] - u) ** 2, ny = Q.ny[p] / 127, nx = Q.nx[p] / 127, up = sy[q] * ny + sx[q] * nx; if (d > NEAR * NEAR || up < 0.3 || n === 4096) continue;
      h[n] = ((Q.z[p] - height[r]) * Q.nz[p] / 127 + (Q.y[p] - by[q]) * ny + (Q.x[p] - bx[q]) * nx) / up; m[n] = more[k]; w[n++] = Math.exp(-d / (2 * WIDTH * WIDTH));
    }
    let best = 0;
    for (let e = 0; e < n; e++) {
      let total = 0, some = 0, all = 0; for (let k = 0; k < n; k++) { const d = (h[k] - h[e]) / FIT, v = d * d > 12 ? 0 : w[k] * Math.exp(-d * d); total += v * m[k] * h[k]; some += v * m[k]; all += v; }
      const s = some * Math.exp(-((h[e] / start) ** 2)); if (s > best) { best = s; off[q] = total / some; much[q] = all; say[q] = some / all; }
    }
  }
  return [off, much, say];
}

function makeSurface(seed, z, wideMm = 60, highMm = 12, through = []) {  // positions z y x in voxels of the run, support, and the turn of every column. through: more pieces through which it has to go; null: it goes where most of them lie, even if that is not through the seed
  const go = through ? [seed, ...through] : [], g = roughSheet(seed, z, wideMm, highMm, go); if (!g) return null;
  const most = through && roughSheet(seed, z, Math.min(wideMm, NEARBY), highMm, []); let apart = 0;  // how far from the clicked piece the rough sheet would run without it
  if (most) { const l = (Q.layer[seed] - most.l0) * most.m, c = Math.floor(most.wide / most.step); apart = Infinity; for (let b = Math.max(0, c - 20); b < Math.min(most.m, c + 20); b++) apart = Math.min(apart, Math.hypot(most.y[l + b] - Q.y[seed], most.x[l + b] - Q.x[seed])); }
  const low = Math.max(z - g.planes, A.layer0 * LAYER), high = Math.min(z + g.planes, (A.layer0 + A.layers) * LAYER - 1), height = [], s = [];
  for (let v = Math.ceil(low / EVERY); v <= Math.floor(high / EVERY); v++) height.push(v * EVERY);
  for (let v = -Math.floor(g.half / EVERY); v <= Math.floor(g.half / EVERY); v++) s.push(v * EVERY);
  const R_ = height.length, C_ = s.length, N_ = R_ * C_; let by = new Float64Array(N_), bx = new Float64Array(N_), from = -Infinity, to = Infinity; const rows = new Map(), used = new Set();
  const row_ = l => { if (!rows.has(l)) { const y = new Float64Array(C_), x = new Float64Array(C_); for (let c = 0; c < C_; c++) { y[c] = between(s[c], g.long, b => g.y[l * g.m + b], l * g.m, g.m); x[c] = between(s[c], g.long, b => g.x[l * g.m + b], l * g.m, g.m); } rows.set(l, [y, x]); from = Math.max(from, g.long[l * g.m]); to = Math.min(to, g.long[l * g.m + g.m - 1]); } return rows.get(l); };
  for (let r = 0; r < R_; r++) { const p = clip((height[r] + 0.5) / LAYER - 0.5 - A.layer0 - g.l0, 0, g.n - 1), a = Math.min(Math.floor(p), Math.max(g.n - 2, 0)), f = p - a, u = row_(a), v = row_(Math.min(a + 1, g.n - 1)); for (let c = 0; c < C_; c++) { by[r * C_ + c] = (1 - f) * u[0][c] + f * v[0][c]; bx[r * C_ + c] = (1 - f) * u[1][c] + f * v[1][c]; } }
  const there = s.map(v => v >= from && v <= to ? 1 : 0);
  let ay = new Float64Array(N_), ax = new Float64Array(N_);  // the way outward along the sheet
  for (let r = 0; r < R_; r++) for (let c = 0; c < C_; c++) { const a = r * C_ + Math.max(c - 1, 0), b = r * C_ + Math.min(c + 1, C_ - 1), d = b - a; ay[r * C_ + c] = (by[b] - by[a]) / d; ax[r * C_ + c] = (bx[b] - bx[a]) / d; }
  ay = gauss(ay, R_, C_, 1.5, 1); ax = gauss(ax, R_, C_, 1.5, 1); const sy = new Float64Array(N_), sx = new Float64Array(N_);  // outward across the sheet
  for (let q = 0; q < N_; q++) { const l = Math.max(Math.hypot(ay[q], ax[q]), 1e-6); sy[q] = -A.sense * ax[q] / l; sx[q] = A.sense * ay[q] / l; }
  const piece = [], row = [], col = []; g.mine.forEach((i, j) => { const w = g.along(Q.layer[i] - g.l0, g.off[j]); if (Math.abs(w) < g.half + NEAR) { piece.push(i); row.push(Q.z[i] - height[0]); col.push(w - s[0]); } });
  const cells = [Math.floor(R_ * EVERY / NEAR) + 1, Math.floor(C_ * EVERY / NEAR) + 1], first = new Int32Array(cells[0] * cells[1] + 1), key = piece.map((_, j) => { const a = Math.floor(row[j] / NEAR), b = Math.floor(col[j] / NEAR); return a >= 0 && a < cells[0] && b >= 0 && b < cells[1] ? a * cells[1] + b : -1; });
  key.forEach(k => { if (k >= 0) first[k + 1]++; }); for (let k = 0; k < cells[0] * cells[1]; k++) first[k + 1] += first[k]; const next_ = first.slice(), order = new Int32Array(piece.length); key.forEach((k, j) => { if (k >= 0) order[next_[k]++] = j; });
  const into = new Set(go); piece.forEach((i, j) => {  // where the rough sheet has to turn aside for the sheet that was clicked, it stands across it: there that sheet says which way is outward
    if (!into.has(i)) return; const n = Math.hypot(Q.ny[i], Q.nx[i]); if (n < 40) return; const far = Math.ceil(2 * AROUND / EVERY), r0 = Math.round(row[j] / EVERY), c0 = Math.round(col[j] / EVERY);
    for (let r = Math.max(0, r0 - far); r <= Math.min(R_ - 1, r0 + far); r++) for (let c = Math.max(0, c0 - far); c <= Math.min(C_ - 1, c0 + far); c++) { const q = r * C_ + c, e = Math.exp(-((r * EVERY - row[j]) ** 2 + (c * EVERY - col[j]) ** 2) / AROUND ** 2), y = (1 - e) * sy[q] + e * Q.ny[i] / n, x = (1 - e) * sx[q] + e * Q.nx[i] / n, l = Math.max(Math.hypot(y, x), 1e-6); sy[q] = y / l; sx[q] = x / l; }
  });
  const more = moreSay(piece, go, CLOSELY); let [off, much, say] = heights(R_, C_, row, col, piece, more, cells, order, first, by, bx, sy, sx, height, START);
  let mean = new Float64Array(N_); for (let round = 0; round < 4; round++) {  // where two sheets have this number, on one of them
    const w = much.map((v, q) => Math.min(v / 0.5, 1) * say[q] * there[q % C_] / (round ? 1 + ((off[q] - mean[q]) / 3) ** 4 : 1)), a = gauss2(w.map((v, q) => v * off[q]), R_, C_, 3), b = gauss2(w, R_, C_, 3); mean = a.map((v, q) => v / (b[q] + 0.02)); }
  for (let q = 0; q < N_; q++) { by[q] += mean[q] * sy[q]; bx[q] += mean[q] * sx[q]; }
  [off, much, say] = heights(R_, C_, row, col, piece, more, cells, order, first, by, bx, sy, sx, height, START / 2);
  const found = much.map((v, q) => Math.min(v / 0.5, 1) * there[q % C_]), left = new Float64Array(N_).fill(1); let many = 0; for (const v of found) if (v > 0.5) many++; if (many < 20) return null;
  for (const sigma of [0.7, 1.5, 3, 6]) {  // onto the sheet, fading out into holes
    const a = gauss2(found.map((v, q) => v * say[q] * off[q]), R_, C_, sigma), b = gauss2(found, R_, C_, sigma), s_ = gauss2(found.map((v, q) => v * say[q]), R_, C_, sigma);
    for (let q = 0; q < N_; q++) { const share = Math.min(b[q] / 0.3, 1) * left[q], d = share * a[q] / Math.max(s_[q], 1e-6); by[q] += d * sy[q]; bx[q] += d * sx[q]; left[q] -= share; }
  }
  const reach = BRIDGE / (EVERY * A.unit / 1000), support = new Uint8Array(N_), disc = []; for (let r = -Math.ceil(reach); r <= Math.ceil(reach); r++) for (let c = -Math.ceil(reach); c <= Math.ceil(reach); c++) if (r * r + c * c < reach * reach) disc.push([r, c]);
  for (let r = 0; r < R_; r++) for (let c = 0; c < C_; c++) if (found[r * C_ + c] > 0.5) for (const [a, b] of disc) { const p = r + a, q = c + b; if (p >= 0 && p < R_ && q >= 0 && q < C_ && there[q]) support[p * C_ + q] = Math.max(support[p * C_ + q], a || b ? 1 : 2); }
  for (let q = 0; q < N_; q++) if (found[q] > 0.5) support[q] = 2;
  const l = g.n >> 1, turns = s.map(v => g.t0 + between(v, g.long, b => -g.wide + (b + 0.5) * g.step, l * g.m, g.m));
  return { rows: R_, columns: C_, height, y: by, x: bx, support, turns, here: g.t0, pieces: piece.length, apart };
}

// ---- files: float32 and uint8 TIFF, and a zip of them without compression
function tiff(values, rows, columns) {
  const one = values.BYTES_PER_ELEMENT, tags = [[256, 3, columns], [257, 3, rows], [258, 3, 8 * one], [259, 3, 1], [262, 3, 1], [273, 4, 8], [277, 3, 1], [278, 4, rows], [279, 4, values.byteLength], [339, 3, one === 4 ? 3 : 1]];
  const at = 8 + values.byteLength + (values.byteLength & 1), out = new Uint8Array(at + 2 + 12 * tags.length + 4), v = new DataView(out.buffer);
  out.set([73, 73, 42, 0]); v.setUint32(4, at, true); out.set(new Uint8Array(values.buffer, values.byteOffset, values.byteLength), 8); v.setUint16(at, tags.length, true);
  tags.forEach(([tag, kind, value], i) => { const p = at + 2 + 12 * i; v.setUint16(p, tag, true); v.setUint16(p + 2, kind, true); v.setUint32(p + 4, 1, true); if (kind === 3) v.setUint16(p + 8, value, true); else v.setUint32(p + 8, value, true); });
  return out;
}
const CRC = Uint32Array.from({ length: 256 }, (_, i) => { for (let k = 0; k < 8; k++) i = i & 1 ? 0xedb88320 ^ (i >>> 1) : i >>> 1; return i; });
const crc = b => { let c = 0xffffffff; for (const v of b) c = CRC[(c ^ v) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function zip(files) {  // [name, bytes]
  const parts = [], list = []; let at = 0; const utf = new TextEncoder();
  for (const [name, bytes] of files) {
    const n = utf.encode(name), c = crc(bytes), head = new Uint8Array(30), v = new DataView(head.buffer); v.setUint32(0, 0x04034b50, true); v.setUint16(4, 20, true); v.setUint16(12, 33, true); v.setUint32(14, c, true); v.setUint32(18, bytes.length, true); v.setUint32(22, bytes.length, true); v.setUint16(26, n.length, true);
    const row = new Uint8Array(46), w = new DataView(row.buffer); w.setUint32(0, 0x02014b50, true); w.setUint16(4, 20, true); w.setUint16(6, 20, true); w.setUint16(14, 33, true); w.setUint32(16, c, true); w.setUint32(20, bytes.length, true); w.setUint32(24, bytes.length, true); w.setUint16(28, n.length, true); w.setUint32(42, at, true);
    parts.push(head, n, bytes); list.push(row, n); at += 30 + n.length + bytes.length;
  }
  const end = new Uint8Array(22), v = new DataView(end.buffer), size = list.reduce((s, b) => s + b.length, 0); v.setUint32(0, 0x06054b50, true); v.setUint16(8, files.length, true); v.setUint16(10, files.length, true); v.setUint32(12, size, true); v.setUint32(16, at, true);
  return new Blob([...parts, ...list, end], { type: "application/zip" });
}
function surfaceFiles(seed, z, name, wideMm, highMm, through) {  // the files of a tifxyz folder, and what is in it
  const f = makeSurface(seed, z, wideMm, highMm, through); if (!f) return null;
  let r0 = Infinity, r1 = -1, c0 = Infinity, c1 = -1; for (let r = 0; r < f.rows; r++) for (let c = 0; c < f.columns; c++) if (f.support[r * f.columns + c]) { r0 = Math.min(r0, r); r1 = Math.max(r1, r); c0 = Math.min(c0, c); c1 = Math.max(c1, c); }
  const rows = r1 - r0 + 1, columns = c1 - c0 + 1, X_ = new Float32Array(rows * columns).fill(-1), Y_ = X_.slice(), Z_ = X_.slice(), support = new Uint8Array(rows * columns), full = v => Math.round((A.ratio * v + (A.ratio - 1) / 2) * 8) / 8, low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
  for (let r = 0; r < rows; r++) for (let c = 0; c < columns; c++) {
    const q = (r0 + r) * f.columns + c1 - c, p = r * columns + c; if (!f.support[q]) continue;  // the outermost end of the sheet comes first
    const v = [full(f.x[q]), full(f.y[q]), full(f.height[r0 + r])]; X_[p] = v[0]; Y_[p] = v[1]; Z_[p] = v[2]; support[p] = f.support[q]; v.forEach((a, i) => { low[i] = Math.min(low[i], a); high[i] = Math.max(high[i], a); });
  }
  const own = [0, 0, 0]; let area = 0;  // of every cell as two triangles, in voxels
  const tri = (a, b, c) => { const u = [X_[b] - X_[a], Y_[b] - Y_[a], Z_[b] - Z_[a]], w = [X_[c] - X_[a], Y_[c] - Y_[a], Z_[c] - Z_[a]]; return Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; };
  for (let r = 0; r < rows - 1; r++) for (let c = 0; c < columns - 1; c++) { const a = r * columns + c, q = [a, a + 1, a + columns, a + columns + 1]; if (q.some(i => !support[i])) continue; const s = tri(q[0], q[1], q[2]) + tri(q[3], q[1], q[2]); area += s; for (const i of q) own[support[i]] += s / 4; }
  const cm2 = v => v * (A.um * 1e-4) ** 2, number = Math.floor(f.here), folder = `w${number < 0 ? "-" : "+"}${String(Math.abs(number)).padStart(3, "0")}_z${String(Math.round(z)).padStart(5, "0")}${name || ""}`;
  const meta = { format: "tifxyz", type: "seg", uuid: identity(JSON.stringify([folder, A.volume, low, high, area])), name: folder, scale: [1 / (A.ratio * EVERY), 1 / (A.ratio * EVERY)], bbox: [low, high], area_vx2: area, area_cm2: cm2(area), area_cm2_by_support: { field_only: cm2(own[1]), detected: cm2(own[2]) }, voxel_size_um: A.um, ...frameOf(1),
    source: `TurnLinks in the browser, ${kept.filter(Boolean).length} marks, volume ${A.volume}`, scroll: A.scroll, layout: { columns: "outermost end first", rows: "increasing z" }, normal_outward_sign: A.sense > 0 ? -1 : 1,
    support_note: "2 detected sheet with this number, 1 a hole that the surface goes over, 0 nothing", winding: number, winding_shown: number - A.first + 1, turns: [f.turns[c1], f.turns[c0]].map(v => Math.round(1000 * v) / 1000) };
  const files = [["x.tif", tiff(X_, rows, columns)], ["y.tif", tiff(Y_, rows, columns)], ["z.tif", tiff(Z_, rows, columns)], ["support.tif", tiff(support, rows, columns)], ["meta.json", new TextEncoder().encode(JSON.stringify(meta, null, 1))]];
  return { folder, winding: number, winding_shown: meta.winding_shown, files: files.map(([n, b]) => [`${folder}/${n}`, b]), area_cm2: cm2(area), detected_cm2: cm2(own[2]), pieces: f.pieces, apart: f.apart * A.unit / 1000, rows, columns, turns: Array.from({ length: columns }, (_, c) => f.turns[c1 - c]) };  // turns: of every column, its number and how far round it is
}
