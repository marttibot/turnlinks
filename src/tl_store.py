#!/usr/bin/env python3
"""Fibres, and the links between them, as VC3D keeps them: in its object store.  Part of TurnLinks, MIT licence.

usage: tl_store.py STORE [OUT.json]      says what is in it; OUT.json: its fibres as VC3D's "Export Fibers" writes them

STORE is a file (*.vcobj), or the address of a store that a server keeps for several people (vc_object_server): the one that is
pasted in VC3D under "Attach Hosted Store" (ssh://NAME@HOST:PORT, a tunnel is made with the program ssh), or http://127.0.0.1:PORT
for a tunnel that is open already.

VC3D saves everything in its store at once that somebody traces or links. The store is only read here, also while VC3D or its
server has it open. Fibres that are retired or deleted, and fibres and links that somebody has rejected, are left out. The format
is schema 22 of the team's vc_object_store (docs/store-format.md there), and the program says so if a file has another one; a
server is asked by version 1 of its protocol (docs/hosted.md there).
"""

import array
import atexit
import http.client
import json
import os
import pathlib
import re
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import uuid
from contextlib import closing

try:
    import numpy as np
except ImportError:  # tl_vc3d.py gets along without it
    np = None

SCHEMA = 22
BRANCH, APPROVED, REJECTED = 5, 1, 2  # kind of an edge between two fibres; what somebody has said about it
LINE = "line_points", "control_points"  # arrays of a fibre: its whole line, and the points of it that somebody has set
PAGE, MANY = 2000, 500  # fibres or links in one answer of a server; fibres whose points are asked for at once
EVERY = 2  # seconds: a server is not asked more often whether something is new
servers = {}  # address -> Served


def table(data=b"", kind="<f8", shape=(0, 3)):
    """Rows of numbers from the bytes of a store: an array, or lists where there is no NumPy"""
    if np:
        return np.frombuffer(data, kind).reshape(shape)
    flat = array.array({"8": "d", "4": "f"}[kind[-1]], data)
    return [flat[i : i + shape[1]].tolist() for i in range(0, len(flat), shape[1])]


def served(file):
    """Is this the address of a server?"""
    return re.match(r"(ssh|sftp|http)://", file) is not None


def is_one(file):
    """Is this a store?"""
    if served(file):
        return True
    if not os.path.isfile(file):
        return False
    with open(file, "rb") as f:
        return f.read(16) == b"SQLite format 3\0"


def where(file):
    """The whole name of a file, also from another folder"""
    return file.rstrip("/") if served(file) else os.path.abspath(file)


def server(address):
    address = where(address)
    if address not in servers:
        servers[address] = Served(address)
    return servers[address]


def check(file):
    """Can it be read? If not, the program ends and says why"""
    if served(file):
        try:
            server(file).ask("/v1/status")
        except (OSError, ValueError) as e:
            sys.exit(f"{file} does not answer as a store of VC3D's: {e}")
    else:
        connect(file).close()


def stamp(file):
    """Changes whenever something is saved: a store keeps what is new in a second file beside it for a while"""
    if served(file):
        return server(file).stamp()
    s = [os.stat(f) for f in (file, file + "-wal") if os.path.exists(f)]
    return tuple((q.st_mtime_ns, q.st_size) for q in s)


