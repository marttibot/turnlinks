#!/usr/bin/env python3
"""Fibres, and the links between them, as VC3D keeps them: in its object store (*.vcobj).  Part of TurnLinks, MIT licence.

usage: tl_store.py STORE.vcobj [OUT.json]      says what is in it; OUT.json: its fibres as VC3D's "Export Fibers" writes them

A store is an SQLite file, and VC3D saves everything in it at once that somebody traces or links. It is only read here, also while
VC3D or its server has it open. Fibres that are retired or deleted, and links that somebody has rejected, are left out. The format
is schema 22 of the team's vc_object_store (docs/store-format.md there); the program says so if a store has another one.
"""

import json
import os
import sqlite3
import sys
import urllib.parse
import uuid
from contextlib import closing

import numpy as np

SCHEMA = 22
BRANCH, APPROVED, REJECTED = 5, 1, 2  # kind of an edge between two fibres; what somebody has said about it


def is_one(file):
    """Is this file a store?"""
    if not os.path.isfile(file):
        return False
    with open(file, "rb") as f:
        return f.read(16) == b"SQLite format 3\0"


def stamp(file):
    """Changes whenever something is saved: a store keeps what is new in a second file beside it for a while"""
    s = [os.stat(f) for f in (file, file + "-wal") if os.path.exists(f)]
    return tuple((q.st_mtime_ns, q.st_size) for q in s)


def connect(file):
    """The store, read only"""
    address = "file:" + urllib.parse.quote(os.path.abspath(file))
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


def array(c, about, name, places):
    """One array of a geometry: its bytes are kept in pieces, each under its hash, in one of these tables"""
    a, parts = about["arrays"][name], []
    for h in a["chunks"]:
        for table in places:
            found = c.execute(f"SELECT data FROM {table} WHERE hash=?", (bytes.fromhex(h),)).fetchone()
            if found:
                parts.append(found[0])
                break
        else:
            raise ValueError(f"a piece of a fibre is not in the store: {h}")
    return np.frombuffer(b"".join(parts), a["dtype"]).reshape(a["shape"])


def fibres(file):
    """All fibres of a store with their links, in the form in which VC3D exports them, but line_points are an array"""
    out, called = {}, {}
    with closing(connect(file)) as c:
        c.execute("BEGIN")  # all of it as it is at one moment
        places = [n for n in ("geometry_chunks", "geometry_current_chunks") if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (n,)).fetchone()]
        rows = c.execute("SELECT o.uuid, o.name, o.geometry_manifest, o.meta, f.family, f.manual_family FROM objects o LEFT JOIN fibers f ON f.object_id=o.id WHERE o.kind='fiber' AND o.state=0 ORDER BY o.id").fetchall()
        for key, name, about, meta, family, manual in rows:
            about, meta = json.loads(about or "{}"), json.loads(meta or "{}")
            source, name = meta.get("source") or {}, name or str(uuid.UUID(bytes=key))
            called[key] = name if name.endswith(".json") else name + ".json"
            line = array(c, about, "line_points", places) if "line_points" in about.get("arrays", {}) else np.zeros((0, 3))
            out[key] = dict(
                type="vc3d_fiber", version=4, uuid=str(uuid.UUID(bytes=key)), filename=called[key], line_points=line.astype(float), coordinates=meta.get("coordinates") or {},
                hv_classification=dict(source.get("hv_classification") or {}, **({"manual_tag" if manual else "automatic_tag": family} if family else {})), branches=[], adjacent_branches=[])
        for a, b, said, meta, *place in c.execute(
            "SELECT a_uuid, b_uuid, approval_state, meta, a_anchor_x, a_anchor_y, a_anchor_z, b_anchor_x, b_anchor_y, b_anchor_z FROM edges WHERE kind=? AND state=0 AND approval_state<>?", (BRANCH, REJECTED)):
            if a in out and b in out and None not in place:
                about = json.loads(meta or "{}")
                kind = "adjacent_branches" if about.get("adjacent") else "branches"
                auto = bool(about.get("auto")) and said != APPROVED  # set by VC3D, and nobody has looked at it
                for one, other, p, q in ((a, b, place[:3], place[3:]), (b, a, place[3:], place[:3])):
                    out[one][kind].append(dict(branch_file=called[other], target_uuid=out[other]["uuid"], control_point_position=p, branch_control_point_position=q, pending=said != APPROVED, auto=auto))
    return list(out.values())


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    some = fibres(sys.argv[1])
    many = {k: sum(not q["auto"] for f in some for q in f[k]) // 2 for k in ("branches", "adjacent_branches")}
    auto = sum(q["auto"] for f in some for k in many for q in f[k]) // 2
    scans = sorted({str(f["coordinates"].get("volume_uuid")) for f in some})
    print(f"{len(some)} fibres, traced in {', '.join(scans)}; {many['branches']} links on one winding, {many['adjacent_branches']} to the next one, and {auto} that VC3D has set and nobody has looked at")
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w") as f:
            json.dump(dict(type="vc3d_fiber_collection", version=1, point_collections=[dict(q, line_points=q["line_points"].tolist()) for q in some]), f)


if __name__ == "__main__":
    main()
