#!/usr/bin/env python3
"""Gathers the marks that people have sent from a page in the browser.  Part of TurnLinks, MIT licence.

    python3 turnlinks.py collect OWNER/REPOSITORY MARKS.json [--scroll PHerc0332]

"Send marks" in such a page (web/export_live.py --whole --send ADDRESS) opens an issue on GitHub with the marks in it, as
point collections of VC3D. This program reads the open issues of the repository and puts the marks of one scroll into one
file. Every collection carries the number of its issue and the name of its author. Then look at what each of them would
change, and take in those that are right (close the issues of the others):

    python3 turnlinks.py live OUT --try MARKS.json
    python3 turnlinks.py live OUT --marks MARKS.json
"""

import argparse
import json
import math
import re
import sys
import urllib.request

BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)


def issues(repository, api):
    """The open issues of a public repository, without pull requests"""
    out = []
    for page in range(1, 100):
        ask = urllib.request.Request(f"{api}/repos/{repository}/issues?state=open&per_page=100&page={page}", headers={"Accept": "application/vnd.github+json", "User-Agent": "TurnLinks"})
        with urllib.request.urlopen(ask, timeout=60) as r:
            some = json.load(r)
        out += [q for q in some if "pull_request" not in q]
        if len(some) < 100:
            break
    return out


def good(collection):
    """The points of a collection that somebody has sent, or None: at least two places, each with three numbers"""
    points = {}
    try:
        for k, q in enumerate(collection["points"].values()):
            p, w = [float(v) for v in q["p"]], q.get("wind_a")
            if len(p) != 3 or not all(0 <= v < 1e6 for v in p) or w is not None and not math.isfinite(w):
                return None
            points[str(k + 1)] = dict(p=p, wind_a=w, creation_time=0)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return points if len(points) > 1 else None


def collect(found, scroll=None):
    """All marks of these issues in one table of point collections, and a line about every issue"""
    um, out, told = None, {}, []
    for q in sorted(found, key=lambda q: q["number"]):
        body, title, who = q.get("body") or "", q.get("title") or "", (q.get("user") or {}).get("login", "?")
        if scroll and scroll.lower() not in (title + body[:300]).lower():
            continue
        many = 0
        for text in BLOCK.findall(body):
            try:
                file = json.loads(text)
                size, some = float(file.get("voxel_size_um", um or 0)), list(file["collections"].values())
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            um = um or size
            for c in some:
                points = good(c) if size else None
                if points is None:
                    continue
                for p in points.values():
                    p["p"] = [(v + 0.5) * size / um - 0.5 for v in p["p"]]
                name = f"#{q['number']} {who}: {str(c.get('name', ''))[:80]}"
                about, said = dict(winding_is_absolute=False, source=q.get("html_url", "")), c.get("metadata") if isinstance(c.get("metadata"), dict) else {}
                if said.get("all_round"):  # its count holds all the way round; the parts of one mark belong together (tl_live.py)
                    about["all_round"] = True
                if said.get("traced"):  # the points of a fibre
                    about["traced"] = True
                if said.get("part_of"):
                    about["part_of"] = f"#{q['number']} {who}: {str(said['part_of'])[:80]}"
                out[str(len(out) + 1)] = dict(name=name, metadata=about, color=[1, 0.8, 0.2], points=points)
                many += 1
        told.append(f"  #{q['number']} {who}: {many} mark{'s' * (many != 1)}   {title[:60]}")
    return dict(vc_pointcollections_json_version="1", voxel_size_um=um, collections=out), told


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", help="OWNER/REPOSITORY on GitHub")
    ap.add_argument("out")
    ap.add_argument("--scroll", help="only issues that name this scroll")
    ap.add_argument("--api", default="https://api.github.com")
    a = ap.parse_args()
    marks, told = collect(issues(a.repository, a.api), a.scroll)
    print("\n".join(told))
    if not marks["collections"]:
        sys.exit("no marks in the open issues")
    with open(a.out, "w") as f:
        json.dump(marks, f, indent=1)
    print(f"{len(marks['collections'])} marks in {a.out}")


if __name__ == "__main__":
    main()
