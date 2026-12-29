#!/usr/bin/env python3
"""The corrected sheet in VC3D itself, seconds after a fibre has been saved there.  Part of TurnLinks, MIT licence.

usage: python3 turnlinks.py live RUN --vc3d                      TurnLinks and VC3D on one computer (Linux, Mac)
       python3 src/tl_vc3d.py [--live http://127.0.0.1:8770]     VC3D on Windows and TurnLinks in WSL: this with the Python of
                                                                 Windows, beside `turnlinks.py live RUN --no-browser` in WSL
       python3 src/tl_vc3d.py --check                            does VC3D answer, and what has it open?

VC3D takes commands from other programs of the same user on the same computer if it was started with --agent-bridge (its "agent
bridge": volume-cartographer/apps/VC3D/agent_bridge/SPEC.md in the team's villa; nothing in VC3D has to be changed). This
program stands between it and a live session of TurnLinks (tl_live.py):

- A fibre or a link is saved in VC3D. The session takes it in, and all winding numbers of the scroll follow. Then the sheet through
  the place where most has changed is made as a surface, as the numbers are now (tl_segment.py), and VC3D shows it: laid flat
  with the papyrus on it, and as a line in every slice.
- The focus point is moved in VC3D (Ctrl + click on a sheet in a slice): the sheet through this place is shown.

The tab in which fibres are traced draws no surfaces. With --dots the sheet is drawn there as points, across the new fibre at the
points that were set last. --next 50 puts the 50 most doubtful places of the scroll into VC3D's list of points: there a fibre helps
most. VC3D keeps both where the project keeps its points; they are taken out again at the end.

The surfaces go into a store of their own, turnlinks.vcobj beside the project, one at a time. The stores of the annotators are only
read. While the program runs, the list of surfaces shows this store; at the end (Ctrl-C) the one that was there before is back. While
a surface is being edited in VC3D nothing is touched.

If the session does not watch VC3D's store itself (--watch), its fibres are read here (tl_store.py) and handed over. So the two need
not see the same files. This takes NumPy; nothing else is needed but Python 3.10 or newer.
"""

import argparse
import base64
import glob
import hashlib
import json
import os
import socket
import sqlite3
import sys
import tempfile
import time
import urllib.request
import uuid

HOME = os.path.join(os.path.expanduser("~"), ".vc3d")
RECORDS, BEFORE = os.path.join(HOME, "agent_bridge"), os.path.join(HOME, "turnlinks.json")  # every VC3D with a bridge leaves a note in the
# first; the second keeps where the surfaces of a project came from before, if a session could not put it back
PROTOCOL = 2
WINDOWS = os.name == "nt"
TAG = "turnlinks"  # of our surfaces
DOTS, NEXT = ("TurnLinks: the sheet across the fibre", [0.0, 1.0, 0.45]), ("TurnLinks: trace here next", [1.0, 0.35, 0.2])  # our points: name, colour
FAR = 0.1  # mm: the focus has been moved
DIGITS, MANY = 2, 40  # of the positions that are handed over, in voxels of the scan; fibres at a time


class Trouble(Exception):
    """VC3D answers with an error, or not at all"""


