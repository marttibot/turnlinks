#!/usr/bin/env python3
"""Where a place of one reconstruction of a scan lies in another one, and surfaces, patches and fibres carried over.  Part of TurnLinks, MIT licence.

    python3 src/two_scans.py compare FIRST SECOND TABLE.json [--every 400] [--blocks 16]      FIRST, SECOND: OME-Zarr volumes with voxels of the same size
    python3 src/two_scans.py carry TABLE IN OUT [--back]                                      IN: a folder of tifxyz surfaces, or a fibre of VC3D (.json)

On 23 December 2026 ten scans of the Vesuvius Challenge were reconstructed anew ("vctomo"). A place of the old volume does not lie at the same x y z in the
new one: surfaces that were made before run beside their sheets there. `compare` finds out by how much: at every height it cuts blocks of 2.4 mm out of both
volumes, and shifts one until it fits the other (phase correlation, to a fraction of a voxel). Papyrus is full of detail, so this does not need a surface,
or a graphics card. At every height one plane is laid through the shifts of its blocks (a shift, a turn, a stretch, a tilt), and blocks that do not fit are
left out. The table keeps these planes; `carry` moves the points along with them. For these ten scrolls the tables lie in src/vctomo, and TABLE can be the
name of the scroll (PHerc0257). What came out, and how well it fits: docs/VCTOMO.md"""

import argparse
import json
import os
import re
import shutil
import sys

import numpy as np

LEVEL, SIZE = 2, 64  # the level at which blocks are compared, and how large they are, in its voxels
FAR = 1.0  # voxels of that level: a block that lies further from the plane of its height does not count


