#!/usr/bin/env python3
""".github/correct.py, which fetches and finds what somebody gives to the two buttons (correct.yml, whole.yml): windings as a folder on the web and in
an archive, beside other surfaces, in another scan of the scroll and in another level; zipped fibres; and what it says when something is missing"""

import functools
import http.server
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import threading
import zipfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import tl_vc3d  # noqa: E402

PROGRAM = os.path.join(HERE, "..", ".github", "correct.py")
CONFIG = os.path.join(HERE, "..", "configs", "{}.json")
ALL = []


def ok(what, good, more=""):
    ALL.append(bool(good))
    print("ok   " if good else "FALSE", what + (f": {more}" if more and (not good or more.startswith("off by")) else ""), flush=True)


def ask(*words):
    r = subprocess.run([sys.executable, PROGRAM, *words], capture_output=True, text=True)
    return r.returncode, dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line), r.stderr


def surface(folder, p, **meta):
    os.makedirs(folder)
    for c, v in zip("xyz", p):
        tifffile.imwrite(f"{folder}/{c}.tif", v.astype(np.float32))
    with open(folder + "/meta.json", "w") as f:
        json.dump(dict(meta, format="tifxyz", scale=[0.125, 0.125]), f)


def windings(root, names, volume="", matrix=None, per=1, high=14000, **meta):
    """Made-up places of our scan, written as they lie in another one, whose voxels are per times as large; the first two rows are holes"""
    rng, want = np.random.default_rng(0), []
    for n in names:
        p = np.stack([rng.uniform(1000, 5000, (12, 20)), rng.uniform(1000, 5000, (12, 20)), rng.uniform(2000, high, (12, 20))])
        q = np.array([tl_vc3d.through(matrix, v) for v in p.reshape(3, -1).T]).T.reshape(p.shape) if matrix else p
        q = (q + 0.5) / per - 0.5
        q[:, :2] = -1
        surface(f"{root}/{n}", q, **meta, **({"volume": volume} if volume else {}))
        want.append(p)
    return want


def off(folder, names, want):
    """How far the places lie from where they belong, at most; and whether the holes are still holes"""
    got = [np.stack([tifffile.imread(f"{folder}/{n}/{c}.tif") for c in "xyz"]) for n in names]
    return max(np.abs(g - w)[:, 2:].max() for g, w in zip(got, want)), all((g[:, :2] == -1).all() for g in got)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    names = [f"w{i:03d}" for i in range(1, 13)]
    with tempfile.TemporaryDirectory() as t:
        web = f"{t}/web"
        windings(f"{web}/wraps", names)
        os.remove(f"{web}/wraps/w003/meta.json")  # a file that need not be there
        surface(f"{web}/wraps/previews", np.zeros((3, 2, 2)))  # a folder that is no winding
        windings(f"{t}/pack/turns", [f"turn_{i:02d}" for i in range(12)])
        windings(f"{t}/pack/second_layers", [f"turn_{i:02d}" for i in range(20)])
        windings(f"{t}/pack/patches", [f"patch_{i:03d}" for i in range(40)])
        with zipfile.ZipFile(f"{web}/pack.zip", "w") as z:
            for d, _, files in os.walk(f"{t}/pack"):
                for f in files:
                    z.write(f"{d}/{f}", os.path.relpath(f"{d}/{f}", t))
        with tarfile.open(f"{web}/pack.tar.xz", "w:xz") as z:
            z.add(f"{t}/pack/turns", "x/turns")
        with zipfile.ZipFile(f"{web}/store.vcobj.zip", "w") as z:
            z.writestr("a/objects.vcobj", "nothing")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=web))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        at = f"http://127.0.0.1:{server.server_port}"

        code, _, said = ask("--fetch", at + "/wraps/", f"{t}/1")
        ok("a folder on the web: its windings, and nothing else", code == 0 and sorted(os.listdir(f"{t}/1/windings")) == names, said.strip()[-200:])
        code, got, said = ask("--find", f"{t}/1", "", "my own", "2.4", CONFIG.format("PHerc0332"))
        with open(f"{t}/1/windings/w003/meta.json") as f:
            size = json.load(f)["voxel_size_um"]
        ok("the size of a voxel that is given goes to all of them, and the name can be used in a file", code == 0 and size == 2.4 and got["CALLED"] == "my-own", said.strip()[-200:])
        for file in "pack.zip", "pack.tar.xz":
            code, _, said = ask("--fetch", f"{at}/{file}", f"{t}/{file}.d")
            code2, got, said2 = ask("--find", f"{t}/{file}.d", "", "x", "", CONFIG.format("PHerc0332"))
            ok(f"{file}: the windings, not the more numerous surfaces beside them", code == code2 == 0 and got["FOLDER"].endswith("/turns"), (said + said2).strip()[-160:])
        code, got, said = ask("--find", f"{t}/pack.zip.d", "second_layers", "x", "", CONFIG.format("PHerc0332"))
        ok("but the folder that somebody names", code == 0 and got["FOLDER"].endswith("/second_layers"), said.strip()[-160:])
        code, _, said = ask("--fetch", at + "/nothing.zip", f"{t}/3")
        ok("an address where nothing is: it says so", code != 0 and "::error::" in said and "could not be fetched" in said)
        code, got, said = ask("--fibres", at + "/store.vcobj.zip", f"{t}/4", "PHerc0332")
        ok("a zipped store of fibres", code == 0 and got["GIVEN"].endswith("a/objects.vcobj"), said.strip()[-200:])

        # windings of another scan, or in voxels of another level, land where they belong
        for what, scroll, volume, per, high, um in (
            ("the reconstruction of December", "PHerc0358", "20261223203033-9.362um-1.2m-113keV-vctomo", 1, 14000, 9.362),
            ("the same, voxels twice as large", "PHerc0358", "20261223203033-9.362um-1.2m-113keV-vctomo", 2, 14000, 18.724),
            ("an older scan with a bend", "PHerc1451", "20250521151225-8.640um-1.2m-116keV", 1, 60000, 8.64),
        ):
            root = f"{t}/{scroll}{per}{high}"
            want = windings(root + "/wraps", names, volume, tl_vc3d.scan_of(volume)[1], per, high, voxel_um=um)
            code, got, said = ask("--find", root, "", "x", "", CONFIG.format(scroll))
            far, holes = off(root + "/wraps", names, want) if code == 0 else (np.inf, False)
            ok(f"{scroll}, {what}: led to the scan in which we have numbered it", far < 0.02 and holes, f"off by at most {far:.4f} voxels" if code == 0 else said.strip()[-200:])
        root = f"{t}/strange"
        windings(root + "/wraps", names, "20260411134726-2.400um")
        code, _, said = ask("--find", root, "", "x", "", CONFIG.format("PHerc0358"))
        ok("windings of another scroll: it says so", code != 0 and "::error::These windings lie in the volume 20260411134726" in said, said.strip()[-120:])
        windings(f"{t}/strip", ["strip-000"])
        code, _, said = ask("--find", t + "/strip", "", "x", "", CONFIG.format("PHerc0332"))
        ok("one long strip: it says what is needed", code != 0 and "::error::" in said and "has to be cut into windings first" in said)
        server.shutdown()
    print("button:", "ok" if all(ALL) else "NOT ok")
    sys.exit(not all(ALL))


if __name__ == "__main__":
    main()
