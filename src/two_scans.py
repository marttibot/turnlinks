#!/usr/bin/env python3
"""Where a place of one reconstruction of a scan lies in another one, and surfaces, patches and fibres carried over.  Part of TurnLinks, MIT licence.

    python3 src/two_scans.py register OLD NEW transform.json [--every 256] [--blocks 16]      OLD, NEW: OME-Zarr volumes with voxels of the same size
    python3 src/two_scans.py carry TRANSFORM IN OUT [--back]                                  IN: a folder of tifxyz surfaces, or a fibre of VC3D (.json)
    python3 src/two_scans.py numbers TRANSFORM                                                the twelve numbers for "Register Transform" in VC3D

On 23 December 2026 scans of the Vesuvius Challenge were reconstructed anew ("vctomo"). A place of the old volume does not lie at the same x y z in the new
one, so surfaces that were made before run beside their sheets there. `register` finds out by how much: at every height it cuts blocks out of the old volume
and looks for them in the new one (phase correlation, first in voxels of level 2, then in those of the scan itself). Papyrus is full of detail, so this does
not need a surface, or a graphics card. One matrix goes through all these pairs of places; pairs that do not fit it are left out. transform.json has the form
of the registrations in the open data (schema 1.1.0): transformation_matrix leads from the new volume ("moving") to the old one ("fixed"), x y z.

TRANSFORM can be such a file, one of the team as well, or the name of a scroll whose file lies in registrations/ (PHerc0257)."""

import argparse
import glob
import json
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
COARSE, FINE = (2, 64), (0, 128)  # the level at which blocks are compared, and how large they are, in its voxels
BAND, PARTS = 512, 5  # for the test: every fifth band of 512 planes is left out in turn


