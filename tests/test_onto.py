#!/usr/bin/env python3
"""tl_onto.py on an artificial scroll. The closed windings of the run have the right numbers and run up to 2.5 voxels beside their sheets.
Another unrolling runs exactly in the sheets, but counts inward, begins elsewhere, and in one sector its outer half lies one sheet further
out. On its surfaces the closed windings must run in the sheets and keep their numbers, in that sector, too."""

import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_join as T  # noqa: E402
from test_witness import SPACING, unrolling  # noqa: E402

sys.path.insert(0, T.SRC)
import tifxyz  # noqa: E402

UNIT = 19.2 / 2.4  # voxels of the scan in one of the run


def closed(folder, number, winding):
    """A closed winding of the run, its outermost end first, that wavers about its sheet; `number`: its true one"""
    a = np.arange(2 * np.pi, 0, -10 / (SPACING * (winding + 1)))
    z = np.arange(5, 330, 10.0)[:, None]
    r = SPACING * (winding + a / (2 * np.pi)) + 2.5 * np.sin(3 * a) * np.cos(z / 40)
    away = (np.abs(a - 2.0) < 0.35) & (np.abs(z - 200) < 45) & (winding % 3 == 0)  # here it lies a whole sheet too far in, on nothing
    r = r - 1.1 * SPACING * away
    x, y, z = np.broadcast_arrays(400 + r * np.cos(a), 400 + r * np.sin(a), z + 40)
    more = dict(source="TurnLinks surfaces, numbers test, volume x-2.400um-y.zarr", winding=int(number), support_note="0 outside")
    support = np.where(away, 1, 2).astype(np.uint8)
    support[(np.abs(a - 5.0) < 0.3) & (np.abs(z - 40 - 120) < 45) & (winding % 4 == 1)] = 0  # and here is a gap
    x, y, z = (np.where(support > 0, (v + 0.5) * UNIT - 0.5, 0) for v in (x, y, z))
    tifxyz.save(f"{folder}/windings/w{number:+04d}", x, y, z, support, {1: "field_only", 2: "detected"}, 10 * UNIT, 2.4, more)


def beside(folder, number, winding):
    """Voxels between every vertex of a winding and the sheet on which it should lie, and the angle there"""
    p = (tifxyz.load(f"{folder}/windings/w{number:+04d}")[0] + 0.5) / UNIT - 0.5
    p = p[np.isfinite(p).all(-1)]
    y, x = p[:, 1] - 400, p[:, 2] - 400
    a = np.arctan2(y, x) % (2 * np.pi)
    turns = np.hypot(x, y) / SPACING - a / (2 * np.pi)  # n all over sheet n; beyond the cut the next one goes on
    off = turns - winding
    off = np.where(a < 0.3, off - np.round(off).clip(0, 1), np.where(a > 6, off - np.round(off).clip(-1, 0), off))
    return SPACING * off, a


