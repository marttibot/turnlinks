// The solver in the page itself: live.wasm (web/live_wasm.cpp) and the solved problem (web/export_live.py). MIT licence.
// The same rules as in src/tl_live.py.
const LAYER = 24, SURE = 100, LIGHT = 12, LINK = 4, PULL = 24000, HEIGHT = 2.2, CATCH = A.um > 5 ? 3 : HEIGHT, BESIDE = 17, SWITCH = 6, WIDE = 8, RUNG = 4, APART = 64;
let X_, Q, layerOf;  // the program, the pieces of sheet, and which of them lie in every layer
const gunzip = b => new Response(b.stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
async function unpack(name, every = 1e4) {  // a file packed with gzip. A connection that breaks off, or brings less than 1 MB in 10 s, is given up, and a new one goes on from there; after a few of them it is the line of this computer
  const parts = [], all = A.bytes[name]; let got = 0;
  for (let gone = 0; ; gone++) {
    const stop = new AbortController(); let had = got, watch = 0;
    try {
      const r = await fetch(name, { signal: stop.signal, headers: got ? { Range: `bytes=${got}-` } : {} }); if (!r.ok) throw Object.assign(new Error(name + " did not come"), { not: r.status < 500 });
      if (got && r.status !== 206) parts.length = got = had = 0;  // this server cannot go on in the middle
      const reader = r.body.getReader();
      if (gone < 4) watch = setInterval(() => { if (got - had < 1e6) stop.abort(); had = got; }, every);
      for (;;) { const { done, value } = await reader.read(); if (done) break; parts.push(value); got += value.length; coming(name, got / all); }
      if (got < all) throw new Error(name + " broke off"); return await gunzip(new Blob(parts));
    } catch (e) { if (e.not || gone > 7) throw e; await wait(every / 20 * Math.min(gone, 4)); } finally { clearInterval(watch); }
  }
}
const shares = {};
function coming(name, share) {
  shares[name] = Math.min(1, share); let sum = 0, all = 0;
  for (const k in A.bytes) { sum += A.bytes[k] * (shares[k] || 0); all += A.bytes[k]; }
  loading(sum, all);
}
const join = (bytes, n, k) => {  // numbers whose first bytes lie together, then their second ones ...
  const out = new Uint8Array(n * k); for (let j = 0; j < k; j++) for (let i = 0, o = j * n; i < n; i++) out[i * k + j] = bytes[o + i]; return out.buffer;
};
const three = (bytes, n) => { const out = new Int32Array(n); for (let i = 0; i < n; i++) out[i] = bytes[i] | bytes[n + i] << 8 | bytes[2 * n + i] << 24 >> 8; return out; };  // numbers of 3 bytes
const nothing = () => 0, wasi = new Proxy({}, { get: () => nothing });  // what the solver would ask of a system. Not made inside of loaded: it stays, and would hold all files as they were unpacked, 125 MB of PHerc. 332
const loaded = (async () => {
  const program = WebAssembly.instantiateStreaming ? WebAssembly.instantiateStreaming(fetch("live.wasm"), { wasi_snapshot_preview1: wasi }) : fetch("live.wasm").then(r => r.arrayBuffer()).then(b => WebAssembly.instantiate(b, { wasi_snapshot_preview1: wasi }));
  const [w, g, p, s] = await Promise.all([program, unpack("graph.bin"), unpack("pieces.bin"), (A.witnesses || []).length ? unpack("said.bin") : null]);
  await painted(); X_ = w.instance.exports; if (X_._initialize) X_._initialize();
  // ---- pieces: x, y in 1/8 voxel, z in the layer in 1/8, normal in 1/127 (outward), layer
  const n = A.pieces, b = new Uint8Array(p); let o = 0; const take = (k, T) => { const v = new T(join(b.subarray(o, o + n * k), n, k)); o += n * k; return v; };
  const x = take(2, Uint16Array), y = take(2, Uint16Array), dz = take(1, Uint8Array), nz = take(1, Int8Array), ny = take(1, Int8Array), nx = take(1, Int8Array), layer = take(1, Uint8Array);
  Q = { x: Float32Array.from(x, v => v / 8), y: Float32Array.from(y, v => v / 8), z: new Float32Array(n), nz, ny, nx, layer };
  layerOf = Array.from({ length: A.layers }, () => []);
  for (let i = 0; i < n; i++) { Q.z[i] = (A.layer0 + layer[i]) * LAYER + dz[i] / 8; layerOf[layer[i]].push(i); }
  // ---- the problem: relations of every node, then their columns
  const G_ = new Uint8Array(g), m = A.relations; let q = 0; const col = (count, k) => { const v = join(G_.subarray(q, q + count * k), count, k); q += count * k; return v; };
  const label = A.wide ? new Int16Array(col(n, 2)) : new Int8Array(col(n, 1)), many = new Uint8Array(col(n, 1)), far = three(G_.subarray(q, q += 3 * m), m), lo = new Uint16Array(col(m, 2)), hi = new Uint16Array(col(m, 2)), force = new Int16Array(col(m, 2)), r = new Int8Array(col(m, 1));
  const at = bytes => X_.room(bytes), L = at(4 * n), a = at(4 * m), bb = at(4 * m), f = at(4 * m), l = at(2 * m), h = at(2 * m), rr = at(2 * m), B_ = X_.memory.buffer;
  new Int32Array(B_, L, n).set(label); new Int32Array(B_, f, m).set(force); new Uint16Array(B_, l, m).set(lo); new Uint16Array(B_, h, m).set(hi); new Int16Array(B_, rr, m).set(r);
  const pa = new Int32Array(B_, a, m), pb = new Int32Array(B_, bb, m);
  for (let i = 0, k = 0; i < n; i++) for (let c = 0; c < many[i]; c++, k++) { pa[k] = i; pb[k] = i + far[k]; }
  Q.a = pa.slice(); Q.b = pb.slice(); Q.link = new Uint8Array(m); for (let k = 0; k < m; k++) Q.link[k] = lo[k] === hi[k] && lo[k] > 0.2 * A.sc ? 1 : 0; Q.w = lo;
  Q.said = []; Q.sure = [];  // what other unrollings say: the number there, and how sure it is
  if (s) { const S_ = new Uint8Array(s); A.witnesses.forEach((_, j) => { const less = new Int16Array(join(S_.subarray(3 * n * j, 3 * n * j + 2 * n), n, 2)); Q.said.push(Int32Array.from(less, (v, i) => label[i] - v)); Q.sure.push(S_.slice(3 * n * j + 2 * n, 3 * n * (j + 1))); }); }
  Q.first = label;  // the numbers that the pictures are sorted by
  if (!X_.begin(n, m, L, a, bb, f, l, h, rr)) throw new Error("the problem is not solved");
  for (const v of [L, a, bb, f, l, h, rr]) X_.give_back(v);
})();
loaded.catch(e => { $("load").hidden = $("example").hidden = true; A.example_fibre = null; $("time").textContent = "It did not start"; $("what").textContent = location.protocol === "file:" ? "A page that is opened as a file may not read the files next to it. Start a web server in its folder, python3 -m http.server 8000, and open http://127.0.0.1:8000" : `${e.message || e}. Reload the page to try again.`; });

const numberOf = () => new Int32Array(X_.memory.buffer, X_.labels(), A.pieces);
let seen_ = null, lately = { nodes: new Int32Array(0), before: new Int32Array(0) };  // all numbers after the last answer; what it has changed, and what that was before
function remember(changed) {
  if (!seen_) seen_ = Int32Array.from(Q.first);
  const nodes = changed ? new Int32Array(X_.memory.buffer, X_.which(), changed).slice() : new Int32Array(0), k = numberOf(), before = nodes.map(i => seen_[i]);
  for (const i of nodes) seen_[i] = k[i]; lately = { nodes, before };
}
let inner = null;  // the pieces next to the core, eight windings: { at, was: their numbers at first, began, now: what the innermost winding was and is called }
function named(r) {  // the solver knows differences only, and moves the smaller side. If nearly all pieces next to the core have moved by one, then it is everything else that has another number. As in src/tl_live.py
  if (!inner) { const at = []; Q.first.forEach((v, i) => { if (v < A.first + 8) at.push(i); }); inner = { at, was: at.map(i => Q.first[i]), began: A.first, now: A.first }; }
  const k = numberOf(), many = new Map(), was = inner.now; inner.at.forEach((i, j) => { const d = k[i] - inner.was[j]; many.set(d, (many.get(d) || 0) + 1); });
  for (const [d, n] of many) if (n > 0.9 * inner.at.length) inner.now = inner.began + d;
  const shift = inner.now - was; let same = 0; if (shift) lately.nodes.forEach((i, j) => { if (k[i] - lately.before[j] === shift) same++; });
  return { ...r, first: inner.now, shift, moved: shift ? A.pieces - same : r.changed };
}
function coreAt(z) {
  const c = A.core; let i = 0; while (i < c.length - 2 && c[i + 1][0] < z) i++;
  const t = Math.min(1, Math.max(0, (z - c[i][0]) / (c[i + 1][0] - c[i][0]))); return [c[i][1] + t * (c[i + 1][1] - c[i][1]), c[i][2] + t * (c[i + 1][2] - c[i][2])];
}
const turn = (x, y, z) => { const o = coreAt(z); return Math.atan2(y - o[1], x - o[0]) / (2 * Math.PI); };
const steps = a => A.sense * Math.floor(a - A.cut), turnOf = i => turn(Q.x[i], Q.y[i], Q.z[i]), near1 = d => d - Math.round(d);
function beside(z, y, x, lift = 0, high = HEIGHT) {  // the pieces of sheet at a point: how far it lies from the middle of each, and which piece. lift: so far outside of its sheet the point is expected
  const out = [], l0 = Math.floor(z / LAYER) - A.layer0;
  for (let l = Math.max(0, l0 - 1); l <= Math.min(A.layers - 1, l0 + 1); l++) for (const i of layerOf[l]) {
    const dx = x - Q.x[i], dy = y - Q.y[i]; if (Math.abs(dx) > 19 || Math.abs(dy) > 19) continue;
    const dz = z - Q.z[i], up = (dz * Q.nz[i] + dy * Q.ny[i] + dx * Q.nx[i]) / 127, h = Math.abs(up - lift); if (h >= high) continue;
    const s = Math.sqrt(Math.max(0, dx * dx + dy * dy + dz * dz - up * up)); if (s <= BESIDE + 2) out.push([h + 0.05 * s, i]);
  }
  return out;
}
const under = (...p) => beside(...p).reduce((a, b) => b[0] < a[0] ? b : a, [Infinity, -1])[1];
function follow(points) {  // under() for the points of a traced fibre, half a millimetre apart, as one_sheet() in src/tl_marks.py: the line changes from one number to another only where the points of a few millimetres say so. A piece may lie a bit further away than from a single mark: nobody traces a straight line
  const k = numberOf(), came = []; let last = null;
  const there = points.map(p => {  // of every number that lies beside a point the nearest piece
    const t = turn(p[2], p[1], p[0]), a = last === null ? t : last + near1(t - last), here = new Map(); last = a;
    for (const [far, i] of beside(...p, 0, CATCH)) { const v = k[i] - steps(a + near1(turnOf(i) - a)); if (far < (here.get(v) || [CATCH])[0]) here.set(v, [far, i]); }
    return here;
  });
  const levels = [...new Set(there.flatMap(here => [...here.keys()]))]; if (!levels.length) return points.map(() => -1);
  let best = levels.map(() => 0);
  for (const here of there) { const least = Math.min(...best), at = best.indexOf(least), stay = best.map(v => v <= least + SWITCH); came.push(stay.map((s, i) => s ? i : at)); best = best.map((v, i) => (stay[i] ? v : least + SWITCH) + (here.get(levels[i]) || [CATCH])[0]); }
  const out = []; let at = best.indexOf(Math.min(...best)); for (let j = points.length - 1; j >= 0; j--) { out[j] = (there[j].get(levels[at]) || [0, -1])[1]; at = came[j][at]; } return out;
}
function around(j, radius) {  // pieces of the same sheet around one, by the numbers as they are now
  const out = [], k = numberOf(), aj = turnOf(j), sheet = k[j] - steps(aj), l0 = Q.layer[j];
  for (let l = Math.max(0, l0 - 2); l <= Math.min(A.layers - 1, l0 + 2); l++) for (const i of layerOf[l]) {
    const dx = Q.x[i] - Q.x[j], dy = Q.y[i] - Q.y[j], dz = Q.z[i] - Q.z[j]; if (Math.abs(dx) > radius || Math.abs(dy) > radius || dx * dx + dy * dy + dz * dz > radius * radius) continue;
    if (Math.abs((dz * Q.nz[j] + dy * Q.ny[j] + dx * Q.nx[j]) / 127) >= 3 + 0.08 * radius) continue;
    if (k[i] - steps(aj + near1(turnOf(i) - aj)) === sheet) out.push(i);
  }
  return out;
}
const kept = [];  // the marks: points, numbers, places of their relations; null = taken away
const apart = (k, q) => { const a = Q.a[q], b = Q.b[q], t = turnOf(a); return k[a] - steps(t) !== k[b] - steps(t + near1(turnOf(b) - t)); };  // do the two ends of a link have different numbers, over the cut as well?
function heaviest(some, most, cell = 60) {  // where most of the weight of such links lies, no two places close together: [z, y, x, weight]. The more other unrollings have one sheet there, the more a link counts
  const heap = new Map();
  for (let q = 0; q < Q.a.length; q++) if (Q.link[q] && some(q)) {
    const a = Q.a[q], b = Q.b[q], t = turnOf(a), s = steps(t), r = steps(t + near1(turnOf(b) - t)), w = Q.w[q] * (Q.said.length ? 0.2 + Q.said.reduce((sum, v, j) => sum + (v[a] - s === v[b] - r ? Math.min(Q.sure[j][a], Q.sure[j][b]) / 15 : 0), 0) : 1);
    const key = Math.floor(Q.z[a] / cell) + "," + Math.floor(Q.y[a] / cell) + "," + Math.floor(Q.x[a] / cell); let c = heap.get(key); if (!c) heap.set(key, c = [0, 0, 0, 0]);
    c[0] += w * Q.z[a]; c[1] += w * Q.y[a]; c[2] += w * Q.x[a]; c[3] += w;
  }
  const out = [];
  for (const c of [...heap.values()].map(c => [c[0] / c[3], c[1] / c[3], c[2] / c[3], c[3]]).sort((a, b) => b[3] - a[3])) {
    if (out.every(o => Math.max(Math.abs(c[0] - o[0]), Math.abs(c[1] - o[1]), Math.abs(c[2] - o[2])) > 1.5 * cell)) out.push(c);
    if (out.length === most) break;
  }
  return out;
}
const breathe = () => new Promise(r => { if (!document.hidden) return setTimeout(r); const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); r(); }; c.port2.postMessage(0); });  // the page has its turn. A browser slows the timers of a page that nobody sees, but not its messages
let quit = false, pace = 4e6;  // somebody gives the search up; how many relations the solver looks at before the page has its turn
async function settled() {  // the new minimum, in short turns, so that the page stays alive. Null if it was given up
  for (quit = false; ;) {
    const t = performance.now(), changed = X_.settle(pace), ms = performance.now() - t; if (changed >= 0) return changed;
    pace = Math.round(Math.min(2e9, Math.max(1e5, pace * Math.min(3, Math.max(0.3, 100 / Math.max(1, ms))))));
    await breathe(); if (quit) return null;
  }
}
async function answer(ties, t0, along = []) {
  const before = along.length ? Int32Array.from(numberOf()) : null, changed = await settled(), gone = changed === null;
  if (gone && X_.last()) X_.back(); else if (gone) { X_.drop(); [...ties, ...along].forEach(q => X_.detach(q)); while (await settled() === null); }  // back to where it was
  const seconds = (performance.now() - t0) / 1000; if (!gone) remember(changed); if (gone) return { seconds, changed: 0, torn: 0, ties: 0, broken: 0, gone };
  const not = list => list.filter(q => !X_.kept(q)).length, r = named({ seconds, changed, torn: X_.torn() / A.sc, ties: ties.length, broken: not(ties), along: along.length, not_along: not(along) });
  if (before && changed) {  // between which heights numbers have changed, all but 1 % of them at either end
    const k = numberOf(), many = new Float64Array(A.layers); let sum = 0, low = -1, high = 0; before.forEach((v, i) => { if (v + r.shift !== k[i]) many[Q.layer[i]]++; });
    const all = many.reduce((s, v) => s + v, 0); many.forEach((v, l) => { sum += v; if (low < 0 && sum > 0.01 * all) low = l; if (sum - v < 0.99 * all) high = l; }); r.planes = [(A.layer0 + low) * LAYER, (A.layer0 + high + 1) * LAYER];
  }
  return r;
}
function goAlong(at) {  // for a count that holds all the way round, as go_along() in src/tl_live.py. at: of every point its piece, and the number that it should have
  const k = Int32Array.from(numberOf()), list = layerOf[Q.layer[at[0][0]]], wish = new Int32Array(list.length), asked = new Uint8Array(list.length), free = new Uint8Array(list.length), ground = at[0][0], sides = [0, 0];
  for (let j = 1; j < at.length; j++) {
    const n = k[at[j - 1][0]], m = k[at[j][0]], more = at[j][1] - at[j - 1][1] - (m - n); if (!more || m <= n) continue;
    list.forEach((i, q) => { if (k[i] >= m) wish[q] += more; if (k[i] > n && k[i] < m) free[q] = 1; else if (k[i] > n - WIDE && k[i] < m + WIDE) asked[q] = 1; });
  }
  free.forEach((f, q) => { if (f) asked[q] = 0; });
  wish.forEach((w, q) => { if (asked[q]) sides[w ? 1 : 0]++; }); if (!sides[0] || !sides[1]) return [];
  const weight = sides.map(n => Math.max(1, Math.min(65535, Math.round(Math.min(SURE, PULL * (A.link || 1) / n) * A.sc)))), out = [];
  list.forEach((i, q) => { if (asked[q] && i !== ground) out.push(X_.attach(ground, i, k[i] + wish[q] - k[ground], weight[wish[q] ? 1 : 0])); }); return out;
}
function heightsBetween(said) {  // what is said of two heights is asked between them as well, as between() in src/tl_live.py. said: for every height what goAlong() takes
  const k = numberOf(), lines = said.map(at => at.map(([i, w]) => [Q.layer[i], Q.y[i], Q.x[i], k[i], w])).sort((a, b) => a[0][0] - b[0][0]), more = line => line.slice(1).map((q, j) => q[4] - line[j][4] - (q[3] - line[j][3])), out = [];
  lines.slice(1).forEach((b, n) => {
    const a = lines[n], low = a[0][0], high = b[0][0], m = more(a);
    if (a.length !== b.length || String(m) !== String(more(b)) || !m.some(Boolean) || Math.abs(a[0][3] - b[0][3]) > 3 || high <= low || high - low > APART) return;
    for (let layer = low + RUNG; layer < high - RUNG / 2; layer += RUNG) {
      const t = (layer - low) / (high - low), near = t < 0.5 ? a : b, at = [];
      for (let j = 0; j < a.length; j++) {
        const y = a[j][1] + (b[j][1] - a[j][1]) * t, x = a[j][2] + (b[j][2] - a[j][2]) * t; let best = -1, far = Infinity;
        for (const i of layerOf[layer]) if (k[i] === near[j][3]) { const d = (Q.y[i] - y) ** 2 + (Q.x[i] - x) ** 2; if (d < far) { far = d; best = i; } }
        if (best < 0) break; at.push([best, near[j][4]]);
      }
      if (at.length === a.length) out.push(at);
    }
  });
  return out;
}
// ---- a sheet laid flat, by the same rules as in src/tl_strip.py; the pictures of the pieces come with the page
const FLAT = { count: 0, share: 1, turn: 0, last: null, place: null, later: false }, PW = 18, PH = 16;  // pixels of the picture of a piece
let small = null;  // their pictures: papyrus, writing
const grey = async name => { const i = new Image(); i.src = name; await i.decode(); const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(i, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data, out = new Uint8Array(d.length / 4); for (let k = 0; k < out.length; k++) out[k] = d[4 * k]; return out; };
async function smallPictures() {
  if (small || !A.small) return;
  const s = A.small, all = { wide: s.across * PW, of: new Int32Array(A.pieces).fill(-1), sheets: new Map(), per: s.across * Math.floor(s.height / PH) };
  const list = new Uint8Array(await gunzip(await (await fetch("small.bin")).blob()));
  if (s.whole) {  // a file for every winding and a few layers, which comes when a strip needs it
    all.block = new Int32Array(A.pieces); const count = new Map();
    for (let i = 0; i < A.pieces; i++) { const b = all.block[i] = Math.floor(Q.layer[i] / s.tall) * s.windings + Q.first[i] - s.low; if (list[i >> 3] >> (i & 7) & 1) { const c = count.get(b) || 0; all.of[i] = c; count.set(b, c + 1); } }
  } else {
    new Int32Array(join(list, s.pieces, 4)).forEach((i, k) => all.of[i] = k);
    for (let k = 0; k < s.sheets; k++) all.sheets.set(k, { ct: await grey(`ct/papyrus_${k}.jpg`), ink: await grey(`ct/writing_${k}.jpg`) });
  }
  small = all;
}
async function pictures(pieces, told) {  // fetches those that are not here yet
  if (!small.block) return;
  const s = A.small, want = new Set(); for (const i of pieces) if (small.of[i] >= 0) want.add(small.block[i]);
  for (const b of want) { const q = small.sheets.get(b); if (q) { small.sheets.delete(b); small.sheets.set(b, q); want.delete(b); } }  // the last ones used go last
  const list = [...want]; let done = 0;
  await Promise.all(Array.from({ length: 8 }, async () => {
    while (list.length) { const b = list.pop(), name = `${Math.floor(b / s.windings)}_${b % s.windings}.jpg`; small.sheets.set(b, { ct: await grey("ct/p" + name), ink: s.ink ? await grey("ct/w" + name) : null }); told(++done / want.size); }
  }));
  for (const b of small.sheets.keys()) { if (small.sheets.size <= 900) break; small.sheets.delete(b); }
}
function smooth(a, n, m, axis, far) {  // sums over the neighbours of an n x m table
  const out = new Float64Array(a.length), stride = axis ? 1 : m, len = axis ? m : n, lines = axis ? n : m;
  for (let l = 0; l < lines; l++) { const at = axis ? l * m : l; let s = 0; for (let i = -far; i < len; i++) { if (i + far < len) s += a[at + (i + far) * stride]; if (i - far - 1 >= 0) s -= a[at + (i - far - 1) * stride]; if (i >= 0) out[at + i * stride] = s; } }
  return out;
}
function layFlat(seed, z, by = null, only = false) {  // by: as another unrolling has the sheet; only: how much of it is there
  const k = by === null ? numberOf() : Q.said[by], sure = by === null ? null : Q.sure[by];
  if (sure && !sure[seed]) {  // it has no surface here: the nearest place of the same sheet where it has one
    let best = -1, least = 900; const nx = Q.nx[seed] / 127, ny = Q.ny[seed] / 127, nz = Q.nz[seed] / 127;
    for (let i = 0; i < A.pieces; i++) if (sure[i]) { const dx = Q.x[i] - Q.x[seed], dy = Q.y[i] - Q.y[seed], dz = Q.z[i] - Q.z[seed], d = dx * dx + dy * dy + dz * dz; if (d < least && Math.abs(dx * nx + dy * ny + dz * nz) < 2.5) { least = d; best = i; } }
    if (best < 0) return null; seed = best;
  }
  const past = i => { const p = A.sense * (turnOf(i) - A.cut); return p - Math.floor(p); }, o = coreAt(Q.z[seed]), t0 = k[seed] + past(seed);
  const planes = Math.min(A.high || 12, 12) * 1000 / A.unit, half = 60000 / A.unit, share = Math.min(1.5, half / (2 * Math.PI * Math.max(1, Math.hypot(Q.x[seed] - o[0], Q.y[seed] - o[1])))), wide = 1.25 * share;
  const mine = [], off = [];
  for (let i = 0; i < A.pieces; i++) { if (sure && !sure[i]) continue; const d = k[i] - t0; if (d < -wide - 1 || d > wide || Math.abs(Q.z[i] - z) > planes + 14 || small.block && small.of[i] < 0) continue; const f = d + past(i); if (Math.abs(f) < wide) { mine.push(i); off.push(f); } }
  if (mine.length < 10) return null;
  // the way of the sheet, layer by layer: the middles of the pieces, smoothed
  let l0 = 1e9, l1 = -1, r = 0; for (const i of mine) { l0 = Math.min(l0, Q.layer[i]); l1 = Math.max(l1, Q.layer[i]); r += Math.hypot(Q.x[i] - o[0], Q.y[i] - o[1]) / mine.length; }
  const n = l1 - l0 + 1, m = Math.max(8, Math.floor(4 * Math.PI * wide * r / 10)), step = 2 * wide / m, key = mine.map((i, j) => (Q.layer[i] - l0) * m + Math.min(m - 1, Math.max(0, Math.floor((off[j] + wide) / step))));
  let my = null, mx = null;
  for (let round = 0; round < 2; round++) {
    let w = new Float64Array(n * m), sy = new Float64Array(n * m), sx = new Float64Array(n * m);
    mine.forEach((i, j) => { const q = key[j], v = my ? 1 / (1 + (Math.hypot(Q.y[i] - my[q], Q.x[i] - mx[q]) / 4) ** 4) : 1; w[q] += v; sy[q] += v * Q.y[i]; sx[q] += v * Q.x[i]; });
    for (const [axis, far] of [[0, 3], [1, 1], [0, 3], [1, 1]]) { w = smooth(w, n, m, axis, far); sy = smooth(sy, n, m, axis, far); sx = smooth(sx, n, m, axis, far); }
    my = new Float64Array(n * m); mx = new Float64Array(n * m);
    for (let l = 0; l < n; l++) {
      const good = []; for (let b = 0; b < m; b++) if (w[l * m + b] > 1e-3) good.push(b); if (!good.length) continue;
      for (let b = 0, g = 0; b < m; b++) { while (g < good.length - 1 && good[g + 1] <= b) g++; const p = good[g], q = good[Math.min(g + 1, good.length - 1)], f = b <= p || q === p ? 0 : (b - p) / (q - p); const at = c => l * m + c; my[at(b)] = sy[at(p)] / w[at(p)] * (1 - f) + sy[at(q)] / w[at(q)] * f; mx[at(b)] = sx[at(p)] / w[at(p)] * (1 - f) + sx[at(q)] / w[at(q)] * f; }
    }
  }
  const long = new Float64Array(n * m);
  for (let l = 0; l < n; l++) { for (let b = 1; b < m; b++) { const at = l * m + b; long[at] = long[at - 1] + Math.hypot(my[at] - my[at - 1], mx[at] - mx[at - 1]); } const c = (m - 1) / 2, a = Math.floor(c), mid = long[l * m + a] * (1 - c + a) + long[l * m + Math.min(m - 1, a + 1)] * (c - a); for (let b = 0; b < m; b++) long[l * m + b] -= mid; }
  const along = (l, f) => { const at = Math.min(m - 1.001, Math.max(0, (f + wide) / step - 0.5)), a = Math.floor(at), h = at - a; return long[l * m + a] * (1 - h) + long[l * m + a + 1] * h; };
  const spot = (i, j) => [A.outward * along(Q.layer[i] - l0, off[j]) / 2, (A.down ? z - Q.z[i] : Q.z[i] - z) / 2];  // from the middle of the strip
  if (only) {  // within 3 cm to either side
    const R = Math.floor(planes), C = Math.floor(30000 / A.unit), there = new Uint8Array(R * C); let sum = 0;
    mine.forEach((i, j) => { const [c, r] = spot(i, j), c0 = Math.floor(c + C / 2) - PW / 2, r0 = Math.floor(r + R / 2) - PH / 2; for (let r = Math.max(0, r0); r < Math.min(R, r0 + PH); r++) for (let c = Math.max(0, c0); c < Math.min(C, c0 + PW); c++) there[r * C + c] = 1; });
    for (const v of there) sum += v; return sum / there.length;
  }
  const rows = Math.floor(planes), columns = Math.floor(half), way = new Float32Array(3 * m), l = Math.min(n - 1, Math.max(0, Math.floor(z / LAYER) - A.layer0 - l0));
  for (let b = 0; b < m; b++) { const at = A.outward > 0 ? b : m - 1 - b; way.set([A.outward * long[l * m + at] / 2 + columns / 2, my[l * m + at], mx[l * m + at]], 3 * b); }
  return { mine, spot, rows, columns, way, z, by, winding: by === null ? k[seed] : null, seed, turns: t0, wide, cells: by === null ? null : mine.map((i, j) => [...spot(i, j), Q.z[i], Q.y[i], Q.x[i], sure[i] / 15]) };
}
function compose({ mine, spot, rows, columns, way, z, by, winding, seed, turns, wide }) {  // the pictures of the pieces side by side
  const N_ = rows * columns, ct = new Float32Array(N_), ink = new Float32Array(N_), weight = new Float32Array(N_), { across } = A.small;
  mine.forEach((i, j) => {
    const p = small.of[i]; if (p < 0) return;
    const [c_, r_] = spot(i, j), c0 = Math.floor(c_ + columns / 2) - PW / 2, r0 = Math.floor(r_ + rows / 2) - PH / 2, S_ = small.sheets.get(small.block ? small.block[i] : Math.floor(p / small.per)), q = small.block ? p : p % small.per, x0 = (q % across) * PW, y0 = Math.floor(q / across) * PH;
    for (let r = 0; r < PH; r++) { if (r0 + r < 0 || r0 + r >= rows) continue; for (let c = 0; c < PW; c++) { if (c0 + c < 0 || c0 + c >= columns) continue; let v = (PH / 2 + 0.2 - Math.abs(r + 0.5 - PH / 2)) * (PW / 2 + 0.2 - Math.abs(c + 0.5 - PW / 2)); v *= v; const at = (r0 + r) * columns + c0 + c, from = (y0 + r) * small.wide + x0 + c; weight[at] += v; ct[at] += v * S_.ct[from]; if (S_.ink) ink[at] += v * S_.ink[from]; } }
  });
  const lit = new Uint8Array(N_);  // what the last answer has brought to the sheet that runs through the middle
  if (by === null && lately.nodes.length) { const k = numberOf(), old = new Map(); lately.nodes.forEach((i, j) => old.set(i, lately.before[j])); const change = i => old.has(i) ? k[i] - old.get(i) : 0, own = change(seed); mine.forEach((i, j) => { if (change(i) === own) return; const [c_, r_] = spot(i, j), c0 = Math.floor(c_ + columns / 2) - PW / 2, r0 = Math.floor(r_ + rows / 2) - PH / 2; for (let r = Math.max(0, r0); r < Math.min(rows, r0 + PH); r++) lit.fill(1, r * columns + Math.min(columns, Math.max(0, c0)), r * columns + Math.min(columns, Math.max(0, c0 + PW))); }); }
  const there = new Uint8Array(N_); for (let q = 0; q < N_; q++) if (weight[q] > 0) { there[q] = 1; ct[q] /= weight[q]; ink[q] /= weight[q]; }
  return { rows, columns, ct, ink: A.small.ink === false ? null : ink, there, lit, winding, turns, wide, way, z, down: A.down, outward: A.outward, step: 2, count: ++FLAT.count, by };
}
async function strip(by = null) {  // the sheet at FLAT.place, as the numbers are now or as another unrolling has it
  const turn_ = ++FLAT.turn; FLAT.share = 0; const g = layFlat(...FLAT.place, by);
  if (g) await pictures(g.mine, v => { if (turn_ === FLAT.turn) FLAT.share = 0.97 * v; });  // an older question may still be waiting for its pictures
  if (turn_ !== FLAT.turn) return;  // something else has been asked for in the meantime
  FLAT.cells = g && g.cells; FLAT.last = g ? compose(g) : { rows: 0, count: ++FLAT.count, by }; FLAT.last.whole = wholes(...FLAT.place); FLAT.share = 1;
}
const wholes = (i, z) => Q.said.length ? [null, ...Q.said.keys()].map(by => { const v = layFlat(i, z, by, true); return v === null ? null : Math.round(1000 * v) / 1000; }) : [];
function gridOf(column) {  // places for a mark that takes over a part of a strip, as in src/tl_strip.py
  const mm = 2 * A.unit / 1000, side = 10 / mm, high = 5 / mm, fine = 1 / mm, rough = 1.4 / mm, best = new Map();
  for (const q of FLAT.cells) {
    const c = q[0] - column, r = q[1]; if (Math.abs(c) >= side || Math.abs(r) >= high || q[5] <= 0.3) continue;
    const a = Math.round(r / rough), b = Math.round(c / fine), key = a + "," + b, far = Math.hypot(r - a * rough, c - b * fine);
    if (!best.has(key) || best.get(key)[0] > far) best.set(key, [far, a, b, q.slice(2, 5)]);
  }
  return [...best.values()].sort((p, q) => p[1] - q[1] || (p[1] % 2 ? q[2] - p[2] : p[2] - q[2])).map(q => q[3]);
}
function partsOf(points, on = follow(points), numbers = null) {  // where the number of the sheet under such a line changes although it must not: point before, point, by how much. Live.parts in src/tl_live.py
  const k = numberOf(), out = []; let last = null, was = null, at = null;
  points.forEach((p, j) => {
    const t = turn(p[2], p[1], p[0]), a = last === null ? t : last + near1(t - last), i = on[j]; last = a; if (i < 0) return;
    const v = k[i] - steps(a + near1(turnOf(i) - a)) - (numbers ? numbers[j] : 0); if (was !== null && v !== was) out.push([at, j, v - was]); was = v; at = j;
  });
  return out;
}
function toOne(groups, tie) {  // the pieces of a fibre, each tied to one of them, in its middle, that has the number of most of the others: Live.to_one in src/tl_live.py
  const once = new Map(), k = numberOf(), count = new Map(); for (const g of groups) for (const [i, w] of g) if (!once.has(i)) { once.set(i, w); count.set(k[i] - w, (count.get(k[i] - w) || 0) + 1); }
  let level = null; for (const [v, n] of [...count].sort((p, q) => p[0] - q[0])) if (level === null || n > count.get(level)) level = v;
  const usual = [...once].filter(([i, w]) => k[i] - w === level), middle = [Q.z, Q.y, Q.x].map(q => { const v = usual.map(([i]) => q[i]).sort((a, b) => a - b), h = v.length >> 1; return v.length % 2 ? v[h] : (v[h - 1] + v[h]) / 2; });
  let hub = null, least = Infinity; for (const e of usual) { const d = Math.hypot(Q.z[e[0]] - middle[0], Q.y[e[0]] - middle[1], Q.x[e[0]] - middle[2]); if (d < least) { least = d; hub = e; } }
  for (const e of once) if (e[0] !== hub[0]) tie(hub, e);
  return hub;
}
S = {
  loaded,
  flat: A.small && A.tiles.length ? async (p, by = null, piece) => {  // piece: the one that is meant, where two lie on each other
    await loaded; const i = piece ?? under(...p); if (i < 0) return "No sheet there."; await smallPictures();
    if (!A.small.whole && small.of[i] < 0) return `This page has pictures of the windings ${A.small.from} to ${A.small.to} only, around the examples.`;
    FLAT.place = [i, p[0]]; if (by === null && !layFlat(i, p[0], null, true)) return "No sheet there."; strip(by); return true;
  } : null,
  async take(column) {
    const points = gridOf(column - FLAT.last.columns / 2), name = `as ${A.witnesses[FLAT.last.by]} has it`, r = points.length > 1 ? await S.mark({ points, numbers: null, name }) : null;
    if (!r || !r.changed) strip();
    return r;
  },
  flatShare: async () => ({ share: FLAT.share, count: FLAT.count }),
  flatRead: async () => FLAT.last,
  tile(l, plane, row, col) { const name = `${l < 0 ? "fine" + -l : "coarse" + l}_${plane}_${row}_${col}`; return A.pictures.includes(name) ? `ct/${name}.jpg` : ""; },
  async plane(z) {
    await loaded; const g = layerOf[Math.floor(z / LAYER) - A.layer0] || [], f = new Float32Array(4 * g.length);
    g.forEach((i, j) => {
      const nz = Q.nz[i] / 127, ny = Q.ny[i] / 127, nx = Q.nx[i] / 127, flat = Math.max(0.05, ny * ny + nx * nx), s = Math.sqrt(flat), t = (z - Q.z[i]) * nz / flat, half = 13 / Math.max(0.7, Math.max(Math.abs(ny), Math.abs(nx)) / s) / s;
      f[4 * j] = Q.x[i] - nx * t; f[4 * j + 1] = Q.y[i] - ny * t; f[4 * j + 2] = -ny * half; f[4 * j + 3] = nx * half;
    });
    return { n: g.length, f, node: Int32Array.from(g) };
  },
  async numbers(z) { await loaded; const k = numberOf(); return Int32Array.from(layerOf[Math.floor(z / LAYER) - A.layer0] || [], i => k[i]); },
  async others(z, by) { await loaded; return Int32Array.from(layerOf[Math.floor(z / LAYER) - A.layer0] || [], i => Q.sure[by][i] ? Q.said[by][i] : -32768); },  // the numbers of another unrolling, where it has a surface
  async before(z) { await loaded; const k = numberOf(), old = new Map(); lately.nodes.forEach((i, j) => old.set(i, lately.before[j])); return Int32Array.from(layerOf[Math.floor(z / LAYER) - A.layer0] || [], i => old.get(i) ?? k[i]); },
  async breaks(z) {
    const l = Math.floor(z / LAYER) - A.layer0, k = numberOf(), out = [];
    for (let q = 0; q < Q.a.length; q++) if (Q.link[q]) {
      const a = Q.a[q], b = Q.b[q]; if (Q.layer[a] !== l || Q.layer[b] !== l) continue;
      const ta = turnOf(a); if (k[a] - steps(ta) !== k[b] - steps(ta + near1(turnOf(b) - ta))) out.push((Q.x[a] + Q.x[b]) / 2, (Q.y[a] + Q.y[b]) / 2);
    }
    return Float32Array.from(out);
  },
  async mark(m) {  // parts: so many points belong to its first line, so many to the second ...: the same said at several heights
    const ties = [], lines = [], along = [], way = [], t0 = performance.now(), tie = (a, b) => { if (a[0] !== b[0]) ties.push(X_.attach(a[0], b[0], b[1] - a[1], Math.min(65535, (m.traced ? LIGHT * (A.link || 1) : SURE) * A.sc))); }; let lost = 0, first = 0, hold = null;
    const place = m.points.map(p => [...p]), sheet = (i, t) => numberOf()[i] - steps(t), steps_ = [];  // steps_: from one point to the next, their pieces and the numbers that these should have
    for (const many of m.parts || [m.points.length]) {
      const groups = [], on = m.traced ? follow(place.slice(first, first + many)) : null; let last = null; if (on) way.push(...on);  // for every point the pieces of its sheet around it, and the numbers that they should have
      for (let j = first; j < first + many; j++) {
        const p = place[j], t = turn(p[2], p[1], p[0]), a = last === null ? t : last + near1(t - last); last = a;
        let i = on ? on[j - first] : under(p[0], p[1], p[2]); const node = m.nodes ? m.nodes[j] : -1;
        if (node >= 0 && node !== i) {  // the piece that was clicked on, although another one lies nearer. If that has another number, the point moves to the middle of the piece, so that it is found again
          const q = [Q.z[node], Q.y[node], Q.x[node]], same = o => { const ta = turnOf(node); return o >= 0 && sheet(node, ta) === sheet(o, ta + near1(turnOf(o) - ta)); }; if (!same(i) && same(under(...q))) place[j] = q; i = node;
        }
        if (i < 0) { lost++; continue; }
        const g = [i, ...around(i, 600 / A.unit).filter(k => k !== i)].map(k => [k, (m.numbers ? m.numbers[j] : 0) + steps(a + near1(turnOf(k) - a))]); g.at = j; groups.push(g);
      }
      first += many; if (groups.length > 1) lines.push(groups);
      groups.forEach((g, j) => { if (j) steps_.push([groups[j - 1][0], g[0], groups[j - 1].at, g.at]); });
    }
    if (!lines.length) return null;
    const said = lines.map(groups => groups.map(g => g[0])), wishes = m.all_round ? [...said, ...heightsBetween(said)].map(goAlong) : [];  // by the numbers as they are now, before anything is tied
    for (const groups of lines) if (m.traced) hold = { hub: toOne(groups, tie), wants: Object.fromEntries(groups.map(g => [g.at, g[0][1]])) };
    else if (m.holds && groups.length === 2) { const [a, b] = m.holds.map(({ hub, want }, j) => [hub[0], groups[j][0][1] - want + hub[1]]); for (let k = 0; k < LINK; k++) tie(a, b); }  // two fibres that somebody has linked, as wholes: Live.meet in src/tl_live.py
    else groups.forEach((g, j) => {  // every group hangs together, and every piece on one of the next group
      for (let k = 1; k < g.length; k++) tie(g[0], g[k]);
      const h = groups[j + 1]; if (h) for (let k = 0; k < Math.max(g.length, h.length); k++) tie(g[k % g.length], h[k % h.length]);
    });
    for (const w of wishes) along.push(...w); const r = await answer(ties, t0, along); if (r.gone) return r; if (r.changed && FLAT.place && !FLAT.later) strip();
    const k = numberOf(), wants = j => m.numbers ? m.numbers[j] : 0, missed = [];
    if (m.traced) partsOf(place).forEach(([i, j, by]) => missed.push([i, j, 0, by]));  // and not every single piece that stays with another sheet
    else for (const [p, q, i, j] of steps_) { const off = k[q[0]] - q[1] - (k[p[0]] - p[1]); if (off) missed.push([i, j, wants(j) - wants(i), wants(j) - wants(i) + off]); }
    kept.push({ points: place, numbers: m.numbers, name: m.name, all_round: Boolean(m.all_round), parts: m.parts || null, traced: Boolean(m.traced), ties: ties.concat(along), change: ties.length ? X_.last() : 0 }); return { ...r, mark: kept.length - 1, lost, steps: steps_.length, missed, ...(m.traced ? { way, hold } : {}) };  // way: the piece at every point of a fibre
  },
  async undo(k) {
    if (k === undefined) k = kept.findLastIndex(Boolean); if (k < 0 || !kept[k]) return null;
    const t0 = performance.now(), quick = kept[k].change && kept[k].change === X_.last(); let r;  // the latest marks go without a search, one after the other
    if (quick) { const changed = X_.back(); remember(changed); r = named({ seconds: (performance.now() - t0) / 1000, changed, torn: X_.torn() / A.sc, ties: 0, broken: 0, along: 0, not_along: 0 }); }
    else { kept[k].ties.forEach(q => X_.detach(q)); r = await answer([], t0); X_.forget(); }
    if (r.changed && FLAT.place && !FLAT.later) strip(); kept[k] = null; return { ...r, mark: k };
  },
  quit() { quit = true; },
  marks: async () => kept,
  suggestions: async () => A.ideas || [],  // found with tl_live.py --suggest before the export
  async doubts() { await loaded; const k = numberOf(); return heaviest(q => apart(k, q), 400); },
  async tears() {  // where the last answer has torn a sheet: links whose ends had one number before
    await loaded; if (!lately.nodes.length) return []; const k = numberOf(), was = Int32Array.from(k); lately.nodes.forEach((i, j) => { was[i] = lately.before[j]; });
    return heaviest(q => (k[Q.a[q]] !== was[Q.a[q]] || k[Q.b[q]] !== was[Q.b[q]]) && apart(k, q) && !apart(was, q), 30);
  },
};
const plain = { mark: S.mark, undo: S.undo };  // without what for_work.js does with every mark
S.effect = async (column, most = 8) => {  // what S.take(column) would do: it is done, looked at and taken back at once. Given up after so many seconds
  const points = gridOf(column - FLAT.last.columns / 2); if (points.length < 2) return null;
  const place = FLAT.place, known = lately, late = setTimeout(() => { quit = true; }, 1000 * most); FLAT.place = null; let r;
  try {
    r = await plain.mark({ points, numbers: null, name: "" });
    if (r && !r.gone) { r.whole = wholes(...place)[0]; r.numbers = await S.numbers(place[1]); await plain.undo(r.mark); kept.length = r.mark; }
  } finally { clearTimeout(late); FLAT.place = place; lately = known; }
  return r;
};
