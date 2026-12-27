#!/usr/bin/env python3
"""Checks the harness itself: a perfect labelling must score 0 %, planted errors must come out with the planted size.

    python3 selftest.py [LABELS] [--oracle] [--skip-real] [--json out.json]

Part 1 uses an exact, crushed, z-dependent spiral. Meshes and label points are computed separately from the formula, and
the labels follow docs/INTERFACE.md directly (label k from cut to cut, then k + chirality), not this harness's own code.
Part 2 repeats the main cases on the real PHerc0139 meshes w023-w032. There heads and tails of neighbouring traces lie
on the same sheet and a few run into each other, so a remainder of up to 0.3 % is allowed.
--oracle labels the solver's own detected points with the number of the nearest trace (corrected reference). What is
still wrong then cannot be fixed by any labelling of these points: it is the share where one detected sheet stands for
two.
"""

import argparse
import contextlib
import io
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import eval_patches as EP
import eval_segments as ES
import eval_wraps as E
import hxrule as H
import refs as RF
from reference import Corrections, Reference

PITCH, TURNS, Z0, Z1 = 10.0, 13, 300.0, 380.0


# ------------------------------------------------------------------ an exact spiral
def spiral(turn, z, chirality, centre=(700.0, 720.0)):
    """z, y, x of the sheet at `turn` turns from its start (label voxels). Outward or inward by the turning sense."""
    r = 260.0 + PITCH * (turn if chirality > 0 else TURNS - turn)
    a = 2 * np.pi * turn
    squeeze = 1 + 0.30 * np.cos(2 * a + 0.4) + 0.06 * np.cos(3 * a + z / 60.0)
    y = centre[0] + r * squeeze * np.sin(a) + 0.05 * (z - Z0)
    x = centre[1] + r * squeeze * np.cos(a) - 0.08 * (z - Z0)
    return np.stack([z + 0 * turn, y, x], -1)


class FakeLabels:
    """What eval_wraps needs of a label file."""

    def __init__(self, chirality, cut_deg, voxel_um=18.724, centre=(700.0, 720.0)):
        z = np.array([Z0, Z1])
        rows = [[float(v), float(centre[1] - 0.08 * (v - Z0)), float(centre[0] + 0.05 * (v - Z0))] for v in z]
        self.cut = C.Cut(dict(core=rows, cut_deg=cut_deg, chirality=chirality))
        self.voxel_um, self.level, self.scan_level, self.z0, self.z1, self.scroll = voxel_um, 1, 1, Z0, Z1, "synthetic"


def synthetic(chirality=-1, cut_deg=0.0, seam=0.35, overlap=0.0, first=40, short=None):
    """(labels object, wraps, points, info). Wrap numbers grow outward; every wrap is one turn, starting at `seam`; the
    wrap `short` (counted from the start) is a piece of 0.45 turns only, as w050 of PHerc0139."""
    L = FakeLabels(chirality, cut_deg)
    W, z = [], np.arange(Z0 - 20, Z1 + 21, 10.0)
    length = np.where(np.arange(TURNS - 1) == (-1 if short is None else short), 0.45, 1.0)
    begin = seam + np.r_[0, np.cumsum(length)[:-1]]
    for k in range(TURNS - 1):
        t = begin[k] + np.linspace(0, length[k] + overlap, int(200 * (length[k] + overlap)))
        g = spiral(t[None, :], z[:, None], chirality)
        number = first + (k if chirality > 0 else TURNS - 2 - k)
        W.append(C.Wrap(number, f"w{number:03d}", (g * 2).astype(np.float32), L.cut, 0.5))
    g = np.random.default_rng(0)
    n = 1_100_000
    t, zz = g.uniform(seam, seam + length.sum() + overlap, n), g.uniform(Z0 - 8, Z1 + 8, n)
    p = spiral(t, zz, chirality)
    d = 1e-4
    nrm = np.cross(spiral(t + d, zz, chirality) - p, spiral(t, zz + d, chirality) - p)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    p = p + nrm * g.normal(0, 0.3, (n, 1))
    # labels from the rule: k from cut to cut, then k + chirality. The angle is taken at the noisy position.
    a = L.cut.turn(p[:, 0], p[:, 1], p[:, 2])
    whole = np.round(t - cut_deg / 360.0 - a)  # complete turns walked since the cut
    lab = (chirality * whole).astype(np.int32)
    k = np.searchsorted(begin, t, "right") - 1
    wrap = first + k if chirality > 0 else first + TURNS - 2 - k
    return L, W, (p.astype(np.float32), nrm.astype(np.float32), lab), dict(wrap=wrap, turn=np.mod(t, 1.0), t=t, z=zz)


