#!/usr/bin/env python3
"""Labels a scroll as one piece and as overlapping parts put together by tl_join, and compares cost and numbers.
Part of TurnLinks, MIT licence.

usage: test_join.py          artificial scroll with known numbers and planted errors; exit code 1 if a check fails
       test_join.py RUN      the same comparison for a finished run folder, cut into chunks of one layer; only reports

"One piece" is the exact minimum of the whole cost (tl_label): the usual way. The parts are for computers with too
little memory; here --mem 0 asks src/tl_parts.py for them. With CUBE=1 the join keeps every sheetlet on its own and must
find the same minimum. With the usual settings small groups of sheetlets move together: smaller, and nearly as good.
"""

import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
PITCH, HEIGHT, ROW = 28, 24, 4096  # size of a window in plane and along z, voxels; window = ROW * row + column


def artificial_scroll(folder, layers=13, size=22, spacing=9.0, seed=3, slip=None):
    """A spiral  r = spacing * (number + angle / 2 pi), cut into windows, with wrong and missing links.
    slip = (angle, angle, radius, radius): on their way into this sector 7 of 10 links go to the next sheet, on their way
    out of it they come back. Returns the true number of every sheetlet, chunk by chunk."""
    rng = np.random.default_rng(seed)
    centre = (size - 1) / 2 * PITCH
    layer, row, column = (v.ravel() for v in np.meshgrid(range(layers), range(size), range(size), indexing="ij"))
    y, x = row * PITCH - centre, column * PITCH - centre
    radius, angle = np.hypot(y, x), np.arctan2(y, x) % (2 * np.pi)
    # sheets n that pass within half a window of the window centre
    sheets, place = [], {}  # place: (layer, row, column, number) -> id
    for w in np.flatnonzero((radius > 3 * spacing) & (radius < centre)):
        at = spacing * (np.arange(200) + angle[w] / (2 * np.pi))
        side = rng.choice([-1, 1])  # the normal of a window may point inward or outward
        for n in np.flatnonzero(np.abs(at - radius[w]) <= PITCH / 2)[::side]:
            if rng.random() < 0.9:  # the rest was not detected
                sheets.append((layer[w], row[w], column[w], n, side, at[n], angle[w], side * (at[n] - radius[w])))
                place[layer[w], row[w], column[w], n] = len(sheets) - 1
    s = np.array(sheets)
    n, side, r, a = s[:, 3].astype(int), s[:, 4], s[:, 5], s[:, 6]
    sl = np.zeros((len(s), 14), np.float32)
    sl[:, 0], sl[:, 1] = s[:, 0], s[:, 1] * ROW + s[:, 2]
    sl[:, 2:5] = np.c_[s[:, 0] * HEIGHT, r * np.sin(a), r * np.cos(a)]
    sl[:, 5:8] = np.c_[0 * r, np.sin(a), np.cos(a)] * side[:, None]
    sl[:, 8], sl[:, 9], sl[:, 10] = s[:, 7], 1, 100

    # links to the windows around; at the cut (angle 0) the number rises by one
    def sector(u, v):
        q, p = u * PITCH - centre, v * PITCH - centre
        return int(slip[0] < np.arctan2(q, p) % (2 * np.pi) < slip[1] and slip[2] < np.hypot(q, p) < slip[3])

    links = []
    around = [(0, 0, 1), (0, 1, 0), (1, 0, 0), (0, 1, 1), (0, 1, -1), (1, 0, 1), (1, 0, -1), (1, 1, 0), (1, -1, 0)]
    torn = (np.abs(a - 2.0) < 0.35) & (np.abs(r - 0.6 * centre) < 40) & (np.abs(s[:, 0] - layers / 2) < 3)
    for i, (l, u, v) in enumerate(s[:, :3].astype(int)):
        for dl, du, dv in around:
            before, after = u * PITCH - centre >= 0, (u + du) * PITCH - centre >= 0
            ahead = u * PITCH - centre, v * PITCH - centre, du, dv
            right = ahead[1] + (-ahead[0] / (du * PITCH) if du else 0) * dv * PITCH >= 0
            cross = 0 if before == after or not right else 1 if after else -1
            # a torn zone where most links jump to the next sheet, and 15 % wrong links everywhere
            wrong = rng.choice([-1, 1]) if rng.random() < 0.15 else int(torn[i] and dl == 0 and rng.random() < 0.85)
            if slip and rng.random() < 0.7:
                wrong += sector(u + du, v + dv) - sector(u, v)
            j = place.get((l + dl, u + du, v + dv, n[i] + cross + wrong))
            if j is not None and rng.random() < 0.9:
                links.append((i, j, np.float32(rng.uniform(0.2, 1.0)).view(np.int32)))
    links = np.array(links, np.int32)

    # sheets between neighbours of one window, as the spacing field would count them
    den = np.full(len(s), -1, np.float32)
    same = (s[1:, :3] == s[:-1, :3]).all(1)
    den[:-1][same] = np.abs(n[1:] - n[:-1])[same] + rng.normal(0, 0.12, same.sum())
    os.makedirs(folder, exist_ok=True)
    write_chunks(folder, sl, side.astype(np.float32), links, den, 2, n)
    with open(folder + "/solve.cfg", "w") as f:
        f.write("chirality 1\ncut 0\ncore 0 0 0\n")
    return np.concatenate([np.load(f"{folder}/{c}.npy") for c in chunks_of(folder)])


