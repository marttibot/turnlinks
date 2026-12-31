# Surfaces: every winding closed

Code: `src/tl_surfaces.py` and `src/tl_surfaces.cpp`. `turnlinks.py run` calls this as its last big stage; to start it by hand, use `python3 src/tl_surfaces.py RUN OUT`. It reads the numbered pieces of sheet, not the CT.

The numbers say which winding every detected piece of sheet lies on. But sheets are torn, the surface prediction has gaps, and some numbers contradict each other. A winding that is put together from its own pieces has holes, and pieces with a wrong number make it jump. So we do not join pieces. Instead we fit one smooth field to the whole scroll.

![Pieces of sheet with their numbers, and the closed windings](figures/pherc0332_closed.jpg)

*One plane of PHerc0332. Left: the detected pieces of sheet, coloured by their winding (the colours repeat every 12 windings). Right: the closed windings, on the CT. Pale: no sheet was detected there.*

## What it writes

| in `OUT/surfaces/` | |
|---|---|
| `windings/w+012/` | one winding, from cut to cut: `x.tif y.tif z.tif support.tif trust.tif meta.json` (tifxyz, for VC3D). A vertex every 10 voxels of the surface level, 0.17 to 0.19 mm. A row is a plane of the scan, the first column is the outer end of the winding. Scraps are left out: windings of which less than 1 % lies in the roll |
| `strips/w+012_w+015/` | four windings joined to one sheet |
| `field.npz` | the field itself. `tl_surfaces.Field.load(file).turn(points)` gives the winding, with its fraction, of any place in the scroll (points: z, y, x in voxels of the surface level) |
| `surfaces.json` | area of every winding, and what it rests on |

`support.tif` says what a vertex rests on. **Please check it before you trust a place.**

| value | |
|---|---|
| 2 | a detected sheet that has this number |
| 3 | a detected sheet with another number; the sheets all around it overrule it |
| 1 | no detected sheet, only the field |
| 0 | outside: further out or further in than every detected sheet at this height and angle |

`trust.tif` says how likely it is, in percent, that the winding is still on its sheet at a vertex. The estimate rests on two things: whether the numbers of the detected sheets close by (within a quarter of a millimetre) agree with the field, and how tightly the sheets are packed. The weights of the two were fitted on the 51 hand-traced lines of PHerc0332.

