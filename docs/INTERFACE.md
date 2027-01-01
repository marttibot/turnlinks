# File formats

All positions are voxels of the surface level: level 1 of the prediction, about 17-19 µm, in the order z, y, x. "Level-0 voxels" are those of the full-size scan.
A label voxel is `r` level-0 voxels wide: `x0 = r * x + (r - 1) / 2`. `r` is 2 for the 8-9 µm scans and 8 for the 2.4 µm scans (PHerc0332 and PHercParis4).

## Winding numbers

- The number increases by 1 from one sheet to the next one outward. Where zero lies is arbitrary.
- The numbering is cut along a half-plane that starts at the last point of the umbilicus and runs in the direction `cut_deg`.
  Following one sheet across the cut towards increasing angle (image coordinates, y down) changes the number by `chirality`.
  So one sheet has number k from cut to cut, then k + chirality, and so on.
- `chirality` is +1 if the sheet runs clockwise on its way outward, and -1 if it runs counter-clockwise, in a picture with y pointing down. `turnlinks.py sense` finds it from the data.

## Run folder

`run.json` holds the configuration and the list of chunks. `solve.cfg` holds the umbilicus and the cut for `tl_label`. `solve.json` holds the cost and says whether it is proven to be the minimum.
Its key `solved` is `in one piece`, or it names the parts that were joined. In the second case the minimum is proven only for groups of sheetlets (`proven_minimum_over`).
A chunk is 8 window layers (24 planes each); neighbouring chunks share one more layer. Each chunk `cNNNNN` (NNNNN = first layer) has these files, all little-endian without a header:

| File | Written by | Record |
|---|---|---|
| `.sl` | `tl_sheetlets` | 14 x float32 per sheetlet: layer, window, centre z y x, normal z y x, height along the window normal, support, points, residual, order, 0. window = 4096 * row + column |
| `.rel` | `tl_sheetlets` | 4 x int32 per link: sheetlet a, sheetlet b, shared surface points, points shared with the best rival |
| `.nd` | `tl_sheetlets` | 8 x float32 per surface point: z, y, x, normal z y x, sheetlet, coherence |
| `.hg` | `tl_sheetlets` | 280 bytes per sheetlet: its height map. Deleted after the evidence stage |
| `.ori` | `tl_orient.py` | float32 per sheetlet: cosine between its normal and the outward direction, 0 = unknown |
| `.wrel` | `tl_evidence.py` | int32 a, int32 b, float32 weight per link |
| `.mas` | `tl_evidence.py`, `tl_recount.py` | float32 per sheetlet: papyrus up to the next sheetlet of its window, in sheets, by mass (`"sheet_mass"`); only with the count by mass |
| `.den` | `tl_evidence.py`, `tl_recount.py` | float32 per sheetlet: number of sheets up to the next sheetlet of its window that the solver uses, -1 = not counted; comes last and says that the evidence of this chunk is complete |
| `.pri` | you, optional | 2 x float32 per sheetlet: wanted number (any fraction) and weight; e.g. from another method or from annotations |
| `.wit` | `tl_witness.py`, optional | 2 x int16 per sheetlet and other unrolling: the number that it has there, in our way of counting (with the steps at the cut), and how sure that is, 0 (no surface there) to 1000. `"VOICES"` in the `settings` of `run.json` is the number of unrollings, and `"witnesses"` names them |
| `.see` | `tl_witness.py --look`, optional | the same for unrollings that the solver ignores and that are only shown in `live`; `"beside"` in `run.json` names them |
| `.lab` | `tl_label`, `tl_join` | 4 x int32 per sheetlet: number, orientation of its normal (+1 = outward), confidence 0..1000, 0 |

With `"sheet_by_place"` in the configuration the evidence stage also writes `sheet_mass.npz`: the mass of a sheet in cells of 192 x 128 x 128 voxels (`value`, in units of `sheet_mass`), the number of pairs of sheets in each (`pairs`), the first corner (`low`) and the size of a cell (`cell`).

`state` (0.03 GB per million sheetlets) holds the numbers and forces of the finished solve, so that the solver can continue from there when marks are added. The empty file `state.<key>` next to it says which inputs it belongs to. `state_marks` is the same after the solve with `marks.bin`; a live session starts from it, so it is ready at once.