# ------------------------------------------------------------------ real meshes
def on_meshes(L, W, z0, z1):
    r = Reference(L, W, z0 - 6, z1 + 6, None).band(z0 - 6, z1 + 6, 2.5)
    s, g = r.s, np.random.default_rng(0)
    p = (s["pos"] + s["nrm"] * g.normal(0, 0.3, (len(s["pos"]), 1))).astype(np.float32)
    lab = s["expected"] + L.cut.chirality * L.cut.crossings(s["pos"].astype(float), p.astype(float))
    return (p, s["nrm"], lab.astype(np.int32)), dict(wrap=s["wrap"], turn=np.mod(s["phi"], 1.0), z=p[:, 0])


# ------------------------------------------------------------------ cases
class Bench:
    def __init__(self, tol):
        self.tol, self.rows, self.fails = tol, [], []

    def case(self, name, L, W, z0, z1, data, a=0.0, b=0.0, cover=1.0, jumps=None, hx=None, hx_expect=None, note=""):
        """a, b: planted shares, as numbers or as a mask function of (wrap, turn, z) of the reference samples."""
        pos, nrm, lab = data
        take = lambda u, v: tuple(x[(pos[:, 0] >= u) & (pos[:, 0] < v)] for x in data)
        t = E.evaluate(L, W, z0, z1, 4.0, None, points=take)
        tab = t.table()
        r = t.scores(tab)["published"]
        w = tab["mm2"].astype(float)
        value = lambda f: (
            f
            if not callable(f)
            else float(w[f(tab["wrap"].astype(int), np.mod(tab["phi"], 1.0), tab["z"])].sum() / w.sum())
        )
        a, b, cover = value(a), value(b), value(cover)
        a = min(a, 1 - a)
        good = (
            abs(r["global_wrong"] - a) <= self.tol
            and abs(r["per_wrap_wrong"] - b) <= self.tol
            and abs(r["covered"] - cover) <= 0.01
        )
        if jumps is not None:
            good &= abs(r["jumps"] - jumps) <= 0.02 * max(jumps, 1)
        c = ""
        if hx:
            ref = H.build_reference(W, L.voxel_um, z0, z1)
            h1, h2 = (H.score(ref, H.in_memory(*data), z0, z1, L.cut, L.voxel_um, one_piece=w) for w in (False, True))
            c = f"{100 * h1['all']['wrong_rate']:.2f} / {100 * h2['all']['wrong_rate']:.2f}"
            if hx_expect is not None:  # their rule counts mesh nodes, not area
                k = ~ref["unclear"]
                e = (
                    hx_expect
                    if not callable(hx_expect)
                    else float(
                        hx_expect(
                            np.array([m.number for m in W])[ref["mesh"][k]],
                            np.mod(ref["level"][k], 1.0),
                            ref["p"][k, 0],
                        ).mean()
                    )
                )
                good &= abs(h2["all"]["wrong_rate"] - e) <= 0.01
                c = f"{c} (planted {100 * e:.2f})"
        print(
            f"  {name:47s} (a) {100 * a:6.2f} -> {100 * r['global_wrong']:6.2f}  (b) {100 * b:6.2f} ->"
            f" {100 * r['per_wrap_wrong']:6.2f}  covered {100 * cover:5.1f} -> {100 * r['covered']:5.1f}  jumps"
            f" {'' if jumps is None else str(jumps) + ' -> '}{r['jumps']}  (c) {c:30s} {'ok' if good else 'FAIL'}"
            f" {note}",
            flush=True,
        )
        self.rows.append(
            dict(
                case=name,
                planted_a=a,
                a=r["global_wrong"],
                planted_b=b,
                b=r["per_wrap_wrong"],
                planted_cover=cover,
                cover=r["covered"],
                planted_jumps=jumps,
                jumps=r["jumps"],
                c=c,
                ok=bool(good),
                note=note,
            )
        )
        if not good:
            self.fails.append(name)
        return r


