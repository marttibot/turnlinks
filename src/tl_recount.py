#!/usr/bin/env python3
"""A second run folder in which the sheets are counted by their mass.  Part of TurnLinks, MIT licence.

usage: tl_recount.py FIRST NEW CONFIG [--threads N]

FIRST is a run whose evidence is done, NEW a folder that does not exist yet. Everything of FIRST stays valid and is linked
into NEW: sheetlets, links, points. Only the count of the sheets between neighbours (.den) is made again, from the CT, with
"air_level" and "sheet_mass" of CONFIG (tl_mass.cpp), and "sheet_by_place" if it has it (tl_place.py). With "spacing_unit" in CONFIG the mean of this count and the count
in FIRST is taken. Then go on with
    python3 turnlinks.py run CONFIG NEW --stages label,surfaces
"""

import argparse
import glob
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata as V
from tl_evidence import beyond_core, save_box, sheet_counts, write_counts

SHARED = ("sl", "rel", "ori", "wrel", "nd", "ok")
FILES = ("solve.cfg", "mask.npz", "afield.npz")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("first")
    ap.add_argument("new")
    ap.add_argument("config")
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    a = ap.parse_args()
    first, new, t0 = os.path.abspath(a.first), os.path.abspath(a.new), time.time()
    with open(a.config) as f:
        cfg = json.load(f)
    if "sheet_mass" not in cfg or "air_level" not in cfg:
        sys.exit(f'{a.config} has no "air_level" and "sheet_mass"; tl_weigh.py measures them')
    with open(first + "/run.json") as f:
        run = json.load(f)
    if new == first or os.path.exists(new + "/run.json") and not os.path.islink(new + "/solve.cfg"):
        sys.exit(f"{a.new} is a run of its own; give a folder that does not exist yet")
    if (cfg["scroll"], cfg["ct"]) != (run["scroll"], run["ct"]):
        sys.exit(f"{a.config} belongs to {cfg['ct']}, but {a.first} to {run['ct']}")
    os.makedirs(new, exist_ok=True)
    for path in glob.glob(first + "/*"):
        name = os.path.basename(path)
        if (name.split(".")[-1] in SHARED or name in FILES) and not os.path.lexists(f"{new}/{name}"):
            os.symlink(os.path.realpath(path), f"{new}/{name}")
    run["settings"] = cfg.get("settings", {})
    run.update({k: cfg[k] for k in ("air_level", "sheet_mass", "sheet_by_place", "count_beyond") if k in cfg})
    with open(new + "/run.json", "w") as f:
        json.dump(run, f)
    url, level, _ = V.sources(cfg)
    ct, env, total, sheets = V.level(url, level, threads=16), dict(os.environ, OMP_NUM_THREADS=str(a.threads)), 0, 0.0
    for c in run["chunks"]:
        p = f"{new}/{c}"
        if os.path.exists(p + ".den"):
            continue
        s = np.fromfile(p + ".sl", np.float32).reshape(-1, 14)
        if len(s) < 2:
            np.full(len(s), -1, np.float32).tofile(p + ".den")
            continue
        lo, hi = np.floor(s[:, 2:5].min(0) - 24).astype(int), np.ceil(s[:, 2:5].max(0) + 24).astype(int)
        raw = new + "/box.raw"
        save_box(ct, [int(v) for q in zip(lo, hi) for v in q], raw, s[:, 2:5], 24)
        size = [str(v) for v in (*(hi - lo), *lo)]
        mass, _ = sheet_counts(p, "tl_mass", raw, *size, str(cfg["air_level"]), str(cfg["sheet_mass"]), env=env)
        os.remove(raw)
        os.replace(p + ".den", p + ".mas")
        mass = beyond_core(mass, s, run)
        if "spacing_unit" in cfg:
            field = np.fromfile(f"{first}/{c}.den", np.float32)
            field = np.where(field < 0, np.nan, field / cfg["spacing_unit"])
            both = np.stack([mass, field])
            some = np.isfinite(both).any(0)
            mass[some] = np.nanmean(both[:, some], 0)
        write_counts(p, mass)
        total, sheets = total + int(np.isfinite(mass).sum()), sheets + float(np.nansum(mass))
        print(f"  {c}: mean count {np.nanmean(mass):.3f}, {time.time() - t0:.0f}s", flush=True)
    if "sheet_by_place" in cfg:
        import tl_place

        tl_place.count(new, run)
    if os.path.exists(first + "/stages.json"):  # all counts are there: turnlinks.py can go on with the numbers
        with open(first + "/stages.json") as f:
            state = {k: v for k, v in json.load(f).items() if k in ("request", "sheets", "orient", "evidence")}
        fixed = {k: v for k, v in cfg.items() if k not in ("chirality", "page", "ink")}  # as in turnlinks.py
        state["request"]["config"] = hashlib.sha256(json.dumps(fixed, sort_keys=True).encode()).hexdigest()[:12]
        with open(new + "/stages.json", "w") as f:
            json.dump(state, f, indent=1)
    print(f"{total} counts, mean {sheets / max(total, 1):.3f}")


if __name__ == "__main__":
    main()
