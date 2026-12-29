#!/usr/bin/env python3
"""The links of new patches and new points in a copy of the team's store, made by the fitter's own two detectors.  Part of TurnLinks, MIT
licence.

    FIT/villa/spiral-fitting/.venv/bin/python link.py STORE SETTINGS.json

STORE          the copy into which ingest.py has put them
SETTINGS.json  one of the four settings files of the arm (settings.py): they say what the fit reads

A link says on which patch a point or a fibre lies. The team's store has them for all that was in it. A fit that finds something new there
would make all links again, those of 181,462 fibres with all patches, and that takes hours. So the settings of our arms tell the fit to
leave the links alone (object_store_refresh_links), and this program makes those that are missing, with the team's own parameters:

  all points with all patches       a point goes to one patch among those near it, the largest first. So some points of the team go over to a
                                    new patch
  all fibres with the new patches   (their names begin with scrollturns_). The links between the team's fibres and patches stay as they are

About 25 minutes."""

import json
import os
import sys
import time

FIT = os.environ.get("FIT") or os.path.expanduser("~/fit")
sys.path.insert(0, FIT + "/villa/spiral-fitting")
from config import Config
from object_store_inputs import open_store, read_snapshot, request_from_config, resolve_selection

CACHE = "/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21"  # setup.sh makes this folder, and says why it has this name
NORMALS = CACHE + "/lasagna/sha256-201c45c6e54a2ffd77b58fcf541322e4fc5cb031313326dc8d5254d19e5f2521/normals_g4"
T0 = time.time()


def say(*a):
    print(f"{time.time() - T0:6.0f} s ", *a, flush=True)


def progress():
    """Says every 20 seconds how far a detector is"""
    last = [0.0]

    def show(stage, done, total, detail):
        if time.time() - last[0] > 20:
            last[0] = time.time()
            say(stage, done, "of", total, detail)

    return show


def brief(report):
    """The counts of a report, and its first problems in words"""
    counts = {k: v for k, v in report.items() if not isinstance(v, (list, dict))}
    problems = [str(p)[:200] for p in report.get("problems") or []]
    return counts | {"problems": [len(problems), *problems[:3]]}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if not os.path.exists(NORMALS + "/meta.json"):
        sys.exit(f"no normals in {NORMALS}: setup.sh puts them there")
    with open(sys.argv[2]) as f:
        config = Config(json.load(f)).as_dict()
    config.update(object_store_location=sys.argv[1], object_store_author="turnlinks")
    say("reading the store: about five minutes without a word")
    with open_store(config, read_only=False, cache_directory=CACHE) as store:
        request = request_from_config(config)
        read = read_snapshot(store, request, resolve_selection(store, request))
        patches, fibres, points = ([o.uuid for o in read.objects_of(kind)] for kind in ("surface", "fiber", "point_collection"))
        new = [o.uuid for o in read.objects_of("surface") if str(o.name).startswith("scrollturns_")]
        say(len(patches), "patches,", len(new), "of them new,", len(fibres), "fibres,", len(points), "point collections")
        if not new:  # the detector would take an empty list for all patches
            sys.exit(f"no new patches in {sys.argv[1]}: ingest.py puts them in")
        done = store.link_point_collections_to_surfaces(
            volume_uuid=read.volume_uuid,
            collection_uuids=points,
            surface_uuids=patches,
            tolerance=float(config["pcl_link_distance_tolerance"]),
            window_points=int(config["pcl_link_window_points"]),
            window_min_points=int(config["pcl_link_window_min_points"]),
            progress=progress(),
        )
        say("points", brief(done))
        done = store.link_fibers_to_surfaces(
            volume_uuid=read.volume_uuid,
            fiber_uuids=fibres,
            surface_uuids=new,
            ct_level=0,
            ct_to_base_scale=16.0,
            normal_pool=NORMALS,
            cache_directory=FIT + "/strips",
            progress=progress(),
        )
        say("fibres", brief(done))


if __name__ == "__main__":
    main()
