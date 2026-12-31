#!/usr/bin/env python3
"""tl_witness.py on an artificial scroll in which all sheets of a sector have slipped by one number. Another unrolling is right there, but
wrong in another sector. It begins elsewhere and counts its windings from the rim inward. With it as a witness the numbers must be
better than each of the two."""

import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402

sys.path.insert(0, T.SRC)
import tl_parts  # noqa: E402
import tl_witness  # noqa: E402
from tl_marks import RECORD  # noqa: E402

SPACING, SEAM = 9.0, 0.7


def unrolling(folder, wrong, windings=range(2, 36), height=340):
    """The true windings as tifxyz in voxels of 2.4 um; in the sector `wrong` the outer half lies on the next sheet"""
    for n in windings:
        a = np.arange(SEAM, SEAM + 2 * np.pi, 5 / (SPACING * (n + 1)))
        off = ((a % (2 * np.pi) > wrong[0]) & (a % (2 * np.pi) < wrong[1])) * (n > 17)
        r = SPACING * (n + off + a / (2 * np.pi))
        z = np.arange(-6, height, 6.0)
        p = np.broadcast_arrays((r * np.cos(a))[None], (r * np.sin(a))[None], z[:, None])
        os.makedirs(f"{folder}/w+{100 - n:03d}")
        for name, v in zip("xyz", p):  # the middle of the scroll lies at 400, 400, so that all positions are above 0
            v = (v + (400 if name != "z" else 40) + 0.5) * 8 - 0.5
            tifffile.imwrite(f"{folder}/w+{100 - n:03d}/{name}.tif", v.astype(np.float32))


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as folder:
        truth = T.artificial_scroll(folder, seed=5, slip=(1.3, 2.7, 130, 200))
        chunks = T.chunks_of(folder)
        for c in chunks:  # the same shift as in unrolling()
            s = np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14)
            s[:, 2:5] += 40, 400, 400
            s.tofile(f"{folder}/{c}.sl")
        with open(folder + "/solve.cfg", "w") as f:
            f.write("chirality 1\ncut 0\ncore 0 400 400\n")
        about = dict(chunks=chunks, core=[[0, 400, 400], [500, 400, 400]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        _, before = T.label(folder)
        unrolling(folder + "/other", (3.6, 4.6))
        said = subprocess.run([sys.executable, T.SRC + "/tl_witness.py", folder, f"other={folder}/other"], capture_output=True, text=True)
        assert said.returncode == 0, said.stderr
        print(said.stdout.strip())
        check("it says where the other one begins and that it counts inward", "begin at 40 degrees, counted inward" in said.stdout)
        heard = np.concatenate([np.fromfile(f"{folder}/{c}.wit", np.int16).reshape(-1, 2) for c in chunks])
        there = heard[:, 1] > 0
        alone = 100 * T.equal(heard[there, 0], truth[there])
        r, after = T.label(folder)
        a, b = (100 * T.equal(v, truth) for v in (before, after))
        check(f"right numbers: {a:.1f} % before, {alone:.1f} % on the other one, {b:.1f} % with it as a witness", b > max(a, alone) + 1 and b > 98)
        check("the result is a proven minimum", r["proven_minimum"])
        # two more that are only looked at: the numbers and their state stay, and all are there side by side
        unrolling(folder + "/right", (9, 9))
        ask = lambda *what: subprocess.run([sys.executable, T.SRC + "/tl_witness.py", folder, *what], capture_output=True, text=True)
        with open(folder + "/run.json") as f:
            os.environ.update({k: str(v) for k, v in json.load(f)["settings"].items()})
        state = tl_parts.inputs(folder)[3]
        for what in (f"right={folder}/right", f"again={folder}/other", f"right={folder}/right"):
            said = ask(what, "--look")
            assert said.returncode == 0, said.stderr
        with open(folder + "/run.json") as f:
            about = json.load(f)
        all_ = np.concatenate([tl_witness.said(folder, c, about) for c in chunks])
        good = all_[:, 2, 1] > 0
        check(f"looked at beside it: {', '.join(tl_witness.names(about))}", tl_witness.names(about) == ["other", "again", "right"] and about["settings"]["VOICES"] == 1)
        check("they say what they should", (all_[:, 0] == heard).all() and (all_[:, 1] == heard).all() and T.equal(all_[good, 2, 0], truth[good]) > 0.99)
        check("the solver does not hear them", tl_parts.inputs(folder)[3] == state and T.equal(T.label(folder)[1], after) == 1)
        check("a witness is not looked up twice", ask(f"other={folder}/right", "--look").returncode != 0)
        said = ask(f"again={folder}/other", "--say", "4")
        with open(folder + "/run.json") as f:
            about = json.load(f)
        check("a stronger voice is kept with the run", about["settings"]["SAY"] == 4)
        check("one that was only looked at can become a witness", said.returncode == 0 and tl_witness.names(about) == ["again", "right"] and (np.concatenate([tl_witness.said(folder, c, about) for c in chunks]) == all_[:, 1:]).all())
        # a part of a scroll that shall count like the whole: its first and its last layer are tied to the numbers of one that knows the whole
        z = {int(c[1:]): np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14)[:, 2] for c in chunks}
        about.update(z0=int(min(v.min() for v in z.values())), z1=int(max(v.max() for v in z.values())) + 1)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        said = subprocess.run([sys.executable, T.SRC + "/tl_ends.py", folder, "again", "--ties", "400"], capture_output=True, text=True)
        assert said.returncode == 0, said.stderr
        print(said.stdout.strip())
        ties, own = np.fromfile(folder + "/marks.bin", RECORD), {int(c[1:]): tl_witness.said(folder, c, about)[:, 0] for c in chunks}
        fits = [own[r["chunk_b"]][r["b"], 0] - own[r["chunk_a"]][r["a"], 0] == r["d"] and own[r["chunk_a"]][r["a"], 1] > 500 for r in ties]
        ends = np.array([z[c][i] for c, i in zip(ties["chunk_a"], ties["a"])])
        check(f"{len(ties)} ties at both ends, each as the other one counts", len(ties) == 400 and all(fits) and ((ends < about["z0"] + 24) | (ends >= about["z1"] - 24)).all() and np.ptp(ends) > 24)
        check(f"none of them spans more than half of the count: at most {np.abs(ties['d']).max()} windings", 2 * np.abs(ties["d"]).max() <= int(re.search(r"(\d+) windings", said.stdout)[1]) + 1)
        said_ = np.concatenate([own[int(c[1:])] for c in chunks])
        clear, loose, (r, tied) = said_[:, 1] > 500, T.label(folder)[1], T.label(folder, MARKS=folder + "/marks.bin")
        a, b = (100 * T.equal(v[clear], said_[clear, 0]) for v in (loose, tied))
        check(f"with them the numbers are those of the other one at {b:.1f} % of its sheets, without them at {a:.1f} %", r["proven_minimum"] and b >= a and b > 98)
        os.remove(folder + "/marks.bin")
        os.environ.pop("VOICES")
        subprocess.run([sys.executable, T.SRC + "/tl_witness.py", folder, "--none"], check=True, capture_output=True)
        check("without the witness the numbers are the old ones", T.equal(T.label(folder)[1], before) == 1 and not [f for f in os.listdir(folder) if f.endswith((".wit", ".see", ".new"))])
    print("witness:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
