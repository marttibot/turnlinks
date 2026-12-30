#!/usr/bin/env python3
"""tl_store.py: the fibres of VC3D's object store, from its file and from a server that keeps it.  Part of TurnLinks, MIT licence.

The server here is a stand-in that answers as docs/hosted.md and src/server/Server.cpp of the team's vc_object_store describe it,
and is as strict about what it is asked. If the programs ssh and sshd are there, it is asked through a tunnel as well."""

import getpass
import hashlib
import http.server
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from contextlib import closing

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE) + "/src"]
import tl_marks
import tl_store
from test_live import keep

STORE, GENERATION = str(uuid.UUID(int=7)), str(uuid.UUID(int=8))
OBJECT = "kind tag connected_to uuids edge_kinds limit offset bbox family min_length order_by after_uuid after_length include_retired coordinates volume target_scale include_unbound tag_groups without_tags".split()
EDGE = "kind tag approval_states endpoint_uuids uuids both_endpoints limit after_uuid include_retired adjacent applicable_only attachments".split()


class Stand:
    """Serves the store in a file. limit: bytes in one answer; old: a server that cannot answer for many geometries at once;
    history: does it know what has changed?"""

    def __init__(self, file, limit=1 << 26, old=False, history=True):
        self.file, self.limit, self.old, self.history, self.asked, self.versions, self.seen, self.sequence, self.commits = file, limit, old, history, [], {}, None, 0, []
        stand = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def reply(self, body=None):
                try:
                    code, text = stand.answer(self.path, body)
                except (ValueError, KeyError, TypeError) as e:
                    code, text = 400, dict(error=str(e))
                except sqlite3.Error as e:
                    code, text = 503, dict(error=str(e))
                text = text if isinstance(text, bytes) else json.dumps(text).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(text)))
                self.end_headers()
                self.wfile.write(text)

            def do_GET(self):
                self.reply()

            def do_POST(self):
                self.reply(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

        self.fail = None  # a question that is not answered, once
        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.http.server_port
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()

    def rows(self):
        """What is in the file: fibres and links, each with a version that grows whenever something about it changes"""
        with closing(sqlite3.connect(self.file)) as c:
            name = lambda b: str(uuid.UUID(bytes=b))
            objects = [(name(u), *q) for u, *q in c.execute("SELECT uuid, state, name, meta, approval_state, geometry_manifest, family, manual_family FROM objects JOIN fibers ON object_id=id ORDER BY uuid")]
            edges = [(name(u), name(a), name(b), *q) for u, a, b, *q in c.execute("SELECT uuid, a_uuid, b_uuid, approval_state, meta, a_anchor_x, a_anchor_y, a_anchor_z, b_anchor_x, b_anchor_y, b_anchor_z FROM edges WHERE state=0 ORDER BY uuid")]
            chunks = dict(c.execute("SELECT hash, data FROM geometry_chunks"))
        for q in objects:
            if self.versions.get(q[0], (0, None))[1] != q:
                self.versions[q[0]] = self.versions.get(q[0], (0, None))[0] + 1, q
        if self.seen != (objects, edges):
            was = [{q[0]: q for q in v} for v in self.seen or ((), ())]
            self.seen, self.sequence = (objects, edges), self.sequence + 1
            now = [{q[0]: q for q in v} for v in self.seen]
            self.commits.append(dict(sequence=self.sequence, complete=True, changes=[dict(kind=k, uuid=u, version=1, deleted=u not in b) for k, a, b in zip(("object", "relationship"), was, now) for u in {**a, **b} if a.get(u) != b.get(u)]))
        return objects, edges, chunks

    def answer(self, path, body):
        objects, edges, chunks = self.rows()
        self.asked.append((path, body))
        if path == self.fail:
            self.fail = None
            return 503, dict(error="server busy; retry")
        status = dict(store=STORE, generation=GENERATION, commit_sequence=self.sequence, feed_start=0, history_enabled=True, extensions_present=False)
        if path == "/v1/status":
            return 200, status
        if path.startswith("/v1/changes?"):  # one commit in every answer
            q = {k: v[0] for k, v in urllib.parse.parse_qs(path.split("?")[1]).items()}
            known = self.history and (q["store"], q["generation"]) == (STORE, GENERATION)
            new = [c for c in self.commits if c["sequence"] > int(q["sequence"])]
            return 200, dict(cursor_valid=known, more=len(new) > 1, commits=new[:1] if known else [], next=dict(store=STORE, generation=GENERATION, sequence=new[0]["sequence"] if new else int(q["sequence"]), offset=0))
        geometry = {str(uuid.UUID(hashlib.md5((q[0] + q[5]).encode()).hexdigest())): (q[0], json.loads(q[5])["arrays"]) for q in objects}
        revision = {q[0]: str(uuid.UUID(hashlib.md5((q[0] + q[5]).encode()).hexdigest())) for q in objects}
        data = lambda a: b"".join(chunks[bytes.fromhex(h)] for h in a["chunks"])
        about = lambda g: dict(uuid=g, object=geometry[g][0], arrays=[dict(name=n, dtype=a["dtype"], shape=a["shape"], byte_length=len(data(a))) for n, a in geometry[g][1].items()])

        def known(what, keys):
            if set(what) - set(keys):
                raise ValueError(f"unknown key {set(what) - set(keys)}")

        def page(some, choice):
            if not 0 < int(choice["limit"]) <= 10000:
                raise ValueError("query limit is required and at most 10000; page larger selections")
            return [q for q in some if q[0] > (choice.get("after_uuid") or "") and (not choice.get("uuids") or q[0] in choice["uuids"])][: choice["limit"]]

        if path == "/v1/query/objects":
            known(body, ["selection", "fields"])
            known(body["selection"], OBJECT)
            assert body["selection"]["kind"] == "fiber"
            out = []
            for u, _, name, meta, said, _, family, manual in page([q for q in objects if q[1] == 0], body["selection"]):
                q = dict(name=name, meta=meta, approval_state=said, fiber=dict(family=family, manual_family=bool(manual), length=1.0), tags=[], created_by="somebody")
                q = {k: v for k, v in q.items() if body["fields"] is None or k in body["fields"]}
                out.append(dict(q, uuid=u, kind="fiber", version=self.versions[u][0], version_generation=GENERATION, version_store=STORE))
            return 200, dict(status=status, objects=out)
        if path == "/v1/query/edges":
            known(body, ["selection", "fields"])
            known(body["selection"], EDGE)
            assert body["selection"]["kind"] == "fiber_branch"
            word = {0: "pending", 1: "approved", 2: "rejected"}
            return 200, dict(status=status, edges=[
                dict(uuid=u, kind="fiber_branch", a=a, b=b, approval_state=word[said], meta=meta, a_anchor=dict(position=p[:3]), b_anchor=dict(position=p[3:]), tags=[])
                for u, a, b, said, meta, *p in page(edges, body["selection"])])
        if path == "/v1/query/versions":
            known(body, ["versions"])
            out = []
            for q in body["versions"]:
                known(q, ["store", "generation", "object", "version"])
                there = (q["store"], q["generation"]) == (STORE, GENERATION) and self.versions.get(q["object"], (0,))[0] == q["version"]
                out.append(dict(uuid=str(uuid.uuid4()), object=q["object"], geometry_revision=revision[q["object"]], version=q["version"], record={}) if there else None)
            return 200, dict(status=status, revisions=out)
        if path == "/v1/query/geometry" and not self.old:
            header, parts = [], b""
            for g in body["revisions"]:
                entry = dict(uuid=g, descriptor=about(g), arrays={}, annotations={})
                more = b""
                for n in sorted(set(body["arrays"]) & set(geometry[g][1])):
                    entry["arrays"][n] = dict(offset=len(parts) + len(more), length=len(data(geometry[g][1][n])))
                    more += data(geometry[g][1][n])
                if len(parts) + len(more) > self.limit:
                    if header:
                        break
                    entry, more = dict(uuid=g, descriptor=None, oversized=True, arrays={}, annotations={}), b""
                header.append(entry)
                parts += more
            text = json.dumps(dict(revisions=header, answered=len(header))).encode()
            return 200, len(text).to_bytes(8, "little") + text + parts
        q = path.split("/")
        if q[:3] == ["", "v1", "geometry"] and q[3] in geometry:
            return 200, about(q[3]) if len(q) == 4 else data(geometry[q[3]][1][q[5]])
        return 404, dict(error="not found")


def same(p, q):
    if isinstance(p, np.ndarray):
        return np.array_equal(p, q)
    if isinstance(p, dict):
        return p.keys() == q.keys() and all(same(p[k], q[k]) for k in p)
    if isinstance(p, list):
        return len(p) == len(q) and all(same(a, b) for a, b in zip(p, q))
    return p == q


def sorted_out(fibres):
    """The same in an order that does not depend on where it comes from"""
    order = lambda q: json.dumps(q, sort_keys=True)
    return sorted((dict(f, branches=sorted(f["branches"], key=order), adjacent_branches=sorted(f["adjacent_branches"], key=order)) for f in fibres), key=lambda f: f["uuid"])


def some_fibres(rng, many=9):
    out = {f"fibre{i}": dict(line_points=np.cumsum(rng.normal(size=(40 + 30 * i, 3)), 0), hv_classification=dict(automatic_tag="hv"[i % 2]), branches=[], adjacent_branches=[]) for i in range(many)}
    for i in range(1, many):  # the points that somebody has set; the first fibre comes from an older file that does not tell of them
        out[f"fibre{i}"]["control_points"] = out[f"fibre{i}"]["line_points"][[4, 20, 30]]
    for i, j, kind, auto in ((0, 1, "branches", False), (1, 2, "adjacent_branches", False), (2, 5, "branches", True), (3, 4, "branches", False), (6, 8, "adjacent_branches", False), (0, 7, "branches", False)):
        p, q = (out[f"fibre{k}"]["line_points"][5].tolist() for k in (i, j))
        for one, other, near, far in ((i, j, p, q), (j, i, q, p)):
            out[f"fibre{one}"][kind].append(dict(branch_file=f"fibre{other}.json", control_point_position=near, branch_control_point_position=far, auto=auto))
    return out


def tunnel(check, folder, port, there):
    """The same through ssh, as VC3D does it"""
    if not all(map(shutil.which, ("ssh", "sshd", "ssh-keygen"))):
        return print("  no ssh and sshd here: the tunnel is not tried")
    for key in ("host", "mine"):
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{folder}/{key}"], check=True)
    if os.getuid() == 0:  # only then sshd asks for this folder
        os.makedirs("/run/sshd", exist_ok=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        door = s.getsockname()[1]
    with open(folder + "/sshd_config", "w") as f:
        f.write(f"Port {door}\nListenAddress 127.0.0.1\nHostKey {folder}/host\nAuthorizedKeysFile {folder}/mine.pub\nStrictModes no\nPidFile none\nUsePAM no\nPermitRootLogin yes\n")
    with open(folder + "/ssh", "w") as f:  # the settings that somebody has in ~/.ssh/config
        f.write(f'#!/bin/sh\nexec {shutil.which("ssh")} -p {door} -i {folder}/mine -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "$@"\n')
    os.chmod(folder + "/ssh", 0o755)
    keeper, path = subprocess.Popen([shutil.which("sshd"), "-D", "-e", "-f", folder + "/sshd_config"], stderr=subprocess.DEVNULL), os.environ["PATH"]
    os.environ["PATH"] = folder + os.pathsep + path
    try:
        time.sleep(1)
        address = f"ssh://{getpass.getuser()}@127.0.0.1:{port}"
        check("through ssh", same(sorted_out(tl_store.fibres(address)), there))
        way = tl_store.server(address).tunnel
        way.terminate()
        way.wait()
        check("a tunnel that has broken is made again", same(sorted_out(tl_store.fibres(address)), there))
        tl_store.server(address).tunnel.terminate()
    finally:
        os.environ["PATH"] = path
        keeper.terminate()


def main():
    bad = []

    def check(what, good):
        print(f"  {'ok ' if good else 'BAD'} {what}", flush=True)
        bad.extend([] if good else [what])

    with tempfile.TemporaryDirectory() as folder:
        file, some = folder + "/project.vcobj", some_fibres(np.random.default_rng(3))
        keep(file, some)
        with closing(sqlite3.connect(file)) as c, c:
            c.execute("UPDATE objects SET approval_state='rejected' WHERE name='fibre3'")
            c.execute("UPDATE objects SET state=1 WHERE name='fibre8'")
            c.execute("UPDATE objects SET meta=? WHERE name='fibre2'", (json.dumps(dict(coordinates=dict(volume_uuid="20260101000000", scale_factor=0.5), source=dict(hv_classification=dict(automatic_tag="h", score=0.5)))),))
            c.execute("UPDATE edges SET approval_state=2 WHERE a_uuid=? AND b_uuid=?", [hashlib.md5(n).digest() for n in (b"fibre0", b"fibre7")])
            c.execute("UPDATE edges SET approval_state=1 WHERE a_uuid=? AND b_uuid=?", [hashlib.md5(n).digest() for n in (b"fibre2", b"fibre5")])
        there = sorted_out(tl_store.fibres(file))
        links = [sum(len(f[k]) for f in there) for k in ("branches", "adjacent_branches")]
        check("a file: 7 of 9 fibres, 2 links on one winding and 1 to the next, each told by both", (len(there), links) == (7, [4, 2]))
        cut, whole = {f["uuid"]: f["line_points"] for f in tl_marks.fibres(file)}, {f["uuid"]: (f["line_points"], "control_points" in f) for f in there}
        check("a fibre counts from the first to the last point that somebody has set", cut.keys() == whole.keys() and {told for _, told in whole.values()} == {False, True} and all(np.array_equal(cut[k], p[4:31] if told else p) for k, (p, told) in whole.items()))
        check("a link that VC3D has set counts once somebody has approved it", all(not q["auto"] for f in there for q in f["branches"]))
        tl_store.PAGE, tl_store.MANY, tl_store.EVERY = 2, 3, 0
        for name, how in (("a server", {}), ("answers with little room", dict(limit=9000)), ("an older server", dict(old=True)), ("a server that keeps no history", dict(history=False))):
            stand = Stand(file, **how)
            address = f"http://127.0.0.1:{stand.port}"
            check(f"{name}: the same as from the file", tl_store.is_one(address) and same(sorted_out(tl_store.fibres(address)), there))
            before, asked = tl_store.stamp(address), len(stand.asked)
            check(f"{name}: nothing new, nothing is fetched", tl_store.stamp(address) == before and same(sorted_out(tl_store.fibres(address)), there) and not any("versions" in p or "geometry" in p or "query" in p and stand.history for p, _ in stand.asked[asked:]))
            stand.close()
        stand = Stand(file)
        address = f"http://127.0.0.1:{stand.port}"
        tl_store.fibres(address)
        before, asked = tl_store.stamp(address), len(stand.asked)
        with closing(sqlite3.connect(file)) as c, c:
            line = np.arange(60, dtype="<f8").reshape(20, 3)
            h = hashlib.sha256(line.tobytes()).digest()
            c.execute("INSERT INTO geometry_chunks VALUES (?, ?)", (h, line.tobytes()))
            c.execute("UPDATE objects SET geometry_manifest=? WHERE name='fibre4'", (json.dumps(dict(arrays=dict(line_points=dict(dtype="<f8", shape=[20, 3], chunks=[h.hex()])))),))
        tl_store.stamp(address)  # two changes one after the other
        with closing(sqlite3.connect(file)) as c, c:
            c.execute("UPDATE objects SET state=1 WHERE name='fibre6'")
            c.execute("UPDATE objects SET state=0 WHERE name='fibre8'")
            c.execute("DELETE FROM edges WHERE a_uuid=? AND b_uuid=?", [hashlib.md5(n).digest() for n in (b"fibre0", b"fibre1")])
            c.execute("UPDATE edges SET approval_state=0 WHERE approval_state=2")
        there = sorted_out(tl_store.fibres(file))
        check("fibres and links have changed, come and gone: it is seen", tl_store.stamp(address) != before and same(sorted_out(tl_store.fibres(address)), there))
        new = [(p.split("/")[-1], len((b["selection"].get("uuids") or "all") if "selection" in b else b.get("revisions", b.get("versions")))) for p, b in stand.asked[asked:] if b]
        check(f"and only this is asked for: {new}", new == [("objects", 2), ("objects", 1), ("versions", 2), ("geometry", 2), ("edges", 2)])
        with closing(sqlite3.connect(file)) as c, c:
            c.execute("UPDATE objects SET name='another name' WHERE name='fibre4'")
        stand.fail, there, said = "/v1/query/geometry", sorted_out(tl_store.fibres(file)), None
        try:
            tl_store.fibres(address)
        except OSError as e:
            said = str(e)
        check(f"a server that is busy in between ({said}): the next time all of it is there", "503" in (said or "") and same(sorted_out(tl_store.fibres(address)), there))
        tunnel(check, folder, stand.port, there)
        stand.close()
        tl_store.server(address).line.close()
        try:
            tl_store.stamp(address)
            check("a server that has gone", False)
        except OSError as e:
            check(f"a server that has gone: {e}", True)
        for wrong in ("ssh://-oProxyCommand=x:1", "ssh://host", "http://"):
            try:
                tl_store.server(wrong).open()
                check(wrong, False)
            except ValueError:
                pass
    print("store: " + ("ok" if not bad else f"{len(bad)} BAD"))
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
