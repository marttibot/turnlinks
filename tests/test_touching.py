#!/usr/bin/env python3
"""eval/touching.py on made-up pieces of sheet: sheets that touch where the spacing field counts 1.2 for one sheet, sheets further apart
where it counts more, and numbers of which some are lost and some counted twice. Then a run that is counted by mass, and one without a count."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("TL_SRC", os.path.join(HERE, "..", "src"))
UM, WINDOWS, SHEETS, COUNT = 20.0, 2000, 8, 1.2  # um of one voxel of the run; the field says 1.2 for one sheet


def made(folder, more, counted=True):
    """A run of one chunk: in every window eight sheets on top of each other, every third step too wide for touching"""
    rng = np.random.default_rng(0)
    rows, counts, numbers = [], [], []
    for w in range(WINDOWS):
        side = rng.choice([-1, 1])
        wide = np.arange(SHEETS) % 3 == 2
        step = np.where(wide, rng.uniform(200, 260, SHEETS), rng.uniform(95, 135, SHEETS)) / UM
        kind = rng.choice([1, 0, 2], SHEETS, p=[0.8, 0.05, 0.15])  # by how much the number rises
        x = 100 + np.r_[0, np.cumsum(step[:-1])]
        sheet = np.zeros((SHEETS, 14), np.float32)
        sheet[:, 0], sheet[:, 1] = w % 50, w // 50
        sheet[:, 2:5] = np.c_[np.full(SHEETS, 12.0), np.full(SHEETS, w % 50 * 6.0), x]
        sheet[:, 5:8] = [0, 0, 1]
        sheet[:, 9] = np.where(rng.random(SHEETS) < 0.1, 0.1, 0.8)  # a tenth of them hardly there
        rows.append(sheet)
        counts.append(np.where(wide, 2.6, COUNT) + rng.normal(0, 0.05, SHEETS))
        number = np.r_[0, np.cumsum(np.where(wide, 2, kind)[:-1])] * side
        numbers.append(np.c_[number, np.full(SHEETS, side), np.zeros((SHEETS, 2))])
    os.makedirs(folder)
    np.concatenate(rows).astype(np.float32).tofile(folder + "/c00000.sl")
    np.concatenate(numbers).astype(np.int32).tofile(folder + "/c00000.lab")
    np.full(WINDOWS * SHEETS, -1, np.float32).tofile(folder + "/c00000.den") if not counted else np.concatenate(counts).astype(np.float32).tofile(folder + "/c00000.den")
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(scroll="artificial", ct="artificial/scan-10.0um.zarr", surface="surface.zarr", level=1, chunks=["c00000"], **more), f)


def ask(folder):
    text = subprocess.run([sys.executable, f"{SRC}/eval/touching.py", folder, "--json", folder + ".json"], check=True, capture_output=True, text=True).stdout
    print(text, end="")
    with open(folder + ".json") as f:
        return text, json.load(f)


def main():
    with tempfile.TemporaryDirectory() as t:
        made(t + "/field", {})
        text, got = ask(t + "/field")
        assert abs(got["count"] - COUNT) < 0.01 and got["rho"] == round(1.05 * COUNT, 2) and got["has"] == 1.05, got
        assert '"settings": {"RHO": 1.26}' in text and got["pairs"] < 0.72 * WINDOWS * SHEETS, "the wide steps and the faint pieces must not count"
        for name, share in (("one", 0.8), ("same", 0.05), ("more", 0.15)):
            assert abs(got[name] - share) < 0.02, (name, got)
        made(t + "/set", dict(settings=dict(RHO=1.26)))
        assert ask(t + "/set")[1]["has"] == 1.26
        made(t + "/mass", dict(sheet_mass=300))
        text, got = ask(t + "/mass")
        assert got["counted"] == "mass" and "tl_weigh.py" in text and '"RHO"' not in text
        made(t + "/none", {}, counted=False)
        text, got = ask(t + "/none")
        assert "RHO does nothing" in text and "rho" not in got
    print("touching sheets: ok")


if __name__ == "__main__":
    main()
