#!/usr/bin/env python3
"""A traced fibre in the page that solves in the browser (web/): on the artificial scroll in which a sector has slipped, it must mend its
sheet at whatever depth it runs, and where the numbers are right it must change nothing. Needs node."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "src"))
import tl_marks  # noqa: E402

UM, UNIT, MIDDLE = 2.4, 19.2, 400  # voxels of the fibre and of the run, um; the page wants no places below 0


def fibre(file, sheet, layer, deeper, low=0.1, high=3.9):
    """A fibre round the scroll, so many voxels further out than usual. Somebody has set nine points on it, VC3D goes on beyond them"""
    a = np.arange(low, high, 0.02)
    r = 9.0 * (sheet + a / (2 * np.pi)) + 0.8 + deeper
    p = ((np.c_[MIDDLE + r * np.cos(a), MIDDLE + r * np.sin(a), np.full(len(a), layer * T.HEIGHT)] + 0.5) * UNIT / UM - 0.5).tolist()
    with open(file, "w") as f:
        json.dump(dict(type="vc3d_fiber", filename="one.json", line_points=p, control_points=[dict(position=p[i]) for i in np.linspace(3, len(p) - 4, 9).astype(int)]), f)
    return file


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    if not shutil.which("node"):
        return print("  node is not installed: the page is not tested")
    with tempfile.TemporaryDirectory() as folder:
        T.artificial_scroll(folder, seed=5, slip=(1.3, 2.7, 130, 200))
        chunks, scan = T.chunks_of(folder), folder + "/20250101000000-2.400um-x.zarr"
        for c in chunks:
            sl = np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14)
            sl[:, 3:5] += MIDDLE
            sl.tofile(f"{folder}/{c}.sl")
        with open(folder + "/solve.cfg", "w") as f:
            f.write(f"chirality 1\ncut 0\ncore 0 {MIDDLE} {MIDDLE}\n")
        with open(folder + "/run.json", "w") as f:
            json.dump(dict(scroll="artificial", chunks=chunks, chunk_layers=2, z0=0, z1=13 * T.HEIGHT, core=[[0, MIDDLE, MIDDLE], [400, MIDDLE, MIDDLE]], chirality=1, cut=0, ct=scan, surface="s-L2-x", level=1), f)
        os.makedirs(scan + "/3")  # an empty scan: the page shows none
        with open(scan + "/3/.zarray", "w") as f:
            json.dump(dict(zarr_format=2, shape=[13 * T.HEIGHT, 2 * MIDDLE, 2 * MIDDLE], chunks=[64] * 3, dtype="|u1", compressor=None, fill_value=0, order="C", filters=None, dimension_separator="/"), f)
        T.label(folder, SC="32")
        with open(os.path.join(HERE, "..", "web", "in_page.js")) as f:
            rule = re.search(r"HEIGHT = ([\d.]+), CATCH = A\.um > ([\d.]+) \? ([\d.]+) : HEIGHT,", f.read())
        check("a piece belongs to a fibre as far from it as in tl_marks.py", bool(rule) and tuple(map(float, rule.groups())) == (tl_marks.TRACED[0], tl_marks.FINE, tl_marks.TRACED[1]))
        web, env, deeper = os.path.join(HERE, "..", "web"), dict(os.environ, SC="32"), (0, 2, -2, 3.5)  # 2 voxels are 40 um
        files = [fibre(f"{folder}/slipped{i}.json", 19, 7, d) for i, d in enumerate(deeper)] + [fibre(f"{folder}/right{i}.json", 19, 7, d, 3.2, 6.2) for i, d in enumerate(deeper)]
        for command in ([sys.executable, web + "/export_live.py", folder, folder + "/page", "--whole", "--tiles", "none"], ["node", web + "/test_depth.mjs", folder + "/page", folder + "/seen.json", *files]):
            said = subprocess.run(command, env=env, capture_output=True, text=True)
            assert said.returncode == 0, said.stdout[-3000:] + said.stderr[-3000:]
        with open(folder + "/seen.json") as f:
            seen = json.load(f)
    slipped, right = seen[: len(deeper)], seen[len(deeper) :]
    check(f"a fibre through the sector that has slipped moves {len(slipped[0]['moved'])} pieces", len(slipped[0]["moved"]) > 50)
    check(f"the same ones if it runs up to 70 um further out or in than usual: {[len(q['moved']) for q in slipped]}", all(q["moved"] == slipped[0]["moved"] for q in slipped))
    check("where the numbers are right it is set, and moves nothing", all(q["set"] == 1 and not q["moved"] for q in right))
    check("saved once more, it is still the same fibre", all(q["again"] is None and q["known"] for q in seen))
    check("the points that somebody has set lie on its line", all(q["beside"] < 1.5 for q in seen))
    check("taken out, everything is as before", all(q["back"] for q in seen))
    print("depth of a fibre in the page:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
