#!/usr/bin/env python3
"""eval/fibres.py on an artificial pack of flat sheets, with fibres along the winding on the inner half of every sheet and along the height on
the outer half: windings that follow every sheet, and windings that leave out every second one."""

import os
import sys
import tempfile

import numpy as np
import tifffile
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src", "eval"), os.path.join(HERE, "..", "src")]
import fibres  # noqa: E402
import next_to  # noqa: E402
from test_run import volume  # noqa: E402

SIZE, FIRST, PITCH, THICK, SHEETS = 240, 40, 14, 8, 13  # voxels of 10 um


def main():
    rng = np.random.default_rng(0)
    ct = np.full((SIZE, SIZE, 2 * FIRST + PITCH * SHEETS), 40.0, np.float32)
    for k in range(SHEETS):
        x = FIRST + PITCH * k
        lines = ndi.gaussian_filter1d(rng.normal(0, 1, (2, SIZE)), 1.5) * 60
        ct[:, :, x : x + THICK // 2] = 130 + lines[0][:, None, None]  # changes along the height: the fibres run along the winding
        ct[:, :, x + THICK // 2 : x + THICK] = 130 + lines[1][None, :, None]
    ct = np.clip(ct + rng.normal(0, 6, ct.shape), 1, 255).astype(np.uint8)
    with tempfile.TemporaryDirectory() as t:
        volume(t + "/scan-10.0um.zarr/0", ct)
        cfg = dict(scroll="artificial", ct=t + "/scan-10.0um.zarr", surface="surface.zarr", level=0, core=[[0, -3000, 120], [SIZE, -3000, 120]])
        z, y = np.meshgrid(np.arange(10, SIZE - 5, 20), np.arange(10, SIZE - 5, 20), indexing="ij")
        for name, step in (("all", 1), ("half", 2)):
            for n, k in enumerate(range(0, SHEETS, step)):
                folder = f"{t}/{name}/w{n:+04d}"
                os.makedirs(folder)
                for a, v in zip("xyz", (np.full(z.shape, FIRST + PITCH * k), y, z)):
                    tifffile.imwrite(f"{folder}/{a}.tif", v.astype(np.float32))
        reader, result, read = fibres.Reader(cfg, 2), {}, {}
        assert reader.um == 10
        for name in ("all", "half"):
            read[name], lost = fibres.places(next_to.Turns(f"{name}={t}/{name}", 1.0), reader, 150, np.random.default_rng(1), 2)
            result[name] = fibres.report(read[name], lost, np.random.default_rng(1))
        more = fibres.more_between(read["half"], next_to.Turns(f"all={t}/all", 1.0), reader.base)
        none = fibres.more_between(read["all"], next_to.Turns(f"half={t}/half", 1.0), reader.base)
    a, h = result["all"], result["half"]
    for name, r in result.items():
        print(name, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items() if not k.startswith("direction")})
    assert a["laid"] > 40 and h["laid"] > 40, "too few places"
    assert abs(a["um"] - 10 * PITCH) < 3 and abs(h["um"] - 20 * PITCH) < 3
    assert a["one"] > 0.3 and a["two"] < 0.3 * a["one"], "every sheet has a winding: one swing"
    assert h["two"] > 0.3 and abs(h["one"]) < 0.3 * h["two"], "every second sheet is left out: two swings"
    assert abs(a["phase"]) < 0.15, "the fibres run along the winding where the winding lies"
    assert (more == 1).mean() > 0.95 and not (none == 1).any(), "windings between two others"
    print("fibres: ok")


if __name__ == "__main__":
    main()
