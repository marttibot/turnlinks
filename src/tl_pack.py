#!/usr/bin/env python3
"""A solved run in a few small files, so that others can go on with it.  Part of TurnLinks, MIT licence.

usage: tl_pack.py RUN NAME.zip [--planes A:B] [--no-points] [--mb 95]
       tl_pack.py RUN NAME_1.zip [NAME_2.zip ...] --open      (also addresses, https://...)

Numbering a whole scroll takes hours, correcting it does not. So one person can number it and hand it on: the first command
writes NAME_1.zip, NAME_2.zip ... of at most --mb each, the second one makes the run folder RUN of them again. The solved
state is in it, so "turnlinks.py live RUN" is ready at once, with the marks that were set so far. All that the
numbers depend on comes back bit by bit. The points of the sheets, which only the surfaces need, are rounded to 1/16 voxel;
--no-points leaves them out (a third of the size), then marks can be set, but no surfaces made. --planes takes only a slab.

Inside the zip every file is a table whose columns are stored one after the other, byte by byte, as differences where that is
shorter, and compressed with zlib. Nothing but the files of a run is ever written when it is opened.
"""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import tl_cut
import tl_parts

TABLES = {".sl": ("f4", 14), ".wrel": ("i4", 3), ".ori": ("f4", 1), ".den": ("f4", 1), ".pri": ("f4", 1), ".lab": ("i4", 4)}
PLAIN = ("solve.cfg", "solve.json", "mask.npz", "afield.npz", "marks_points.npy", "live/marks.json", "live/suggestions.json")
KNOWN = re.compile(r"c\d{5}\.(sl|wrel|ori|den|pri|lab|wit|see|nd|ok)|(state|state_marks|marks\.bin)(\.\d+)?|run\.json|stages\.json|pack\.json|" + "|".join(map(re.escape, PLAIN)))
STATES = {"state": 1, "state_marks": 1, "marks.bin": 6}  # without and with the marks of marks.bin; 4-byte numbers in a row
BLOCK = 20_000_000  # of these numbers in one table: those of a whole roll do not fit into one zip file
FINE = 16  # steps per voxel for the points of the sheets
SLOW = 15, 3e6  # seconds, bytes: a download that has not come further in this time gets a new connection


# ---- tables in few bytes
def planes(v):
    """The bytes of a column, all first ones, then all second ones ..."""
    v = np.ascontiguousarray(v)
    return v.view(np.uint8).reshape(len(v), v.dtype.itemsize).T.tobytes()


def column(data, at, n, dtype):
    size = np.dtype(dtype).itemsize
    return np.frombuffer(data, np.uint8, n * size, at).reshape(size, n).T.copy().view(dtype).reshape(n), at + n * size


def ways(v, left):
    """The same column in other words: as it is, as differences, as differences to the column on its left"""
    word = f"i{v.dtype.itemsize}"
    raw = v.view(word)
    yield "raw", raw
    yield "step", np.diff(raw, prepend=raw.dtype.type(0))
    if v.dtype.kind == "f" and np.abs(v).max(initial=0) < 2**24:
        whole = v.astype(np.int32)
        if (whole.astype(np.float32).view(np.int32) == raw).all():
            yield "count", np.diff(whole, prepend=np.int32(0))
    if left is not None:
        yield "left", raw - left.view(word)


def write_table(a):
    """bytes of an array with a few columns; the shortest way for each column, by its first rows"""
    how, parts = [], []
    for i in range(a.shape[1]):
        v = np.ascontiguousarray(a[:, i])
        tries = dict(ways(v, np.ascontiguousarray(a[:, i - 1]) if i else None))
        best = min(tries, key=lambda k: len(zlib.compress(planes(tries[k][:60000]), 1)))
        how.append(best)
        parts.append(planes(tries[best]))
    head = json.dumps(dict(type=a.dtype.str, shape=a.shape, how=how)).encode()
    return zlib.compress(len(head).to_bytes(4, "little") + head + b"".join(parts), 6)


