"""Where do two scans of a scroll not lie over each other with one matrix? Shifts of blocks at random places, by height and by side."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../src/eval", HERE + "/../src"]
import find_matrix as fm, same_place
scroll, a, b, text = sys.argv[1:5]; many = int(sys.argv[5])
names = same_place.volumes(scroll); ours, other = fm.Scan(scroll, names[a]), fm.Scan(scroll, names[b]); m = np.array(text.split(), float).reshape(3, 4)
v, of_a = ours.whole(600); there = fm.tell(v, 600)[1]
inside = fm.through(of_a, np.argwhere(fm.ndi.binary_erosion(there, iterations=2))[:, ::-1].astype(float))
found, unsure = fm.blocks(ours, other, m, inside, (75, 40, 9, many), 77)
p, q = np.array([f[0] for f in found]), np.array([f[1] for f in found]); miss = (q - fm.through(m, p)) * other.um; far = np.linalg.norm(miss, axis=1)
print(len(found), "blocks,", unsure, "unsure; within 40 um", round(100 * (far < 40).mean()), "%"); middle = np.median(p, 0)
z = np.linspace(p[:, 2].min(), p[:, 2].max() + 1, 25)
print("height from, to (planes of our scan) | blocks | within 40 um | median shift x y z um of the others | their side (x, y mm from the middle)")
for lo, hi in zip(z, z[1:]):
    k = (p[:, 2] >= lo) & (p[:, 2] < hi); w = k & (far >= 40)
    print(f"{lo:7.0f} {hi:7.0f} {k.sum():4d} {100 * (far[k] < 40).mean() if k.any() else 0:4.0f} %", " ".join(f"{x:6.0f}" for x in np.median(miss[w], 0)) if w.sum() > 2 else "-", "|", " ".join(f"{x:5.1f}" for x in (np.median(p[w], 0) - middle)[:2] * ours.um / 1000) if w.sum() > 2 else "")
r, t = np.hypot(*(p - middle)[:, :2].T) * ours.um / 1000, np.degrees(np.arctan2(*(p - middle)[:, 1::-1].T)) % 360
print("by radius (mm) and angle, share within 40 um")
for lo, hi in zip((0, 5, 10, 15, 20, 25), (5, 10, 15, 20, 25, 40)):
    print(f"{lo:3d} to {hi:3d} mm: ", " ".join(f"{100 * (far[k] < 40).mean():4.0f}" if (k := (r >= lo) & (r < hi) & (t >= d) & (t < d + 45)).sum() > 4 else "   -" for d in range(0, 360, 45)))
print("EACH", ";".join(f"{x:.0f},{y:.0f},{h:.0f},{u:.0f},{v:.0f},{w:.0f}" for (x, y, h), (u, v, w) in zip(p, miss)))
