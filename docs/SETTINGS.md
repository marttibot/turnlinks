# Settings

The programs read their settings from environment variables, for example `SKIP=0.6 python3 turnlinks.py run ...`.
`turnlinks.py` prints every setting that it finds in the environment, and keeps it in `OUT/stages.json`. Some names are short (`SC`, `GAP`, `DEPTH`), so look at that line once.

Finished stages are not repeated when a setting changes. Settings of `tl_label` and `tl_join`: run the stage again with `--stages label --redo`; it detects on its own which parts are out of date.
Settings of the first stages: use a new `OUT` folder.

A scroll can have settings of its own: `"settings": {"TILT": 25, "SHARE": 4}` in its configuration. The environment comes first. Only the settings of `tl_label` and `tl_join` are read from there, not those of the earlier stages. Only the scrolls whose sheets are counted by mass use this (next section).

A voxel is a voxel of the surface level (about 17-19 µm). A window is the box of 28 x 28 x 24 voxels in which sheetlets are made.

## How the sheets are counted: keys of the configuration

| Key | Meaning |
|---|---|
| `air_level` | CT value of the air between the sheets |
| `sheet_mass` | mass of one sheet: CT value above air, summed over the voxels across it |
| `sheet_by_place` | optional, used by none of our configurations: the mass of a sheet is then measured at every place of the roll, from sheets that touch each other, and multiplied by this number (`tl_place.py`). `sheet_mass` is only the unit in this case. Without this key one mass is used for the whole scan |
| `count_beyond` | voxels: within this distance from the umbilicus nothing is counted by mass, because crumbs in the core have mass, too |
| `spacing_unit` | what the public spacing field counts for one sheet |

With `air_level` and `sheet_mass` the evidence stage counts the sheets between two neighbours by the mass of the papyrus between them. Without them the public spacing field is used, where one exists for the scan. With all three keys the mean of the two counts is taken.
`python3 src/tl_weigh.py OUT` measures both numbers as soon as the `sheets` stage is done. Then put them into the configuration, and the same command continues with the evidence. So for a new scroll: `turnlinks.py run CONFIG OUT --stages sheets,orient`, `src/tl_weigh.py OUT`, both numbers into CONFIG, `turnlinks.py run CONFIG OUT`. A run that has its evidence already can be counted again with `tl_recount.py` ([TOOLS.md](TOOLS.md)).

How hard the count pulls is set by `TILT`, `RHO` and `RHO_LOW`. On PHerc0332 the soft default (`TILT` = 5) lost seven of 62 windings, `TILT` = 25 with `RHO` = 1, `RHO_LOW` = 0.9 and `SHARE` = 4 one or two near the rim. Scroll 1 has the same values.
How all this was chosen: [CHOICES.md](CHOICES.md).

## Winding numbers: `tl_label`, `tl_join`

