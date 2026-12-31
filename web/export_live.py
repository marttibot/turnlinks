#!/usr/bin/env python3
"""A live session as a page that needs no server and no installation: the solver runs in the browser.  Part of TurnLinks, MIT licence.

usage: SC=32 python3 web/export_live.py RUN OUT [--tiles 2,0,-1] [--fine PLANE ...] [--example MARKS.json:NAME[@POINT] ...]
           [--take NAME@Z,Y,X ...] [--um 9.6] [--flat 4] [--about TEXT]
       SC=32 python3 web/export_live.py RUN OUT --whole [--tiles 2,0] [--start Z,Y,X[@NAME]] [--about TEXT] [--credit TEXT] [--one NAME=N]
       SC=32 python3 web/export_live.py RUN OUT --whole --tiles none [--about TEXT] [--credit TEXT]

RUN is a run (up to a few million pieces of sheet) whose label stage was done with SC=32: whole weights of 1/32, which makes
the files small. OUT gets index.html, live.wasm, graph.bin, pieces.bin and pictures of the scan, one plane for every 24. Put
the folder on any web server. live.wasm is made from live_wasm.cpp, see web/README.md. If other unrollings have been looked
up in RUN (tl_witness.py --look), the page can lay a sheet flat as each of them has it, too.
Without --whole the page is a demonstration: examples to watch, and only the sheets around them can be laid flat. With it the
page is for work: every sheet can be laid flat and saved as a surface for VC3D, and marks are saved as a file and taken in.
With --tiles none it has no picture of the scan. It solves for VC3D, which shows the scan (src/tl_vc3d.py --page), and is six files.
"""

import argparse
import gzip
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE) + "/src"]
import tl_live
import tl_strip
import vesdata
from tl_marks import collections, heaviest_link

TILE = 2048  # pixels of a picture
TALL, ACROSS = 4, 64  # layers of windows in a block of small pictures; so many of them side by side
RELATION = np.dtype([("a", "<i4"), ("b", "<i4"), ("force", "<i4"), ("lo", "<u2"), ("hi", "<u2"), ("r", "<i2")])


def column(v, kind, size=None):
    """The first bytes of all numbers, then the second ones: this packs better. size: only so many bytes of each"""
    w = np.ascontiguousarray(np.asarray(v).astype(kind))
    limit = 2 ** (8 * (size or w.dtype.itemsize) - 1)
    assert (w == v).all() and (not size or np.abs(w).max() < limit)
    return w.view(np.uint8).reshape(len(w), w.dtype.itemsize)[:, :size].T.tobytes()


def pack(name, parts):
    with gzip.GzipFile(name, "wb", 9, mtime=0) as f:
        for p in parts:
            f.write(p)
    return os.path.getsize(name)