def chunks_of(folder):
    with open(folder + "/run.json") as f:
        return json.load(f)["chunks"]


def write_chunks(folder, sl, ori, links, den, layers, truth=None, names=()):
    """Chunks of `layers` window layers; neighbours share one more, as tl_run.py writes them."""
    names, layer = list(names), sl[:, 0].astype(int)
    for first in range(layer.min(), layer.max(), layers):
        mine = np.flatnonzero((layer >= first) & (layer <= first + layers))
        now_at = np.full(len(sl), -1, np.int32)
        now_at[mine] = np.arange(len(mine))
        inside = links[(now_at[links[:, 0]] >= 0) & (now_at[links[:, 1]] >= 0)].copy()
        inside[:, :2] = now_at[inside[:, :2]]
        name = f"c{first:05d}"
        for data, kind in ((sl, ".sl"), (ori, ".ori"), (den, ".den")):
            if data is not None:
                data[mine].tofile(f"{folder}/{name}{kind}")
        inside.tofile(f"{folder}/{name}.wrel")
        if truth is not None:
            np.save(f"{folder}/{name}.npy", truth[mine])
        names.append(name)
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(chunks=names), f)


def cut_run(run, folder):
    """The chunks of a finished run, cut into chunks of one layer."""
    os.makedirs(folder, exist_ok=True)
    names = []
    for c in chunks_of(run):
        p = f"{run}/{c}"
        den = np.fromfile(p + ".den", np.float32) if os.path.exists(p + ".den") else None
        sl, links = np.fromfile(p + ".sl", np.float32).reshape(-1, 14), np.fromfile(p + ".wrel", np.int32).reshape(
            -1, 3
        )
        write_chunks(folder, sl, np.fromfile(p + ".ori", np.float32), links, den, 1, names=names)
        names = chunks_of(folder)
    with open(run + "/solve.cfg") as f, open(folder + "/solve.cfg", "w") as g:
        g.write(f.read())


def label(folder, *options, **settings):
    """Runs the label stage; returns its summary and the numbers of all sheetlets."""
    cmd = [sys.executable, f"{SRC}/tl_parts.py", folder, "--threads", "1", *options]
    p = subprocess.run(cmd, env=dict(os.environ, **settings), capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stdout + p.stderr)
    with open(folder + "/solve.json") as f:
        summary = json.load(f)
    labels = [np.fromfile(f"{folder}/{c}.lab", np.int32).reshape(-1, 4)[:, 0] for c in chunks_of(folder)]
    return summary, np.concatenate(labels)


def equal(a, b):
    """Share of equal numbers; one constant between the two sets does not count."""
    return np.unique(a - b, return_counts=True)[1].max() / len(a)


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as folder:
        given = sys.argv[1] if len(sys.argv) > 1 else None
        truth = cut_run(given, folder) if given else artificial_scroll(folder)
        chunks = len(chunks_of(folder))
        part = min(chunks // 2, chunks - 3)  # chunks per part: at least two parts (tl_parts.py)
        if part < 1:
            sys.exit("the run must have at least 5 window layers")
        whole, exact = label(folder)
        print(
            f"{whole['sheetlets']} sheetlets, {whole['relations']} links, {chunks} chunks; exact cost {whole['cost']}"
        )
        if not given:
            check(f"solved {whole['solved']}: proven minimum", whole["proven_minimum"] and "groups" not in whole)
            check(f"one piece: {100 * equal(exact, truth):.2f} % true numbers (>= 99)", equal(exact, truth) >= 0.99)
        # The tilt of the step odds is worked out per call, so near the border of two parts it differs by a hair.
        for name, most, settings in (("CUBE=1", 1e-4, dict(CUBE="1")), ("usual settings", 0.01, {})):
            joined, numbers = label(folder, "--mem", "0", "--part-chunks", str(part), **settings)
            more, same = joined["cost"] / whole["cost"] - 1, equal(numbers, exact)
            text = f"{name}: {joined['parts']} parts, {joined['groups']} groups, cost {joined['cost']}"
            text += f" ({100 * more:+.3f} %), {100 * same:.2f} % equal numbers"
            if given:
                print(text)
            else:
                check(text, joined["proven_minimum"] and -1e-4 <= more <= most and same >= 0.99)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
