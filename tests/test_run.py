#!/usr/bin/env python3
"""turnlinks.py from the volumes to the page, on an artificial scroll in Zarr folders on this computer: all stages but eval, without a
network. The configuration does not say in which direction the sheet turns. Every piece of sheet must get its true number."""

import base64
import filecmp
import glob
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "turnlinks.py")
CORE, PITCH, TURNS, SIZE, HEIGHT, SENSE = 40.0, 9.0, 10, 304, 216, -1  # voxels of 19.2 um; the sheet runs counter-clockwise outward


def volume(folder, voxels, chunk=64):
    """One level of a Zarr group (version 2)."""
    os.makedirs(folder)
    with open(folder + "/.zarray", "w") as f:
        json.dump(dict(zarr_format=2, shape=voxels.shape, chunks=[chunk] * 3, dtype="|u1", compressor=None, fill_value=0, order="C", filters=None, dimension_separator="/"), f)
    whole = np.pad(voxels, [(0, -n % chunk) for n in voxels.shape])
    for i in np.ndindex(*(n // chunk for n in whole.shape)):
        os.makedirs(f"{folder}/{i[0]}/{i[1]}", exist_ok=True)
        whole[tuple(slice(chunk * k, chunk * k + chunk) for k in i)].tofile(f"{folder}/{i[0]}/{i[1]}/{i[2]}")


def turn_of(y, x):
    """How often the sheet has gone round the core at a place, with the fraction, and voxels outward from its middle."""
    part, r = SENSE * np.arctan2(y - SIZE / 2, x - SIZE / 2) / (2 * np.pi) % 1, np.hypot(x - SIZE / 2, y - SIZE / 2)
    turn = np.round((r - CORE) / PITCH - part) + part
    return turn, r - CORE - PITCH * turn


def seams(file):
    """The page of viewer.py: millimetres in the scan between the end of a winding and the beginning of the one that is drawn next to it."""
    with open(file) as f:
        text = f.read()
    d = json.loads(re.search(r"const D=(\{.*?\}),P64=", text).group(1))
    p = np.frombuffer(base64.b64decode(re.search(r'P64="([^"]*)"', text).group(1)), "<u2").reshape(len(d["z"]), -1, 2).astype(float)
    ends = np.cumsum([w["n"] for w in d["turns"]])[:-1]  # the first point of every winding but the first
    a, b = p[:, ends - 1], p[:, ends]
    there = (a > 0).all(-1) & (b > 0).all(-1)
    return np.median(np.hypot(*np.moveaxis(a - b, -1, 0))[there]) / d["F"] * d["um"] / 1000


def marks(file):
    """Marks as VC3D saves them: a line across the sheets with the true numbers, and points along one sheet, through the cut."""
    place = lambda turn, angle: [float(v) for v in (SIZE / 2 + (CORE + PITCH * turn - 1.5) * np.cos(angle), SIZE / 2 + (CORE + PITCH * turn - 1.5) * np.sin(angle), 100)]
    across = [dict(p=place(n + SENSE * 0.8 / (2 * np.pi) % 1, 0.8), wind_a=float(n + 3)) for n in range(1, 9)]
    along = [dict(p=place(5 + SENSE * a / (2 * np.pi), a), wind_a=None) for a in np.arange(-0.6, 0.6, 0.1)]
    named = {str(k): dict(name=n, metadata=dict(winding_is_absolute=False), points={str(i): q for i, q in enumerate(p)}) for k, (n, p) in enumerate((("line", across), ("arc", along)))}
    with open(file, "w") as f:
        json.dump(dict(collections=named), f)


def flat(run):
    """A sheet laid flat by tl_strip.py: does its way stay on one turn, and do the fibres of the scan, which change with the height, lie in rows?
    The other unrolling is right, too: it must have the same sheet there, and nothing may change when a part of it is taken over"""
    sys.path.insert(0, os.path.join(HERE, "..", "src"))
    import tl_live
    import tl_strip

    live = tl_live.Live(run)
    n, angle, z = 6, 2.0, 100
    r = CORE + PITCH * (n + SENSE * angle / (2 * np.pi) % 1) - 1.5
    strips, place = tl_strip.Strips(live, wide=1.5, high=1.2), live.under(np.array([z, SIZE / 2 + r * np.sin(angle), SIZE / 2 + r * np.cos(angle)]))
    strip, other, whole = strips.lay(*place, z), strips.lay(*place, z, by=0), strips.whole(*place, z)
    assert live.names == ["self"] and (strip["there"] != other["there"]).mean() < 0.05 and len(whole) == 2 and min(whole) > 0.95, whole
    points = strips.points(other, other["there"].shape[1] / 2)
    numbers = np.array(live.number)
    tl_live.suggest(live, 10)  # tries takes and undoes them
    assert (np.array(live.number) == numbers).all(), "looking for suggestions must not change the numbers"
    taken = live.mark(points)
    assert len(points) > 8 and taken["changed"] == 0 and taken["broken"] == 0, taken
    live.close()
    segment(run, z, r, angle, n)
    out = turn_of(strip["path"][:, 1], strip["path"][:, 2])
    height = z - (np.arange(strip["there"].shape[0]) + 0.5 - strip["there"].shape[0] / 2) * 2 * (1 if live.sense > 0 else -1)
    rows = strip["pictures"][0].astype(float).mean(1)
    middle = np.abs(strip["path"][:, 0] - strip["there"].shape[1] / 2) < strip["there"].shape[1] / 2
    return np.ptp(out[0][middle]), np.abs(out[1][middle] + 1.5).max(), np.corrcoef(rows, np.sin(height / 3))[0, 1], strip["there"].mean()


def segment(run, z, r, angle, n):
    """The same sheet as a surface for VC3D, by the command and from the numbers alone: it must lie on the inner side of the sheet, where
    the prediction is, also across a hole that is cut into it here"""
    import tl_live
    import tl_segment
    import tl_strip

    import tifxyz

    at = [str(v) for v in (z, SIZE / 2 + r * np.sin(angle), SIZE / 2 + r * np.cos(angle))]
    said = subprocess.run([sys.executable, TOOL, "segment", run, *at, run + "/segment_w{winding}", "--wide", "3", "--high", "1.2"], capture_output=True, text=True)
    assert said.returncode == 0, said.stdout + said.stderr
    p, support, meta = tifxyz.load(json.loads(said.stdout.splitlines()[-1])["folder"])
    turn, off = turn_of(p[..., 1], p[..., 2])
    inside = np.isfinite(off)
    assert inside.mean() > 0.9 and (support[inside] == 2).mean() > 0.9 and np.abs(off[inside] + 1.5).max() < 0.7, (inside.mean(), off[inside].min(), off[inside].max())
    assert abs(turn[inside].mean() - n - SENSE * angle / (2 * np.pi) % 1) < 0.1 and (np.diff(turn, axis=1)[:, 2:-2] < 0).all(), "the outermost end must come first"
    assert abs(meta["scale"][0] - 0.1) < 1e-9 and abs(np.nanmedian(np.linalg.norm(np.diff(p, axis=1), axis=-1)) - 10) < 1, "uneven vertices"
    live = tl_live.Numbered(run)
    for c in live.chunks:  # half a millimetre of the sheet gets a wrong number
        q = live.chunk(c)
        near = np.linalg.norm(q["place"] - np.array([float(v) for v in at]), axis=1) < 45
        near &= np.linalg.norm(q["place"] - np.array([float(v) for v in at]), axis=1) > 14
        live.number[q["node"][near & (np.abs(turn_of(q["place"][:, 1], q["place"][:, 2])[1] + 1.5) < 3) & (np.round(turn_of(q["place"][:, 1], q["place"][:, 2])[0]) == np.round(turn[inside].mean()))]] += 50
    out = tl_segment.lay(tl_strip.Strips(live, wide=3, high=1.2), *live.under(np.array([float(v) for v in at])), z)
    off, hole = turn_of(out["place"][..., 1], out["place"][..., 2])[1], out["support"] == 1
    assert hole.sum() > 5 and np.abs(off[hole] + 1.5).max() < 2, (hole.sum(), np.abs(off[hole] + 1.5).max())


def in_browser(t, env):
    """The same run as a page: the solver, the marks and the surface that the page makes itself, in node, if it is installed"""
    import shutil
    import zipfile

    if not shutil.which("node"):
        return print("  node is not installed: the page is not tested")
    import urllib.parse

    import tifxyz
    import tl_collect
    import tl_live

    env, web = dict(env, SC="32"), os.path.join(HERE, "..", "web")
    names = [m for part in ("in_page.js", "surface.js", "for_work.js", "for_vc3d.js") for m in re.findall(r"^(?:async )?function\*? (\w+)", open(web + "/" + part).read(), re.M)]
    assert len(names) > 30 and len(names) == len(set(names)), "these parts are joined to one script: no name twice"
    shutil.copytree(t + "/out", t + "/rounded", symlinks=True, ignore=shutil.ignore_patterns("live", "marks*", "state*", "surfaces", "segment*"))
    n, angle, z = 6, 2.0, 100
    r = CORE + PITCH * (n + SENSE * angle / (2 * np.pi) % 1) - 1.5
    place = [str(v) for v in (z, SIZE / 2 + r * np.sin(angle), SIZE / 2 + r * np.cos(angle))]
    for command in ([sys.executable, HERE + "/../src/tl_parts.py", t + "/rounded", "--mem", "1"], [sys.executable, web + "/export_live.py", t + "/rounded", t + "/site", "--whole", "--tiles", "0"], ["node", web + "/test_page.mjs", t + "/site", *place, t + "/seen"]):
        said = subprocess.run(command, env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
    with open(t + "/seen.json") as f:
        seen = json.load(f)
    # which winding is called 1 can be said by its number in another unrolling, so that the parts of a scroll count alike. Here the same one as before
    about = lambda page: json.loads(re.search(r"const A = (\{.*?\}), \$ = id", open(f"{t}/{page}/index.html", encoding="utf-8").read(), re.S)[1])
    first, n = about("site")["first"], about("site")["pieces"]
    with gzip.open(t + "/site/said.bin") as f:
        raw = np.frombuffer(f.read(), np.uint8)
    less = np.stack([raw[:n], raw[n : 2 * n]], 1).copy().view("<i2").ravel()[raw[2 * n : 3 * n] > 8].tolist()  # our number less that of the witness
    one = f"self={first - max(set(less), key=less.count)}"
    # a page without pictures of the scan, which only solves for VC3D: the same data, and nothing else, make the same surface
    for command in ([sys.executable, web + "/export_live.py", t + "/rounded", t + "/bare", "--whole", "--tiles", "none", "--one", one], ["node", web + "/test_page.mjs", t + "/bare", *place, t + "/seen_bare"]):
        said = subprocess.run(command, env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
    assert about("bare")["first"] == first, (one, about("bare")["first"], first)
    data = ["graph.bin", "live.wasm", "pieces.bin", "said.bin", "small.bin"]
    assert sorted(os.listdir(t + "/bare")) == sorted([*data, "index.html"]) and all(open(f"{t}/bare/{f}", "rb").read() == open(f"{t}/site/{f}", "rb").read() for f in data), os.listdir(t + "/bare")
    with open(t + "/seen_bare.json") as f:
        assert json.load(f)["surface"] == seen["surface"]
    # with two bytes for every number, as a scroll needs it in which more than 255 are counted: the same surface
    for command in ([sys.executable, web + "/export_live.py", t + "/rounded", t + "/wide", "--whole", "--tiles", "none", "--wide"], ["node", web + "/test_page.mjs", t + "/wide", *place, t + "/seen_wide"]):
        said = subprocess.run(command, env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
    with open(t + "/seen_wide.json") as f:
        assert about("wide")["wide"] == 1 and "wide" not in about("site") and json.load(f)["surface"] == seen["surface"]
    # a page with older code and an older solver becomes this one again (web/renew.py). Its title stays, and what it knows of its run; the data are not touched
    name = t + "/bare/index.html"
    with open(name, encoding="utf-8") as f:
        page = f.read()
    files, mine = {f: os.stat(f"{t}/bare/{f}").st_mtime_ns for f in data if f != "live.wasm"}, page.replace("<title>", "<title>Mine, ")
    with open(name, "w", encoding="utf-8") as f:
        f.write(mine.replace("const numberOf = ", "const older = 0, numberOf = "))
    with open(t + "/bare/live.wasm", "ab") as f:
        f.write(b"older")
    subprocess.run([sys.executable, web + "/renew.py", name], check=True, capture_output=True)
    with open(name, encoding="utf-8") as f:
        assert mine != page and f.read() == mine and filecmp.cmp(web + "/live.wasm", t + "/bare/live.wasm", shallow=False)
    assert sorted(os.listdir(t + "/bare")) == sorted([*data, "index.html"]) and files == {f: os.stat(f"{t}/bare/{f}").st_mtime_ns for f in files}
    assert seen["proven"] and seen["same"] and seen["kept"] == 1 and [seen["again"][k] for k in ("set", "not")] == [1, 0], {k: v for k, v in seen.items() if k != "surface"}
    line = seen["mark"]["line"]  # connections that stop, break off, or begin anew; and a file that is not there
    assert line["from"][:2] == [0, 1000] and line["from"][2] == 2000 and line["right"] and line["gone"] == "gone.bin did not come", line
    fibre = seen["fibre"]  # a fibre from VC3D along the same row of pieces: it changes nothing, and it is kept as a mark with fewer points
    assert [fibre[k] for k in ("set", "not", "back")] == [1, 0, True] and len(fibre["kept"]) == 1 and fibre["kept"][0][0] == "one.json" and fibre["kept"][0][1] >= 2, fibre
    assert fibre["slip"][0] > 0 and fibre["slip"][1:] == [0, 1, True], fibre  # one point of it that lies on another sheet is left out
    linked = fibre["linked"]  # all fibres of a project in one file, and the links between them: on one winding, and on two neighbours
    assert [linked[k] for k in ("set", "not", "same")] == [5, 0, True] and [m[1:] for m in linked["kept"]] == [[None, True]] * 3 + [[None, False], [[0, 1], False]] and linked["kept"][4][0] == "a.json and c.json", linked
    quiet, less, half, more, still, wrong, right, same = fibre["follow"]  # a file that the page follows, saved again and again
    assert quiet is None and half is None and still is None and same, fibre["follow"]
    assert [[q[k] for k in ("place", "came", "went", "kept", "changed")] for q in (less, more)] == [[False, 0, 2, 3, 0], [True, 2, 0, 5, 0]], (less, more)  # a fibre goes with its link
    assert [[q[k] for k in ("place", "came", "went", "kept")] for q in (wrong, right)] == [[True, 1, 0, 2], [False, 0, 1, 1]] and wrong["changed"] == right["changed"] == seen["wrong"]["changed"], (wrong, right)
    solver = fibre["solver"]  # the page solves for VC3D (web/for_vc3d.js): two fibres and a link, nothing new, one of them changed, one from another scan, all gone. No timer
    assert solver["fibres"] == [[3, 0, 0, "a.json", 3], [0, 0, 0, None, 3], [1, 1, 0, "b.json", 3], [0, 0, 0, None, 3], [0, 3, 0, None, 0]] and [solver[k] for k in ("timers", "own", "same", "none", "doubts", "back")] == [0, 0, True, None, True, True], solver["fibres"]
    assert solver["stays"] == [0, 0, 0] and solver["grown"][0] == 0 and solver["grown"][1] < 1e6, (solver["stays"], solver["grown"])  # a long session, 48 more fibres in, changed and out: it holds no more bytes than before
    assert solver["spare"] < 0.5, solver["spare"]  # and not the files as they were unpacked
    assert solver["about"]["volume"] == "20250101000000" and solver["about"]["pieces"] > 1000, solver["about"]
    os.makedirs(t + "/solver")
    for name, data in solver["sheet"]["files"].items():
        with open(f"{t}/solver/{name}", "wb") as f:
            f.write(base64.b64decode(data))
    grid, _, meta = tifxyz.load(t + "/solver")
    cuts, dots = np.array(solver["cuts"]), np.array(solver["sheet"]["across"])
    there = np.array(tl_live.across(grid, cuts, solver["about"]["unit"], solver["about"]["um"], 10))
    far = np.linalg.norm(dots[:, None] - there[None], axis=-1) * solver["about"]["um"] / 1000
    assert len(cuts) == 3 and len(dots) == len(there) > 20 and max(far.min(0).max(), far.min(1).max()) < 0.05, (len(cuts), len(dots), len(there))  # mm, as far as two points are apart
    size, middle = [solver["about"][k] for k in ("unit", "um")], grid[len(grid) // 2 : len(grid) // 2 + 2, grid.shape[1] // 2 : grid.shape[1] // 2 + 2]  # how far the surface runs from the place that was clicked
    way = np.cross(middle[0, 1] - middle[0, 0], middle[1, 0] - middle[0, 0])
    away = [tl_live.aside(grid, (middle.mean((0, 1)) + mm * 1000 / size[1] * way / np.linalg.norm(way) + 0.5) * size[1] / size[0] - 0.5, *size) for mm in (0, 0.3)]
    assert abs(solver["sheet"]["aside"] - tl_live.aside(grid, np.array(solver["at"]), *size)) < 0.001 and solver["sheet"]["aside"] < 0.06 and np.allclose(away, (0, 0.3), atol=0.02), (solver["sheet"]["aside"], away)
    assert meta["voxel_size_um"] == solver["about"]["um"] and 0 < solver["sheet"]["detected_cm2"] < 1.001 * solver["sheet"]["area_cm2"] < 6 * 2.4 / 100, meta
    at = fibre["address"]  # the same file at an address (?marks=)
    assert at["name"] == "my marks.json" and at["asked"] == ["http://127.0.0.1:8765/my%20marks.json", "no-store"] and at["refused"] == [True, True] and at["git"] == "raw.githubusercontent.com", at
    assert [[q[k] for k in ("set", "not", "same")] for q in at["twice"][:2]] == [[1, 0, 0], [0, 0, 1]] and at["twice"][2] and at["own"] == 0 and at["same"] is None and at["half"] is None and at["again"] is None, at
    assert [[q[k] for k in ("came", "went", "kept", "own")] for q in (at["more"], at["less"])] == [[1, 0, 2, 0], [0, 1, 1, 0]] and at["more"]["changed"] == at["less"]["changed"] == seen["wrong"]["changed"], at
    assert at["lost"][0] and "404" in at["lost"][1] and at["silent"][0], at
    assert seen["mark"]["changed"] == 0 and seen["wrong"]["changed"] > 0 and seen["undone"]["changed"] == seen["wrong"]["changed"], (seen["mark"], seen["wrong"], seen["undone"])
    assert (seen["wrong"]["places"] > 0) == (seen["wrong"]["torn_links"] > 0) and seen["wrong"]["near"], seen["wrong"]  # where it has torn sheets
    here, along = seen["here"], seen["round"]  # a count that is wrong here only, and one that is wrong all the way round
    assert along["shown"] == along["moved"], (along["shown"], along["moved"])  # counted from the core
    assert along["proven"] and along["said"] and along["back"] and along["along"] > 100 and here["along"] == 0 and along["changed"] > 3 * here["changed"] > 0 and along["planes"][0] < along["planes"][1], (here, along)
    rungs = along["between"]  # as Live.between() in src/tl_live.py
    assert rungs["to"] - rungs["from"] > 6 and rungs["asked"] == [[[layer, n, True, True] for n in rungs["numbers"]] for layer in range(rungs["from"] + 4, rungs["to"] - 2, 4)], rungs
    assert along["heights"] == [["at two heights, 1", 2], ["at two heights, 2", 2]] and along["two"][0] >= along["changed"] / 2 and along["two"][1] > along["along"] and along["two"][2] == 0 and [along["opened"][k] for k in ("set", "not")] == [1, 0] and along["once_more"], along
    sent = seen["sent"]  # "Send marks": a form with the marks in it, or in the clipboard if they are many; both can be gathered
    assert sent["short"] == {"n": 1, "paste": False} and sent["long"] == {"n": 2, "paste": True}, (sent["short"], sent["long"])
    form = urllib.parse.parse_qs(sent["address"].split("?", 1)[1])
    issues = [dict(number=k, title=form["title"][0], body=text) for k, text in enumerate((form["body"][0], sent["pasted"]))]
    marks = [list(c["points"].values()) for c in tl_collect.collect(issues, form["title"][0].split()[2])[0]["collections"].values()]
    assert [len(p) for p in marks] == [8, 8, 300] and np.allclose(marks[0][0]["p"], [(v + 0.5) * 1 - 0.5 for v in marks[1][0]["p"]], atol=0.06), [len(p) for p in marks]
    two_sheets(t + "/rounded", seen["doubled"])
    traces(t + "/rounded", solver["leaves"], seen["first"])
    s = seen["surface"]
    y, x, support = (np.array(s[k], float).reshape(s["rows"], s["columns"]) for k in ("y", "x", "support"))
    turn, off = turn_of(y, x)
    far = np.abs(off[support > 0] + 1.5)  # the page has only the middles of the pieces
    assert (support == 2).mean() > 0.9 and np.median(far) < 0.6 and far.max() < 1.3, ((support == 2).mean(), np.median(far), far.max())
    with zipfile.ZipFile(t + "/seen.zip") as box:
        assert box.testzip() is None
        box.extractall(t + "/seen")
    p, support, meta = tifxyz.load(f"{t}/seen/{seen['folder']}")
    turn, off = turn_of(p[..., 1], p[..., 2])
    assert np.nanmax(np.abs(off + 1.5)) < 1.5 and (np.diff(turn, axis=1)[:, 2:-2] < 0).mean() > 0.95 and meta["voxel_size_um"] == 19.2 and meta["winding_shown"] == meta["winding"] - seen["first"] + 1, (np.nanmax(np.abs(off + 1.5)), (np.diff(turn, axis=1)[:, 2:-2] < 0).mean(), meta)


def two_sheets(run, seen):
    """Around one place the next sheet has the number of this one, too. In the page and here the surface goes through the sheet that
    somebody has clicked, and through the points of a fibre there"""
    import tl_live
    import tl_segment
    import tl_strip

    live = tl_live.Numbered(run)
    find = lambda p: live.under(np.array(p, float))
    nodes = {int(live.ids(c)[k]) for c, k in map(find, seen["on"])}
    assert len(nodes) == len(seen["on"]) > 20, (len(nodes), len(seen["on"]))
    live.number[list(nodes)] -= 1
    off = lambda grid, places: max(1000 * tl_live.aside(grid, np.array(p, float), 1, 1) for p in places)  # voxels
    strips, missed = tl_strip.Strips(live, wide=3, high=1.2), []
    for s in seen["laid"]:
        height, y, x, support = np.array(s["height"], float), *(np.array(s[k], float).reshape(s["rows"], s["columns"]) for k in ("y", "x", "support"))
        page = np.where(support[..., None] > 0, np.stack([np.broadcast_to(height[:, None], y.shape), y, x], -1), np.nan)
        out = tl_segment.lay(strips, *find(s["at"]), s["at"][0], [find(p) for p in s["through"]])
        here = np.where(out["support"][..., None] > 0, out["place"].astype(float), np.nan)
        both = np.linalg.norm(page - here, axis=-1)
        places = [s["at"], *s["through"]]
        assert off(page, places) < 1.5 and off(here, places) < 1.5 and np.nanmedian(both) < 1 and np.nanpercentile(both, 95) < 3 and np.isfinite(both).mean() > 0.9, (off(page, places), off(here, places), np.nanpercentile(both, (50, 95)), np.isfinite(both).mean())
        hold, tl_segment.ROUGHLY, tl_segment.CLOSELY = (tl_segment.ROUGHLY, tl_segment.CLOSELY), 0, 0
        without = tl_segment.lay(strips, *find(s["at"]), s["at"][0])
        tl_segment.ROUGHLY, tl_segment.CLOSELY = hold
        missed.append(off(np.where(without["support"][..., None] > 0, without["place"].astype(float), np.nan), places))
    assert min(missed) < 1.5 and max(missed) > 5, missed  # without that rule it is the same sheet for both


def traces(run, seen, first):
    """What is said of the points that somebody has set on a fibre, in the page and here: nothing of one that stays on its sheet; a trace
    that ends two sheets further out, or goes on along the next one, has left it there"""
    import tl_live
    import vesdata
    from tl_marks import way_of

    live = tl_live.Numbered(run)
    live.innermost, numbers, scan = first, live.number.copy(), vesdata.voxel_um(live.about)
    for q, wanted in zip(seen, ([], [3], [1, 2])):
        said = {s["point"]: s for s in q["said"]}
        assert q["c"]["uuid"] in ("stays", "ends", "goes on") and sorted(said) == [1, 2, 3] and [k for k, s in said.items() if s["off"]] == wanted and q["away"] == 0, (q["c"]["uuid"], q["said"], q["away"])
        assert all((s["mm"] > 0.15) == s["off"] for s in said.values()), q["said"]
        live.number[:] = numbers
        for *place, more in q["moved"]:  # as they are in the page with this fibre
            c, k = live.under(np.array(place))
            live.number[live.ids(c)[k]] += more
        line = live.fibre_onto(*way_of(q["c"], scan, live.unit))
        points = tl_live.points_of(live, q["c"], line[0], scan)
        assert np.abs(line - q["line"]).max() < 0.02 and np.abs(np.array(points) - q["q"]["points"]).max() < 0.02, (np.abs(line - q["line"]).max(), points, q["q"]["points"])
        live.marks = [dict(name=q["q"]["fibre"], points=line.tolist())]
        here = tl_live.Sheets(live).make(q["q"]["point"], 3, 1.2, (), q["q"]["fibre"], points)["leaves"]
        same = [(a["point"], a["winding"], a["off"], a["at"]) == (b["point"], b["winding"], b["off"], b["at"]) and abs(a["mm"] - b["mm"]) < 0.02 for a, b in zip(here, q["said"])]
        assert len(here) == 3 and all(same), (here, q["said"])
    ends = seen[1]["said"]
    assert ends[2]["winding"] == ends[0]["winding"] + 2 and abs(ends[2]["mm"] - 2 * PITCH * 0.0192) < 0.05, ends


def packed(t, env, chunks):
    """A run that was packed and opened again is the same run, and a session goes on with it."""
    names = lambda: sorted(glob.glob(t + "/solved*.zip"))
    for command in (lambda: ["pack", t + "/out", t + "/solved.zip", "--mb", "0.1"], lambda: ["unpack", t + "/back", *names()], lambda: ["live", t + "/back", "--planes", "60:100", "--marks", t + "/marks.json", "--write"]):
        said = subprocess.run([sys.executable, TOOL, *command()], env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
    assert len(np.load(t + "/back/marks_points.npy")) > len(np.load(t + "/back/marks_points_packed.npy")) > 0, "the points of older marks are lost"
    assert len(names()) > 1 and os.path.isdir(t + "/back/planes_60_100/surfaces/windings"), [(f, os.path.getsize(f)) for f in names()]
    for name in [c + end for c in chunks for end in (".sl", ".wrel", ".ori", ".lab", ".wit", ".nd")] + ["state_marks", "marks.bin", "solve.cfg"]:
        old, new = (open(f"{t}/{folder}/{name}", "rb").read() for folder in ("out", "back"))
        if name.endswith(".nd"):
            old, new = (np.frombuffer(v, np.float32).reshape(-1, 8) for v in (old, new))
            assert len(old) == len(new) and (np.abs(old - new).max(0) < [0.04, 0.04, 0.04, 0.005, 0.005, 0.005, 0.5, 0.003]).all(), name
        else:
            assert old == new, name
    import tl_pack

    tl_pack.BLOCK = 5000  # the state of a whole roll is cut into several tables
    tl_pack.unpack(t + "/blocks", tl_pack.pack(t + "/out", t + "/blocks.zip", points=False)[::-1])
    for name in ("state_marks", "marks.bin"):
        old, new = (open(f"{t}/{folder}/{name}", "rb").read() for folder in ("out", "blocks"))
        assert len(old) > 4 * tl_pack.BLOCK and old == new and not os.path.exists(f"{t}/blocks/{name}.1"), name
    said = subprocess.run([sys.executable, TOOL, "unpack", t + "/half", names()[-1]], env=env, capture_output=True, text=True)
    assert said.returncode != 0 and "missing" in said.stderr, "a part of the pack is not there"


def artificial(t):
    """A scroll of one sheet with fibres: its surface prediction and its scan in this folder, and the configuration"""
    rng = np.random.default_rng(0)
    turn, out = turn_of(*np.mgrid[0:SIZE, 0:SIZE])
    on = (turn >= 0) & (turn < TURNS)
    surface = np.broadcast_to(np.where(on & (abs(out + 1.5) < 1), 255, 0), (HEIGHT, SIZE, SIZE)).astype(np.uint8)  # the inner side, as in m7
    fibres = 20 * np.sin(np.arange(HEIGHT) / 3)[:, None, None] + 12 * np.sin(2 * np.pi * (CORE * turn + PITCH * turn**2 / 2) / 5)
    ct = np.clip(np.where(on & (abs(out) < 2.5), 125 + fibres, 30) + rng.normal(0, 4, surface.shape), 1, 255).astype(np.uint8)
    volume(t + "/surface.zarr/0", surface)
    volume(t + "/scan-19.2um.zarr/0", ct)
    volume(t + "/scan-19.2um.zarr/1", ct[::2, ::2, ::2])
    core = [[z, SIZE / 2, SIZE / 2] for z in (0, HEIGHT)]
    return dict(scroll="artificial", surface=t + "/surface.zarr", ct=t + "/scan-19.2um.zarr", level=0, ct_mask_level=1, ct_mask_ratio=2, air=65, cut=0, core=core)


def main():
    with tempfile.TemporaryDirectory() as t:
        config = artificial(t)
        with open(t + "/config.json", "w") as f:
            json.dump(config, f)
        env = dict(os.environ, VZ_CACHE=t + "/cache")
        # first the sheets. What the count needs may come into the configuration until the evidence is made, but not after it
        begin = [sys.executable, TOOL, "run", t + "/config.json", t + "/out", "--stages", "sheets,orient"]
        for more, fine in (({}, True), (dict(settings=dict(TILT=5)), True), (dict(air=66), False)):
            with open(t + "/config.json", "w") as f:
                json.dump(dict(config, **more), f)
            said = subprocess.run(begin, env=env, capture_output=True, text=True)
            assert (said.returncode == 0) == fine, said.stdout[-1500:] + said.stderr[-1500:]
        with open(t + "/config.json", "w") as f:
            json.dump(dict(config, settings=dict(TILT=5)), f)
        for command in (["run", t + "/config.json", t + "/out", "--mem", "1", "--stages", "sheets,orient,evidence,label,surfaces"], ["page", t + "/out"]):
            said = subprocess.run([sys.executable, TOOL, *command], env=env, capture_output=True, text=True)
            assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        with open(t + "/out/run.json") as f:
            run = json.load(f)
        assert run["chirality"] == SENSE, "wrong turning sense"
        os.rename(t + "/out/surfaces/windings", t + "/patches")
        marks(t + "/marks.json")  # true marks must agree with the numbers, also at the cut and for this turning sense, and change nothing
        said = subprocess.run([sys.executable, TOOL, "marks", t + "/out", t + "/marks.json", t + "/patches", "--mem", "1"], env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        agree = [float(v) for v in re.findall(r"([\d.]+) % have the", said.stdout)]
        assert len(agree) == 2 and min(agree) > 99.5, said.stdout
        many = len(np.load(t + "/out/marks_points.npy"))
        said = subprocess.run([sys.executable, TOOL, "live", t + "/out", "--marks", t + "/marks.json", "--write"], env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        assert len(np.load(t + "/out/marks_points.npy")) == many + 20, "the surfaces must go through the marks of both calls"
        said = subprocess.run([sys.executable, TOOL, "live", t + "/out", "--planes", "60:100", "--write"], env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        some = sorted(os.listdir(t + "/out/planes_60_100/surfaces/windings"))
        assert TURNS <= len(some) <= TURNS + 1 and os.path.isdir(t + "/out/surfaces_before") and not os.path.exists(t + "/out/surfaces"), some
        said = subprocess.run([sys.executable, TOOL, "witness", t + "/out", f"self={t}/patches", "--mem", "1"], env=env, capture_output=True, text=True)
        assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        with open(t + "/out/run.json") as f:
            assert json.load(f)["witnesses"]["self"]["share"] > 0.9, said.stdout
        turns, away, fibres, full = flat(t + "/out")
        assert turns < 0.5 and away < 2.5 and fibres > 0.8 and full > 0.95, (turns, away, fibres, full)
        packed(t, env, run["chunks"])
        in_browser(t, env)
        off, wrong = [], 0
        for c in run["chunks"]:
            s, number = np.fromfile(f"{t}/out/{c}.sl", np.float32).reshape(-1, 14), np.fromfile(f"{t}/out/{c}.lab", np.int32).reshape(-1, 4)[:, 0]
            # the numbers step at the cut (+x) by the turning sense: the way round the core in the direction of growing angle takes part
            own, part = turn_of(s[:, 3], s[:, 4])[0], np.arctan2(s[:, 3] - SIZE / 2, s[:, 4] - SIZE / 2) / (2 * np.pi) % 1
            clear = np.hypot(s[:, 3] - SIZE / 2, s[:, 4] - SIZE / 2) > CORE + PITCH  # the innermost turn is bent so much that a piece's centre lies inside it
            off.append((np.round(own - SENSE * part) - number)[clear])
        off = np.concatenate(off)
        most = np.median(off)
        wrong = (off != most).mean()
        assert wrong < 0.002, f"{100 * wrong:.2f} % wrong numbers"
        windings = sorted(os.listdir(t + "/out/surfaces/windings"))
        assert TURNS <= len(windings) <= TURNS + 1, windings
        away = []
        for w in windings:
            x, y, z = (tifffile.imread(f"{t}/out/surfaces/windings/{w}/{c}.tif") for c in "xyz")
            there = (z >= 0) & (tifffile.imread(f"{t}/out/surfaces/windings/{w}/support.tif") == 2)
            away.append(np.abs(turn_of(y[there], x[there])[1] + 1.5))
        away = np.percentile(np.concatenate(away), 95)
        assert away < 1, f"the windings lie {away:.1f} voxels beside the sheet"
        for f in ("index.html", "open.html"):
            assert os.path.getsize(f"{t}/out/page/{f}") > 10000
        said = subprocess.run([sys.executable, os.path.join(HERE, "..", "src", "viewer.py"), t + "/out/surfaces", t + "/view.html", "--step", "0.2"], capture_output=True, text=True)
        assert said.returncode == 0, said.stderr
        assert seams(t + "/view.html") < 0.15, "the windings on the page of viewer.py do not follow each other"
    print(f"test_run: ok, {len(off)} pieces of sheet, {100 * wrong:.2f} % wrong numbers, {len(windings)} closed windings, 95 % of them within {away:.1f} voxels of the sheet")


if __name__ == "__main__":
    main()
