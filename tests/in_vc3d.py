#!/usr/bin/env python3
"""tl_vc3d.py --page with the real VC3D and a real browser, without a screen, from the first click to the last.  Part of TurnLinks, MIT licence.

    python3 tests/in_vc3d.py VC3D [ITS ARGUMENTS ...] -- [--sample PHerc0358] [--volume ID] [--page NAME] [--at X,Y,Z ...] [--fibre FILE [--pieces N]] [--out FOLDER]
    python3 tests/in_vc3d.py VC3D [ITS ARGUMENTS ...] -- --first

VC3D: the program, for example  VC3D-...-linux-x86_64.AppImage VC3D. It is started with a home of its own, opens the scroll from the open-data catalogue
as somebody does who has never used it, and then gets by its agent bridge what a hand would do: clicks with Ctrl on sheets (--at), and a fibre that comes
in. Checked is what VC3D shows then: a sheet that goes through the place, or that follows the fibre, and after how many pieces of sheet have got another
number (--pieces). --first asks for every prize scroll whether there is a page for the volume that VC3D opens by itself. The workflow vc3d.yml does all
this after every change of the bridge, with the VC3D that the team has published last."""

import argparse
import glob
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]


class Program:
    """A program that runs beside this one, and what it says"""

    def __init__(self, name, words, **more):
        self.name, self.lines, self.said = name, queue.Queue(), []
        self.run = subprocess.Popen(words, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1, **more)
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.run.stdout:
            self.lines.put(line.rstrip())
            print(f"[{self.name}] {line.rstrip()[:400]}", flush=True)

    def wait(self, *words, seconds=240):
        """The next line that holds all these words"""
        end = time.time() + seconds
        while time.time() < end:
            try:
                line = self.lines.get(timeout=1)
            except queue.Empty:
                if self.run.poll() is not None:
                    raise SystemExit(f"{self.name} has ended ({self.run.returncode})") from None
                continue
            self.said.append(line)
            if all(w in line for w in words):
                return line
        raise SystemExit(f"{self.name} has not said {words} in {seconds} s. Its last lines: {self.said[-6:]}")


def surface(bridge, one, folder):
    """The points of a surface as VC3D has it, x y z in voxels of the scan"""
    place = os.path.join(folder, one)
    bridge.wait(bridge.ask("objects.export", uuid=one, path=place)["jobId"])
    root = os.path.dirname(glob.glob(place + "/**/x.tif", recursive=True)[0])
    with open(root + "/meta.json") as f:
        meta = json.load(f)
    x = np.stack([tifffile.imread(f"{root}/{c}.tif") for c in "xyz"], -1).astype(float)
    return np.where((x[..., 2:] > 0), x, np.nan) / float((meta.get("coordinates") or {}).get("scale_factor") or 1), meta


