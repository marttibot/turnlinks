"""Which folders of max-unroll have its own windings (wraps/) for the 13 prize scrolls? Lists, for judge.json"""
import json
import re
import urllib.request

BASE = "https://dl.ash2txt.org/community-uploads/forrest/volcomp/"


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read().decode(errors="replace")
    except OSError as e:
        return ""


hrefs = lambda t: [n for n in dict.fromkeys(re.findall(r'href="(?:\./)?([^"?]+)"', t)) if not n.startswith(("/", ".", "http"))]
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
