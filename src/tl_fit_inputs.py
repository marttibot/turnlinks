#!/usr/bin/env python3
"""What the team's spiral fit needs for a new scroll, from a finished run, in one folder.  Part of TurnLinks, MIT licence.

usage: tl_fit_inputs.py RUN FOLDER [--surfaces DIR] [--level N] [--volume-uuid ID] [--offline] [more options of tl_rays.py]

The spiral fit of the Vesuvius Challenge team (villa, spiral-fitting) has to be told facts about a scroll that so far come
from people or from an earlier fit: in which direction the sheet turns, how many windings there are, where the roll ends,
how many windings lie between two points. This program writes them from the turn numbers of a run:

  spiral-inputs.json       input manifest: turning sense, number of windings, voxel size, shape, paths of the files below
  umbilicus.json           axis of the roll: the middle of the innermost sheet
  outer_shell/             the outermost sheet as one closed surface (tifxyz)
  patches/                 pieces of the closed turns where a sheet was detected (tifxyz, tl_patches.py): every point of a patch
                           lies on the same winding
  winding_inference/       rays with sheet counts, in place of those of the neural winding model (tl_rays.py)
  relative_windings.json   points with relative windings (tl_constraints.py)
  lasagna/*.lasagna.json   manifest of the public surface normals of this scan, if there are any
  fit-config.json          settings that a new scroll needs: level, height, first winding
  run_fit.sh               the commands: fetch the normals, fill the object store, fit

--surfaces     the closed turns (default: RUN/surfaces); without them there are no patches
--level        pyramid level of the scan that the fit runs on, "fit_volume_level" (default: the one nearest to 9.6 um)
--volume-uuid  id of the scan in your object store (default: its number in the open-data catalogue)
--offline      ask no server; leaves out the shape of the scan and the normals

The rays are in voxels of --level, everything else in voxels of the full scan, as the fit expects it. The commands follow the
README of spiral-fitting of December 2026. What of it has gone through the fitter so far: docs/FIT.md.
"""

import argparse
import json
import os
import re
import shlex
import subprocess
import sys

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter1d, median_filter
from scipy.spatial import cKDTree

import tl_rays
import vesdata

HERE = os.path.dirname(os.path.abspath(__file__))
S3 = "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/"
FILES = ("spiral-inputs.json", "umbilicus.json", "outer_shell", "patches", "winding_inference", "relative_windings.json", "lasagna")
ANGLES, LAYER = 360, 24.0  # cells of the shell: 1 degree, 24 planes of the run


def pieces(run, chunks, conf=500):
    """Position, turn and confidence of the numbered sheet pieces, chunk by chunk, each piece once."""
    starts = [int(c[1:]) for c in chunks]
    for c in chunks:
        s = np.fromfile(f"{run}/{c}.sl", np.float32).reshape(-1, 14)
        lab = np.fromfile(f"{run}/{c}.lab", np.int32).reshape(-1, 4)
        k = (lab[:, 2] >= conf) & (s[:, 0] < min((n for n in starts if n > int(c[1:])), default=np.inf))
        yield s[k, 2:5], lab[k, 0]