| Name | Default | Meaning |
|---|---|---|
| `SHARE` | 2 | weight of the measured odds against one number for two neighbours in a window (one sheet seen twice). 1 = as measured. The number of windings depends on `SHARE` and `SKIP`, see [CHOICES.md](CHOICES.md) |
| `SKIP` | 1 | weight of the measured odds against a skipped number between two neighbours (a hidden sheet). 1 = as measured |
| `TILT` | 5 | weight of the tilt of these odds by the local sheet count: more hidden sheets where it finds more sheets than there are pieces, more split ones where it finds fewer. 0 = no tilt. A step without a count is not tilted. See [METHOD.md](METHOD.md) |
| `RHO` | 1.05 | the most that the sheet count gives for one sheet in good places. Above it, sheets are assumed to be hidden. For a new scroll that is counted with the spacing field, use 1.05 times what `python3 src/eval/touching.py OUT` prints ([why](PRIZE_SCROLLS.md#the-setting-that-was-wrong)) |
| `RHO_LOW` | 0.97 | the least that it gives for one sheet in good places. Below it, sheets are assumed to have split. If the value of a scan is known, set both to it |
| `DOWN` | 4 | largest cost of one number for two neighbours, and cost of every step further down. For comparison: a link along a sheet with full agreement and no fibre evidence costs 1 per number |
| `FOLD` | 0.5 | cost per number between two neighbours that face each other at a crease |
| `NEAR` | 2 | links are used up to this squared distance of their windows: 1 = shared face, 2 = also shared edge, 3 = also shared corner |
| `WCUT` | 0.03 | links with a smaller weight are left out |
| `WREL` | 1 | 0 = ignore the fibre evidence (`.wrel`) and use the plain links (`.rel`) |
| `VOICES` | 0 | number of other unrollings that `turnlinks.py witness` has looked up (`.wit`). It writes this into `run.json`; 0 = ignore them |
| `SAY` | 0.5 | most that one of them can add to a link along a sheet; `turnlinks.py witness OUT NAME=FOLDER --say 4` stores a different weight with the run |
| `ACROSS` | as `SAY` | the same for a step from one sheet to the next, `--across`. An unrolling follows its sheets over a long distance, but may have lost one between two others: with `--say 4 --across 0` it is used only for what it is good at ([what that gains](CHOICES.md#one-unrolling-in-place-of-the-scan)) |
| `DEN` | 1 | 0 = ignore the sheet count (`.den`) and use distances |
| `UH` | 0.03 | how firmly the hint of `tl_orient.py` holds the outward side of a sheetlet, against the links |
| `SC` | 512 | weights are rounded to 1 / `SC` |
| `CUBE` | 2 | `tl_join`: sheetlets move together inside cubes of this many windows; 1 = every sheetlet on its own. 4 needs half the memory of 2, but is less exact |
| `FREE` | 99 | `tl_join`: within this many window layers of a border between two parts, sheetlets at a conflict stay on their own |
| `SHIFT` | 0 | `tl_join`: moves the cubes by this many windows, to run it again on its own output |
| `BASE` | 9 | size of the first blocks of the solver: 2^`BASE` windows. Changes the time, not the cost |
| `LOW` | 9 | blocks are cubes of up to 2^`LOW` windows, then whole slices. Changes the time, not the cost |
| `CHECKPOINT` | - | file for the state of the solver; set by `tl_parts.py` |
| `EVERY` | 300 | seconds between two checkpoints |
| `INIT` | - | folder with `.lab` files as a first guess. Changes the time, not the cost |
| `TALK` | 0 | 1 = report every level of the solver |

The label stage solves a scroll in one piece if it fits into memory: 0.3 GB per million sheetlets, against `--mem` (default: three quarters of the free memory).
This is the exact minimum: PHerc0332 with 1.43 million sheetlets took 158 s of CPU time and 0.47 GB. `tl_join`, and with it `CUBE`, `FREE` and `SHIFT`, is only for computers with less memory.
It needs about 0.2 GB per million sheetlets, and its result costs 0.7 % more on PHerc0332 (with `CUBE=4 FREE=8`: 1.6 %). See [METHOD.md](METHOD.md).
The values of `CUBE` and `FREE` above are those of `tl_parts.py`; called directly, `tl_join` takes 4 and 8.

## Sheetlets: `tl_sheetlets`

| Name | Default | Meaning |
|---|---|---|
| `STEP`, `STEPZ` | 28, 24 | distance of the windows in the plane and along z, voxels. The later stages expect these values |
| `RT`, `RN` | 28, 30 | radius from which a window collects points, along the sheet and along its normal, voxels |
| `MINSEP` | 2.6 | two sheets closer than this are one, voxels |
| `MINSUP` | 0.06 | least share of the window that a sheet must cover |
| `MINCOH` | 0.4 | least coherence of a surface point (0 = no clear direction, 1 = one clear direction) |
| `MAXEXT` | 3.6 | places where the prediction is thicker than this are left out: several sheets have fused there, voxels |
| `SPLIT` | 0.9 | a larger height step between neighbouring parts of a sheet cuts it there, voxels; 0 = off |
| `SPLITH` | 1.3 | parts that differ by less than this in mean height are put together again, voxels |
| `SUB` | 16 | layers of blocks (3 voxels each) that are worked on at a time: fewer need less memory. `turnlinks.py` sets 8 |
| `THIN` | 1; 3 for a run of more than 1,500 planes | keep every `THIN`-th surface point in `.nd`. With 3 the file has a third of the size; the numbers do not change, and the surfaces have enough points |
| `HG` | 0 | 1 = write the height maps that the evidence stage needs. `turnlinks.py` sets 1 |

## Fibres: `tl_texture`

| Name | Default | Meaning |
|---|---|---|
| `GAP` | 15 | pairs of sheetlets are compared if they lie closer than this at the line between their windows, voxels |
| `AIR` | 65 | grey value between air and papyrus |
| `DSTEP` | 0.75 | distance of the five depths at which the CT is sampled, voxels |
| `DEPTH` | measured | depth of the middle sample along the outward normal; default: where the CT is brightest on average |
| `CNT` | 4 | strips on either side of the line that are compared |
| `LAG` | 3 | the strips may be shifted along each other by this much, voxels |

## Python programs

| Name | Default | Meaning |
|---|---|---|
| `TRACED` | by the scan | voxels: so far from the height at which a traced fibre runs a piece of sheet still belongs to it, in `turnlinks.py live` and `tl_marks.py`. 2.2 in scans with voxels of up to 5 µm, 3.0 in coarser ones ([why](CHOICES.md#how-far-from-a-fibre)) |
| `VZ_CACHE` | `cache/zarr` | headers of the public Zarr volumes and the weights of the ink readers are kept there |
| `TL_EVAL_STORE` | `cache/eval` | public reference data for the evaluation. `TL_MESH_CACHE`, `TL_PATCH_CACHE`, `TL_METADATA`, `TL_PARIS4` and `TL_0332` move single parts of it |
| `OMP_NUM_THREADS` | set by the stages | threads of the C++ programs |