`turnlinks.py marks` adds these to a run folder:

| File | Content |
|---|---|
| `marks.bin` | 24 bytes per tie, int32 x 5 and float32: chunk (the number in its file name) and place of sheetlet a, chunk and place of sheetlet b, wanted number of b minus that of a (with the steps at the cut), weight. `tl_label` reads it if the variable `MARKS` names it; `tl_parts.py` sees to that |
| `marks_points.npy` | float32 [N, 8]: z, y, x of a marked point, outward normal, its number, its collection or patch (below 0: a traced fibre, as a narrow strip of points on its sheet). `tl_surfaces.py` takes them like points of a detected sheet, those of a fibre with more weight |
| `marks_from.json` | the files that the marks came from |
| `marks_all_round.bin` | only with `--rings`: the same as `marks.bin`, for the windings that the numbered fibres have put right all the way round before the marks (`tl_numbered.py`). They are in `marks.bin`, too |
| `unmarked/` | `.lab` and `solve.json` of the run without marks |

`turnlinks.py live` keeps its session in `live/`, and adds `marks_points.npy` and `unmarked/` as well:

| File | Content |
|---|---|
| `marks.json` | all marks of the session as point collections of VC3D, in voxels of `voxel_size_um`; the next session starts with them. `"all_round": true` in the metadata of a collection: its count holds all the way round the core. Collections that follow each other and have the same `"part_of"` are one mark, the same count given at several heights. For the object store of VC3D every collection has a `uuid`, no point id occurs twice in the file, and `coordinates` names the scan (`volume_uuid`) and the units of the positions in one of its voxels (`scale_factor`). `tl_live.py --places`, `constraints` and the page in the browser write their files in the same way |
| `suggestions.json` | what `--suggest` has found, a list. With `places`, a question about the count: `names` of the unrollings that count `more` windings (+1, -1 ...) than the run, between the `planes`; every place has two `points` (z y x, voxels of the run) the number of windings between them that the run `has`, and in `counts` what the other unrollings have there. `heights` are such places too, one for about every 10 mm of height: the mark that takes the other count says it of all of them. Without `places`, a sheet that another unrolling (`name`) has more whole: its `place`, the shares of it that are there `now`, `there` and `after` it was taken over, and by how much the weight of the `torn` links and the numbers have `changed` |
| `numbers` | int32 per sheetlet of the whole run, always up to date while a session runs: other programs can map this file and look |
| `changed` | what the last answer has changed: two int32 for each, the place in `numbers` and the number that it had before |
| `<chunk>.id` | int32 per sheetlet of a chunk: its place in `numbers` |
| `tiles/` | the pictures of the scan that the page has shown |
| `surfaces/w-027_z01484_1/` | a sheet that was saved with S, as tifxyz: winding, plane of the run, and which one of this place. `meta.json` has the winding at the first and at the last column (`turns`), `support.tif` is 2 on a detected sheet with this number, 1 where the surface goes over a hole, 0 where there is none |

The solver behind it is `tl_label` with `LIVE=FOLDER START=RUN/state`. It reads one command per line and answers in JSON: `+ CHUNK_A A CHUNK_B B D WEIGHT` adds a relation to the mark that is being made (the fields of `marks.bin`), `go` completes it, `- K` removes mark K, `write` and `quit` end the session with or without writing the `.lab` files. So any viewer can drive it.

`src/tl_common.h` has the exact columns.

## Label set

A plain file of labelled points, for tools that do not read run folders. `src/exportpts.py RUN out.npy` writes it.
`<name>.npy` is float32 [N, 8]: z, y, x, nz, ny, nx, number, confidence. The normal points outward, away from the core. The confidence (0..1) is the share of the links at this place that agree with the number.
`<name>.json` goes with it:

| Key | Meaning |
|---|---|
| `scroll`, `surface`, `volume` | name of the scroll; paths of the surface prediction and of the scan |
| `level` | pyramid level of the positions |
| `core` | rows [z, x, y] or [z, x1, y1, x2, y2, ...]; the cut starts at the last point of a row |
| `cut_deg`, `chirality` | see above |
| `z0`, `nz` | first plane and number of planes |

