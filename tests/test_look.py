#!/usr/bin/env python3
"""src/tl_look.py: the lines of an unrolling on two cuts through the scan. In the artificial scroll of test_run.py they must run along the
papyrus, in the level cut and in the upright one, and a surface that lies half way to the next sheet must run along the gap."""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src")]
import tifxyz  # noqa: E402
import tl_look  # noqa: E402
from test_run import CORE, HEIGHT, PITCH, SENSE, SIZE, artificial  # noqa: E402

UM = 19.2


def winding(n, off):
    """The nth winding, so many voxels beside its sheet: z y x"""
    angle, z = np.linspace(0, 2 * np.pi, 400), np.arange(4, HEIGHT - 4, 8.0)[:, None]
    r = CORE + PITCH * (n + (SENSE * angle / (2 * np.pi)) % 1) + off
    r[-1] = np.nan  # where the winding ends, its number steps
    return np.stack(np.broadcast_arrays(z, SIZE / 2 + r * np.sin(angle), SIZE / 2 + r * np.cos(angle)), -1)


def main():
    with tempfile.TemporaryDirectory() as t:
        about = dict(artificial(t), chirality=SENSE)
        with open(t + "/config.json", "w") as f:
            json.dump(about, f)
        scan = tl_look.Scan(about)
        assert scan.level == 0 and abs(scan.um - UM) < 1e-9
        for angle in (0.7, 2.0, 4.4):
            r = CORE + PITCH * (6 + SENSE * angle / (2 * np.pi) % 1)
            at = np.array([100.0, SIZE / 2 + r * np.sin(angle), SIZE / 2 + r * np.cos(angle)])
            for cut in tl_look.cuts(at, at[1:] - SIZE / 2, 1.5, UM):
                for off, papyrus in ((0.0, True), (PITCH / 2, False)):
                    lines = [q for n in (5, 6, 7) for q in cut.lines(winding(n, off))]
                    p = np.concatenate(lines)
                    p = p[(np.abs(p) < 0.7).all(1)]
                    grey = scan.at(cut.at + (p[:, :1] * cut.right + p[:, 1:] * cut.down) * 1000 / UM)
                    assert len(p) > 20 and ((grey > 70) == papyrus).mean() > 0.95, (angle, cut.name, off, len(p), np.percentile(grey, (5, 50, 95)))
                steps = [np.hypot(*np.diff(q, axis=0).T).max() for n in (5, 6, 7) for q in cut.lines(winding(n, 0.0))]
                assert max(steps) < 0.4, (cut.name, max(steps))  # mm: no line jumps away
                nearest = min(np.hypot(*q.T).min() for q in cut.lines(winding(6, 0.0)))
                assert nearest < 0.03, (cut.name, nearest)  # mm: the winding on which the place lies
        for n in (5, 6, 7):
            z, y, x = np.moveaxis(winding(n, 0.0), -1, 0)
            tifxyz.save(f"{t}/right/w{n:+04d}", x, y, z, np.where(np.isfinite(x), 2, 0).astype(np.uint8), {2: "detected"}, 8, UM, {})
        place = ",".join(f"{v:.0f}" for v in at[::-1])
        said = subprocess.run([sys.executable, os.path.join(HERE, "..", "src", "tl_look.py"), t + "/config.json", t + "/look.jpg", place, f"right={t}/right", "--wide", "1.5"], capture_output=True, text=True)
        assert said.returncode == 0 and os.path.getsize(t + "/look.jpg") > 20000, said.stdout + said.stderr
        if len(sys.argv) > 1:
            os.replace(t + "/look.jpg", sys.argv[1])
    print("a place in the scan with the lines of an unrolling: ok.", said.stdout.strip().split(": ", 1)[1])


if __name__ == "__main__":
    main()