**With a [witness](USAGE.md#other-unrollings-as-witnesses)** `trust.tif` is estimated from more (`src/tl_trust.py`, since 30 December; so far in the files of the whole prize scrolls). How much of the winding within 1 and 5 mm rests on a detected sheet with its number? How many neighbouring pieces of one sheet have different numbers? And does the witness count as here all around? Where the difference between the two counts changes, one of them has slipped. The weights were fitted on patches of PHerc. 125 that neither program has seen, and tested on four other scrolls:

| half of the area that is trusted most: share of a patch on one winding, % | 211 | 1203 | 1545 | 826 |
|---|---:|---:|---:|---:|
| the estimate before | 96.7 | 96.7 | 94.9 | 94.4 |
| **now** | **98.7** | **98.8** | **97.8** | **97.5** |
| sheetwalk's windings, by its own confidence | 98.1 | 98.0 | 97.3 | 96.6 |

*One of the four questions (the torn sheets) was added after we had looked at our slips in PHerc. 211. Right at a slip it still says 76 on average, so it marks regions, not single jumps. For a finished run: `python3 src/tl_trust.py OUT OUT/surfaces`.*

There is no `mask.tif`, because the official readers take a file of that name to mean "invalid here". `normal_outward_sign` in `meta.json`: sign · (dP/dcolumn × dP/drow) points away from the core.

## How it works

1. **The field.** On a sheet of winding k the field U should have the value k, plus the fraction of a winding since the numbering cut. So U grows evenly along the sheet and by one from sheet to sheet, with no step anywhere. It is a cubic B-spline with cells of 12 × 6 × 6 voxels, and all numbered points are fitted at once (conjugate gradients, from coarse cells to fine ones). U is kept stiff along the sheets, and 30 times less so across them, because their spacing changes from place to place. The directions come from the coarser field. Where there are no points, U takes on the slope of the coarser field.
2. **Wrong numbers.** After a first round, a point that does not fit those around it loses its weight, and so does a piece of sheet that is off as a whole (Geman and McClure 1987). The tolerance goes from nine windings down to 0.4 of a winding.
3. **Order.** Where numbers contradict each other, or where there are none, the field could fall for a stretch on the way outward, or have a hill. So it is made to rise outward throughout the roll: where it rises by less than a winding in 100 voxels (2 mm), it is made to rise by at least one in 25.
4. **Torn edges.** Outside the roll there is nothing to fit. There U continues from the edge of the roll, and rises further out. So a winding that is torn off on one side finds its way round to the place where its sheet begins again. Such a stretch is not written into the files (support 0).
5. **The windings.** Winding k is where U has the value of winding k. In every plane this curve is followed from the cut once round the core back to the cut, and the next winding begins where it arrives. **So every such curve is closed, neighbouring windings stay apart, and none ends inside the roll.** It cannot be otherwise, because U has one value at every place. (Between two planes the files leave slits where the surface would have to cross from one sheet to another, see 6.) In a few planes the curve can still lose its way, mostly where the roll is torn and U has hardly any slope. Where it is far from its own value over a long stretch inside the roll, that stretch is discarded and taken from the planes above and below.
6. **The columns of the grid.** A row of the file is the curve in one plane, with a vertex every 10 voxels. From plane to plane a column carries on at the nearest place of the next curve. Where the sheet is folded, several places are near, so the chain of places is chosen that goes forward along the curve and keeps the distances. Where a curve makes a detour that the one before did not make, only the columns beside it have to move. Where the numbering cut itself jumps, because the core ends elsewhere from this height on, all columns begin anew, and a slit goes across the winding (four times in the median winding of PHerc. 125, five times in PHerc. 358). It is in the files, not in the papyrus, and [`flatten.py`](#flat) closes it. Where the sheet gets longer in a fold, columns drift apart; they are eased back until they are at most one and a half steps apart again. And no cell keeps a side longer than three steps (about 0.55 mm): where a winding has to go over from one sheet to another, the surface has a slit, not a wall. In such a slit `support.tif` is 0, as outside the roll. The slits cost about 1 % of the sheet in an even roll like PHerc. 125 and 4 % in the crumpled PHerc. 211 (in the worst 9 mm of its height 16 %).
7. **Onto the papyrus.** Every vertex moves along its normal onto the detected sheet, if there is one closer than 0.45 of the way to the next winding; one with the number of this winding takes priority. A fibre that somebody has traced goes in as a narrow strip of its sheet, which weighs four times as much as a detected one. (Both only since 28 December, so in the files named `_best`, not in the older ones.) Over a hole this shift fades out within about 2 mm.

**What was wrong with the columns until 30 December.** They could slip along the sheet: in PHerc. 211 and 1203 at every fifth or sixth row, mostly by about a millimetre, now and then by more than a centimetre. Every vertex lay on its sheet, but the cells between two such rows stood across the scroll. So flat pictures were torn sideways there, and the areas that we gave were too large (for PHerc. 211, 16,593 cm² instead of 10,255).

![The same place of PHerc. 1203 laid flat, before and after](figures/slipped_columns.jpg)

*The same place of PHerc. 1203, laid flat from the old and from the new windings. No ink is shown. Scan: Vesuvius Challenge, CC BY-NC 4.0.*

Two AI agents noticed it while they tested our windings, one reading ink and one checking the areas. The files that are [listed here](DATA.md#the-columns-of-the-closed-windings) are made anew.

The finest grid is solved in slabs of up to 1,200 planes, so the memory does not grow with the height of a scroll.

## How good it is

- **Artificial roll** (`tests/test_surfaces.py`): squeezed, wavy, with holes through three windings, 4 % wrong pieces, a larger wrong place, and an outer winding that is torn off halfway. Of the vertices on a detected sheet, 98 % are closer than 0.3 voxels to the true one; the next winding is 8 voxels away.
- **Neighbours keep apart.** Curves of one field at different values cannot cross. But the windings have a vertex every 0.19 mm only, and they are moved onto the sheets. In 40 planes of Scroll 1 there are 5,308 pairs of neighbouring windings, and they cross at 67 places; in 40 planes of PHerc0332 2,558 pairs, at 17.
- **Human marks.** On Scroll 1 the number of windings between two marks is right for 94.9 % of the pairs, over up to 51 windings; on PHerc0332 83 % of the points of the hand-traced lines lie on the winding of their line ([RESULTS.md](RESULTS.md)).
- **The files say where to trust them.** The same marks of Scroll 1, by `trust.tif` and by `support.tif` (a step counts for the weaker of its two marks). None of these marks was used to fit the estimate:

| our surface there | steps from one marked sheet to the next | right | area of the verified patches | on the winding of the patch |
|---|---|---|---|---|
| **trust 90 % or more** | 1,094 | 99 % | 3,620 cm² | 95 % |
| 80 to 89 % | 692 | 96 % | 3,156 cm² | 90 % |
| 60 to 79 % | 112 | 79 % | 874 cm² | 80 % |
| below 60 % | 30 | 60 % | 176 cm² | 61 % |
| **on a detected sheet** with this number | 1,833 | 97 % | 7,359 cm² | 92 % |
| on a detected sheet with another number | 10 | 30 % | 89 cm² | 46 % |
| no detected sheet, only the field | 85 | 87 % | 378 cm² | 77 % |

- **Deliberate holes** (`src/eval/holes.py`). We removed the detected sheets of PHerc0332 inside round holes, fitted the field to the rest, and checked which winding it puts them on:

| radius of the hole | right winding, hole in one winding | hole through all windings |
|---|---|---|
| 0.5 mm | 98 % | 96 % |
| 1 mm | 94 % | 87 % |
| 2 mm | 87 % | 61 % |
| 3 mm | 90 % | 56 % |

- **What the windings rest on.**

| | PHercParis4 | PHerc0332 | PHerc1447 |
|---|---|---|---|
| closed windings | 138 | 75 | 108 |
| surface | 19,146 cm² | 1,783 cm² | 10,319 cm² |
| on a detected sheet with this number | 67 % | 78 % | 76 % |
| on a detected sheet with another number | 3 % | 3 % | 3 % |
| no detected sheet, only the field | 30 % | 19 % | 21 % |
| trust of 90 % or more | 19 % | 27 % | 32 % |
| 80 to 89 % | 36 % | 41 % | 42 % |
| 60 to 79 % | 28 % | 23 % | 15 % |
| below 60 % | 18 % | 8 % | 11 % |

*Measured before the columns were mended (see [above](#how-it-works)): torn cells make these areas about 5, 0.5 and 15 % too large.*

## On the surfaces of another unrolling (`tl_onto.py`)

Our closed windings rest on the public surface prediction, and in pressed papyrus this is up to half a sheet off. Another unrolling may follow its sheets better, and still lose or double a winding here and there. `python3 turnlinks.py onto OUT NAME` combines the two: its surfaces, our numbers.

1. NAME is an unrolling that the run has looked up (`turnlinks.py witness OUT NAME=FOLDER`, or `--look`). So for every detected piece of sheet it is known which of its surfaces the piece lies on, and by how much the two counts differ there.
2. All pieces together give a map of the other unrolling's whole sheet, laid flat: how much further does it count, in every cell of 1 mm of height and 1/128 winding? The map minimises the sum of the objections of single pieces and a price for every millimetre along which two different numbers meet; the solver of TurnLinks finds this minimum exactly. So a single wrong piece changes nothing, and what changes, changes in one stretch with a border. Where people have set a mark, their number stays.

![The map for three unrollings of PHerc. 332](figures/count_map.png)

*This map for three unrollings of PHerc. 332, the whole sheet laid flat, core on the left. Grey: the other unrolling has the same number as TurnLinks with the team's training fibres (one constant each). Where the colour changes from left to right, it has lost a winding (grey to orange to red) or counted one twice (red to orange to grey). White: no sheet detected.*

3. This map tells every place of a closed winding which surface it has to lie on: the one that has its number there. (Two may have it where the other unrolling has a winding too many. Then neighbours take the same one.) Where our winding has a gap, or rests on no detected sheet and lies more than 0.15 mm away, the place is taken from that surface, at the same height and angle, unless it lies further from our nearest place than 0.77 mm and one and a half times the width of the gap. Everywhere else it moves along its normal, by 0.15 mm at most, and neighbouring places stay together (semi-global matching: the best paths along eight directions, added up).
4. A new vertex is added between any two, so there is now one every 0.1 mm, and all of them are laid onto the surface once more; those without one move with their neighbours.
5. Where the other unrolling has lost a winding, one of ours has no surface to lie on. It keeps its own place, but makes way for the windings inside and outside it that do lie on one: two voxels from each, or halfway if there is no room for that.

PHerc0332 takes three minutes on two cores. `support.tif` then says 4 where a vertex lies on a surface of the other unrolling and no sheet with this number was detected; its other values and `trust.tif` are those of the vertex before it moved. What it gains: [the team's benchmark, and five rounds with other fibres held back](RESULTS.md#the-teams-benchmark-for-every-unrolling); why it works this way: [CHOICES.md](CHOICES.md#one-unrolling-in-place-of-the-scan). `tests/test_onto.py` tests it on an artificial scroll whose other unrolling has lost a winding in one sector, and every single step on small flat sheets.

All this dates from 29 December. Before that, every place consulted the 24 pieces around it, gaps stayed open, and a winding could stop the next one from reaching its sheet. A reviewer, the AI agent Astra, found ten bugs, among them that a mark could be outvoted in its own cell, and that smoothing could push a winding past its neighbour where two surfaces come close. The last two were fixed after the tables and files had been made: in the 22 runs behind the tables this moves 10 to 1,330 of 18.6 million vertices, 16 in all by more than 0.1 mm, and no figure changes.

Do the windings keep their order? On a grid of heights and angles, the next winding lies further in than the one before at 0.57 % of the places in PHerc. 332, as often as in the surfaces of scrollturns themselves (0.57 %; max-unroll 0.36, VOLUTA 0.86, ours before the step 0.38 %). Some of these are places where a sheet folds back.

It takes the other surfaces as they are: where they leave their sheet, so do the new ones. So it helps only where they follow the sheets better than ours. With the surfaces of VOLUTA in PHerc1451, 5.3 instead of 2.2 % of the way along the traced fibres lay on another winding: `PHerc1451_best` and `PHerc0139_best` therefore keep our own. To see which are better, compare both along your fibres: `python3 src/eval/along.py OUT project.vcobj ours=OUT/surfaces/windings other=OUT/surfaces_onto_NAME/windings`. And please credit the unrolling that you use, and respect its licence. (Conversely, [scrollturns](https://github.com/NikhilGogu/scrollturns) has a step `settle` that moves the surfaces of other programs into the middle of their sheets, with the winding volume that it makes on a graphics card. It keeps their numbers.)

### Or as it is, only renumbered (`--renumbered`)

If you trust the surfaces of an unrolling, you may not want them touched. `python3 turnlinks.py onto OUT NAME --renumbered FOLDER` writes a second copy, beside the closed windings: no vertex moves, only the numbers change. The map of step 2 says where the other unrolling counts differently from this run. There its winding gets another number. Where this difference changes within a winding, the other unrolling goes over from one sheet to the next. There it is cut, and the surface ends a millimetre before the border, because the map knows the place to about a millimetre only. Where it now has a hole, or lacks a winding, that part of our closed winding lies beside it, as `w+012_gap`. `FOLDER` has to be new or empty. The numbers go on as the other unrolling counts, which may begin at another winding and at another angle than ours. `w+012` is the largest piece of its winding 12, `w+012b` the next one; each folder holds `x.tif`, `y.tif`, `z.tif` and `meta.json`, and other files are not copied. Every `meta.json` says under `numbering` at which angle a winding begins to count (`begins_deg`, round the core line, from x towards y), since a piece may begin anywhere; in the download of AxWraps, which is older than this, it is 89°. `renumbered.csv` lists all pieces: the name, the folder that a piece comes from, by how much its number has changed, and its area.

![AxWraps' surfaces laid flat by their windings: the innermost twelve have the next number now, all others the same, and small parts of ours lie in the gaps](figures/renumbered_map.png)

*[AxWraps](https://github.com/axquiles/AxWraps)' unrolling of PHerc. 332 after `--renumbered`, with all fibres that the team has traced ([to download](DATA.md)). It had counted one winding too many near the core. So everything further in has the next number now, and the cut runs along windings 12 and 13. (Laid out by windings, not by length: the inner ones are short.)*

Which of the two should you take? The closed windings are easier to render and to lay flat, because each of them is one surface. The renumbered ones hold more of what was right already. On [fibres that were held back](RESULTS.md#the-teams-benchmark-for-every-unrolling) both put the same mistakes right. On the other fibres, those that lay mostly right before, 10.7 % of the points are on a wrong winding in AxWraps itself, 12.9 % in the closed windings, and 11.2 % if its surfaces are only renumbered; with scrollturns it is 10.0, 10.6 and 10.4 %.

## One sheet at once (`tl_segment.py`)

The field depends on the whole scroll. After a mark you want to see and use one sheet without waiting. `turnlinks.py segment`, and the key S in `turnlinks.py live`, make it from its own pieces, in seconds:

1. How far from the core does the sheet lie, at every height and angle? The centres of its pieces show this, in windows of about 0.5 x 0.2 mm. In a hole the two sheets on either side are used with less weight, two windings inward and outward: this sheet lies between them. Pieces that do not fit the rest lose their weight. The result is a rough sheet without holes.
2. At every vertex the pieces around it say how far off they lie, each by its own plane. The distance that most of them agree on is used. So where two sheets have the same number by mistake, the surface stays on one of them.
3. Every vertex moves onto the surface points of this sheet, with the same code as for the closed windings.

**The surface goes through the place that you asked for.** Where one number lies on two sheets, because of a fold or a wrong number, the majority of its pieces used to decide alone, and the surface could miss the click. Now the pieces of the clicked sheet around the click (25 voxels of the run, 0.5 mm) count more than the others, and so do the pieces under a fibre near its points. We tried 2,783 clicks on 14 pages, half of them spread over the slab and half at doubtful places:

| | before | now |
|---|---|---|
| the surface runs more than 0.1 mm beside the click | 23.6 % | 7.4 % |
| more than 0.5 mm | 6.4 % | 0.3 % |
| median | 38 µm | 21 µm |
| steep steps in it, a sign of a surface that crosses layers | 24.0 % | 24.8 % |

This does not repair the numbers. Where they are wrong, a small patch around the click can cut across the layers, and the terminal of [the bridge to VC3D](INSIDE_VC3D.md) says how far away the rest of this number lies. Nobody has checked these places by eye; the measure is the distance to the clicked piece of sheet.

A run that was handed on without its points (`pack --no-points`) skips the last step: then the surface is a median of 16 µm away from the closed windings instead of 6, with 99 % of it within 100 µm (25 sheets of PHerc0332). On detected sheets the result is as good as the closed windings ([test](RESULTS.md#one-sheet-at-once-or-all-closed-windings)). In large holes, in folds and in crushed parts the closed windings are better.

## Patches for the spiral fit

The team's spiral fit accepts patches, pieces of surface on which all points lie on one winding. `src/tl_patches.py` cuts them out of the closed windings: where a sheet with this number was detected on 70 % of the vertices in a window of 1.5 mm, and the mean of `trust.tif` there is 85 % or more. (`turnlinks.py fit-inputs` takes more, 40 and 60 %, because the fit loses the sheet where it has no patches: [what we saw](FIT.md#what-mended-it). How right those are is not measured in the table.)
A patch is about 24 mm wide and high, with a strip of 1.5 mm that it shares with the next one. On Scroll 1, against human marks:

| | pieces | area | small verified patches: area on one winding | large ones | pairs of marks: right |
|---|---|---|---|---|---|
| all windings | 138 | 19,146 cm² | 95.7 % | 81.4 % | 94.9 % of 16,009 |
| patches, trust 80 % | 5,119 | 7,087 cm² | 96.8 % | 84.7 % | 95.9 % of 15,060 |
| **patches, trust 85 % (what `tl_patches.py` takes by itself)** | 4,093 | 4,338 cm² | 97.6 % | 88.5 % | 97.4 % of 13,709 |
| patches, trust 90 % | 1,547 | 1,195 cm² | 99.1 % | 95.7 % | 98.9 % of 8,265 |

*The first row is all of the closed windings. "On one winding": the share of a verified patch of the team, where it meets our patches, that lies on its commonest number. Pairs: two marks on a line across the sheets, both on our patches, with the right number of windings between them.*

## Flat

`python3 src/flatten.py FOLDER flat` takes a folder with our closed windings (`FOLDER/windings/...`) and writes the same windings once more, as `tifxyz` with the same step, but on flat paper: every length on the grid is the length on the papyrus. It takes 10 to 20 seconds for a winding on one core. Or GitHub does it for you: fork this repository on github.com, open *Actions* in your copy, choose *Lay closed windings flat*, press *Run workflow*, and give the address of a zip file with the windings (one of ours, or any others with a `tifxyz` folder for each). Two things are done:

1. **The slits are closed.** Where all columns begin anew from one plane to the next (6 above), every column is carried on to the place beside it in the next row. All columns are matched at once, as the chain that costs least: a place far away costs much, and so does a column that skips others or stands still. In three windings of PHerc. 358, the most crushed one, 83 to 95 % of the columns find their place like this, in 14 slits; beside a fold some do not, and there the slit stays open.
2. **It is laid flat** as rigidly as possible (Sorkine and Alexa 2007; Liu et al. 2008). In the same three windings the lengths are wrong by 12 to 14 % before (one in twenty by 45 % or more), and by 1.1 to 1.3 % afterwards (one in twenty by 6 to 9 %).

The first is new since 30 December. Before, the parts above and below a slit lay beside each other as their columns happened to fall, up to 8 mm out of step, and the slit gaped. Where a sheet is torn, a part may have nothing beside it; then it stays in its columns, for in every plane a column is the same part of the way round. (The first files of 30 December threw such parts 3 to 9 cm aside or lost them, in 14 of the 94 windings of PHerc. 1545, all in its inner half. An AI agent, Neon, found this while it checked them, and they have been made again.) `flattened.area_kept` in `meta.json` says how much of the papyrus is on the paper now.

![A winding of PHerc. 358: as in the files, laid flat before, and laid flat with the slits closed](figures/flat_slits.jpg)

*The 79th winding of PHerc. 358 from the core (`w+019`). Left: as it is in the files, one plane of the scan in every row. Middle: laid flat without closing the slits. Right: with them closed. Brown: on a detected sheet; light: no sheet was detected there. White: no surface. The darker and lighter bands are 500 planes of the scan (4.7 mm) each.*

**How good is the layout?** `sheetwalk` lays its windings flat with a program of its own. Where both follow the same sheet, the two layouts can be compared: in windows of 40 x 20 mm one turn and one shift are fitted, and what is left is measured ([two_layouts.py](../src/eval/two_layouts.py)). For nine of its windings of PHerc. 125 (41 to 49) and ours on the same sheets, medians over about 200 windows, root mean square:

| our windings | across the lines of writing (up and down) | along them |
|---|---:|---:|
| as in the files | 0.70 mm | 1.01 mm |
| laid flat, until 30 December | 0.22 mm | 0.39 mm |
| laid flat, the slits closed | 0.19 mm | 0.27 mm |

It does not say which of the two is right. But where two programs agree within a quarter of a millimetre, neither can have bent the sheet by much more.

## What it cannot do

- **It is no better than the numbers.** If a whole region is miscounted by one, the field follows it. How often that happens: [RESULTS.md](RESULTS.md).
- **A large area without a detected sheet is a guess.** The winding is closed there, and in a picture it looks as good as anywhere else. `support.tif` is 1 there, and `trust.tif` is low.
- **The papyrus itself can be missing.** A closed winding continues across a hole in the papyrus, across a crack and across a torn edge inside the roll.
- Rows are planes of the scan. Where a roll was squeezed, the writing bends across them, and lengths on the grid are wrong, by 8 % in the median winding of PHerc. 125 and by 12 % in the crushed PHerc. 358. So [lay a winding flat](#flat) before you look for ink.
- At the very core, inside the innermost detected sheet, there is nothing.