def check_steps(check):
    """The last steps alone, on flat sheets. Several faults in them were found by a reviewer (Astra)"""
    from unittest.mock import patch

    import tl_onto as O

    class Plane:
        begin = 0
        outward = staticmethod(lambda p, n: np.where(n[..., 2:] < 0, -n, n))
        part = staticmethod(lambda p: np.full(len(p), 0.25))
        tree = staticmethod(lambda low, high: None)

    class Same:
        ask = staticmethod(lambda z, part, number, near: (np.zeros(len(z)), np.ones(len(z)), np.full(len(z), np.nan)))

    z, y = np.mgrid[10:27:4, 10:27:4]
    flat = lambda x: np.stack((z, y, np.full(z.shape, x)), axis=-1).astype(float)

    def lay(x, target):
        class To(Plane):
            height = staticmethod(lambda tree, p, n, aim, most, threads: np.where(np.abs(target - p[:, 2]) < most, target - p[:, 2], np.nan))

        with patch.object(O, "one_height", side_effect=lambda height, share, there, before: np.nan_to_num(height)):
            return O.lay(flat(x), 7, (flat(x).reshape(-1, 3), np.zeros(z.size, int), np.ones(z.size)), To, Same, None, 1)

    for x, target in ((10, 11.25), (16, 14), (60, 54)):
        fine, on = lay(x, target)
        check(f"a winding moves onto its surface, from {x} to {target}", np.allclose(fine[..., 2], target) and on.all())
    fine, on = lay(20, 40)
    check("one that is too far away stays where it is", np.allclose(fine[..., 2], 20) and not on.any())

    # windings without a surface between two that have one: 0.8 lies beyond the next one, and -4.4 and -3.8 are too close to each other
    for what, places, want in (
        ("two between two with room for both", (-7.5, -4.4, 0.8, -1.8), (-7.5, -5.65, -3.8, -1.8)),
        ("one that has room stays", (0, 4, 9), (0, 4, 9)),
        ("one that lies on the inner one moves out", (0, 0.5, 9), (0, O.LEAST, 9)),
        ("no room for two voxels: halfway", (0, 0.5, 3), (0, 1.5, 3)),
    ):
        own = [0 < i < len(places) - 1 for i in range(len(places))]
        windings = {i: (O.finer(flat(x)).astype(np.float32), np.full((9, 9), not o)) for i, (x, o) in enumerate(zip(places, own))}
        O.squeezed(windings, Plane, 1)
        found = [float(np.mean(w[..., 2])) for w, _ in windings.values()]
        check(f"squeezed: {what}: {np.round(found, 2).tolist()}", np.allclose(found, want, atol=0.11) and all(np.ptp(w[..., 2]) < 0.01 for w, _ in windings.values()))

    # the plane through the first vertex meets the ray at 2; from there the second vertex is the nearest, at 2.4
    vertex, normal = np.array([[0, 1, 1], [0, 0, 2.4]]), np.array([[0, 1, 1], [0, 0, 1]], float)
    normal[0] /= np.sqrt(2)
    tree, other = (O.cKDTree(np.c_[vertex, np.zeros(2)]), vertex, normal, np.zeros(2)), O.Other.__new__(O.Other)
    p, n = np.array([[0, 0, 0], [100, 100, 100]], float), np.tile([0.0, 0.0, 1.0], (2, 1))
    alone, two = (other.height(tree, p[:k], n[:k], np.zeros(k), O.CLOSE, 1) for k in (1, 2))
    check("a place gets the same answer alone and beside others", np.allclose([alone[0], two[0]], 2.4) and np.isnan(two[1]))