class Bridge:
    """A VC3D that is running: one question a line, one answer a line (JSON-RPC 2.0), over a socket or, on Windows, a named pipe"""

    def __init__(self, place=None):
        """place: name or path of the socket. Without it the VC3D that was started last"""
        self.line, self.rest, self.count, tried = None, b"", 0, []
        for one in [place] if place else self.running():
            try:
                self.line = self.open(one)
                self.about = self.ask("ping")
                break
            except (OSError, Trouble) as e:
                tried.append(f"{one}: {e}")
                self.line = None
        if self.line is None:
            raise Trouble("no VC3D answers" + (f" ({'; '.join(tried)})" if tried else "") + ". It has to be started with --agent-bridge")
        if self.about.get("protocolVersion", PROTOCOL) != PROTOCOL:
            raise Trouble(f"this VC3D speaks version {self.about['protocolVersion']} of its bridge, and this program version {PROTOCOL}")

    @staticmethod
    def running():
        """The places of the bridges that have left a note, the newest first"""
        notes = []
        for file in glob.glob(os.path.join(RECORDS, "*.json")):
            try:
                with open(file, encoding="utf-8") as f:
                    q = json.load(f)
                notes.append((float(q.get("startedAt") or 0), str(q["path"])))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return [path for _, path in sorted(notes, reverse=True)]

    @staticmethod
    def open(place):
        if WINDOWS:
            return open(place if place.startswith("\\\\") else "\\\\.\\pipe\\" + place, "r+b", buffering=0)
        line = socket.socket(socket.AF_UNIX)
        line.settimeout(300)
        line.connect(place if os.path.isabs(place) else os.path.join(tempfile.gettempdir(), place))
        return line

    def ask(self, method, **what):
        """One command and its answer"""
        self.count += 1
        data = json.dumps(dict(jsonrpc="2.0", id=self.count, method=method, params=what)).encode() + b"\n"
        while data and WINDOWS:
            data = data[self.line.write(data) :]
        if data:
            self.line.sendall(data)
        while True:
            while b"\n" not in self.rest:
                new = self.line.read(65536) if WINDOWS else self.line.recv(65536)
                if not new:
                    raise OSError("VC3D has been closed")
                self.rest += new
            text, self.rest = self.rest.split(b"\n", 1)
            answer = json.loads(text) if text.strip() else {}
            if answer.get("id") != self.count:  # a message to everybody, for example how far an import is
                continue
            if "error" in answer:
                e = answer["error"] or {}
                more = (e.get("data") or {}).get("detail")
                raise Trouble(f"{method}: {e.get('message')}" + (f" ({more})" if more else ""))
            return answer.get("result")

    def wait(self, job, seconds=300):
        """The result of something that takes its time"""
        end = time.time() + seconds
        while time.time() < end:
            q = self.ask("job.status", jobId=job)
            if q["state"] != "running":
                if q["state"] != "succeeded":
                    raise Trouble(f"{q.get('label')}: {q.get('message') or q['state']}")
                return q.get("result") or {}
            time.sleep(0.03)
        raise Trouble("an import takes more than five minutes")


class Session:
    """The live session of TurnLinks, asked by HTTP"""

    def __init__(self, address):
        self.address = address.rstrip("/")
        try:
            self.about = self.ask("about")
        except (OSError, ValueError) as e:
            raise Trouble(f"no live session at {self.address} ({e}). It is started with: python3 turnlinks.py live RUN --watch STORE") from None

    def ask(self, what, sent=None):
        more = {} if sent is None else {"X-TurnLinks": "live", "Content-Type": "application/json"}
        r = urllib.request.Request(f"{self.address}/{what}", None if sent is None else json.dumps(sent).encode(), more)
        with urllib.request.urlopen(r, timeout=300) as f:
            return json.loads(f.read())


