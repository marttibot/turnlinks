"""dump.py RUN FILE : the whole problem of a finished run (nodes, relations, labels, relations of 18 bytes), as "dump" of tl_label writes it"""
import os, sys
sys.path[:0] = ["src"]
import tl_live
live = tl_live.Live(sys.argv[1]); live.ask("dump " + os.path.abspath(sys.argv[2])); live.close(); print(os.path.getsize(sys.argv[2]) / 1e6, "MB")
