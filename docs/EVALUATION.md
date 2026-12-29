# How the winding numbers are checked

Every labelled point carries an integer: the winding of the papyrus it lies on, counted outward. The tests below ask whether these numbers are right. They read only the finished labels and public data. The code is in `src/eval`.

## The tests

| Test | What it asks | What it cannot see |
|---|---|---|
| **Published wraps**, `score.py` | On what share of the area of the 37 published PHerc0139 wraps is the number wrong, after one constant for the whole scroll? One missed sheet shifts, and spoils, everything outside it. | Windings inside w023 and outside w059. |
| **Hand-traced lines**, `eval_0332.py`, `lines0332.py` | The team drew 51 lines on PHerc0332, each along one sheet for about three windings. What share of a line's points has the line's commonest number? The team publishes the same share for its own fits. | An error that shifts a whole line. Windings other than 49-53. |
| **Patches: one number**, `eval_patches.py` | An ATLAS-15k or ATLAS-30K patch is one piece of one sheet (about 0.1 cm²). What share of it has its commonest number? | A wrong count between distant sheets. |
| **Patches on one surface**, `eval_patches.py` | ATLAS-30K lists pairs of patches on one continuous surface. Do both have the same number? | Pairs that are not joined by a nearly straight way of a few centimetres. |
| **Patches on top of each other**, `eval_patches.py` | Two patches 1.5 to 6 sheet spacings above each other must have different numbers. The same number means collapsed sheets. | How many windings really lie between the two. |
| **Published segments**, `eval_segments.py` | Where a segment of PHerc1447, 0800 or 0211 lies on a detected sheet, is the number the same all along it? Do our numbers for the PHerc1447 meshes w058, w060 and w062 differ by 2 and 4? | More than about one winding; no segment is longer. |
| **Two published results of Scroll 1**, `eval_paris4.py` | PHercParis4 is the scroll with public results over more than a hundred windings: one mesh of September 2026 (windings 10 to 135) and 28 strips of July 2026 (windings 10 to 129). On what share of their area do we have the same number, after one constant for all windings? Do our numbers rise by one from every published winding to the next? Which detected sheets lie on none of their windings? | Which count is right where the three differ. |
| **What people marked in Scroll 1**, `handmade.py` | The public inputs of the team's spiral fit hold lines across the sheets on which people have numbered every sheet, and 22,563 verified patches. Between any two marks of a line, near or up to 51 windings apart, is the number of windings right? On how many long lines has every sheet the right number? Does a patch lie on one winding? Do two verified sheets that touch each other have neighbouring numbers? For our surfaces the answers are also given by what a place rests on and by its estimate of trust (`support.tif`, `trust.tif`). | Places without marks (there are 2,229 points on 256 lines, and 7,900 cm² of patches; few of them near the rim). The newest published fit has such marks among its inputs, so for it this is no independent test. |
| **The tests for spiral fits**, `fits.py` | The team's marks on lines, on one winding, with absolute windings, its evaluation fibres, and 500 of its verified patches: the questions with which windsync measures spiral fits, for surfaces and numbers of any origin, on the same marks at the same heights. With `--lines` single marks, by the rule of the team's own loss: right within 0.45 windings and 58 µm. | As in the line above. |
| **Winding anchors of PHerc0332**, `anchors.py` | 24,452 points on hand-traced fibres with the number of their winding through the whole scroll. With one constant for all: on how many is our number right, or one off? How many windings are lost from the core to the rim? | Places without traced fibres. (We chose the settings of this scroll with these points.) |
| **Traced fibres**, `traced.py` | A fibre that somebody has traced in VC3D stays on its sheet, however often it goes round. It counts from the first to the last point that the person has set; the 3 mm that VC3D adds at either end are a guess. Followed over the pieces of sheet: how often does the winding number change along it although it must not? And where people have linked two fibres, on one winding or on two neighbours: do the numbers of the two fit this? For the run, for every unrolling that was looked up beside it, and, with `--give`, after the fibres went in as marks, and after the links. `--numbers`, in PHerc0332: how many points of the fibres that the team has numbered have the right number? With `--give` the first part of them is given with these numbers, and the second asked. | Places without traced fibres. Without `--numbers` also the count: a winding that is lost all the way round changes nothing along a fibre. |
| **Traced fibres on closed windings**, `along.py` for surfaces of any origin | A fibre that goes round the scroll lies on the front of one sheet. At a point every half millimetre: which closed winding is the nearest, along the normal of the sheet? Of all fibres together, how many millimetres lie on the winding on which most of the fibre lies, how many on another one, and how many have no surface near them? | Which number is right. Fibres along the scroll lie on the back of their sheet, between two surfaces, and are counted apart. |
| **The team's benchmark**, `benchmark_0332.py` for surfaces of any origin | The four questions with which the team measures its spiral fits of PHerc0332: 51 lines, 597 patches and 22 fibres that the fits have not been given. Its program asks the model of a fit, this one the closed windings. On the team's fit FR20 the two differ by 2 to 4 percentage points. One constant for each unrolling is taken from the training fibres. `remake_0332.py` makes the correction from the start, from the files that one can download, and asks the same. | Windings near the core and at the rim, mostly. A point half a sheet beside the right place counts as a wrong winding, so in pressed papyrus this also measures how exactly a surface runs. |
| **Links between fibres**, `../tl_links.py` | Where two traced fibres are linked: do they come close to each other, and does the one along the scroll run on the side that the link says? This asks the marks of people, not our numbers ([what came of it](LINKS.md)). | Links between two fibres that run the same way; places without a detected sheet. |
| **Marks where nobody has set one**, `held_back.py` | The numbered fibres of PHerc0332 once more. A fifth of them is held back, five times, the others play a person who counts from the core to the rim, says where a winding is missing all the way round, and then gives his fibres. Do more points of the fibres that were held back have the right number? | One scroll; a person who counts makes mistakes, these numbers hardly. |
| **Next to the neural winding models**, `rays.py`, `anchors.py --rays` | The team's spiral fit learns how many windings lie between two points from short rays, on which a neural network has counted the sheets. `tl_rays.py` writes the same kind of rays from our numbers. How often is the count between two marks of people right, for each kind of rays, at the same marks? | Anything further apart than a ray is long (3.5 mm, 10 to 30 sheets). |
| **Two unrollings side by side**, `next_to.py` | Two sets of windings of one scroll, of any origin, in the same planes: how much of the papyrus has a winding near it, how much of the windings lies on papyrus, do both follow the same sheets all the way round, and how many windings does one count more than the other between two neighbouring windings? There it asks the surface prediction and the CT for the sheet that one of them has left out. No reference is needed. | Which of the two is right. |
| **Where two results differ**, `who_is_right.py` | The same lines, but only pairs of marks one or two sheets apart between which two results count differently: with whom do the people agree? Also: marked sheets without a surface, and sheets that are counted twice. | The rim, where there are few marks. |
| **Older segments**, `old_segments.py` | 23 segments of Scroll 1, 2,100 cm² in our planes, traced sheet by sheet in 2023 and in June 2026: how much of a segment lies on one winding, followed round the core? | Whether a segment itself changes sheet: at least two of them do. They all lie in the inner half of the roll. |
| **The fibres**, `fibres.py` for surfaces of any origin | A sheet of papyrus has fibres along the winding on its inner side and along the height on its outer side. So from one winding to the next the direction of the fibres turns away and comes back exactly once. At random places the scan is read layer by layer from one winding to the next, and the test measures how strongly the fibres keep this rhythm. If a winding lies beside its sheet, leaves one out or counts one twice, it falls; left out sheets show as two swings instead of one. With several unrollings it also looks at the places where one counts a winding more than the other. It needs no reference, and no other part of TurnLinks uses the direction of the fibres by depth. | Which windings are wrong: single places are far too noisy, only means over hundreds of them say something. It needs a scan of about 10 µm or finer, and how clear the fibres are differs from scroll to scroll: on PHerc0332 there is hardly any rhythm to measure. |
| **The rhythm of the fibres**, `rhythm.py` for surfaces of any origin | The same property of the papyrus, asked the other way round: how many sheets does a winding hold? All unrollings get the same columns of the scan, 1.2 mm deep, at random places. In each of them the direction of the fibres swings once per sheet. The test measures how strongly it swings 1/3 to 3 times per winding of each unrolling. A peak at 1: one sheet per winding. Strength at 1.5 to 2: windings that hold more than one sheet. A second test asks for the windings that only one of two unrollings has: are they there? Between two windings that both have, the direction swings twice if there is one sheet more, and once if there is none. | Which windings are wrong. An unrolling with enough windings passes the first test even if many of them are wrong, so look at the second one, too. The strength depends on how clear the fibres are and on how close the sheets lie, so compare several unrollings in the same columns, and two parts of one roll. A second hump near 1/2 is there also where the count is right. On PHerc0332 the fibres are too faint for this test (strength 0.0003 at one swing, 0.0100 between marks of people on Scroll 1). |
| **Papyrus per winding**, `papyrus_per_turn.py` for surfaces of any origin, `count_check.py` for the numbers of a run | X-ray density adds up, also where no eye and no network can tell two sheets apart. So the CT above the air level is summed from one winding to the next. Much more than the mass of one sheet can mean that a sheet was lost there. This needs no reference and no writing. | Whether it was lost: sheets do not weigh the same everywhere. Between two sheets that people have marked one after the other lie 1.1 units on average inside Scroll 1, and 2 at the very rim. So this test finds places to look at, it decides nothing. |
| **Holes on purpose**, `holes.py` | Detected sheets are taken out of round holes, and the surfaces are laid through the rest. On which winding do the sheets that were taken out lie then? | Real holes are where the papyrus is worst, so there the surfaces do worse than here. |
| **Touching sheets**, `count_check.py` | The centres of two sheets that touch are 90 to 145 µm apart, too near for a third one between them. Do their numbers differ by one? | Sheets that the surface prediction has fused into one. |

