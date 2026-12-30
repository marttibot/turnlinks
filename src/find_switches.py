#!/usr/bin/env python3
"""Where does an unrolling switch sheets? A list of places, from another unrolling beside it.  Part of TurnLinks, MIT licence.

    python3 src/find_switches.py CONFIG.json MINE=WINDINGS OTHER=WINDINGS [--z A:B] [--least 0.5] [--csv OUT.csv]
                                 [--points OUT.json] [--picture OUT.png] [--look FOLDER] [--places 12]

CONFIG: the scroll (configs/PHerc0139_2um.json ...): its axis, its scan, which way it turns. MINE, OTHER: any two names. WINDINGS is a
folder of tifxyz surfaces, both in the same scan. In OTHER there is one for every winding, and the last number in the name of its
folder is the number of the winding. MINE may also be a strip of many turns, or several strips. Where a count begins does not matter,
nor at which angle. The size of a voxel comes from meta.json; @UM at the end of the folder sets it.

Follow a sheet of MINE and ask at every place on which winding of OTHER it lies. As long as both keep to their sheets, the two counts
differ by the same amount. Where the difference changes, one of the two has left its sheet, or both have: mostly a sheet switch. A lost sheet
mostly takes the windings outside of it along, so the borders of neighbouring windings that lie on top of each other are one place of
the list. The places with the most papyrus at stake come first. For each of them:

- the innermost surface of MINE where it shows (of a strip: +N, the turn on it), and on which two windings of OTHER this surface lies
  on either side of the border; through how many windings the border goes
- a point on the border, x y z in voxels of the scan, as VC3D shows them; its length, and from which height to which it goes
- cm2: the area that would come to other windings

The list does not say which of the two is wrong. Where people have traced fibres in OTHER (our unrollings named _best), it is mostly
MINE. Look there in the scan, or trace a fibre across the place: with TurnLinks the whole scroll is then solved again
(docs/INSIDE_VC3D.md).

--z        only between two heights, in voxels of the scan
--least    cm2: a difference counts if it holds over at least so much of a winding
--csv      the list as a table; --points: the same places as points for VC3D (vc_object_ingest --point-collections OUT.json)
--picture  all windings of MINE side by side, from the core outward; the colour is the difference
--look     of each of the first --places places two cuts through the scan, with the lines of both unrollings on them (tl_look.py): there
           one sees which of the two leaves its sheet. Only this reads the scan, some megabytes for every place

It needs no graphics card and nothing compiled: Python with numpy, scipy, tifffile, imagecodecs and requests, matplotlib for the
pictures, and numcodecs for --look."""

import argparse
import copy
import csv
import glob
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/eval", HERE]
import tl_marks
import tl_witness
import vesdata
from tifxyz import areas, of_vertices
from windings import HIGH, Windings, turns_at, unit_of

APART = 0.35  # mm from one place that is asked to the next
AROUND, CLOSE = 7, 4.0  # places to a side in which the commonest difference counts; mm: how far a hole is filled from its edge
NEXT = 1.5  # mm: the borders of two neighbouring windings are one place if they come so close


def surfaces(folder, like):
    """Of every tifxyz under this folder: number, name, positions (z y x in voxels of the run; rows along the scroll, columns round it), and where
    there is one. like: how the other unrolling is read, for the axis and the size of a voxel"""
    folder, _, um = folder.partition("@")
    u = copy.copy(like)
    u.um = float(um) if um else None
    found = sorted({os.path.dirname(f) for f in glob.glob(folder + "/**/z.tif", recursive=True)}, key=lambda d: (tl_witness.number(os.path.basename(d)) or 0, d))
    if not found:
        sys.exit(f"{folder} has no tifxyz surfaces")
    for k, d in enumerate(found):
        x, there = u.read(d, APART * 250)
        if there.sum() < 30 or min(there.shape) < 3:
            continue
        rise = [np.nanmedian(np.abs(np.diff(np.where(there, x[..., 0], np.nan), axis=i))) for i in (0, 1)]
        if rise[1] > rise[0]:  # its rows run round the scroll
            x, there = x.transpose(1, 0, 2), there.T
        n = tl_witness.number(os.path.basename(d))
        yield (k + 1 if n is None else n), os.path.basename(d), x, there


def commonest(level, there):
    """At every place the commonest difference around it"""
    best, most = np.full(level.shape, np.nan), np.zeros(level.shape, np.float32)
    for v in np.unique(level[np.isfinite(level)]):
        near = ndi.uniform_filter((level == v).astype(np.float32), AROUND, mode="constant")
        best, most = np.where(near > most + 1e-6, v, best), np.maximum(most, near)
    return np.where(there & (most > 1e-3), best, np.nan)


