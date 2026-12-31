"""For correct.yml and whole.yml: fetches windings (--fetch) and fibres (--fibres) from the address that somebody has given, finds the windings
in there and leads them to the scan in which we have numbered the scroll (--find), and says what the correction has done (--say) and what the fibres have changed (--along)"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

if sys.argv[1] == "--fetch":  # an address and a folder: an archive, or a folder on the web (with / at the end) that holds a folder for every winding
    address, root = sys.argv[2:4]
    os.makedirs(root, exist_ok=True)
    curl = lambda source, to: subprocess.run(["curl", "-sSfL", "--retry", "8", "-o", to, source], check=True)
    try:
        if address.endswith("/"):
            with urllib.request.urlopen(address, timeout=60) as r:
                names = [n for n in re.findall(r'href="(?:\./)?([^"/?]+)/"', r.read().decode()) if re.search(r"\d\D*$", n)]

            def one(name):
                os.makedirs(f"{root}/windings/{name}", exist_ok=True)
                for file in "x.tif", "y.tif", "z.tif":
                    curl(f"{address}{name}/{file}", f"{root}/windings/{name}/{file}")
                subprocess.run(["curl", "-sfL", "--retry", "3", "-o", f"{root}/windings/{name}/meta.json", f"{address}{name}/meta.json"])

            with ThreadPoolExecutor(8) as pool:
                list(pool.map(one, names))
        else:
            curl(address, root + "/file")
            unpacked = subprocess.run(["unzip", "-q", root + "/file", "-d", root], stderr=subprocess.DEVNULL).returncode == 0
            if not unpacked:
                subprocess.run(["tar", "-xf", root + "/file", "-C", root], check=True)
            os.remove(root + "/file")
    except (subprocess.CalledProcessError, OSError) as e:
        sys.exit(f"::error::{address} could not be fetched and unpacked ({e}). It has to be the address of a .zip or .tar.xz, or of a folder on the web with / at the end")
    sys.exit()

if sys.argv[1] == "--fibres":  # an address, or the word team; a folder; and the name of the configuration
    address, root, scroll = sys.argv[2:5]
    os.makedirs(root, exist_ok=True)
    source = f"https://dl.ash2txt.org/other/annotators/fibers_db/{scroll.split('_')[0]}/objects-hosted-v22.vcobj" if address == "team" else address
    to = root + "/" + (os.path.basename(source.partition("?")[0]) or "fibres")
    if subprocess.run(["curl", "-sSfL", "--retry", "5", "-o", to, source]).returncode:
        sys.exit(f"::error::There are no fibres at {source}" + ". The team has public ones of PHerc. 139, 332, 814, 1451, MANB and Scroll 1" * (address == "team"))
    if zipfile.is_zipfile(to):
        with zipfile.ZipFile(to) as z:
            z.extractall(root)
        some = [f for end in (".vcobj", ".json") for f in glob.glob(f"{root}/**/*{end}", recursive=True)]
        if not some:
            sys.exit(f"::error::{source} holds neither a VC3D store (.vcobj) nor an export (.json)")
        to = some[0]
    elif to.endswith(".vcobj"):  # what the store has not yet taken into its file
        subprocess.run(["curl", "-sfL", "--retry", "5", "-o", to + "-wal", source + "-wal"])
    print(f"GIVEN={to}")
    sys.exit()

if sys.argv[1] == "--find":  # a folder, which one in it (or nothing), what it is called, um of a voxel (or nothing), and the configuration of the scroll
    root, folder, called, um, config = sys.argv[2:7]
    many = {}
    for z in glob.glob(f"{root}/**/z.tif", recursive=True):
        many.setdefault(os.path.dirname(os.path.dirname(z)), []).append(os.path.basename(os.path.dirname(z)))
    if folder:
        many = {k: v for k, v in many.items() if k.rstrip("/").endswith("/" + folder.strip("/"))}
    if not many:
        sys.exit("::error::There is no folder with tifxyz surfaces in this file (x.tif, y.tif, z.tif and meta.json in a folder for every winding)" + f", or none that is called {folder}" * bool(folder))
    numbered = lambda names: {q[1] for q in (re.search(r"(\d+)\D*$", n) for n in names) if q}
    likely = lambda q: (len(numbered(q[1])) >= 10 and re.search("wind|turn|wrap|surface", os.path.basename(q[0]), re.I) is not None, len(numbered(q[1])), len(q[1]))
    for k, v in sorted(many.items(), key=likely, reverse=True):
        print(f"{k}: {len(v)} surfaces with {len(numbered(v))} numbers, for example {sorted(v)[0]}", file=sys.stderr)
    where, names = max(many.items(), key=likely)  # the most windings, not the most surfaces: some lay a second layer beside them, or patches
    if len(numbered(names)) < 10:
        sys.exit(f"::error::{where} has {len(numbered(names))} numbered windings. One tifxyz folder for every winding is needed, with its number at the end of the name, as in w+012 or turn_012. A long strip has to be cut into windings first")
    if len(many) > 1:
        print(f"::notice::Taken are the {len(names)} surfaces in {os.path.basename(where)}. If these are not the windings, name the folder", file=sys.stderr)

    # the scan in which their positions lie: if it is another one of this scroll, they are led to the one in which we have numbered it
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
    import numpy as np
    import tifffile

    import tl_vc3d
    import vesdata

    with open(config) as f:
        about = json.load(f)
    scan, ours = vesdata.voxel_um(about), re.search(r"\d{14}", about["ct"])[0]
    for n in names:
        at = f"{where}/{n}"
        meta = json.load(open(at + "/meta.json")) if os.path.exists(at + "/meta.json") else {}
        said = json.dumps([meta.get(k) for k in ("volume", "volume_uuid", "volume_id", "coordinates", "source")])
        volume = (re.search(r"\d{14}", said) or [ours])[0]
        its, m = tl_vc3d.scan_of(volume)
        if its != ours:
            sys.exit(f"::error::These windings lie in the volume {volume}. The scroll is numbered in {ours}, and no matrix between the two is known here (OTHERS in src/tl_vc3d.py)")
        factor = meta.get("scale_factor") or (meta.get("coordinates") or {}).get("scale_factor")
        size = float(um or meta.get("voxel_size_um") or meta.get("voxel_um") or 0)
        if m:
            full = float((re.search(volume + r"-([\d.]+)um", said) or [0, 0])[1])  # a voxel of that volume
            per = size / full if size and full else 1 / float(factor or 1)
            back, p = tl_vc3d.inverse(m), [tifffile.imread(f"{at}/{c}.tif").astype(np.float32) for c in "xyz"]
            there = np.isfinite(sum(p)) & (p[0] > 0) & (p[2] > 0)
            q = [(v.astype(float) + 0.5) * per - 0.5 for v in p]
            led = [np.asarray(v) for v in tl_vc3d.through(back[:12], q)]
            if len(back) > 12:
                led = [np.where(back[12] * q[0] + back[13] * q[1] + back[14] * q[2] < back[15], v, w) for v, w in zip(led, tl_vc3d.through(back[16:], q))]
            for c, v in zip("xyz", led):
                tifffile.imwrite(f"{at}/{c}.tif", np.where(there, v, -1).astype(np.float32))
            meta.update(voxel_size_um=scan, volume=ours, led_from=volume)
            for k in "scale_factor", "coordinates", "voxel_um":
                meta.pop(k, None)
        elif size:
            meta["voxel_size_um"] = size
        with open(at + "/meta.json", "w") as f:
            json.dump(meta, f)
    if m:
        print(f"::notice::The windings lie in the volume {volume}; they have been led to {ours}, in which the scroll is numbered", file=sys.stderr)
    called = re.sub(r"[^\w.-]+", "-", called).strip("-.") or "mine"
    print(f"FOLDER={where}\nCALLED={'mine' if called == 'corrected' else called}")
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
ways = asked[called], asked["corrected"], asked["renumbered"]
line = {q["name"]: q for q in along["before"]}
was, now = line[called], line["this run"]
windings = len(os.listdir(folder + "/windings"))
row = lambda what, up, *v: print(f"| {what} {'↑' if up else '↓'} | {' | '.join(map(str, v))} |")
percent = lambda k: [f"{100 * q[k]:.1f} %" for q in ways]
print(f"# {called}, corrected with the fibres of the team\n")
print(f"PHerc. 332. Given were {steps['fibres']}; the 22 fibres, the lines and the patches of the benchmark were not. You get it back in two ways, with the same numbers:"
      f"\n\n- `windings`: {windings} closed windings, one surface for each. They lie on yours wherever those have the sheet.\n- `renumbered`: your own surfaces, and no vertex has moved. Only the"
      " numbers change, and a winding is cut where they do; `renumbered.csv` lists all pieces. Where yours have a gap, a part of ours lies beside them (`_gap`). They count as you do; `windings` counts as TurnLinks' other files of this scroll.\n")
print(f"| | {called} | `windings` | `renumbered` |\n|---|---:|---:|---:|")
row("**the fibres that were given:** so often the number changes along them", False, was["changes"], now["changes"], "the same")
row("**the team's benchmark, not given:** points of its 22 fibres on a wrong winding", False, *percent("held_fibre_off"))
row("points of its 51 lines within a quarter winding", True, *percent("f025"))
row("the same, within half a winding", True, *percent("f05"))
row("area of its 597 patches that lies on one winding", True, *percent("held_patches"))
print("\n↓ less is better, ↑ more is better. All surfaces are `tifxyz`, one folder each. How: [remake_0332.py](https://github.com/marttibot/turnlinks/blob/main/src/eval/remake_0332.py)."
      " If a line gets worse, the fibres have pulled a winding to the wrong place: `turnlinks.py live` shows where. Scan, surface prediction, fibres and benchmark: Vesuvius Challenge,"
      " CC BY-NC 4.0; for the unrolling itself the licence of its author holds.")