def part1():
    B = Bench(0.002)
    print(
        "Part 1: exact crushed spiral, 12 wraps, 80 planes. Planted -> measured, per cent. (c): HerculeX's rule, pieces"
        " / one piece"
    )
    for ch in (-1, 1):
        for deg in (0.0, 137.0, -65.0):
            for lap in (0.0, 0.12):
                L, W, d, i = synthetic(ch, deg, overlap=lap)
                B.case(
                    f"perfect, chirality {ch:+d}, cut {deg:.0f} deg, overlap {lap}",
                    L,
                    W,
                    Z0,
                    Z1,
                    d,
                    jumps=0,
                    hx=deg == 0,
                )
    for ch in (-1, 1):
        L, W, d, i = synthetic(ch, 0.0, overlap=0.12, short=6)
        B.case(f"perfect, chirality {ch:+d}, one wrap of 0.45 turns", L, W, Z0, Z1, d, jumps=0, hx=True)
        B.case("the same, labels thinned out 4 times", L, W, Z0, Z1, tuple(x[::4] for x in d), jumps=0, hx=True)
    L, W, (p, n, lab), i = synthetic(-1, 0.0)
    rows = len(np.unique(np.round(Reference(L, W, Z0, Z1, None).band(Z0, Z1, 4.0).s["row"], 3)))
    arc = lambda t: (t >= 0.60) & (t < 0.85)
    B.case(
        "a quarter-turn arc shifted by one turn",
        L,
        W,
        Z0,
        Z1,
        (p, n, lab + arc(i["turn"])),
        lambda w, t, z: arc(t),
        lambda w, t, z: arc(t),
        jumps=2 * 12 * rows,
        hx=True,
        hx_expect=lambda w, t, z: arc(t),
    )
    B.case(
        "the same arc, one wrap only",
        L,
        W,
        Z0,
        Z1,
        (p, n, lab + (arc(i["turn"]) & (i["wrap"] == 45))),
        lambda w, t, z: arc(t) & (w == 45),
        lambda w, t, z: arc(t) & (w == 45),
        jumps=2 * rows,
        hx=True,
        hx_expect=lambda w, t, z: arc(t) & (w == 45),
    )
    r = B.case(
        "two neighbouring wraps swapped",
        L,
        W,
        Z0,
        Z1,
        (p, n, lab + (i["wrap"] == 45) * 1 - (i["wrap"] == 46)),
        lambda w, t, z: (w == 45) | (w == 46),
        0.0,
        jumps=0,
        hx=True,
        hx_expect=0.0,
        note="(b), (c) blind",
    )
    print(
        "     offsets of single wraps:",
        " ".join(f"w{k}:{v['offset']:+d}" for k, v in r["wraps"].items() if v["offset"]),
    )
    B.case(
        "one turn skipped from w044 outward",
        L,
        W,
        Z0,
        Z1,
        (p, n, lab + (i["wrap"] >= 44)),
        lambda w, t, z: w >= 44,
        0.0,
        jumps=0,
        hx=True,
        hx_expect=0.0,
        note="(b), (c) blind",
    )
    B.case(
        "no labels on a fifth of the turn",
        L,
        W,
        Z0,
        Z1,
        tuple(x[~((i["turn"] >= 0.3) & (i["turn"] < 0.5))] for x in (p, n, lab)),
        cover=lambda w, t, z: ~((t >= 0.3) & (t < 0.5)),
        jumps=0,
    )
    g = np.random.default_rng(1)
    B.case(
        "2 % of single points off by one", L, W, Z0, Z1, (p, n, lab + (g.random(len(lab)) < 0.02)), 0.02, 0.02, jumps=0
    )
    return B