class Desk:
    """The project that VC3D has open, with a store for our sheets in it. Places are z y x in voxels of the run"""

    def __init__(self, bridge, about, folder=None):
        """about: what the live session says about itself. folder: for the store; without it the one of the project"""
        self.bridge, self.volume, self.unit, self.folder = bridge, about.get("volume"), about["unit"], folder
        self.store = self.before = self.open_before = self.sheet = self.same = self.focus = None

    def look(self):
        """What VC3D has open now. Answers whether our sheets can be shown there"""
        self.state = self.bridge.ask("state.get")
        self.um = (self.state.get("volume") or {}).get("voxelSize")
        if not self.state.get("project") or not self.um:
            return "a project and a volume have to be open"
        if self.volume and self.state["volume"]["id"] != self.volume:
            return f"the volume of this run is {self.volume}; please choose it there"
        if self.state.get("segmentationEditingEnabled"):
            return "a surface is being edited, so nothing is touched now"
        return ""

    def moved(self):
        """The focus point, if somebody has moved it since the last look"""
        p = (self.state.get("focusPoi") or {}).get("position")
        now = p and [(p[k] + 0.5) * self.um / self.unit - 0.5 for k in "zyx"]
        far = now and self.focus and sum((a - b) ** 2 for a, b in zip(now, self.focus)) ** 0.5 * self.unit / 1000
        was, self.focus = self.focus, now
        return now if now and was and far > FAR else None

    def begin(self):
        """Our store is in the project, and its surfaces are shown"""
        state, self.before = self.state, self.state["routes"].get("surface")
        project = state["project"]["path"]
        folder = self.folder or os.path.dirname(project)
        path = os.path.join(folder if os.access(folder, os.W_OK) else tempfile.gettempdir(), "turnlinks.vcobj")
        whole = lambda p: os.path.normcase(os.path.realpath(p))
        there = [s["id"] for s in state["stores"] if s.get("path") and whole(s["path"]) == whole(path)]
        self.store = there[0] if there else self.bridge.ask("stores.attach" if os.path.exists(path) else "stores.create", path=path)["storeId"]
        kept = {}
        if os.path.exists(BEFORE):
            with open(BEFORE, encoding="utf-8") as f:
                kept = json.load(f)
        if self.before == self.store:  # the last session was not ended
            self.before = kept.get(project)
        self.open_before = (state.get("activeSurface") or {}).get("id")
        self.keep(dict(kept, **{project: self.before}))
        self.bridge.ask("stores.route", kind="surface", storeId=self.store)
        for old in self.listed():  # of an earlier session. What others have put there stays
            if TAG in old["tags"]:
                self.bridge.ask("segments.delete", segmentId=old["id"], confirm=True)

    def listed(self, one=None, seconds=20):
        """The surfaces that VC3D lists, as soon as it has read them all, and this one is among them"""
        end = time.time() + seconds
        while True:
            q = self.bridge.ask("segments.list")
            if not q["loading"] and one in (None, *(s["id"] for s in q["segments"])):
                return q["segments"]
            if time.time() > end:
                raise Trouble("the new surface does not come into the list of surfaces")
            time.sleep(0.03)

    @staticmethod
    def keep(what):
        os.makedirs(HOME, exist_ok=True)
        with open(BEFORE, "w", encoding="utf-8") as f:
            json.dump(what, f)

    def show(self, name, files, at, flat=True):
        """Takes a surface in, shows it, and takes the one before it out. at: a place on it. flat: open it in the flat view, too"""
        if not self.store:
            self.begin()
        meta = json.loads(base64.b64decode(files["meta.json"]))
        same, self.same = self.sheet and self.same == meta["uuid"], meta["uuid"]  # tl_segment.py gives the same surface the same one
        if same:
            return self.centre(at, flat)
        meta.update(name=name, uuid=str(uuid.uuid4()))  # a store does not take a surface again that it has had
        files = dict(files, **{"meta.json": base64.b64encode(json.dumps(meta).encode()).decode()})
        with tempfile.TemporaryDirectory() as folder:
            for file, data in files.items():
                with open(os.path.join(folder, file), "wb") as f:
                    f.write(base64.b64decode(data))
            r = self.bridge.wait(self.bridge.ask("objects.import", kind="surface", path=folder, store=self.store, tags=[TAG])["jobId"])
        if not r["uuids"]:
            raise Trouble("; ".join(r["problems"]) or "the surface was not taken")
        new = r["uuids"][0]
        self.listed(new)
        self.bridge.ask("viewer.set_render_settings", highlightedSurfaceIds=[new])
        if flat:
            self.bridge.ask("segments.activate", segmentId=new)
        if self.sheet:
            self.bridge.ask("segments.delete", segmentId=self.sheet, confirm=True)
        self.sheet = new
        self.centre(at, flat)

    def centre(self, at, flat):
        """The flat view looks at a place. The slices stay where they are"""
        if flat:
            self.bridge.ask("viewer.center_on_point", viewer="segmentation", point=dict(zip("xyz", self.scan(at))))
        self.look()  # what we have moved ourselves is not news
        self.moved()

    def points(self, kind, points):
        """Shows points x y z in voxels of the scan, in place of the ones before. Not in a store that others share"""
        store = next((s for s in self.state["stores"] if s["id"] == self.state["routes"].get("point_collection")), {})
        if store.get("hosted") or not store.get("writable"):
            raise Trouble("the points are not shown: the store in which this project keeps points is shared or cannot be written")
        self.clear(kind)
        if points:
            self.bridge.ask("points.commit", collection=kind[0], points=[dict(zip("xyz", p)) for p in points])
            self.bridge.ask("points.set_collection_color", collection=kind[0], color=kind[1])

    def scan(self, place):
        """A place z y x in voxels of the run as x y z in voxels of the volume that is open"""
        return [round((v + 0.5) * self.unit / self.um - 0.5, 2) for v in reversed(place)]

    def clear(self, kind):
        try:
            self.bridge.ask("points.clear_collection", collection=kind[0])
        except Trouble:  # there are none
            pass

    def end(self, kinds=()):
        """The surfaces that were shown before are back, and our points are gone"""
        for kind in kinds:
            self.clear(kind)
        if self.store:
            self.bridge.ask("stores.route", kind="surface", storeId=self.before)
            if self.open_before and self.before:
                self.listed(self.open_before)
                self.bridge.ask("segments.activate", segmentId=self.open_before)
            with open(BEFORE, encoding="utf-8") as f:
                kept = json.load(f)
            kept.pop(self.state["project"]["path"], None)
            self.keep(kept)