def offset(a, b):
    """By how many voxels (z y x) the second block has to be read further on to show the same as the first, and how clearly"""
    n = a.shape[0]
    w = np.hanning(n + 2)[1:-1]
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
        low, mid, up = r[tuple(i[0])], r[at], r[tuple(i[1])]
        out.append((at[d] + n // 2) % n - n // 2 + 0.5 * (low - up) / min(low - 2 * mid + up, -1e-12))
    near = np.ones(r.shape, bool)
    for d in range(3):
        i = np.abs((np.arange(n) - at[d] + n // 2) % n - n // 2) > 4
        near &= ~i.reshape([-1 if e == d else 1 for e in range(3)])
    return np.array(out), float(r[at] / max(r[~near].max(), 1e-12))


def plane(at, shift, centre):
    """The plane through the shifts (z y x) of the blocks of one height: rows for 1, dy, dx. Blocks that do not fit are left out. And which ones fit"""
    m, good = np.c_[np.ones(len(at)), at[:, 1:] - centre], np.ones(len(at), bool)
    middle = np.median(shift, 0)
    good = np.linalg.norm(shift - middle, axis=1) < 6 * FAR
    for _ in range(12):
        if good.sum() < 4:
            return None, good
        w = m[good]
        p = np.linalg.lstsq(np.r_[w, np.diag([0, 300.0, 300.0])], np.r_[shift[good], np.zeros((3, 3))], rcond=None)[0]  # few blocks: rather no tilt
        off = np.linalg.norm(shift - m @ p, axis=1)
        new = off < max(FAR, 2.5 * np.median(off[good]))
        if (new == good).all():
            break
        good = new
    return p, good


def compare(first, second, out, every, blocks):
    import vesdata

    a, b = vesdata.level(first, LEVEL), vesdata.level(second, LEVEL)
    small, per, half = vesdata.level(first, 5), 2**LEVEL, SIZE // 2
    if any(abs(m - n) > 0.05 * n for m, n in zip(a.shape, b.shape)):
        sys.exit(f"the two volumes are not of the same size: {a.shape} and {b.shape} at level {LEVEL}")
    centre, rows, rng, fit = np.array([v * per / 2 for v in a.shape[1:]]), [], np.random.default_rng(0), []
    for z in range(half, min(a.shape[0], b.shape[0]) - half, max(1, every // per)):
        look = small[min(z // 8, small.shape[0] - 1)].astype(float)  # where the papyrus is
        there = np.argwhere(look > 0.5 * np.percentile(look[look > 0], 60)) if (look > 0).sum() > 50 else []
        if len(there) < 20:
            continue
        there = there[rng.permutation(len(there))] * 8 + 4
        chosen = [there[0]]
        for _ in range(blocks - 1):  # as far from each other as they can be
            d = np.min([np.linalg.norm(there - q, axis=1) for q in chosen], 0)
            chosen.append(there[d.argmax()])
        at, shift, clear = [], [], []
        for y, x in chosen:
            y, x = (int(np.clip(v, half, min(a.shape[d], b.shape[d]) - half)) for v, d in ((y, 1), (x, 2)))
            one = a[z - half : z + half, y - half : y + half, x - half : x + half]
            if (one > 0).mean() < 0.7:
                continue
            go = np.zeros(3, int)
            for _ in range(3):  # the block is read again where it fits
                lo = np.array([z, y, x]) - half + go
                if (lo < 0).any() or (lo + SIZE > b.shape).any():
                    break
                other = b[tuple(slice(v, v + SIZE) for v in lo)]
                if (other > 0).mean() < 0.6:
                    break
                s, how = offset(one, other)
                if np.abs(np.round(s)).max() < 1:
                    break
                go = go + np.round(s).astype(int)
            else:
                continue
            if (lo < 0).any() or (lo + SIZE > b.shape).any() or (other > 0).mean() < 0.6:
                continue
            at.append((np.array([z, y, x]) + 0.5) * per - 0.5)
            shift.append(go + s)
            clear.append(how)
        if len(at) < 4:
            continue
        at, shift, clear = np.array(at), np.array(shift), np.array(clear)
        ok = clear > 1.3
        if ok.sum() < 4:
            continue
        p, good = plane(at[ok], shift[ok], centre)
        if p is None or good.sum() < max(4, 0.4 * len(at)):
            continue
        fit.append((at[ok][good], shift[ok][good] * per))
        rest = np.linalg.norm(shift[ok][good] - np.c_[np.ones(good.sum()), at[ok][good][:, 1:] - centre] @ p, axis=1) * per
        rows.append(dict(z=float(at[0, 0]), plane=(p * per).round(7).tolist(), blocks=int(good.sum()), of=len(at), rest=round(float(np.median(rest)), 2)))
        s = p[0] * per
        print(f"plane {at[0, 0]:7.0f}: x {s[2]:+6.1f}  y {s[1]:+6.1f}  z {s[0]:+6.1f} voxels in the middle; {good.sum()} of {len(at)} blocks fit it within {np.median(rest):.1f} (median)", flush=True)
    if len(rows) < 2:
        sys.exit("the two volumes do not fit each other anywhere")
    at, to = (np.concatenate(v)[:, ::-1] for v in zip(*fit))  # x y z; and one straight rule for the whole scroll
    m, good = np.c_[at, np.ones(len(at))], np.ones(len(at), bool)
    for _ in range(10):
        rule = np.linalg.lstsq(m[good], (at + to)[good], rcond=None)[0].T
        off = np.linalg.norm(m @ rule.T - at - to, axis=1)
        good = off < max(3, 4 * np.median(off[good]))
    with open(out, "w") as f:
        json.dump(dict(first=name(first), second=name(second), centre_y_x=centre.tolist(), rows=rows, matrix_x_y_z=rule.tolist(), matrix_leaves=[round(float(v), 2) for v in np.percentile(off, (50, 95))]), f, indent=1)
    s = np.array([r["plane"][0] for r in rows])
    print(f"{out}: {len(rows)} heights, {len(at)} blocks. In the middle a place moves by up to {np.abs(s[:, 1:]).max():.1f} voxels sideways and {np.abs(s[:, 0]).max():.1f} along the axis.")
    print(f"One rule for all of it: z' = {rule[2, 2]:.6f} z {rule[2, 3]:+.2f}, sideways the matrix " + "; ".join(" ".join(f"{v:.6f}" if j < 3 else f"{v:+.2f}" for j, v in enumerate(r)) for r in rule) + f". It leaves {np.median(off):.2f} voxels (median), {np.percentile(off, 95):.2f} at one block in twenty")


def name(volume):
    return os.path.basename(volume.rstrip("/"))


def moved(points, table, back=False):
    """Points x y z (any shape) of the first volume in the second one, or back again. NaN stays"""
    z, p = np.array([r["z"] for r in table["rows"]]), np.array([r["plane"] for r in table["rows"]])
    cy, cx = table["centre_y_x"]
    points = np.asarray(points, float)

    def shift(q):
        at = np.nan_to_num(q[..., 2])
        c = [[np.interp(at, z, p[:, i, d]) for i in range(3)] for d in (2, 1, 0)]
        return np.stack([k[0] + k[1] * (q[..., 1] - cy) + k[2] * (q[..., 0] - cx) for k in c], -1)

    if not back:
        return points + shift(points)
    out = points - shift(points)
    for _ in range(4):
        out = points - shift(out)
    return out


def carry(table, source, out, back):
    import glob

    import tifffile

    known = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vctomo", table + ".json")
    with open(known if os.path.exists(known) else table) as f:
        table = json.load(f)
    to = table["first" if back else "second"][:14]
    of = table["second" if back else "first"][:14]
    if source.endswith(".json"):
        with open(source) as f:
            q = json.load(f)
        here, per = (q.get("coordinates") or {}).get("volume_uuid"), float((q.get("coordinates") or {}).get("scale_factor") or 1)
        if here and here[:14] != of:
            sys.exit(f"this fibre belongs to the volume {here}, the table to {of}")
        go = lambda v: (moved(np.asarray(v, float) / per, table, back) * per).tolist()
        q["line_points"] = go(q["line_points"]) if q.get("line_points") else q.get("line_points")
        for c in q.get("control_points", []):
            c["position"] = go(c["position"])
        q["coordinates"] = dict(q.get("coordinates") or {}, volume_uuid=to, scale_factor=per)
        with open(out, "w") as f:
            json.dump(q, f)
        return print(f"{out}: a fibre with {len(q.get('control_points', []))} points, now of the volume {to}")
    many, beside = 0, []
    for f in glob.glob(source.rstrip("/") + "/**/x.tif", recursive=True):
        folder = os.path.dirname(f)
        new = os.path.join(out, os.path.relpath(folder, source))
        os.makedirs(new, exist_ok=True)
        x = np.stack([tifffile.imread(f"{folder}/{c}.tif") for c in "xyz"], -1).astype(float)
        there = (x > 0).all(-1)
        x[~there] = np.nan
        y = moved(x, table, back)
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
            meta["carried_over"] = f"from the volume {of} to {to} with {name(sys.argv[2]) if len(sys.argv) > 2 else 'a table'}"
            with open(new + "/meta.json", "w") as g:
                json.dump(meta, g, indent=1)
        many += 1
    print(f"{out}: {many} surfaces, now of the volume {to}")
    if beside and (um := re.search(r"([0-9.]+)um", table["first"])):
        d = np.percentile(np.concatenate(beside), (50, 90, 99)) * float(um[1]) / 1000
        print("As they were they would lie {:.2f} mm beside their sheets there (median), {:.2f} at one place in ten, {:.2f} at one in a hundred".format(*d))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    c = sub.add_parser("compare")
    c.add_argument("first"), c.add_argument("second"), c.add_argument("table")
    c.add_argument("--every", type=int, default=400, help="voxels of the scan from one height to the next (400)")
    c.add_argument("--blocks", type=int, default=16, help="so many blocks at every height (16)")
    c = sub.add_parser("carry")
    c.add_argument("table"), c.add_argument("source"), c.add_argument("out")
    c.add_argument("--back", action="store_true", help="from the second volume to the first")
    a = ap.parse_args()
    if a.what == "compare":
        compare(a.first, a.second, a.table, a.every, a.blocks)
    else:
        carry(a.table, a.source, a.out, a.back)


if __name__ == "__main__":
    main()