def part2(L, W, planes=64):
    B = Bench(0.003)
    W = [w for w in W if 23 <= w.number <= 32]
    z0, z1 = L.z0, L.z0 + planes
    (p, n, lab), i = on_meshes(L, W, z0, z1)
    print(f"Part 2: real meshes {L.scroll} w023-w032, planes {z0:.0f}-{z1:.0f}")
    arc = lambda t: (t >= 0.60) & (t < 0.85)
    B.case("perfect", L, W, z0, z1, (p, n, lab), jumps=0, hx=True)
    B.case(
        "a quarter-turn arc shifted by one turn",
        L,
        W,
        z0,
        z1,
        (p, n, lab + arc(i["turn"])),
        lambda w, t, z: arc(t),
        lambda w, t, z: arc(t),
        hx=True,
    )
    B.case(
        "the same arc, one wrap only",
        L,
        W,
        z0,
        z1,
        (p, n, lab + (arc(i["turn"]) & (i["wrap"] == 28))),
        lambda w, t, z: arc(t) & (w == 28),
        lambda w, t, z: arc(t) & (w == 28),
        hx=True,
    )
    return B


# ------------------------------------------------------------------ patches, pairs of patches, stacks, segments
class Held(FakeLabels):
    """A label file held in memory."""

    def __init__(self, chirality, data):
        super().__init__(chirality, 0.0)
        o = np.argsort(data[0][:, 0], kind="stable")
        self.data, self.count = [x[o] for x in data], len(o)

    def points(self, z0=-np.inf, z1=np.inf, step=1, rows=False):
        i, j = np.searchsorted(self.data[0][:, 0], (z0, z1))
        out = [x[i:j:step] for x in self.data]
        return (*out, np.arange(i, j, step)) if rows else tuple(out)


def cut_patches(chirality, n=260, seed=3):
    """Random patches (100 x 60 voxels) of the exact spiral: name, first turn, turns covered, first plane. Every second
    one lies on the sheet of the one before it, 60-200 voxels further."""
    g, out = np.random.default_rng(seed), []
    for k in range(n):
        t = out[-1][1] + g.uniform(60, 200) / 2100 if k % 2 else g.uniform(0.5, TURNS - 1.8)
        out.append(
            (
                f"patch{k:03d}",
                t,
                100 / (2 * np.pi * (260 + PITCH * (t if chirality > 0 else TURNS - t))),
                g.uniform(Z0, Z1 - 60),
            )
        )
    return out


def patch_grid(t, width, z, chirality, slide=0.0):
    """Mesh of a patch in level-0 voxels. slide: turns by which it drifts off its sheet from one side to the other."""
    u, v = np.linspace(0, 1, 26), np.arange(0, 61, 4.0)
    a = spiral(t + width * u[None, :], z + v[:, None], chirality)
    if slide:
        b = spiral(t + width * u[None, :] + 1, z + v[:, None], chirality)
        a = a + (b - a) * (slide * np.clip((u - 0.3) / 0.4, 0, 1))[None, :, None]
    return (a * 2).astype(np.float32)


