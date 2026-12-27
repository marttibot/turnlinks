#!/usr/bin/env python3
"""From the surfaces of a run to a page that can be read: all turns laid flat, the papyrus, and the writing on it.
Part of TurnLinks, MIT licence.

usage: python3 turnlinks.py page OUT [PAGE] [--ink VOLUME.zarr/LEVEL | --reader NAME] [--top high|low] [--turns A:B]
                                 [--z A:B] [--procs 2] [--title TEXT] [--note TEXT] [--outline OUTLINE.json]

OUT        folder of a run (turnlinks.py run) with its surfaces stage done
PAGE       gets index.html with its pictures, and work/ with the steps on the way (default: OUT/page)
--ink      a 3D ink prediction of the scan; default: the one that the configuration names ("ink")
--reader   or a network that looks for ink in the CT itself along the surfaces, for scans with voxels of 8 to 10 um
           (read_ink.py): reader-v4, reader-v3, argus-v3, ink-9um, or a file with weights
--top      where the top of the page lies in the scan, at high or at low z; default: the configuration ("page"), else the turning
           sense: high if the sheet runs clockwise outward
--turns    from:to+1; only the strips that begin in this range
--z        heights for --reader, in voxels of the scan
--outline  lines that a button of the page shows on the sheet: what another unrolling leaves out (left_out.py)

1. flatten.py       lays the joined turns flat without stretching them                                  PAGE/work/flat
2. unroll_volume.py reads the CT along them: the papyrus with its fibres                                PAGE/work/ct
3. unroll_volume.py or read_ink.py: the writing                                                         PAGE/work/ink
4. roll.py          sets all turns side by side, as one long sheet                                      PAGE/index.html

Without an ink prediction and without a reader the page shows the papyrus alone. The same command goes on after an
interruption; steps that are done are not repeated.
"""

import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vesdata
from vz import BUCKET

MIDDLE = 15  # um from our surfaces, which lie on the inner side of the sheet like the m7 prediction, out to the middle of the papyrus
LARGE = 8000  # cm2 of pictures that are made at the same time; they need about 8 MB of memory per 100 cm2


def address(volume):
    """A folder or an address as it is; everything else lies in the open-data bucket."""
    return volume if "://" in volume or os.path.exists(volume) else BUCKET + volume


