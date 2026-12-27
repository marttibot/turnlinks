#!/usr/bin/env python3
"""One command for all scores of a label file that need published wraps.

    python3 score.py LABELS.npy [--z Z0 Z1] [--ref corrections.npz | --no-ref] [--spacing VOXELS]
                     [--hx-band Z0 Z1 | --no-hx] [--json OUT.json] [--dump OUT.npz]

LABELS.npy needs its .json beside it (docs/INTERFACE.md). Long files are read band by band; memory stays below about 1.5
GB. Corrections are taken from data/<scroll>_corrections.json beside this script when that file exists.
"""

import argparse
import json
import os
import resource
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C
import eval_wraps as E
from reference import Corrections


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("labels")
    a.add_argument("--z", type=float, nargs=2, help="only planes Z0 <= z < Z1 (label voxels)")
    a.add_argument("--ref"), a.add_argument("--no-ref", action="store_true")
    a.add_argument("--spacing", type=float, help="sample distance in voxels (default 4; 8 above 400 planes)")
    a.add_argument(
        "--hx-band", type=float, nargs=2, help="planes for HerculeX's per-piece rule (default: the middle 144)"
    )
    a.add_argument("--no-hx", action="store_true")
    a.add_argument("--json"), a.add_argument("--dump", help="write every sample with its residual, for maps and checks")
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()
    t0 = time.time()
    L = C.open_labels(o.labels)
    z0, z1 = o.z or (L.z0, L.z1)
    W = C.load_wraps(L.scroll, L.volume, L.cut, L.scan_level)
    if not W:
        sys.exit(f"no published wNNN meshes on {L.scroll} volume {L.volume}; see eval_patches.py")
    lo = min(np.nanmin(w.grid[..., 0]) for w in W)
    hi = max(np.nanmax(w.grid[..., 0]) for w in W)
    z0, z1 = max(z0, np.floor(lo)), min(z1, np.ceil(hi))
    path = o.ref or os.path.join(HERE, "data", f"{L.scroll}_corrections.json")
    fix = None if o.no_ref or not os.path.exists(path) else Corrections(path)
    if fix and (fix.volume, fix.level) != (L.volume, L.scan_level):
        print(f"corrections in {path} belong to volume {fix.volume} level {fix.level}: not used")
        fix = None
    spacing = o.spacing or (8.0 if z1 - z0 > 400 else 4.0)
    log = None if o.quiet else lambda t: print(t, file=sys.stderr, flush=True)
    tally = E.evaluate(L, W, z0, z1, spacing, fix, log=log)
    t = tally.table()
    out = tally.scores(t)
    out.update(
        test="wraps",
        scroll=L.scroll,
        volume=L.volume,
        labels=os.path.abspath(o.labels),
        z=[float(z0), float(z1)],
        level=L.level,
        voxel_um=L.voxel_um,
        spacing_um=spacing * L.voxel_um,
        wraps=len(W),
        corrections=path if fix else None,
    )
    print(
        f"{L.scroll}, planes {z0:.0f}-{z1:.0f} ({(z1 - z0) * L.voxel_um / 1000:.1f} mm), {len(W)} published wraps, "
        f"{L.count / 1e6:.1f} M labelled points; labels lie {out['offset_um']} um from the meshes (median)"
    )
    E.report(out)
    if o.dump:
        np.savez_compressed(o.dump, **t)
    del t, tally
    if not o.no_hx:
        import hxrule as H

        mid = (z0 + z1) / 2
        ha, hb = o.hx_band or (max(z0, mid - 72), min(z1, mid + 72))
        ref = H.build_reference(W, L.voxel_um, ha, hb)
        read = lambda a, b: L.points(a, b, rows=True)
        out["herculex_rule"] = dict(
            z=[float(ha), float(hb)],
            vertices=len(ref["p"]),
            frames=int(ref["groups"]),
            links=int(ref["links"]),
            pieces=H.score(ref, read, ha, hb, L.cut, L.voxel_um),
            whole=H.score(ref, read, ha, hb, L.cut, L.voxel_um, one_piece=True),
        )
        H.report(out["herculex_rule"])
    print(f"  {time.time() - t0:.0f} s, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB")
    if o.json:
        with open(o.json, "w") as f:
            json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
