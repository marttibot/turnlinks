// ---- a page for work (web/export_live.py --whole): marks stay in this browser, are saved as a file and taken in, and a sheet is saved as a surface for VC3D
const KEEP = `TurnLinks ${A.scroll} ${A.pieces}`, set_ = S.mark, undo_ = S.undo, LINES = new Map();  // LINES: where the fibres run that are in, for the links to them
const give = (name, blob) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
const frameOf = many => { const id = /(?:^|\/)(\d{14})[-.]/.exec(A.volume || ""); return id ? { coordinates: { volume_uuid: id[1], scale_factor: many } } : {}; };  // the scan, in the words of VC3D's object store
function identity(text) {  // a UUID made of a text, so that the same marks have the same one
  let h = [0x811c9dc5, 0x9e3779b9, 0x85ebca6b, 0xc2b2ae35]; for (let i = 0; i < text.length; i++) h = h.map((v, k) => Math.imul(v ^ (text.charCodeAt(i) + k * 131), 0x01000193 + 2 * k) >>> 0);
  const x = h.map(v => (v ^ v >>> 15) >>> 0).map(v => v.toString(16).padStart(8, "0")).join(""); return `${x.slice(0, 8)}-${x.slice(8, 12)}-8${x.slice(13, 16)}-a${x.slice(17, 20)}-${x.slice(20)}`;
}
function collected(own = false) {  // all marks as point collections of VC3D, in voxels of the full scan, as src/tl_live.py saves them. own: without those of a file that comes in by itself with every visit
  const f = A.unit / A.um, out = {};
  kept.forEach((m, i) => { let first = 0; if (m && !(own && m.away)) (m.parts || [m.points.length]).forEach((many, j) => { const from = first; first += many; out[Object.keys(out).length + 1] = { name: (m.name || `live${i + 1}`) + (m.parts ? `, ${j + 1}` : ""), metadata: { winding_is_absolute: false, source: "", ...(m.all_round ? { all_round: true } : {}), ...(m.traced ? { traced: true } : {}), ...(m.parts ? { part_of: m.name || `live${i + 1}` } : {}) }, color: [1, 0.8, 0.2], points: Object.fromEntries(m.points.slice(from, first).map((p, k) => [k + 1, { p: [p[2], p[1], p[0]].map(v => (v + 0.5) * f - 0.5), wind_a: m.numbers ? m.numbers[from + k] : null, creation_time: 0 }])) }; }); });
  let next = 1; for (const c of Object.values(out)) { c.points = Object.fromEntries(Object.values(c.points).map(p => [next++, p])); c.uuid = identity(JSON.stringify([c.name, Object.values(c.points).map(p => [p.p, p.wind_a])])); }  // the object store of VC3D asks for this: no point id twice, and an identity
  return { vc_pointcollections_json_version: "1", voxel_size_um: A.um, ...frameOf(1), collections: out };
}
const keep = () => { try { localStorage.setItem(KEEP, JSON.stringify(collected(true))); } catch { /* a browser that keeps nothing */ } };
S.mark = async m => { const r = await set_(m); if (r) keep(); if (r && r.way && m.name) LINES.set(m.name, { points: m.points, way: r.way, hold: r.hold }); return r; };
S.undo = async k => { const r = await undo_(k); if (r) keep(); return r; };
S.save = () => { give(`${A.scroll}_marks.json`, new Blob([JSON.stringify(collected())], { type: "application/json" })); return kept.filter(Boolean).length; };
if (A.send) S.send = async () => {  // a form on GitHub with the marks in it; too many for an address go through the clipboard. Answers how many, and whether to paste
  const c = collected(), n = kept.filter(Boolean).length; if (!n) return { n };
  for (const q of Object.values(c.collections)) { delete q.color; delete q.uuid; const { all_round, part_of, traced } = q.metadata; q.metadata = { ...(all_round ? { all_round } : {}), ...(part_of ? { part_of } : {}), ...(traced ? { traced } : {}) }; for (const p of Object.values(q.points)) { p.p = p.p.map(v => Math.round(10 * v) / 10); delete p.creation_time; } }
  const marks = "```json\n" + JSON.stringify(c) + "\n```", say = more => `${n === 1 ? "A mark" : n + " marks"} for ${A.scroll}, set in the browser. ${more}\n\n`, form = body => `${A.send}?title=${encodeURIComponent(`Marks for ${A.scroll} (${n})`)}&body=${encodeURIComponent(body)}`;
  const all = form(say("What was wrong there, if you like:") + marks), paste = all.length > 7000; if (paste) await navigator.clipboard.writeText(marks);
  window.open(paste ? form(say("What was wrong there, if you like:") + "(Click here and press Ctrl+V: the marks are in your clipboard.)\n") : all, "_blank", "noopener"); return { n, paste };
};
const LIFT = [0.8, 2.2], CLING = 0.05, GAIN = 0.2, FEW = 6, DEPTHS = Array.from({ length: 35 }, (_, i) => i / 4 - 3), fibreName = c => (c.filename || (c.uuid || "fibre") + ".json").split("/").pop(), voxelsOf = c => A.unit / (c.voxel_size_um || A.um / ((c.coordinates || {}).scale_factor || 1));  // voxels of its file in one of the run
function setByPeople(c) {  // the line between the outermost points that somebody has set; beyond them VC3D goes on by itself. As set_by_people() in src/tl_marks.py
  const line = c.line_points || []; if (!c.control_points) return line; const far = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
  const at = c.control_points.map(q => { const p = q.position || q; let best = 0; line.forEach((v, i) => { if (far(v, p) < far(line[best], p)) best = i; }); return best; });
  return at.length > 1 ? line.slice(Math.min(...at), Math.max(...at) + 1) : [];
}
const placeOf = (v, f) => [2, 1, 0].map(i => (v[i] + 0.5) / f - 0.5);  // x y z in its file as z y x in voxels of the run
function onto([z, y, x], lift) {  // a point so far outside of its sheet, moved onto it: Numbered.onto in src/tl_live.py
  const i = under(z, y, x, lift), o = coreAt(z), r = Math.max(1e-3, Math.hypot(y - o[1], x - o[0]));
  return i < 0 ? [z, y - lift * (y - o[1]) / r, x - lift * (x - o[0]) / r] : [z - lift * Q.nz[i] / 127, y - lift * Q.ny[i] / 127, x - lift * Q.nx[i] / 127];
}
function ownDepth(points, usual) {  // how far outside of the detected surface a traced fibre runs: where its points, all together, fit the pieces best, if that is clearly better than at the usual depth. Without the numbers: else its own mark could move it, and the page would take it for another fibre. As own_depth() in src/tl_marks.py
  if (points.length < FEW) return usual;
  const middle = (DEPTHS[0] + DEPTHS.at(-1)) / 2, near = points.map(([z, y, x]) => beside(z, y, x, middle, DEPTHS.at(-1) - middle + HEIGHT).map(([, i]) => {  // of every piece beside a point: how high the point lies above it, and how far beside it
    const [dz, dy, dx] = [z - Q.z[i], y - Q.y[i], x - Q.x[i]], up = (dz * Q.nz[i] + dy * Q.ny[i] + dx * Q.nx[i]) / 127; return [up, 0.05 * Math.sqrt(Math.max(0, dx * dx + dy * dy + dz * dz - up * up))];
  }));
  const price = l => near.reduce((sum, some) => sum + some.reduce((least, [up, far]) => Math.min(least, Math.abs(up - l) + far), HEIGHT), 0) / points.length, cost = DEPTHS.map(price), pulled = cost.map((v, i) => v + CLING * Math.abs(DEPTHS[i] - usual)), own = pulled.indexOf(Math.min(...pulled));
  return price(usual) - cost[own] >= GAIN ? DEPTHS[own] : usual;
}
function fibreLine(c, also = []) {  // a fibre that was traced in VC3D: a point every half millimetre, moved from its layer onto the detected surface. As in src/tl_marks.py. also: more points x y z of it; then these alone, moved in the same way
  const line = setByPeople(c), f = voxelsOf(c), mm = A.unit / f / 1000, step = line.slice(1).map((v, i) => Math.hypot(v[0] - line[i][0], v[1] - line[i][1], v[2] - line[i][2]) * mm), all = step.reduce((s, v) => s + v, 0);
  const usual = LIFT[line.slice(1).reduce((s, v, i) => s + Math.abs(v[2] - line[i][2]), 0) * mm > 0.7 * all ? 1 : 0], on = new Set(); let way = 0, at = 0;
  for (let to = 0; line.length && to < all + 0.5; to += 0.5) { while (at < line.length - 1 && way < to) way += step[at++]; on.add(at); }
  const points = [...on].map(k => placeOf(line[k], f)), depth = ownDepth(points, usual);
  return (also.length ? also.map(v => placeOf(v, f)) : points).map(p => onto(p, depth));
}
function fibreLinks(some) {  // where two of them meet: one winding, or two neighbours, then the fibre along the scroll lies further in. Those that VC3D has set by itself are left out. As links() in src/tl_marks.py
  const there = new Map(some.map(c => [fibreName(c), c])), out = new Map(), way = c => (c.hv_classification || {}).manual_tag || (c.hv_classification || {}).automatic_tag || "";
  for (const c of some) for (const [key, more] of [["branches", 0], ["adjacent_branches", 1]]) for (const q of c[key] || []) {
    const name = (q.branch_file || "").split("/").pop(); if (!there.has(name) || q.auto) continue;
    const f = voxelsOf(c), at = p => [2, 1, 0].map(i => (p[i] + 0.5) / f - 0.5), ends = [[fibreName(c), at(q.control_point_position)], [name, at(q.branch_control_point_position)]], along = e => way(there.get(e[0])) === "V";
    if (more ? along(ends[1]) : ends[1][0] < ends[0][0]) ends.reverse(); if (more && !(along(ends[0]) && way(there.get(ends[1][0])) === "H")) continue;
    out.set(JSON.stringify(ends.map(e => [e[0], e[1].map(v => Math.round(10 * v))])), { ends, more });
  }
  return [...out.values()];
}
function oddLink({ ends, more }, there) {  // is this a link that somebody should look at again? In words, else null. As odd() in src/tl_links.py
  const um = A.unit, [one, other] = ends.map(([name, place]) => {
    const c = there.get(name), f = voxelsOf(c), line = setByPeople(c).map(v => [2, 1, 0].map(i => (v[i] + 0.5) / f - 0.5)), way = [0]; let near = 0, high = 0;
    line.forEach((v, i) => { if (i) { const s = v.map((w, k) => w - line[i - 1][k]); way.push(way[i - 1] + Math.hypot(...s) * um); high += Math.abs(s[0]) * um; } if (Math.hypot(...v.map((w, k) => w - place[k])) < Math.hypot(...line[near].map((w, k) => w - place[k]))) near = i; });
    return { some: line.filter((v, i) => Math.abs(way[i] - way[near]) <= 600), along: high > 0.7 * way.at(-1) };
  });
  const [v, h] = other.along ? [other, one] : [one, other]; let best = [Infinity]; for (const a of v.some) for (const b of h.some) { const d = Math.hypot(...a.map((w, k) => w - b[k])); if (d < best[0]) best = [d, a, b]; }
  const [d, a, b] = best, far = d * um; if (!a) return null;
  if (far > (one.along === other.along ? 1500 : 300)) return `the two fibres come no closer than ${(far / 1000).toFixed(1)} mm to each other there`;
  if (one.along === other.along) return null;
  const i = [a.map((w, k) => (w + b[k]) / 2), a, b].map(p => under(...p)).find(k => k >= 0); if (i === undefined) return null;
  const out = ((a[0] - b[0]) * Q.nz[i] + (a[1] - b[1]) * Q.ny[i] + (a[2] - b[2]) * Q.nx[i]) / 127 * um; if (more ? out <= 30 : out >= -30) return null;
  return `it says ${more ? "two neighbouring windings" : "one winding"}, but the fibre along the scroll runs ${Math.abs(out).toFixed(0)} µm ${more ? "outside" : "inside"} of the other one`;
}
function meeting({ ends, more }, lines) {  // such a link as a mark: each end is tied to where the mark of the fibre runs, not to the nearest sheet. null: one of the two is on no sheet there
  const points = [], nodes = [], holds = [];
  for (const [name, p] of ends) {
    const { points: line, way, hold } = lines.get(name), far = line.map(q => Math.hypot(...q.map((v, i) => v - p[i]))), j = far.indexOf(Math.min(...far));
    const near = [j - 2, j - 1, j, j + 1, j + 2].filter(i => i >= 0 && i < line.length && way[i] >= 0).sort((a, b) => far[a] - far[b])[0]; if (near === undefined) return null;
    points.push(line[near]); nodes.push(way[near]); holds.push({ hub: hold.hub, want: hold.wants[near] });
  }
  return { points, nodes, holds, numbers: more ? [0, more] : null, name: ends.map(e => e[0]).join(" and "), all_round: false, parts: null };
}
S.inside = text => {  // the marks in a file: point collections of VC3D, also those of turnlinks.py live, or traced fibres
  if (text.startsWith("SQLite")) throw new Error("this is the store of VC3D itself. This page reads what VC3D writes with Fibers, Export");
  const c = JSON.parse(text), f = A.unit / (c.voxel_size_um || A.um), marks = [], traced = { vc3d_fiber: [c], vc3d_fiber_collection: c.point_collections || [] }[c.type] || [];
  for (const q of traced) { const points = fibreLine(q); if (points.length > 1) marks.push({ points, numbers: null, name: fibreName(q), all_round: false, parts: null, traced: true }); }
  for (const q of Object.values(c.collections || {})) {
    if ((q.name || "").startsWith("TurnLinks:")) continue;  // places to look at (turnlinks.py live --places), no marks
    const p = Object.entries(q.points || {}).sort((a, b) => a[0] - b[0]).map(e => e[1]); if (p.length < 2) continue;
    const w = p.map(v => v.wind_a), one = w.some(v => v === null || v === undefined) || new Set(w).size === 1;
    const whole = (q.metadata || {}).part_of, points = p.map(v => [2, 1, 0].map(i => (v.p[i] + 0.5) / f - 0.5)), last = marks.at(-1);
    if (whole && last && last.whole === whole) { last.points.push(...points); last.numbers = one || !last.numbers ? null : [...last.numbers, ...w]; last.parts.push(p.length); }  // the same count at several heights is one mark
    else marks.push({ whole, points, numbers: one ? null : w, name: whole || q.name || "", all_round: Boolean((q.metadata || {}).all_round) || /all round\s*$/i.test(q.name || ""), parts: whole ? [p.length] : null, traced: Boolean((q.metadata || {}).traced) });
  }
  return { marks, traced };
};
const signOf = m => JSON.stringify([m.name, m.numbers, m.points.map(p => p.map(v => Math.round(100 * v)))]);
function contents(text) {  // the marks of a file, and then the links between its fibres, each under what makes it this one
  const { marks, traced } = S.inside(text); return new Map([...marks.map(m => [signOf(m), { m }]), ...fibreLinks(traced).map(q => [JSON.stringify(q), { q, there: new Map(traced.map(c => [fibreName(c), c])) }])]);
}
const oddOne = ({ q, there }) => { const text = q && oddLink(q, there); return text ? [q.ends.map(e => e[0]).join(" and "), text] : null; };
const putIn = ({ m, q }) => q ? q.ends.every(e => LINES.has(e[0])) ? S.mark(meeting(q, LINES) || { points: [] }) : undefined : S.mark(m);  // undefined: a link to a fibre that is not in
const apartFrom = (before, first, last) => { const now = numberOf(); let n = 0; for (let i = 0; i < now.length; i++) if (now[i] - last !== before[i] - first) n++; return n; };
S.has = m => kept.some(k => k && signOf(k) === signOf(m));  // is this mark set already?
S.open = async (text, told) => {  // sets them all, and the links between the fibres. Answers how many are set, how many lie on no sheet, and how many pieces have another number. told(k, n): is asked before every one
  await loaded; const out = { set: 0, not: 0, same: 0, moved: 0 }, before = Int32Array.from(numberOf()), first = A.first, list = [...contents(text).values()], here = new Set(kept.filter(Boolean).flatMap(k => [signOf(k), k.name])); let n = 0;
  for (const what of list) { if (told) await told(++n, list.length); if (here.has(what.m ? signOf(what.m) : what.q.ends.map(e => e[0]).join(" and "))) { out.same++; continue; } const r = await putIn(what); if (r === undefined) continue; const odd = oddOne(what); if (odd) { out.odd = out.odd || odd; out.odds = (out.odds || 0) + 1; } if (r && r.first !== undefined) out.first = r.first; r && !r.gone ? out.set++ : out.not++; }
  out.moved = apartFrom(before, first, out.first ?? first); return out;
};
// ---- a file that the browser may look into again: what is saved in it later comes in by itself, as with turnlinks.py live --watch
const ASKS = "“Access other apps and services on this device”";  // the words of Chrome and Edge, when they ask whether a page may read from 127.0.0.1
const MUCH = 0.03; let FILE = null;  // MUCH: as in src/tl_live.py. FILE: { handle, stamp, had, bad }; had: what was in it the last time, and which mark it is
S.address = text => {  // a file at an address (?marks=) instead of one that was dropped: a handle of the same kind. Whether it has been changed is seen by its text
  let u; try { u = new URL(text, location.href); } catch { throw new Error("this is not an address."); }
  const here = ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname), git = u.hostname === "github.com" && /^\/([^/]+\/[^/]+)\/(?:blob|raw)\/(.+)$/.exec(u.pathname); if (git) u = new URL(`https://raw.githubusercontent.com/${git[1]}/${git[2]}`);
  if (u.protocol !== "https:" && !(here && u.protocol === "http:")) throw new Error("only https addresses can be read, and http ones on this computer (127.0.0.1, localhost).");
  let last = null, turn_ = 0; const fail = text => Object.assign(new Error(text), { away: true }), state = async () => { for (const name of ["loopback-network", "local-network-access"]) try { return (await navigator.permissions.query({ name })).state; } catch { /* a browser that does not know it */ } };
  return { kind: "file", away: true, here, host: u.host, name: decodeURIComponent(u.pathname.split("/").pop()) || u.pathname, getFile: async () => {
    let r; try { r = await fetch(u.href, { cache: "no-store" }); } catch { const may = here && await state(); throw fail(!here ? "no answer, or its server does not let other pages read it (CORS). The page keeps asking." : may === "denied" ? `the browser has blocked ${ASKS} for this page. The icon next to the address of the page changes that.` : `no answer. Is src/serve_marks.py running${["localhost", "127.0.0.1", "[::1]"].includes(location.hostname) ? "?" : `, and has the browser blocked ${ASKS} for this page? The icon next to the address of the page shows it.`} The page keeps asking.`); }
    if (!r.ok) throw Object.assign(fail(`the server says ${r.status}. The page keeps asking.`), here && r.status === 404 && !/only one file/.test(await r.text().catch(() => "")) ? { waits: last === null ? "first" : "next" } : {}); const now = await r.text(); if (now !== last) { last = now; turn_++; } return { lastModified: turn_, text: async () => last };  // waits: VC3D has not written it yet
  } };
};
const awayToo = k => { if (FILE.handle.away && k >= 0 && kept[k]) kept[k].away = true; };  // such a mark is not kept in the browser: it comes in again with the next visit, if it is still in the file
S.follow = (handle, text, stamp) => {  // text: what was in it when it was taken in
  const had = new Map([...contents(text)].map(([key, { q }]) => [key, kept.findLastIndex(k => k && (q ? k.name === q.ends.map(e => e[0]).join(" and ") : signOf(k) === key))])); FILE = { handle, stamp, had, bad: 0 }; had.forEach(awayToo); keep(); return handle.name;
};
S.saved = async () => {  // what has come into it and gone out of it since then; at: where to look. null: nothing
  if (!FILE) return null; const f = await FILE.handle.getFile(); if (f.lastModified === FILE.stamp) return null; let now;
  try { now = contents(await f.text()); } catch (e) { if (++FILE.bad === 5) throw e; return null; }  // it is still being written: once more in a second
  FILE.bad = 0; const stamp = f.lastModified, fresh = [...now].filter(([key]) => !FILE.had.has(key)), gone = [...FILE.had.keys()].filter(key => !now.has(key)), marks = fresh.filter(e => e[1].m);
  if (!fresh.length && !gone.length) { FILE.stamp = stamp; return null; }
  return { fresh, gone, stamp, at: marks.length === 1 ? await S.slip(marks[0][1].m) : null };
};
S.takes = async ({ fresh, gone, stamp }) => {  // first out, then in: a fibre that has been changed is both
  FILE.stamp = stamp;
  const t0 = performance.now(), before = Int32Array.from(numberOf()), first = A.first, r = { file: FILE.handle.name, came: 0, went: 0, left: 0, torn: 0, first, at: null, much: null }; let most = 0;
  const done = q => { if (q && q.first !== undefined) r.first = q.first; return q && !q.gone ? 1 : 0; };
  for (const key of gone) { const k = FILE.had.get(key); FILE.had.delete(key); if (k >= 0 && kept[k]) r.went += done(await S.undo(k)); }
  for (const [key, what] of fresh) {
    await breathe(); let at = what.m ? await S.slip(what.m) : what.q.ends[0][1]; const q = await putIn(what), ok = done(q), far = p => Math.hypot(...p.map((v, i) => v - at[i]));
    if (ok && q.way) at = what.m.points.filter((_, j) => q.way[j] >= 0).reduce((a, b) => far(b) < far(a) ? b : a, [Infinity, 0, 0]);  // the nearest point of the fibre that lies on a sheet
    if (ok && what.m && q.changed >= (r.last ? r.last.changed : 0)) r.last = { name: what.m.name, at, changed: q.changed };
    r.odd = oddOne(what) || r.odd; FILE.had.set(key, ok ? q.mark : -1); if (ok) awayToo(q.mark); r.came += ok;
    if (ok && q.changed > most) { most = q.changed; r.at = at; r.much = most > MUCH * A.pieces ? [what.m ? what.m.name : what.q.ends.map(e => e[0]).join(" and "), most] : null; }
  }
  keep(); r.most = most; r.changed = apartFrom(before, first, r.first); r.seconds = (performance.now() - t0) / 1000; return r;
};
S.slip = async m => {  // where the numbers part with what a mark says, else its middle: the place to look at
  await loaded; const parts = partsOf(m.points, m.traced ? follow(m.points) : m.points.map(p => under(...p)), m.numbers);
  return m.points[parts.length ? parts[0][1] : m.points.length >> 1];
};
S.restore = async told => { await loaded; let old = null; try { old = localStorage.getItem(KEEP); } catch { /* nothing kept */ } return old ? S.open(old, told) : null; };
S.surface = async () => {
  if (!FLAT.place) return null; const t0 = performance.now(); await new Promise(r => setTimeout(r, 20)); const r = surfaceFiles(...FLAT.place);
  if (!r) return null; give(r.folder + ".zip", zip(r.files)); return { ...r, folder: r.folder + ".zip, in your downloads", seconds: (performance.now() - t0) / 1000 };
};
