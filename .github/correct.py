"""For correct.yml: finds the windings in what somebody has sent (--find), and says what the correction has done (--say). For whole.yml: what
the fibres have changed (--along)"""
import glob
import json
import os
import re
import sys

if sys.argv[1] == "--find":
    root, folder, called, um = sys.argv[2:6]
    many = {}
    for z in glob.glob(f"{root}/**/z.tif", recursive=True):
        many.setdefault(os.path.dirname(os.path.dirname(z)), []).append(os.path.basename(os.path.dirname(z)))
    if folder:
        many = {k: v for k, v in many.items() if k.rstrip("/").endswith("/" + folder.strip("/"))}
    if not many:
        sys.exit("::error::There is no folder with tifxyz surfaces in this file (x.tif, y.tif, z.tif and meta.json in a folder for every winding)" + f", or none that is called {folder}" * bool(folder))
    where, names = max(many.items(), key=lambda q: len(q[1]))
    numbers = {re.search(r"(\d+)\D*$", n)[1] for n in names if re.search(r"(\d+)\D*$", n)}
    print(f"{len(names)} surfaces in {where}, for example {sorted(names)[0]}", file=sys.stderr)
    if len(numbers) < 20:
        sys.exit(f"::error::{where} has {len(numbers)} numbered windings. One tifxyz folder for every winding is needed, with its number at the end of the name, as in w+012 or turn_012")
    called = re.sub(r"[^\w.-]+", "-", called).strip("-.") or "mine"
    print(f"FOLDER={where}{f'@{float(um)}' if um else ''}\nCALLED={'mine' if called == 'corrected' else called}")
    sys.exit()

if sys.argv[1] == "--along":
    before, after = (json.load(open(f)) for f in sys.argv[2:4])
    now = next(q for q in after["before"] if q["name"] == "this run")
    print(f"### What the {before['fibres']:,} fibres have changed\n\n| | the winding changes along them | of the long ones without a change |\n|---|---:|---:|")
    for q in [*before["before"], dict(now, name="**with the fibres**")]:
        print(f"| {'before' if q['name'] == 'this run' else q['name']} | {q['changes']:,} times | {q['whole']} of {q['long']} |")
    sys.exit()

called, along, benchmark, steps, folder = sys.argv[2:7]
along, asked, steps = (json.load(open(f)) for f in (along, benchmark, steps))
before, after = asked[called], asked["corrected"]
line = {q["name"]: q for q in along["before"]}
was, now = line[called], line["this run"]
windings = len(os.listdir(folder + "/windings"))
row = lambda what, a, b, up: print(f"| {what} {'↑' if up else '↓'} | {a} | {b} |")
percent = lambda k: (f"{100 * before[k]:.1f} %", f"{100 * after[k]:.1f} %")
print(f"# {called}, corrected with the fibres of the team\n")
print(f"PHerc. 332: {windings} windings. Given were {steps['fibres']}; the 22 fibres, the lines and the patches of the benchmark were not.\n")
print(f"| | {called} | corrected |\n|---|---:|---:|")
row("**the fibres that were given:** so often the winding changes along them", was["changes"], now["changes"], False)
row("**the team's benchmark, not given:** points of its 22 fibres on a wrong winding", *percent("held_fibre_off"), False)
row("points of its 51 lines within a quarter winding", *percent("f025"), True)
row("the same, within half a winding", *percent("f05"), True)
row("area of its 597 patches that lies on one winding", *percent("held_patches"), True)
print("\n↓ less is better, ↑ more is better. The corrected windings (`tifxyz`, one folder each) lie on the surfaces of the unrolling that was given, wherever it has the sheet; only the"
      " numbers are others. How: [remake_0332.py](https://github.com/marttibot/turnlinks/blob/main/src/eval/remake_0332.py). If a line gets worse, the fibres have pulled a winding to"
      " the wrong place: `turnlinks.py live` shows where. Scan, surface prediction, fibres and benchmark: Vesuvius Challenge, CC BY-NC 4.0; for the unrolling itself the licence of its"
      " author holds.")
