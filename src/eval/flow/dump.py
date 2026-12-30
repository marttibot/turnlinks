#!/usr/bin/env python3
"""The whole problem of a finished run as one file, for bench.cpp: python3 dump.py RUN FILE.  Part of TurnLinks, MIT licence.

Two whole numbers of 8 bytes (nodes, relations), the numbers of the nodes (4 bytes each), then 18 bytes for every relation: its two nodes, a force,
the two weights and the residual"""

import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")]
import tl_live

live = tl_live.Live(sys.argv[1])
live.ask("dump " + os.path.abspath(sys.argv[2]))
live.close()
print(f"{os.path.getsize(sys.argv[2]) / 1e6:.0f} MB")
