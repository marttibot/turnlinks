# Example: 144 planes of PHerc1447

PHerc1447 is a flattened scroll with sharp folds. The slab lies in the middle of its height: planes 6192-6336 of the surface level, 2.5 mm.

## Run it

```
make
python3 turnlinks.py run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
```

Measured on one core of a small cloud machine (`--threads 1 --mem 2`):

| Stage | CPU time | Memory | Download | Result |
|---|---|---|---|---|
| `sheets` | 79 s | 2.0 GB | 420 MB | 188,070 sheetlets in 26,725 windows; 1,250,590 links; 59,718 more were dropped because they break the order of the sheets |
| `orient` | 1 s | 0.1 GB | - | 6.5 % of the sheetlets without a clear side |
| `evidence` | 38 s | 1.8 GB | 130 MB | 1,246,567 links kept, 170,448 added; there is no spacing field for this scan |
| `label` | 7 s | 0.1 GB | - | cost 29584.2, proven minimum; windings -43 to 63 |
| `surfaces` | 242 s | 1.6 GB | - | 101 closed windings, 168 cm²; 88 % of the area on a detected sheet |
| `eval` | 22 s | 0.8 GB | 420 MB | 202 patches: 99.1 % of their area on one number |

With the downloads the run took 9 minutes. `out/slab` needs 313 MB when all is done, and the reference patches 10 MB in `cache/`.
About half of the first stage goes into a mask of the whole scroll, which is made only once. The rest grows with the number of planes.

The cost is the same on every run. With more than one thread the order of the links in `.rel` can change, and where two solutions cost exactly the same, single numbers may then differ.

## Look at it

```
python3 src/section.py out/slab 6264 section.jpg
python3 src/section.py out/slab 6264 detail.jpg --level 1 --box 1500 1800 1500 1900 --scale 3 --numbers 60 --thick 3
```

![Detail of plane 6264: every detected sheet with its winding number](detail_z6264.jpg)

Each colour is one winding, and the numbers grow outward. At a fold the number stays the same around the corner.
(CT: Vesuvius Challenge open data, PHerc1447, 8.64 µm, CC BY-NC 4.0.)

`out/slab/surfaces/` holds the surfaces: `windings/w+012/` is one closed winding as tifxyz, `strips/` has four windings at a time as one sheet, `field.npz` is the field behind them ([SURFACES.md](../docs/SURFACES.md)). `python3 src/viewer.py out/slab/surfaces look.html` makes a page to look around in them.

## Put it right

```
python3 turnlinks.py live out/slab
```

This opens the slab in the browser. Press N for the first doubtful place, U with the mouse on a sheet to see it laid flat, and click on the sheets to count them ([how](../docs/USAGE.md#setting-it-right-with-marks)).

## Check it

`out/slab/eval_patches.json` compares the numbers with the public ATLAS patches in these planes:

| Test | Result |
|---|---|
| one patch, one number | 202 patches, 11.3 cm²; 98.0 % of the area covered; 99.1 % of that on the main number of the patch |
| two patches on one surface, same number | 180 linked pairs; 99.4 % have the same number |
| two patches 1.5 to 6 sheets above each other, different numbers | 948 pairs; 0.0 % have the same number (this would be wrong) |
| two direct neighbours, different numbers | 269 pairs; 0.0 % have the same number; the step is right on 96 % of the rays between them |

[docs/EVALUATION.md](../docs/EVALUATION.md) explains the test. The patches come from another automatic method and are not perfect either.

## Use it

```
python3 turnlinks.py constraints out/slab constraints.json --dz 0.5
python3 src/patch_turns.py out/slab turns.csv --atlas
```

The first command writes 144 rays with 7,717 points for the spiral fit (planes every 0.5 mm; for a whole scroll leave `--dz` out). The second one gives a winding to 195 ATLAS patches in this slab.

## Try other settings

```
SKIP=0.6 python3 turnlinks.py run configs/PHerc1447.json out/slab --stages label,eval --redo
```

This takes less than a minute on a free core. The old surfaces are deleted, because they no longer fit the numbers; add `surfaces` to the stages to make new ones.
[docs/SETTINGS.md](../docs/SETTINGS.md) lists all settings. Run the line again without `SKIP=0.6` to get the default numbers back.
