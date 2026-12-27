"""make_page.py on an artificial roll with letters on the inner side of its sheet: the page must show these letters, upright,
not mirrored, in the right order and at the right distances, also across the seam between two strips."""

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import zlib

import cv2
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "src", "make_page.py")
UM, STEP, TURNS = 16.0, 5, 4  # micrometres per voxel, voxels per grid step, turns of the sheet
CORE, PITCH, HEIGHT, WIDTH = 40.0, 14.0, 420, 224  # voxels: inner radius, distance of the turns, size of the scan
MIDDLE, FINE = WIDTH / 2, 0.02  # the axis; millimetres per pixel of the page that is written on the sheet


def length(turn):
    """Millimetres along the sheet from its inner end."""
    return 2 * np.pi * (CORE * turn + PITCH * turn**2 / 2) * UM / 1000


def page():
    """What was written: letters on a long sheet, seen from the side of the core, with the top at high z."""
    size = round(HEIGHT * UM / 1000 / FINE), round(length(TURNS) / FINE)
    out = np.zeros(size, np.uint8)
    for row, text in enumerate(("FLEGRE JRK", "PLRNG FEQ7")):
        cv2.putText(out, text, (60, 150 + 140 * row), cv2.FONT_HERSHEY_SIMPLEX, 5.2, 255, 14)
    return out