def beside(points, x, um):
    """How far these places lie from the surface, in mm: to its cells, not only to its points"""
    corners = [x[:-1, :-1], x[1:, :-1], x[:-1, 1:], x[1:, 1:]]
    fine = np.concatenate([sum(w * c for w, c in zip(((1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b), corners)).reshape(-1, 3) for a in (0, 0.25, 0.5, 0.75) for b in (0, 0.25, 0.5, 0.75)])
    fine = fine[np.isfinite(fine).all(1)]
    return np.array([np.sqrt(((fine - p) ** 2).sum(1).min()) for p in points]) * um / 1000


def main():
    cut = sys.argv.index("--")
    vc3d = sys.argv[1:cut]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", default="PHerc0358")
    ap.add_argument("--page", default="")
    ap.add_argument("--volume")
    ap.add_argument("--at", action="append", default=[], metavar="X,Y,Z", help="a place to click on, one after the other, in voxels of the volume in which our page counts")
    ap.add_argument("--fibre")
    ap.add_argument("--pieces", type=int, help="so many pieces of sheet have another number after the fibre")
    ap.add_argument("--parts", help="a list of parts (slabs/parts.json) in place of the one on the web")
    ap.add_argument("--first", action="store_true", help="only this: open every prize scroll. Is there a page for the volume that VC3D chooses by itself?")
    ap.add_argument("--out", default="in_vc3d")
    a = ap.parse_args(sys.argv[cut + 1 :])
    os.makedirs(a.out, exist_ok=True)
    home = tempfile.mkdtemp()
    if os.name != "nt":  # there VC3D asks Windows for the home of its user, whatever we say
        os.environ.update(HOME=home, XDG_CACHE_HOME=home + "/.cache", XDG_CONFIG_HOME=home + "/.config", XDG_DATA_HOME=home + "/.local/share")
    import tl_vc3d

    program = Program("VC3D", [*vc3d, "--agent-bridge"], env=dict(os.environ, QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen")))
    bridge, begun = None, time.time()
    while bridge is None:  # on Windows a program with a window says nothing here, so it is asked
        try:
            bridge = tl_vc3d.Bridge()
        except tl_vc3d.Nobody as e:
            if program.run.poll() is not None or time.time() > begun + 240:
                raise SystemExit(f"{e}. VC3D: {program.run.poll()}, its last lines: {[*program.lines.queue][-6:]}") from None
            time.sleep(1)
    begun = time.time()
    print("VC3D", bridge.about, flush=True)
    bridge.ask("catalog.list_samples", refresh=True)  # as the window of the catalogue does it
    if a.first:
        wrong = []
        prize = sorted(n for n in tl_vc3d.PAGES if n[5:].isdigit() and n != "pherc0332")
        for name, sample in [(n, "PH" + n[2:]) for n in prize] + [("pherc0332", "PHerc0332"), ("pherc0139_best", "PHerc0139"), ("scroll1_slab", "PHercParis4"), ("pherc1451_best", "PHerc1451"), ("phercmanb_best", "PHercMANB")]:
            bridge.wait(bridge.ask("catalog.open_sample", sampleId=sample)["jobId"], 900)
            state = bridge.ask("state.get")
            ok = tl_vc3d.scan_of(state["volume"]["id"])[0] == tl_vc3d.PAGES[name][0]
            others = [v for v in state["volume"]["volumeIds"] if len(v) == 14 and v.isdigit() and v != state["volume"]["id"]]
            known = [v for v in others if tl_vc3d.scan_of(v)[0] == tl_vc3d.PAGES[name][0]]
            print(f"{'ok  ' if ok else 'FAIL' if name in prize else 'info'}  {sample}: VC3D opens {state['volume']['id']}, the page is for {tl_vc3d.PAGES[name][0]}", f"and takes {known}, too; the others: {[v for v in others if v not in known]}", flush=True)
            wrong += [name] if not ok and name in prize else []
        program.run.terminate()
        sys.exit(f"no page for {wrong}" if wrong else 0)
    print("the catalogue says:", json.dumps(bridge.ask("catalog.describe_sample", sampleId=a.sample))[:200], flush=True)
    bridge.wait(bridge.ask("catalog.open_sample", sampleId=a.sample)["jobId"], 900)
    state = bridge.ask("state.get")
    print(f"{a.sample} is open after {time.time() - begun:.0f} s: volume {state['volume']}, routes {state['routes']}", flush=True)
    print("volumes:", json.dumps(bridge.ask("volume.list"))[:1500], flush=True)
    print("viewers:", json.dumps(state.get("viewers"))[:1500], "focus", state.get("focusPoi"), flush=True)
    shot = lambda name: bridge.ask("screenshot.capture", filePath=os.path.abspath(f"{a.out}/{name}.png"))
    if a.volume:
        one = next(v for v in state["volume"]["volumeIds"] if a.volume in v)
        bridge.ask("volume.select", volumeId=one)
        print("chosen:", bridge.ask("state.get")["volume"]["id"], flush=True)
    state = bridge.ask("state.get")
    base, ours, m = tl_vc3d.frame_of(state)  # places and fibre are given in the voxels of the volume in which our page counts, and VC3D may count in others
    size = lambda m: abs(np.linalg.det(np.reshape(m[:12], (3, 4))[:, :3])) ** (1 / 3) if m else 1.0
    um = state["volume"]["voxelSize"] * size(tl_vc3d.scan_of(state["volume"]["id"])[1]) / size(m)
    there = lambda q: tl_vc3d.through(m, q)
    print(f"VC3D counts in the voxels of {base} ({um:.3f} um), our page in those of {ours}", flush=True)

    def click(x, y, z):
        """With Ctrl in the upright slice, which brings the level one to this height, and then on the sheet in that one"""
        for viewer, p in ("seg xz", dict(x=x, y=bridge.ask("state.get")["focusPoi"]["position"]["y"], z=z)), ("xy plane", dict(x=x, y=y, z=z)):
            bridge.ask("viewer.center_on_point", viewer=viewer, point=p)
            r = bridge.ask("canvas.click", viewer=viewer, position=p, modifiers=["ctrl"])
            print("click", viewer, p, json.dumps(r)[:300], "focus", (bridge.ask("state.get").get("focusPoi") or {}).get("position"), flush=True)

    first = [tuple(there(list(map(float, q.split(","))))) for q in a.at]
    if first:  # TurnLinks takes the part of the scroll in which the focus point lies, and then waits for the next click
        click(first[0][0] - 300, first[0][1], first[0][2])
    own = [sys.executable, "-u", os.path.join(HERE, "..", "src", "tl_vc3d.py"), "--page", a.page]
    if a.parts:
        own[2:3] = ["-c", f"import sys; sys.path.insert(0, {os.path.abspath(os.path.join(HERE, '..', 'src'))!r}); import tl_vc3d; tl_vc3d.MORE = {'file://' + os.path.abspath(a.parts)!r}; sys.argv[0] = 'tl_vc3d.py'; tl_vc3d.main()"]
    ours = Program("tl_vc3d", own)
    ours.wait("VC3D: version", seconds=600)

    def shown(point=None, points=None):
        """The sheet that VC3D shows now"""
        q = [s for s in bridge.ask("segments.list")["segments"] if s["active"]]
        assert q and q[0]["name"].startswith("winding"), q
        x, meta = surface(bridge, q[0]["id"], tempfile.mkdtemp())
        far = beside(np.array(points if points is not None else [point], float), x, um)
        print(f"VC3D shows {q[0]['name']!r}, bound {q[0].get('bound')}, {np.isfinite(x[..., 0]).sum():,} points, {meta.get('coordinates')}; of {len(far)} places {np.sum(far < 0.1)} lie within 0.1 mm of it (median {np.median(far):.3f}, most {far.max():.3f} mm)", flush=True)
        return far

    far = []
    for i, p in enumerate(first):
        click(*p)
        ours.wait("winding", "cm2 of it", seconds=600)
        time.sleep(3)
        shot(f"click{i}")
        far.append(shown(p).max())
    if a.fibre:
        with open(a.fibre) as f:
            fibre = json.load(f)
        fibre["line_points"] = [there(q) for q in fibre["line_points"]]
        fibre["control_points"] = [dict(q, position=there(q["position"])) for q in fibre["control_points"]]
        with open(home + "/fibre.json", "w") as f:  # it is bound to the volume that is open, as if it had been traced there
            json.dump({k: v for k, v in fibre.items() if k != "coordinates"}, f)
        r = bridge.wait(bridge.ask("objects.import", kind="fiber", path=home + "/fibre.json", tags=[], bind=dict(scale=1.0))["jobId"])
        print("the fibre came in:", json.dumps(r)[:300], flush=True)
        bridge.wait(bridge.ask("objects.export", uuid=fibre["uuid"], path=home + "/out.json")["jobId"])
        with open(home + "/out.json") as f:
            print("VC3D has bound it to", json.load(f).get("coordinates"), flush=True)
        line = ours.wait("winding", "cm2 of it", fibre["name"], seconds=600)
        time.sleep(3)
        shot("fibre")
        along = shown(points=[q["position"] for q in fibre["control_points"]])
        assert np.mean(along < 0.1) > 0.6, along
        if a.pieces:
            assert f": {a.pieces:,} pieces" in line, line
    ours.run.terminate() if os.name == "nt" else ours.run.send_signal(2)  # on Windows Ctrl-C would reach this program, too
    ours.run.wait(60)
    state = bridge.ask("state.get")
    print("afterwards:", state["routes"], [s["name"] for s in bridge.ask("segments.list")["segments"]], flush=True)
    program.run.terminate()
    program.run.wait(60)
    assert min(far, default=0) < 0.1, far  # at a doubtful place the sheet may run beside it
    print(f"in the real VC3D: ok, {time.time() - begun:.0f} s")


if __name__ == "__main__":
    main()