def fibres_from(bridge):
    """The store in which VC3D keeps the fibres of the open project: a file, or the address of a server"""
    state = bridge.ask("state.get")
    one = next((s for s in state["stores"] if s["id"] == (state.get("routes") or {}).get("fiber")), None)
    if one is None:
        raise Trouble("VC3D has no project open, or none that keeps fibres")
    return one.get("path") or one["endpoint"]


class Hand:
    """Hands the fibres of VC3D over to a session that does not read the store itself"""

    def __init__(self, live, store):
        try:
            import tl_store
        except ImportError as e:
            raise Trouble(f"to read VC3D's fibres this needs tl_store.py beside it, and NumPy (python -m pip install numpy): {e}") from None
        self.tool, self.live, self.store, self.stamp, self.known = tl_store, live, store, None, {}
        tl_store.check(store)

    def over(self):
        """What is new or changed since the last time"""
        now = self.tool.stamp(self.store)
        if now == self.stamp:
            return
        try:
            some = {f["uuid"]: self.tool.plain(f, DIGITS) for f in self.tool.fibres(self.store)}
        except (ValueError, KeyError, sqlite3.Error):  # it is being written: next time
            return
        signs = {k: hashlib.sha256(json.dumps(f, sort_keys=True).encode()).hexdigest() for k, f in some.items()}
        new = [k for k in some if self.known.get(k) != signs[k]]
        for i in range(0, max(len(new), 1), MANY):
            self.live.ask("fibres", dict(fibres=[some[k] for k in new[i : i + MANY]], there=list(some)))
        self.stamp, self.known = now, signs


