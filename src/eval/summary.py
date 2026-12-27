#!/usr/bin/env python3
"""Puts the JSON outputs of score.py, eval_patches.py, eval_segments.py and eval_0332.py into one Markdown table.

    python3 summary.py *.json          one row per scroll, "-" where a test has not been run or does not exist
    python3 summary.py                 the empty table

Every script writes its JSON with --json FILE. When a test was run several times on a scroll, the run over the most
planes counts (the newest file among equals). Every cell gives the size of its sample; the notes under the table name
the planes.
"""

import argparse
import json
import os

SCROLLS = ("PHerc0139", "PHerc0332", "PHerc1218", "PHerc1447", "PHerc0800", "PHerc0211", "PHerc0813", "PHerc0826")
HEAD = (
    "Scroll",
    "Height scored",
    "Published wraps: on a wrong turn",
    "Hand-traced lines: on the main turn",
    "Patches: on one number",
    "Patches on one surface: same number",
    "Patches on top of each other: same number (bad)",
    "Published segments: one number per sheet",
)
pct = lambda x, d=1: f"{100 * x:.{d}f} %"


def kind(d):
    """Which script wrote this file."""
    if d.get("test") in ("wraps", "patches", "segments", "lines"):
        return d["test"]
    return (
        "wraps"
        if "published" in d
        else "segments" if "segments" in d else "lines" if "main_of_all" in d else "patches" if "patches" in d else None
    )


def cells(runs):
    """The cells of one scroll from its chosen runs {kind: json}."""
    out = dict.fromkeys(HEAD[1:], "-")
    if not runs:
        return out
    tall = max(runs.values(), key=lambda d: d["z"][1] - d["z"][0])
    um = next((d["voxel_um"] for d in runs.values() if d.get("voxel_um")), None)
    out[HEAD[1]] = (
        f"{(tall['z'][1] - tall['z'][0]) * um / 1000:.1f} mm" if um else f"{tall['z'][1] - tall['z'][0]:.0f} planes"
    )
    if "wraps" in runs:
        d = runs["wraps"]
        t = pct(d["published"]["global_wrong"])
        if "global_wrong" in d.get("without_slips", {}):
            t += f"; {pct(d['without_slips']['global_wrong'])} without the stretches on a neighbouring sheet"
        out[HEAD[2]] = f"{t} ({d['published']['area_cm2']:.0f} cm²)"
    if "lines" in runs:
        d = runs["lines"]
        best = max(d.get("team", {}).items(), key=lambda t: t[1], default=None)
        out[HEAD[3]] = f"{pct(d['main_of_all'])} ({d['lines']} lines)" + (
            f"; team's best fit {pct(best[1])}" if best else ""
        )
    if "patches" in runs:
        d = runs["patches"]
        if d.get("all"):
            out[HEAD[4]] = f"{pct(d['all']['purity'])} ({d['all']['cm2']:.0f} cm²)"
        q = d.get("surface_pairs") or {}
        if q.get("linked"):
            out[HEAD[5]] = f"{pct(q['links_equal'])} ({q['linked']} pairs)"
        q = d.get("stacked") or {}
        if q.get("pairs"):
            out[HEAD[6]] = f"{pct(q['pairs_same'], 2)} ({q['pairs']} pairs)"
    if "segments" in runs and runs["segments"].get("all"):
        d = runs["segments"]["all"]
        out[HEAD[7]] = f"{pct(d['one_number'])} ({d['usable_cm2']:.1f} cm²)"
    return out


def notes(scroll, runs):
    """One line per run with its planes, and the comparison of segments named by turn."""
    names = dict(wraps="published wraps", lines="hand-traced lines", patches="patches", segments="published segments")
    text = [f"{names[k]}: planes {d['z'][0]:.0f}-{d['z'][1]:.0f}" for k, d in runs.items()]
    out = [f"- {scroll}: " + "; ".join(text) + "."]
    for r in runs.get("segments", {}).get("named", []):
        if "usable" in r:
            q = r["usable"]
            out.append(
                f"- {scroll}, published meshes w{r['inner']:03d} and w{r['outer']:03d}: our numbers differ by"
                f" {q['median']:+d} (names: {r['expected']}), by the right amount on {pct(q['agree'])} of the"
                f" {q['cm2']:.1f} cm² where both lie on sheets."
            )
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="*")
    o = a.parse_args()
    runs = {}
    for f in o.files:
        with open(f) as h:
            d = json.load(h)
        k = kind(d) if isinstance(d, dict) else None
        if k is None or "z" not in d:
            print(f"<!-- {os.path.basename(f)}: not an output of the evaluation scripts, skipped -->")
            continue
        rank = (d["z"][1] - d["z"][0], os.path.getmtime(f))
        old = runs.setdefault(d["scroll"], {}).get(k)
        if old is None or rank > old[0]:
            runs[d["scroll"]][k] = (rank, d)
    runs = {s: {k: v[1] for k, v in r.items()} for s, r in runs.items()}
    print("| " + " | ".join(HEAD) + " |")
    print("|" + "---|" * len(HEAD))
    for s in SCROLLS + tuple(sorted(set(runs) - set(SCROLLS))):
        c = cells(runs.get(s, {}))
        print("| " + " | ".join([s] + [c[h] for h in HEAD[1:]]) + " |")
    if runs:
        print()
        for s in SCROLLS + tuple(sorted(set(runs) - set(SCROLLS))):
            if s in runs:
                print("\n".join(notes(s, runs[s])))


if __name__ == "__main__":
    main()