def part3():
    ok = True

    def say(name, good, text):
        nonlocal ok
        ok &= bool(good)
        print(f"  {name:62s} {text:84s} {'ok' if good else 'FAIL'}", flush=True)

    print("Part 3: patches, pairs on one surface, stacks and named segments on the exact spiral")
    for ch in (-1, 1):  # numbers grow outward: with the turn for +1, against it for -1
        _, _, (p, n, lab), i = synthetic(ch, 0.0, seam=0.0)
        cut = cut_patches(ch)
        t0, w = np.array([c[1] for c in cut]), np.array([c[2] for c in cut])
        plans = {
            "right labels": lambda t: 0 * t,
            "a quarter-turn arc one number off": lambda t: ((np.mod(t, 1) >= 0.60) & (np.mod(t, 1) < 0.85)) * 1,
            "two sheets given one number": lambda t: -1 * (ch * t > ch * 6.0),
            "a number skipped": lambda t: 1 * (ch * t > ch * 6.0),
        }
        for name, plan in plans.items():
            L = Held(ch, (p, n, lab + plan(i["t"]).astype(np.int32)))
            T = RF.Refs(L.cut, L.voxel_um, 0.5, 4.0)
            for a, t, b, z in cut:
                T.add("atlas30k", a, patch_grid(t, b, z, ch), least_cm2=0.0)
            T.finish().lay(L).follow()
            number, share, judged, cm2 = T.main_numbers()
            fine = plan(t0[:, None] + w[:, None] * (np.arange(400) + 0.5) / 400).astype(int)
            main = np.array([np.bincount(f + 5).argmax() - 5 for f in fine])
            want, got = ((fine == main[:, None]).mean(1) * judged).sum() / judged.sum(), (
                share * judged
            ).sum() / judged.sum()
            say(
                f"chirality {ch:+d}, {name}: purity",
                abs(want - got) < 0.006 and judged.sum() > 0.97 * cm2.sum(),
                f"planted {100 * want:.1f} %, measured {100 * got:.1f} %",
            )
            pairs, same = [], []  # way along the sheet from the formula
            for a in range(0, len(cut), 2):
                q = spiral(
                    np.linspace(t0[a] + w[a] / 2, t0[a + 1] + w[a + 1] / 2, 60),
                    np.linspace(cut[a][3] + 30, cut[a + 1][3] + 30, 60),
                    ch,
                )
                pairs.append(
                    (cut[a][0], cut[a + 1][0], np.linalg.norm(np.diff(q, axis=0), axis=1).sum() * L.voxel_um / 1000)
                )
                same.append(main[a] == main[a + 1])
            with contextlib.redirect_stdout(io.StringIO()):
                r = EP.surface_pairs(T, pairs, number, judged)
                RF.stack_report(T, 1.5, 6.0)
            say(
                "  pairs on one surface with one number",
                abs(r["links_equal"] - np.mean(same)) < 0.02 and r["linked"] > 100,
                f"planted {100 * np.mean(same):.1f} %, measured {100 * r['links_equal']:.1f} % of {r['linked']}",
            )
            S = T.stack_table()  # every ray between stacked patches against the formula
            a, b = (t0[T.piece[k]] + w[T.piece[k]] * (T.gc[k] + 0.5) / (T.gc.max() + 1) for k in (S["a"], S["b"]))
            true = np.round(ch * (b - a)).astype(int)
            step = true + plan(b) - plan(a)
            q = np.isfinite(S["step"]) & np.isfinite(S["sheets"])
            one, two = (S["step"] == step)[q].mean(), (S["sheets"] == true)[q].mean()
            say(
                "  steps and sheets between stacked patches",
                one > 0.985 and two > 0.985 and q.sum() > 3000,
                f"{q.sum()} rays: step as planted on {100 * one:.1f} %, sheets counted right on {100 * two:.1f} %",
            )
            if name == "two sheets given one number":
                near = q & (true == 1)
                want, got = (step[near] == 0).mean(), (S["step"][near] == 0).mean()
                say(
                    "  neighbours with the same number",
                    abs(want - got) < 0.01 and want > 0.02,
                    f"planted {100 * want:.1f} % of {near.sum()} rays, measured {100 * got:.1f} %",
                )
        L = Held(ch, (p, n, lab))
        T = RF.Refs(L.cut, L.voxel_um, 0.5, 4.0)
        for a, t, b, z in cut[::2]:
            T.add("atlas15k", a, patch_grid(t, b, z, ch, slide=1.0), least_cm2=0.0)
        T.finish().lay(L).follow()
        _, share, judged, _ = T.main_numbers()
        _, _, s, area, _ = T.stretch_numbers()
        raw, one = (share * judged).sum() / judged.sum(), (s * area).sum() / area.sum()
        say(
            f"chirality {ch:+d}, right labels, patches that slide by one sheet",
            raw < 0.65 and one > 0.99,
            f"purity {100 * raw:.1f} %, one sheet {100 * one:.1f} %",
        )
        for name, plan, want in (
            ("right labels", lambda t: 0 * t, (2, 4)),
            ("a number skipped between two of them", lambda t: 1 * (ch * t > ch * (5.675 + ch)), (3, 5)),
        ):
            L = Held(ch, (p, n, lab + plan(i["t"]).astype(np.int32)))
            T = RF.Refs(L.cut, L.voxel_um, 0.5, 5.0)
            for k, number in enumerate((58, 60, 62)):
                t = 5.15 + ch * 2 * k + np.linspace(0, 1.05, 220)
                T.add(
                    "official",
                    f"2026 w{number:03d}",
                    (spiral(t[None, :], np.arange(Z0, Z1 + 1, 10.0)[:, None], ch) * 2).astype(np.float32),
                    tile=60,
                )
            T.finish(probes=12).lay(L)
            r = {(q["inner"], q["outer"]): q for q in ES.named_pairs(T, ES.usable_cells(T)[0])}
            a, b, c = (r[k]["usable"]["spread"] for k in ((58, 60), (58, 62), (60, 62)))
            say(
                f"chirality {ch:+d}, w058 w060 w062, {name}",
                max(a, key=a.get) == want[0] and max(b, key=b.get) == want[1] and c.get(2, 0) > 0.97,
                f"w060-w058 {a}, w062-w058 {b}, w062-w060 {c}",
            )
    return ok


