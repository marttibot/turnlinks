# More results

The sections 5 to 9 of the [results](RESULTS.md). The terms, and what the settings were chosen with, are explained there.

## 5. PHerc0139 next to other unrollings

PHerc0139 (2.4 µm scan of January 2026, 17.7 cm high) was numbered with the settings of Scroll 1. Only the scan, the published umbilicus, and the two constants of the count by mass are new. `src/tl_weigh.py` measures them in the scan itself (air 39, one sheet 276). With this mass a slab of 5.5 mm had too many windings, by the wraps below and by the fibres. So a sheet was set to 309, 12 % more ([how it was chosen](CHOICES.md#the-mass-of-a-sheet)).
Its surface prediction is an older one than m7 (`surface-recto-2um`, February 2026). 10.5 million pieces of sheet, 130 closed windings, 13,628 cm², of these 75 % on a detected sheet. A caveat: some step costs of the method were measured on published windings of this scroll, the wraps w023 to w059 below, and the mass of a sheet was chosen on a tenth of their height.

Two others have unrolled the whole scroll without annotation: [AndreasHad](https://github.com/AndreasHad04/pherc139-unrolled) (version 1.1 of 25 December 2026: 118 windings, from the 9.4 µm scan with the team's neural winding model) and [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (release 1.1.0: 129 windings, from the surface prediction). We moved AndreasHad's windings into the 2.4 µm scan with the published transform and measured all three in the same 12 planes, evenly spread over the height, with `src/eval/next_to.py`:

| | **TurnLinks** | AndreasHad | sheetwalk | TurnLinks, "detected" |
|---|---|---|---|---|
| papyrus with a winding within 75 µm | 90.5 % | 85.9 % | 88.7 % | 71.4 % |
| windings that lie on papyrus | 69.1 % | 71.7 % | 69.9 % | 73.0 % |
| on papyrus, or at most one voxel (19 µm) beside it | 89.8 % | 92.6 % | 90.6 % | 94.1 % |
| closer than 28 µm to another winding of the same set | 0.5 % | 0.3 % | 8.7 % | 0.1 % |
| length of all windings in one plane (mean) | 7.28 m | 6.57 m | 7.28 m | 4.38 m |
| windings in one plane (mean) | 116 | 114 | 116 | 116 |

*Papyrus is every voxel above the Otsu level of the plane. A closed winding continues where no sheet was detected, so less of it lies on papyrus. "Detected" counts only the parts of our windings that rest on a detected sheet. A place chosen at random inside the roll lies on papyrus or one voxel beside it in 77 % of the cases (one plane), and the first row mostly tells how close the windings lie together.*

**Three programs, nearly the same count.** From the core to the rim TurnLinks and sheetwalk both count 3 windings more than AndreasHad, out of about 115. AndreasHad's README (27 December 2026) leaves open whether its own count is a few windings too high: on 113 lines traced by hand that run round the scroll, 182 rounds in all, its number grows by 0.10 ± 0.07 too much a round. Along one winding of AndreasHad the difference to our number stays what it is on 72 % of the points; between AndreasHad and sheetwalk it does so on 80 %.

![Difference of the two counts in one plane of PHerc0139](figures/pherc0139_difference.jpg)<br>
*AndreasHad's windings in one plane, coloured by the difference between its number and ours. A ring of one colour: both follow the same sheet all the way round. From one colour to the next we count one winding more or less.*

*Against the published wraps.* People have traced 37 neighbouring wraps of this scroll, w023 to w059, over 55 mm of its height. They are not 37 different sheets: w041 and w042 lie on one sheet over more than half of their surface, w045 and w046 nearly everywhere, and the sheet before w047 has no wrap. On 2,375 rays from the core that cross them all, they hold 33 steps from sheet to sheet (median), and 34 with the sheet that has no wrap.
From the first to the last TurnLinks counts 34 steps, AndreasHad 35 and sheetwalk 35. Along one wrap the number stays the same on 81, 82 and 81 % of its points in a plane.

*The fibres.* From one winding to the next their direction must swing exactly once ([how we measure it](#the-fibres-a-test-without-marks)). At 3,000 random places of each, read in the 2.4 µm scan, the strength of this swing is 0.050 for TurnLinks, 0.059 for AndreasHad, 0.042 for sheetwalk and 0.045 for the published wraps. A second swing, the sign of a sheet that is left out, has the strength 0.012, 0.012, 0.009 and 0.012 (all ± 0.003).

So on this scroll the three are about equally right, and by the fibres AndreasHad's windings keep to their sheets best.

## 6. The surfaces of Scroll 1

| | |
|---|---|
| closed windings | 138 |
| length of the sheet (median over the heights) | 12.1 m |
| length of the page, where every winding takes its greatest width | 13.6 m |
| surface | 19,146 cm² |
| ... on a detected sheet that has this number | 12,783 cm² |
| ... on a detected sheet with another number, overruled by the sheets around it | 635 cm² |
| ... without a detected sheet: the surface follows its neighbours | 5,727 cm² |

![The inner end of Scroll 1](figures/paris4_page.jpg)

[All windings](figures/paris4_all_turns.jpg), white where the roll is torn. The writing is the team's 3D ink prediction of 26 September 2026, read along our surfaces. We do not read, transcribe or interpret the text: until 25 June 2027 this is reserved for the teams named in the
[publication notice](https://scrollprize.org/data_browser/PHercParis4) of this scroll.

### Sheets that the published unrollings leave out

The surface prediction shows 14,148 cm² of sheet at these heights. A piece of it can lie on a winding of a result, between two neighbouring windings (then the result has left it out, or the piece is a layer that has split off), or elsewhere:

| | on a surface | left out between two windings | at the edge, or too near to one winding |
|---|---|---|---|
| TurnLinks | 95 % | **183 cm²** | 553 cm² |
| newest published fit | 87 % | 842 cm² | 966 cm² |
| July 2026 | 89 % | 1,038 cm² | 563 cm² |

This measure favours TurnLinks, because TurnLinks is made from the same prediction. The marks of people point the same way, but less strongly: 27, 111 and 82 of 2,229 marked sheets have no surface ([above](RESULTS.md#where-two-results-count-differently)). Of what the newest fit leaves out 93 % lie on our surfaces, of what July leaves out 91 %. Both together miss 163 cm².

![A sheet that neither the newest fit nor July has](figures/scroll1_left_out.jpg)<br>
*Our winding 33 near the rim, 22 mm from the core. (All older segments of the team lie within 12 mm of it.) Inside the red line, 4.2 cm² in this picture, neither the newest fit nor the July segments have a surface on this sheet. Left and right: the sheets beside it, on which both have one. All three pictures show the same place, at the same scale. Below: the scan, read along the sheet and drawn straight. In its right half the three sheets lie apart, with air between them. The writing is the team's 3D ink prediction, read in the same way on all three. We chose this place because its writing and the scan are clear.*

**The places.** [left_out_scroll1.csv](left_out_scroll1.csv) lists 607 places of 0.25 cm² or more, 576 cm² together, where our surface follows a detected sheet between two neighbouring windings of the newest fit and at least 58 µm away from every one of them. Every row holds our winding, coordinates in the 2.4 µm scan, the windings of the fit and of July on both sides, our trust estimate, and how much of the place July leaves out, too (more than half of it at 86 places). [left_out_scroll1.json](left_out_scroll1.json) holds the same places as 3,648 winding constraints in the point format of VC3D: every 5 mm one point on the sheet that is left out, and one each on the sheet inside and outside of it, in voxels of 9.6 µm like the team's own marks. With it one can jump to each place in VC3D, and the spiral fit can take them as relative windings. (We have not tried this in a fit.) [Our page](https://marttibot.github.io/turnlinks/scroll1/#1962,lines) draws the outlines on the unrolled scroll (button "Show: what the newest published fit leaves out").
Small places counted, the newest fit leaves out 1,338 cm² of our surface in this way, July 1,280 cm², and both together 258 cm². (This is more than in the table, which asks for a distance of 77 µm from both windings.) The sheets themselves are in the [data](DATA.md), and `src/left_out.py` makes such a list for any other unrolling.

**How good is this list?** Not every place holds a sheet of its own: where a sheet has split into its two layers, TurnLinks can give each of them a winding. An AI agent that had not seen our programs checked the first version of the list (613 places) with programs of its own:

- At 63 of the places people themselves have set marks on the very sheet that the newest fit leaves out (98 marks).
- At 44 places the marks run across, so that the count can be compared. TurnLinks counts as the marks do at 37 of them. The other 7 have a trust estimate of 84 to 88 %; at the 21 places with 89 % or more all agree.
- The place of the picture above clearly holds a sheet of its own. Then it looked at 20 random places one by one in the scan. 9 clearly hold a sheet of its own, 6 are unclear, and 5 are wrong. In three of these the sheet is real, but the winding of the fit that belongs to it runs beside it in the air. In one a thin layer has peeled off its sheet, and in one TurnLinks itself goes over to the next sheet.
- About three quarters of the area is additional sheet, if our windings are right. The rest is counted twice, because a winding of the fit runs midway between two sheets, or the fit has the right number of windings there and they run beside the sheets.
- At the edge of a place it is mostly the published winding that goes over to another sheet, but in about one of four cases it is ours.
- Older published segments lie on the sheet at 15 of the 36 places that they meet, and so does the version of June 2026 at some places (on the sheet of the picture above it has a winding on a third of the area inside the red line).

So a place in this list is a place to look at, not a proven mistake of the fit. At the rim there are hardly any marks, and fewer of our additional windings are right there ([below](#who-is-right-at-the-rim)).

**On the papyrus.** In 12 planes, evenly spread over the height (`src/eval/next_to.py`; papyrus is every voxel of the CT above the Otsu level of the plane):

| | TurnLinks | TurnLinks, "detected" | newest published fit | July 2026 |
|---|---|---|---|---|
| papyrus with a winding within 75 µm | 90.7 % | 70.3 % | 84.1 % | 82.7 % |
| windings that lie on papyrus | 71.4 % | 70.8 % | 55.9 % | 57.2 % |
| on papyrus, or at most one voxel (19 µm) beside it | 90.8 % | 91.9 % | 73.6 % | 74.6 % |
| closer than 28 µm to another winding of the same set | 0.8 % | 0.1 % | 2.0 % | 2.7 % |
| length of all windings in one plane (mean) | 12.1 m | 7.6 m | 12.2 m | 11.6 m |
| windings in one plane (mean) | 131 | 131 | 126 | 120 |

*"Detected" counts only the parts of our windings that rest on a detected sheet. July was measured in 12 planes of its own.*

This says little about the right winding. A place chosen at random inside the roll lies on papyrus or one voxel beside it in 80 to 86 % of the cases (two planes). The published results come out lower because their windings also run through torn places, which our files leave out; ours come out higher because every winding is moved onto the detected sheet beside it. And the first row mostly tells how close the windings lie together.

### The fibres: a test without marks

A sheet of papyrus has two layers. On its inner side the fibres run along the winding, on its outer side along the height. So on the way from one winding to the next one the direction of the fibres swings away and comes back exactly once. We read the scan at 3,000 random places of each unrolling, layer by layer from one winding to the next ([fibres.py](EVALUATION.md)):

![Direction of the fibres from one winding to the next](figures/scroll1_fibres.png)

| | TurnLinks | newest published fit | July 2026 |
|---|---|---|---|
| **rhythm**: one swing from winding to winding, in step at all places | 0.031 ± 0.002 | 0.007 ± 0.002 | 0.013 ± 0.002 |
| one swing, wherever in the sheet the winding lies | 0.042 ± 0.002 | 0.026 ± 0.002 | 0.033 ± 0.002 |
| two swings instead of one, as a part of the row above | 0.26 ± 0.03 | 0.42 ± 0.05 | 0.36 ± 0.04 |

*Strength of the swing of the fibre direction (0: no swing at all), between -1 (all along the height) and +1 (all along the winding), with standard errors. A place where no two windings can be laid counts as 0 in the first row.*

The first row asks for everything at once: that a winding lies on the right side of its sheet, that no sheet is left out, and that none is counted twice. The windings of a spiral fit are smooth by design and often run off the sheet, so they are at a disadvantage here. The other two rows do not ask where in the sheet a winding lies. So the second row is the fairest one: 0.042, 0.026 and 0.033. Between neighbouring marks of people, which lie where sheets are easy to tell apart, it is 0.078. Where a sheet is left out, the direction swings twice instead of once (third row). Pairs of marks of people show how much: between marks one sheet apart the second swing is 0.19 of the first (435 pairs), between marks two sheets apart 1.87 (400 pairs).

No part of TurnLinks uses this property of the papyrus. But the surface prediction may have learned it, and all three results follow the same prediction.

**How many sheets does a winding hold?** The table above evaluates every unrolling at places of its own. A second test gives all three the same columns of the scan, 1.2 mm deep, at random places of the newest fit's own windings: 617 places on its windings 97 to 135, the outer part of the roll, and 782 on its windings 10 to 96. It asks how often the direction of the fibres swings from one winding to the next ([rhythm.py](EVALUATION.md)): once if every winding holds one sheet, more often if sheets are left out.

![How often the direction of the fibres swings from one winding to the next](figures/scroll1_rhythm.png)

*How strongly the direction of the fibres swings f times from one winding to the next, with standard errors. Broken line: between marks of people (698 places all over the roll), with the numbers that they gave. The broad hump near 1/2 is there in all curves; at least partly it comes from thick and thin sheets that follow each other.*

| Strength (x 10,000) at | TurnLinks | newest published fit | July 2026 |
|---|---|---|---|
| **one swing**, outer part | 51 ± 3 | 31 ± 2 | 41 ± 3 |
| **one swing**, inside | 36 ± 3 | 29 ± 2 | 32 ± 2 |
| **one and a half**, outer part | 7 ± 1 | 20 ± 1 | 17 ± 2 |
| **one and a half**, inside | 6 ± 1 | 7 ± 1 | 6 ± 1 |
| **two**, outer part | 2 ± 0 | 8 ± 1 | 9 ± 1 |
| **two**, inside | 1 ± 0 | 2 ± 0 | 2 ± 0 |

Inside, where the three count nearly alike, their curves are alike, too. In the outer part both published versions have nearly three times as much strength at one and a half swings as inside. So their windings lie too far apart there (133 and 145 µm, inside 126 and 129 µm): some sheets are left out, most of them near windings 108 to 118. The windings of TurnLinks lie closer (104 µm) and do not show this. **That alone does not prove them right.** Any unrolling with so many windings passes this test, even one that sets a winding every 104 µm without looking at the sheets. The test sees sheets that are left out, not sheets that are counted twice.

**Are the additional windings there?** Take two windings that both unrollings have, with one more winding of only one of them in between. If the additional winding is there, the direction swings twice on the way between the two, as it does over two steps that both have, equally far apart. If not, it swings once, as over one step that both have. In the table, a share of 1 means that all of the additional windings are there, and 0 that none is. The clarity says how strong the fibres are at these places, against those that both have: where it is low, the share is uncertain. (Where the additional winding itself lies is not used.)

| Windings that | outer part: how many | share that is there | clarity | inside: how many | share that is there | clarity |
|---|---|---|---|---|---|---|
| only TurnLinks has, not the newest fit | 3,888 | 0.95 ± 0.06 | 1.35 ± 0.15 | 2,399 | 0.77 ± 0.22 | 0.37 ± 0.12 |
| only the newest fit has, not TurnLinks | 643 | −0.23 ± 0.67 | 0.52 ± 0.23 | 1,758 | 0.29 ± 0.29 | 0.58 ± 0.18 |
| only TurnLinks has, not July 2026 | 4,201 | 0.65 ± 0.07 | 1.32 ± 0.15 | 2,513 | 0.46 ± 0.18 | 0.53 ± 0.10 |
| only July 2026 has, not TurnLinks | 394 | −1.17 ± 1.25 | 0.53 ± 0.36 | 1,245 | 0.00 ± 0.33 | 0.58 ± 0.17 |

So in the outer part most of the additional windings of TurnLinks lie on a sheet of their own, and few of those that only another unrolling has. The share is not exact: other ways to compute it, and two slabs taken alone, give 0.5 to 1, and [other witnesses](#who-is-right-at-the-rim) say less. Inside, the fibres are weak where the three count differently, and the test decides little. The surface prediction may have learned to look for fibres, and all three unrollings follow the same prediction.

An AI agent that had not written these tests tried to refute them, with programs of its own. The first result held with other windows, without weights, and at places chosen on the windings of TurnLinks or July instead. The first version of our text concluded from it that half of our additional windings are there. That did not hold: the number depended on what we compared with. The second test is the agent's idea.

**Against the two published unrollings.** One constant is free for all windings and heights together. On what share of the area do two results give the same number (in brackets: the same or one off)?

| Windings | TurnLinks and July | TurnLinks and newest fit | newest fit and July |
|---|---|---|---|
| 10-39 | 85 % (98 %) | 76 % (90 %) | 75 % (87 %) |
| 40-69 | 57 % (86 %) | 52 % (84 %) | 54 % (78 %) |
| 70-99 | 22 % (53 %) | 20 % (55 %) | 11 % (36 %) |
| 100 and further out | 0 % (2 %) | 2 % (10 %) | 11 % (39 %) |
| **all** | 30 % (49 %) | 26 % (48 %) | 26 % (51 %) |

One constant apart, the numbers of TurnLinks and of the newest fit stay within one winding of each other from winding 13 to 97, those of TurnLinks and July from 10 to 95 (medians over 12 planes). The low shares come from single windings that one of them counts more, which shifts everything outside.

Further out TurnLinks counts more: up to 12 windings more than the newest fit and 13 more than July. We went from every point of a winding of theirs, from winding 100 outward, to the nearest point of their next winding, and looked at what lies between the two:

| from one winding of theirs to the next we count | newest fit: places | a sheet is predicted between the two | sheets of papyrus between them | July: places | a sheet is predicted | sheets of papyrus |
|---|---|---|---|---|---|---|
| no winding | 5 % | 5 % | 0.5 | 2 % | 7 % | 0.6 |
| one winding, like them | 58 % | 34 % | 1.1 | 52 % | 34 % | 1.2 |
| two windings | 33 % | 70 % | 1.6 | 39 % | 64 % | 1.7 |
| three windings | 3 % | 84 % | 2.2 | 6 % | 85 % | 2.2 |

Where TurnLinks counts one winding more between two of theirs, the surface prediction shows a sheet between them at two places in three, and there is papyrus for it. (Neither of the two is an independent witness: TurnLinks is made from this prediction, and the mass is part of its count. The prediction shows something at a third of the places where all count alike, too: a sheet that has split, for example.)

### Who is right at the rim?

Beyond winding 97 (in the team's numbers) TurnLinks counts up to 12 windings more than the newest fit and up to 13 more than July. We asked four witnesses.

*Lines of people* lie between the two. 21 lines have their middle beyond winding 97. TurnLinks counts 96 steps on them where people count 93 (3 % too many). The newest fit counts 79 of the 85 that it can count (7 % too few), July 87 of 89 (2 % too few). But people mark places where the sheets can be told apart.

*The fibres.* From one winding of the newest fit to the next, at 291 places where TurnLinks counts one more, the double swing of their direction is 0.032. Where both count the same it is 0.012, and between marks of people that are two sheets apart 0.070. That is as if a third of our additional windings were there, or more: the sheets lie closer together at the rim than where people have marked them, and the closer they lie, the weaker the swing shows. The second test, with long columns of the scan, finds more of them: 0.95 ± 0.06 of our additional windings against the newest fit, and 0.65 ± 0.07 against July ([above](#the-fibres-a-test-without-marks)).

*Counting by eye.* We let two AI models (Claude, the same kind that helped to write this program) count the sheets at 100 other places, each on its own, in pictures of the scan without any lines, and did not tell them what others count there. 25 of the places lie between sheets that people have numbered in the outer half of the roll. Of these they had 21 and 23 right, and all 6 mistakes were one sheet too many. The other 75 lie at the rim, from one winding of the newest fit to the next:

| from one winding of the fit to the next TurnLinks counts | places | the two counters see no winding | one | two | three or more |
|---|---|---|---|---|---|
| no winding | 8 | 5 and 7 | 3 and 1 | 0 and 0 | 0 and 0 |
| one winding, like the fit | 25 | 1 and 0 | 19 and 24 | 5 and 1 | 0 and 0 |
| two windings | 35 | 0 and 0 | 18 and 22 | 14 and 13 | 3 and 0 |
| three windings | 7 | 0 and 0 | 2 and 3 | 4 and 3 | 1 and 1 |

(Every cell: places of the first and of the second counter.) Where TurnLinks counts one winding more, the counters see the additional sheet at 39 % of the places and none at 57 %. Where the fit has a winding and TurnLinks has none, there is mostly none.

*A small classifier* learned from 2,772 pairs of marks, one or two windings apart, to tell the two by their distance, the papyrus between them and the predicted sheets between them. It is right on 89 to 91 % of pairs that it has not seen. At the places at the rim where TurnLinks counts one winding more than the newest fit it sees two sheets at only 18 to 30 %, and where both count the same at 1 to 3 %.

So the true number lies between the two. How many of our additional windings at the rim are there? The witnesses say between a fifth (the classifier) and nearly all of them (the long columns), and we cannot say it better than that. The distances fit to this: from one winding of TurnLinks to the next it is 111 µm at the rim (median), against 135 µm up to our winding -31, where the count is right. In the scan we see both kinds of mistakes. Where a sheet has split into its two layers of fibres, TurnLinks can give each of them a winding. Where sheets are pressed together, the fit can leave some out:

![Two places at the rim, with the windings of both](figures/scroll1_rim_count.jpg)<br>
*Two places at the rim where the two count differently, 1.9 x 1.5 mm each. Above, the fit may be right, below TurnLinks. Every line is a winding (the colours only tell neighbours apart).*

*The writing does not help.* A sheet that is counted twice should show the same writing twice, so we compared the team's 3D ink prediction on neighbouring windings of ours. But the likeness depends on the distance alone: 77 to 96 µm apart it is 0.26 between sheets that people have confirmed (84 places), and 0.26, too, where people say that TurnLinks has counted one sheet twice (55 places); from 96 to 125 µm it is 0.07 and 0.06. In crushed places the ink prediction shows strokes nearly everywhere.

For reading, a winding too many costs less than one too few: a sheet is shown twice, instead of not at all.

## 7. Reading along the surfaces: PHerc1447

For most scrolls there is no 3D ink prediction, only the scan. On PHerc1447 we went the whole way ourselves: planes 5376 to 7296 of the surface level, 33 mm of the height, 103 windings, 2,544 cm².
[Reader V4](https://huggingface.co/domenicor046/reader-v4) by Domenico Russo then looked for ink in the original CT along these surfaces, on two CPU cores (`turnlinks.py page OUT --reader reader-v4`).

![Four windings of PHerc1447 as one sheet](figures/pherc1447_four_turns.jpg)

*Windings -33 to -30 as one sheet, 28 cm long. The same cracks come back on every winding, a little further each time, as they must when a broken roll is laid flat.*

The team has published three segments of this scroll with letters on them, w058, w060 and w062 (September 2026), and the picture of Reader V4 on each of them (November 2026). Where these segments and our surfaces lie on the same sheet, both show the same letters:

![The same letters on the published segments and on our surfaces](figures/pherc1447_same_letters.jpg)

*Left: published segment, published ink picture. Right: the same places on our surfaces, read by us. In these windows the two pictures agree with a correlation of 0.82, 0.78 and 0.82. White: no published segment lies there (it is more than 0.1 mm away from our surface). We show only what the segments show.*

| | shared area | how alike the two ink pictures are (correlation) | strongest published strokes that are among our strongest |
|---|---|---|---|
| w058, on our windings around -32 | 20 cm² | 0.62 | 71 % |
| w060, on our windings around -30 | 15 cm² | 0.67 | 77 % |
| w062, on our windings around -28 | 22 cm² | 0.60 | 66 % |

*Correlation of the pictures at 0.05 mm per pixel. For comparison: the same segment, read by us from the scan, agrees with its published picture with 0.96.*

The eight windings around these segments, 188 cm² of sheet, were read in 3,727 tiles, about one hour on two free cores.

We show only places that the team has shown before. What else can be read on our surfaces belongs to the prizes for reading, and we keep it for the Vesuvius Challenge team.

## 8. More scrolls

![Cross-sections of eight scrolls](figures/all_scrolls.jpg)<br>
*One plane each of eight scrolls, numbered without annotation. Every line is a piece of detected sheet, half a millimetre long, and its colour is its winding, from the core (violet) to the rim (red). A sheet that is followed correctly keeps its colour all the way round. PHerc0813 and PHerc0826 have pressed parts: the wide patches of one colour there are wrong. PHerc0257, 0813 and 1218 are counted with a public spacing field, the output of a neural network; the others are not.*

**All 13 scrolls of the 2027 Grand Prize**, 9 mm of each, tested with the same patches and next to the windings of sheetwalk: [PRIZE_SCROLLS.md](PRIZE_SCROLLS.md). The runs in this section are older. PHerc0257, 0813 and 1218 were numbered here with `RHO` = 1.05; since 29 December their configurations have a higher value ([why](PRIZE_SCROLLS.md#the-setting-that-was-wrong)).

| Scroll | height | closed windings | length of the sheet | surface | on a detected sheet | reference patches (ATLAS): area on one winding |
|---|---|---|---|---|---|---|
| Scroll 1 (PHercParis4), planes 1536 to 9120 | 145 mm | 138 | 12.1 m | 19,146 cm² | 70 % | - |
| PHerc0139 | 177 mm | 130 | 7.0 m | 13,628 cm² | 75 % | - |
| PHerc0332 | 74 mm | 75 | 2.5 m | 1,783 cm² | 81 % | 99.3 % (97 patches) |
| PHerc1447 | 146 mm | 108 | 6.2 m | 10,319 cm² | 79 % | 98.1 % (4,557 patches) |

All windings are closed. "On a detected sheet" is the part of their area where the surface prediction shows a sheet at this place; elsewhere the surface follows its neighbours. The files mark both (`support.tif`).
The number of windings counts every surface, including small remnants at the rim: 6 of Scroll 1, 8 of PHerc0139 and 13 of PHerc0332 are smaller than 5 cm².


**Does a patch of sheet get one number?** The ATLAS patches (Samir Lerognon) are small pieces of single sheets, traced by another method from the same surface prediction. If the winding numbers are right, a patch lies on one winding. The published results of other methods, by the same test:

| Scroll | Result | patches | area on one winding | patches with >= 98 % on one winding |
|---|---|---|---|---|
| PHerc1447 | **TurnLinks, planes 768 to 9,216** | 4,557 | 98.1 % | 79.8 % |
| | HercUnwrap (November), 4.3 windings near the core, 772 cm² | 218 | 96.2 % | 62.8 % |
| PHerc1218 | **TurnLinks, whole scroll** | 1,183 | 91.7 % | 43.0 % |
| | the team's spiral fit, run by Jake-vc ([First Light](https://huggingface.co/datasets/Jake-vc/first-light-pherc1218)) with tracks and normals; 25 windows, their 1,162 best windings | 1,471 | 76.2 % | 18.6 % |
| PHerc0332 | **TurnLinks, whole scroll** | 97 | 99.3 % | 88.7 % |
| | FR20 | 97 | 98.0 % | 70.1 % |
| | TurnLinks, `PHerc0332_best`, with scrollturns as a strong witness and the fibres | 97 | 95.9 % | 54.6 % |
| PHerc0813 | **TurnLinks, planes 827 to 8,496** | 665 | 90.6 % | 40.9 % |
| PHerc0826 | **TurnLinks, whole scroll** | 656 | 91.9 % | 51.1 % |
| PHerc0257 | **TurnLinks, whole scroll** | 310 | 86.8 % | 29.4 % |

Two linked patches of one surface, some millimetres apart, should carry the same number too: 98.4 % on PHerc1447 (6,722 pairs; HercUnwrap 79.7 % of 143), 78.3 % on PHerc1218, where the spiral fits are better (79 to 100 %, depending on the window).
Two patches on top of each other must not: 9 of 22,783 pairs share a number on PHerc1447, 43 of 1,193 on PHerc0813.

Where it fails: PHerc1447 is crushed beyond plane 10,000. In an earlier run two published segments there had only 4.5 and 5.1 % of their area on the right number, so the present run ends at plane 9,216. PHerc0813 has a pressed part at one side where one number covers many sheets, and so has PHerc0826.

### Four whole scrolls

[![Cuts through four scrolls with every winding, and the same papyrus as one sheet each](figures/scrolls.jpg)](https://marttibot.github.io/turnlinks-data/)<br>
*The four scrolls beside Scroll 1 in which the team's annotators trace fibres. Left: a cut through the roll, every winding in its colour, thin where no sheet was detected. Right: the same papyrus as one sheet, from the outermost scraps at the upper left to the core, all at one scale. Dark spots in the sheet: no sheet was detected there. Each of them [as a sheet to scroll along, and as a roll that opens](https://marttibot.github.io/turnlinks-data/).*

| | windings | surface | on a detected sheet | other unrolling as a witness | fibres traced there | sheet switches along them, TurnLinks by itself | in the corrected result | which was given of these fibres |
|---|---|---|---|---|---|---|---|---|
| PHerc0332 | 74 | 1,897 cm² | 72 % | scrollturns | 306, 15 m | 113 | **0** | all, and the winding numbers that the team has given to 194 of them |
| PHerc0139 | 118 | 12,494 cm² | 80 % | VOLUTA | 908, 53 m | 789 | **4** | all |
| PHerc1451 | 85 | 4,555 cm² | 79 % | VOLUTA | 759, 31 m | 428 | **1** | all |
| PHercMANB | 79 | 5,870 cm² | 72 % | none | 421, 18 m | 144 | **1** | all |

These are the files `PHerc..._best`. Every scroll was numbered without annotation first, and then solved with the fibres and the links between them. In three of them another published unrolling had a say, too. The files are described [here](DATA.md). The switches that are left say how well the numbers follow the fibres that they were given, not how right they are elsewhere: [fibres do not help away from their own line](RESULTS.md#do-fibres-help-away-from-their-own-line). Every surface counts as a winding here, including small remnants at the rim and in the core: PHercMANB has 61 windings of the sheet and 18 such remnants.

What has broken out of a roll is missing once in every winding. So the same gap recurs in the sheet, one circumference further in and a little smaller each time. That is what you should see, but it is not a strict test: where the number slips to the next sheet, the outline of a gap changes only a little. For the numbers themselves see the table, and the tests with marks that were [not given](RESULTS.md#with-the-marks-of-people).

### PHerc. MANB as one sheet

[![PHerc. MANB: a cut with all windings, and the whole sheet](figures/manb.jpg)](https://marttibot.github.io/turnlinks-data/manb/)<br>
*On the [data page](https://scrollprize.org/data_browser/PHercMANB) of the Vesuvius Challenge this scroll stands at "Scanned", with 0 segments; [sheetwalk](https://github.com/musicowololo-source/sheetwalk) has published windings of it since. These are the windings -12 to 48 of `PHercMANB_best`, 5,818 cm², 28 % of it on no detected sheet (pale on [the page](https://marttibot.github.io/turnlinks-data/manb/)). The other 18 windings in the files hold only scraps at the rim and in the core, 52 cm² in all. The roll was numbered without annotation (144 sheet switches along the fibres of the annotators) and then solved with these fibres and the links between them (1 sheet switches left; they were given, so this is no test). The surfaces took 31 minutes, laying them flat and reading the scan along them 45 minutes more, on two CPU cores.*

![Four windings of PHerc. MANB laid flat, 39 cm of papyrus](figures/manb_close.jpg)<br>
*Windings 24 to 27 from nearer by: 39 x 16 cm, with every fibre of the papyrus. Dark: the surface has left the sheet there. No ink is shown.*

## 9. Which way does it turn?

Following the sheet outward, you go round the core either clockwise or counter-clockwise (x to the right, y down). A surface with the wrong sense has to leave its sheet twice in every revolution, and no local view shows it.

**PHerc1447 turns counter-clockwise, we think.** The evidence, the strongest first:

1. At z 14460 (level 0) the core is open, and the innermost sheet can be followed by eye from its free inner end over one and a half windings. After one winding it passes under its own beginning, one sheet further out.

   ![The innermost sheet of PHerc1447](figures/pherc1447_direction_z14460.png)

   [The place that decides, at six heights](figures/pherc1447_direction_detail.png): the sheet runs on under the free end without a break.
2. A second look by an AI model that did not know our answer found the same at four places along the scroll.
3. The open-data catalogue says the same: right-handed, z runs from top to bottom.
4. Our cost is lower with this sense in 5 of 6 blocks along the scroll, and by 0.35 % in their sum. Alone this would be weak; the program calls it "not decided", because one block disagrees.

The three published segments w058, w060 and w062 of this scroll (September 2026) and the HercUnwrap surface (November) go round the other way: the end of each winding lies one sheet outside its beginning, going clockwise. So one of us has it the wrong way round. (On 31 December [turnfield](https://github.com/CarlQLange/vesuvius-turnfield), an independent project, wrote that its own check agrees with ours.) If it is not us, it would explain why 18 to 29 % of the area of w058, w060 and w062 lies on detected sheets,
and 95 to 100 % of the four other published segments of the same scan that can be compared; eleven of May 2025 lie on no detected sheet and are left out ([EVALUATION.md](EVALUATION.md)). The segments show letters, and where they lie on detected sheets our numbers differ by 2 and 2 between them, as their names say. We would be glad if somebody looked at the place in the core with fresh eyes.

The same question for all 13 Grand Prize scrolls, answered by eye and with pictures: [DIRECTIONS.md](DIRECTIONS.md).

`turnlinks.py sense OUT --curve` makes test 4 for any scroll. It numbers six blocks along the scroll with every sense from -3 to +3 (on Scroll 1 they lie between planes 6,240 and 8,184). Where whole windings are well connected, the right sense is far cheaper, and the curve also says how firmly whole windings close:

| Scroll | sense | blocks for it | cheaper than the other sense by | lowest cost of the sum at |
|---|---|---|---|---|
| PHerc0332 | counter-clockwise | 6 of 6 | 8.25 % | -1 |
| PHercParis4 | clockwise | 6 of 6 | 3.75 % | +1 |
| PHerc1447 | counter-clockwise | 5 of 6 | 0.35 % | -1 |
| PHerc0826 | counter-clockwise | 2 of 6 | -0.03 % | not decided |
| PHerc0813 | clockwise | 4 of 6 | 0.20 % | not decided |
| PHerc1218 | clockwise | 4 of 7 | 0.02 % | not decided |

When the program cannot decide, the sense has to come from somebody's eye or from the catalogue.
