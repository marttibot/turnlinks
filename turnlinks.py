#!/usr/bin/env python3
"""TurnLinks: turn numbers and surfaces for a scanned scroll with one command.  MIT licence.

usage: python3 turnlinks.py run CONFIG.json OUT [--z0 A] [--z1 B] [--threads N] [--mem GB] [--stages LIST] [--redo]
           [--layers N] [--part-chunks N] [--jobs N]
       python3 turnlinks.py sense CONFIG.json OUT [--blocks 6] [--curve] [--z0 A] [--z1 B] [--threads N]
       python3 turnlinks.py sense OUT [--blocks 6] [--curve] [more options of src/tl_sense.py]
       python3 turnlinks.py page OUT [PAGE] [--ink VOLUME.zarr/LEVEL | --reader reader-v4] [more options of src/make_page.py]
       python3 turnlinks.py live OUT [--planes A:B] [--marks MARKS.json ...] [--watch STORE|FILE.json|FOLDER]
           [more options of src/tl_live.py]
       python3 turnlinks.py marks OUT MARKS [MARKS ...] [--um 9.6] [--rings COUNTED.csv] [--numbers] [more options of src/tl_marks.py]
       python3 turnlinks.py witness OUT NAME=FOLDER [NAME=FOLDER ...] [--um 2.4] [more options of src/tl_witness.py]
       python3 turnlinks.py onto OUT NAME[=FOLDER] [--to FOLDER] [--renumbered FOLDER] [--threads N]
       python3 turnlinks.py constraints OUT constraints.json [--dz MM] [more options of src/tl_constraints.py]
       python3 turnlinks.py rays OUT FOLDER [--level N] [more options of src/tl_rays.py]
       python3 turnlinks.py fit-inputs OUT FOLDER [--level N] [--volume-uuid ID] [--card GB] [more options of src/tl_rays.py]
       python3 turnlinks.py segment OUT Z Y X FOLDER [--um 9.6] [--wide 60] [--high 12]
       python3 turnlinks.py pack OUT NAME.zip [--planes A:B] [--no-points] [more options of src/tl_pack.py]
       python3 turnlinks.py unpack OUT NAME_1.zip [NAME_2.zip ...]      (files, or their addresses: https://...)
       python3 turnlinks.py collect OWNER/REPOSITORY MARKS.json [--scroll NAME]
       python3 turnlinks.py at SCROLL PLACES.csv [--out OUT.csv] [--pairs] [more options of src/tl_at.py]

Stages, in this order (LIST is separated by commas; default: all):
  sheets     surface prediction -> pieces of sheet ("sheetlets") and links       OUT/run.json, OUT/c*.sl .rel .nd .hg
  orient     which side of every sheetlet points outward                         OUT/afield.npz, OUT/c*.ori
  evidence   fibres across every link, number of sheets between neighbours       OUT/c*.wrel .den
  label      one turn number per sheetlet, the proven minimum of one cost        OUT/solve.json, OUT/c*.lab
  surfaces   every turn as a closed surface, tifxyz                              OUT/surfaces/
  eval       the numbers against public reference patches                        OUT/eval_patches.json

All data are read from public servers. The same command goes on after an interruption: finished stages are skipped, and
inside a stage finished chunks and parts are kept. --redo runs label, surfaces or eval again, for example with other
settings (docs/SETTINGS.md); stages that depend on them are then due again. OUT/stages.json keeps time, memory and
commands. The label stage solves the scroll in one piece if that fits into --mem, else in parts that are joined
(src/tl_parts.py). The surfaces stage (src/tl_surfaces.py) also joins every four turns to a strip, for "page".

"page" lays the surfaces of a finished run flat and sets them side by side as one long sheet, with the fibres of the
papyrus and with the writing: from a 3D ink prediction, or read from the CT by a public ink reader, on the CPU.

"live" shows a finished run in the browser, plane by plane, with every sheet in the colour of its number. Where a number is
wrong, click on the sheets one after the other: all numbers follow within milliseconds to a second, and are again the exact
minimum. It also listens to marks that are set in VC3D, and to fibres that are traced there (--watch): STORE is its object store,
a file (project.vcobj) or the address of one that a server keeps (ssh://NAME@HOST:PORT). "Finish" writes the numbers and makes
the surfaces, with --planes only those of some planes, in a run folder of their own, which is quick also for a whole roll
(src/tl_cut.py).

"segment" makes the sheet around one place into a surface for VC3D, within seconds, from the numbers alone. The page of
"live" does the same with the sheet that it shows.

"marks" takes many marks of people at once: lines across the sheets with numbers, points on one sheet, traced fibres with the
links between them, or patches, as VC3D saves them. All numbers are found again with these marks, then the surfaces; not with
--numbers, for example if a live session comes next. With --rings a few fibres whose windings somebody has counted, one number for
each in a table, first put the count of the whole scroll right, wherever it has lost a winding or counted one twice (src/tl_numbered.py).

"witness" lets other unrollings of the same scroll have a say (folders of tifxyz windings, for example the ones that others
have published): where the scan leaves a number open, what they have found there decides. Then all numbers and the surfaces
are made again. With --look they are only looked up.

"onto" lays the closed windings of a run onto the surfaces of one of these unrollings, wherever pieces of sheet say which of its
surfaces belongs to a number. So an unrolling that runs well in its sheets but counts wrongly here and there comes back with the
numbers of this run, and so with every fibre and mark of people. --renumbered FOLDER also gives back its surfaces as they are,
only with other numbers where this run counts differently.

"pack" puts a finished run with its solved state into a few zip files, and "unpack" makes the run folder of them again. So
one person can number a scroll, which takes hours, and others can correct it with "live" a few minutes later.

"collect" gathers the marks that people have sent from a page in the browser, as issues of a repository on GitHub, in one file.

"at" adds the winding to a list of places x, y, z in one of the scrolls whose closed windings are published, or says how many
windings two places are apart. It needs no run: it fetches the windings once. For programs of your own (src/tl_at.py).

"sense" finds out from the data whether the sheet runs clockwise or counter-clockwise on its way outward ("chirality" in
the configuration). It needs a few chunks only; a later run in the same folder keeps them. "run" does this by itself
before the label stage if the configuration has no chirality.
"""

