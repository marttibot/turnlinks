"""What the pages say, and what has come out this time: the table at the end of the workflow "The main numbers, measured again".

    python3 claims.py FOLDER              FOLDER: the results of its jobs; one that is missing gets a dash
    python3 claims.py --fetch URL FOLDER  windings that lie open on the team's server, one tifxyz folder each"""

import glob
import json
import os
import re
import statistics
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

if sys.argv[1] == "--fetch":
    source, folder = sys.argv[2:4]

    def page(address):
        for left in range(7, -1, -1):
            try:
                with urllib.request.urlopen(address, timeout=60) as r:
                    return r.read()
            except OSError:
                if not left:
                    raise

    def one(name):
        os.makedirs(f"{folder}/{name}", exist_ok=True)
        for file in "x.tif", "y.tif", "z.tif", "meta.json":
            with open(f"{folder}/{name}/{file}", "wb") as f:
                f.write(page(f"{source}{name}/{file}"))

    names = [n for n in re.findall(r'href="([^"/?]+)/"', page(source).decode()) if n not in ("..", ".")]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, names))
    sys.exit(print(len(names), "windings from", source))

got, rows = sys.argv[1], []


def read(pattern):
    out = {}
    for name in sorted(glob.glob(f"{got}/{pattern}")):
        with open(name) as f:
            out[os.path.basename(name)] = json.load(f)
    return out


def row(what, page, now):
    less = any(k in what for k in ("wrong winding", "the same two", "sheet switches", "seconds"))
    rows.append(f"| {what} {'↓' if less else '↑'} | {page} | {now} |")  # less is better, or more


# A fifth of the 172 numbered training fibres of PHerc. 332 is held back, five times: [points on a wrong winding, all] of every fibre
for who, mostly, points, kept in ("scrollturns", "19 → 2", "18.8 → 12.3 %", "2; 12.5 %"), ("AxWraps", "21 → 4", "20.1 → 14.4 %", "4; 13.0 %"), \
        ("pelurus", "21 → 8", "21.1 → 17.6 %", "8; 17.3 %"), ("max-unroll-24", "109 → 19", "64.9 → 21.6 %", "19; 20.9 %"), \
        ("max-unroll-29", "131 → 40", "78.4 → 34.5 %", "39; 34.2 %"), ("VOLUTA", "95 → 35", "60.7 → 30.0 %", "33; 29.0 %"):
    rounds = read(f"held-{who}-*.json")
    share = {side: [w / n for q in rounds.values() for w, n in q[side].values()] for side in (who, "corrected")} if rounds else {}
    note = "" if len(rounds) == 5 else f" ({len(rounds)} of 5 rounds)"
    many = f" of {len(share[who])}" if share else ""
    row(f"**Held-back fibres of PHerc. 332** that lie mostly on a wrong winding: `{who}` → corrected", mostly + " of 172",
        " → ".join(str(sum(v > 0.5 for v in q)) for q in share.values()) + many + note if share else "–")
    row("their points on a wrong winding", points, " → ".join(f"{100 * statistics.mean(q):.1f}" for q in share.values()) + " %" if share else "–")
    own = [w / n for q in rounds.values() for w, n in q.get("renumbered", {}).values()]  # its own surfaces, no vertex moved, only with our numbers
    row("the same two, if its surfaces stay as they are and only their numbers change", kept, f"{sum(v > 0.5 for v in own)}; {100 * statistics.mean(own):.1f} %" if own else "–")

names = ("held_fibre_off", "points of 22 fibres on a wrong winding", "15.3 → 11.5 %"), ("f025", "points of 51 lines within a quarter winding", "74.9 → 75.5 %"), \
    ("f05", "points of 51 lines within half a winding", "91.4 → 93.1 %"), ("held_patches", "area of 597 patches on one winding", "81.0 → 82.4 %")
b = read("benchmark.json").get("benchmark.json")
for key, what, page in names:
    row(f"**The team's benchmark** of PHerc. 332, `scrollturns` → corrected: {what}", page, f"{100 * b['scrollturns'][key]:.1f} → {100 * b['corrected'][key]:.1f} %" if b else "–")