def check_map(check):
    """The map of the differences: single pieces that err change nothing, a region that differs keeps its shape, a mark holds"""
    import tl_onto as O

    class Flat:  # a sheet whose angle is told by a coordinate of its own
        u = type("U", (), {"from_core": staticmethod(lambda p: np.c_[p[:, 1], np.zeros(len(p))])})
        part, begin, tree = staticmethod(lambda p: p[:, 2]), 0, staticmethod(lambda low, high: None)

    rng = np.random.default_rng(3)
    n = 60000
    t, z = 12 * rng.random(n), 30 * O.ROW * rng.random(n)
    truth = np.where((t > 4.3) & (z > 10 * O.ROW), 1, 0)  # further out the other one counts one more, in the upper two thirds
    said = truth + (rng.random(n) < 0.05) * rng.integers(-2, 3, n)
    place, number = np.c_[z, 40 + 17 * t, t % 1], np.floor(t).astype(int) - said
    marked = np.zeros(n, bool)
    quiet = lambda *v, **more: None
    field, low, top = O.differences(place, number, said, np.ones(n), marked, Flat, quiet)
    cell = lambda t, z: field[(z / O.ROW).astype(int) - top, ((t - low) * O.PER).astype(int)]
    far = (np.abs(t - 4.3) > 0.1) & (np.abs(z - 10 * O.ROW) > O.ROW)
    check(f"the map is right beside its border: {100 * (cell(t, z) == truth)[far].mean():.2f} %", (cell(t, z) == truth)[far].all())
    one = np.argmin(np.hypot(t - 2.5, z / O.ROW - 20))
    said[one], number[one], marked[one] = 3, number[one] + said[one] - 3, True
    field, low, top = O.differences(place, number, said, np.ones(n), marked, Flat, quiet)
    check("a mark holds against all that lies around it", cell(t[one : one + 1], z[one : one + 1])[0] == 3)
    m = O.Map(place, number, said, np.ones(n), np.zeros(n, bool), other=Flat, say=quiet)
    ask = lambda t_, z_, k, near=0: tuple(v[0] for v in m.ask(np.array([z_ * O.ROW]), np.array([t_ % 1]), np.array([k]), lambda some: np.full(len(some), near)))
    check("the surface with this number: the same one below", ask(8.5, 5, 8)[:2] == (0, 1))
    check("the next one above, where the other one counts one more", ask(8.5, 20, 8)[:2] == (1, 1))
    check("none for the winding that it has lost", ask(4.5, 20, 4)[1] == 1 and np.isnan(ask(4.4, 20, 99)[0]))

    # a mark on a piece of little weight, in a cell where all others say something else (found by Astra, too); and marks that say two things
    flat = lambda **more: dict(dict(place=np.zeros((0, 3)), number=np.zeros(0, int), said=np.zeros(0, int), sure=np.zeros(0), marked=np.zeros(0, bool)), **more)
    z, t = (v.ravel() for v in np.meshgrid((np.arange(3) + 0.5) * O.ROW, (np.arange(O.PER) + 0.5) / O.PER, indexing="ij"))
    place = lambda z, t: np.c_[z, np.full(len(z), 80.0), t]
    row, column = 1.5 * O.ROW + 5, 60.5 / O.PER
    for marks, want in (([1], 1), ([1, 2, 2], 2), ([-3], -3)):
        k = len(marks)
        q = flat(place=np.r_[place(z, t), place(np.full(k, row), np.full(k, column))], number=np.r_[np.full(len(z), 10), 10 - np.array(marks)], said=np.r_[np.zeros(len(z), int), marks], sure=np.r_[np.ones(len(z)), np.full(k, 0.01)], marked=np.r_[np.zeros(len(z), bool), np.ones(k, bool)])
        field, low, top = O.differences(q["place"], q["number"], q["said"], q["sure"], q["marked"], Flat, quiet)
        check(f"a weak piece with a mark holds against all others in its cell ({marks})", field[1, 60] == want and (np.delete(field.ravel(), O.PER + 60) == 0).all())

    # the other one has this winding twice: where the surface that is asked first has a hole, the second one is taken
    class Twice(Flat):
        begin, outward = 0, staticmethod(lambda p, n: np.where(n[..., 2:] < 0, -n, n))
        part, tree = staticmethod(lambda p: np.full(len(p), 0.25)), staticmethod(lambda low, high: None)
        height = staticmethod(lambda tree, p, n, aim, most, threads: np.where(np.round(aim - 7.25) == 1, 6, np.where(p[:, 0] > 15, np.nan, 5.5)) - p[:, 2])

    class Both:
        ask = staticmethod(lambda z, part, number, near: (np.zeros(len(z)), np.full(len(z), 0.8), np.ones(len(z))))

    z, y = np.mgrid[10:19:4, 10:19:4]
    grid = np.stack((z, y, np.full(z.shape, 5)), axis=-1).astype(float)
    fine, on = O.lay(grid, 7, (grid.reshape(-1, 3), np.zeros(9, int), np.ones(9)), Twice, Both, None, 1)
    check("where the first of two surfaces has a hole, it lies on the second", on.all() and np.allclose(fine[0, :, 2], 5.5) and np.allclose(fine[-1, :, 2], 6))