def offset(a, b):
    """By how many voxels (z y x) the second block has to be read further on to show the same as the first, and how clearly"""
    n = a.shape[0]
    w = np.hanning(n + 2)[1:-1].astype(np.float32)
    w = w[:, None, None] * w[None, :, None] * w[None, None, :]
    f, g = (np.fft.rfftn((q - np.average(q, weights=w)) * w) for q in (a.astype(np.float32), b.astype(np.float32)))
    r = f.conj() * g
    size = np.abs(r)
    k = [np.fft.fftfreq(n)[:, None, None], np.fft.fftfreq(n)[None, :, None], np.fft.rfftfreq(n)[None, None, :]]
    high = np.exp(-sum(v * v for v in k) / (2 * 0.12**2))  # the finest detail is noise
    r = np.fft.irfftn(r / np.maximum(size, 1e-3 * size.max()) * high, s=a.shape, axes=(0, 1, 2))
    at = np.unravel_index(r.argmax(), r.shape)
    out = []
    for d in range(3):
        i = [list(at), list(at)]
        i[0][d], i[1][d] = (at[d] - 1) % n, (at[d] + 1) % n
        low, mid, up = (np.log(max(v, 1e-12)) for v in (r[tuple(i[0])], r[at], r[tuple(i[1])]))  # the peak has the form of a bell
        out.append((at[d] + n // 2) % n - n // 2 + 0.5 * (low - up) / min(low - 2 * mid + up, -1e-12))
    near = np.ones(r.shape, bool)
    for d in range(3):
        i = np.abs((np.arange(n) - at[d] + n // 2) % n - n // 2) > 4
        near &= ~i.reshape([-1 if e == d else 1 for e in range(3)])
    return np.array(out), float(r[at] / max(r[~near].max(), 1e-12))


def find(a, b, lo, size, go):
    """The block of a that begins at lo (z y x), looked for in b, at first `go` further on: its shift and how clear it is, or None"""
    if min(lo) < 0 or (np.array(lo) + size > a.shape).any():
        return None
    one = a[tuple(slice(v, v + size) for v in lo)]
    if (one > 0).mean() < 0.7:
        return None
    for _ in range(4):  # it is read again where it fits
        at = np.array(lo) + go
        if (at < 0).any() or (at + size > b.shape).any():
            return None
        other = b[tuple(slice(v, v + size) for v in at)]
        if (other > 0).mean() < 0.6:
            return None
        s, clear = offset(one, other)
        step = np.round(s).astype(int)
        if not step.any():
            return (go + s, clear) if clear > 1.3 else None
        go = go + step
    return None


def fit(old, new):
    """The matrix from new to old through pairs of places (x y z), and which pairs fit it"""
    m, good = np.c_[new, np.ones(len(new))], np.ones(len(new), bool)
    middle = np.median(old - new, 0)
    for _ in range(20):
        if good.sum() < 12:
            return None, good
        rule = np.linalg.lstsq(m[good] - [*np.mean(new, 0), 0], (old - new - middle)[good], rcond=None)[0].T
        rule[:, 3] += middle - rule[:, :3] @ np.mean(new, 0)
        rule[:, :3] += np.eye(3)
        off = np.linalg.norm(m @ rule.T - old, axis=1)
        now = off < max(1.5, 4 * np.median(off[good]))
        if (now == good).all():
            break
        good = now
    return rule, good


def register(old, new, out, every, blocks):
    import vesdata

    small = vesdata.level(old, 5)
    volumes = [[vesdata.level(v, level) for v in (old, new)] for level, _ in (COARSE, FINE)]
    step = FINE[1]
    rng, pairs, last = np.random.default_rng(0), [], np.zeros(3)
    for z in range(step // 2 + step, volumes[1][0].shape[0] - step, max(1, round(every / step)) * step):
        look = small[min(z // 32, small.shape[0] - 1)].astype(float)  # where the papyrus is
        there = np.argwhere(look > 0.5 * np.percentile(look[look > 0], 60)) if (look > 0).sum() > 50 else []
        if len(there) < 20:
            continue
        there = np.unique((there * 32 + 16) // step, axis=0) * step + step // 2  # in the middle of a chunk, so that only one has to be fetched
        there = there[rng.permutation(len(there))]
        chosen = [there[0]]
        for _ in range(min(blocks, len(there)) - 1):  # as far from each other as they can be
            d = np.min([np.linalg.norm(there - q, axis=1) for q in chosen], 0)
            chosen.append(there[d.argmax()])
        here = []
        for y, x in chosen:
            centre, go = np.array([z, y, x]), last
            for (a, b), (level, size) in zip(volumes, (COARSE, FINE)):
                s = find(a, b, centre // 2**level - size // 2, size, np.round(go / 2**level).astype(int))
                if s is None:
                    break
                go = s[0] * 2**level
            else:
                here.append((*(centre - 0.5)[::-1], *(centre - 0.5 + go)[::-1]))
        if len(here) > 3:
            q = np.array(here)
            last = np.median(q[:, 3:] - q[:, :3], 0)[::-1]
            print(f"plane {z:6d}: {len(q)} of {len(chosen)} blocks, x y z there {np.median(q[:, 3:] - q[:, :3], 0).round(2)} further on (median)", flush=True)
        pairs += here
    if len(pairs) < 40:
        sys.exit(f"the two volumes do not fit each other: {len(pairs)} blocks were found again")
    pairs = np.array(pairs)
    pairs = pairs.round(3)
    first, second = pairs[:, :3], pairs[:, 3:]
    rule, good = fit(first, second)
    if rule is None or good.mean() < 0.5:
        sys.exit("no matrix goes through these places")
    band, held = (second[:, 2] // BAND).astype(int) % PARTS, []
    for k in range(PARTS):
        r, _ = fit(first[band != k], second[band != k])
        held.append(np.linalg.norm(second[(band == k) & good] @ r[:, :3].T + r[:, 3] - first[(band == k) & good], axis=1))
    off = np.linalg.norm(second[good] @ rule[:, :3].T + rule[:, 3] - first[good], axis=1)
    rms = [float(np.sqrt((v**2).mean())) for v in (off, np.concatenate(held))]
    with open(out, "w") as f:
        q = dict(schema_version="1.1.0", fixed_volume=name(old), moving_volume=name(new), transformation_matrix=rule.tolist(), fixed_landmarks=first[good].tolist(), moving_landmarks=second[good].tolist())
        q["fit"] = dict(method="affine-least-squares", model="affine", parameters=12, landmark_pairs=int(good.sum()), left_out=int((~good).sum()), in_sample_rms=rms[0], held_out_rms=rms[1])
        q["fit"]["source"] = f"phase correlation of {FINE[1]}^3 blocks (level {FINE[0]}, found at level {COARSE[0]}): up to {blocks} every {every} planes; held-out = every {PARTS}th band of {BAND} planes. TurnLinks, src/two_scans.py"
        f.write("{" + ",\n ".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in q.items()) + "}\n")
    print(f"{out}: {good.sum()} pairs of places, {(~good).sum()} left out. The matrix leaves {rms[0]:.2f} voxels (rms), {rms[1]:.2f} in bands that it has not seen")
    numbers(q)


def name(volume):
    return os.path.basename(volume.rstrip("/"))


def read(transform):
    known = os.path.join(HERE, "..", "registrations", transform + ".json")
    with open(known if os.path.exists(known) else transform) as f:
        q = json.load(f)
    if not q.get("moving_volume"):  # the team's files do not say it, but their folders do
        q["moving_volume"] = (re.search(r"(\d{14})-to-\d{14}", os.path.abspath(transform)) or ["", ""])[1]
    return q


def matrix(q, back):
    """From the old volume to the new one, or back"""
    m = np.r_[np.array(q["transformation_matrix"], float)[:3], [[0, 0, 0, 1]]]
    return (m if back else np.linalg.inv(m))[:3]


def moved(points, m):
    return np.asarray(points, float) @ m[:, :3].T + m[:, 3]


def numbers(q):
    old, new = q["fixed_volume"][:14], (q.get("moving_volume") or "the new volume")[:14]
    for back, source, target in ((False, old, new), (True, new, old)):
        print(f"\nIf VC3D's panel Transforms says \"Volumes mapped into {target}\": Register Transform, source volume {source}, and this matrix")
        for r in matrix(q, back):
            print(" ".join(f"{v:.7f}" for v in r[:3]) + f" {r[3]:.3f}")


def carry(transform, source, out, back):
    import tifffile

    q = read(transform)
    m, (of, to) = matrix(q, back), [(q[k] or "")[:14] for k in (("moving_volume", "fixed_volume") if back else ("fixed_volume", "moving_volume"))]
    if source.endswith(".json"):
        with open(source) as f:
            fibre = json.load(f)
        here, per = (fibre.get("coordinates") or {}).get("volume_uuid"), float((fibre.get("coordinates") or {}).get("scale_factor") or 1)
        if here and here[:14] != of:
            sys.exit(f"this fibre belongs to the volume {here}, {transform} leads from {of} to {to}")
        go = lambda v: (moved(np.asarray(v, float) / per, m) * per).tolist()
        fibre["line_points"] = go(fibre["line_points"]) if fibre.get("line_points") else fibre.get("line_points")
        for c in fibre.get("control_points", []):
            c["position"] = go(c["position"])
        fibre["coordinates"] = dict(fibre.get("coordinates") or {}, volume_uuid=to, scale_factor=per)
        with open(out, "w") as f:
            json.dump(fibre, f)
        return print(f"{out}: a fibre with {len(fibre.get('control_points', []))} points, now of the volume {to}")
    many, beside = 0, []
    for f in glob.glob(source.rstrip("/") + "/**/x.tif", recursive=True):
        folder = os.path.dirname(f)
        new = os.path.join(out, os.path.relpath(folder, source))
        os.makedirs(new, exist_ok=True)
        x = np.stack([tifffile.imread(f"{folder}/{c}.tif") for c in "xyz"], -1).astype(float)
        there = (x > 0).all(-1)
        x[~there] = np.nan
        y = moved(x, m)
        if min(there.shape) > 1:  # how far the surface would have lain beside its sheet: along its normal
            n = np.cross(np.gradient(x, axis=1), np.gradient(x, axis=0))
            d = np.abs(((y - x) * n).sum(-1)) / np.linalg.norm(n, axis=-1).clip(1e-9)
            beside.append(d[::3, ::3][np.isfinite(d[::3, ::3])])
        for i, c in enumerate("xyz"):
            tifffile.imwrite(f"{new}/{c}.tif", np.where(there, np.round(np.nan_to_num(y[..., i]) * 8) / 8, -1).astype(np.float32), compression="zlib", predictor=3)
        for one in os.listdir(folder):
            if one not in ("x.tif", "y.tif", "z.tif", "meta.json") and os.path.isfile(f"{folder}/{one}"):
                shutil.copy(f"{folder}/{one}", new)
        if os.path.exists(folder + "/meta.json"):
            with open(folder + "/meta.json") as g:
                meta = json.load(g)
            if "bbox" in meta and there.any():
                meta["bbox"] = [[float(f(y[there][:, i])) for i in range(3)] for f in (np.min, np.max)]
            if "coordinates" in meta:
                meta["coordinates"]["volume_uuid"] = to
            if meta.get("uuid"):
                import uuid

                meta["uuid"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"turnlinks {meta['uuid']} in {to}"))
            meta["carried_over"] = f"from the volume {of} to {to}"
            with open(new + "/meta.json", "w") as g:
                json.dump(meta, g, indent=1)
        many += 1
    print(f"{out}: {many} surfaces, now of the volume {to}")
    if beside and (um := re.search(r"([0-9.]+)um", q["fixed_volume"])):
        d = np.percentile(np.concatenate(beside), (50, 90, 99)) * float(um[1]) / 1000
        print("As they were they would lie {:.2f} mm beside their sheets there (median), {:.2f} at one place in ten, {:.2f} at one in a hundred".format(*d))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    c = sub.add_parser("register")
    c.add_argument("old"), c.add_argument("new"), c.add_argument("transform")
    c.add_argument("--every", type=int, default=256, help="voxels of the scan from one height to the next (256)")
    c.add_argument("--blocks", type=int, default=16, help="so many blocks at every height (16)")
    c = sub.add_parser("carry")
    c.add_argument("transform"), c.add_argument("source"), c.add_argument("out")
    c.add_argument("--back", action="store_true", help="from the new volume to the old one")
    sub.add_parser("numbers").add_argument("transform")
    a = ap.parse_args()
    if a.what == "register":
        register(a.old, a.new, a.transform, a.every, a.blocks)
    elif a.what == "carry":
        carry(a.transform, a.source, a.out, a.back)
    else:
        numbers(read(a.transform))


if __name__ == "__main__":
    main()