def count_windings(run, chunks, core):
    """First and last turn that hold a twentieth of what a usual turn holds, and the number of windings for the fit. That
    one is larger: the fit counts from the axis, so the empty core has windings as well. How many of them is told by one of
    the first turns, which must be as long as its winding, a circle, is in the fit."""
    n, some = {}, {}
    for p, turn in pieces(run, chunks):
        for t, k in zip(*np.unique(turn, return_counts=True)):
            n[int(t)] = n.get(int(t), 0) + int(k)
        k = np.arange(0, len(p), 40)
        for t in np.unique(turn[k]):
            some.setdefault(int(t), []).append(p[k][turn[k] == t])
    usual = np.median([v for v in n.values() if v > max(n.values()) / 20])
    there = [t for t, v in n.items() if v >= usual / 20]
    first, last = min(there), max(there)
    # distance of a turn from the innermost sheet, which is a point or a slit
    slit, line = [], []
    for row in core:
        q = row[1:].reshape(-1, 2)
        slit.append(np.linalg.norm(q[:, None] - q[None], axis=2).max())
        for a, b in zip(q[:-1], q[1:]) if len(q) > 1 else [(q[0], q[0])]:
            for e in np.linspace(0, 1, 5 if len(q) > 1 else 1):
                line.append([row[0], *(a + e * (b - a))[::-1]])
    tree = cKDTree(np.array(line) * [0.2, 1, 1])

    def off(t):
        while t < last and len(np.concatenate(some.get(t, [np.zeros((0, 3))]))) < 5:
            t += 1
        return t, float(np.median(tree.query(np.concatenate(some[t]) * [0.2, 1, 1])[0]))

    near, r = off(first + 2)
    far, r_far = off(near + min(25, max(3, (last - near) // 2)))
    spacing = max((r_far - r) / max(far - near, 1), 1.0)
    own = (np.median(slit) / np.pi + r) / spacing  # length of this turn / (2 pi x spacing)
    return first, last, max(last - first + 1, round(own + last - near + 0.5))


def outer_shell(run, chunks, axis, z0, z1):
    """Distance of the outermost sheet from the axis, by layers and angles; holes are filled, stray pieces left out."""
    rows = int(np.ceil((z1 - z0) / LAYER))
    far = np.zeros((rows, ANGLES))
    for p, _ in pieces(run, chunks):
        x, y = p[:, 2] - np.interp(p[:, 0], axis[:, 0], axis[:, 1]), p[:, 1] - np.interp(p[:, 0], axis[:, 0], axis[:, 2])
        r = np.hypot(x, y)
        cell = np.clip((p[:, 0] - z0) // LAYER, 0, rows - 1).astype(int) * ANGLES
        cell += (np.arctan2(y, x) / (2 * np.pi) % 1 * ANGLES).astype(int) % ANGLES
        o = np.lexsort((-r, cell))
        cell, r = cell[o], r[o]
        first = np.flatnonzero(np.r_[True, np.diff(cell) != 0])
        for skip in (2, 1, 0):  # the outermost piece that has two more within a millimetre or so on its inner side
            i = first + skip
            i, home = i[i < len(r)], first[i < len(r)]
            j = np.minimum(i + 2, len(r) - 1)
            ok = (cell[i] == cell[home]) & (cell[j] == cell[home]) & (r[i] - r[j] < 60)
            at = np.unravel_index(cell[home][ok], far.shape)
            far[at] = np.maximum(far[at], r[i][ok])
    if not far.any():
        sys.exit("no numbered sheets, no shell")
    beside = int(np.ceil(16 / (np.median(far[far > 0]) * 2 * np.pi / ANGLES)))  # pieces of a sheet lie 16 voxels apart
    far = maximum_filter1d(far, 2 * beside + 1, axis=1, mode="wrap")
    wide = np.concatenate([far] * 3, 1)
    near = distance_transform_edt(wide == 0, return_distances=False, return_indices=True, sampling=(4, 1))
    wide = median_filter(wide[tuple(near)], (3, 7), mode="nearest")
    return gaussian_filter(wide, (0.7, 1.5), mode="nearest")[:, ANGLES : 2 * ANGLES]


def write_shell(folder, far, axis, z0, z1, size, level, scan):
    """The shell as a tifxyz grid in voxels of the full scan: a row every 5 voxels of the fit, two columns per degree. The
    fit makes a table of distances from it with one entry per voxel of height and half a degree."""
    z = np.arange(z0, z1, 5.0 * 2**level / size)
    a = (np.arange(720) + 0.5) / 720
    row = np.clip((z - z0) / LAYER - 0.5, 0, len(far) - 1)
    column = a * ANGLES - 0.5
    r0, c0 = np.floor(row).astype(int), np.floor(column).astype(int)
    r1, fr, fc = np.minimum(r0 + 1, len(far) - 1), (row - r0)[:, None], (column - c0)[None]
    pick = lambda r, c: far[r][:, c % ANGLES]  # noqa: E731
    r = (pick(r0, c0) * (1 - fc) + pick(r0, c0 + 1) * fc) * (1 - fr) + (pick(r1, c0) * (1 - fc) + pick(r1, c0 + 1) * fc) * fr
    r += 10.0  # a little further out: the outermost sheets are torn, and the numbered pieces must lie inside
    x = np.interp(z, axis[:, 0], axis[:, 1])[:, None] + r * np.cos(2 * np.pi * a)
    y = np.interp(z, axis[:, 0], axis[:, 2])[:, None] + r * np.sin(2 * np.pi * a)
    grid = [((v + 0.5) * size - 0.5).astype(np.float32) for v in (x, y, np.repeat(z[:, None], 720, 1))]
    os.makedirs(folder, exist_ok=True)
    for name, v in zip("xyz", grid):
        tifffile.imwrite(f"{folder}/{name}.tif", v, compression="zlib", predictor=3)
    across = np.median(np.hypot(np.diff(grid[0], axis=1), np.diff(grid[1], axis=1)))
    meta = {
        "format": "tifxyz",
        "type": "seg",
        "uuid": f"turnlinks_outer_shell_{scan}",
        "scale": [round(1 / float(across), 5), round(1 / (5.0 * 2**level), 5)],
        "bbox": [[float(v.min()) for v in grid], [float(v.max()) for v in grid]],
    }
    with open(folder + "/meta.json", "w") as f:
        json.dump(meta, f, indent=2)


def ask(url):
    """Bytes of an address, None if there is no such file. Everything else is an error, after some tries."""
    return vesdata.fetch(url)


def commands(folder, uuid, normals, patches):
    """run_fit.sh"""
    out = [
        "#!/bin/bash",
        "# A spiral fit with the inputs of this folder, after the README of spiral-fitting (December 2026).",
        "# Start it inside villa/spiral-fitting: bash FOLDER/run_fit.sh   If it breaks off, start it again: it goes on from there.",
        "#",
        "# It needs a checkout of https://github.com/ScrollPrize/villa with spiral-fitting installed (uv sync), a GPU (FIT_SPIRAL_DEVICE=cpu: without",
        "# one, slowly), and two programs in the PATH:",
        "#   aws               the AWS command line tool, for the normals (pip install awscli). No account is needed",
        "#   vc_object_ingest  uv sync does not build it. In the folder villa, 4 to 5 minutes; afterwards it is in build/bin:",
        "#     cmake -S vc_object_store -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DVC_OBJECT_STORE_BUILD_TESTS=OFF -DVC_OBJECT_STORE_BUILD_SERVER=OFF",
        "#     cmake --build build --target vc_object_ingest",
        "set -e",
        'HERE=$(cd "$(dirname "$0")" && pwd)',
    ]
    if normals:
        out.append("# surface normals: the two arrays that the fit reads by default, in very many small files (PHerc1203: 6 GB in 254,000 files, 40 minutes)")
        out += [
            f'aws s3 sync --no-sign-request {shlex.quote("s3://vesuvius-challenge-open-data/" + a)} "$HERE/lasagna/"{shlex.quote(b)} --exclude "*" --include ".z*" --include "{level}/*"'
            for a, b, level in normals
        ]
    else:
        out.append('# there are no public normals of this scan: set "input_use_normals": false in fit-config.json, or make them first')
    out += [
        "# the object store: it is filled under another name and renamed when it is complete, because the program takes nothing in a second time",
        'if [ ! -e "$HERE/scroll.vcobj" ]; then',
        '  rm -f "$HERE"/scroll.vcobj.part*',
        '  NS=$(python3 -c "import uuid; print(uuid.uuid5(uuid.NAMESPACE_URL, \'turnlinks/%s\'))")' % uuid,
        "  add() {",
        f'    vc_object_ingest --db "$HERE/scroll.vcobj.part" --author "${{USER:-turnlinks}}" --derive-uuids "$NS" --volume-uuid {uuid} --scale-factor 1 "$@"',
        "  }",
        '  add --point-collections "$HERE/relative_windings.json" # before the surfaces: after them it takes minutes instead of seconds',
        '  add --tag spiral-outer-shell --surface "$HERE/outer_shell"',
    ]
    if patches:
        out += [
            "  shopt -s nullglob",
            '  P=("$HERE"/patches/*/)',
            '  for ((i = 0; i < ${#P[@]}; i += 500)); do',
            '    S=(); for p in "${P[@]:i:500}"; do S+=(--surface "$p"); done',
            '    add --tag turnlinks "${S[@]}"',
            "  done",
        ]
    out += [
        "  # your own verified patches, fibres and annotations: add them here in the same way, before the first start",
        '  mv "$HERE/scroll.vcobj.part" "$HERE/scroll.vcobj"',
        '  rm -f "$HERE"/scroll.vcobj.part*',
        "fi",
        'FIT_SPIRAL_CONFIG_OVERRIDES="$(cat "$HERE/fit-config.json")" \\',
        '  .venv/bin/python fit_spiral.py --inputs "$HERE/spiral-inputs.json" --object-store "$HERE/scroll.vcobj"',
    ]
    with open(folder + "/run_fit.sh", "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("folder")
    ap.add_argument("--surfaces")
    ap.add_argument("--level", type=int)
    ap.add_argument("--volume-uuid")
    ap.add_argument("--offline", action="store_true")
    a, more = ap.parse_known_args()
    with open(a.run + "/run.json") as f:
        info = json.load(f)
    if any(os.path.exists(f"{a.folder}/{n}") for n in FILES):
        if not os.path.exists(a.folder + "/run_fit.sh") and not os.path.exists(a.folder + "/.turnlinks"):
            sys.exit(f"{a.folder} holds inputs of a spiral fit that TurnLinks has not made. Choose another folder.")
        tl_rays.check_folder(a.folder + "/winding_inference", "manifest.json")
    os.makedirs(a.folder, exist_ok=True)
    open(a.folder + "/.turnlinks", "w").close()
    core, _, sense = tl_rays.settings(a.run)
    axis = tl_rays.middle(core)
    um, size = tl_rays.scan(info)
    level = tl_rays.nearest_level(um) if a.level is None else a.level
    scan = os.path.basename(info["ct"]).split("-")[0]
    scroll = info.get("scroll") or info["ct"].split("/")[0]
    z0, z1 = info["z0"], info["z1"]

    dz = f"{min(5.0, max(0.2, (z1 - z0) * um * size / 5000)):g}"  # at least some planes of a small run
    tools = [("tl_rays.py", "winding_inference", ["--level", str(level), *more])]
    tools += [("tl_constraints.py", "relative_windings.json", ["--level", "0", "--dz", dz])]
    surfaces = a.surfaces or a.run + "/surfaces"
    patches = os.path.isdir(surfaces + "/windings")
    if patches:
        tools += [("tl_patches.py", "patches", [])]
    else:
        print(f"patches: none, there are no closed turns in {surfaces}")
    for tool, name, options in tools:
        source = surfaces if name == "patches" else a.run
        out = subprocess.run([sys.executable, f"{HERE}/{tool}", source, f"{a.folder}/{name}", *options], stdout=subprocess.PIPE, text=True)
        if out.returncode and name == "patches":
            patches = False
            continue
        if out.returncode:
            sys.exit(out.returncode)
        print(name + ": " + out.stdout.strip().splitlines()[-1], flush=True)

    first, last, windings = count_windings(a.run, info["chunks"], core)
    write_shell(a.folder + "/outer_shell", outer_shell(a.run, info["chunks"], axis, z0, z1), axis, z0, z1, size, level, scan)
    full = lambda v: round((float(v) + 0.5) * size - 0.5, 1)  # noqa: E731  voxels of the full scan
    points = [{"x": full(x), "y": full(y), "z": full(z)} for z, x, y in axis]
    with open(a.folder + "/umbilicus.json", "w") as f:
        json.dump({"control_points": points, "metadata": {"total_points": len(points)}}, f)
    uuid = a.volume_uuid or scan
    manifest = {
        "schema_version": 1,
        "volume_uuid": uuid,
        "scroll": {
            "name": scroll,
            "voxel_size_um": um,
            "spiral_outward_sense": "CW" if sense > 0 else "ACW",
            "num_windings": windings,
        },
        "umbilicus": {"path": "umbilicus.json"},
        "winding_inference": "winding_inference",
    }
    normals = []
    if not a.offline:
        zarray = ask(f"{S3}{info['ct']}/0/.zarray")
        if zarray:
            manifest["scroll"]["base_shape_zyx"] = json.loads(zarray)["shape"]
        prefix = f"{scroll}/representations/predictions/lasagna/{scan}-lasagna"
        found = re.findall(r"<Key>([^<]*\.lasagna\.json)</Key>", (ask(f"{S3}?list-type=2&prefix={prefix}") or b"").decode())
        if found:
            key = sorted(found)[-1]
            text = ask(S3 + key)
            os.makedirs(a.folder + "/lasagna", exist_ok=True)
            with open(f"{a.folder}/lasagna/{os.path.basename(key)}", "wb") as f:
                f.write(text)
            manifest["lasagna"] = {"manifest": "lasagna/" + os.path.basename(key), "original_url": S3 + key}
            for group in json.loads(text)["groups"].values():
                if set(group["channels"]) & {"nx", "ny"}:
                    path, _, n = group["zarr"].rpartition("/")
                    normals.append((os.path.dirname(key) + "/" + path, path, n))
    with open(a.folder + "/spiral-inputs.json", "w") as f:
        json.dump(manifest, f, indent=2)
    config = {
        "fit_volume_level": level,
        "z_begin": int(np.ceil(z0 * size / 2**level)),
        "z_end": min(int(z1 * size / 2**level), manifest["scroll"].get("base_shape_zyx", [10**9])[0] // 2**level),
        "output_first_winding": 1,
    }
    with open(a.folder + "/fit-config.json", "w") as f:
        json.dump(config, f, indent=2)
    commands(a.folder, uuid, normals, patches)
    print(
        f"spiral-inputs.json: the sheet turns {manifest['scroll']['spiral_outward_sense']} outward; {last - first + 1} turns, "
        f"{windings} windings counted from the axis; fit at level {level} ({um * 2**level:g} um)"
    )
    print("normals: " + ("run_fit.sh fetches them" if normals else "not looked for" if a.offline else "none published for this scan"))


if __name__ == "__main__":
    main()