Followed around the scroll, a sheet changes its number by one at a fixed line, the numbering cut. All tests undo this step first. A reference is compared only where a labelled point lies within half a sheet spacing of it.

The results of all tests are in [RESULTS.md](RESULTS.md). A result from one part of the height says nothing about the rest: numbers can be right inside a slab and still shift by a winding from one height to another.

## How good are the references?

- **Marked by people** are the 51 lines and the anchors on PHerc0332 and the lines on Scroll 1. The verified patches of Scroll 1 were partly grown by a program and then checked by people. The other references come from other automatic methods or from fits.
- **Published wraps** follow a neighbouring sheet on about 13 % of their area, as far as the surface prediction can tell. We looked at 18 such places, drawn at random, on the CT: 15 are real, 3 could not be settled. The positions are in `src/eval/data`.
- **ATLAS patches** come from another automatic method and can change sheets themselves where sheets are pressed together. `eval_patches.py` therefore also gives the result by the distance to the nearest sheet.
- **Published segments** are compared only where they lie on a detected sheet, judged by position, never by our numbers. Of the published segments of PHerc1447 four can be compared besides w058, w060 and w062 (95 to 100 % of their area lies on detected sheets). Eleven from May 2025 do not lie on detected sheets of the current scan and are left out.
- **Published results of Scroll 1** come from the team's spiral fit and use annotations. They are no hand-made truth: they give each other the same number on 75 % of their common area in windings 10-39, on 54 % in windings 40-69 and on 11 % further out.
 

