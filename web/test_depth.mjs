// At which depth in its sheet a traced fibre runs must not matter: node web/test_depth.mjs FOLDER OUT.json FIBRE.json ...   (FOLDER: made by web/export_live.py --whole)
// Opens one fibre after the other and takes it out again. Writes which pieces it has moved; whether its file, saved once more, changes nothing; and how far from its line the points
// lie that somebody has set on it.  Part of TurnLinks, MIT licence.
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const [folder, out, ...files] = process.argv.slice(2), here = path.dirname(fileURLToPath(import.meta.url)), element = () => ({ append() {}, remove() {}, click() {} }), store = {};
globalThis.A = JSON.parse(fs.readFileSync(folder + "/index.html", "utf8").match(/const A = (\{.*?\}), \$ = id/s)[1]);
globalThis.document = { createElement: element, body: element() }; globalThis.localStorage = { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; } }; globalThis.window = {}; globalThis.location = { href: "https://example.org/", protocol: "https:" };
globalThis.loading = () => {}; globalThis.painted = async () => {}; globalThis.wait = ms => new Promise(r => setTimeout(r, ms)); globalThis.$ = element; globalThis.N = String; globalThis.S = {};  // what the page itself brings along
globalThis.fetch = async name => new Response(fs.readFileSync(`${folder}/${name}`), { headers: { "Content-Type": name.endsWith("wasm") ? "application/wasm" : "application/octet-stream" } });
const test = async texts => {
  await loaded; const before = Int32Array.from(numberOf()), first = A.first, seen = [];
  for (const text of texts) {
    const r = await S.open(text), now = numberOf(), c = S.inside(text).traced[0], line = c ? fibreLine(c) : [], shift = (r.first ?? first) - first, one = { set: r.set, moved: [...before.keys()].filter(i => now[i] - shift !== before[i]), points: line.length };
    // the page follows its file, and that is saved once more as it was: the mark has moved numbers since, but it is still the same fibre
    const disk = { stamp: 1 }, handle = { kind: "file", name: "one.json", getFile: async () => ({ lastModified: disk.stamp, text: async () => text }) }; S.follow(handle, text, 1); disk.stamp = 2; one.again = await S.saved(); one.known = c ? S.has(S.inside(text).marks[0]) : null;
    if (c && c.control_points) one.beside = Math.max(...pointsOf(c, line[0]).map(p => Math.min(...line.slice(1).map((b, i) => {  // voxels from the nearest part of the line
      const a = line[i], way = b.map((v, k) => v - a[k]), t = Math.min(1, Math.max(0, way.reduce((s, v, k) => s + v * (p[k] - a[k]), 0) / way.reduce((s, v) => s + v * v, 0))); return Math.hypot(...way.map((v, k) => a[k] + t * v - p[k]));
    }))));
    FILE = null; while (await S.undo()); one.back = numberOf().every((v, i) => v === before[i]); seen.push(one);
  }
  return seen;
};
const source = ["in_page.js", "surface.js", "for_work.js", "for_vc3d.js"].map(f => fs.readFileSync(`${here}/${f}`, "utf8")).join("\n");
fs.writeFileSync(out, JSON.stringify(await new Function("texts", `${source};\nreturn (${test})(texts);`)(files.map(f => fs.readFileSync(f, "utf8")))));
