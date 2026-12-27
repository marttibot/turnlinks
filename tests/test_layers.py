"""layers.py on a scan whose values are known at every place: the layers across a bent sheet must have exactly these values, over
the borders of chunks, and with a cache that is much smaller than the scan."""

import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import layers
import vesdata

SIZE, CHUNK = (96, 160, 160), 32


def value(z, y, x):
    return 5 + 0.4 * z + 0.5 * y + 0.6 * x  # linear, so that interpolation between voxels is exact


def scan(folder):
    os.makedirs(folder)
    with open(folder + "/.zarray", "w") as f:
        json.dump(dict(zarr_format=2, shape=SIZE, chunks=[CHUNK] * 3, dtype="|u1", compressor=None, fill_value=0, order="C", filters=None), f)
    voxels = np.round(value(*np.meshgrid(*map(np.arange, SIZE), indexing="ij"))).astype(np.uint8)
    for i in np.ndindex(*(n // CHUNK for n in SIZE)):
        part = voxels[tuple(slice(CHUNK * k, CHUNK * k + CHUNK) for k in i)]
        with open(f"{folder}/{'.'.join(map(str, i))}", "wb") as f:
            f.write(part.tobytes())


def main():
    with tempfile.TemporaryDirectory() as t:
        scan(t + "/ct")
        chunks = layers.Chunks(vesdata.Array(t + "/ct"), keep=40, threads=4)
        angle, z = np.meshgrid(np.linspace(0.3, 1.2, 40), np.linspace(20, 75, 25))  # a quarter of a roll
        radius = 90.0
        grid = np.stack([z, 30 + radius * np.sin(angle), 30 + radius * np.cos(angle)], -1).astype(np.float32)
        grid[10:13, 20:24] = np.nan
        normal = layers.normals_of(grid)
        depths = np.arange(-6, 7, dtype=np.float32)
        whole = np.concatenate([layers.layers(chunks, grid, normal, 4, (0, 100, c, c + 40), depths) for c in range(0, 160, 40)], 2)
        rows, cols = (np.arange(n) / 4 + 0.125 - 0.5 for n in (100, 160))
        a = np.interp(cols, np.arange(40), angle[0])
        h = np.interp(rows, np.arange(25), z[:, 0])
        sign = np.sign(np.nanmedian((normal[..., 1] * np.sin(angle) + normal[..., 2] * np.cos(angle))))
        worst = 0
        for k, d in enumerate(depths):
            r = radius + sign * d
            want = value(h[:, None], 30 + r * np.sin(a), 30 + r * np.cos(a))
            seen = whole[k] > 0
            worst = max(worst, np.abs(whole[k][seen] - want[seen]).max())
        share = (whole[6] > 0).mean()
        print(f"largest error {worst:.2f} grey values, surface on {share:.1%} of the pixels, {chunks.read} chunks read")
        assert worst < 1.6, "wrong values"  # rounding of the voxels, and the sheet between two vertices
        assert 0.95 < share < 0.99, "the hole is filled or too large"
        assert chunks.read <= np.prod([n // CHUNK for n in SIZE]), "chunks are read again and again"
    print("test_layers: ok")


if __name__ == "__main__":
    main()