def parts(level):
    """Connected parts of a winding with one difference, numbered from 1"""
    label, count = np.zeros(level.shape, np.int32), 0
    for v in np.unique(level[np.isfinite(level)]):
        some, n = ndi.label(level == v)
        label = np.where(some > 0, some + count, label)
        count += n
    return label, count


def clean(level, there, area, least):
    """The differences without small spots, holes filled from their edges; the parts, and how large each is"""
    level = commonest(level, there)
    label, count = parts(level)
    size = np.bincount(label.ravel(), area.ravel(), count + 1)
    level = np.where((label > 0) & (size[label] >= least), level, np.nan)
    if np.isnan(level).all():
        return level, label * 0, size[:1]
    far, near = ndi.distance_transform_edt(np.isnan(level), return_indices=True)
    level = np.where(there & (far * APART < CLOSE), level[tuple(near)], np.nan)
    label, count = parts(level)
    return level, label, np.bincount(label.ravel(), area.ravel(), count + 1)


def borders(label):
    """Where two parts meet: {(one, two): places on their border}"""
    out = {}
    for one, two in ((label[:-1], label[1:]), (label[:, :-1], label[:, 1:])):
        r, c = np.nonzero((one != two) & (one > 0) & (two > 0))
        a, b = one[r, c], two[r, c]
        for pair in np.unique(np.stack([np.minimum(a, b), np.maximum(a, b)], 1), axis=0) if len(r) else ():
            m = (np.minimum(a, b) == pair[0]) & (np.maximum(a, b) == pair[1])
            out.setdefault(tuple(int(v) for v in pair), []).append(np.stack([r[m], c[m]], 1))
    return {k: np.concatenate(v) for k, v in out.items()}