import argparse
import glob
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
sys.path.insert(0, SRC)
import tl_cut
import tl_marks
import tl_parts
import tl_sense
import vesdata

NEEDS = dict(sheets=[], orient=["sheets"], evidence=["sheets", "orient"], label=["sheets", "orient"])
NEEDS.update(surfaces=["label"], eval=["label"])
LATER = ("chirality", "page", "ink", "papyrus_planes")  # of a configuration: may change at any time, the sheets and the evidence do not need them
COUNT = ("air_level", "sheet_mass", "sheet_by_place", "count_beyond", "spacing_unit", "settings")  # may change until the evidence begins
AGAIN = ("label", "surfaces", "eval")  # stages that --redo repeats
TALL = 1500  # planes: above this, only every third point of the sheets is kept for the surfaces (THIN)
SETTINGS = """SHARE SKIP TILT RHO RHO_LOW DOWN FOLD SC DEN WREL WCUT NEAR UH LOW BASE INIT EVERY CUBE FREE SHIFT GAP AIR DSTEP CNT LAG
DEPTH STEP STEPZ RT RN MINSEP MINSUP MINCOH MAXEXT SPLIT SPLITH SUB THIN""".split()


def command(stage, cfg, a, request):
    """Command line of a stage, extra environment, and the file that it writes last."""
    out, n, python = a.out, str(a.threads), sys.executable
    if stage == "sheets":
        band = [v for k in ("z0", "z1") if request[k] is not None for v in ("--" + k, str(request[k]))]
        cmd = [python, f"{SRC}/tl_run.py", a.config, out, *band, "--threads", n, "--layers", str(request["layers"])]
        thin = "3" if request["z1"] is None or request["z1"] - (request["z0"] or 0) > TALL else "1"  # points kept for the surfaces
        return cmd, dict(HG="1", SUB=os.environ.get("SUB", "8"), THIN=os.environ.get("THIN", thin)), "run.json"
    if stage == "orient":
        one = dict(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        return [python, f"{SRC}/tl_orient.py", out, "--procs", n], one, "afield.npz"
    if stage == "evidence":
        ct, level, spacing = vesdata.sources(cfg)
        spacing = spacing if "sheet_mass" not in cfg or "spacing_unit" in cfg else None
        print(f"  fibres: {ct}, level {level}\n  sheet count by spacing field: {spacing or 'none'}")
        cmd = [python, f"{SRC}/tl_evidence.py", out, "--ct", ct, "--ct-level", str(level), "--threads", n]
        if "sheet_mass" in cfg:  # count the sheets by their mass; with "spacing_unit" by the mean of mass and field
            place = f", by place x {cfg['sheet_by_place']}" if "sheet_by_place" in cfg else ""
            print(f"  sheet count by mass: air {cfg['air_level']}, one sheet {cfg['sheet_mass']}{place}")
            cmd += ["--mass", f"{cfg['air_level']},{cfg['sheet_mass']}", "--sp-unit", str(cfg.get("spacing_unit", 1))]
        return cmd + (["--sp", spacing] if spacing else []), {}, "c*.wrel"
    if stage == "label":
        cmd = [python, f"{SRC}/tl_parts.py", out, "--mem", str(a.mem), "--threads", n]
        cmd += ["--part-chunks", str(a.part_chunks)] + (["--jobs", str(a.jobs)] if a.jobs else []) + (["--solved", a.solved] if a.solved else [])
        return cmd, {}, "solve.json"
    if stage == "surfaces":
        return [python, f"{SRC}/tl_surfaces.py", out, f"{out}/surfaces", "--threads", n], {}, "surfaces"
    return [python, f"{SRC}/eval/eval_patches.py", out, "--json", f"{out}/eval_patches.json"], {}, "eval_patches.json"


def result(stage, out):
    """The most important numbers of a finished stage in a few words."""
    if stage == "label":
        r = json.load(open(f"{out}/solve.json"))
        proven = "proven over groups" if "groups" in r else "proven minimum"
        proven = proven if r["proven_minimum"] else "NOT PROVEN"
        turns = f"{r['sheetlets']} sheetlets, turns {r['label_min']}..{r['label_max']}"
        return f"{turns}, cost {r['cost']} ({proven}), solved {r['solved']}"
    if stage == "surfaces":
        r = json.load(open(f"{out}/surfaces/surfaces.json"))
        return f"{r['turns']} closed turns, {r['area_cm2']:,.0f} cm2, {100 * (1 - r['field_only'] / max(r['area_cm2'], 1e-9)):.0f} % on a detected sheet"
    if stage == "eval":
        r = json.load(open(f"{out}/eval_patches.json"))["all"]
        good = r and f"{r['patches']} patches, {100 * r['purity']:.1f} % of their area on one number"
        return good or "no public patches in these planes"
    return ""


def call(stage, cmd, extra):
    """Runs a stage; returns seconds, CPU seconds of all its processes, and the memory of the largest one in GB."""
    t = time.time()
    p = subprocess.Popen(cmd, env=dict(os.environ, **extra))
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C reaches the stage, which saves its state and ends
    signal.signal(signal.SIGTERM, lambda *_: p.send_signal(signal.SIGTERM))
    _, status, usage = os.wait4(p.pid, 0)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    p.returncode = os.waitstatus_to_exitcode(status)
    if p.returncode:
        what = "stopped" if p.returncode in (3, -signal.SIGINT, -signal.SIGTERM) else "failed"
        if stage == "eval" and what == "failed":  # needs public files of others, nothing else depends on it
            print("stage eval failed: the public patches could not be compared; all results are there", flush=True)
            return None
        sys.exit(f"stage {stage} {what}; the same command goes on from here")
    return round(time.time() - t), round(usage.ru_utime + usage.ru_stime), round(usage.ru_maxrss / (2**30 if sys.platform == "darwin" else 2**20), 2)


def prepare(a):
    """The configuration, and the state of OUT, which belongs to one scroll, configuration and band of planes."""
    if not os.path.exists(f"{SRC}/tl_join"):
        sys.exit("the programs are not built yet: run make in " + HERE)
    cfg = json.load(open(a.config))
    os.makedirs(a.out, exist_ok=True)
    file = f"{a.out}/stages.json"
    state = json.load(open(file)) if os.path.exists(file) else {}
    counted = "evidence" in state or bool(glob.glob(a.out + "/c*.wrel"))
    digests = []
    for but in (LATER, LATER if counted else LATER + COUNT):  # as it is written down, and what the sheets depend on
        fixed = json.dumps({k: v for k, v in cfg.items() if k not in but}, sort_keys=True)
        digests.append(hashlib.sha256(fixed.encode()).hexdigest()[:12])
    band = cfg.get("papyrus_planes", (None, None)) if a.z0 is None and a.z1 is None else (a.z0, a.z1)  # some predictions go on into the support of the scan
    request = state.setdefault("request", dict(scroll=cfg["scroll"], config=digests[0], sheets=digests[1], z0=band[0], z1=band[1]))
    if not counted and request.get("sheets") == digests[1]:
        request["config"] = digests[0]
    sheets = {"sheets": request["sheets"]} if "sheets" in request else {}
    layers = request.setdefault("layers", a.layers or 8)
    z0, z1 = request["z0"] if a.z0 is None else a.z0, request["z1"] if a.z1 is None else a.z1
    given = dict(scroll=cfg["scroll"], config=digests[0], **sheets, z0=z0, z1=z1, layers=a.layers or layers)
    if given != request:
        hint = " (or count it again with other values: src/tl_recount.py)" if counted else ""
        sys.exit(f"{a.out} holds a run of {request}; use another folder for {given}{hint}")
    done = f"{a.out}/run.json"
    if os.path.exists(done):  # what the page needs may have changed in the configuration since then
        old, may = json.load(open(done)), ("page", "ink", *(() if counted else COUNT))
        new = {**{k: v for k, v in old.items() if k not in may}, **{k: cfg[k] for k in may if k in cfg}}
        if new != old:
            with open(done + ".part", "w") as f:
                json.dump(new, f)
            os.replace(done + ".part", done)
    return cfg, state


def save(a, state):
    with open(f"{a.out}/stages.json.part", "w") as f:
        json.dump(state, f, indent=1)
    os.replace(f"{a.out}/stages.json.part", f"{a.out}/stages.json")


def clear(a):
    """Takes the surfaces away: they are out of date, or are to be made again."""
    shutil.rmtree(f"{a.out}/surfaces", ignore_errors=True)


def sense(a, *more):
    """Finds the turning sense, from a few chunks that are made here if OUT has none (src/tl_sense.py)."""
    cfg, state = prepare(a)
    if not os.path.exists(f"{a.out}/run.json"):
        save(a, state)
        cmd, extra, _ = command("sheets", cfg, a, state["request"])
        call("sheets", cmd + ["--blocks", str(a.blocks)], extra)
    cmd = [sys.executable, f"{SRC}/tl_sense.py", a.out, "--config", a.config, "--threads", str(a.threads), *more]
    call("sense", cmd + ["--blocks", str(a.blocks)] + ["--curve"] * a.curve, {})


def run(a):
    cfg, state = prepare(a)
    if "sheets" in state and tl_sense.write(a.out, cfg.get("chirality")):  # changed in the configuration since then
        for stage in AGAIN:
            state.pop(stage, None)
        save(a, state)
    preset = {k: os.environ[k] for k in SETTINGS if k in os.environ}
    if preset:
        print("settings from the environment:", " ".join(f"{k}={v}" for k, v in preset.items()))
    wanted = [s for s in NEEDS if s in a.stages.split(",")]
    for stage in wanted:
        if a.redo and stage in AGAIN:  # also a stage that was interrupted
            state.pop(stage, None)
            if stage == "surfaces":
                clear(a)
    for stage in wanted:
        if stage in state:
            s = state[stage]
            print(f"[{stage}] done before: {s['seconds']} s, {s['gb']} GB, {s['wrote']}   {s['result']}")
            continue
        missing = [s for s in NEEDS[stage] if s not in state]
        if missing:
            sys.exit(f"stage {stage} needs {', '.join(missing)} first")
        for rest in glob.glob(f"{a.out}/bits_*.bin") + glob.glob(f"{a.out}/box_*.raw"):  # left by an interruption
            os.remove(rest)
        if stage == "label":  # everything made from older numbers is out of date
            for old in AGAIN[1:]:
                state.pop(old, None)
            clear(a)
            tl_marks.forget(os.path.abspath(a.out))
            state.pop("marks", None)
            state.pop("live", None)
            if json.load(open(f"{a.out}/run.json")).get("chirality") is None:
                print("[sense] the configuration has no chirality: finding it from the data")
                sense(a, "--write")
        print(f"[{stage}]")
        cmd, extra, wrote = command(stage, cfg, a, state["request"])
        save(a, state)
        done = call(stage, cmd, extra)
        if not done:
            continue
        seconds, cpu, gb = done
        s = dict(seconds=seconds, cpu=cpu, gb=gb, wrote=f"{a.out}/{wrote}", result=result(stage, a.out))
        state[stage] = dict(s, settings=preset, command=cmd)
        save(a, state)
        print(f"[{stage}] {seconds} s (CPU {cpu} s), {gb} GB (largest process), wrote {s['wrote']}   {s['result']}")
    print(f"total {sum(s['seconds'] for k, s in state.items() if k != 'request')} s in finished stages")


def marks(out, options):
    """Numbers and surfaces of a finished run once more, now with marks of people (src/tl_marks.py)."""
    a = argparse.Namespace(out=out)
    with open(out + "/stages.json") as f:
        state = json.load(f)
    if "label" not in state:
        sys.exit("the marks are for a finished run: stage label comes first")
    threads = options[options.index("--threads") + 1] if "--threads" in options else str(os.cpu_count())
    alone, options = "--numbers" in options, [v for v in options if v != "--numbers"]
    if "--dry" not in options:
        for old in ("marks", "surfaces", "eval"):
            state.pop(old, None)
        save(a, state)
        clear(a)
    stages = [("marks", [sys.executable, f"{SRC}/tl_marks.py", out, *options], "marks.bin")]
    stages += [("surfaces", [sys.executable, f"{SRC}/tl_surfaces.py", out, f"{out}/surfaces", "--threads", threads], "surfaces")]
    for stage, cmd, wrote in stages[: 1 if alone or "--dry" in options else 2]:
        print(f"[{stage}]")
        seconds, cpu, gb = call(stage, cmd, {})
        s = dict(seconds=seconds, cpu=cpu, gb=gb, wrote=f"{out}/{wrote}", result=result("label" if stage == "marks" else stage, out))
        state[stage] = dict(s, settings={}, command=cmd)
        if "--dry" not in options:
            save(a, state)
        print(f"[{stage}] {seconds} s (CPU {cpu} s), {gb} GB (largest process), wrote {s['wrote']}   {s['result']}")


def witness(out, options):
    """What other unrollings say about every piece of sheet (src/tl_witness.py), then numbers and surfaces with it; with --look
    only the first, for a live session"""
    a = argparse.Namespace(out=out)
    with open(out + "/stages.json") as f:
        state = json.load(f)
    if "label" not in state:
        sys.exit("the witnesses are for a finished run: stage label comes first")
    threads = options[options.index("--threads") + 1] if "--threads" in options else str(os.cpu_count())
    own = [v for i, v in enumerate(options) if v not in ("--threads", "--mem") and (i == 0 or options[i - 1] not in ("--threads", "--mem"))]
    more = ["--mem", options[options.index("--mem") + 1]] if "--mem" in options else []
    stages = [("witness", [sys.executable, f"{SRC}/tl_witness.py", out, *own], "*.wit")]
    if "--look" in own:
        sys.exit(subprocess.call(stages[0][1]))
    stages += [("label", [sys.executable, f"{SRC}/tl_parts.py", out, "--threads", threads, *more], "solve.json")]
    if os.path.exists(out + "/marks.bin"):
        stages += [("marks", [sys.executable, f"{SRC}/tl_marks.py", out, "--solved"], "marks_points.npy")]
    stages += [("surfaces", [sys.executable, f"{SRC}/tl_surfaces.py", out, f"{out}/surfaces", "--threads", threads], "surfaces")]
    for stage, cmd, wrote in stages:
        print(f"[{stage}]")
        if stage == "label":  # everything made from older numbers is out of date
            for old in ("label", "live", "surfaces", "eval"):
                state.pop(old, None)
            save(a, state)
            clear(a)
        seconds, cpu, gb = call(stage, cmd, dict(INIT=os.path.abspath(out)) if stage == "label" else {})
        s = dict(seconds=seconds, cpu=cpu, gb=gb, wrote=f"{out}/{wrote}", result=result(stage, out))
        state[stage] = dict(s, settings={}, command=cmd)
        save(a, state)
        print(f"[{stage}] {seconds} s (CPU {cpu} s), {gb} GB (largest process), wrote {s['wrote']}   {s['result']}")


def live(out, options):
    """Marks with the mouse, and numbers that follow at once (src/tl_live.py), then the surfaces with them"""
    a, t = argparse.Namespace(out=out), time.time()
    with open(out + "/stages.json") as f:
        state = json.load(f)
    if "label" not in state:
        sys.exit("the marks are for a finished run: stage label comes first")
    planes = None
    if "--planes" in options:
        i = options.index("--planes")
        planes, options = [int(v) for v in options[i + 1].split(":")], options[:i] + options[i + 2 :]
    cmd = [sys.executable, f"{SRC}/tl_live.py", out, *options]
    p = subprocess.Popen(cmd)
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C reaches the session, which keeps its marks and ends
    code = p.wait()
    signal.signal(signal.SIGINT, signal.default_int_handler)
    if code or any(o in options for o in ("--try", "--suggest", "--places")):
        sys.exit(code)
    for old in ("surfaces", "eval"):
        state.pop(old, None)
    if planes and os.path.isdir(out + "/surfaces"):  # they are out of date, but took long
        shutil.rmtree(out + "/surfaces_before", ignore_errors=True)
        os.rename(out + "/surfaces", out + "/surfaces_before")
    clear(a)
    s = dict(seconds=round(time.time() - t), cpu=0, gb=0, wrote=f"{out}/live/marks.json", result=result("label", out))
    state["live"] = dict(s, settings={}, command=cmd)
    save(a, state)
    print(f"[live] wrote {s['wrote']}   {s['result']}")
    if not glob.glob(out + "/c*.nd"):  # packed without them
        return print(f"The points of the sheets are not in this run (pack --no-points), so no surfaces are made. A run that has them takes the marks in this way: turnlinks.py live RUN --marks {out}/live/marks.json")
    print("[surfaces]")
    if planes:
        whole, out = out, f"{out}/planes_{planes[0]}_{planes[1]}"
        print("  planes %d to %d, in %s" % (*tl_cut.cut(whole, out, *planes), out))
        a = argparse.Namespace(out=out)
        with open(out + "/stages.json") as f:
            state = json.load(f)
        clear(a)
    threads = options[options.index("--threads") + 1] if "--threads" in options else str(os.cpu_count())
    cmd = [sys.executable, f"{SRC}/tl_surfaces.py", out, f"{out}/surfaces", "--threads", threads]
    seconds, cpu, gb = call("surfaces", cmd, {})
    s = dict(seconds=seconds, cpu=cpu, gb=gb, wrote=f"{out}/surfaces", result=result("surfaces", out))
    state["surfaces"] = dict(s, settings={}, command=cmd)
    save(a, state)
    print(f"[surfaces] {seconds} s (CPU {cpu} s), {gb} GB (largest process), wrote {s['wrote']}   {s['result']}")


def main():
    sys.stdout.reconfigure(line_buffering=True)
    if len(sys.argv) > 2 and sys.argv[1] in ("live", "marks", "witness", "onto", "constraints", "rays", "fit-inputs", "page", "pack", "segment") and sys.argv[2][0] != "-" and not os.path.isdir(sys.argv[2]):
        sys.exit(f"{sys.argv[2]} is not a run folder")
    if len(sys.argv) > 3 and sys.argv[1] == "marks" and os.path.isdir(sys.argv[2]):
        return marks(sys.argv[2], sys.argv[3:])
    if len(sys.argv) > 3 and sys.argv[1] == "witness" and os.path.isdir(sys.argv[2]):
        return witness(sys.argv[2], sys.argv[3:])
    if len(sys.argv) > 2 and sys.argv[1] == "live" and os.path.isdir(sys.argv[2]):
        return live(sys.argv[2], sys.argv[3:])
    if len(sys.argv) > 3 and sys.argv[1] == "unpack":
        sys.exit(subprocess.call([sys.executable, f"{SRC}/tl_pack.py", *sys.argv[2:], "--open"]))
    if len(sys.argv) > 2 and sys.argv[1] == "at":
        sys.exit(subprocess.call([sys.executable, f"{SRC}/tl_at.py", *sys.argv[2:]]))
    if len(sys.argv) > 3 and sys.argv[1] == "collect":
        sys.exit(subprocess.call([sys.executable, f"{SRC}/tl_collect.py", *sys.argv[2:]]))
    if len(sys.argv) > 2 and sys.argv[1] in ("sense", "onto", "constraints", "rays", "fit-inputs", "page", "pack", "segment") and os.path.isdir(sys.argv[2]):  # a run folder
        tool = "make_page.py" if sys.argv[1] == "page" else f"tl_{sys.argv[1].replace('-', '_')}.py"
        sys.exit(subprocess.call([sys.executable, f"{SRC}/{tool}", *sys.argv[2:]]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "page", "sense", "live", "marks", "witness", "onto", "constraints", "rays", "fit-inputs", "segment", "pack", "unpack", "collect", "at"])
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("--z0", type=int, help="first plane, voxels of the surface level (default: the whole scroll, or what the configuration names as papyrus_planes)")
    ap.add_argument("--z1", type=int, help="end plane")
    ap.add_argument("--threads", type=int, default=len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count())
    ap.add_argument("--mem", type=float, help="GB for label (default: 3/4 of the free memory)")
    ap.add_argument("--layers", type=int, help="chunk height in window layers of 24 planes (default 8; 4 needs less memory)")
    ap.add_argument("--stages", default=",".join(NEEDS))
    ap.add_argument("--redo", action="store_true", help="run label, surfaces, eval again if they are among the stages")
    ap.add_argument("--part-chunks", type=int, default=8, help="label: chunks per part, if the run does not fit in mem")
    ap.add_argument("--jobs", type=int, help="label: parts at the same time (default: what threads and mem allow)")
    ap.add_argument("--solved", metavar="FOLDER", help="label: parts that other machines have solved (src/tl_parts.py)")
    ap.add_argument("--blocks", type=int, default=6, help="sense: chunks to try, spread over the height")
    ap.add_argument("--curve", action="store_true", help="sense: try every number from -3 to +3, not only -1 and +1")
    a = ap.parse_args()
    if a.what in ("live", "marks", "witness", "onto", "constraints", "rays", "fit-inputs", "page", "pack", "segment"):
        ap.error(f"{a.config} is not a run folder")
    a.mem = tl_parts.free_memory() if a.mem is None else a.mem
    unknown = set(a.stages.split(",")) - set(NEEDS)
    if unknown:
        ap.error(f"unknown stages {', '.join(sorted(unknown))}")
    sense(a) if a.what == "sense" else run(a)


if __name__ == "__main__":
    main()
