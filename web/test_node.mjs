// The solver of the page without a page: node web/test_node.mjs FOLDER   (made by web/export_live.py). Part of TurnLinks, MIT licence.
// Loads the solved problem, sets random marks, takes them away again, and asks after every step whether the minimum is still proven.
import fs from "fs";
import zlib from "zlib";

const folder = process.argv[2], page = fs.readFileSync(folder + "/index.html", "utf8");
const about = JSON.parse(page.match(/const A = (\{.*?\}), \$ = id/s)[1]), n = about.pieces, m = about.relations;
const nothing = new Proxy({}, { get: () => () => 0 });
const { instance } = await WebAssembly.instantiate(fs.readFileSync(folder + "/live.wasm"), { wasi_snapshot_preview1: nothing });
const x = instance.exports;
if (x._initialize) x._initialize();

// columns: the first bytes of all numbers, then the second ones
const bytes = zlib.gunzipSync(fs.readFileSync(folder + "/graph.bin"));
let at = 0;
const column = (count, size, read) => {
  const start = at, one = Buffer.alloc(size);
  at += count * size;
  return i => { for (let k = 0; k < size; k++) one[k] = bytes[start + k * count + i]; return one[read](0, size); };
};
const label = about.wide ? column(n, 2, "readInt16LE") : column(n, 1, "readInt8"), many = column(n, 1, "readUInt8"), far = column(m, 3, "readIntLE"), lo = column(m, 2, "readUInt16LE");
const hi = column(m, 2, "readUInt16LE"), force = column(m, 2, "readInt16LE"), rest = column(m, 1, "readInt8");
const L = x.room(4 * n), a = x.room(4 * m), b = x.room(4 * m), f = x.room(4 * m), l = x.room(2 * m), h = x.room(2 * m), r = x.room(2 * m);
let M = new DataView(x.memory.buffer);
for (let i = 0, k = 0; i < n; i++) {
  M.setInt32(L + 4 * i, label(i), true);
  for (let c = 0; c < many(i); c++, k++) {
    M.setInt32(a + 4 * k, i, true); M.setInt32(b + 4 * k, i + far(k), true); M.setInt32(f + 4 * k, force(k), true);
    M.setUint16(l + 2 * k, lo(k), true); M.setUint16(h + 2 * k, hi(k), true); M.setInt16(r + 2 * k, rest(k), true);
  }
}
let ok = x.begin(n, m, L, a, b, f, l, h, r);
console.log(`${n} pieces, ${m} relations, minimum ${ok ? "proven" : "NOT PROVEN"}`);
let seed = 1;
let turns = 0, kept = 0;
const random = k => (seed = (seed * 1103515245 + 12345) % 2147483648) % k, times = [];
const number = i => new Int32Array(x.memory.buffer, x.labels(), n)[i];
for (let q = 0; q < 20; q++) {
  const i = random(n - 3001), j = i + 1 + random(3000), d = number(j) - number(i) + (random(2) ? 1 : -1), t = performance.now();
  const place = x.attach(i, j, d, Math.min(65535, 100 * about.sc));
  let changed = x.settle(q % 3 ? 0 : 20000);  // every third mark in short turns, as the page does it
  while (changed < 0) { changed = x.settle(20000); turns++; }
  times.push(performance.now() - t);
  ok = ok && x.optimal(), kept += x.kept(place);  // a mark weighs as much as 100 links: more than that may be against it
  if (q % 4 === 1) { x.detach(place); x.settle(); ok = ok && x.optimal(); x.forget(); }
  if (q % 4 === 3 && changed) { const before = x.last(), many = x.back(); ok = ok && before > 0 && many === changed && x.last() !== before && x.optimal(); }  // without a search
  if (q < 5) console.log(`  mark ${q + 1}: ${changed} pieces have another number, ${times[q].toFixed(1)} ms`);
}
const last = x.attach(0, n - 1, number(n - 1) - number(0) + 5, 65535);  // a heavy one that is given up in the middle
const before = Int32Array.from({ length: n }, (_, i) => number(i)), change = x.last();
if (x.settle(1000) < 0) { ok = ok && change > 0; x.back(); ok = ok && x.last() !== change && x.optimal() && before.every((v, i) => v === number(i)); } else ok = ok && x.kept(last) && x.optimal();  // or it was done at once
ok = ok && kept > 15;
console.log(ok ? `ok, at most ${Math.max(...times).toFixed(0)} ms, ${turns} pauses, ${kept} of 20 marks kept` : `FAILED, ${kept} of 20 marks kept`);
process.exit(ok ? 0 : 1);