class Differences:
    """Of every surface of MINE the difference between the two counts, on a grid of places about APART from each other"""

    def __init__(self, folder, other, unit, low, high, least):
        self.unit, self.least, self.sign, self.sheets = unit, least, other.u.sign, []
        found, like = [], copy.copy(other.u)
        for w, name, x, there in surfaces(folder, other.u):
            x = np.where(there[..., None], x, np.nan)
            some = x[:: max(1, len(x) // 100)], x[:, :: max(1, x.shape[1] // 100)]
            step = [max(1, int(round(APART * 1000 / unit / max(np.nanmedian(np.linalg.norm(np.diff(some[1 - k], axis=k), axis=-1)), 1e-3)))) for k in (0, 1)]
            x = x[step[0] // 2 :: step[0], step[1] // 2 :: step[1]]
            there = np.isfinite(x).all(-1) & (x[..., 0] >= low) & (x[..., 0] < high)
            rows = np.flatnonzero(there.any(1))
            if there.sum() < 30 or min(there.shape) < 3:
                continue
            s = slice(rows[0], rows[-1] + 1)
            x, there = x[s].astype(np.float32), there[s]
            round_it = like.along(np.where(there[..., None], x, 0), there)
            found.append(dict(w=w, name=name, x=x, there=there, begins=np.nanmin(round_it), long=np.ptp(round_it[np.isfinite(round_it)]) > 1.5, radius=float(np.hypot(*like.from_core(x[there]).T).mean())))
        if not found:
            sys.exit("there is no surface between these heights")
        number, radius = (np.array([q[k] for q in found], float) for k in ("w", "radius"))
        rises = np.corrcoef(number, radius)[0, 1] if len(set(number)) > 2 else 1.0
        self.numbered = len(set(number)) == len(found) and abs(rises) > 0.9 and np.mean([q["long"] for q in found]) < 0.25  # one winding each, with its number; in a crushed core a few may go round twice
        like.seam = float(np.angle(np.exp(2j * np.pi * np.array([q["begins"] for q in found])).sum()) / (2 * np.pi))  # where they begin
        for q in found:
            turn = like.turns(0, np.where(q["there"][..., None], q["x"], 0), q["there"]) + (np.copysign(1, rises) * q["w"] if self.numbered else 0)
            q["turn"] = np.where(q["there"], turn + like.seam - other.u.seam, np.nan)  # as OTHER would count, but for a whole number
        asked = np.concatenate([q["x"][q["there"]] for q in found])
        more = np.round(turns_at(other, asked, HIGH / unit)[0] - np.concatenate([q["turn"][q["there"]] for q in found]))
        self.met, begin = float(np.isfinite(more).mean()), 0
        for q in found:
            level = np.full(q["there"].shape, np.nan)
            level[q["there"]] = more[begin : begin + q["there"].sum()]
            begin += q["there"].sum()
            area = of_vertices(areas(q["x"][..., 2], q["x"][..., 1], q["x"][..., 0], q["there"])) * (unit / 1e4) ** 2
            level, label, size = clean(level, q["there"], area, least)
            self.sheets.append(dict(q, level=level, label=label, size=size, area=area))
        if not self.numbered:  # each surface has a count of its own
            for q in self.sheets:
                values, many = np.unique(q["level"][np.isfinite(q["level"])], return_counts=True)
                usual = values[many.argmax()] if len(values) else 0
                q["turn"], q["level"] = q["turn"] + usual, q["level"] - usual

    def places(self):
        """Every border; those of neighbouring windings that lie on top of each other are one place"""
        found = []
        for q in self.sheets:
            for (a, b), at in borders(q["label"]).items():
                if min(q["size"][a], q["size"][b]) < self.least:
                    continue
                p, turn = q["x"][at[:, 0], at[:, 1]], q["turn"][at[:, 0], at[:, 1]]
                ok = np.isfinite(turn)
                if ok.sum() < 2:
                    continue
                values = sorted(float(q["level"][q["label"] == k][0]) for k in (a, b))
                turn = turn + values[0]  # on the inner one of the two windings of OTHER
                length = float(np.linalg.norm(np.ptp(p[ok], axis=0))) * self.unit / 1000 if not q["long"] else len(at) * APART
                found.append(dict(sheet=q, points=p[ok], turn=turn[ok], more=int(values[1] - values[0]), cm2=float(min(q["size"][a], q["size"][b])), length=length))
        if not found:
            return []
        group = np.arange(len(found))

        def root(i):
            while group[i] != i:
                i = group[i]
            return i

        owner, points, turns = (np.concatenate([np.broadcast_to(i, len(f["turn"])) if k is None else f[k] for i, f in enumerate(found)]) for k in (None, "points", "turn"))
        far, near = cKDTree(points).query(points, k=min(24, len(points)), distance_upper_bound=NEXT * 1000 / self.unit)
        near = np.where(np.isfinite(far), near, 0)
        apart = np.abs(turns[near] - turns[:, None])
        r, c = np.nonzero(np.isfinite(far) & (apart > 0.5) & (apart < 1.5) & (owner[near] != owner[:, None]))
        pairs, many = np.unique(np.stack([owner[r], owner[near[r, c]]], 1), axis=0, return_counts=True)
        for (i, j), n in zip(pairs, many):
            if n >= 3:
                group[root(j)] = root(i)
        out, places = {}, []
        for i in range(len(found)):
            out.setdefault(root(i), []).append(found[i])
        for some in out.values():
            some.sort(key=lambda f: (f["turn"].min(), -f["length"]))
            first, p, turn = some[0], np.concatenate([f["points"] for f in some]), np.concatenate([f["turn"] for f in some])
            k = np.linalg.norm(first["points"] - np.median(first["points"], axis=0), axis=1).argmin()
            q = first["sheet"]
            through = len(np.unique(np.floor(turn))) if q["long"] else len({f["sheet"]["name"] for f in some})
            name = str(q["w"]) if self.numbered else q["name"]
            if q["long"]:  # which turn of the strip
                name += f"+{int(first['turn'][k] - np.nanmin(q['turn'])) + 1}"
            inner = int(np.floor(first["turn"][k]))
            places.append(dict(sheet=q, winding=name, beside=[inner * self.sign, (inner + first["more"]) * self.sign], through=through, at=first["points"][k], length=max(f["length"] for f in some), heights=(float(p[:, 0].min()), float(p[:, 0].max())), cm2=sum(f["cm2"] for f in some)))
        return sorted(places, key=lambda q: -q["cm2"])


def picture(file, d, names, scale):
    """All turns of MINE side by side from the core outward, the height upward, coloured by the difference less the commonest one"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap

    z, turn, level = (np.concatenate([(q["x"][..., 0] if k == "z" else q[k])[np.isfinite(q["level"]) & np.isfinite(q["turn"])] for q in d.sheets]) for k in ("z", "turn", "level"))
    turn = turn if d.numbered else turn + level
    values, weight = np.unique(level, return_counts=True)
    low, high, first, last = z.min(), z.max(), np.floor(turn.min()), np.ceil(turn.max())
    rows, columns = 400, 1900
    r, c = ((z - low) / (high - low) * (rows - 1)).astype(int), ((turn - first) / (last - first) * (columns - 1)).astype(int)
    votes = np.zeros((9, rows * columns), np.float32)
    np.add.at(votes, (np.clip(level - values[weight.argmax()], -4, 4).astype(int) + 4, r * columns + c), 1)
    near = np.stack([ndi.uniform_filter(v.reshape(rows, columns), (5, 3)) for v in votes])  # a pixel without a place takes the commonest one around it
    page = np.where(near.max(0) > 1e-6, near.argmax(0) - 4.0, np.nan)
    colours = ["#7f0f1c", "#c8443c", "#ef9a63", "#fbd9a5", "#dcdcdc", "#a9d3ea", "#5a9fd0", "#2f66a9", "#1b2f6b"]
    fig, ax = plt.subplots(figsize=(15, 4.4), dpi=130)
    shown = ax.imshow(page, origin="lower", aspect="auto", interpolation="nearest", cmap=ListedColormap(colours), norm=BoundaryNorm(np.arange(-4.5, 5), 9), extent=(first, last, low * scale, high * scale))
    ax.set_xlabel(f"windings of {names[0] if d.numbered else names[1]}, from the core outward")
    ax.set_ylabel("height, voxels of the scan")
    ax.set_title(f"By how many windings the counts of {names[1]} and {names[0]} differ, less what they mostly differ by. At every border one of the two has left its sheet, or both", fontsize=10.5, loc="left")
    bar = fig.colorbar(shown, ax=ax, ticks=range(-4, 5), pad=0.01)
    bar.ax.set_yticklabels(["−4 or more", "−3", "−2", "−1", "0", "+1", "+2", "+3", "+4 or more"])
    fig.tight_layout()
    fig.savefig(file)
    plt.close(fig)


def looks(folder, places, mine, other, names, about, wide=3.2):
    """Of each of these places two cuts through the scan, with the lines of both unrollings"""
    import tl_look

    os.makedirs(folder, exist_ok=True)
    scan, (own, others), (first, rest) = tl_look.Scan(about), *tl_look.COLOURS[:2]
    all_ = [(q, tl_look.cuts(q["at"], other.u.from_core(q["at"]), wide, scan.unit), ([], []), ([], [])) for q in places]
    below = [([], []) for _ in places]  # the lines of OTHER are wider and lie under those of MINE: so both are seen where they run together
    for number, name, x, there in surfaces(mine, other.u):  # each is read once
        x = np.where(there[..., None], x, np.nan)
        for q, two, back, front in all_:
            for cut, thin, thick in zip(two, back, front):
                lines = cut.lines(x)
                k = min(range(len(lines)), key=lambda i: np.hypot(*lines[i].T).min(), default=None) if name == q["sheet"]["name"] else None  # of a strip the turn that is meant
                thin += [(p, others, 0.8, "", 0) for i, p in enumerate(lines) if i != k]
                thick += [(lines[k], own, 2.0, f"{names[0]} {q['winding']}", 0)] if k is not None else []
    for (q, two, _, _), under in zip(all_, below):
        for w, x, _ in other.sheets:
            colour, where = dict(zip(q["beside"], ((first, 0.02), (tl_look.SECOND, 0.12)))).get(w * other.u.sign, (None, 0))
            for cut, lines in zip(two, under):
                lines += [(p, colour or rest, 5.0 if colour else 1.8, f"{names[1]} {w * other.u.sign}" if colour else "", where) for p in cut.lines(x)]
    scale = scan.unit / vesdata.voxel_um(about)
    for k, (q, two, back, front) in enumerate(all_):
        x, y, z = (int(round((v + 0.5) * scale - 0.5)) for v in q["at"][::-1])
        title = f"Place {k + 1}: {names[0]} {q['winding']} lies on {names[1]} {q['beside'][0]} on one side of the border, on {q['beside'][1]} on the other.  x y z {x} {y} {z}"
        tl_look.picture(f"{folder}/place_{k + 1:02d}.jpg", scan, two, [sorted(a, key=lambda p: p[2]) + b + c for a, b, c in zip(below[k], back, front)], title)
        print(f"  {folder}/place_{k + 1:02d}.jpg", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("mine", metavar="MINE=WINDINGS")
    ap.add_argument("other", metavar="OTHER=WINDINGS")
    ap.add_argument("--z", metavar="A:B")
    ap.add_argument("--least", type=float, default=0.5, metavar="CM2")
    ap.add_argument("--csv", metavar="OUT.csv")
    ap.add_argument("--points", metavar="OUT.json")
    ap.add_argument("--picture", metavar="OUT.png")
    ap.add_argument("--look", metavar="FOLDER")
    ap.add_argument("--places", type=int, default=12, metavar="N")
    a = ap.parse_args()
    if "=" not in a.mine or "=" not in a.other:
        ap.error("name both: MINE=FOLDER OTHER=FOLDER")
    t0 = time.time()
    with open(a.config) as f:
        about = json.load(f)
    names, folders = zip(*(q.split("=", 1) for q in (a.mine, a.other)))
    unit, scan = unit_of(about), vesdata.voxel_um(about)
    scale = unit / scan
    to_scan = lambda v: (np.asarray(v, float) + 0.5) * scale - 0.5
    low, high = ((float(v) + 0.5) / scale - 0.5 for v in a.z.split(":")) if a.z else (-1e9, 1e9)
    other = Windings(folders[1], about, (low, high))
    d = Differences(folders[0], other, unit, low, high, a.least)
    cm2 = sum(float(q["area"].sum()) for q in d.sheets)
    known = np.concatenate([q["level"][np.isfinite(q["level"])] for q in d.sheets])
    if not len(known):
        sys.exit(f"nowhere do both have a surface within {HIGH:.0f} um of each other. Do they lie in the same scan ({os.path.basename(about['ct'].rstrip('/'))})? "
                 f"And in voxels of this size? If not, and meta.json does not say it, write the size behind the folder: {names[0]}={folders[0].partition('@')[0]}@9.596")
    values, many = np.unique(known, return_counts=True)
    print(f"{cm2:,.0f} cm2 of {names[0]} on {len(d.sheets)} surfaces, {names[1]}: {len(other.sheets)} windings; at {100 * d.met:.0f} % of the places {names[1]} has a surface within {HIGH:.0f} um")
    print("the difference of the two numbers, less the commonest one: " + ", ".join(f"{int(v - values[many.argmax()]):+d} on {100 * n / many.sum():.1f} %" for v, n in sorted(zip(values, many), key=lambda q: -q[1])[:7]))
    places = d.places()
    if places:
        print(f"\n{len(places)} place{'s' * (len(places) > 1)} where the two part, one in {cm2 / len(places):.0f} cm2 ({time.time() - t0:.0f} s). The one{'s' * (len(places) > 1)} with the most papyrus at stake:\n")
        print(f"{'':>4} {names[0][:14]:>14} {names[1][:12]:>12} {'through':>8} {'x':>7} {'y':>7} {'z':>7} {'mm':>6} {'from z':>7} {'to z':>7} {'cm2':>7}")
    else:
        print(f"\nthe two part nowhere ({time.time() - t0:.0f} s)")
    table = []
    for k, q in enumerate(places):
        z, y, x = to_scan(q["at"])
        table.append([k + 1, q["winding"], *q["beside"], q["through"], *(int(round(v)) for v in (x, y, z)), round(q["length"], 1), *(int(round(float(to_scan(v)))) for v in q["heights"]), round(q["cm2"], 1)])
        if k < 25:
            r = table[-1]
            print(f"{r[0]:>4} {r[1]:>14} {f'{r[2]} | {r[3]}':>12} {r[4]:>8} {r[5]:>7} {r[6]:>7} {r[7]:>7} {r[8]:>6} {r[9]:>7} {r[10]:>7} {r[11]:>7}")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            csv.writer(f).writerows([["place", "surface_of_" + names[0], "winding_of_" + names[1], "and_beyond_the_border", "through_windings", "x", "y", "z", "border_mm", "from_z", "to_z", "cm2_at_stake"], *table])
    if a.points:
        points = {str(k + 1): dict(p=[float(v) for v in r[5:8]], wind_a=None, creation_time=0) for k, r in enumerate(table)}
        one = dict(name=f"where {names[0]} and {names[1]} part", points=points, metadata=dict(winding_is_absolute=False), color=[1, 0.35, 0.2])
        with open(a.points, "w") as f:
            json.dump(tl_marks.points_file({"1": one}, scan, about), f)
    if a.picture:
        picture(a.picture, d, names, scale)
    if a.look:
        looks(a.look, places[: a.places], folders[0], other, names, about)


if __name__ == "__main__":
    main()