# The three measures of a whole prize scroll: its parts by height, each weighted by its area, the touching patches by their pairs
scrolls = {}
for name, q in read("prize-*.json").items():
    scrolls.setdefault(name.split("-")[1], []).append(q)
one, touching, far = {}, {}, {}
for s, parts in scrolls.items():
    if len(parts) < 4:
        continue
    for who in "TurnLinks", "sheetwalk":
        u, area = [q["unrollings"][who] for q in parts], [q["cm2"] * q["all_have_a_surface"] for q in parts]
        pairs = [v["touching"]["pairs"] if v["touching"] else 0 for v in u]
        one[s, who] = 100 * sum(a * v["one_winding"][0] for a, v in zip(area, u)) / sum(area)
        touching[s, who] = 100 * sum(n * v["touching"]["one_apart"] for n, v in zip(pairs, u) if n) / sum(pairs)
        far[s, who] = 100 * sum(a * v["far"]["same"] for a, v in zip(area, u) if v["far"]) / sum(a for a, v in zip(area, u) if v["far"])
done = sorted({s for s, _ in one})
for values, what, page, ahead in (one, "area of a patch of sheet on one winding", "86.0 → 89.7 %", 13), (touching, "touching patches one winding apart", "94.4 → 95.3 %", 8), \
        (far, "the same number at 10 to 15 mm", "71.8 → 74.1 %", 10):
    m = [statistics.median(values[s, who] for s in done) for who in ("sheetwalk", "TurnLinks")] if done else []
    row(f"**Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): {what}", f"{page}; ahead in {ahead} of 13",
        f"{m[0]:.1f} → {m[1]:.1f} %; ahead in {sum(values[s, 'TurnLinks'] > values[s, 'sheetwalk'] for s in done)} of {len(done)}" if m else "–")

text = open(f"{got}/marks.txt").read() if os.path.exists(f"{got}/marks.txt") else ""
for start, what, page in ("all ", "all", "91.4 % of 8,156"), ("trust 90", "where our own trust is 90 or more", "98.3 %, 55 % of them"):
    m = re.search(rf"(?m)^{start}.*?([\d,]+) pairs +(\d+) % +right ([\d.]+) %", text)
    row(f"**Pairs of human marks in Scroll 1** counted right, without having seen one: {what}", page, (f"{m[3]} % of {m[1]}" if start == "all " else f"{m[3]} %, {m[2]} % of them") if m else "–")

page = dict(PHerc0332=("306", "113 → 2, with the links 1", "0.05, 9"), PHerc1451=("759", "187 → 0", "0.10, 44"), PHercParis4=("910", "182 → 4", "0.39, 47"))
changing = dict(PHerc0332="0.4, 2.0", PHerc1451="0.3, 1.4", PHercParis4="1.4, 7.9")
given = {name[6:-5]: q for name, q in read("given-*.json").items()}
for s, (many, switches, seconds) in page.items():
    q, now, took, busy = given.get(s), "–", "–", "–"
    if q:
        links = f", with the links {q['after_links']['changes']}" if "after_links" in q else ""
        now = f"{q['before'][0]['changes']} → {q['after']['changes']}{links} ({q['fibres']} fibres)"
        took = f"{q['given']['all_median']:.2f}, {q['given']['all_longest']:.0f}"
        busy = f"{q['given']['changed_median']:.1f}, {q['given']['changed_nine_in_ten']:.1f}" if "changed_median" in q["given"] else "–"
    row(f"**The team's fibres of {s}**, given one by one: sheet switches along them", f"{switches} ({many} fibres)", now)
    row("seconds for a fibre: half of them within, the slowest", seconds, took)
    row("seconds for one that changes a number: half of them within, nine in ten within", changing[s], busy)

print("| | on the pages (31 December 2026) | measured in this run |\n|---|---|---|\n" + "\n".join(rows))
print("\n*↓ less is better, ↑ more is better. The stores of the team's fibres grow, so there can be more fibres now. Seconds depend on the machine.*")
