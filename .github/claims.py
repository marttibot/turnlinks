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
    rows.append(f"| {what} | {page} | {now} |")


# A fifth of the 172 numbered training fibres of PHerc. 332 is held back, five times: [points on a wrong winding, all] of every fibre
for who, mostly, points in ("scrollturns", "19 → 2", "18.9 → 12.2 %"), ("max-unroll-24", "109 → 18", "64.9 → 21.5 %"), ("max-unroll-29", "131 → 43", "78.9 → 35.1 %"), \
        ("VOLUTA", "95 → 37", "61.7 → 30.1 %"):
    rounds = read(f"held-{who}-*.json")
    share = {side: [w / n for q in rounds.values() for w, n in q[side].values()] for side in (who, "corrected")} if rounds else {}
    note = "" if len(rounds) == 5 else f" ({len(rounds)} of 5 rounds)"
    many = f" of {len(share[who])}" if share else ""
    row(f"Fibres of PHerc. 332 that were held back and lie mostly on a wrong winding: {who} → corrected by TurnLinks", mostly + " of 172",
        " → ".join(str(sum(v > 0.5 for v in q)) for q in share.values()) + many + note if share else "–")
    row("their points on a wrong winding (mean of the fibres)", points, " → ".join(f"{100 * statistics.mean(q):.1f}" for q in share.values()) + " %" if share else "–")

names = ("held_fibre_off", "22 fibres, points on a wrong winding", "15.6 → 11.5 %"), ("f025", "51 lines, within a quarter winding", "74.8 → 75.5 %"), \
    ("f05", "51 lines, within half a winding", "91.3 → 93.1 %"), ("held_patches", "597 patches, area on one winding", "80.9 → 82.4 %")
b = read("benchmark.json").get("benchmark.json")
for key, what, page in names:
    row(f"The team's benchmark of PHerc. 332, {what}: scrollturns → corrected", page, f"{100 * b['scrollturns'][key]:.1f} → {100 * b['corrected'][key]:.1f} %" if b else "–")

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
for values, what, page, ahead in (one, "area of a patch of sheet on one winding", "86.0 → 89.7 %", 12), (touching, "touching patches one winding apart", "94.7 → 95.2 %", 7), \
        (far, "the same number at 10 to 15 mm", "73.2 → 76.0 %", 9):
    m = [statistics.median(values[s, who] for s in done) for who in ("sheetwalk", "TurnLinks")] if done else []
    row(f"Whole prize scrolls, {what} (medians): sheetwalk → TurnLinks with sheetwalk as a witness", f"{page}; ahead in {ahead} of 12",
        f"{m[0]:.1f} → {m[1]:.1f} %; ahead in {sum(values[s, 'TurnLinks'] > values[s, 'sheetwalk'] for s in done)} of {len(done)}" if m else "–")

text = open(f"{got}/marks.txt").read() if os.path.exists(f"{got}/marks.txt") else ""
for start, what, page in ("all ", "all", "91.4 % of 8,156"), ("trust 90", "where our own trust is 90 or more", "98.3 %, 55 % of them"):
    m = re.search(rf"(?m)^{start}.*?([\d,]+) pairs +(\d+) % +right ([\d.]+) %", text)
    row(f"Pairs of human marks in Scroll 1 that are counted right, from the scan alone: {what}", page, (f"{m[3]} % of {m[1]}" if start == "all " else f"{m[3]} %, {m[2]} % of them") if m else "–")

page = dict(PHerc0332=("306", "113 → 2, with the links 1", "0.05, 9"), PHerc1451=("759", "187 → 0", "0.10, 44"), PHercParis4=("910", "182 → 4", "0.39, 47"))
given = {name[6:-5]: q for name, q in read("given-*.json").items()}
for s, (many, switches, seconds) in page.items():
    q, now, took = given.get(s), "–", "–"
    if q:
        links = f", with the links {q['after_links']['changes']}" if "after_links" in q else ""
        now = f"{q['before'][0]['changes']} → {q['after']['changes']}{links} ({q['fibres']} fibres)"
        took = f"{q['given']['all_median']:.2f}, {q['given']['all_longest']:.0f}"
    row(f"{s}: sheet switches along the fibres of the team, before → after TurnLinks was given them one by one", f"{switches} ({many} fibres)", now)
    row("seconds for one of them: median, the slowest", seconds, took)

print("| | on the pages (30 December 2026) | measured in this run |\n|---|---|---|\n" + "\n".join(rows))
print("\n*The stores of the team's fibres grow, so there can be more fibres now. Seconds depend on the machine.*")
