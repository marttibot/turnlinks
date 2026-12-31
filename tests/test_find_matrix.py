"""src/eval/find_matrix.py on a made-up scroll that two made-up scans show: the second one turned by 137 degrees, upside down, in smaller voxels, with
noise of its own, and in one of two cases with the upper part of the scroll bent. The matrix has to lead every place to where it lies there, and of a bent
scroll both matrices and the plane between them have to be found."""

import os
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src", "eval"), os.path.join(HERE, "..", "src")]
import find_matrix

HIGH, WIDE, BEND = 18.0, 5.2, 2.0  # mm: height and radius of the scroll, and the height above its middle from which on it is bent
rng = np.random.default_rng(3)


def cloud(shape, soft):
    v = ndi.gaussian_filter(rng.normal(size=shape), soft, mode="wrap").astype(np.float32)
    return v / v.std()


BENDS, SPOTS, FIBRES = cloud((60, 40, 40), 3), cloud((120, 90, 90), 0.8), cloud((160, 160, 160), 0.7)


def scroll(p):
    """What stands at places x y z in mm: a rolled sheet, 0.2 mm from turn to turn, that is no perfect spiral; 0 outside"""
    x, y, z = p.T.astype(np.float32)
    seen = lambda f, mm: ndi.map_coordinates(f, [(v / mm + s / 2) % s for v, s in zip((z, y, x), f.shape)], order=1, mode="wrap")
    r = np.hypot(x * (1 + 0.1 * np.sin(z / 5)), y * 1.15) + 0.35 * seen(BENDS, 1.0)
    sheet = (r / 0.2 - np.arctan2(y, x) / 2 / np.pi) % 1 < 0.6
    v = np.where(sheet, 120 + 25 * seen(FIBRES, 0.08), 40) + 30 * seen(SPOTS, 0.25)
    return np.where((np.hypot(x, y * 1.15) < WIDE + 0.4 * np.sin(z / 3)) & (abs(z) < HIGH / 2), np.clip(v, 1, 255), 0)


def tilt(degrees):
    a = np.radians(degrees)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


class Made:
    """A scan as find_matrix.Scan reads it, in voxels of um. turn: from its axes to those of the scroll. bend: degrees by which the upper part has turned"""

    def __init__(self, um, turn, move, bend=0.0):
        self.um, self.bend, size = um, tilt(bend), [int(k * 1000 / um) for k in (HIGH + 1.5, 2 * WIDE + 1.6, 2 * WIDE + 1.6)]
        self.to_mm = np.c_[turn * um / 1000, np.array(move) - turn @ ((np.array(size)[::-1] - 1) / 2) * um / 1000]
        v = np.zeros(size, np.uint8)
        for z in range(size[0]):
            y, x = np.mgrid[: size[1], : size[2]]
            p = find_matrix.through(self.to_mm, np.stack([x.ravel(), y.ravel(), np.full(x.size, z)], 1))
            was = (p - [0, 0, BEND + 0.05]) @ self.bend + [0, 0, BEND]  # where it stood before the upper part was turned, and lifted by 0.05 mm
            w = scroll(np.where(was[:, 2:] > BEND, was, p) if bend else p)
            v[z] = np.where(w > 0, np.clip(w + rng.normal(0, 12, w.size), 1, 255), 0).reshape(x.shape)
        self.levels = [(v, 1)]
        for n in (2, 4, 8):
            v = v[tuple(slice(0, s // 2 * 2) for s in v.shape)].reshape(sum(([s // 2, 2] for s in v.shape), [])).mean((1, 3, 5)).astype(np.uint8)
            self.levels.append((v, n))

    def level(self, um):
        return self.levels[min(3, max(0, int(np.floor(np.log2(um * 1.05 / self.um)))))]

    at, whole = find_matrix.Scan.at, find_matrix.Scan.whole

    def lies(self, p):
        """Where places of the scroll, in mm, lie in this scan"""
        return find_matrix.through(find_matrix.back(self.to_mm), np.where(p[:, 2:] > BEND, (p - [0, 0, BEND]) @ self.bend.T + [0, 0, BEND + 0.05], p) if self.bend[1, 2] else p)


def main():
    find_matrix.STEPS = (300, 20, 9, 60), (150, 24, 9, 100), (75, 32, 8, 100)
    ours = Made(60.0, np.eye(3), (0, 0, 0))
    turn = find_matrix.turned(137, -1, 1) @ tilt(0.7)
    for bend in (0.0, 3.5):
        other, said = Made(52.0, turn, (0.6, -0.4, 0.5), bend), []
        way, inside = find_matrix.find(ours, other, said.append)
        places = inside[:: max(1, len(inside) // 400)]
        far = np.linalg.norm(find_matrix.lead(way, places) - other.lies(find_matrix.through(ours.to_mm, places)), axis=1) * other.um
        plane = (BEND - ours.to_mm[2, 3]) / ours.to_mm[2, 2]
        print(f"bent by {bend} degrees: {len(way) // 2 + 1} matrix, {np.median(far):.1f} um from the truth, nine in ten within {np.percentile(far, 90):.1f}" + (f"; the plane {way[1]:.0f}, in truth {plane:.0f}" if len(way) > 1 else ""))
        assert len(way) == (3 if bend else 1), said
        assert np.median(far) < 12 and np.percentile(far, 90) < 25, (far, said)
        assert not bend or abs(way[1] - plane) * ours.um < 700, (way[1], plane)
    print("the matrix between two scans: ok")


if __name__ == "__main__":
    main()
