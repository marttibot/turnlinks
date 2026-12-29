#!/usr/bin/env python3
"""New patches and numbered points for the team's spiral fitter, put into a copy of its store.  Part of TurnLinks, MIT licence.

    FIT/villa/spiral-fitting/.venv/bin/python ingest.py STORE [--surfaces FOLDER] [--numbers FILE.json TAG]

STORE       a copy of wc21/m1121seam22_wc21.vcobj, never the original
--surfaces  a folder with one tifxyz folder per patch
--numbers   point collections of VC3D with absolute winding numbers, and a tag for them: the fit reads only collections with the tags that
            its settings name (object_store_pcl_tags)

Positions are in voxels of 9.6 um, a quarter of the scan. If the store refuses something, the program says what, and ends with an error.
Which patch a point or a fibre lies on, the fit does not know after this: link.py is the next step."""

import argparse
import json
import sys
import time

from vc_object_store import ObjectStore

FRAME = {"volume_uuid": "20251211183505", "scale_factor": 0.25}
NAMESPACE = "ca1be812-92b6-59fd-b371-341622715287"  # the ids of the collections are made from it, the same ones as in our runs


def take_in(store, kind, source, **more):
    """Puts all objects of a file or a folder into the store, and gives their ids there"""
    begin = time.time()
    r = store.ingest_geometry_source(kind, source, coordinate_context=FRAME, **more)
    problems = [str(p)[:200] for p in r["problems"]] + ([str(r["fatal_error"])[:200]] if r.get("fatal_error") else [])
    print(f"{kind}: {r['ingested']} taken in, {len(problems)} problems, {time.time() - begin:.0f} s", *problems[:5], sep="\n  ", flush=True)
    if problems:
        sys.exit(1)
    return r["uuids"]


def check(path):
    """Refuses a file before it spoils the store: every collection must say on its top level that its numbers are absolute. The store does not look
    for that in the metadata, and the fit would take the numbers for relative ones, without a word"""
    with open(path) as f:
        silent = [c.get("name", i) for i, c in json.load(f)["collections"].items() if c.get("winding_is_absolute") is not True]
    if silent:
        sys.exit(f'{path}: {len(silent)} collections without "winding_is_absolute": true beside their points, the first is {silent[0]}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("store")
    ap.add_argument("--surfaces", metavar="FOLDER")
    ap.add_argument("--numbers", nargs=2, metavar=("FILE.json", "TAG"))
    a = ap.parse_args()
    if a.numbers:
        check(a.numbers[0])
    with ObjectStore.open(a.store, author="turnlinks") as store:
        if a.surfaces:
            take_in(store, "surface", a.surfaces)
        if a.numbers:
            path, tag = a.numbers
            taken = [store.object(u) for u in take_in(store, "point_collection", path, uuid_namespace=NAMESPACE)]
            absolute = sum((o["meta"].get("source") or {}).get("winding_is_absolute") is True for o in taken)  # asked as the fitter asks it
            print(f"{absolute} of the {len(taken)} collections have absolute numbers for the fit")
            if absolute < len(taken):
                sys.exit("The others would go into the fit as relative ones. Do not use this store: copy the team's again, and mend the file.")
            for o in taken:  # to get a tag, a record has to be written again as a whole
                store.upsert_object({**{k: o[k] for k in ("uuid", "kind", "name", "meta", "format_version")}, "tags": sorted({*o["tags"], tag})})


if __name__ == "__main__":
    main()
