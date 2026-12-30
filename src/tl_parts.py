#!/usr/bin/env python3
"""Stage "label": turn numbers for a run of any size.  Part of TurnLinks, MIT licence.

usage: tl_parts.py RUN [--mem GB] [--threads N] [--part-chunks 8] [--jobs N]
       tl_parts.py RUN --mem 0 --only K/N [...]        on machine K = 0 ... N-1, and then on one: --mem 0 --solved FOLDER [...]

If the run fits into MEM, one call of tl_label solves it in one piece. This is the exact minimum. It needs 0.3 GB per
million sheetlets, and more with over 25 threads. Only a run that does not fit is cut into parts of PART_CHUNKS chunks:
tl_label solves every part by itself, with one more chunk on either side, and tl_join puts the parts together. The
result is close to the minimum, but not equal to it (docs/METHOD.md). --mem 0 always cuts, --part-chunks 0 never does.

RUN/parts keeps the state. A solve that was stopped (Ctrl-C, SIGTERM) goes on from its checkpoint, and finished parts
are not solved again. So several machines with the same run can share the parts: --only 0/3 solves the first, the fourth ...
part and does not join them; --solved FOLDER takes the parts of all machines (their RUN/parts/part_*, in one folder). When a setting (docs/SETTINGS.md), the cost function or an input file has changed, everything
starts again. RUN/state (0.03 GB per million sheetlets) is the state of a finished solve in one piece without marks of
people. When marks are added (tl_marks.py), the solver goes on from there, which takes much less time. RUN/state_marks is
the state after that: a live session (tl_live.py) begins with it.
Writes RUN/<chunk>.lab and RUN/solve.json; its key "solved" says which way was taken. Exit code 3 = stopped, the same
command goes on.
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
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = (".sl", ".rel", ".wrel", ".ori", ".den", ".pri", ".wit")
SETTINGS = "SHARE SKIP TILT RHO RHO_LOW DOWN FOLD SC DEN WREL WCUT NEAR UH LOW BASE VOICES SAY ACROSS".split()  # what the numbers of a part depend on
JOIN = dict(CUBE="2", FREE="99", SHIFT="0")  # settings of tl_join, finer than its own defaults
running, stopped = [], []


def fingerprint(files, *what):
    """Changes when a setting or one of the files changes."""
    stat = [(os.path.basename(f), os.stat(f).st_size, os.stat(f).st_mtime_ns) for f in files if os.path.exists(f)]
    return hashlib.sha256(json.dumps([stat, *what]).encode()).hexdigest()[:16]


def call(program, args, log=None, **env):
    """Runs tl_label or tl_join; its messages go to a file if one is given. Returns the exit code."""
    if stopped:
        return 3
    with open(log or os.devnull, "a") as f:
        p = subprocess.Popen([f"{HERE}/{program}", *args], env=dict(os.environ, **env), stderr=f if log else None)
        running.append(p)
        code = p.wait()
        running.remove(p)
    if code < 0 and not stopped:
        why = {-9: "not enough memory? Try a smaller --mem", -4: "it was built for another processor: make clean && make"}
        sys.stderr.write(f"{program} was killed (signal {-code}) {why.get(code, '')}\n")
    if log and code not in (0, 3) and not stopped:
        sys.stderr.write(open(log).read())
    return code


def stop(*_):
    """Every program saves its state and ends."""
    stopped.append(1)
    for p in list(running):
        p.send_signal(signal.SIGTERM)


def finish(code):
    if code or stopped:
        sys.exit(3 if stopped or code == 3 else 1)


def free_memory():
    """Three quarters of the memory that this computer has free, GB."""
    try:
        with open("/proc/meminfo") as f:
            available = next(int(line.split()[1]) for line in f if line.startswith("MemAvailable"))
        try:  # a container or a batch job may have less
            with open("/sys/fs/cgroup/memory.max") as f, open("/sys/fs/cgroup/memory.current") as g:
                available = min(available, (int(f.read()) - int(g.read())) // 1024)
        except (OSError, ValueError):
            pass
        return max(1.0, round(0.75 * available / 2**20, 1))
    except (OSError, StopIteration):  # not Linux: half of what is built in
        return max(1.0, round(0.5 * os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30, 1))


def memory(sheetlets, threads):
    """GB that tl_label needs, measured with 1 to 128 threads; every thread has work arrays of its own."""
    return 0.1 + sheetlets * max(0.3, 0.25 + 0.004 * threads) / 1e6


def note(file, way):
    """Adds to solve.json how the numbers were found."""
    with open(file) as f:
        summary = json.load(f)
    with open(file + ".part", "w") as f:
        json.dump(dict(summary, solved=way), f)
    os.replace(file + ".part", file)


def inputs(run):
    """The chunks of a run, the files on which its numbers depend, and their fingerprint without marks"""
    with open(run + "/run.json") as f:
        chunks = json.load(f)["chunks"]
    with open(HERE + "/tl_cost.h") as f:
        rules = [{k: os.environ[k] for k in SETTINGS if k in os.environ}, f.read()]
    heard = float(os.environ.get("VOICES", 0)) > 0  # else the witnesses are only there to be looked at (tl_witness.py --look)
    files = [run + "/solve.cfg", *(f"{run}/{c}{x}" for c in chunks for x in INPUTS if x != ".wit" or heard)]
    return chunks, files, rules, fingerprint(files, chunks, *rules)


def solved(run):
    """Is there a state of a solve in one piece that belongs to the files and settings as they are now?"""
    return os.path.exists(run + "/state") and os.path.exists(f"{run}/state.{inputs(run)[3]}")


def begin(run):
    """The state from which a solve or a live session goes on: with the marks of RUN/marks.bin if there is one, else without
    marks, else None"""
    marks, state = run + "/marks.bin", run + "/state_marks"
    if os.path.exists(marks) and os.path.exists(state):
        chunks, files, rules, _ = inputs(run)
        if os.path.exists(f"{state}.{fingerprint([marks, *files], chunks, *rules)}"):
            return state
    return run + "/state" if solved(run) else None


def keep(run, name):
    """RUN/NAME is a new state: says to which files and settings it belongs"""
    chunks, files, rules, plain = inputs(run)
    open(f"{run}/{name}." + (fingerprint([run + "/marks.bin", *files], chunks, *rules) if name == "state_marks" else plain), "w").close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument(
        "--mem", type=float, default=free_memory(), help="GB for the whole stage (default: 3/4 of the free)"
    )
    ap.add_argument("--threads", type=int, default=os.cpu_count(), help="for the whole stage")
    ap.add_argument(
        "--part-chunks", type=int, default=8, help="chunks per part, if the run does not fit; 0 = never cut"
    )
    ap.add_argument("--jobs", type=int, help="parts at the same time (default: as many as threads and mem allow)")
    ap.add_argument("--only", metavar="K/N", help="of a run that is cut into parts only every Nth, from the Kth on (0: the first), and no join")
    ap.add_argument("--solved", metavar="FOLDER", help="with parts (part_*) that other machines have solved")
    a = ap.parse_args()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    run, n, work = os.path.abspath(a.run), a.part_chunks, os.path.abspath(a.run) + "/parts"
    with open(run + "/run.json") as f:
        about = json.load(f)
    for name, value in about.get("settings", {}).items():  # of this scroll, from its configuration
        print(f"  {name}={os.environ.setdefault(name, str(value))}", flush=True)
    config, threads, last = run + "/solve.cfg", str(a.threads), run + "/solve.json"
    with open(config) as f:
        if "chirality" not in f.read():
            sys.exit(f"{config} has no chirality; {HERE}/tl_sense.py RUN --write finds it")
    chunks, files, rules, plain = inputs(run)  # plain: the same with and without marks
    count = {c: os.path.getsize(f"{run}/{c}.sl") // 56 for c in chunks}  # sheetlets, 14 x float32 each
    total = sum(count.values())
    need = memory(total, a.threads)
    whole = need <= a.mem or n <= 0 or len(chunks) < 3
    text = f"  {total / 1e6:.2f} million sheetlets need about {need:.1f} GB in one piece"
    marks, state = run + "/marks.bin", run + "/state"
    key = fingerprint([marks, *files], chunks, 0 if whole else n, *rules)
    marked = os.path.exists(marks)  # relations from the marks of people (tl_marks.py)
    if marked:
        os.environ["MARKS"] = marks
    if not os.path.exists(f"{work}/{key}"):
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        open(f"{work}/{key}", "w").close()

    if whole and (a.only or a.solved):
        sys.exit("--only and --solved are for a run that is cut into parts: --mem 0")
    if whole:
        print(text + ": solved in one piece", flush=True)
        args = [config, last, *(f"{run}/{c}" for c in chunks)]
        env = dict(OMP_NUM_THREADS=threads, CHECKPOINT=work + "/checkpoint")
        if not solved(run):  # first without marks: later solves with marks, and live sessions, go on from this state
            for old in glob.glob(state) + glob.glob(state + ".*"):
                os.remove(old)
            os.environ.pop("MARKS", None)
            finish(call("tl_label", args, KEEP=state, **env))
            if os.path.exists(state):
                keep(run, "state")
        elif not marked:
            finish(call("tl_label", args, START=state, **env))
        if marked:  # a second state, so that a live session does not have to work the marks in again
            first = begin(run)
            for old in glob.glob(state + "_marks*") if first == state else ():
                os.remove(old)
            finish(call("tl_label", args, START=first, MARKS=marks, KEEP=state + "_marks", **env))
            keep(run, "state_marks")
        note(last, "in one piece")
        return

    # a part owns the chunks from i to i + n; one more on either side is solved with it
    parts = [(f"{work}/part_{i // n:03d}", i, chunks[max(0, i - 1) : i + n + 1]) for i in range(0, len(chunks), n)]
    largest = max(sum(count[c] for c in names) for _, _, names in parts)
    jobs = min(a.threads, int(a.mem / memory(largest + 1, 1))) if a.jobs is None else a.jobs
    jobs = max(1, min(jobs, len(parts)))
    print(f"{text}, more than --mem {a.mem:g}: {len(parts)} parts and a join, close to the minimum only", flush=True)
    for folder, _, names in parts:
        there = f"{a.solved}/{os.path.basename(folder)}"
        if a.solved and os.path.exists(there + "/solve.json") and not os.path.exists(folder + "/solve.json"):
            if any(os.path.getsize(f"{there}/{c}.lab") != 16 * count[c] for c in names):
                sys.exit(f"{there} belongs to another run, or was cut with another --part-chunks")
            os.makedirs(folder, exist_ok=True)
            for name in [c + ".lab" for c in names] + ["solve.json"]:
                shutil.copyfile(f"{there}/{name}", f"{folder}/{name}")

    def solve(part):
        folder, _, names = part
        os.makedirs(folder, exist_ok=True)
        for name in (c + x for c in names for x in INPUTS):
            if os.path.exists(f"{run}/{name}") and not os.path.lexists(f"{folder}/{name}"):
                os.symlink(f"{run}/{name}", f"{folder}/{name}")
        if not os.path.exists(folder + "/solve.json"):
            env = dict(OMP_NUM_THREADS=str(max(1, a.threads // jobs)), CHECKPOINT=folder + "/checkpoint")
            args = [config, folder + "/solve.part", *(f"{folder}/{c}" for c in names)]
            code = call("tl_label", args, folder + "/log.txt", **env)
            if code:
                return code
            os.replace(folder + "/solve.part", folder + "/solve.json")  # the part is finished
        with open(folder + "/solve.json") as f:
            r = json.load(f)
        proven = "proven minimum" if r["proven_minimum"] else "NOT PROVEN"
        print(f"  {os.path.basename(folder)} of {len(parts)}: {r['sheetlets']} sheetlets, {proven}", flush=True)
        return 0

    first, step = map(int, (a.only or "0/1").split("/"))
    with ThreadPoolExecutor(jobs) as ex:
        codes = list(ex.map(solve, parts[first::step]))
    finish(next((c for c in codes if c), 0))
    if a.only:
        return print(f"  every {step}th part from {first} on is solved, in {work}. When all are there: --solved", flush=True)

    # only the chunks that a part owns are handed over, without the extra ones
    prefixes = [f"{folder}/{c}" for folder, i, _ in parts for c in chunks[i : i + n]]
    join = {k: os.environ.get(k, v) for k, v in JOIN.items()}
    env = dict(join, OMP_NUM_THREADS=threads, CHECKPOINT=f"{work}/join_{fingerprint([], join)}.checkpoint")
    finish(call("tl_join", [config, run, *prefixes], **env))
    note(last, f"in {len(parts)} parts, then joined (CUBE={join['CUBE']} FREE={join['FREE']} SHIFT={join['SHIFT']})")


if __name__ == "__main__":
    main()
