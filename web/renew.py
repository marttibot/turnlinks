#!/usr/bin/env python3
"""The pages that export_live.py has made, with the code as it is now.  Part of TurnLinks, MIT licence.

usage: renew.py PAGE/index.html ...

A page is src/live.html with the parts of its code (in_page.js ...) and with what it knows about its run (ABOUT). This writes
index.html anew from the files of this folder, and keeps of the old one its title, the lines about the page beside the title, and
ABOUT. The solver beside it (live.wasm) becomes the one of this folder, too. Nothing else is read or written: the files of data
stay as they are.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = "in_page.js", "surface.js", "for_work.js", "for_vc3d.js"


def read(name):
    with open(name, encoding="utf-8", newline="") as f:
        return f.read()


def renewed(old, root=os.path.dirname(HERE)):
    """The text of index.html from the files of this repository, with what the old one says about itself and its run"""
    new = read(root + "/src/live.html")
    before = new.partition("/*ABOUT*/null")[0].rpartition("\n")[2]  # its line begins like this
    found = [m.end() for m in re.finditer(re.escape(before) + r"(?=\{)", old)]
    if len(found) != 1:
        raise ValueError("this is not a page of export_live.py")
    about = old[found[0] : json.JSONDecoder().raw_decode(old, found[0])[1]]
    title = re.search(r"<title>.*?\n(?=(.*\n))", new)  # the title stands alone in its line
    begin = old.index("<title>")
    head = old[begin : old.index(title[1], begin)]
    code = "".join(read(f"{root}/web/{part}") for part in (PARTS if "function surfaceFiles(" in old else PARTS[:1]))
    return new.replace(title[0], head).replace("/*ABOUT*/null", about).replace("/*IN THE PAGE*/", code)


def put(name, old, new):
    if new != old:
        with open(name + ".new", "wb") as f:
            f.write(new)
        os.replace(name + ".new", name)
    return f"{name}: {'as it was' if new == old else f'{len(old):,} -> {len(new):,} bytes'}"


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    pages = {name: (read(name), renewed(read(name))) for name in sys.argv[1:]}  # all of them, before the first one is written
    with open(HERE + "/live.wasm", "rb") as f:
        solver = f.read()
    for name, (old, new) in pages.items():
        print(put(name, old.encode(), new.encode()))
        beside = os.path.join(os.path.dirname(name), "live.wasm")
        if os.path.exists(beside):
            with open(beside, "rb") as f:
                print(put(beside, f.read(), solver))


if __name__ == "__main__":
    main()