def oracle(L, W, z0, z1, fix):
    pos, nrm, _ = L.points(z0 - 6, z1 + 6)
    s = Reference(L, W, z0 - 6, z1 + 6, None).band(z0 - 6, z1 + 6, 3.0, fix).s
    j, _ = C.match(pos, nrm, cKDTree(s["pos"]), s["pos"], s["nrm"], 5.0, 4.0)
    hit = j >= 0
    lab = np.full(len(pos), 10**5, np.int32)
    lab[hit] = (s["expected"] + s["fix"])[j[hit]] + L.cut.chirality * L.cut.crossings(
        s["pos"][j[hit]].astype(float), pos[hit].astype(float)
    )
    take = lambda a, b: tuple(x[(pos[:, 0] >= a) & (pos[:, 0] < b)] for x in (pos, nrm, lab))
    o = E.evaluate(L, W, z0, z1, 4.0, fix, points=take).scores()
    print(
        "Oracle: every detected point gets the number of the nearest trace. Still wrong against the corrected"
        f" reference: {100 * o['corrected']['per_wrap_wrong']:.2f} % per wrap"
        f" ({100 * o['without_slips']['per_wrap_wrong']:.2f} % without slipped stretches), covered"
        f" {100 * o['corrected']['covered']:.1f} %",
        flush=True,
    )
    k = lab < 10**5
    ref = H.build_reference(W, L.voxel_um, z0, z1)
    print(
        f"  the same labels under HerculeX's rule, planes {z0:.0f}-{z1:.0f}: what mesh slips and merged sheets alone"
        " cost there"
    )
    for name, one in (("our connected sheets", False), ("all labels as one piece", True)):
        h = H.score(ref, H.in_memory(pos[k], nrm[k], lab[k]), z0, z1, L.cut, L.voxel_um, one_piece=one)
        print(
            f"    {name:24s}"
            + "  ".join(
                f"{c}: {100 * h[c]['wrong_rate']:.2f} % wrong, {100 * h[c]['missing']:.1f} % missing"
                for c in ("all", "usable", "window")
                if c in h
            )
        )
    return o


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("labels", nargs="?", help="a PHerc0139 label file; without it only the exact spiral is tested")
    a.add_argument("--oracle", action="store_true"), a.add_argument("--skip-real", action="store_true")
    a.add_argument("--ref"), a.add_argument("--json"), a.add_argument("--only-oracle", action="store_true")
    a.add_argument("--only-patches", action="store_true", help="only part 3")
    a.add_argument("--z", type=float, nargs=2, help="planes for the oracle")
    o = a.parse_args()
    third = True if o.only_oracle else part3()
    if o.only_patches:
        return 0 if third else 1
    done = [] if o.only_oracle else [part1()]
    if o.labels and not o.skip_real:
        L = C.open_labels(o.labels)
        W = C.load_wraps(L.scroll, L.volume, L.cut, L.scan_level)
        if not o.only_oracle:
            done.append(part2(L, W))
        if o.oracle or o.only_oracle:
            oracle(
                L,
                W,
                *(o.z or (L.z0, L.z1)),
                Corrections(o.ref or os.path.join(C.HERE, "data", f"{L.scroll}_corrections.json")),
            )
    if o.only_oracle:
        return 0
    fails = [f for b in done for f in b.fails] + ([] if third else ["part 3"])
    print("all checks passed" if not fails else f"FAILED: {fails}")
    if o.json:
        json.dump([r for b in done for r in b.rows], open(o.json, "w"), indent=1)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