def check_renumbered(check, was, now, torn=False):
    """The surfaces of the other unrolling as they are, only with other numbers: read as anybody reads them, they count right everywhere now"""
    import tl_witness

    def right(folder, some=lambda name: True):
        """On what share of the vertices a reader finds the true winding, but for one constant; and where they are"""
        tl_witness.Unrolling.scan, tl_witness.Unrolling.other = 2.4, None
        u = tl_witness.Unrolling(folder, 2.4, 19.2, np.array([[0, 400, 400], [500, 400, 400]], float), 1)
        off, places = [], []
        for w, d in [q for q in u.windings if some(os.path.basename(q[1]))]:
            x, ok = u.read(d)
            x = np.where(ok[..., None], x, 0).astype(float)
            v = u.from_core(x)
            true = np.hypot(v[..., 0], v[..., 1]) / SPACING  # turns from the middle, exact in this scroll
            off.append(np.c_[(u.turns(w, x, ok) - true)[ok], true[ok]])
            places.append(x[ok])
        (off, true), places = np.concatenate(off).T, np.concatenate(places)
        asked = (true > 8) & (true < 30)  # further out the run has too few pieces of sheet to know
        return np.mean(np.abs(off - np.median(off))[asked] < 0.25), places, u.seam

    before, there, begins = right(was)
    after, here, still = right(now, lambda name: "_gap" not in name)
    place = lambda p: set(map(tuple, np.round(p * 64).astype(int).tolist()))
    kept = place(here)
    check(f"renumbered{' though torn' * torn}: {100 * before:.1f} % of the vertices count right before, {100 * after:.1f} % after", before < 0.95 and after > 0.998)
    check(f"no vertex has moved, {100 * len(kept) / len(place(there)):.1f} % are left", kept <= place(there) and len(kept) > 0.9 * len(place(there)))
    both, more, _ = right(now)
    check(f"a reader knows where the count begins anew: at {360 * begins:.2f} degrees, and {360 * still:.2f} from the pieces", abs((still - begins + 0.5) % 1 - 0.5) < 1e-5)
    for f in glob.glob(now + "/*/meta.json"):  # as in the first files of this kind, which did not say it
        with open(f) as g:
            about = json.load(g)
        about.pop("numbering")
        with open(f, "w") as g:
            json.dump(about, g)
    guess = right(now)[2]
    check(f"without this word it takes {360 * guess:.2f}, from the pieces that are not ours", abs((guess - begins + 0.5) % 1 - 0.5) < 0.01)
    check(f"with our own in its gaps, {len(more) - len(here):,} vertices more: {100 * both:.1f} %", len(more) > len(here) and both > 0.99)


