#!/usr/bin/env python3
"""Stage "evidence": fibre patterns from the CT and sheet counts from a spacing field, for the links of a finished
sheetlet stage.  Part of TurnLinks, MIT licence.

usage: tl_evidence.py RUN --ct URL --ct-level N [--sp URL] [--mass AIR,SHEET] [--sp-unit 1] [--threads N] [--kappa 1]
                      [--apart 1] [--keep] [--tmp DIR]

RUN needs run.json, solve.cfg and, per chunk, .sl .rel .hg (tl_run.py with HG=1); .ori is made by tl_orient.py first if
it is missing. Writes per chunk .wrel (weighted relations) and .den (sheet counts; with --mass also .mas, the count by
mass alone), and removes the large .hg file when done unless --keep is given. Finished chunks are skipped.
--ct   Zarr group of the CT, any store that vesdata.py reads. Level N must have the voxel grid of the surface level.
--sp   Zarr array of the sheet spacing (uint8, 8 / sheets per voxel) on the same grid; leave it out when there is none.
--mass counts the sheets also by the papyrus between them (tl_mass): CT value of the gaps inside the roll, and mass of
       one sheet (CT value above air x voxels). With --sp too, the count is the mean of both.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata as V
from tl_weights import rate


def save_box(array, box, file, points, reach=48):
    """Voxels around some points as a raw uint8 file with the shape of the box z0, z1, y0, y1, x0, x1. Only the Zarr
    chunks within `reach` voxels of a point are read; all other voxels stay 0 and take no disk space."""
    if array.dtype != np.uint8:
        sys.exit(f"{array.url} has values of type {array.dtype}; TurnLinks needs 8 bits per voxel (uint8)")
    z0, z1, y0, y1, x0, x1 = box
    out = np.memmap(file, np.uint8, "w+", shape=(z1 - z0, y1 - y0, x1 - x0))
    size = np.array(array.chunks)
    limits = -(-np.array(array.shape) // size)
    need = set()
    for d in np.stack(np.meshgrid(*[[-reach, 0, reach]] * 3, indexing="ij"), -1).reshape(-1, 3):
        need.update(map(tuple, np.unique(np.floor((points + d) / size).astype(int), axis=0)))
    need = sorted(i for i in need if all(0 <= v < n for v, n in zip(i, limits)))
    if array.sharded:
        per_shard = [m // n for m, n in zip(array.outer, array.chunks)]
        for shard in sorted({tuple(v // n for v, n in zip(i, per_shard)) for i in need}):
            array.shard_index(shard)

    def copy(i):
        voxels = array.chunk(i)
        if voxels is None:
            return
        lo = [max(q, k * n) for q, k, n in zip((z0, y0, x0), i, size)]
        hi = [min(q, (k + 1) * n, m) for q, k, n, m in zip((z1, y1, x1), i, size, array.shape)]
        if all(p < q for p, q in zip(lo, hi)):
            there = tuple(slice(p - o, q - o) for p, q, o in zip(lo, hi, (z0, y0, x0)))
            out[there] = voxels[tuple(slice(p - k * n, q - k * n) for p, q, k, n in zip(lo, hi, i, size))]

    for k in range(0, len(need), 96):
        with ThreadPoolExecutor(12) as ex:
            list(ex.map(copy, need[k : k + 96]))
        out.flush()


def beyond_core(counts, sheetlets, info):
    """Leaves out the counts near the core line, closer than "count_beyond" voxels of the configuration: crumbs that lie
    in the core weigh too."""
    if info.get("count_beyond"):
        core = np.array([[c[0], c[-2], c[-1]] for c in info["core"]], float)
        z, y, x = sheetlets[:, 2:5].T
        away = np.hypot(x - np.interp(z, core[:, 0], core[:, 1]), y - np.interp(z, core[:, 0], core[:, 2]))
        counts = np.where(away < info["count_beyond"], np.nan, counts)
    return counts


def write_counts(prefix, counts):
    """The .den file comes last and tells that a chunk is finished: it gets its name when it is complete."""
    np.where(np.isnan(counts), -1, counts).astype(np.float32).tofile(prefix + ".den.part")
    os.replace(prefix + ".den.part", prefix + ".den")


def sheet_counts(prefix, program, *args, env):
    """Runs tl_mass or tl_density. Returns the counts that it wrote, NaN = unknown, and its report."""
    report = call(program, prefix, *args, env=env)
    n = np.fromfile(prefix + ".den", np.float32)
    return np.where(n < 0, np.nan, n), report.strip().split(", ")[1:]


def call(program, *args, env):
    """Runs one of the C++ programs; returns what it reports."""
    p = subprocess.run([os.path.join(HERE, program), *args], env=env, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        sys.exit(p.stderr)
    return p.stderr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--ct", required=True)
    ap.add_argument("--ct-level", type=int, default=1)
    ap.add_argument("--sp")
    ap.add_argument("--mass", metavar="AIR,SHEET")
    ap.add_argument("--sp-unit", type=float, default=1, help="spacings of the field per sheet, for the mean with --mass")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--kappa", type=float, default=1, help="weight of the fibre evidence")
    ap.add_argument("--apart", type=float, default=1, help="weight of relations without shared points")
    ap.add_argument("--keep", action="store_true", help="keep the .hg files")
    ap.add_argument("--tmp", help="folder for the CT box of a chunk (default: RUN)")
    a = ap.parse_args()
    t0 = time.time()
    with open(a.run + "/run.json") as f:
        info = json.load(f)
    chunks = info["chunks"]
    env, tmp = dict(os.environ, OMP_NUM_THREADS=str(a.threads)), a.tmp or a.run
    if not all(os.path.exists(f"{a.run}/{c}.ori") for c in chunks):
        one_thread = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        subprocess.run(
            [sys.executable, HERE + "/tl_orient.py", a.run, "--procs", str(a.threads)], env=one_thread, check=True
        )
    ct = V.level(a.ct, a.ct_level, threads=16)
    spacing = V.Array(a.sp, threads=16) if a.sp else None
    for n, c in enumerate(chunks):
        p = f"{a.run}/{c}"
        if os.path.exists(p + ".wrel") and (not (a.sp or a.mass) or os.path.exists(p + ".den")):
            continue
        sheetlets = np.fromfile(p + ".sl", np.float32).reshape(-1, 14)
        if len(sheetlets) < 2:
            open(p + ".wrel", "wb").close()
            continue
        centres = sheetlets[:, 2:5]
        lo, hi = np.floor(centres.min(0) - 72).astype(int), np.ceil(centres.max(0) + 72).astype(int)
        box = [int(v) for q in zip(lo, hi) for v in q]
        dims = [str(v) for v in (*(hi - lo), *lo)]
        raw = os.path.join(tmp, f"box_{os.getpid()}.raw")
        t1, report = time.time(), []
        save_box(ct, box, raw, centres)
        t2 = time.time()
        call("tl_texture", p, raw, *dims, p + ".tex", env=env)
        if a.mass:
            mass, report = sheet_counts(p, "tl_mass", raw, *dims, *a.mass.split(",", 1), env=env)
            os.replace(p + ".den", p + ".mas")  # the .den file comes last, it tells that a chunk is finished
            mass = beyond_core(mass, sheetlets, info)
        os.remove(raw)
        records, counts = rate(p, p + ".tex", a.kappa, a.apart)
        records.tofile(p + ".wrel.part")
        os.replace(p + ".wrel.part", p + ".wrel")
        os.remove(p + ".tex")
        t3 = time.time()
        if spacing is not None:
            save_box(spacing, box, raw, centres, 32)
            field, more = sheet_counts(p, "tl_density", raw, *dims, env=env)
            os.remove(raw)
            if a.mass:
                both = np.where(np.isnan(field), mass, np.where(np.isnan(mass), field / a.sp_unit, 0))
                both = np.where(np.isnan(field + mass), both, (mass + field / a.sp_unit) / 2)
                write_counts(p, both)
            report += more
        elif a.mass:
            write_counts(p, mass)
        if not a.keep:
            os.remove(p + ".hg")
        print(
            f"  {c} ({n + 1}/{len(chunks)}) relations {counts['relations']} kept {counts['kept']} "
            f"added {counts['added']} {' '.join(report)} | read {t2 - t1:.0f}s fibres {t3 - t2:.0f}s "
            f"count {time.time() - t3:.0f}s total {time.time() - t0:.0f}s",
            flush=True,
        )
    if a.mass and spacing is None and "sheet_by_place" in info:
        import tl_place

        tl_place.count(a.run, info)


if __name__ == "__main__":
    main()