def read_table(data):
    data = zlib.decompress(data)
    size = int.from_bytes(data[:4], "little")
    head, at = json.loads(data[4 : 4 + size]), 4 + size
    a = np.empty(head["shape"], head["type"])
    word = f"i{a.dtype.itemsize}"
    for i, how in enumerate(head["how"]):
        v, at = column(data, at, len(a), word)
        if how in ("step", "count"):
            v = np.cumsum(v, dtype=v.dtype)
        elif how == "left":
            v = v + a[:, i - 1].copy().view(word)
        a[:, i] = v.astype(np.float32) if how == "count" else v.view(a.dtype)
    return a


def write_points(a):
    """The points of the sheets (.nd): places to 1/16 voxel, directions to 1/127, all in 14 bytes before the compression"""
    low = np.floor(a[:, :3].min(0)) if len(a) else np.zeros(3)
    place = np.round((a[:, :3] - low) * FINE)
    if len(a) and place.max() > 65535:
        raise SystemExit("a chunk is wider than 4,096 voxels")
    sheet = a[:, 6].astype(np.int32)
    parts = [planes(place[:, i].astype(np.uint16)) for i in range(3)]
    parts += [np.round(a[:, 3 + i] * 127).astype(np.int8).tobytes() for i in range(3)]
    parts += [planes(np.diff(sheet, prepend=np.int32(0))), np.round(np.clip(a[:, 7], 0, 1) * 255).astype(np.uint8).tobytes()]
    return zlib.compress(len(a).to_bytes(8, "little") + low.astype("<f8").tobytes() + b"".join(parts), 4)


def read_points(data):
    data = zlib.decompress(data)
    n, low, at = int.from_bytes(data[:8], "little"), np.frombuffer(data, "<f8", 3, 8), 32
    a = np.empty((n, 8), np.float32)
    for i in range(3):
        v, at = column(data, at, n, np.uint16)
        a[:, i] = v / FINE + low[i]
    for i in range(3):
        v, at = column(data, at, n, np.int8)
        a[:, 3 + i] = v / 127
    v, at = column(data, at, n, np.int32)
    a[:, 6] = np.cumsum(v)
    a[:, 7] = column(data, at, n, np.uint8)[0] / 255
    return a


