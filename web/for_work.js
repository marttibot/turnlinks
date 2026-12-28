// ---- a page for work (web/export_live.py --whole): marks stay in this browser, are saved as a file and taken in, and a sheet is saved as a surface for VC3D
const KEEP = `TurnLinks ${A.scroll} ${A.pieces}`, set_ = S.mark, undo_ = S.undo;
const give = (name, blob) => { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
const frameOf = many => { const id = /(?:^|\/)(\d{14})[-.]/.exec(A.volume || ""); return id ? { coordinates: { volume_uuid: id[1], scale_factor: many } } : {}; };  // the scan, in the words of VC3D's object store
function identity(text) {  // a UUID made of a text, so that the same marks have the same one
  let h = [0x811c9dc5, 0x9e3779b9, 0x85ebca6b, 0xc2b2ae35]; for (let i = 0; i < text.length; i++) h = h.map((v, k) => Math.imul(v ^ (text.charCodeAt(i) + k * 131), 0x01000193 + 2 * k) >>> 0);
  const x = h.map(v => (v ^ v >>> 15) >>> 0).map(v => v.toString(16).padStart(8, "0")).join(""); return `${x.slice(0, 8)}-${x.slice(8, 12)}-8${x.slice(13, 16)}-a${x.slice(17, 20)}-${x.slice(20)}`;
}
function collected() {  // all marks as point collections of VC3D, in voxels of the full scan, as src/tl_live.py saves them
  const f = A.unit / A.um, out = {};
  kept.forEach((m, i) => { let first = 0; if (m) (m.parts || [m.points.length]).forEach((many, j) => { const from = first; first += many; out[Object.keys(out).length + 1] = { name: (m.name || `live${i + 1}`) + (m.parts ? `, ${j + 1}` : ""), metadata: { winding_is_absolute: false, source: "", ...(m.all_round ? { all_round: true } : {}), ...(m.traced ? { traced: true } : {}), ...(m.parts ? { part_of: m.name || `live${i + 1}` } : {}) }, color: [1, 0.8, 0.2], points: Object.fromEntries(m.points.slice(from, first).map((p, k) => [k + 1, { p: [p[2], p[1], p[0]].map(v => (v + 0.5) * f - 0.5), wind_a: m.numbers ? m.numbers[from + k] : null, creation_time: 0 }])) }; }); });
  let next = 1; for (const c of Object.values(out)) { c.points = Object.fromEntries(Object.values(c.points).map(p => [next++, p])); c.uuid = identity(JSON.stringify([c.name, Object.values(c.points).map(p => [p.p, p.wind_a])])); }  // the object store of VC3D asks for this: no point id twice, and an identity
  return { vc_pointcollections_json_version: "1", voxel_size_um: A.um, ...frameOf(1), collections: out };
}
const keep = () => { try { localStorage.setItem(KEEP, JSON.stringify(collected())); } catch { /* a browser that keeps nothing */ } };
S.mark = async m => { const r = await set_(m); if (r) keep(); return r; };
S.undo = async k => { const r = await undo_(k); if (r) keep(); return r; };
S.save = () => { give(`${A.scroll}_marks.json`, new Blob([JSON.stringify(collected())], { type: "application/json" })); return kept.filter(Boolean).length; };
if (A.send) S.send = async () => {  // a form on GitHub with the marks in it; too many for an address go through the clipboard. Answers how many, and whether to paste
  const c = collected(), n = kept.filter(Boolean).length; if (!n) return { n };
  for (const q of Object.values(c.collections)) { delete q.color; delete q.uuid; const { all_round, part_of, traced } = q.metadata; q.metadata = { ...(all_round ? { all_round } : {}), ...(part_of ? { part_of } : {}), ...(traced ? { traced } : {}) }; for (const p of Object.values(q.points)) { p.p = p.p.map(v => Math.round(10 * v) / 10); delete p.creation_time; } }
  const marks = "```json\n" + JSON.stringify(c) + "\n```", say = more => `${n === 1 ? "A mark" : n + " marks"} for ${A.scroll}, set in the browser. ${more}\n\n`, form = body => `${A.send}?title=${encodeURIComponent(`Marks for ${A.scroll} (${n})`)}&body=${encodeURIComponent(body)}`;
  const all = form(say("What was wrong there, if you like:") + marks), paste = all.length > 7000; if (paste) await navigator.clipboard.writeText(marks);
  window.open(paste ? form(say("What was wrong there, if you like:") + "(Click here and press Ctrl+V: the marks are in your clipboard.)\n") : all, "_blank", "noopener"); return { n, paste };
};
const LIFT = [0.8, 2.2], fibreName = c => (c.filename || (c.uuid || "fibre") + ".json").split("/").pop(), voxelsOf = c => A.unit / (c.voxel_size_um || A.um / ((c.coordinates || {}).scale_factor || 1));  // voxels of its file in one of the run
function fibreLine(c) {  // a fibre that was traced in VC3D: a point every half millimetre, moved from its layer onto the detected surface. As in src/tl_marks.py
  const line = c.line_points || [], f = voxelsOf(c), mm = A.unit / f / 1000, step = line.slice(1).map((v, i) => Math.hypot(v[0] - line[i][0], v[1] - line[i][1], v[2] - line[i][2]) * mm), all = step.reduce((s, v) => s + v, 0);
  const lift = LIFT[line.slice(1).reduce((s, v, i) => s + Math.abs(v[2] - line[i][2]), 0) * mm > 0.7 * all ? 1 : 0], points = []; let way = Infinity;
  line.forEach((v, k) => {
    if (k) way += step[k - 1]; if (way < 0.5) return; way = 0; const [z, y, x] = [2, 1, 0].map(i => (v[i] + 0.5) / f - 0.5), i = under(z, y, x, lift), o = coreAt(z), r = Math.max(1e-3, Math.hypot(y - o[1], x - o[0]));
    points.push(i < 0 ? [z, y - lift * (y - o[1]) / r, x - lift * (x - o[0]) / r] : [z - lift * Q.nz[i] / 127, y - lift * Q.ny[i] / 127, x - lift * Q.nx[i] / 127]);
  });
  return points;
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
function meeting({ ends, more }, lines) {  // such a link as a mark: each end is tied to where the mark of the fibre runs, not to the nearest sheet. null: one of the two is on no sheet there
  const points = [], nodes = [];
  for (const [name, p] of ends) {
    const { points: line, way } = lines.get(name), far = line.map(q => Math.hypot(...q.map((v, i) => v - p[i]))), j = far.indexOf(Math.min(...far));
    const near = [j - 2, j - 1, j, j + 1, j + 2].filter(i => i >= 0 && i < line.length && way[i] >= 0).sort((a, b) => far[a] - far[b])[0]; if (near === undefined) return null;
    points.push(line[near]); nodes.push(way[near]);
  }
  return { points, nodes, numbers: more ? [0, more] : null, name: ends.map(e => e[0]).join(" and "), all_round: false, parts: null };
}
S.open = async text => {  // point collections of VC3D, also those of turnlinks.py live, or traced fibres. Answers how many are set, and how many lie on no sheet
  const c = JSON.parse(text), f = A.unit / (c.voxel_size_um || A.um), out = { set: 0, not: 0 }, marks = [], traced = { vc3d_fiber: [c], vc3d_fiber_collection: c.point_collections || [] }[c.type] || [], lines = new Map();
  const set = async m => { const r = m && await S.mark(m); if (r && r.first !== undefined) out.first = r.first; r && !r.gone ? out.set++ : out.not++; if (r && r.way) lines.set(m.name, { points: m.points, way: r.way }); };
  for (const q of traced) { const points = fibreLine(q); if (points.length > 1) marks.push({ points, numbers: null, name: fibreName(q), all_round: false, parts: null, traced: true }); }
  for (const q of Object.values(c.collections || {})) {
    if ((q.name || "").startsWith("TurnLinks:")) continue;  // places to look at (turnlinks.py live --places), no marks
    const p = Object.entries(q.points || {}).sort((a, b) => a[0] - b[0]).map(e => e[1]); if (p.length < 2) continue;
    const w = p.map(v => v.wind_a), one = w.some(v => v === null || v === undefined) || new Set(w).size === 1;
    const whole = (q.metadata || {}).part_of, points = p.map(v => [2, 1, 0].map(i => (v.p[i] + 0.5) / f - 0.5)), last = marks.at(-1);
    if (whole && last && last.whole === whole) { last.points.push(...points); last.numbers = one || !last.numbers ? null : [...last.numbers, ...w]; last.parts.push(p.length); }  // the same count at several heights is one mark
    else marks.push({ whole, points, numbers: one ? null : w, name: whole || q.name || "", all_round: Boolean((q.metadata || {}).all_round) || /all round\s*$/i.test(q.name || ""), parts: whole ? [p.length] : null, traced: Boolean((q.metadata || {}).traced) });
  }
  for (const m of marks) await set(m);
  for (const q of fibreLinks(traced.filter(q => lines.has(fibreName(q))))) await set(meeting(q, lines));
  return out;
};
S.restore = async () => { await loaded; let old = null; try { old = localStorage.getItem(KEEP); } catch { /* nothing kept */ } return old ? S.open(old) : null; };
S.surface = async () => {
  if (!FLAT.place) return null; const t0 = performance.now(); await new Promise(r => setTimeout(r, 20)); const r = surfaceFiles(...FLAT.place);
  if (!r) return null; give(r.folder + ".zip", zip(r.files)); return { ...r, folder: r.folder + ".zip, in your downloads", seconds: (performance.now() - t0) / 1000 };
};
