// ---- the page as the solver for VC3D. src/tl_vc3d.py --page serves this page on 127.0.0.1 and opens it with ?vc3d: then the page asks that program for work again and again, and
// answers; the program brings the answers into VC3D. Whoever traces there does not look at the page, and a browser slows the timers of such a page: so nothing here waits for one
const TRACED = new Map(), FROM = { handle: { name: "VC3D", away: true }, stamp: 0, had: new Map(), bad: 0 }, CUTS = 12, ACROSS = 0.8, DOT = 0.05, ROUGH = 0.3, NEXT = 0.15;  // TRACED: the fibres of VC3D by their uuid, each with its mark. The others as in src/tl_live.py
function setPoints(c) {  // of every point that somebody has set z y x and the way of the fibre there, in voxels of the run: set_points() in src/tl_marks.py
  const line = setByPeople(c), f = voxelsOf(c), far = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2; if (line.length < 2) return [];
  return (c.control_points || []).map(q => {
    const p = q.position || q; let k = 0; line.forEach((v, i) => { if (far(v, p) < far(line[k], p)) k = i; });
    const a = line[Math.min(k + 4, line.length - 1)], b = line[Math.max(k - 4, 0)], l = Math.max(Math.sqrt(far(a, b)), 1e-9); return [...[2, 1, 0].map(i => (p[i] + 0.5) / f - 0.5), ...[2, 1, 0].map(i => (a[i] - b[i]) / l)].map(v => Math.round(1e4 * v) / 1e4);
  });
}
function pointsOf(c, first) {  // the same points: z y x moved onto the sheet as the others of the fibre, how far round the core the fibre has come there, in turns, and z y x as they were set. first: the first point of its mark. points_of() in src/tl_live.py
  const line = setByPeople(c), f = voxelsOf(c), some = (c.control_points || []).map(q => q.position || q), far = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2; if (line.length < 2 || !some.length) return [];
  let last = turn(first[2], first[1], first[0]); const way = line.map(v => { const [z, y, x] = placeOf(v, f); return last += near1(turn(x, y, z) - last); }), at = fibreLine(c, some);
  return some.map((p, j) => { let k = 0; line.forEach((v, i) => { if (far(v, p) < far(line[k], p)) k = i; }); return [...at[j], way[k], ...placeOf(p, f)].map(v => Math.round(1e4 * v) / 1e4); });
}
function across(r, cuts) {  // where a surface runs in the planes across a fibre, as points x y z in voxels of the scan: across() in src/tl_live.py. r: what surfaceFiles() gives
  const [x, y, z] = [0, 1, 2].map(i => new Float32Array(r.files[i][1].buffer, 8, r.rows * r.columns)), step = EVERY * A.unit, n = Math.ceil(1000 * ACROSS / step), out = [], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  for (const q of cuts) {
    const m = [0, 1, 2].map(i => (q[i] + 0.5) * A.unit / A.um - 0.5), way = q.slice(3), line = [], p = (i, j) => { const k = i * r.columns + j; return i < r.rows && j < r.columns && z[k] > 0 ? [z[k], y[k], x[k]] : null; }; let least = Infinity, i0 = 0, j0 = 0;
    for (let i = 0; i < r.rows; i++) for (let j = 0; j < r.columns; j++) { const v = p(i, j); if (v) { const d = Math.hypot(v[0] - m[0], v[1] - m[1], v[2] - m[2]); if (d < least) { least = d; i0 = i; j0 = j; } } }
    if (least * A.um > 1.5 * step) continue;  // the fibre has left this part of the sheet
    for (let i = Math.max(i0 - n, 0); i <= i0 + n; i++) for (let j = Math.max(j0 - n, 0); j <= j0 + n; j++) for (const [k, l] of [[i + 1, j], [i, j + 1]]) {  // where the lines of the grid go through the plane
      const a = p(i, j), b = k <= i0 + n && l <= j0 + n && p(k, l); if (!a || !b) continue; const s = dot(a.map((v, e) => v - m[e]), way), t = dot(b.map((v, e) => v - m[e]), way); if (s * t < 0) line.push(a.map((v, e) => v + s / (s - t) * (b[e] - v)));
    }
    if (line.length < 2) continue; const mean = [0, 1, 2].map(e => line.reduce((s, v) => s + v[e], 0) / line.length), off = line.map(v => v.map((w, e) => w - mean[e])); let u = off.reduce((a, b) => dot(b, b) > dot(a, a) ? b : a);
    for (let e = 0; e < 30; e++) { const w = [0, 0, 0]; for (const v of off) { const d = dot(v, u); w.forEach((_, i) => { w[i] += d * v[i]; }); } const l = Math.sqrt(dot(w, w)) || 1; u = w.map(v => v / l); }  // the way in which they lie, and so their order
    const row = line.map((v, i) => [dot(off[i], u), v]).sort((a, b) => a[0] - b[0]).map(v => v[1]);
    row.slice(1).forEach((b, i) => { const a = row[i], gap = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) * A.um / 1000; if (gap < 1.5 * step / 1000) for (let t = 0; t < 1; t += DOT / Math.max(gap, DOT)) out.push([2, 1, 0].map(e => Math.round(100 * (a[e] + t * (b[e] - a[e]))) / 100)); });
  }
  return out;
}
function aside(r, place, [r0, r1, c0, c1] = [0, r.rows, 0, r.columns]) {  // how far a surface runs from a place z y x in voxels of the run, in mm: aside() in src/tl_live.py. r: what surfaceFiles() gives. Then: this part of its rows and columns only
  const [x, y, z] = [0, 1, 2].map(i => new Float32Array(r.files[i][1].buffer, 8, r.rows * r.columns)), m = place.map(v => (v + 0.5) * A.unit / A.um - 0.5), far = v => Math.hypot(v[0] - m[0], v[1] - m[1], v[2] - m[2]); let least = Infinity, near = 0;
  for (let i = r0; i < r1; i++) for (let k = i * r.columns + c0; k < i * r.columns + c1; k++) { const d = z[k] > 0 ? far([z[k], y[k], x[k]]) : Infinity; if (d < least) { least = d; near = k; } }
  const i0 = Math.floor(near / r.columns), j0 = near % r.columns;
  for (const [i, j] of [[i0 - 1, j0 - 1], [i0 - 1, j0], [i0, j0 - 1], [i0, j0]]) {  // and inside the four cells around that vertex
    const k = i * r.columns + j, c = [k, k + 1, k + r.columns, k + r.columns + 1]; if (i < 0 || j < 0 || i + 1 >= r.rows || j + 1 >= r.columns || c.some(q => !(z[q] > 0))) continue;
    for (let s = 0; s <= 1; s += 1 / 8) for (let t = 0; t <= 1; t += 1 / 8) { const w = [(1 - s) * (1 - t), (1 - s) * t, s * (1 - t), s * t]; least = Math.min(least, far([z, y, x].map(v => c.reduce((a, q, e) => a + w[e] * v[q], 0)))); }
  }
  return least * A.um / 1000;
}
function leaves(r, points, line, place, seed) {  // the points that somebody has set on a fibre, as far as a surface shows their side of the core at their height: how far it runs beside each, which winding is there, and whether the fibre has left the sheet. leaves() in src/tl_live.py. points: pointsOf(). line: the points of its mark. place, seed: where the surface was asked for, and the piece there
  const [x, y, z] = [0, 1, 2].map(i => new Float32Array(r.files[i][1].buffer, 8, r.rows * r.columns)), support = new Uint8Array(r.files[3][1].buffer, 8, r.rows * r.columns), step = EVERY * A.unit, out = [];
  const k = numberOf(), full = i => { const p = A.sense * (turnOf(i) - A.cut); return k[i] + p - Math.floor(p); }, on = follow(line), way = []; line.forEach((p, j) => { const t = turn(p[2], p[1], p[0]); way.push(j ? way[j - 1] + near1(t - way[j - 1]) : t); });
  const nearest = p => line.reduce((a, v, j) => { const d = Math.hypot(v[0] - p[0], v[1] - p[1], v[2] - p[2]); return d < a[0] ? [d, j] : a; }, [Infinity, 0]), from = (i, j) => full(i) - A.sense * (way[j] + near1(turnOf(i) - way[j])), [far, first] = nearest(place); let here = null;  // the number and the turn of its sheet are this much more than the way round that the fibre has come
  if (far * A.unit < 1000) here = from(seed, first);
  else {  // the place is one of another fibre: the number that most of the points have
    const some = on.map((i, j) => i < 0 ? null : from(i, j)).filter(v => v !== null), many = new Map(); if (!some.length) return out;
    for (const v of some) { const d = Math.round(v - some[0]); many.set(d, (many.get(d) || 0) + 1); } here = some[0] + [...many].sort((a, b) => b[1] - a[1] || a[0] - b[0])[0][0];
  }
  const high = Array.from({ length: r.rows }, (_, i) => { for (let c = 0; c < r.columns; c++) if (z[i * r.columns + c] > 0) return z[i * r.columns + c]; return Infinity; });
  points.forEach(([pz, py, px, t, ...set], j) => {
    const own = here + A.sense * t, m = [pz, py, px].map(v => (v + 0.5) * A.unit / A.um - 0.5), i = high.reduce((a, v, q) => Math.abs(v - m[0]) < Math.abs(high[a] - m[0]) ? q : a, 0); if (Math.abs(high[i] - m[0]) * A.um >= step) return;  // above or below it
    let least = Infinity, c = -1; for (let q = 0; q < r.columns; q++) if (z[i * r.columns + q] > 0 && Math.abs(r.turns[q] - own) < 0.15) { const [a, b] = [x, y].map(v => (v[i * r.columns + q] + 0.5) * A.um / A.unit - 0.5), d = Math.abs(near1(turn(a, b, pz) - t)); if (d < least) { least = d; c = q; } }
    const o = coreAt(pz), q = i * r.columns + c; if (c < 0 || least * 2 * Math.PI * Math.hypot(py - o[1], px - o[0]) * A.unit >= 1.5 * step) return;  // it does not reach so far, or has a hole there
    const w = 3 + Math.ceil(Math.hypot(z[q] - m[0], y[q] - m[1], x[q] - m[2]) * A.um / step), mm = aside(r, [pz, py, px], [Math.max(0, i - w), Math.min(r.rows, i + w + 1), Math.max(0, c - w), Math.min(r.columns, c + w + 1)]);
    const at = (...p) => { let e = beside(...p); if (!e.length) e = beside(...p, 0, 2 * HEIGHT); return e.sort((a, b) => a[0] - b[0]).map(v => full(v[1])); }, click = at(...set), there = at(pz, py, px), same = v => Math.round(v - own) === 0;  // the pieces under the point: as a click there finds them, and as the fibre is followed
    const e = nearest([pz, py, px])[1], next = [0, -1, 1, -2, 2].map(d => on[e + d]).find(v => v >= 0), parted = next !== undefined && !same(full(next)), [found] = parted ? [full(next)] : [...click, ...there];  // parted: for some millimetres around it the numbers have the fibre on another sheet
    out.push({ point: j + 1, mm, winding: found === undefined ? null : Math.floor(found) - A.first + 1, off: ![...click, ...there].some(same) && (parted || mm > NEXT && support[q] === 2), at: set.reverse().map(v => Math.round((v + 0.5) * A.unit / A.um - 0.5)) });
  });
  return out;
}
const base64 = b => { let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
S.vc3d = {  // what it is asked, in the words of a live session (src/tl_live.py)
  about: async () => ({ scroll: A.scroll, unit: A.unit, um: A.um, pieces: A.pieces, z0: A.layer0 * LAYER, z1: (A.layer0 + A.layers) * LAYER - 1, volume: (frameOf(1).coordinates || {}).volume_uuid ?? null }),
  doubts: async () => S.doubts(),
  async fibres({ fibres, there }) {  // fibres: new and changed ones. there: the uuids of all. They come in as those of a file that the page follows, but only what is new is looked at
    await loaded; const all = new Set(there), scan = (frameOf(1).coordinates || {}).volume_uuid;
    for (const c of fibres) { const id = (c.coordinates || {}).volume_uuid, points = id && scan && id !== scan ? [] : fibreLine(c); TRACED.set(c.uuid, { c, m: points.length > 1 && { points, numbers: null, name: fibreName(c), all_round: false, parts: null, traced: true } }); }  // one that was traced in another scan is left out
    for (const id of TRACED.keys()) if (!all.has(id)) TRACED.delete(id);
    const some = [...TRACED.values()].filter(q => q.m), names = new Map(some.map(q => [q.m.name, q.c])), now = new Map([...some.map(q => [signOf(q.m), { m: q.m }]), ...fibreLinks(some.map(q => q.c)).map(q => [JSON.stringify(q), { q, there: names }])]);
    const fresh = [...now].filter(([key]) => !FROM.had.has(key)), gone = [...FROM.had.keys()].filter(key => !now.has(key)), file = FILE; let r;
    FILE = FROM; FLAT.later = true; try { r = await S.takes({ fresh, gone, stamp: 0 }); } finally { FILE = file; FLAT.later = false; }  // no strip is made for every single one of them
    if (r.last) { const c = names.get(r.last.name); r.last.cuts = setPoints(c).slice(-CUTS); r.last.points = pointsOf(c, some.find(q => q.c === c).m.points[0]); } return { ...r, last: r.last || null };
  },
  async sheet({ point, wide = 60, high = 12, cuts = [], fibre = null, points = [] }) {  // the sheet through a place (z y x) as a surface. wide, high: mm to either side. fibre: the name of one that lies on it. points: those that somebody has set on it, as fibres() gives them
    await loaded; await smallPictures(); let i = under(...point); if (i < 0) i = under(...point, 0, 2 * HEIGHT); const m = fibre && kept.findLast(q => q && q.name === fibre), r = i < 0 ? null : surfaceFiles(i, point[0], "", wide, Math.min(high, A.high || high), m ? follow(m.points).filter(q => q >= 0) : []); if (!r) return null;
    const most = r.apart > ROUGH && surfaceFiles(i, point[0], "", Math.min(wide, NEARBY), Math.min(high, A.high || high), null);  // where a number lies on two sheets: the surface without this place, with most of the pieces
    return { files: Object.fromEntries(r.files.map(([name, b]) => [name.split("/").pop(), base64(b)])), winding: r.winding, winding_shown: r.winding_shown, area_cm2: r.area_cm2, detected_cm2: r.detected_cm2, across: across(r, cuts), aside: aside(r, point), apart: most ? aside(most, point) : 0, leaves: m && points.length ? leaves(r, points, m.points, point, i) : [] };
  }
};
if (new URLSearchParams(location.search || "").has("vc3d")) (async () => {
  const me = Math.random().toString(36).slice(2), headers = { "X-TurnLinks": "live", "Content-Type": "application/json" }, title = document.title, source = { name: "VC3D", host: "this computer", away: true, here: true }, talk = new BroadcastChannel("TurnLinks works for VC3D"); let over = false, sum = null, from = null, later = 0, bad = 0;  // sum: what has come in and is not shown yet. from: the numbers before it
  const says = trouble => { if (SOURCE === source) follows(trouble); };
  const show = async () => {  // what has come in, as for a file that the page follows; but not between many, and not while nobody sees the page
    clearTimeout(later); if (!sum || document.hidden) return; if (busy) { later = setTimeout(show, 300); return; } const r = { ...sum, first: undefined, changed: apartFrom(...from, A.first) }; sum = from = null;
    if (FLAT.place) strip(); await came(r, r.at && idle()); busy = working;
  };
  let working = false; const free = async () => { while (busy || trying) { await still(); await breathe(); } };  // somebody works in the page just now
  if (navigator.locks) navigator.locks.request("TurnLinks " + me, () => new Promise(() => {}));  // Chrome and Edge do not put a page to sleep that holds a lock,
  document.addEventListener("visibilitychange", () => { document.title = document.hidden ? "TurnLinks works for VC3D" : title; show(); });  // nor do they throw one away that has changed its title in the background
  talk.onmessage = () => { over = true; }; talk.postMessage(me);  // whoever starts src/tl_vc3d.py again gets another tab: the older one stops
  await loaded; SOURCE = source; says();
  while (!over) {
    let q; try { q = await (await fetch(`vc3d/next?${me}`, { headers, cache: "no-store" })).json(); if (bad) says(); bad = 0; } catch { if (!bad++) says("src/tl_vc3d.py does not answer. The page keeps asking."); await wait(1000); continue; }
    if (!q.id) continue; const a = { id: q.id }; clearTimeout(later);
    if (q.what === "reload") { await fetch("vc3d/answer", { method: "POST", headers, body: JSON.stringify({ ...a, answer: true, page: me }) }).catch(() => {}); location.reload(); return; }  // the same address shows another part of the scroll now
    try {
      if (!Object.hasOwn(S.vc3d, q.what)) throw new Error(`this page does not know “${q.what}”`); await free(); busy = working = true; if (q.what === "fibres") from ||= [Int32Array.from(numberOf()), A.first]; a.answer = await S.vc3d[q.what](q.sent || {});
      if (q.what === "fibres") { const r = a.answer; core(r); if (r.came || r.went) sum = !sum ? r : { ...(r.most > sum.most ? r : sum), came: sum.came + r.came, went: sum.went + r.went, seconds: sum.seconds + r.seconds, odd: r.odd || sum.odd }; }
    } catch (e) { a.error = String(e && e.message || e); } finally { busy = working = false; }
    if (!over) await fetch("vc3d/answer", { method: "POST", headers, body: JSON.stringify({ ...a, page: me }) }).catch(() => {}); if (sum && !document.hidden) later = setTimeout(show, 400);
  }
  says("another tab has taken over. This one can be closed.");
})();