## Surfaces

One tifxyz folder per winding: `x.tif`, `y.tif`, `z.tif` (float32, level-0 voxels, -1 where there is no surface) and `meta.json` with `"format": "tifxyz"`, `"type": "seg"`, `uuid`, `scale`, `bbox`.
This is the format of VC3D and of the Python reader in [villa](https://github.com/ScrollPrize/villa). Two more channels (uint8): `support.tif` says what a vertex rests on: 2 a detected sheet with this number, 3 a detected sheet with another number, 1 no detected sheet, only the field, 0 outside;
`trust.tif` how likely it is, in percent, that the winding is still on its sheet there ([SURFACES.md](SURFACES.md)). `field.npz` holds the field from which the windings are taken; `tl_surfaces.Field` reads it.

## Inputs for the spiral fit

`python3 turnlinks.py fit-inputs OUT FOLDER [--level N] [--volume-uuid ID] [--card GB] [--offline]` writes what the team's [spiral fit](https://scrollprize.org/tutorial_spiral) needs for a new scroll:

| In `FOLDER` | |
|---|---|
| `spiral-inputs.json` | the input manifest (`schema_version` 1): `volume_uuid` (the number of the scan in the open-data catalogue, or `--volume-uuid`), `voxel_size_um`, `base_shape_zyx`, `spiral_outward_sense` (CW or ACW, from the chirality of the run), `num_windings`, and the paths of the files below |
| `fit-config.json`, `fit-config-2.json` | settings of the two stages of the fit, for `FIT_SPIRAL_CONFIG_OVERRIDES`: the recipe of the team's published fit FR20, 10,000 and 15,000 steps, with `fit_volume_level` = N, `z_begin` and `z_end` of the run, `output_first_winding` = 1, the size of this scroll, and a lattice for which the card has room (`--card`, below) |
| `winding_inference/` | dense rays, see below |
| `outer_shell/` | the outermost sheet as a closed tifxyz surface, for the tag `spiral-outer-shell`. The fit reads the rays only if there is such a shell |
| `relative_windings.json` | a VC3D point collection, see below |
| `patches/w+012_0001/` ... | the places of our closed windings where a sheet was detected, as tifxyz patches of about 24 x 24 mm (up to 25.5 mm with the strip that a patch shares with the next one): all points of a patch lie on one winding (`src/tl_patches.py`) |
| `umbilicus.json` | the axis of the roll as `control_points`: the middle of the umbilicus, smoothed over about 2 mm if the core is flat |
| `lasagna/` | the manifest of the public surface normals of this scan, if there are any |
| `run_fit.sh` | the commands: fetch the normals (nx and ny, 1 to 6 GB in very many small files), fill an object store with `vc_object_ingest`, start `fit_spiral.py` for the first stage and, from its checkpoint, for the second. A fit that broke off goes on from the last 1,000 steps. The closed windings are then in `out/..._second/meshes/` |

To run the fit on Ubuntu with an NVIDIA card (the first two lines once: about 20 minutes and 10 GB; the last one goes on where it was if it breaks off):

```
export FIT=$HOME/fit
bash fit/setup.sh fitter        # the team's fitter (villa 0bddf2757) with its Python, and the program that fills the store
cd $FIT/villa/spiral-fitting && PATH=$FIT/bin:$PATH bash /WHERE/FOLDER/IS/run_fit.sh
```

- **Voxels.** The rays are in voxels of pyramid level N of the scan, because the fit reads them as they are. Everything else is in voxels of the full scan; `fit_volume_level` makes the fit convert it. Default for N: the level nearest to 9.6 µm.
- **`num_windings`** counts from the axis, as the fit does, so an empty core has windings as well; scraps at both ends do not count. So it can be a little larger or smaller than the number of closed windings.
- **The card.** The fit bends a spiral into the scroll, and how it bends is kept on a lattice over the whole roll: the finer, the more memory. `--card GB` says how much the graphics card has (default 24). `fit-inputs` takes the lattice of the team's recipe, 20 voxels, or the finest one for which there should be room. For our three whole scrolls that is 24 voxels with 24 GB, 20 with 32 GB, and 40 to 48 with 16. With 12 GB only a part of the height fits (`z_begin` and `z_end` in both files). We have run the whole PHerc. 1203 with the first: 325 million values, 18 GB of the card and at the most 20, when it writes its windings, 12 GB of main memory, 3.4 hours for both stages on an RTX 5090 with a slow and busy processor (2 steps per second on average). With 20 voxels (551 million values, 24 GB of the card) we have only tried that it starts and writes its windings. The loss: 3,031 at the first step, 326 after 200, 96 after 1,000, 83 after 10,000, 57 at the end.
- **What to expect of such a fit.** Windings about as good as those that you put in, not better ([what we saw](FIT.md#what-mended-it) in PHerc. 1203). It holds on to the patches that it gets, and where it has only rays, it loses the sheet. What it can add is what you give it: patches and fibres of your own.
- A fit from VC3D does not read the manifest. Give its service `--winding-inference FOLDER/winding_inference`, and set level, height and sense in the panel.
- **Patches.** The fit believes its patches, and nobody has looked at ours. But where it has none it loses the sheet ([what we saw](FIT.md#what-mended-it)). So `patches/` holds the places where a sheet with this number was detected on 40 % of the vertices around, and where the mean of `trust.tif` is 60 % or more: in PHerc. 1203 four fifths of all windings. How often such patches leave their sheet we have measured only for stricter ones: [SURFACES.md](SURFACES.md#patches-for-the-spiral-fit).
  `python3 src/tl_patches.py OUT/surfaces FOLDER/patches` takes the sure places alone (70 and 85 %). Without patches: delete the folder.
- Tracks and fibres are not made.
- We wrote this after the README of `spiral-fitting` of December 2026 and checked the files against it. All of them have gone through the team's fitter: rays (`winding_inference/`), patches and winding numbers in [our fits of PHerc. 332](FIT.md) ([how to do them again](../fit/README.md)), and the whole folder, as it is written here, in a [fit of the whole PHerc. 1203](FIT.md#a-whole-prize-scroll-the-plan). In a point collection with the numbers of whole windings `"winding_is_absolute": true` has to stand beside `points` as well: the ingest of the team's store (`vc_object_ingest`, `villa` of 29 December 2026) keeps the key as it finds it, and the fitter asks for it there only. If it stands only in `metadata`, where VC3D writes it, the fit takes the numbers for relative ones, without a word.

`python3 turnlinks.py constraints OUT constraints.json [--dz 5.0] [--level 0]` writes the point collection alone. Planes lie `--dz` mm apart, with 24 rays from the core outward in each. A collection holds up to 12 points that follow each other on
a ray (x, y, z in voxels of `--level`, default the full scan), with `wind_a` = winding number; the next one begins with the last point of the one before. Only sheetlets with a high confidence are used, and the numbers count within a collection.

`python3 turnlinks.py rays OUT FOLDER [--level N]` writes the dense rays alone, in the format `winding_inference_crossings`, version 1, of the team's neural winding model (`winding_inference` in the input manifest, used with
`dense_spacing_mode: winding_model`, the default). `FOLDER/manifest.json` holds shapes, types and checksums, `FOLDER/shard_0/` six arrays:

| Array | Type | Meaning |
|---|---|---|
| `ray_origin_zyx`, `ray_step_zyx` | float32, rays x 3 | position = origin + t x step, in voxels of `--level` of the scan. The ray starts from its seed at t = 192 and points outward |
| `crossing_t` | float32 | where the rays cross numbered sheets |
| `crossing_level` | int16 | how many windings further out this sheet lies than the seed; goes up with t |
| `crossing_offsets` | int64, rays + 1 | the crossings of ray i are `offsets[i] : offsets[i + 1]` |
| `seed_winding` | int16 | our winding number at the seed |

![Rays across the sheets](figures/scroll1_rays.jpg)

*Some rays of Scroll 1 on the scan (plane 5530). Every dot is a crossing, and its colour is the winding (six colours, over and over). Along a sheet the colour must stay the same.*
