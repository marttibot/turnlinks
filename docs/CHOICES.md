# How the settings were chosen

TurnLinks is not trained, but its settings were chosen by looking at results. This page says which reference was used for which setting. A reference that was used for choosing is not an independent test of the result.

| Setting | Chosen with | Used for |
|---|---|---|
| cost of a step (`Odds` in `tl_cost.h`), weight of the fibre evidence | 20,000 steps and matches on published windings of PHerc0139 | all scrolls |
| `SHARE` = 2, `SKIP` = 1 | slabs of Scroll 1 (July segments), PHerc0139 (published windings), PHerc1218 (ATLAS patches), PHerc0332 (hand-traced lines) | scans at 9 µm |
| `TILT` = 5, `RHO` = 1.05, `RHO_LOW` = 0.97 | four blocks of Scroll 1 (July segments), hand-traced lines of PHerc0332 | scrolls that are counted with the spacing field |
| `RHO` = 1.09 to 1.27, 1.05 times what the field counts where two pieces of sheet touch (`src/eval/touching.py`) | our own pieces in 9 mm of each of these scrolls; tried first on PHerc0125, 0211 and 1203 with the patches of sheetvote ([how it came about](#tilt-rho-and-rho_low-with-the-spacing-field)) | the 11 scrolls of the 2027 Grand Prize that are counted with the spacing field |
| `RHO` = 1.08, `RHO_LOW` = 0.93 for the count by mass | hand-traced lines of PHerc0332 | PHerc0826 |
| `SHARE` = 4, `TILT` = 25, `RHO` = 1, `RHO_LOW` = 0.9, `count_beyond` = 200 | the team's winding anchors, the hand-traced lines and the ATLAS patches of PHerc0332 | PHerc0332 and, unchanged, Scroll 1, PHerc0139, PHerc1451 and PHercMANB (scans at 2.4 µm) |
| the weight of VOLUTA as the witness of PHerc1451, `SAY` = 4 | the fibres that the team has traced in PHerc1451, [which are also its test](RESULTS.md#fibres-that-people-trace) | `PHerc1451_best` and the solved PHerc1451; and, unchanged, the witnesses of `PHerc0139_best`, `PHerc0332_best` and `PHerc0332_benchmark` |
| the field behind the surfaces: size of its cells, stiffness, tolerance for numbers that do not fit (`BEND`, `ROUNDS`, `RISE`, `REACH` in `tl_surfaces.py`) | an artificial roll with known windings; the hand-traced lines and the anchors of PHerc0332 | all scrolls |
| the estimate in `trust.tif` (`TRUST` in `tl_surfaces.py`: two weights and a constant) | the 51 hand-traced lines of PHerc0332 | all scrolls |
| the limits of the patches for the spiral fit (`tl_patches.py`: trust of 85 %, 24 mm) | the anchors of PHerc0332 | all scrolls |
| the wider limits with which `fit-inputs` cuts them (a detected sheet on 40 % of the vertices around, trust of 60 %) | one fit of PHerc. 1203, the first values that we tried ([what we saw](FIT.md#what-mended-it)) | all scrolls |
| `air_level`, `sheet_mass` | measured by `tl_weigh.py` in the scan itself: 43 and 285 on PHerc0332, 43 and 299 on Scroll 1, 42 and 336 on PHerc1451, 42 and 285 on PHercMANB, 39 and 276 on PHerc0139. There 309 is used instead of 276, [chosen on a slab](#the-mass-of-a-sheet) | scrolls that are counted by mass |

**No setting was fitted to the marks of Scroll 1, but two ideas were dropped because they did worse there.** We took the values of PHerc0332 and the measured mass of a sheet, and tried them on two blocks of Scroll 1 (planes 4208 to 5033 and 7376 to 8104) before the whole scroll. There we also looked at [a second mass and at a count by place](#the-mass-of-a-sheet); fewer of these marks were right with either, and neither is used. The stage that makes the surfaces was developed on the artificial roll and PHerc0332. The limit of 85 % for the patches was set with PHerc0332; one block of Scroll 1 (planes 5088 to 5600), which we had looked at before, says the same.
These marks were not hidden from us, though. About ten other versions of the numbers and the surfaces of Scroll 1 were scored on all marks while the program was written (from 92.6 to 94.9 % of the pairs were right). Two bugs in the surface stage were found on this scroll and fixed: windings that ended where the roll is torn, and neighbours that crossed. After one version that scored worse (93.7 %) we changed how the windings are traced and tried `RISE` again. The verified patches were looked at as well while this was being fixed. So the result is not a blind test.
Never used for choosing: the absolute and same-winding marks of Scroll 1, neural rays, and the fits of others except the July segments. The direction of the fibres was used only for [the mass of a sheet of PHerc0139](#the-mass-of-a-sheet). The ink was looked at once: an earlier version gave many neighbouring sheets at the rim of Scroll 1 the same number, and the ink showed that they carry different writing. That confirmed the change to the count by mass, which had been made the same day; no value was set with it. When the surfaces were finished, we used the ink once more, to see whether it shows sheets that are counted twice. It does not ([results](MORE_RESULTS.md#who-is-right-at-the-rim)).

The count by mass is not more accurate on Scroll 1 than the count with the public spacing field: an earlier version with the field had 92.9 % of the pairs of marks right on the numbers, the count by mass has 92.6 %. Its advantage is that it needs no neural network.

## `SHARE` and `SKIP`

Where sheets are pressed together, the prediction hides some of them; where a sheet has split into layers, it shows one sheet twice.
Neither can be seen in one window, so the ratio of `SHARE` to `SKIP` decides how many windings are counted there. Over a few windings this hardly shows; over 120 windings it adds up:

| `SHARE`, `SKIP` | Scroll 1, slab of 7.4 mm, 120 published windings: right / within one winding | PHerc0139, slab, published windings: right | PHerc1218, slab: area of the patches on one number | PHerc0332: hand-traced lines |
|---|---|---|---|---|
| 1, 1 (as measured on PHerc0139) | 21 / 55 % | 89.8 % | 91.4 % | 73.3 % |
| **2, 1 (the default)** | 48 / 77 % | 93.3 % | 90.4 % | 80.9 % |
| 2, 2 | 57 / 86 % | 90.0 % | 90.1 % | 71.1 % |
| 4, 1 | 29 / 42 % | 93.3 % | 88.9 % | 83.4 % |

"Right" means with one constant for all the windings. We chose 2 and 1 with this table, so these slabs are not an independent test of the two weights. No single pair is best for every scroll.

## `TILT`, `RHO` and `RHO_LOW` with the spacing field

What the field counts for one sheet is not the same in every scan: about 1.05 on Scroll 1, 1.00 or less on PHerc0332. A tilt towards a wrong value would add or remove windings everywhere. So by default there is no tilt as long as the field counts
between `RHO_LOW` = 0.97 and `RHO` = 1.05 per expected sheet; above it sheets are hidden, below it sheets have split. We chose these numbers with four blocks of Scroll 1 and with PHerc0332:

| Windings too many or too few from the inner windings (12-49) to the rim (100-129), against the July segments | plane 1870 | 3200 | 5330 | 7440 | hand-traced lines of PHerc0332 | patches of PHerc0332 with >= 98 % on one winding |
|---|---|---|---|---|---|---|
| no tilt | -12 | -7 | -4 | +3 | 77.9 % | 84.5 % |
| `TILT` = 4, upward only | -3 | -2 | 0 | +4 | 77.9 % | 84.5 % |
| `TILT` = 5, no tilt from 0.97 to 1.05 (the default) | -2 | 0 | +2 | +4 | 77.9 % | 85.6 % |
| `TILT` = 5, value set to 1.05 | -2 | -1 | 0 | +2 | 70.6 % | 90.7 % |

On the published windings of PHerc0139 (55 mm, 37 windings) the tilt changes next to nothing: 22.0 % of the area is wrong without it and 21.9 % with it.

**The 13 prize scrolls (29 December).** Eleven of [these scrolls](PRIZE_SCROLLS.md) are counted with the spacing field, and in their scans it counts more than 1.05 for one sheet, or just about that: 1.04 to 1.21. This is measured where two of our own pieces of sheet touch, with their centres 86 to 144 µm apart, so that there is no room for a third sheet between them (`src/eval/touching.py`). With the default, TurnLinks took anything above 1.05 as a sign of hidden sheets, and added windings that are not there. So these eleven configurations now have their own `RHO`, 1.05 times what is measured in the middle 9 mm of the scroll. TurnLinks alone in these 9 mm, with 1.05 and with this value:

|  | the field counts for one sheet | `RHO` | closed windings | area of a patch on one winding, % | touching patches one winding apart, % | places 10 to 15 mm apart on one patch with the same number, % | our own pieces that touch, with the same number, % |
|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 1.184 | 1.24 | 100 → 86 | 91.9 → 93.2 | 85.2 → 93.9 | 88.1 → 91.1 | 4.1 → 8.9 |
| PHerc.&nbsp;191 | 1.038 | 1.09 | 107 → 102 | 83.4 → 83.8 | 89.8 → 91.2 | 41.6 → 43.6 | 17.2 → 20.3 |
| PHerc.&nbsp;211 | 1.077 | 1.13 | 82 → 75 | 92.2 → 92.0 | 92.4 → 94.5 | 84.3 → 83.8 | 6.5 → 10.6 |
| PHerc.&nbsp;257 | 1.123 | 1.18 | 107 → 86 | 77.5 → 81.1 | 87.4 → 92.8 | 16.8 → 18.7 | 10.0 → 18.9 |
| PHerc.&nbsp;268 | 1.166 | 1.22 | 244 → 188 | 81.5 → 83.9 | 65.1 → 87.7 | 37.2 → 40.8 | 6.0 → 13.7 |
| PHerc.&nbsp;358 | 1.087 | 1.14 | 123 → 109 | 80.9 → 83.4 | 84.3 → 89.3 | 52.2 → 58.4 | 9.5 → 15.0 |
| PHerc.&nbsp;800 | 1.206 | 1.27 | 134 → 124 | 91.4 → 92.6 | 88.3 → 91.9 | 82.4 → 83.9 | 2.7 → 6.0 |
| PHerc.&nbsp;813 | 1.119 | 1.17 | 88 → 79 | 87.2 → 87.9 | 80.7 → 89.1 | 73.2 → 55.8 | 17.2 → 25.7 |
| PHerc.&nbsp;1203 | 1.086 | 1.14 | 105 → 93 | 88.1 → 89.7 | 87.0 → 91.7 | 65.6 → 71.2 | 6.3 → 9.9 |
| PHerc.&nbsp;1218 | 1.189 | 1.25 | 80 → 73 | 90.8 → 91.6 | 85.4 → 91.5 | 80.7 → 73.3 | 3.7 → 7.0 |
| PHerc.&nbsp;1545 | 1.140 | 1.20 | 74 → 64 | 89.5 → 91.1 | 83.6 → 93.7 | 75.0 → 89.8 | 5.8 → 9.9 |
| median |  |  |  | 88.1 → 89.7 | 85.4 → 91.7 | 73.2 → 71.2 | 6.3 → 10.6 |

(The patches are `_s2` of sheetvote. They were evaluated with the predecessor of `src/eval/by_patches.py`, which looked only at the vertices of the surfaces.)

It is not all gain. Our own pieces also lie in the pressed parts, where sheetvote has hardly any patches. More of the pieces that touch now have the same number, above all in PHerc. 257, 813 and 268. And over 10 to 15 mm eight scrolls got better and three worse, PHerc. 813 and 1218 by a lot.

The patches played a part in the choice. They first showed us that TurnLinks put touching sheets too far apart, and we tried the new value on PHerc. 125, 211 and 1203 before we adopted it. We had not tried it on the other eight. PHerc. 1447 has no such field, and PHerc. 826 is counted by the mass of the papyrus, so these two stayed as they were. A run folder from before keeps its old value; use a new one.

## The mass of a sheet

How many sheets lie between two neighbours? The papyrus between them is divided by the mass of one sheet. `src/tl_weigh.py` measures it in the scan itself: at 5.7 million places in Scroll 1 two sheets touch each other, their centres 90 to 145 µm apart, so that one sheet lies between them.

**Scroll 1: 299, as measured.** Before the whole roll was numbered, we tried this mass and 322 on two blocks (planes 4208 to 5033 and 7376 to 8104). With 322 only 10 instead of 17 of 18 long lines of marks were right in the first block, so it was not used.

**PHerc0139: 309, which is 1.12 times what was measured.** With 276 a slab had too many windings. The judge was the papyrus itself, with the two tests of [`rhythm.py`](EVALUATION.md) in the same columns of the scan for all versions, and the wraps that people have traced.

*PHerc0139*, planes 2,208 to 2,496:

| mass of a sheet | closed windings | steps over the traced wraps (34 are there) | the same number along a wrap | fibres: strength of one swing (x 10,000) | columns with four windings in a row |
|---|---|---|---|---|---|
| 276 (as measured) | 133 | 38 | 84.3 % | 80 | 91 % |
| **309** (1.12 times) | 124 | 34 | 85.9 % | 95 | 88 % |
| 345 (1.25 times) | 117 | 32 | 83.4 % | 102 | 84 % |
| 378 (1.37 times) | 107 | 29 | 78.9 % | 105 | 79 % |
| *AndreasHad's unrolling* | 107 | 33 | 89.8 % | 103 | 78 % |

Of the 1,036 windings that the mass 276 gives here and 309 does not, a share of 0.25 ± 0.14 really exists, judging by the fibres. In these planes the wraps are no longer an independent test.

**One mass for a whole scan is not quite right.** In Scroll 1 sheets are heavy at the lower end and near the rim, and light at the upper end:

![What one sheet weighs, by winding and height](figures/sheet_mass.png)<br>
*The mass of one sheet, measured at sheets that touch, against the mean of the scan. White: fewer than 60 pairs. (`python3 src/tl_place.py RUN` prints the mean by height.)*

So we built a count that divides by the local mass, times a factor (`"sheet_by_place"`, `src/tl_place.py`), and tried it on two slabs of 11 mm:

| | one mass for the scan | by place, 1.0 times | **by place, 1.12 times** | by place, 1.25 times |
|---|---|---|---|---|
| closed windings, planes 4,896 to 5,472 | 135 | 139 | 126 | 114 |
| pairs of marks (973): the count is right | 86.4 % | 85.4 % | 87.8 % | 81.5 % |
| large / small verified patches: area on one winding | 76.7 / 93.5 % | 76.2 / 94.5 % | 79.3 / 94.6 % | 81.1 / 93.5 % |
| verified sheets that touch: one winding apart | 85.9 % | 85.6 % | 88.4 % | 92.2 % |
| closed windings, planes 6,912 to 7,488 | 136 | 146 | 136 | 129 |
| pairs of marks (649): the count is right | 100 % | 99.1 % | 99.7 % | 100 % |
| large / small verified patches: area on one winding | 88.3 / 97.6 % | 84.9 / 97.2 % | 86.8 / 97.6 % | 87.7 / 96.6 % |
| verified sheets that touch: one winding apart | 93.7 % | 89.9 % | 93.8 % | 94.4 % |

With a factor of 1.12 this looked better, at the rim as well, judging by the fibres. So we numbered the whole roll this way. **There it was worse**: by the numbers of the pieces of sheet, 89.9 % of the pairs of marks are right, compared with 92.6 % with one mass, and 63 of 84 long lines, compared with 66 (from the first to the last sheet). On large and small verified patches it lost 1.9 and 1.0 points, and only sheets that touch were a little better (89.9 against 89.5 %). So the published windings of Scroll 1 are made with one mass, and `sheet_by_place` stays an option that nothing here uses. Two slabs are not enough to choose a setting for a whole roll.

## The count by mass on PHerc0332

| what was changed, line after line | anchors: same number | anchors: within one winding | rays, 8 or more windings apart: right | lines | patches |
|---|---|---|---|---|---|
| `TILT` = 5, `RHO_LOW` = 0.93, `RHO` = 1.08, `SHARE` = 2, mass of a sheet 290 | 20.6 % | 46.4 % | 12.4 % | 84.8 % | 88.7 % |
| `RHO_LOW` = `RHO` = 1 | 31.6 % | 54.5 % | 20.3 % | | |
| `TILT` = 15 | 39.1 % | 63.4 % | 27.3 % | | |
| `TILT` = 50 | 47.2 % | 80.8 % | 35.2 % | | |
| `RHO_LOW` = 0.9 | 50.6 % | 89.5 % | 37.5 % | | |
| nothing counted within 200 voxels of the umbilicus | 52.4 % | 91.1 % | 40.8 % | 80.1 % | 84.5 % |
| `SHARE` = 4 | 51.8 % | 90.8 % | 39.4 % | 83.0 % | 86.6 % |
| mass of a sheet 285, as `tl_weigh.py` measures it | 61.6 % | 95.2 % | 43.7 % | 80.0 % | 82.5 % |
| **`TILT` = 25 (chosen)** | 52.5 % | 91.8 % | 41.8 % | 83.0 % | 88.7 % |

*Anchors: 24,452 points of the team with the number of their winding; one constant for the whole scroll. Rays: pairs of anchors that lie 8 or more windings apart on nearly the same ray, share with the right count. Lines: 51 hand-traced lines, points within half a winding of the median of their line.
Patches: 97 ATLAS patches with 98 % or more of their area on one winding.*

The table shows two things. The count of the windings is right only if it pulls hard. And the harder it pulls, the more often a sheet changes its number on the way round: two sheets that were detected as one cannot both keep theirs.
So we chose a value in between. It loses one or two windings near the rim, and its lines and patches are nearly as good as before. We tried 27 settings on the whole scroll; these are the ones that led there.

## `RISE`: how the field is made to rise

The field behind the surfaces must rise outward, or a winding would pass a place twice. But a real gap between two sheets is a place where it hardly rises. `RISE` has two numbers: where the field rises by less than the first (windings per voxel), it is made to rise by at least the second.

| `RISE` | PHerc0332: numbered points within a quarter / half a winding of the field | hand-traced lines: within a quarter / half a winding | crossings, in about 3,750 pairs of neighbouring windings | jumps in 1,000 points of the lines |
|---|---|---|---|---|
| 0.03, 0.06 | 90.7 / 95.4 % | 56.5 / 82.5 % | 16 | 2.7 |
| 0.03, 0.06, not on the middle grid | 91.1 / 95.7 % | 56.5 / 82.5 % | 17 | 3.1 |
| **0.01, 0.04 (chosen)** | 92.1 / 96.1 % | 56.7 / 82.6 % | 28 | 2.9 |
| 0, 0.03 | 92.4 / 96.2 % | 56.7 / 82.6 % | 31 | 4.1 |
| 0, 0.03, not on the middle grid | 92.4 / 96.2 % | 56.6 / 82.6 % | 44 | 3.4 |
| 0, 0.06 | 91.7 / 95.8 % | 56.5 / 82.4 % | 33 | 3.8 |

A gentler hold fits the sheets better and lets a few more neighbours touch. We also looked at one slab of Scroll 1, without any marks: the points fit better (90.3 → 91.5 % within a quarter of a winding), and 1.6 instead of 1.2 % of the pairs of neighbours cross somewhere.

## Marks and witnesses: what we tried

A mark ties the pieces of the same sheet within 1 mm to each other (`--radius`, `--weight`), and a witness has a weight of 0.5 (`SAY`; 4 in `PHerc0332_best`, `PHerc0139_best` and `PHerc1451_best`, see below). We tried other ways, on a slab of Scroll 1 (planes 5,184 to 6,336: every second mark given, the other half used for checking) and on PHerc0332 (the team's 172 training fibres given, its 51 lines and 22 test fibres used for checking). None of them is in the program. (Wherever the two tables below use traced fibres, it is their whole line, with the 3 mm that VC3D adds at either end; the program has left these out since 28 December.)

| Scroll 1, slab, at the marks that were not given | pairs of marks right | large patches on one winding | small ones |
|---|---|---|---|
| no marks | 75.1 % | 82.4 % | 95.9 % |
| **as in the program** | 76.0 % | 87.1 % | 96.9 % |
| only the piece under the mark, without its surroundings | 71.9 % | 88.0 % | 97.0 % |
| the errors at the marks spread as soft wishes, over 10 mm and two windings | 72.9 % | 86.5 % | 96.9 % |
| the same over 4 mm and one winding | 74.0 % | 86.5 % | 96.9 % |

| PHerc0332 | test fibres: right winding | right or one off | lines: within half a winding |
|---|---|---|---|
| no marks | 58.7 % | 91.4 % | 82.6 % |
| **as in the program** | 66.9 % | 97.3 % | 78.7 % |
| soft wishes, over 10 mm and two windings | 70.1 % | 98.0 % | 81.6 % |
| the same with 43 of the 172 fibres, over 20 mm and three windings | 68.1 % | 96.9 % | 82.1 % |

*Soft wishes: every piece of sheet gets a wish to change its number the way the marks around it call for, with a weight of 0.1. Points on the fibres are read off between the sheet below and the sheet above, like those on the lines.*

So spreading the wishes helps where the count itself is lost, as at the rim of PHerc0332. In Scroll 1 most errors are a few millimetres wide, and there it does harm. A longer reach of a mark (2, 4 or 8 mm of its sheet moved with it) changed nothing.

**A count that holds all the way round** (`PULL` in `tl_live.py`, 24,000). On PHerc0332, with the lost winding near our winding 45: if every piece of the layer pulls with 0.25, almost nothing moves (601 pieces); with 0.5 or 1 the solver inserts the winding further out, where it is cheaper (83,775 and 89,160 pieces, right or one off 95.2 %); with about 5 and 8 it goes where the person counted it (243,460 pieces, 96.1 %; today it is 13 to 20, on the nearest eight windings only: 237,597 pieces, 96.0 %); with 50, over 1.2 mm of height, the result is nearly the same (244,112 pieces, 96.2 %). If a person counts at 100 random places in PHerc0332, once each, and lets every count hold beyond its place, the numbers get worse, whether it holds for 5, 15 or 40 mm along the sheet or all the way round: the counts between pairs of other points, 3 to 12 windings apart, were right for 47 % before, and for 45, 44, 43 and 43 % afterwards. (With marks that hold only for their place it stayed at 47 %.) So the program never does this on its own.

**How a fibre is tied** (`LIGHT` and `LINK` in `tl_live.py`; 28 December, chosen with these fibres). Until then `live` tied the pieces of sheet along a traced fibre from place to place, with a weight of 100, like a mark that somebody has clicked. Where two marks contradicted each other, a fibre was torn at its weakest place. Now all pieces along a fibre are tied to one of them, with a weight of 12 as in `marks`, and a link ties two whole fibres to each other, with a weight of 400, not the sheet at the place where they meet:

| sheet switches along the fibres | PHerc0332, before any: 113 | PHercMANB, before any: 144 |
|---|---|---|
| from place to place, weight 100: after all fibres, and after the links | 16, 20 | 24, 36 |
| all pieces to one, weight 100, links at the place | 1, 3 | |
| **all pieces to one, weight 12, links between whole fibres** | **2, 1** | **0, 0** |
| every second fibre given, checked along the others: from place to place | 108 | 141 |
| the same, all pieces to one, weight 100 | 115 | |
| **the same, weight 12** | **106** | **147** |

So a fibre now stays in one piece, and next to it the numbers are about as good as before. A link with a weight of 12 between two whole fibres changed nothing in PHerc0332; one with 100 or 400 made 92 or 93 % of the given links on one winding fit, instead of 86 to 90 %. Links that were not given fitted neither better nor worse.

**How a fibre gets into the closed windings** (`on_own_sheet` and `ribbon` in `tl_marks.py`, `surf_snap` in `tl_surfaces.cpp`; 28 December, chosen with these fibres). In the field behind them a marked point counts like a point of a detected sheet, and loses its weight where everything around it says otherwise. Until then every point of a fibre was moved onto the nearest detected piece. Where only the next sheet was detected, pressed against its own, this was the wrong one: in PHerc0332 27 % of the points lay on a piece with a different number from the fibre's. Now a point goes only onto a piece with its own number. Where there is none, it keeps the distance from the fibre that it has in the places next to it. The fibre goes in as a strip of its sheet, 8 voxels wide, that weighs four times as much as a detected sheet of this size (`HEAVY`), and a vertex moves first of all onto a sheet with its own number:

| sheet switches of the closed windings along the fibres | PHerc0332 | PHercMANB | PHerc1451 | PHerc0139 |
|---|---|---|---|---|
| every point on the nearest detected piece | 3 | 10 | 39 | |
| a strip of its own sheet that weighs as much as a detected one | 1 | 6 | 9 | 61 |
| **four times as much, as in the program** | **2** | **2** | **5** | **10** |

(In PHerc0139 there are three times as many points on a detected sheet as in the others, so a strip with its own points alone was too weak there.) A strip still loses its weight where everything around it says otherwise. While the points of a fibre lay on the nearest piece, more weight made things worse: 14 instead of 3 sheet switches in PHerc0332.

**Tied once, or again?** Which pieces a fibre runs on is read from the numbers as they are, and where these were wrong it can be the next sheet. In PHerc1451, with all fibres given at once, 10 sheet switches were left. So while a fibre still lies on two sheets, `marks` ties all of them again by the new numbers and solves once more (`--rounds`), and looks at as many pieces next to a point as `live` does. Then one was left.

**A fibre between two sheets.** A fibre along the scroll lies on the back of its sheet. So in the scan it runs about 2.5 voxels outside the front of its own sheet, which is what the surface prediction shows, and about 4.5 inside the front of the next one. The program looks only for its own sheet (up to 4.4 voxels inside the fibre). We also tried to read it from both sides: a piece that lies outside it counts as the next sheet. In PHerc0332, without a witness, 67 instead of 57 % of the points of all fibres then have a number. But this does not keep the marks any better: 122 sheet switches before and 2 after all fibres and links (as in the program: 113 and 1), and 90 % of the links fit in the end (91 %). So it stayed as it was.

**Marks together with witnesses.** With four witnesses a link between two pieces can weigh three times as much as without them. A mark that still weighed 12 was often overruled. So a mark now weighs 12 times what a link can weigh at most, and a patch 6 times. The same slab, with the four witnesses, every second mark given, then the other half, both counted together:

| | at the marks that were given: pairs, large, small patches | at the others: pairs, large, small patches |
|---|---|---|
| witnesses, no marks | 80.1, 85.8, 97.0 % | the same |
| marks with the weight 12, patches 6 | 91.4, 92.6, 98.2 % | 78.3, 88.3, 97.3 % |
| 30 and 15 (the program now takes 36 and 18 here) | 96.8, 94.5, 98.5 % | 78.0, 88.1, 97.2 % |

So heavier marks are kept better. At the other marks they gain nothing; compared with no marks at all, the pairs are a little worse there and the patches better. On the whole of Scroll 1 (one half of the test) the pairs at the others were 90.8 % with weights of 12 and 6, and 90.0 % with 36 and 18.

For witnesses we tried weights of 0.5, 1 and 2 (nearly the same on a slab of Scroll 1), votes only along the sheets (worse on PHerc0332), and no votes for "these two are one sheet" (no difference). A higher weight (2 or 4) for scrollturns corrects the count of PHerc0332 all the way to the rim, but tears sheets: its patches keep one number on 98 and 96 % of their area instead of 99.3 %. Along the fibres that people have traced it is the other way round: there scrollturns switches sheets far less often than TurnLinks alone, and with a weight of 4 this carries over. As the fibres are what a scroll is corrected with, the files with fibres give their witness a weight of 4.

## Whose surfaces: what we tried

In pressed papyrus our closed windings are off, because the surface prediction that they rest on is. On 29 December we tried to fix this in PHerc0332, always with the same numbers (the training fibres given, scrollturns as a witness). Points of the numbered fibres that lie nearer to a wrong winding:

| | training fibres | fibres held back |
|---|---|---|
| our own closed windings | 14.6 % | 21.2 % |
| every place moved to where the scan shows a sheet, with a filter for the two layers of a sheet that was learned from the training fibres | 17.1 % | 21.9 % |
| the same, no winding on the sheet of its neighbour, and more cautious | 14.9 % | 21.1 % |
| to the nearest surface of scrollturns | 11.8 % | 15.7 % |
| to the surface of scrollturns that the numbered pieces of sheet name | 11.3 % | 13.9 % |
| the same, and then twice as fine | 9.0 % | 10.7 % |
| the same without matching neighbouring places | 9.8 % | 11.8 % |
| the surface is looked for in the direction of the winding's own count, up to its finest vertices | **8.8 %** | **9.7 %** |
| *scrollturns itself* | *14.7 %* | *13.8 %* |

We saw both columns while we worked, so the second one is no longer truly unseen. The best row is the same in both. From here on we chose with the training fibres alone, in five rounds:

<a name="one-unrolling-in-the-place-of-the-scan"></a>

## One unrolling in place of the scan

`onto` puts the numbers of TurnLinks on the surfaces of one unrolling, and that one is a witness in the solve before. How much weight should it have, and on what? For this we no longer looked at the fibres that the team holds back. The 172 numbered training fibres were split into five parts; four were given, the fifth was used for checking, five times over ([how](RESULTS.md#the-teams-benchmark-for-every-unrolling)). Points of the fifth part on a wrong winding, mean of the 172 fibres:

| | scrollturns | max-unroll | VOLUTA 1.1 |
|---|---|---|---|
| the unrolling itself | 18.9 % | 64.9 % | 61.7 % |
| a weight of 4 along a sheet (`SAY`), and of 4 from one sheet to the next (`ACROSS`) | 13.9 % | 27.6 % | 33.9 % |
| 4 and 1 | 14.0 % | 25.0 % | 33.0 % |
| 4 and 0.5 | 13.5 % | 23.7 % | 31.0 % |
| 4 and 0 | 13.6 % | 23.3 % | 30.9 % |
| **4 and 0, and the last step as it is now** | **12.2 %** | **21.5 %** | **30.1 %** |
| all five unrollings as witnesses, 4 and 1, on the surfaces of the first | 20.3 % | | |
| all five, 1 and 1 | 32.1 % | | |

*The first two rows were made with the last step as it was before the map of differences, the next two with the map; for scrollturns the map alone changed little.*

- **Along its sheets yes, across them no.** An unrolling follows a sheet over a long distance; what it gets wrong is how many sheets lie between two of its own. This is what the numbered fibres tell us, and with `ACROSS` = 0 nothing contradicts them. That holds where such fibres are given. Without any marks the votes across the sheets help: [votes only along the sheets](#marks-and-witnesses-what-we-tried) were worse there. So the program still uses `ACROSS` = `SAY` unless told otherwise, and `remake_0332.py` sets it to 0.
- **One is better than five.** The others contradict the first one where it is right, and the last step then has to choose between its surfaces with worse numbers.
- **The last step.** Every place consults a map of the differences instead of the 24 pieces around it; gaps are closed from the other one's surface, and a place that is far away and rests on no detected sheet is moved there; where the other one has lost a winding, ours makes way for its neighbours. The first alone hardly changes the table (scrollturns 13.7 %), the other two account for the rest, in every one of the five rounds. If places on a detected sheet are also moved that far, it is 12.4 instead of 12.3 %, so they are not. The price of a border in the map (0.12, 0.25 or 0.5 mm) makes no difference, and neither does a term that forbids the same number on two surfaces that are far apart.
- **The other surfaces as they are** (`--renumbered`, added on 31 December). We tried two versions, with scrollturns and AxWraps: a surface ends right where its number changes, or a millimetre before. Points on a wrong winding: scrollturns 12.4 and 12.6 %, AxWraps 13.3 and 13.0 %. We kept the second, because the map knows the place to about a millimetre only. So for this way AxWraps is no longer unseen.

- **A few numbered fibres taken together** (`tl_numbered.py`, `--rings`, added on the evening of 31 December, when a first run had shown that [a few fibres gain next to nothing](RESULTS.md#how-many-fibres-does-it-take) as marks alone). Its limits (60 points, or 3 cm of fibre, for a step in the count; fibres off by themselves are one or two side by side; the count is repeated every 96 planes) were set with fibres that we had made up along the corrected windings of AxWraps, with AxWraps, VOLUTA and scrollturns as witnesses, before the step was run with the team's fibres. One rule was changed later, after the sixth run, for the case that somebody miscounts: which fibres are left out. At first it was whatever lay between two that agree, beginning at the core. Now it is as few as possible, and a tie goes to the explanation that needs fewer places, or else to the one against which less speaks in the scan. This was chosen with made-up fibres and by the seventh and the eighth run, in which one of nine numbers of the team's fibres is one too high or too low; a further part of the change did harm there and was taken back ([all of it, with its times](../.github/workflows/share.yml)). Of 360 cases with one wrong number the same is put right as with right numbers in 236 now, before the change in 213, and it gets worse than without any number in 19 instead of 33. (A second reader then found two mistakes in the new rule. Mended, it puts the same right in every one of these cases.) A second version, which looks for another number of missing windings at other heights, did no better there and was dropped. What the runs with the team's fibres did change is the recipe around the step. If only a few fibres are given, the counts at single heights (step 3 of `remake_0332.py`) are left out, because one fibre that has left its sheet is enough to mislead them. And two or three fibres are taken at either end, because what is wrong further in than all of them nobody can find. (Since 1 January `--rings` also reads a table with one whole number for each fibre. That changes nothing in how the step decides.)

So these five rounds are no longer unseen either: the choice between the rows above was made with them. Every number, though, comes from fibres that the run in question was not given.

## Fibres that a model has traced: what we tried

The team has traced [931,104 fibres](https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/) in Scroll 1 with a model, 3.3 km of them, and 186,513 in PHerc0332. A fibre stays on one sheet, so they could show which pieces of sheet belong together, even across gaps. We followed each of them through the pieces of sheet, one sample every 0.3 mm, and tied the two sides together wherever the number changed under it. The same slab of Scroll 1 (planes 5,184 to 6,336) with 235,000 of these fibres:

| | pairs of marks right | large patches on one winding | small ones | fibres traced by hand: length on one winding |
|---|---|---|---|---|
| TurnLinks alone | 77.5 % | 83.1 % | 96.8 % | 58.1 % |
| with the fibres | 76.2 % | 85.8 % | 97.2 % | 61.3 % |
| with four other unrollings as witnesses | 80.5 % | 87.9 % | 97.9 % | 63.7 % |
| with the witnesses and the fibres | 79.6 % | 87.2 % | 97.9 % | 63.6 % |
| *given these marks:* with the witnesses and all marks | 96.7 % | 96.7 % | 99.4 % | 75.4 % |
| *given these marks:* the same and the fibres | 95.4 % | 95.3 % | 99.3 % | 74.8 % |

Without witnesses or marks, the fibres make the numbers more consistent along the sheets; together with them, they do not. In PHerc0332 the team's 51 lines get better (82.6 → 86.4 % of their points within half a winding), but the count loses another winding (right or one off at the test fibres 91.4 → 77.6 %). So the program does not use them.

**The two layers of a sheet lie at different heights.** The fibres that people have traced (402 in this slab, 253 in PHerc0332) stay on one winding best if you expect those round the scroll 10 to 25 µm outside the detected surface, and those along the scroll 40 µm outside it. With this the length on one winding rises from 51.8 to 58.1 % for the fibres along Scroll 1, and from 40.3 to 45.4 % in PHerc0332. `tl_marks.py` expects a fibre at these heights when it is given as a mark (`LIFT`).

**Every fibre finds its own height (since 30 December 2026).** Until then the usual height was all that counted: a fibre that ran 40 µm beside it, or wavered, was tied to the next sheet or to nothing, and changed nothing. We saw it when an AI agent traced fibres in prize scrolls ([the test](PRIZE_SCROLLS.md#the-first-fibres-that-change-something)). In those scans (8.6 and 9.4 µm, another surface prediction, sheets pressed together) nobody knows how high a hand-traced fibre lies. So two things are different now, in `live`, in `tl_marks.py` and in the pages:

- A fibre of six points or more takes the height, from 55 µm inside to 100 µm outside the detected surface, at which its points together fit the detected pieces best, if that is better by 0.2 voxels a point than the usual one (`own_depth`). The numbers of the pieces do not count for this, so its own mark cannot move it.
- In scans with voxels of more than 5 µm a piece of sheet belongs to the fibre up to 3.0 voxels (57 µm) from this height, not 2.2 (42 µm). (For one day this was so in all scans, [see below](#how-far-from-a-fibre).)

How often does a line that is shifted as a whole along the normal of its sheet still change the same pieces as before?

| shifted by | -80 µm | -60 | -40 | -20 | 0 | +20 | +40 | +60 | +80 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| until 30 December | 1 % | 0 % | 2 % | 51 % | 98 % | 41 % | 1 % | 0 % | 0 % |
| **now** | 83 % | 94 % | 95 % | 95 % | 98 % | 93 % | 94 % | 93 % | 92 % |

*287 lines along patches of sheetvote that lie on two numbers, in the 9 mm slabs of the prize scrolls. If the line also wavers by 15 µm: 85 instead of 51 % without a shift. 274 lines on patches whose numbers agree change nothing up to 60 µm. These lines lie on detected sheets and were shifted stiffly, so they are easier than what a hand traces.*

Does it harm the fibres that people have traced? In the five rounds of PHerc. 332, with a fifth of the numbered fibres held back each time, 95.8 % of the points of held-back fibres had the right number before, and 95.6 % have it now; 12 and 13 of 160 fibres lie mostly on a wrong winding. That is no difference. If the given fibres are shifted outward by 38 µm (two rounds), the old program loses all that they bring: 96.8 % of the held-back points are right without fibres, 96.8 with them, and 97.9 if they are not shifted. Now it is 97.3. (This was asked of the numbers of the pieces, with 3.0 voxels.)

<a name="how-far-from-a-fibre"></a>**How far from a fibre may its sheet lie? (31 December)** From 30 December, 07:45 UTC, on a piece counted as one of the fibre up to 3.0 voxels from it, in every scan. Then we asked the closed windings, in the five rounds of the [front page](../README.md) with `scrollturns`, each from the start on GitHub's machines ([the old program](https://github.com/marttibot/turnlinks/actions/runs/52862012982), [the others](https://github.com/marttibot/turnlinks/actions/runs/52861909338)):

| PHerc. 332, a scan with voxels of 2.4 µm | held-back points on a wrong winding | fibres mostly on a wrong winding |
|---|---:|---:|
| the program of 29 December: every fibre at the usual height, pieces up to 2.2 voxels | 12.2 % | 2 of 172 |
| the usual height, pieces up to 3.0 | 13.0 % | 3 |
| its own height, pieces up to 3.0 (30 December) | 13.3 % | 4 |
| **its own height, pieces up to 2.2 (now, in fine scans)** | **12.3 %** | **2** |

*3.0 instead of 2.2 at the usual height costs 0.8 points (95 %: 0.1 to 1.9), above all at one fibre in the fifth round; a height of its own costs nothing (0.1, 95 %: −0.2 to +0.5).* In this pressed scroll the next sheet is only 6 voxels away. In the prize scrolls, scanned with voxels of 8.6 and 9.4 µm, a traced line is less exact, and there the wider reach is needed: with 2.2 voxels three of the six fibres of [the blind test](PRIZE_SCROLLS.md#the-first-fibres-that-change-something) (places 3, 7 and 10) would change nothing. So now it depends on the scan (`reach()` in `src/tl_marks.py`; the variable `TRACED` sets another value). PHerc. 814 and the numbers in its parts were solved in between, with 3.0.