class Served:
    """A store that a server keeps, asked by HTTP. Nothing is written there"""

    def __init__(self, address):
        self.address, self.place, self.tunnel, self.line, self.last = address, urllib.parse.urlsplit(address), None, None, (0, None)
        self.known, self.links, self.at = {}, {}, None  # fibre -> its version, record and points; link -> its record; the last change that is in them

    def open(self):
        """A connection: straight, or through a tunnel that ssh keeps from a free port here to the port of the server there"""
        q = self.place
        if not q.hostname or not q.port or not re.fullmatch(r"[\w.-]+", q.hostname) or q.hostname[0] == "-" or not re.fullmatch(r"[\w.-]*", q.username or "") or (q.username or "")[:1] == "-":
            raise ValueError("an address looks like ssh://NAME@HOST:PORT or http://127.0.0.1:PORT")
        if q.scheme == "http":
            return http.client.HTTPConnection(q.hostname, q.port, timeout=300)
        if self.tunnel is None or self.tunnel.poll() is not None:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                self.port = s.getsockname()[1]
            way = f"127.0.0.1:{self.port}:127.0.0.1:{q.port}"
            print(f"  a tunnel to {q.hostname}, made with ssh", flush=True)
            self.tunnel = subprocess.Popen(["ssh", "-N", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15", "-L", way, (q.username + "@" if q.username else "") + q.hostname])
            atexit.register(self.tunnel.terminate)
        while True:  # until ssh has asked what it has to ask, and is through
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return http.client.HTTPConnection("127.0.0.1", self.port, timeout=300)
            except OSError:
                if self.tunnel.poll() is not None:
                    raise ConnectionError(f"ssh to {q.hostname} has ended") from None
                time.sleep(0.2)

    def ask(self, path, raw=False, **body):
        """The answer to one question. A server closes a line that has been quiet for a while: then once more on a new one"""
        for again in (True, False):
            fresh = self.line is None
            try:
                self.line = self.line or self.open()
                self.line.request("POST" if body else "GET", path, json.dumps(body) if body else None, {"Content-Type": "application/json"} if body else {})
                r = self.line.getresponse()
                text = r.read()
                break
            except (OSError, http.client.HTTPException) as e:
                if self.line:
                    self.line.close()
                self.line = None
                if fresh or not again:
                    raise ConnectionError(f"no answer ({e or type(e).__name__})") from None
        if r.status == 404 and raw:
            return None
        if r.status != 200:
            raise ConnectionError(f"{path}: {r.status} {text[:300].decode(errors='replace')}")
        return text if raw else json.loads(text)

    def stamp(self):
        if time.time() - self.last[0] > EVERY:
            s = self.ask("/v1/status")
            self.last = time.time(), (s["store"], s["generation"], s["commit_sequence"])
        return self.last[1]

    def all(self, what, kind, these=None):
        """All fibres or all links, page by page in the order of their uuid; or, of these, all that are still there"""
        some, fields = [], ["name", "meta", "approval_state", "fiber"] if what == "objects" else None
        ask = lambda **more: [dict(v, version_store=v.get("version_store") or q["status"]["store"]) for q in [self.ask(f"/v1/query/{what}", selection=dict(kind=kind, **more), fields=fields)] for v in q[what]]
        if these is not None:
            these = sorted(these)
            return [q for i in range(0, len(these), PAGE) for q in ask(uuids=these[i : i + PAGE], limit=len(these[i : i + PAGE]))]
        while True:
            page = ask(limit=PAGE, after_uuid=some[-1]["uuid"] if some else None)
            some += page
            if len(page) < PAGE:
                return some

    def changed(self):
        """What has changed since the last time: {"object": uuids, "relationship": uuids}, and how far the list went. None if the
        server cannot say it"""
        out, at = dict(object=set(), relationship=set()), self.at
        while at:
            q = self.ask("/v1/changes?" + urllib.parse.urlencode(dict(zip(("store", "generation", "sequence", "offset"), at))))
            if not q["cursor_valid"]:
                break
            for change in (v for c in q["commits"] for v in c["changes"]):
                out.setdefault(change["kind"], set()).add(change["uuid"])
            at = tuple(q["next"][k] for k in ("store", "generation", "sequence", "offset"))
            if not q["more"]:
                return out, at
        return None, None

    def points(self, revisions):
        """{geometry revision: the points of its line x y z, those of them that somebody has set (None: not told)}. Many at once; one by
        one what does not go into such an answer"""
        out, left = {}, list(revisions)
        while left:
            text, answered = self.ask("/v1/query/geometry", raw=True, revisions=left[:MANY], arrays=list(LINE), annotations=[]), []
            if text is not None:
                end = 8 + int.from_bytes(text[:8], "little")
                answered = json.loads(text[8:end])["revisions"]
            for q in answered or [dict(uuid=left[0], arrays={})]:
                about, got = q.get("descriptor"), {}
                if LINE[0] not in q["arrays"]:
                    about = self.ask(f"/v1/geometry/{q['uuid']}")
                for a in about["arrays"]:
                    if a["name"] in LINE:
                        at = q["arrays"].get(a["name"])
                        data = text[end + at["offset"] :][: at["length"]] if at else self.ask(f"/v1/geometry/{q['uuid']}/arrays/{a['name']}", raw=True)
                        got[a["name"]] = table(data, a["dtype"], a["shape"])
                if LINE[0] in got:
                    out[q["uuid"]] = got[LINE[0]], got.get(LINE[1])
            left = left[len(answered) or 1 :]
        return out

    def records(self):
        """What fibres() needs. After the first time only what has changed is asked for"""
        news, at = self.changed()
        if news is None:
            s = self.ask("/v1/status")  # what changes from now on is in the next list of changes
            at = s["store"], s["generation"], s["commit_sequence"], 0
            if self.at and self.at[:2] != at[:2]:
                self.known = {}
        for what, kind, keep in (("objects", "fiber", self.known), ("edges", "fiber_branch", self.links)):
            these = None if news is None else news["object" if what == "objects" else "relationship"]
            there = {q["uuid"]: q for q in self.all(what, kind, these) if q["approval_state"] != "rejected"} if these is None or these else {}
            for k in list(keep) if these is None else these:
                if k not in there:
                    keep.pop(k, None)
            if what == "edges":
                keep.update(there)
                continue
            new = [q for k, q in there.items() if k not in keep or keep[k][0] != q["version"]]
            for i in range(0, len(new), MANY):
                ask = [dict(store=q["version_store"], generation=q["version_generation"], object=q["uuid"], version=q["version"]) for q in new[i : i + MANY]]
                shape = {r["object"]: r["geometry_revision"] for r in self.ask("/v1/query/versions", versions=ask)["revisions"] if r}
                points = self.points(sorted({g for g in shape.values() if g}))
                for q in new[i : i + MANY]:
                    if q["uuid"] in shape:  # not if somebody has just changed it once more: it comes with the next look
                        keep[q["uuid"]] = q["version"], q, points.get(shape[q["uuid"]], (table(), None))
        self.at = at  # only now: if the server has gone in between, all of it is asked for again
        rows = [(k, q["name"], (q.get("fiber") or {}).get("family"), (q.get("fiber") or {}).get("manual_family"), q["meta"], *shape) for k, (_, q, shape) in sorted(self.known.items())]
        return rows, [(q["a"], q["b"], q["approval_state"] == "approved", q["meta"], q["a_anchor"].get("position"), q["b_anchor"].get("position")) for _, q in sorted(self.links.items())]


def connect(file):
    """The store in a file, read only"""
    address = pathlib.Path(os.path.abspath(file)).as_uri()
    for way in ("?mode=ro", "?mode=ro&immutable=1"):  # the second where nothing may be written beside the file, for a copy
        try:
            c = sqlite3.connect(address + way, uri=True, timeout=10)
            c.execute("PRAGMA trusted_schema=OFF")
            found = c.execute("PRAGMA user_version").fetchone()[0]
            break
        except sqlite3.OperationalError:
            if "immutable" in way:
                raise
    if found != SCHEMA:
        c.close()
        sys.exit(f"{file} has schema {found}, and only {SCHEMA} is known here. Its fibres can be exported in VC3D (Export Fibers) and taken from that file")
    return c


def one_array(c, about, name, places):
    """One array of a geometry: its bytes are kept in pieces, each under its hash, in one of these tables"""
    a, parts = about["arrays"][name], []
    for h in a["chunks"]:
        for place in places:
            found = c.execute(f"SELECT data FROM {place} WHERE hash=?", (bytes.fromhex(h),)).fetchone()
            if found:
                parts.append(found[0])
                break
        else:
            raise ValueError(f"a piece of a fibre is not in the store: {h}")
    return table(b"".join(parts), a["dtype"], a["shape"])


def records(file):
    """What fibres() needs, from a file"""
    name = lambda b: str(uuid.UUID(bytes=b))
    with closing(connect(file)) as c:
        c.execute("BEGIN")  # all of it as it is at one moment
        places = [n for n in ("geometry_chunks", "geometry_current_chunks") if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (n,)).fetchone()]
        rows = []
        for key, called, about, meta, family, manual in c.execute(
            "SELECT o.uuid, o.name, o.geometry_manifest, o.meta, f.family, f.manual_family FROM objects o LEFT JOIN fibers f ON f.object_id=o.id "
            "WHERE o.kind='fiber' AND o.state=0 AND o.approval_state<>'rejected' ORDER BY o.id").fetchall():
            about = json.loads(about or "{}")
            line, set_ = (one_array(c, about, k, places) if k in about.get("arrays", {}) else other for k, other in zip(LINE, (table(), None)))
            rows.append((name(key), called, family, manual, meta, line, set_))
        ends = [(name(a), name(b), said == APPROVED, meta, place[:3], place[3:]) for a, b, said, meta, *place in c.execute(
            "SELECT a_uuid, b_uuid, approval_state, meta, a_anchor_x, a_anchor_y, a_anchor_z, b_anchor_x, b_anchor_y, b_anchor_z FROM edges "
            "WHERE kind=? AND state=0 AND approval_state<>?", (BRANCH, REJECTED))]
    return rows, ends


def fibres(file):
    """All fibres of a store with their links, in the form in which VC3D exports them, but line_points are an array"""
    out, (rows, ends), read = {}, server(file).records() if served(file) else records(file), lambda meta: meta if isinstance(meta, dict) else json.loads(meta or "{}")
    for key, name, family, manual, meta, line, set_ in rows:
        meta, name = read(meta), name or key
        hv = dict((meta.get("source") or {}).get("hv_classification") or {}, **({"manual_tag" if manual else "automatic_tag": family} if family else {}))
        out[key] = dict(
            type="vc3d_fiber", version=4, uuid=key, filename=name if name.endswith(".json") else name + ".json", line_points=line.astype(float) if np else line,
            coordinates=meta.get("coordinates") or {}, hv_classification=hv, branches=[], adjacent_branches=[])
        if set_ is not None:  # the points that somebody has set; the rest of the line is what VC3D has traced between them and beyond
            out[key]["control_points"] = set_.astype(float) if np else set_
    for a, b, approved, meta, p, q in ends:
        if a in out and b in out and p and q and None not in (*p, *q):
            about = read(meta)
            kind = "adjacent_branches" if about.get("adjacent") else "branches"
            auto = bool(about.get("auto")) and not approved  # set by VC3D, and nobody has looked at it
            for one, other, near, far in ((a, b, p, q), (b, a, q, p)):
                out[one][kind].append(dict(branch_file=out[other]["filename"], target_uuid=other, control_point_position=list(near), branch_control_point_position=list(far), pending=not approved, auto=auto))
    return list(out.values())


def plain(fibre, digits=None):
    """A fibre of fibres() as VC3D writes it. digits: so many after the point are enough"""
    line, set_ = (v if v is None or isinstance(v, list) else v.tolist() for v in (fibre[LINE[0]], fibre.get(LINE[1])))
    if digits is not None:
        line, set_ = (v and [[round(x, digits) for x in p] for p in v] for v in (line, set_))
    return dict(fibre, **{LINE[0]: line}, **({} if set_ is None else {LINE[1]: [dict(position=p) for p in set_]}))


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    check(sys.argv[1])
    some = fibres(sys.argv[1])
    many = {k: sum(not q["auto"] for f in some for q in f[k]) // 2 for k in ("branches", "adjacent_branches")}
    auto = sum(q["auto"] for f in some for k in many for q in f[k]) // 2
    scans = sorted({str(f["coordinates"].get("volume_uuid")) for f in some})
    print(f"{len(some)} fibres, traced in {', '.join(scans)}; {many['branches']} links on one winding, {many['adjacent_branches']} to the next one, and {auto} that VC3D has set and nobody has looked at")
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w") as f:
            json.dump(dict(type="vc3d_fiber_collection", version=1, point_collections=[plain(q) for q in some]), f)


if __name__ == "__main__":
    main()