def follow(address, place=None, wide=60.0, high=12.0, flat=True, folder=None, dots=False, next_=0, seconds=0.4):
    """Shows in VC3D the sheet of whatever comes in, and the one at its focus point, until the session ends or VC3D is closed. dots: the
    sheet as points across a new fibre, too. next_: so many of the most doubtful places as points"""
    live, bridge = Session(address), Bridge(place)
    desk, turn, told = Desk(bridge, live.about, folder), live.ask("news")["turn"], None
    hand = Hand(live, fibres_from(bridge)) if live.about.get("watch") in (None, "vc3d") else None
    say = lambda text: print("  VC3D: " + text, flush=True)
    many = next_
    say(f"version {bridge.about['version']} answers. Save a fibre or a link there, or press Ctrl and click on a sheet in a slice")
    try:
        while True:
            time.sleep(seconds)
            try:
                if hand:
                    hand.over()
                news = live.ask("news")
            except OSError:
                return  # the session has ended
            trouble = desk.look()
            if trouble and trouble != told:
                say(trouble)
            told, new = trouble, news["turn"] != turn and not news.get("left")
            if trouble or news.get("left"):
                continue
            if next_:
                places = live.ask("doubts")  # they are found in the first seconds
                if places is not None:
                    try:
                        desk.points(NEXT, [desk.scan(q[:3]) for q in places[:next_]])
                        say(f"{len(places[:next_])} places where a fibre helps most are in the list of points, the first one first: {NEXT[0]}")
                    except Trouble as e:
                        say(str(e))
                    next_ = 0
            focus, last, what = desk.moved(), news.get("last") if new and news.get("came") else None, ""
            turn = news["turn"]
            if last:
                at, name = news.get("at") or last["at"], last["name"].removesuffix(".json")
                what = f" after {name}: {news['changed']:,} pieces of sheet have another number"
            elif focus:
                at, name = focus, "focus"
            else:
                continue
            t = time.time()
            try:
                sheet = live.ask("sheet", dict(point=at, wide=wide, high=high, cuts=last.get("cuts", ()) if dots and last else ()))
            except OSError as e:
                say(f"the session has not made the sheet: {e}")
                continue
            made = time.time() - t
            if not sheet:
                say("no sheet, or too little of one, at this place")
                continue
            try:
                desk.show(f"winding {sheet['winding_shown']} {name}", sheet.pop("files"), at, flat)
                if dots and last:
                    desk.points(DOTS, sheet["across"])
            except Trouble as e:
                say(str(e))
                continue
            say(f"winding {sheet['winding_shown']}, {sheet['area_cm2']:.0f} cm2 of it{what} (surface {made:.1f} s, VC3D {time.time() - t - made:.1f} s)")
    except OSError as e:
        say(str(e))
    finally:
        try:
            desk.end((DOTS, NEXT) if dots or many else ())
        except (Trouble, OSError):
            pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", default="http://127.0.0.1:8770", help="address of the live session (default: %(default)s)")
    ap.add_argument("--bridge", help="name or path of VC3D's socket (default: the VC3D that was started last)")
    ap.add_argument("--wide", type=float, default=60, help="mm of the sheet to either side of the place (default: 60)")
    ap.add_argument("--high", type=float, default=12, help="mm above and below it (default: 12)")
    ap.add_argument("--lines", action="store_true", help="draw the sheets in the slices only, and leave the flat view as it is")
    ap.add_argument("--dots", action="store_true", help="show the sheet also as points across the new fibre, in the tab where fibres are traced")
    ap.add_argument("--next", type=int, default=0, metavar="N", help="put the N most doubtful places into VC3D's list of points: there a fibre helps most")
    ap.add_argument("--folder", help="for the store turnlinks.vcobj (default: beside the project)")
    ap.add_argument("--check", action="store_true", help="say whether VC3D answers, and what it has open")
    a = ap.parse_args()
    try:
        if a.check:
            bridge = Bridge(a.bridge)
            state = bridge.ask("state.get")
            print(f"VC3D {bridge.about['version']} answers (process {bridge.about['pid']})")
            print("project:", (state.get("project") or {}).get("path"))
            print("volume: ", (state.get("volume") or {}).get("id"))
            if state.get("project"):
                print("fibres: ", fibres_from(bridge))
            return
        follow(a.live, a.bridge, a.wide, a.high, not a.lines, a.folder, a.dots, a.next)
    except Trouble as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
