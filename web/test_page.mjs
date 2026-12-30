// The programs of the page without a page: node web/test_page.mjs FOLDER Z Y X OUT   (FOLDER: made by web/export_live.py --whole)
// Sets a mark on the sheet at this place, takes it away, saves and loads it, makes the sheet into a surface, and writes what came
// out to OUT.json and OUT.zip.  Part of TurnLinks, MIT licence.
import fs from "fs";
import path from "path";
import v8 from "v8";
import vm from "vm";
import { fileURLToPath } from "url";

const [folder, z, y, x, out] = process.argv.slice(2), here = path.dirname(fileURLToPath(import.meta.url));
const whole = fs.readFileSync(folder + "/index.html", "utf8").match(/<script>\n([\s\S]*)<\/script>/)[1]; new vm.Script(whole);  // the parts and the page are one script: this fails if a name is declared twice ...
const named_ = [...whole.matchAll(/^(?:async )?function\*? (\w+)/gm)].map(m => m[1]), twice_ = named_.filter((n, i) => named_.indexOf(n) !== i); if (twice_.length) throw new Error(`in the page twice: ${twice_}`);  // ... but not for functions, where the last one would silently count
globalThis.A = JSON.parse(fs.readFileSync(folder + "/index.html", "utf8").match(/const A = (\{.*?\}), \$ = id/s)[1]);
const element = () => ({ append() {}, remove() {}, click() {}, textContent: "", innerHTML: "" }), store = {}, saved = {};
globalThis.document = { createElement: element, body: element() };
globalThis.localStorage = { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; } };
globalThis.window = { open: address => { globalThis.opened = address; } }; Object.defineProperty(globalThis, "navigator", { value: { clipboard: { writeText: async text => { globalThis.clipboardText = text; } } }, configurable: true });
globalThis.location = { href: "https://example.org/page/?marks=x", protocol: "https:" }; globalThis.loading = () => {}; globalThis.painted = async () => {}; globalThis.wait = ms => new Promise(r => setTimeout(r, ms));  // what the page itself brings along
A.send = "https://example.org/issues/new"; globalThis.$ = element; globalThis.N = String; globalThis.S = {};
globalThis.fetch = async name => new Response(fs.readFileSync(`${folder}/${name}`), { headers: { "Content-Type": name.endsWith("wasm") ? "application/wasm" : "application/octet-stream" } });
v8.setFlagsFromString("--expose-gc"); globalThis.collect = vm.runInNewContext("gc");  // throws away at once what nobody holds any more
const test = async place => {
  await loaded; const tables = new Set(), look = v => { if (ArrayBuffer.isView(v)) tables.add(v.buffer); else if (Array.isArray(v)) v.forEach(look); }; Object.values(Q).forEach(look);
  let spare = 9; for (let k = 0; k < 100 && spare > 0.4; k++) {  // what stays besides the tables of the page, as a part of graph.bin as it was unpacked: that must be gone, on a busy machine a little later
    collect(); await wait(20); collect(); spare = (process.memoryUsage().arrayBuffers - [...tables].reduce((s, b) => s + b.byteLength, 0)) / (2 * A.pieces + 10 * A.relations);
  }
  await smallPictures();
  // a file whose first connection stops moving, whose second one breaks off, and whose third one begins anew because the server cannot go on in the middle; and one that is not there
  const real = fetch, packed = new Uint8Array(await (await real("pieces.bin")).arrayBuffer()), from = [], n_ = A.bytes["pieces.bin"], part = (a, b, end) => new ReadableStream({ start(c) { c.enqueue(packed.slice(a, b)); if (end) c.close(); } });
  globalThis.fetch = async (name, how) => {
    if (name === "gone.bin") return new Response("", { status: 404 }); const at = Number((how.headers.Range || "bytes=0-").slice(6, -1)), k = from.push(at), body = k === 1 ? part(0, 1000, false) : k === 2 ? part(at, at + 1000, true) : part(0, n_, true);
    return { ok: true, status: k === 2 ? 206 : 200, body: k > 1 ? body : { getReader() { const r = body.getReader(), off = new Promise((_, no) => how.signal.addEventListener("abort", () => no(new Error("given up")))); return { read: () => Promise.race([r.read(), off]) }; } } };
  };
  const line_ = { bytes: (await unpack("pieces.bin", 40)).byteLength, from, gone: await unpack("gone.bin", 40).then(() => "came", e => e.message) }; globalThis.fetch = real; line_.right = line_.bytes === (await gunzip(new Blob([packed]))).byteLength;
  const seed = under(...place), before = [...numberOf()], row = around(seed, 30).slice(0, 8), points = row.map(i => [Q.z[i], Q.y[i], Q.x[i]]);
  const good = { points, numbers: null, name: "one sheet" }, mark = await S.mark(good); mark.line = line_; await S.undo();
  const beside = [6, 7, 8, 9, 10, 11, 12].map(d => [Q.z[seed] + d * Q.nz[seed] / 127, Q.y[seed] + d * Q.ny[seed] / 127, Q.x[seed] + d * Q.nx[seed] / 127]).find(p => under(...p) >= 0 && !row.includes(under(...p)));
  const wrong = await S.mark({ points: [[Q.z[seed], Q.y[seed], Q.x[seed]], beside], numbers: [1, 3], name: "a sheet too many" }), now = [...numberOf()], places = await S.tears(), new_ = [...Q.a.keys()].filter(q => Q.link[q] && apart(now, q) && !apart(before, q));
  wrong.places = places.length; wrong.torn_links = new_.length; wrong.near = places.every(p => new_.some(q => Math.max(Math.abs(Q.z[Q.a[q]] - p[0]), Math.abs(Q.y[Q.a[q]] - p[1]), Math.abs(Q.x[Q.a[q]] - p[2])) < 60));
  const undone = await S.undo(), same = numberOf().every((v, i) => v === before[i]);
  // a count that holds all the way round: a sheet further out on the same ray, with one winding more between the two than the numbers say
  const number = i => numberOf()[i], ray = layerOf[Q.layer[seed]].filter(i => Math.abs(near1(turnOf(i) - turnOf(seed))) < 0.04 && number(i) > number(seed) + 2).sort((a, b) => number(a) - number(b))[0];
  const count = { points: [seed, ray].map(i => [Q.z[i], Q.y[i], Q.x[i]]), numbers: [0, number(ray) - number(seed) + 1], name: "a winding too many" };
  const here = await S.mark(count); await S.undo(); const round = await S.mark({ ...count, all_round: true }); round.proven = X_.optimal(); round.shown = [...numberOf()].filter((v, i) => v - round.first !== before[i] - A.first).length; round.said = Object.values(collected().collections)[0].metadata.all_round; await S.undo();
  const some = layerOf.map((_, l) => [seed, ray].map(i => layerOf[l].filter(k => number(k) === number(i) && Math.abs(near1(turnOf(k) - turnOf(i))) < 0.04)[0])), high = some.map(at => at.every(k => k !== undefined)), said = l => some[l].map((k, j) => [k, count.numbers[j]]);  // said of the lowest and of the highest layer, it is asked between them as well
  round.between = { from: high.indexOf(true), to: high.lastIndexOf(true), numbers: [seed, ray].map(number) }; round.between.asked = heightsBetween([said(round.between.to), said(round.between.from)]).map(at => at.map(([k, w], j) => [Q.layer[k], number(k), w === count.numbers[j], Math.abs(near1(turnOf(k) - turnOf(seed))) < 0.1]));
  const up = [seed, ray].map(i => layerOf[Q.layer[i] + 1].filter(k => number(k) === number(i) && Math.abs(near1(turnOf(k) - turnOf(i))) < 0.04)[0]);  // the same at two heights, in one mark
  const two = await S.mark({ points: [...count.points, ...up.map(i => [Q.z[i], Q.y[i], Q.x[i]])], numbers: [...count.numbers, ...count.numbers], parts: [2, 2], all_round: true, name: "at two heights" }); round.heights = Object.values(collected().collections).map(c => [c.name, Object.keys(c.points).length]); round.two = [two.changed, two.along, two.broken]; const numbers = [...numberOf()], text = JSON.stringify(collected()); await S.undo(); round.opened = await S.open(text); round.once_more = numberOf().every((v, i) => v === numbers[i]) && kept.filter(Boolean).length === 1; await S.undo(); round.back = numberOf().every((v, i) => v === before[i]);
  await S.mark(good); const file = JSON.stringify(collected()), short = await S.send(), address = globalThis.opened; await S.mark({ points: Array.from({ length: 300 }, (_, i) => points[i % points.length]), numbers: null, name: "many" }); const long = await S.send(), pasted = globalThis.clipboardText; await S.undo(); await S.undo(); const again = await S.open(file); await S.undo();
  const line = points.flatMap((p, i) => i ? [.25, .5, .75, 1].map(s => p.map((v, k) => points[i - 1][k] + s * (v - points[i - 1][k]))) : [p]), scan = A.unit / A.um;  // the same row as a fibre that was traced in VC3D
  const fibre = await S.open(JSON.stringify({ type: "vc3d_fiber", filename: "one.json", line_points: line.map(p => [2, 1, 0].map(k => (p[k] + .5) * scan - .5)) })); fibre.kept = Object.values(collected().collections).map(c => [c.name, Object.keys(c.points).length]); await S.undo(); fibre.back = numberOf().every((v, i) => v === before[i]);
  const slip = { points: points.flatMap((p, i) => i === points.length >> 1 ? [beside, p] : [p]), numbers: null, name: "one point on another sheet" }, plain = await S.mark(slip); await S.undo(); const traced = await S.mark({ ...slip, traced: true }); fibre.slip = [plain.changed, traced.changed, traced.lost, collected().collections[1].metadata.traced]; await S.undo();
  // all fibres of a project in one file: two parts of this row and a row on the next sheet further out, and links between them, one of which nobody has looked at
  const reach = Array.from({ length: 19 }, (_, i) => 5 + i / 2).filter(d => { const i = under(Q.z[seed] + d * Q.nz[seed] / 127, Q.y[seed] + d * Q.ny[seed] / 127, Q.x[seed] + d * Q.nx[seed] / 127); return i >= 0 && !row.includes(i) && numberOf()[i] === numberOf()[seed] + 1; }), d = reach[reach.length >> 1], outer = points.map((p, k) => [Q.nz, Q.ny, Q.nx].map((n, i) => p[i] + d * n[row[k]] / 127));
  const dense = some => some.flatMap((p, i) => i ? [.25, .5, .75, 1].map(s => p.map((v, k) => some[i - 1][k] + s * (v - some[i - 1][k]))) : [p]), scanned = p => [2, 1, 0].map(k => (p[k] + .5) * scan - .5), middle = points.length >> 1, all = {};
  for (const [uuid, some, hv] of [["a", points.slice(0, middle + 1), "V"], ["b", points.slice(middle), "V"], ["c", outer, "H"]]) all[uuid] = { type: "vc3d_fiber", uuid, line_points: dense(some).map(scanned), hv_classification: { automatic_tag: hv }, branches: [], adjacent_branches: [] };
  const link = (kind, a, p, b, q, more) => { for (const [k, u, m, v] of [[a, p, b, q], [b, q, a, p]]) all[k][kind].push({ branch_file: m + ".json", control_point_position: scanned(u), branch_control_point_position: scanned(v), pending: true, ...more }); };
  link("branches", "a", points[middle], "b", points[middle]); link("adjacent_branches", "c", outer[1], "a", points[1]); link("branches", "a", points[2], "c", outer[2], { auto: true });
  const linked = await S.open(JSON.stringify({ type: "vc3d_fiber_collection", version: 1, point_collections: Object.values(all) })); linked.kept = kept.filter(Boolean).map(m => [m.name, m.numbers, Boolean(m.traced)]); linked.same = numberOf().every((v, i) => v === before[i]); while (await S.undo()); fibre.linked = linked;
  // the same file, saved again and again while the page follows it: without the third fibre, half written, with it again; and a file with marks
  const file_ = some => JSON.stringify({ type: "vc3d_fiber_collection", version: 1, point_collections: some }), disk = { text: file_(Object.values(all)), stamp: 1 }, handle = { kind: "file", name: "fibres.json", getFile: async () => ({ lastModified: disk.stamp, text: async () => disk.text }) };
  const saves = async text => { disk.text = text; disk.stamp++; const q = await S.saved(); return q && { place: Boolean(q.at), ...await S.takes(q), kept: kept.filter(Boolean).length }; };
  await S.open(disk.text); S.follow(handle, disk.text, disk.stamp); fibre.follow = [await S.saved(), await saves(file_([all.a, all.b])), await saves(file_([all.a]).slice(0, 99)), await saves(file_(Object.values(all))), await S.saved()]; while (await S.undo());
  await S.mark(good); const alone_ = JSON.stringify(collected()); await S.mark({ points: [[Q.z[seed], Q.y[seed], Q.x[seed]], beside], numbers: [1, 3], name: "a sheet too many" }); const both_ = JSON.stringify(collected()); await S.undo();
  S.follow(handle, alone_, disk.stamp); fibre.follow.push(await saves(both_), await saves(alone_), numberOf().every((v, i) => v === before[i])); while (await S.undo());
  // the same file at an address (?marks=): it is asked for again and again, and only its text says whether it is another one. Its marks are not kept in the browser; one that is there already does not come in twice
  const at = { text: alone_, status: 200 }, files_ = globalThis.fetch, own = () => Object.keys(JSON.parse(localStorage.getItem(KEEP)).collections).length; globalThis.fetch = async (name, how) => /^http/.test(name) ? (at.asked = [name, how.cache], at.status ? new Response(at.text, { status: at.status }) : Promise.reject(new TypeError("Failed to fetch"))) : files_(name);
  const source = S.address("http://127.0.0.1:8765/my%20marks.json"), begun = await source.getFile(), asks = async text => { at.text = text; const q = await S.saved(); return q && { ...await S.takes(q), kept: kept.filter(Boolean).length, own: own() }; }, fails = async () => { try { await S.saved(); return null; } catch (e) { return [e.away, e.message]; } };
  const twice = [await S.open(await begun.text()), await S.open(await begun.text()), S.has(kept.findLast(Boolean))]; S.follow(source, await begun.text(), begun.lastModified);
  fibre.address = { name: source.name, asked: at.asked, twice, own: own(), same: await S.saved(), more: await asks(both_), half: await asks(both_.slice(0, 50)), less: await asks(alone_) }; at.status = 404; fibre.address.lost = await fails(); at.status = 0; fibre.address.silent = await fails(); at.status = 200; fibre.address.again = await S.saved();
  fibre.address.refused = ["http://example.org/x.json", "file:///x.json"].map(u => { try { S.address(u); return false; } catch { return true; } }); fibre.address.git = S.address("https://github.com/o/r/blob/main/f/x.json").host; globalThis.fetch = files_; while (await S.undo());
  // the page as the solver for VC3D, asked as src/tl_vc3d.py asks. Nobody sees it: a timer that somebody waits for would never come
  const timer = globalThis.setTimeout, volume = A.volume, had = own(), set = c => ({ ...c, control_points: [1, c.line_points.length >> 1, c.line_points.length - 2].map(i => ({ position: c.line_points[i] })) }), solved = { timers: 0, fibres: [] }; globalThis.setTimeout = () => { solved.timers++; }; document.hidden = true; A.volume = "x/20250101000000-2.4um.zarr";
  const hands = async (fibres, there) => { const r = await S.vc3d.fibres({ fibres, there }); solved.fibres.push([r.came, r.went, r.changed, r.last && r.last.name, kept.filter(Boolean).length]); return r; }, first_ = await hands([all.b, set(all.a)], ["a", "b"]), at_ = first_.last.at, wanted = { point: at_, wide: 3, high: 1.2 };
  await hands([], ["a", "b"]); await hands([{ ...all.b, line_points: all.b.line_points.slice(0, -1) }], ["a", "b"]); await hands([{ ...all.c, coordinates: { volume_uuid: "19990101000000" } }], ["a", "b", "c"]); solved.sheet = await S.vc3d.sheet({ ...wanted, cuts: first_.last.cuts }); solved.cuts = first_.last.cuts; solved.at = at_;
  solved.same = (await S.vc3d.sheet(wanted)).files["meta.json"] === solved.sheet.files["meta.json"]; solved.none = await S.vc3d.sheet({ point: [at_[0], -999, -999] }); solved.about = await S.vc3d.about(); solved.doubts = (await S.vc3d.doubts()).every(q => q.length === 4); solved.own = own() - had; await hands([], []); solved.back = numberOf().every((v, i) => v === before[i]);
  globalThis.setTimeout = timer; document.hidden = false; A.volume = volume; fibre.solver = solved;
  // what is said of the points that somebody has set on a fibre: one that stays on its sheet, one that ends two sheets further out, and one that goes on along the next sheet. Points beside or above what is shown are not spoken of
  const out_ = (k, many) => { const p = points[k], some = Array.from({ length: 160 }, (_, i) => [Q.nz, Q.ny, Q.nx].map((n, e) => p[e] + (3 + i / 5) * n[row[k]] / 127)).filter(q => { const i = under(...q); return i >= 0 && numberOf()[i] === numberOf()[row[k]] + many; }); return some[some.length >> 1]; };
  solved.leaves = []; for (const [uuid, line, at] of [["stays", points, [0, 3, 7]], ["ends", [...points.slice(0, 6), out_(6, 2)], [0, 3, 6]], ["goes on", [...points.slice(0, 3), ...[3, 4, 5, 6, 7].map(k => out_(k, 1))], [0, 2, 7]]]) {
    const c = { type: "vc3d_fiber", uuid, line_points: dense(line).map(scanned), control_points: at.map(i => ({ position: scanned(line[i]) })), hv_classification: { automatic_tag: "H" }, branches: [], adjacent_branches: [] }, r = await S.vc3d.fibres({ fibres: [c], there: [uuid] }), place = r.last.at, q = { point: place, wide: 3, high: 1.2, fibre: r.last.name, points: r.last.points };
    const s = await S.vc3d.sheet(q), m = kept.findLast(Boolean), i = under(...place), r_ = surfaceFiles(i, place[0], "", 3, 1.2, follow(m.points).filter(v => v >= 0)), away = leaves(r_, r.last.points.flatMap(p => [[p[0] + 500, ...p.slice(1)], [...p.slice(0, 3), p[3] + 1, ...p.slice(4)]]), m.points, place, i).length;
    solved.leaves.push({ c, q, line: m.points, said: s.leaves, away, moved: [...numberOf()].flatMap((v, k) => v === before[k] ? [] : [[Q.z[k], Q.y[k], Q.x[k], v - before[k]]]) }); await S.vc3d.fibres({ fibres: [], there: [] });
  }
  // a long session: again and again a fibre comes in, its sheet is asked for, it is changed, and it goes. How many bytes stay in the solver and in the scripts?
  const holds = () => { collect(); collect(); const m = process.memoryUsage(); return [X_.memory.buffer.byteLength, m.heapUsed + m.arrayBuffers]; }, session = async many => {
    for (let k = 0; k < many; k++) { const c = [all.a, all.b, all.c][k % 3], r = await S.vc3d.fibres({ fibres: [set(c)], there: [c.uuid] }); if (r.last) await S.vc3d.sheet({ ...wanted, cuts: r.last.cuts, fibre: r.last.name }); await S.vc3d.fibres({ fibres: [{ ...c, line_points: c.line_points.slice(0, -1 - k % 2) }], there: [c.uuid] }); await S.vc3d.fibres({ fibres: [], there: [] }); } return holds();
  };
  const early = await session(24), late = await session(48); solved.grown = late.map((v, i) => v - early[i]); solved.stays = [TRACED.size, FROM.had.size, kept.filter(Boolean).length]; solved.spare = spare;
  const surface = makeSurface(seed, place[0], 3, 1.2), files = surfaceFiles(seed, place[0]);
  // the next sheet outward gets the number of this one, too, around this place: the surface goes through the one that somebody has clicked, and through the points of a fibre there
  const k_ = numberOf(), aj = turnOf(seed), far_ = i => Math.hypot(Q.z[i] - Q.z[seed], Q.y[i] - Q.y[seed], Q.x[i] - Q.x[seed]), at3 = i => [Q.z[i], Q.y[i], Q.x[i]], on = [...k_.keys()].filter(i => far_(i) < 70 && k_[i] - steps(aj + near1(turnOf(i) - aj)) === k_[seed] - steps(aj) + 1), next = on.reduce((a, b) => far_(b) < far_(a) ? b : a);
  on.forEach(i => { k_[i]--; }); const row_ = on.filter(i => Q.layer[i] === Q.layer[next]), laid = (i, through) => { const f = makeSurface(i, Q.z[i], 3, 1.2, through); return { at: at3(i), through: through.map(at3), rows: f.rows, columns: f.columns, height: f.height, y: [...f.y], x: [...f.x], support: [...f.support] }; }, doubled = { on: on.map(at3), laid: [laid(seed, []), laid(next, []), laid(next, row_)] }; on.forEach(i => { k_[i]++; });
  return { first: A.first, here, round, fibre, doubled, sent: { short, address, long, pasted }, proven: X_.optimal(), mark, wrong, undone, same, again, kept: Object.keys(JSON.parse(file).collections).length, seed: [Q.z[seed], Q.y[seed], Q.x[seed]],
    surface: { ...surface, y: [...surface.y], x: [...surface.x], support: [...surface.support] }, zip: Buffer.from(await zip(files.files).arrayBuffer()).toString("base64"), folder: files.folder };
};
const source = ["in_page.js", "surface.js", "for_work.js", "for_vc3d.js"].map(f => fs.readFileSync(`${here}/${f}`, "utf8")).join("\n");
const answer = await new Function("place", `${source};\nreturn (${test})(place);`)([z, y, x].map(Number));
fs.writeFileSync(out + ".zip", Buffer.from(answer.zip, "base64"));
delete answer.zip;
fs.writeFileSync(out + ".json", JSON.stringify(answer));
