"""Which folders of max-unroll have its own windings (wraps/) for the 13 prize scrolls? Lists, for judge.json

    python3 wraps.py --fetch ADDRESS OUT     the windings of one, without the places that it calls bridged (grade.tif: 3 trusted, 2 most likely, 1 bridged)"""
import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://dl.ash2txt.org/community-uploads/forrest/volcomp/"


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read().decode(errors="replace")
    except OSError as e:
        return ""


hrefs = lambda t: [n for n in dict.fromkeys(re.findall(r'href="(?:\./)?([^"?]+)"', t)) if not n.startswith(("/", ".", "http"))]
if sys.argv[1:2] == ["--fetch"]:
    import numpy as np
    import tifffile

    address, out = sys.argv[2:4]
    EVERY = 3  # of its points, 8 voxels apart: then they are as far apart as in the other two

    def one(name):
        to = f"{out}/{name}"
        os.makedirs(to)
        for f in "x.tif", "y.tif", "z.tif", "grade.tif", "meta.json":
            subprocess.run(["curl", "-sSf", "--retry", "8", "-o", f"{to}/{f}", f"{address}{name}/{f}"], check=True)
        grade = tifffile.imread(to + "/grade.tif")
        there = tifffile.imread(to + "/z.tif") > 0
        for f in "x.tif", "y.tif", "z.tif":
            v = tifffile.imread(f"{to}/{f}")
            v[grade < 2] = -1
            tifffile.imwrite(f"{to}/{f}", v[::EVERY, ::EVERY])
        os.remove(to + "/grade.tif")
        with open(to + "/meta.json") as f:
            meta = json.load(f)
        with open(to + "/meta.json", "w") as f:
            json.dump(dict(meta, scale=[q / EVERY for q in meta["scale"]], voxel_size_um=meta["voxel_um"]), f)
        return there.sum(), (there & (grade >= 2)).sum()

    with ThreadPoolExecutor(8) as pool:
        many = np.array(list(pool.map(one, [w.strip("/") for w in hrefs(get(address)) if w.endswith("/")])))
    print(f"{len(many)} windings of max-unroll, {100 * many[:, 1].sum() / many[:, 0].sum():.0f} % of their points not bridged")
    sys.exit()

for s in "0125 0191 0211 0257 0268 0358 0800 0813 0826 1203 1218 1447 1545 0332 1451".split():
    there = f"{BASE}PHerc{s}/segments/"
    for name in hrefs(get(there)):
        if "max-unroll" not in name:
            continue
        inside = hrefs(get(there + name))
        if "wraps/" not in inside:
            print(f"PHerc{s}\t{name}\tno wraps")
            continue
        wraps = [w for w in hrefs(get(there + name + "wraps/")) if w.endswith("/")]
        meta = get(f"{there}{name}wraps/{wraps[len(wraps) // 2]}meta.json") if wraps else ""
        print(f"PHerc{s}\t{name}\t{len(wraps)} wraps\t{wraps[0] if wraps else ''}\t{wraps[-1] if wraps else ''}\t{re.sub(chr(10) + ' *', ' ', meta)[:600]}")
        readme = get(there + name + "README.txt") or get(there + name + "README.md")
        for line in readme.split("\n"):
            if re.search(r"wrap|volume|scan |voxel|reconstruct", line, re.I):
                print("      ", line[:400])