def groups(flat, turns):
    """Ranges of turns whose pictures fit into the memory together."""
    first, last = map(int, turns.split(":")) if turns else (-(10**6), 10**6)
    out, size = [], 0.0
    for f in sorted(glob.glob(flat + "/strips/*/meta.json"), key=lambda f: int(f.split("/")[-2][1:5])):
        turn = int(f.split("/")[-2][1:5])
        if not first <= turn < last:
            continue
        with open(f) as g:
            size += sum(json.load(g)["area_cm2_by_support"].values())
        if not out or size > LARGE:
            out, size = out + [[turn, turn + 1]], 0.0
        out[-1][1] = turn + 1
    return [f"{a}:{b}" for a, b in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("page", nargs="?")
    ap.add_argument("--ink")
    ap.add_argument("--reader")
    ap.add_argument("--top", choices=["high", "low"])
    ap.add_argument("--turns")
    ap.add_argument("--z")
    ap.add_argument("--procs", type=int, default=min(2, os.cpu_count()))
    ap.add_argument("--title")
    ap.add_argument("--note", default="")
    ap.add_argument("--outline")
    a = ap.parse_args()
    with open(a.out + "/run.json") as f:
        run = json.load(f)
    top = a.top or run.get("page") or {1: "high", -1: "low"}.get(run.get("chirality"))  # a roll is read from its outer end, on its inner side
    if not top:
        sys.exit("say with --top high or --top low where the top of the page lies in the scan")
    if a.reader and not 8 <= vesdata.voxel_um(run) <= 10:  # said before hours of work
        sys.exit(f"the readers want voxels of 8 to 10 um; this scan has {vesdata.voxel_um(run)}")
    if a.reader and not importlib.util.find_spec("torch"):
        sys.exit("--reader needs PyTorch: pip install torch --index-url https://download.pytorch.org/whl/cpu")
    surfaces = a.out + "/surfaces"
    if not glob.glob(surfaces + "/strips/w*"):
        sys.exit(f"no strips in {surfaces}: the surfaces stage has to run first")
    page = a.page or a.out + "/page"
    work = page + "/work"
    os.makedirs(work, exist_ok=True)
    made = max(map(os.path.getmtime, glob.glob(surfaces + "/strips/w*/meta.json")))  # newer surfaces: everything again

    def step(name, *command):
        mark, now = f"{work}/{name.replace(' ', '_').replace(':', '_')}.done", json.dumps([made, *command])
        if os.path.exists(mark):
            with open(mark) as f:
                if f.read() == now:
                    return
        if name == "flat":  # all pictures belong to the surfaces before
            for old in ("flat", "ct", "ink"):
                shutil.rmtree(f"{work}/{old}", ignore_errors=True)
            for old in glob.glob(work + "/*.done"):
                os.remove(old)
        print(f"[{name}]", flush=True)
        if subprocess.call([sys.executable, *command]):
            sys.exit(f"{name} failed; the same command goes on from here")
        with open(mark, "w") as f:
            f.write(now)

    step("flat", f"{HERE}/flatten.py", surfaces, work + "/flat", "--strips")
    with open(glob.glob(work + "/flat/strips/*/meta.json")[0]) as f:
        um = json.load(f)["voxel_size_um"]
    ct = address(run["ct"])
    level = next(n for n in range(6) if um * 2**n > 14)  # about 0.02 mm are enough for the picture of the papyrus
    for turns in groups(work + "/flat", a.turns):
        step(f"papyrus {turns}", f"{HERE}/unroll_volume.py", work + "/flat", f"{ct}/{level}", work + "/ct", "--um", f"{um * 2**level:.4g}",
             f"--depth={MIDDLE - 20}:{MIDDLE + 20}", "--mean", "--strips", "--page", top, "--turns=" + turns)  # fmt: skip
    ink = None if a.reader else a.ink or run.get("ink")
    pictures = work + (f"/ink_{os.path.basename(a.reader)}_{top}_{made:.0f}" if a.reader else "/ink")  # tiles of one reader only
    if a.reader:
        more = ["--turns=" + a.turns] * bool(a.turns) + ["--z", a.z] * bool(a.z)
        step(f"reading {a.reader.split('/')[-1]} {a.turns or 'all'} {a.z or ''}".strip(), "-W", "ignore", f"{HERE}/read_ink.py", work + "/flat", ct + "/0", a.reader,
             pictures, "--page", top, "--strips", "--um", str(um), "--procs", str(a.procs), *more)  # fmt: skip
    elif ink:
        ink = address(ink)
        times = round(vesdata.Array(ct + "/0").shape[0] / vesdata.Array(ink).shape[0])  # the pyramid level that it was made on
        for turns in groups(work + "/flat", a.turns):
            step(f"ink {turns}", f"{HERE}/unroll_volume.py", work + "/flat", ink, pictures, "--um", f"{um * times:.4g}",
                 f"--depth={MIDDLE - 60}:{MIDDLE + 20}", "--strips", "--page", top, "--turns=" + turns)  # fmt: skip
    with_ink = ["--ink", pictures] * bool(ink or a.reader) + ["--ink-range", "105:200"] * bool(a.reader)
    title = ["--title", a.title] * bool(a.title) + ["--outline", a.outline] * bool(a.outline)
    sys.exit(subprocess.call([sys.executable, f"{HERE}/roll.py", work + "/flat", page, "--ct", work + "/ct", *with_ink, "--page", top, "--note", a.note, *title]))


if __name__ == "__main__":
    main()