def volume(folder, voxels):
    """A zarr array with chunks of 64."""
    os.makedirs(folder)
    with open(folder + "/.zarray", "w") as f:
        json.dump(dict(zarr_format=2, shape=voxels.shape, chunks=[64] * 3, dtype="|u1", compressor=None, fill_value=0, order="C", filters=None, dimension_separator="/"), f)
    whole = np.pad(voxels, [(0, -n % 64) for n in voxels.shape])
    for i in np.ndindex(*(n // 64 for n in whole.shape)):
        os.makedirs(f"{folder}/{i[0]}/{i[1]}", exist_ok=True)
        whole[tuple(slice(64 * k, 64 * k + 64) for k in i)].tofile(f"{folder}/{i[0]}/{i[1]}/{i[2]}")


def scan(folder, written):
    """The roll as CT, and the ink on its sheet as a second volume."""
    y, x = np.mgrid[0:WIDTH, 0:WIDTH] - MIDDLE
    part, radius = np.arctan2(y, x) / (2 * np.pi) % 1, np.hypot(x, y)
    turn = np.round((radius - CORE) / PITCH - part) + part
    out = radius - CORE - PITCH * turn  # voxels outward from the middle of the sheet
    on = (turn >= 0) & (turn < TURNS) & (abs(out) < 3)
    column = np.clip((length(TURNS) - length(turn)) / FINE, 0, written.shape[1] - 1).astype(int)  # the outer end is on the left
    row = np.clip((HEIGHT - 1 - np.arange(HEIGHT)) * UM / 1000 / FINE, 0, written.shape[0] - 1).astype(int)
    ink = np.where(on & (out < 0.5), written[row][:, column], 0)
    rng = np.random.default_rng(1)
    volume(folder + "/ct/0", (np.where(on, 110, 20) + rng.integers(0, 40, (HEIGHT, 1, 1))).astype(np.uint8))
    volume(folder + "/ink/0", ink.astype(np.uint8))


def surfaces(folder):
    """The middle of the sheet as two strips of two turns, which reach a little over the cut as in a real run."""
    for low in (0, 2):
        turn = np.arange(max(low * 90 - 3, 0), min((low + 2) * 90 + 3, TURNS * 90) + 1) / 90
        z = np.arange(4, HEIGHT - 4, STEP)
        r = CORE + PITCH * turn
        name = f"{folder}/surfaces/strips/w{low:+04d}_w{low + 1:+04d}"
        os.makedirs(name)
        for c, v in dict(x=MIDDLE + r * np.cos(2 * np.pi * turn), y=MIDDLE + r * np.sin(2 * np.pi * turn), z=z[:, None]).items():
            tifffile.imwrite(f"{name}/{c}.tif", np.broadcast_to(v, (len(z), len(turn))).astype(np.float32))
        with open(name + "/meta.json", "w") as f:
            json.dump(dict(scale=[1 / STEP] * 2, voxel_size_um=UM, normal_outward_sign=1, component_winding_ids=[low, low + 1], scroll="artificial roll", area_cm2_by_support=dict(measured=1.0),
                           numbering=dict(cut_deg=0, chirality=1, core_end=[[0, MIDDLE, MIDDLE], [HEIGHT, MIDDLE, MIDDLE]])), f)  # fmt: skip
    with open(folder + "/run.json", "w") as f:
        json.dump(dict(scroll="artificial roll", ct=folder + "/ct", ink=folder + "/ink/0", page="high"), f)


def opened(file):
    """The page that rolls the scroll open: its points, laid down as the page does it (PLACE in roll_open.html). Where the sheet
    touches the table it has to lie at its own place of the long page, the right way round, and nothing may be below the table."""
    with open(file) as f:
        text = f.read()
    d = json.loads(re.search(r"const D = (\{.*?\}), PICTURES", text).group(1))
    raw = np.frombuffer(zlib.decompress(base64.b64decode(re.search(r'POINTS = "([^"]*)"', text).group(1))), np.uint8)
    at, way, sign, u, v, points = 0, d["way"], 1 if d["outer"] else -1, [], [], []
    for m in d["strips"]:
        n, axes = m["rows"] * m["cols"], []
        for _ in range(3):
            step = (raw[at : at + n] + 256 * raw[at + n : at + 2 * n].astype(np.int64)).reshape(m["rows"], m["cols"])
            axes.append(np.cumsum(step, axis=1).astype(np.uint16).astype(np.int16))
            at += 2 * n
        q = np.stack(axes, -1)
        r, c = np.nonzero(q[..., 2] != -32768)
        u.append(m["u"] + c * m["du"]), v.append(m["v"] + r * m["dv"]), points.append(q[r, c] * d["unit"])
    assert at == len(raw)
    u, v, points = np.concatenate(u), np.concatenate(v), np.concatenate(points)
    for share in (0.05, 0.4, 0.8):
        s = share * d["width"]
        touch = s if d["outer"] else d["width"] - s
        x, y, angle, lift, size = (np.interp(s, np.arange(len(way[k])) * way["step"], way[k]) for k in ("x", "y", "angle", "lift", "size"))
        along = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        q = points[:, :2] - [x, y]
        place = np.stack([touch + sign * (q @ along), way["side"] * (q @ [-along[1], along[0]]) + lift, d["down"][0] * points[:, 2] + d["down"][1]], 1)
        closed = sign * (u - touch) > 0
        near = closed & (np.abs(u - touch) < 0.12 * size)
        wrong = np.abs(place[near] - np.stack([u[near], 0 * u[near], v[near]], 1)).max()
        print(f"rolled open for {s:.0f} of {d['width']:.0f} mm: the sheet leaves the roll within {wrong:.2f} mm of its place; lowest point {place[closed, 1].min():.2f} mm")
        assert near.sum() > 20 and wrong < 0.2 and place[closed, 1].min() > -0.2
    assert len(d["strips"][0]["number"]) >= 2 and text.count("/*DATA*/") == 0


def main():
    written = page()
    with tempfile.TemporaryDirectory() as t:
        scan(t, written)
        surfaces(t)
        log = subprocess.run([sys.executable, TOOL, t], check=True, capture_output=True, text=True).stdout
        print(log.strip().splitlines()[-1])
        assert "1 of 1 pairs of strips joined" in log, "the strips are not joined"
        opened(t + "/page/open.html")
        with open(t + "/page/index.html") as f:
            data = json.loads(re.search(r"const D = (\{.*\});", f.read()).group(1))
        shown = np.zeros((data["H"] + 40, data["W"] + 40), np.float32)
        for s in data["strips"]:
            picture = cv2.imread(f"{t}/page/{s['name']}.webp", cv2.IMREAD_UNCHANGED)
            dark = np.where(picture[..., 3] > 127, 255 - picture[..., 2].astype(np.float32), 0)  # red: low on ink only
            r, c = round(s["y"]) + 20, round(s["x"]) + 20
            r0, c0 = max(r, 0), max(c, 0)
            part = dark[r0 - r :, c0 - c :][: shown.shape[0] - r0, : shown.shape[1] - c0]
            shown[r0 : r0 + part.shape[0], c0 : c0 + part.shape[1]] = np.maximum(shown[r0 : r0 + part.shape[0], c0 : c0 + part.shape[1]], part)
    want = cv2.resize(written, None, fx=FINE / data["mm"], fy=FINE / data["mm"], interpolation=cv2.INTER_AREA).astype(np.float32)

    def alike(picture):
        """Best correlation of the written page with a picture that may lie some pixels off."""
        shift = cv2.matchTemplate(cv2.copyMakeBorder(picture, 20, 20, 20, 20, cv2.BORDER_CONSTANT), want[4:-4, 4:-4], cv2.TM_CCOEFF_NORMED)
        return float(shift.max())

    right, mirrored, turned = alike(shown), alike(shown[:, ::-1].copy()), alike(shown[::-1, ::-1].copy())
    print(f"page of {data['W']} x {data['H']} pixels, alike {right:.2f}, mirrored {mirrored:.2f}, upside down {turned:.2f}")
    assert right > 0.8 and max(mirrored, turned) < right - 0.3, "the page does not show what was written"
    assert abs(data["W"] * data["mm"] - length(TURNS)) < 0.6, "the page has a wrong length"
    print("test_page: ok")


if __name__ == "__main__":
    main()