def main():
    failed = []

    def check(what, ok):
        print(f"{'ok  ' if ok else 'FAIL'}  {what}", flush=True)
        failed.extend([] if ok else [what])

    check_steps(check)
    check_map(check)
    with tempfile.TemporaryDirectory() as folder:
        truth = T.artificial_scroll(folder, seed=5, slip=None)
        chunks = T.chunks_of(folder)
        for c in chunks:  # the same shift as in unrolling()
            s = np.fromfile(f"{folder}/{c}.sl", np.float32).reshape(-1, 14)
            s[:, 2:5] += 40, 400, 400
            s.tofile(f"{folder}/{c}.sl")
        with open(folder + "/solve.cfg", "w") as f:
            f.write("chirality 1\ncut 0\ncore 0 400 400\n")
        about = dict(chunks=chunks, core=[[0, 400, 400], [500, 400, 400]], chirality=1, cut=0, ct="x-2.400um-y.zarr", surface="s-L2-x", level=1)
        with open(folder + "/run.json", "w") as f:
            json.dump(about, f)
        _, own = T.label(folder)
        more = int(np.median(own - truth))  # our number less the true one
        print(f"  {100 * T.equal(own, truth):.1f} % of the pieces have the right number")
        unrolling(folder + "/other", (3.6, 4.6))
        run = lambda *what: subprocess.run([sys.executable, *what], capture_output=True, text=True)
        said = run(T.SRC + "/tl_onto.py", folder, "other")
        check("an unrolling that has not been looked up is refused", said.returncode != 0 and "--look" in said.stderr)
        said = run(T.SRC + "/tl_witness.py", folder, f"other={folder}/other", "--look")
        assert said.returncode == 0, said.stderr
        some = range(8, 30)
        for n in some:
            closed(folder + "/surfaces", n + more, n)
        said = run(T.SRC + "/tl_onto.py", folder, "other", "--threads", "2", "--renumbered", folder + "/renumbered")
        assert said.returncode == 0, said.stderr
        print(said.stdout.strip())
        before = np.concatenate([np.abs(beside(folder + "/surfaces", n + more, n)[0]) for n in some])
        after, angle = (np.concatenate(v) for v in zip(*(beside(folder + "/surfaces_onto_other", n + more, n) for n in some)))
        after = np.abs(after)
        check(f"voxels from their sheet: {before.mean():.2f} before, {after.mean():.2f} after", before.mean() > 0.9 and after.mean() < 0.1)
        check(f"{100 * np.mean(after < 0.5):.1f} % of the vertices lie in it", np.mean(after < 0.5) > 0.95)
        sector = (angle > 3.9) & (angle < 4.3)
        check(f"also where the other one is on the next sheet: {100 * np.mean(after[sector] < 0.5):.1f} %", np.mean(after[sector] < 0.5) > 0.95)
        _, support, meta = tifxyz.load(f"{folder}/surfaces_onto_other/windings/w{some[5] + more:+04d}")
        old = tifxyz.load(f"{folder}/surfaces/windings/w{some[5] + more:+04d}")
        area = lambda d: sum((tifxyz.load(f"{folder}/{d}/windings/w{n + more:+04d}")[1] > 0).mean() for n in some) / len(some)
        check(f"gaps are closed from the other one: {100 * area('surfaces'):.1f} % of the vertices before, {100 * area('surfaces_onto_other'):.1f} % after", area("surfaces") < 0.995 and area("surfaces_onto_other") > 0.999)
        check("twice as fine, and it says whose surfaces they are", support.shape == tuple(2 * v - 1 for v in old[1].shape) and meta["scale"][0] == 2 * old[2]["scale"][0] and meta["on_the_surfaces_of"] == "other")
        check_renumbered(check, folder + "/other", folder + "/renumbered")
        # a torn winding in two folders with one number, as some lay them (w061 and w061b)
        for d in sorted(glob.glob(folder + "/other/w*")):
            os.makedirs(d + "b")
            for name in "xyz":
                v = tifffile.imread(f"{d}/{name}.tif")
                half, inner, outer = v.shape[1] // 2, v.copy(), v.copy()
                inner[:, half + 1 :], outer[:, :half] = -1, -1
                tifffile.imwrite(f"{d}/{name}.tif", inner)
                tifffile.imwrite(f"{d}b/{name}.tif", outer)
        said = run(T.SRC + "/tl_onto.py", folder, "other", "--threads", "2", "--to", folder + "/torn", "--renumbered", folder + "/renumbered_torn")
        assert said.returncode == 0, said.stderr
        torn = np.abs(np.concatenate([beside(folder + "/torn", n + more, n)[0] for n in some]))
        check_renumbered(check, folder + "/other", folder + "/renumbered_torn", torn=True)
        check(f"the same if every winding lies in two folders: {torn.mean():.2f} voxels from the sheet, {100 * area('torn'):.1f} % of the vertices", torn.mean() < 0.1 and area("torn") > 0.999)
    print("onto:", "FAILED " + ", ".join(failed) if failed else "ok")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