def small_pictures(live, examples, many, out):
    """The pictures of all pieces on the sheets around the examples (tl_strip.py), side by side in a few JPEG files"""
    strips, number = tl_strip.Strips(live), np.asarray(live.number)
    middle = (live.about["z0"] + live.about["z1"]) / 2
    table, chosen, turns = strips.gather(middle), [], []
    for e in examples:
        found = next(f for f in (live.under(np.array(p, float)) for p in sorted(e["points"], key=lambda p: abs(p[2] - np.median([q[2] for q in e["points"]])))) if f)
        node = live.ids(found[0])[found[1]]
        at = np.flatnonzero(table["node"] == node)[0]
        p = table["place"][at]
        radius = np.hypot(*(p[1:] - [np.interp(p[0], live.core[:, 0], live.core[:, k]) for k in (2, 1)]))
        share = min(1.5, 1.25 * strips.wide * 1000 / live.unit / (2 * np.pi * radius))
        turns.append(number[node])
        for by in range(len(live.names)):  # the sheet as other unrollings have it, and those beside it
            q = strips.sheet(table, at, middle, by)
            if q:
                chosen.append(np.flatnonzero(q["here"] & (np.abs(q["off"] - np.round(q["off"])) < q["wide"]) & (np.abs(q["off"]) < 1 + min(q["wide"], 0.5))))
        off = number[table["node"]] + table["past"] - number[node] - table["past"][at]
        chosen.append(np.flatnonzero((np.abs(off - np.round(off)) < share) & (np.abs(off) < many + min(share, 0.5))) if share < 0.5 else np.flatnonzero(np.abs(off) < many + share))
    which = np.unique(np.concatenate(chosen))
    strips.look(table, which)
    pictures, (h, w) = table["pictures"][table["picture"][which]], table["pictures"].shape[2:]
    across, down = TILE // w, TILE // h
    for k in range(-(-len(which) // (across * down))):
        some = pictures[k * across * down : (k + 1) * across * down]
        for m, name in enumerate(("papyrus", "writing")):
            sheet = np.zeros((down * h, across * w), np.uint8)
            for i, p in enumerate(some[:, m] if m < some.shape[1] else []):
                r, c = i // across * h, i % across * w
                sheet[r : r + h, c : c + w] = p
            cv2.imwrite(f"{out}/ct/{name}_{k}.jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 72])
    size = pack(out + "/small.bin", [column(table["node"][which], "<i4")])
    first = int(np.percentile(number, 0.1)) - 1  # windings are counted from 1 on the page
    about = dict(pieces=len(which), across=across, height=down * h, sheets=k + 1)
    about.update({"from": int(min(turns)) - many - first, "to": int(max(turns)) + many - first})
    return about, size, strips


def cross_sections(scan, planes, fine, levels):
    """All planes in all levels: plane of the run, level, picture. Every chunk of the scan is read once for a level"""
    for l in levels:
        volume, wanted = scan.array(scan.level + l), {}
        for z in planes if l >= 0 else fine:
            plane = min(max(round((z + 0.5) / 2.0**l - 0.5), 0), volume.shape[0] - 1)
            wanted.setdefault(plane // volume.chunks[0], []).append((z, plane % volume.chunks[0]))
        grid = [(j, k) for j, k in np.ndindex(*(-(-n // c) for n, c in zip(volume.shape[1:], volume.chunks[1:])))]
        for i, some in wanted.items():
            whole = np.zeros((len(some), *volume.shape[1:]), np.uint8)
            with ThreadPoolExecutor(8) as pool:
                for at in range(0, len(grid), 32):
                    for (j, k), chunk in zip(grid[at : at + 32], pool.map(volume.chunk, [(i, *g) for g in grid[at : at + 32]])):
                        if chunk is not None:
                            box = [slice(g * c, g * c + c) for g, c in zip((j, k), volume.chunks[1:])]
                            to = whole[:, box[0], box[1]]
                            to[:] = chunk[[p for _, p in some], : to.shape[1], : to.shape[2]]
            for (z, _), picture in zip(some, whole):
                yield z, l, picture


def close_ups(scan, planes, places, out, wide=2.6, high=1.6, finer=3):
    """The scan in its own resolution, in pictures of so many mm around places that somebody will look at closely (z y x)"""
    finer = min(finer, scan.level)
    volume, step, found = scan.array(scan.level - finer), 0.5**finer, []
    um = scan.um * step
    size = [min(int(1000 * v / um), n) for v, n in zip((high, wide), volume.shape[1:])]
    for p in places:
        z = min(planes, key=lambda q: abs(q - p[0]))
        if any(f["z"] == z and abs((f["y"] + size[0] / 2) * step - p[1]) < 0.2 * size[0] * step and abs((f["x"] + size[1] / 2) * step - p[2]) < 0.2 * size[1] * step for f in found):
            continue  # another one shows it
        y, x = (int(np.clip((v + 0.5) / step - s / 2, 0, n - s)) for v, s, n in zip(p[1:], size, volume.shape[1:]))
        plane = int(np.clip(round((z + 0.5) / step - 0.5), 0, volume.shape[0] - 1))
        picture = np.asarray(volume[plane : plane + 1, y : y + size[0], x : x + size[1]])[0]
        found.append(dict(name=f"close_{len(found)}", z=z, x=x, y=y, wide=size[1], high=size[0], step=step))
        cv2.imwrite(f"{out}/ct/{found[-1]['name']}.jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 72])
    return found


def all_pictures(live, label, layer, out, bare=False):
    """The pictures of all pieces, those of one winding and TALL layers in one JPEG file, in the order of their numbers in the files
    of the solver. The page fetches the few that a strip needs. small.bin says which pieces have one, a bit for each: surfaces are
    made from these, so a page without pictures (bare) has this file, too"""
    strips, first, low = tl_strip.Strips(live), layer.min(), int(label.min())
    windings, there, held, count, total = int(label.max()) - low + 1, np.zeros(len(label), bool), {}, 0, 0
    for c in [*live.chunks, None]:
        if c:
            table = dict(strips.part(c), pictures=None)
            there[table["node"]] = True
            if bare:
                strips.parts.clear()
                continue
            table["picture"] = np.full(len(table["node"]), -1, np.int32)
            strips.look(table, np.arange(len(table["node"])))
            for g in np.unique((table["layer"] - first) // TALL):
                some = np.flatnonzero((table["layer"] - first) // TALL == g)
                held.setdefault(int(g), []).append((table["node"][some], table["pictures"][table["picture"][some]]))
            strips.parts.clear()
        ready = [g for g in held if c is None or g * TALL + TALL + first <= int(c[1:]) + live.layers]  # no later chunk has more of it
        for g in ready:
            node, pictures = (np.concatenate(v) for v in zip(*held.pop(g)))
            for w in np.unique(label[node]):
                mine = np.flatnonzero(label[node] == w)
                mine = mine[np.argsort(node[mine])]
                h, wide = pictures.shape[2:]
                for m, name in enumerate(("p", "w")[: pictures.shape[1]]):
                    sheet = np.zeros((-(-len(mine) // ACROSS) * h, ACROSS * wide), np.uint8)
                    for i, p in enumerate(pictures[mine, m]):
                        sheet[i // ACROSS * h : i // ACROSS * h + h, i % ACROSS * wide : i % ACROSS * wide + wide] = p
                    file = f"{out}/ct/{name}{g}_{w - low}.jpg"
                    cv2.imwrite(file, sheet, [cv2.IMWRITE_JPEG_QUALITY, 72])
                    count, total = count + 1, total + os.path.getsize(file)
        if c:
            print(f"  pictures of the pieces up to layer {int(c[1:]) + live.layers}: {count} files, {total / 1e6:.0f} MB", flush=True)
    pack(out + "/small.bin", [np.packbits(there, bitorder="little").tobytes()])
    return dict(whole=True, tall=TALL, across=ACROSS, windings=windings, low=low, ink=not bare and pictures.shape[1] > 1), strips


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--tiles", default="2,0,-1", help="levels of the pictures, 0 = voxels of the run, -1 = twice as fine; none = no picture of the scan, for a page with --whole that solves for VC3D")
    ap.add_argument("--fine", type=int, nargs="*", help="planes that get pictures of the levels below 0 (default: all)")
    ap.add_argument("--example", action="append", default=[], help="FILE:NAME of a point collection that the page can show; NAME@3: it first lays the sheet of point 3 flat")
    ap.add_argument("--take", action="append", default=[], help="NAME@Z,Y,X: a button that takes the sheet at this place over from another unrolling")
    ap.add_argument("--um", type=float, default=9.6, help="voxel size of these files")
    ap.add_argument("--about", default="", help="a sentence for the head of the page, HTML")
    ap.add_argument("--whole", action="store_true", help="a page for work: every sheet can be laid flat, marks and surfaces are saved")
    ap.add_argument("--start", help="Z,Y,X: with --whole, a place to begin with. Z,Y,X@NAME: the other unrolling that the page points to there (default: the first one)")
    ap.add_argument("--close", type=int, default=100, help="with --whole: so many of the most doubtful places get a picture in the full resolution of the scan, as the suggestions do")
    ap.add_argument("--near", default="2.6,1.6", help="so many mm wide and high are these pictures. For a coarse scan take more: 5.6,3.8 fills the window")
    ap.add_argument("--credit", default="", help="a line beside the buttons of the other unrollings: who has made them, and their licence, HTML")
    ap.add_argument("--shows", default="", help="the words above the buttons of --example and --take")
    ap.add_argument("--wide", action="store_true", help="two bytes for each number also where one is enough (for the test)")
    ap.add_argument("--one", metavar="NAME=N", help="which winding the page calls 1: the one that this other unrolling has as number N (in its own way of counting, growing outward). So the parts of a scroll count alike. Without it: the innermost one of the run")
    ap.add_argument("--send", help="with --whole: the page gets a button that opens this form with the marks in it, for example https://github.com/OWNER/REPOSITORY/issues/new")
    ap.add_argument("--flat", type=int, default=4, help="so many sheets on either side of the examples can be laid flat; -1 = none")
    a = ap.parse_args()
    bare = a.tiles == "none"
    if bare and not a.whole:
        ap.error("--tiles none goes with --whole")
    os.makedirs(a.out + ("" if bare else "/ct"), exist_ok=True)
    live, bytes_ = tl_live.Live(a.run), {}
    live.ask("dump " + os.path.abspath(a.out) + "/problem")
    live.number = np.array(live.number)
    live.close()  # the solver is not needed any more, and takes memory
    n, m = (int(v) for v in np.fromfile(a.out + "/problem", np.int64, 2))
    label = np.fromfile(a.out + "/problem", np.int32, n, offset=16)
    t = np.fromfile(a.out + "/problem", RELATION, m, offset=16 + 4 * n)
    os.remove(a.out + "/problem")
    place, normal, layer = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, np.int32)
    for c in reversed(live.chunks):  # where two chunks share a layer, the first one counts
        q = live.chunk(c)
        place[q["node"]], normal[q["node"]], layer[q["node"]] = q["place"], q["normal"], q["layer"]
    first = layer.min()
    if np.abs(label).max() > 127:  # one byte for each number, and only differences count: they are moved to the middle of what fits
        middle = (int(label.min()) + int(label.max())) // 2
        label, live.number = label - middle, live.number - middle
    wide = a.wide or np.abs(label).max() > 127  # two bytes for each, where more than 255 numbers are counted, scraps included
    assert np.abs(t["r"]).max() < 128
    parts = [column(np.round(place[:, 2] * 8), "<u2"), column(np.round(place[:, 1] * 8), "<u2")]
    parts += [column(np.clip(np.round((place[:, 0] - layer * tl_live.LAYER) * 8), 0, 255), "u1")]
    parts += [column(np.round(normal[:, i] * 127), "i1") for i in range(3)] + [column(layer - first, "u1")]
    bytes_["pieces.bin"] = pack(a.out + "/pieces.bin", parts)
    parts = [column(label, "<i2" if wide else "i1"), column(np.bincount(t["a"], minlength=n), "u1"), column(t["b"] - t["a"], "<i4", 3)]
    parts += [column(t["lo"], "<u2"), column(t["hi"], "<u2"), column(t["force"], "<i2"), column(t["r"], "i1")]
    bytes_["graph.bin"] = pack(a.out + "/graph.bin", parts)
    del t, parts, normal
    if live.names:  # what the other unrollings say: our number less theirs, and how sure it is (0 = no surface there)
        said = np.zeros((n, len(live.names), 2), np.int32)
        for c in reversed(live.chunks):
            q = live.chunk(c)
            said[q["node"]] = live.said(c)
        sure = np.where(said[..., 1] > 0, np.maximum(np.round(said[..., 1] / 1000 * 15), 1), 0)
        parts = [column(v, k) for j in range(len(live.names)) for v, k in ((np.where(sure[:, j] > 0, label - said[:, j, 0], 0), "<i2"), (sure[:, j], "u1"))]
        bytes_["said.bin"] = pack(a.out + "/said.bin", parts)
        if a.one:
            name, _, one = a.one.rpartition("=")
            j = live.names.index(name)
            less, many = np.unique((label - said[:, j, 0])[sure[:, j] > 8], return_counts=True)
            print(f"{100 * many.max() / many.sum():.2f} % of the {many.sum():,} pieces of sheet that lie on {name} count as it does. Its winding {one} is called 1", flush=True)
            one = int(one) + int(less[many.argmax()])
        del said, sure, parts
    scan, levels = tl_live.Scan(live.about, live.folder), [] if bare else [int(v) for v in a.tiles.split(",")]
    planes = [int(k) * tl_live.LAYER + tl_live.LAYER // 2 for k in np.unique(layer)]
    size, count, pictures = scan.array(scan.level).shape, 0, []
    fine = [] if bare else planes if a.fine is None else [min(planes, key=lambda p: abs(p - z)) for z in a.fine]
    for z, l, whole in cross_sections(scan, planes, fine, levels):
        for row, col in np.ndindex(*(-(-n // TILE) for n in whole.shape)):
            part = whole[row * TILE : (row + 1) * TILE, col * TILE : (col + 1) * TILE]
            if not part.any():
                continue  # only air
            name = f"fine{-l}_{z}_{row}_{col}" if l < 0 else f"coarse{l}_{z}_{row}_{col}"
            full = np.zeros((TILE, TILE), np.uint8)
            full[: part.shape[0], : part.shape[1]] = part
            cv2.imwrite(f"{a.out}/ct/{name}.jpg", full, [cv2.IMWRITE_JPEG_QUALITY, 80 if a.whole else 85])
            count += os.path.getsize(f"{a.out}/ct/{name}.jpg")
            pictures.append(name)
    examples = []
    for e in a.example:
        file, name = e.rsplit(":", 1)
        name, _, at = name.partition("@")
        with open(file) as f:
            names = [c.get("name", "") for c in json.load(f)["collections"].values() if len(c["points"]) > 1]
        p, w, *_ = collections(file, a.um, live.unit)[names.index(name)]
        examples.append(dict(points=np.round(p, 2).tolist(), numbers=w.tolist() if len(set(w)) > 1 else None))
        if at:
            examples[-1]["at"] = int(at)
    for t in a.take:
        name, _, at = t.partition("@")
        examples.append(dict(points=[[float(v) for v in at.split(",")]], numbers=None, at=0, take=live.names.index(name)))
    about = dict(scroll=live.about["scroll"], unit=live.unit, z0=planes[0], z1=planes[-1], size=list(size), core=live.core.tolist())
    if wide:
        about["wide"] = 1
    about.update(pieces=n, relations=m, layers=int(layer.max() - first + 1), layer0=int(first), tile=TILE, planes=planes)
    about.update(tiles=sorted(levels, reverse=True), fine=fine, sense=live.sense, cut=live.cut, sc=int(os.environ.get("SC", 512)), bytes=bytes_, examples=examples)
    about.update({k: v for k, v in (("credit", a.credit), ("shows", a.shows)) if v})
    about.update(pictures=pictures, about=a.about, high=round((planes[-1] - planes[0] + tl_live.LAYER) * live.unit / 2000, 2))
    if a.whole or examples and a.flat >= 0:
        about["small"], *_, strips = all_pictures(live, label, layer, a.out, bare) if a.whole else small_pictures(live, examples, a.flat, a.out)
        about.update(down=bool(strips.down), outward=strips.outward)
    about["first"], about["witnesses"], about["link"] = one if a.one else int(np.percentile(label, 0.1)), live.names, heaviest_link(live.run)
    if a.whole:
        about.update(ratio=2 ** vesdata.ct_level(live.about), um=vesdata.voxel_um(live.about), volume=live.about["ct"], start=a.start and [float(v) for v in a.start.partition("@")[0].split(",")], send=a.send)
        about.update(show=live.names.index(a.start.partition("@")[2]) if "@" in (a.start or "") else 0)
    if os.path.exists(live.folder + "/suggestions.json"):  # found before with tl_live.py --suggest
        with open(live.folder + "/suggestions.json") as f:
            about["ideas"] = tl_live.known(json.load(f), live.names)
    if a.whole and not bare:  # what will be looked at: both sheets of every question, the suggestions, the most doubtful places
        places = [np.mean(w["points"], 0).tolist() for q in about.get("ideas", []) if "places" in q for w in q["places"]]
        places += [q["place"] for q in about.get("ideas", []) if "place" in q] + [p[:3] for p in live.doubts(a.close)]
        about["close"] = close_ups(scan, planes, places, a.out, *(float(v) for v in a.near.split(",")))
    script = ""
    for part in ("in_page.js", "surface.js", "for_work.js", "for_vc3d.js") if a.whole else ("in_page.js",):
        with open(f"{HERE}/{part}", encoding="utf-8") as f:
            script += f.read()
    with open(os.path.dirname(HERE) + "/src/live.html", encoding="utf-8") as f:
        page = f.read()
    page = page.replace("/*ABOUT*/null", json.dumps(about)).replace("/*IN THE PAGE*/", script)
    with open(a.out + "/index.html", "w", encoding="utf-8") as f:
        f.write(page)
    shutil.copyfile(HERE + "/live.wasm", a.out + "/live.wasm")
    print(f"{n:,} pieces, {m:,} relations, {len(planes)} planes: {sum(bytes_.values()) / 1e6:.1f} MB for the solver, {count / 1e6:.1f} MB of pictures")


if __name__ == "__main__":
    main()
