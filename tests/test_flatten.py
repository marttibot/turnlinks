"""flatten.py on a sheet whose flat shape is known: paper rolled on a cone. Its rows of constant height are arcs on the paper, so
the grid of the surfaces stage is wrong by several percent; after flattening every length must be right again, also
around a hole, and where all columns begin anew from one row on. A strip of three turns must then come out straight."""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import flatten

STEP = 80.0  # voxels per grid step, as in the surfaces stage


def cone(rows, cols, half_angle, radius):
    """Points on a cone: rows of constant height, columns equally wide on the middle row; and their true flat positions."""
    s, c = np.sin(half_angle), np.cos(half_angle)
    middle = radius / s  # distance from the tip, in grid steps
    r = middle + (np.arange(rows) - rows / 2) / c  # rows are one step of height apart
    phi = (np.arange(cols) - cols / 2) / middle  # angle on the paper
    r, phi = np.meshgrid(r, phi, indexing="ij")
    points = np.stack([r * s * np.cos(phi / s), r * s * np.sin(phi / s), r * c], -1)
    return points * STEP, np.stack([r * np.sin(phi), r * np.cos(phi)], -1)


def strip():
    """Three turns on a slim cone: an arc on flat paper, straight after straighten()."""
    half_angle = np.radians(1.5)
    grid, paper = cone(80, 480, half_angle, 25)
    turn = np.broadcast_to(np.arange(480) / 25 / (2 * np.pi), grid.shape[:2])
    half = np.ptp(paper[40, :, 1]) / 2
    flat, ends = flatten.straighten(paper.reshape(-1, 2), turn.ravel(), grid[..., 2].ravel())
    flat = flat.reshape(paper.shape)
    print(f"strip on a cone: the middle row leaves a straight line by {half:.1f} grid steps, straightened by {np.ptp(flat[40, :, 1]):.2f}; ends turned by {ends[0]:.1f} and {ends[1]:.1f} degrees")
    assert half > 10 and np.ptp(flat[40, :, 1]) < 0.3, "the strip is not straight"
    steps = np.diff(flat[40, :, 0])
    assert abs(steps - np.diff(np.arange(480)) * np.hypot(*(paper[40, 1] - paper[40, 0]))).max() < 0.02, "lengths on the middle line"
    assert np.ptp(flat[:, 100, 0]) < 0.3, "columns are not at right angles"


def jump():
    """From one row on all columns begin 37 further on, with an empty row in between, as where the numbering cut jumps. The two parts must lie side by side again"""
    wide, paper = cone(60, 300, np.radians(12), 25)
    begins = np.where(np.arange(60) < 33, 0, 37)[:, None] + np.arange(240)
    grid, paper = (np.take_along_axis(q, begins[..., None], 1) for q in (wide, paper))
    there = np.ones(grid.shape[:2], bool)
    there[32], there[10:20, 90:120] = False, False
    layers = np.stack([np.full(there.shape, 7), np.where(there, 2, 0)], -1).astype(np.float32)
    flat, tri, real, _, before, after, under, closed = flatten.lay_whole(np.where(there[..., None], grid, -1), there, there, layers, STEP, 10)
    old = flatten.lay_flat(grid, there, there, STEP, 10)[0]
    error = []
    for q in (flat, old):
        a, b = q[there.ravel()], paper.reshape(-1, 2)[there.ravel()]
        a, b = a - a.mean(0), b - b.mean(0)
        u, _, v = np.linalg.svd(a.T @ b)
        error.append(np.linalg.norm(a @ (u @ v) - b, axis=1).max())
    print(f"a jump of 37 columns: {closed} slit closed, largest position error {error[0]:.2f} grid steps (without: {error[1]:.2f}), lengths wrong by {after.round(4)}")
    assert closed == 1 and error[0] < 6 and error[1] > 20 and after[1] < 0.015, "the parts do not lie side by side"
    low = np.concatenate([flat, under[0][0]]).min(0) - 2
    out = np.full((110, 330, 5), np.nan, np.float32)
    for q, w, ok, x, more in (*under, (flat, tri, real, grid, layers)):
        flatten.raster(q - low, w, ok, np.concatenate([x.reshape(-1, 3), more.reshape(-1, 2)], 1).astype(np.float32), out)
    share = np.isfinite(out[..., 0]).sum() / (there.sum() + 203)
    print(f"pixels per vertex {share:.3f}, {(out[..., 4] == 1).sum()} of them where the slit was")
    assert 0.93 < share < 1.07 and 150 < (out[..., 4] == 1).sum() < 500 and set(np.unique(out[np.isfinite(out[..., 3]), 3])) == {7}, "the slit is not filled"


