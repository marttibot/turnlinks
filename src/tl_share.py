#!/usr/bin/env python3
"""One run on several machines.  Part of TurnLinks, MIT licence.

usage: tl_share.py CONFIG.json N [--z0 A] [--z1 B] [--layers 8]

The pieces of sheet and the evidence between them take most of the time of a run. They are made chunk by chunk along the scroll, and
no chunk needs another one. So several machines can share them. This prints the planes of N parts as JSON. Then on every machine

    python3 turnlinks.py run CONFIG.json PART --z0 A --z1 B --stages sheets,orient,evidence        (THIN=3 before it, for a whole scroll)

with the planes of its part. Put mask.npz and the files c* of all parts into one folder OUT. There

    python3 turnlinks.py run CONFIG.json OUT        (with the same --z0, --z1 and --layers as here, if they were given)

finds the chunks finished, and goes on with the numbers and the surfaces, as if one machine had made everything
(tests/test_share.py). For a crushed scroll the numbers can be shared as well: src/tl_parts.py --only and --solved.
"""

import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tl_run import LAYER, Mask, band
from vz import Z


def parts(first, last, layers, n):
    """The window layers of at most n parts, first and end. Each begins where a chunk of the whole run begins, and has one layer more
    than its chunks need, for neighbouring chunks share one"""
    starts, out = range(first, last, layers), []
    many = -(-len(starts) // n)
    for low in starts[::many]:
        end = min(last, low + many * layers + 1)
        if end - low > 1 or not out:
            out.append((low, end))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("n", type=int)
    ap.add_argument("--z0", type=int)
    ap.add_argument("--z1", type=int)
    ap.add_argument("--layers", type=int, default=8)
    a = ap.parse_args()
    with open(a.config) as f:
        cfg = json.load(f)
    z0, z1 = cfg.get("papyrus_planes", (None, None)) if a.z0 is None and a.z1 is None else (a.z0, a.z1)
    with tempfile.TemporaryDirectory() as t:
        z0, z1, first, last = band(Mask(cfg, t), Z(cfg["surface"], cfg["level"], cache=False), z0, z1)
    chunks = lambda low, end: 1 + sum(min(end, k + a.layers + 1) - k > 1 for k in range(low + a.layers, end, a.layers))
    print(json.dumps([dict(part=k, z0=low * LAYER, z1=min(z1, end * LAYER), chunks=chunks(low, end)) for k, (low, end) in enumerate(parts(first, last, a.layers, a.n))]))


if __name__ == "__main__":
    main()