## What no test here can see

- The absolute winding number: every test leaves one constant free.
- Sheets that the surface prediction misses, or shows as one where two are pressed together, except for two tests: the papyrus per winding and the fibres.
- Whether a surface is flat, complete or readable.
- Errors shared with the surface prediction. The labels are built on it, and the tests on patches and segments use it to find the sheet under a reference.

## Are the tests right?

`selftest.py` builds an exact spiral, plants errors in its numbers and checks the size that each test reports (a few minutes; it is the last part of `make test`). Right numbers give 0.00 % wrong. A quarter of the winding one number off is 20.36 % of the area and is measured as 20.40 %; a skipped winding 29.11 % and 29.11 %; two sheets given one number 10.0 % and 10.0 % of the rays between neighbouring patches; a number skipped between w058 and w060 turns their steps of 2 and 4 into 3 and 5. The team's own fit of PHerc0332, sent through our line test, gives the team's published value (88.01 %) and agrees on every line.

## Run it

```
cd src/eval
python3 patches.py CONFIG.json                  # fetches the references once
python3 score.py RUN --json wraps.json          # PHerc0139
python3 eval_0332.py score RUN --json lines.json
python3 lines0332.py RUN OUT/surfaces           # PHerc0332: the measures of the team, for numbers and for surfaces
python3 holes.py RUN                            # sheets taken out on purpose: does the field know their winding?
python3 anchors.py numbers=RUN --rays ours=RAYS --json anchors.json       # PHerc0332
python3 traced.py RUN FIBRES --give                                    # FIBRES: what VC3D exports, or a folder with files of single fibres
python3 held_back.py RUN FIBRES --json held_back.json                  # PHerc0332: a fifth of the numbered fibres held back in turn
python3 along.py RUN FIBRES ours=OUT/surfaces/windings theirs=FOLDER    # millimetres of all fibres on the right closed winding, on another one
python3 benchmark_0332.py ours=OUT/surfaces/windings theirs=FOLDER      # PHerc0332: what the team asks its spiral fits
python3 remake_0332.py PHerc0332 scrollturns=FOLDER OUT                 # scrollturns, corrected with the team's training fibres, from the start
python3 ../tl_links.py RUN FIBRES --out links.json                      # links between fibres that somebody should look at again
python3 eval_patches.py RUN --json patches.json
python3 eval_segments.py RUN --json segments.json
python3 eval_paris4.py RUN --surfaces OUT/surfaces --json paris4.json   # PHercParis4; reads 4.1 GB once for 40 mm
python3 handmade.py fetch MARKS && python3 handmade.py score CONFIG.json MARKS run=RUN surfaces=OUT/surfaces --json handmade.json   # PHercParis4
python3 handmade.py score CONFIG.json MARKS before=RUN after=RUN_WITH_MARKS --part 1:2   # only the marks that tl_marks.py --part 0:2 did not get
python3 fits.py CONFIG.json MARKS run=RUN surfaces=OUT/surfaces --json fits.json   # PHercParis4
python3 fits.py CONFIG.json MARKS surfaces=OUT/surfaces/windings --lines 9900:10900,13400:14400   # single marks by the team's rule
python3 ../tl_rays.py RUN RAYS && python3 rays.py MARKS network=team ours=RAYS --json rays.json   # PHercParis4
python3 count_check.py RUN --heights 4 --json count.json                 # numbers with the count by mass (.mas)
python3 who_is_right.py CONFIG.json MARKS ours=OUT/surfaces theirs=FOLDER --json who.json   # PHercParis4, MARKS from handmade.py fetch
python3 old_segments.py fetch SEGMENTS && python3 old_segments.py score CONFIG.json SEGMENTS surfaces=OUT/surfaces --json old.json   # PHercParis4
python3 next_to.py CONFIG.json ours=OUT/surfaces/windings theirs=FOLDER --planes 12 --json next.json --picture next.jpg
python3 fibres.py CONFIG.json ours=OUT/surfaces/windings theirs=FOLDER --between --json fibres.json --picture fibres.png
python3 rhythm.py CONFIG.json ours=OUT/surfaces/windings theirs=FOLDER --on theirs:97:136:10:97 --places 800 --json rhythm.json --picture rhythm.png
python3 papyrus_per_turn.py CONFIG.json ours=OUT/surfaces/windings theirs=FOLDER/windings --figure papyrus.png
python3 summary.py *.json                       # the results of score.py, eval_patches.py, eval_segments.py and eval_0332.py in one table
```

`RUN` is the folder of a finished solver run or an exported label file. Needs the packages of `requirements.txt`. A whole scroll takes about 1.2 GB of memory and a few minutes.
