"""CT layers across a sheet: the input of the ink readers. Part of TurnLinks, MIT licence.

A surface is given by the position of every vertex of a grid (tifxyz). layers() samples the scan at the pixels of a part of
this grid, at several depths along the normal. Only the chunks of the scan that are needed are read; the ones that the next
part needs too are kept in memory.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import cv2
import numba
import numpy as np


class Chunks:
    """Chunks of one zarr array, at most `keep` of them in memory."""

    def __init__(self, array, keep=600, threads=24):
        self.array, self.keep = array, keep
        self.size = np.array(array.chunks)
        self.store = np.zeros((keep, *array.chunks), np.uint8)
        self.slot, self.order, self.free = {}, [], list(range(keep))
        self.pool, self.lock, self.read = ThreadPoolExecutor(threads), threading.Lock(), 0

    def fetch(self, wanted):
        """Makes sure that the wanted chunks are in memory; returns a table of their slots and its first chunk."""
        wanted = [tuple(int(v) for v in w) for w in wanted]
        need = set(wanted)
        if len(need) > self.keep:
            raise MemoryError(f"{len(need)} chunks are needed at once, {self.keep} are kept")
        new = [w for w in need if w not in self.slot]
        old = [w for w in self.order if w not in need]
        while len(self.free) < len(new):
            w = old.pop(0)
            self.order.remove(w)
            slot = self.slot.pop(w)
            if slot >= 0:
                self.free.append(slot)

        def one(w):
            voxels = None
            for _ in range(4):
                try:
                    voxels = self.array.chunk(w)
                    break
                except Exception as e:  # the network
                    error = e
            else:
                raise error
            if voxels is None:
                self.slot[w] = -1
                return
            with self.lock:
                slot = self.free.pop()
                self.read += 1
            self.store[slot] = voxels
            self.slot[w] = slot

        list(self.pool.map(one, new))
        self.order = [w for w in self.order if w not in need] + sorted(need)
        first = np.array(wanted).min(0)
        table = np.full(np.array(wanted).max(0) - first + 1, -1, np.int32)
        for w in need:
            table[tuple(np.array(w) - first)] = self.slot[w]
        return table, first


@numba.njit(parallel=True, fastmath={"nsz", "arcp", "contract", "afn", "reassoc"})
def _sample(store, table, first, size, points, normals, depths, out):
    """Trilinear values at points + depth * normal; 0 outside of the scan and where there is no surface."""
    cz, cy, cx = size
    for r in numba.prange(points.shape[0]):
        for c in range(points.shape[1]):
            if not np.isfinite(points[r, c, 0]):
                continue
            for k in range(len(depths)):
                z = points[r, c, 0] + depths[k] * normals[r, c, 0]
                y = points[r, c, 1] + depths[k] * normals[r, c, 1]
                x = points[r, c, 2] + depths[k] * normals[r, c, 2]
                a, b, d = int(np.floor(z)), int(np.floor(y)), int(np.floor(x))
                f, g, h = z - a, y - b, x - d
                v = 0.0
                for i in range(2):
                    p, u = a + i, f if i else 1 - f
                    pz = p // cz - first[0]
                    if pz < 0 or pz >= table.shape[0]:
                        continue
                    for j in range(2):
                        q, w = b + j, g if j else 1 - g
                        qy = q // cy - first[1]
                        if qy < 0 or qy >= table.shape[1]:
                            continue
                        for m in range(2):
                            s, t = d + m, h if m else 1 - h
                            sx = s // cx - first[2]
                            if sx < 0 or sx >= table.shape[2]:
                                continue
                            slot = table[pz, qy, sx]
                            if slot >= 0:
                                v += u * w * t * store[slot, p % cz, q % cy, s % cx]
                out[k, r, c] = np.uint8(min(max(v + 0.5, 0), 255))


@numba.njit(fastmath={"nsz", "arcp", "contract", "afn", "reassoc"})
def _touched(points, normals, depths, low, size, mark):
    """Marks the chunks that _sample will read."""
    for r in range(points.shape[0]):
        for c in range(points.shape[1]):
            if not np.isfinite(points[r, c, 0]):
                continue
            for d in depths:
                p = [int(np.floor(points[r, c, i] + d * normals[r, c, i])) for i in range(3)]
                for k in range(8):
                    a = (p[0] + (k & 1)) // size[0] - low[0]
                    b = (p[1] + (k >> 1 & 1)) // size[1] - low[1]
                    e = (p[2] + (k >> 2)) // size[2] - low[2]
                    if 0 <= a < mark.shape[0] and 0 <= b < mark.shape[1] and 0 <= e < mark.shape[2]:
                        mark[a, b, e] = True


def normals_of(grid):
    """Unit normals of a grid of positions (z, y, x; NaN = no surface): cross product of the step to the next column and the
    step to the next row."""
    n = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def layers(chunks, grid, normals, scale, box, depths):
    """The pixels box = (row0, row1, col0, col1) of the surface at `scale` pixels per grid step: uint8 (depths, rows, columns)."""
    r0, r1, c0, c1 = box
    y, x = (np.arange(r0, r1) + 0.5) / scale - 0.5, (np.arange(c0, c1) + 0.5) / scale - 0.5
    a, b = max(0, int(y[0]) - 2), max(0, int(x[0]) - 2)
    part = grid[a : int(y[-1]) + 4, b : int(x[-1]) + 4]
    side = normals[a : int(y[-1]) + 4, b : int(x[-1]) + 4]
    there = np.isfinite(part[..., 0]) & np.isfinite(side[..., 0])
    gx, gy = np.meshgrid((x - b).astype(np.float32), (y - a).astype(np.float32))

    def grow(v):
        v = np.where(there[..., None], v, 0).astype(np.float32)
        return cv2.remap(v, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    weight = cv2.remap(there.astype(np.float32), gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    good = weight > 0.5
    out = np.zeros((len(depths), r1 - r0, c1 - c0), np.uint8)
    if not good.any():
        return out
    points = grow(part) / np.maximum(weight, 1e-6)[..., None]
    n = grow(side)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    points[~good] = np.nan
    reach = max(abs(depths[0]), abs(depths[-1])) + 2
    low = np.maximum(np.floor((points[good].min(0) - reach) / chunks.size), 0).astype(np.int64)
    last = -(-np.array(chunks.array.shape) // chunks.size) - 1
    high = np.minimum(np.floor((points[good].max(0) + reach) / chunks.size), last).astype(np.int64)
    if (high < low).any():
        return out
    mark = np.zeros(high - low + 1, bool)
    _touched(points, n, np.linspace(depths[0], depths[-1], 1 + int(np.ceil((depths[-1] - depths[0]) / 4))).astype(np.float32), low, chunks.size, mark)
    wanted = np.argwhere(mark) + low
    if not len(wanted):
        return out
    table, first = chunks.fetch(wanted)
    _sample(chunks.store, table, first.astype(np.int64), chunks.size.astype(np.int64), points, n, np.asarray(depths, np.float32), out)
    return out