def torn():
    """Three pieces of one winding, one above the other, that have nothing beside each other, and all begin in column 0. Where they belong only
    their directions from the core say. None may be lost, or thrown aside"""
    wide, paper = cone(60, 240, np.radians(3), 40)
    grid, true, there = np.full((60, 110, 3), -1.0), np.zeros((60, 110, 2)), np.zeros((60, 110), bool)
    for rows, first, many in (slice(0, 20), 0, 100), (slice(20, 40), 130, 110), (slice(40, 60), 20, 90):
        grid[rows, :many], true[rows, :many], there[rows, :many] = wide[rows, first : first + many], paper[rows, first : first + many], True
    layers = np.stack([np.full(there.shape, 7), np.where(there, 2, 0)], -1).astype(np.float32)
    numbering = dict(cut_deg=-172.5, chirality=1, core_end=[[z, 0.0, 0.0] for z in (-1e5, 0.0, 1e5)])
    flat, tri, real, _, _, after, under, closed = flatten.lay_whole(grid, there, there, layers, STEP, 10, numbering)
    a, b = flat[there.ravel()], true.reshape(-1, 2)[there.ravel()]
    a, b = a - a.mean(0), b - b.mean(0)
    u, _, v = np.linalg.svd(a.T @ b)
    error, size = np.linalg.norm(a @ (u @ v) - b, axis=1).max(), np.ptp(flat[there.ravel()], axis=0)
    low = flat[there.ravel()].min(0) - 2
    out = np.full((int(size[1]) + 6, int(size[0]) + 6, 5), np.nan, np.float32)
    for q, w, ok, x, more in (*under, (flat, tri, real, grid, layers)):
        flatten.raster(q - low, w, ok, np.concatenate([x.reshape(-1, 3), more.reshape(-1, 2)], 1).astype(np.float32), out)
    share = np.isfinite(out[..., 0]).sum() / there.sum()
    print(f"three pieces with nothing beside each other: {closed} slits, largest position error {error:.1f} grid steps, {size[0]:.0f} x {size[1]:.0f} of paper, pixels per vertex {share:.3f}, lengths wrong by {after.round(4)}")
    assert closed == 2 and error < 8 and share > 0.93 and after[1] < 0.01, "a piece is lost, or lies far from its place"


def main():
    strip()
    jump()
    torn()
    grid, paper = cone(60, 240, np.radians(12), 25)
    there = np.ones(grid.shape[:2], bool)
    there[20:35, 90:120] = False
    flat, tri, real, _, before, after = flatten.lay_flat(grid, there, there, STEP, 10)
    print("length errors before", before.round(4), "after", after.round(4))
    assert before[1] > 0.05 and after[1] < 0.005, "lengths are not restored"
    # the whole piece, not only neighbours: compare with the true paper after the best rotation
    a, b = flat[there.ravel()], paper.reshape(-1, 2)[there.ravel()]
    a, b = a - a.mean(0), b - b.mean(0)
    u, _, v = np.linalg.svd(a.T @ b)
    error = np.linalg.norm(a @ (u @ v) - b, axis=1).max()
    print(f"largest position error {error:.3f} grid steps on a piece of 240 x 60")
    assert error < 1, "the flat shape is wrong"
    out = np.full((80, 260, 1), np.nan)
    flatten.raster(flat + 8, tri, real, np.ones((there.size, 1)), out)
    share = np.isfinite(out).sum() / there.sum()
    print(f"pixels per vertex {share:.3f}")
    assert 0.9 < share < 1.15, "holes or overlaps on the flat grid"
    print("test_flatten: ok")


if __name__ == "__main__":
    main()