# ---- a run as a list of files
def rules():
    """What the state of a solve depends on besides its files"""
    with open(HERE + "/tl_cost.h", "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def state(run, about):
    """The state from which a live session goes on, or None"""
    for name, value in about.get("settings", {}).items():
        os.environ[name] = str(value)
    return tl_parts.begin(run)


def contents(run, points):
    """Name and packed bytes of every file, one after the other. First what a solve does not change, chunk by chunk, then the numbers,
    marks and states: after more marks only the last zip files are new ones"""
    with open(run + "/run.json") as f:
        about = json.load(f)
    about.pop("cut_from", None)
    voices = {".wit": about.get("witnesses") or {}, ".see": about.get("beside") or {}}  # heard, and only looked at
    for other in [q for some in voices.values() for q in some.values()]:
        other.pop("folder", None)  # a path on this computer
    for c in about["chunks"]:
        for end, (kind, wide) in TABLES.items():
            if end != ".lab" and os.path.exists(f"{run}/{c}{end}"):
                yield c + end, write_table(np.fromfile(f"{run}/{c}{end}", kind).reshape(-1, wide))
        for end, some in voices.items():
            if some and os.path.exists(f"{run}/{c}{end}"):
                yield c + end, write_table(np.fromfile(f"{run}/{c}{end}", "i2").reshape(-1, 2 * len(some)))
        if points and os.path.exists(f"{run}/{c}.nd"):
            yield c + ".nd", write_points(np.fromfile(f"{run}/{c}.nd", np.float32).reshape(-1, 8))
        if os.path.exists(f"{run}/{c}.ok"):
            with open(f"{run}/{c}.ok", "rb") as f:
                yield c + ".ok", zlib.compress(f.read())
    for c in about["chunks"]:
        if os.path.exists(f"{run}/{c}.lab"):
            kind, wide = TABLES[".lab"]
            yield c + ".lab", write_table(np.fromfile(f"{run}/{c}.lab", kind).reshape(-1, wide))
    yield "run.json", zlib.compress(json.dumps(about).encode())
    if os.path.exists(run + "/stages.json"):
        with open(run + "/stages.json") as f:
            stages = {k: v for k, v in json.load(f).items() if k not in ("surfaces", "eval", "live")}
        stages = {k: {x: y for x, y in v.items() if x not in ("command", "wrote")} | ({} if k == "request" else {"wrote": ""}) for k, v in stages.items()}
        yield "stages.json", zlib.compress(json.dumps(stages).encode())
    for name in PLAIN:
        if os.path.exists(f"{run}/{name}") and (points or name != "marks_points.npy"):  # only the surfaces go through them
            with open(f"{run}/{name}", "rb") as f:
                yield name, zlib.compress(f.read(), 6)
    for file in (run + "/marks.bin", state(run, about)):
        if file and os.path.exists(file):
            name = os.path.basename(file)
            whole, rows = np.fromfile(file, "i4").reshape(-1, STATES[name]), BLOCK // STATES[name]
            for k in range(max(1, -(-len(whole) // rows))):
                yield name + (f".{k}" if k else ""), write_table(whole[k * rows : (k + 1) * rows])


def pack(run, name, points=True, mb=95):
    """Writes NAME_1.zip, NAME_2.zip ... ; answers their names"""
    stem, files, held, box = name[:-4] if name.endswith(".zip") else name, [], [], None
    for file, data in contents(run, points):
        if box is None or box.fp.tell() + len(data) + 300 * (len(held) + 2) > mb * 1e6:  # the zip has a list of its files, too
            if box:
                box.close()
            files.append(f"{stem}_{len(files) + 1}.zip")
            box = zipfile.ZipFile(files[-1], "w", zipfile.ZIP_STORED)
        box.writestr(zipfile.ZipInfo(file, (2026, 1, 1, 0, 0, 0)), data)  # the same bytes for the same run
        held.append(file)
    box.writestr(zipfile.ZipInfo("pack.json", (2026, 1, 1, 0, 0, 0)), json.dumps(dict(files=held, rules=rules(), parts=len(files))))
    box.close()
    if len(files) == 1:
        os.replace(files[0], stem + ".zip")
        files = [stem + ".zip"]
    return files


def fetch(url, folder):
    """Downloads a file; answers where it lies. A connection that breaks off or hardly moves is given up, and a new one goes on from there"""
    name, got, told, size, slow, broken = os.path.join(folder, os.path.basename(url.split("?")[0])), 0, 0, None, 0, 0
    with open(name, "wb") as f:
        while size is None or got < size:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={got}-"} if got else {}), timeout=30) as r:
                    if got and r.status != 206:  # this server cannot go on in the middle
                        got = told = f.seek(0)
                        f.truncate()
                    size, since, had = got + int(r.headers.get("Content-Length") or 0), time.time(), got
                    while block := r.read(1 << 16):
                        f.write(block)
                        got += len(block)
                        if got - told > 20e6:
                            told = got
                            print(f"  {os.path.basename(name)}: {got / 1e6:.0f} of {size / 1e6:.0f} MB", flush=True)
                        if time.time() - since > SLOW[0]:
                            if got - had < SLOW[1] and slow < 4:  # after that it is the line of this computer
                                slow += 1
                                break
                            since, had = time.time(), got
                    else:
                        if got < size:
                            raise OSError("the connection broke off")
            except OSError as e:
                broken += 1
                if broken > 4 or isinstance(e, urllib.error.HTTPError) and e.code < 500:
                    raise SystemExit(f"{url} could not be downloaded: {e}") from None
                time.sleep(broken)
    return name


def unpack(run, names):
    """Makes the run folder again, of files here or on a server; answers whether its state can be used"""
    if any(name.startswith(("http://", "https://")) for name in names):
        with tempfile.TemporaryDirectory(prefix="pack_", dir=os.path.dirname(os.path.abspath(run))) as folder:
            return unpack(run, [fetch(name, folder) if name.startswith("http") else name for name in names])
    for name in names:
        if not zipfile.is_zipfile(name):
            raise SystemExit(f"{name} is not a zip file" if os.path.exists(name) else f"{name} is not there")
    os.makedirs(run + "/live", exist_ok=True)
    if os.path.exists(run + "/run.json"):
        raise SystemExit(f"{run} holds a run already; use another folder")
    found, about = set(), None
    for name in names:
        with zipfile.ZipFile(name) as box:
            for item in box.infolist():
                file = item.filename
                if not KNOWN.fullmatch(file):
                    raise SystemExit(f"{name} holds {file}, which is not a file of a run")
                data = box.read(item)
                if file == "pack.json":
                    about = json.loads(data)
                    continue
                end = os.path.splitext(file)[1]
                if end == ".nd":
                    data = read_points(data).tobytes()
                elif file in STATES or end[1:].isdigit() or end in TABLES or end in (".wit", ".see"):
                    data = read_table(data).tobytes()
                else:
                    data = zlib.decompress(data)
                part = file if file != "run.json" else "run.json.part"  # the last one: without it the folder is not a run
                with open(f"{run}/{part}", "wb") as f:
                    f.write(data)
                found.add(file)
        print(f"  {os.path.basename(name)}", flush=True)
    missing = "the last one" if about is None else ", ".join(sorted(set(about["files"]) - found)[:3])
    if missing:
        raise SystemExit(f"a part of the pack is missing ({missing}): name all its zip files")
    for name in STATES:  # the later tables of a long one
        with open(f"{run}/{name}", "ab") if name in found else contextlib.nullcontext() as f:
            for part in sorted((n for n in found if re.fullmatch(re.escape(name) + r"\.\d+", n)), key=lambda n: int(n.rsplit(".", 1)[1])):
                with open(f"{run}/{part}", "rb") as more:
                    shutil.copyfileobj(more, f)
                os.remove(f"{run}/{part}")
    os.replace(run + "/run.json.part", run + "/run.json")
    if {"marks.bin", "marks_points.npy"} <= found:  # the files of these marks are not here; a later session adds its own (tl_marks.py)
        os.replace(run + "/marks_points.npy", run + "/marks_points_packed.npy")
        os.link(run + "/marks_points_packed.npy", run + "/marks_points.npy")
    name = next((n for n in ("state", "state_marks") if n in found), None)
    if name and about["rules"] != rules():  # this program weighs the links in another way than the one that packed the run
        os.remove(f"{run}/{name}")
        name = None
    if name:
        with open(run + "/run.json") as f:
            for key, value in json.load(f).get("settings", {}).items():
                os.environ[key] = str(value)
        tl_parts.keep(run, name)
    return name is not None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("zip", nargs="+")
    ap.add_argument("--open", action="store_true", help="make the run folder of the zip files")
    ap.add_argument("--planes", help="A:B, only these planes of the surface level")
    ap.add_argument("--no-points", action="store_true", help="without the points that the surfaces need")
    ap.add_argument("--mb", type=float, default=95, help="size of one zip file at most (GitHub takes 100)")
    a = ap.parse_args()
    if a.open:
        ready = unpack(a.run, a.zip)
        size = sum(os.path.getsize(f"{a.run}/{f}") for f in os.listdir(a.run)) / 1e9
        return print(f"{a.run}: {size:.1f} GB. " + ("Correct it: turnlinks.py live " + a.run if ready else "It has to be numbered again first: turnlinks.py run CONFIG " + a.run + " --stages label --redo"))
    if len(a.zip) > 1:
        ap.error("one name for the zip files")
    if not os.path.exists(a.run + "/solve.json"):
        sys.exit(f"{a.run} is not a finished run")
    slab = None
    if a.planes:
        slab = tempfile.mkdtemp(prefix="slab_", dir=os.path.dirname(os.path.abspath(a.zip[0])))
        print("  planes %d to %d" % tl_cut.cut(a.run, slab, *map(int, a.planes.split(":"))), flush=True)
    try:
        run = slab or a.run
        with open(run + "/run.json") as f:
            about = json.load(f)
        if state(run, about) is None:
            print("  solving it in one piece, for the state", flush=True)
            code = subprocess.call([sys.executable, HERE + "/tl_parts.py", run], env=dict(os.environ, INIT=os.path.abspath(a.run)))
            if code:
                sys.exit("the solve did not end")
        files = pack(run, a.zip[0], not a.no_points, a.mb)
    finally:
        if slab:
            shutil.rmtree(slab, ignore_errors=True)
    for f in files:
        print(f"{f}: {os.path.getsize(f) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
