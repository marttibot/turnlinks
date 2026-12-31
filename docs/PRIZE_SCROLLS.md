# The 13 prize scrolls

The [2027 Grand Prize](https://scrollprize.org/prizes) is for unrolling one of these 13 scrolls and making it readable. TurnLinks has [a configuration](../configs) for each and runs on all 13 without human work: an AI model placed the umbilici, everything else is automatic.

- **All 13 are unrolled whole:** PHerc. 125, 191, 211, 257, 268, 358, 800, 813, 826, 1203, 1218, 1447 and 1545. Their closed windings are [ready to download](DATA.md#whole-prize-scrolls), as they lie in the scan and laid flat. Scroll along [PHerc. 125](https://marttibot.github.io/turnlinks-data/p0125/), [211](https://marttibot.github.io/turnlinks-data/p0211/), [1203](https://marttibot.github.io/turnlinks-data/p1203/) or [1545](https://marttibot.github.io/turnlinks-data/p1545/) in the browser, or roll them open.
- **All 13 are ready for live tracing from end to end:** open one in VC3D, and every fibre that you save is applied at once ([how](#trace-in-one-of-them-nothing-to-install)).

**Nobody has checked these numbers**, neither our windings nor the patches that we evaluate them on. And all of them rest on one surface prediction.

## The whole scrolls

![Whole prize scrolls, each cut across at half its height, and all its windings laid flat, from the rim to the core](figures/prize_whole_all.jpg)

*Left: a cut across the middle with all windings. Right: all of them laid flat, in rows from the rim to the core. This is the scan itself, in false colour. Dark brown: no sheet was detected there, and the surface is interpolated between its neighbours. The black wedges every four windings are seams of the drawing. No ink is shown. Scans and surface predictions: Vesuvius Challenge, CC BY-NC 4.0. [Each of them, larger](https://github.com/marttibot/turnlinks-data/tree/main/prize).*

Ten of them took 2.2 to 7.6 hours each from the public files to closed windings, on 20 to 24 CPU threads, with at most 5.1 GB of memory and no GPU, and 1.2 to 2.2 hours more with the published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) as a witness. The other three:

- **PHerc. 191** was unrolled on GitHub's own machines, free of charge, in 5.3 hours from the start to the last surface. [You can do the same in a fork](USAGE.md#a-whole-scroll-without-a-computer-of-your-own).
- **PHerc. 800,** the largest, was solved in eight parts that were then joined; its time was not kept.
- **PHerc. 268** followed on 31 December, solved in 19 parts and joined on GitHub's machines.

Together these are about 192 million pieces of detected sheet and 1,329 closed windings of at least 1 cm², 16.0 m² in all (sheetwalk's own have 16.8 m²), of which a median of 71 % lies on a detected sheet. Every scroll but PHerc. 268 and 800 was solved in one piece, to the proven minimum of the cost. (The minimum is proven, not that the numbers are right.)

**What the table measures,** on patches of sheet that neither program has made: the share of a patch that lies on one winding; how many patches that touch lie one winding apart; and how often two places 10 to 15 mm apart on a patch have the same winding ([more](#how-good-are-the-numbers)). This says whether the numbers hold together, not whether they are right.

| | closed windings (sheetwalk) | cm² (sheetwalk) | hours, and more with sheetwalk | area of a patch on one winding: sheetwalk / TurnLinks with it | touching patches one apart | the same number at 10 to 15 mm |
|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 101 (94) | 14,934 (15,136) | 4.0 + 1.9 | 87.6 / **91.5** | **96.0** / 95.2 | 77.5 / **83.7** |
| PHerc.&nbsp;191 | 106 (102) | 15,048 (15,857) | 5.3 on GitHub's machines | 85.9 / **88.7** | 92.9 / **93.6** | **71.3** / 70.8 |
| PHerc.&nbsp;211 | 86 (85) | 10,255 (11,180) | 2.6 + 2.0 | 88.8 / **92.3** | 95.3 / **96.0** | 82.1 / **86.2** |
| PHerc.&nbsp;257 | 92 (99) | 10,481 (10,973) | 7.6 in one go | 81.4 / **85.6** | 95.2 / **95.9** | **60.1** / 57.9 |
| PHerc.&nbsp;268 | 148 (160) | 16,551 (17,810) | in 19 parts on GitHub's machines, with a strong say of sheetwalk | 84.4 / **89.9** | 93.5 / **95.4** | 62.7 / **69.7** |
| PHerc.&nbsp;358 | 117 (133) | 10,977 (12,276) | 5.8 in one go | 82.9 / **88.4** | 89.4 / **91.1** | 65.4 / **74.1** |
| PHerc.&nbsp;800 | 133 (147) | 21,387 (22,391) | in eight parts | 90.6 / **92.4** | **95.8** / 95.4 | 84.7 / **85.8** |
| PHerc.&nbsp;813 | 96 (106) | 10,913 (12,211) | 7.0 in one go | 85.2 / **88.6** | 85.6 / **93.3** | **74.7** / 72.8 |
| PHerc.&nbsp;826 | 79 (69) | 7,019 (7,025) | 2.3 + 1.6 | 86.0 / **89.0** | 94.4 / **95.3** | 71.8 / **78.0** |
| PHerc.&nbsp;1203 | 92 (94) | 10,905 (11,401) | 2.2 + 1.2 | 87.1 / **90.8** | **93.3** / 92.7 | 80.1 / **84.3** |
| PHerc.&nbsp;1218 | 76 (76) | 8,811 (9,430) | 3.9 + 2.2 | 84.9 / **89.7** | **93.9** / 93.8 | 69.3 / **73.9** |
| PHerc.&nbsp;1447 | 109 (116) | 12,339 (12,366) | 5.4 in one go | 92.1 / **94.6** | **96.3** / 95.8 | 88.9 / **92.1** |
| PHerc.&nbsp;1545 | 94 (87) | 9,885 (10,412) | 2.3 + 1.3 | 86.1 / **89.6** | 94.9 / **95.3** | 70.4 / **71.6** |
| *median* |  |  |  | 86.0 / **89.7** | 94.4 / **95.3** | 71.8 / **74.1** |

*Closed windings: those with at least 1 cm², sheetwalk's counted in the same way. In %, bold: the better one. Evaluated on 172,501 patches of [sheetvote](https://github.com/samvsnvsn/sheetvote) (35,537 cm²), made by neither TurnLinks nor sheetwalk, where every unrolling in the row has a winding (82 to 92 % of the area, 67 % in PHerc. 268).*

<details>
<summary>Without a witness: six of them were also solved by TurnLinks alone</summary>

| | area of a patch on one winding: sheetwalk / TurnLinks alone | touching patches one apart | the same number at 10 to 15 mm |
|---|---|---|---|
| PHerc.&nbsp;125 | 87.6 / **90.3** | **96.0** / 93.9 | **77.5** / 77.0 |
| PHerc.&nbsp;211 | 88.8 / **92.2** | 95.3 / **96.2** | 82.1 / **86.5** |
| PHerc.&nbsp;826 | 86.0 / **88.0** | **94.4** / 93.5 | 71.8 / **75.2** |
| PHerc.&nbsp;1203 | 87.1 / **90.4** | 93.3 / **93.6** | 80.1 / **80.5** |
| PHerc.&nbsp;1218 | 84.9 / **89.6** | **93.9** / 93.5 | 69.3 / **70.6** |
| PHerc.&nbsp;1545 | 86.1 / **89.1** | 94.9 / **95.1** | **70.4** / 66.6 |

</details>

With sheetwalk as a witness, the area on one winding is larger than with sheetwalk itself in 13 of 13 scrolls and in 227 of 232 bands of 9 mm; with TurnLinks alone in 6 of 6 scrolls and in 100 of 114 bands. For touching patches both together are ahead of sheetwalk in 8 of 13 scrolls, sheetwalk in 5. Over 10 to 15 mm, both together are ahead of sheetwalk in 10 of 13 (in PHerc. 1545 [within the error](#an-independent-check)), TurnLinks alone in 4 of 6. On the patches of [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k), on which sheetwalk evaluates itself (ten scrolls with 5 cm² of them or more, 909 cm²; we have not done this for PHerc. 191, 268 and 800), the area on one winding is 92.7 % with both and 89.7 % with sheetwalk itself (medians). The other seven were solved with sheetwalk from the beginning, so there is no result of TurnLinks alone there. On the six where there is one, 90.0 % of the area lies on one winding with it and 86.6 % with sheetwalk itself (medians).

**Tracing in a whole scroll.** After a run of your own, `turnlinks.py live` opens the whole of PHerc. 211, 11 million pieces of sheet, in about a minute, with 6 GB of memory. We gave it patches of sheetvote as if somebody had traced back and forth over them. It solved 40 random patches in 0.3 seconds each (median; the slowest 17), and the 40 most torn ones in 2.1 seconds (the slowest 124, with 1.5 million pieces of sheet renumbered). Afterwards 96 % of the area of these 40 was on one winding (before: 63), and 92.7 % of that of all other patches (before: 92.6). In the browser there is nothing to run first: [trace in one of them](#trace-in-one-of-them-nothing-to-install).

**What a reader of these windings should know:**

- **Windings are missing in them.** Where the published prediction passes over a sheet, TurnLinks does, too, and so does `sheetwalk`. On 31 December [AxWraps](https://github.com/axquiles/AxWraps/blob/main/docs/results.md#turns) (axquiles), which marks the sheets in the scan with a network of its own, weighed the papyrus on straight ways through the stack. Of every 100 sheets that are there our windings count 80 in PHerc. 211, 82 in 800 and 91 in 1447, its own 105, 95 and 105; most of what we lack lies far from the axis. From the core to the rim ours have 76, 88 and 92 turns for every 100 of its own (`sheetwalk` 82, 92 and 94), and the layers of fibres in the scan [say the same](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#how-many-turns-there-are). No test on patches shows this, because a patch lies along one sheet. (On traced patches of ATLAS-15k our windings are ahead of both, [by its own account](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#turnlinks-on-the-same-scrolls): 91.2 % of the points on the right wrap, 89.5 and 81.5 %.)
- **For reading ink, sheetwalk's layout is the better one so far.** On nine windings of PHerc. 125, rows of ink stand out at 57 of 97 places on sheetwalk's windings, at 48 of 99 on ours, and at 44 of 98 on its surfaces with our numbers ([the test](RESULTS.md#and-for-the-writing), read again on 30 December after we had closed the slits that tore our windings when they were laid flat). A part of this has nothing to do with which sheet is followed: on our windings the lines come out bent, by 0.2 to 0.3 mm ([how they are laid flat](SURFACES.md#flat)).
- **PHerc. 125.** Two bites are broken out of the roll in the last third of the height, so two gaps come back in every winding of the outer two thirds. The eight outermost windings are only islands, and the ten innermost ones span only the two ends of the height. Our count and `sheetwalk`'s differ by one at most over most of the scroll (closed windings of at least 1 cm²: `sheetwalk` 94, ours 101). Between planes 17,300 and 19,200 of the scan `sheetwalk` jumps by three or more windings on 45 patches against 9 for us.
- **PHerc. 191.** The roll is folded back on itself. The dozen innermost windings exist mostly in the lower third of the height, and the ten outermost ones are torn, the last five of them gone in the upper half. On the way from the core to the rim `sheetwalk` counts three to six windings more than we do, at one height more and at another fewer; ours begin about eight windings further in, where only scraps are left (closed windings of at least 1 cm²: `sheetwalk` 102, ours 106). Nobody knows which is right, so look at the place before you trust a number. It was unrolled [on GitHub's machines](USAGE.md#a-whole-scroll-without-a-computer-of-your-own), and the three measures were taken in four parts of the height and added up, for memory's sake.
- **PHerc. 211.** Above about plane 13,000 of the scan the roll is crumpled and its core folded over (at plane 16,100 there are two centres side by side). There our count and `sheetwalk`'s differ by five to seven windings near the core, so look at the place before you trust a number. Below that the two agree from the core to about the 40th winding, and further out `sheetwalk` counts one to four more. Nobody knows which is right (closed windings of at least 1 cm²: `sheetwalk` 85, ours 86). The outermost windings are only islands.
- **PHerc. 257.** The roll is crushed into a wedge with sharp edges, and in its lower half, up to about plane 9,600 of the scan, the core and one side are crumpled. There our count and `sheetwalk`'s differ by two to five windings near the core and by three to seven near the rim; above that they mostly agree to within one in the inner third, and near the rim `sheetwalk` counts two or three more (closed windings of at least 1 cm²: `sheetwalk` 99, ours 92). Nobody knows which is right. The ten outermost windings are islands and ribbons, the same narrow gap comes back in about 25 of the outer windings between planes 9,000 and 13,500, and the ten innermost ones are missing between about planes 6,000 and 10,000. Above about plane 17,000 only an open arc remains, with no core. Where the two differ by a jump of three or more windings on one patch, it is more often `sheetwalk`'s (38 patches against 13).
- **PHerc. 268.** The most crushed of all, 83 x 69 mm across, torn, and pressed together nearly everywhere but at the rim. Only 41 % of our surface lies on a detected sheet (in the others 62 to 77 %), and our own trust is 90 or more on 7 % of it. By itself TurnLinks stays behind `sheetwalk` here ([below](#how-good-are-the-numbers)), so it gave `sheetwalk` a strong say, with a weight of 4 instead of 0.5. It was solved in 19 parts that were then joined, so here, too, the minimum is proven for the joining only. On the patches it is ahead of `sheetwalk` in all three measures and in every band of 9 mm. But there are few of them (793 cm²), and in the 9 mm that we looked at more closely nine tenths of their area lie in the outer 10 of 32 mm, so they say next to nothing about the inside. The two counts agree nowhere for long: the commonest difference holds on 5 % of the papyrus, and on the way from the core to the rim `sheetwalk` counts eight windings more than we do, or still more than that (closed windings of at least 1 cm²: `sheetwalk` 160, ours 148). Nobody knows which is right, so do not trust a number here without looking at the place.
- **PHerc. 358.** The roll is pressed flat and crumpled in places, and its ten outermost windings are only ribbons in three bands of the height. The same hole comes back in nearly every winding between about planes 7,000 and 11,000 of the scan, and in the outer half a piece is missing at the upper end. From the core to about the 35th winding our count and `sheetwalk`'s differ by two at most; from there outward `sheetwalk` counts more and more, about ten windings more at the rim (closed windings of at least 1 cm²: `sheetwalk` 133, ours 117). Nobody knows which is right, so look at the place before you trust a number in the outer half. Where the two differ by a jump of three or more windings on one patch, it is more often `sheetwalk`'s (32 patches against 9).
- **PHerc. 800.** The largest of them, and most of it is nearly whole. Its twelve or so outermost windings are islands and ribbons near the two ends of the height, and in the thirty after them a large gap comes back between about planes 12,500 and 19,000 of the scan; the ten innermost ones are torn at the same heights. From the core to about the 60th winding our count and `sheetwalk`'s mostly agree. Further out they differ by one to four windings, in one direction at one height and in the other at the next, more often with `sheetwalk` counting more (closed windings of at least 1 cm²: `sheetwalk` 147, ours 133). Nobody knows which is right, so look at the place before you trust a number in the outer half. It was solved in eight parts that were then joined, so here the minimum is proven for the joining only. The three measures were taken in four parts of the height and added up, for memory's sake.
- **PHerc. 813.** The roll is crushed over most of its height, worst between about planes 3,800 and 12,000 of the scan, where its core is folded over; near plane 6,800 a quarter of the section is a tangle in which many pieces of sheet get no number. The six outermost windings are ribbons near the upper end, the next ten have a large hole around plane 8,000, and the ten innermost ones appear only in the two ends of the height. From the core to about the 37th winding our count and `sheetwalk`'s mostly agree to within one or two; further out `sheetwalk` counts more, by five to nine windings near the rim (closed windings of at least 1 cm²: `sheetwalk` 106, ours 96). Nobody knows which is right, so look at the place before you trust a number there. Where the two differ by a jump of three or more windings on one patch, it is more often `sheetwalk`'s (44 patches against 21).
- **PHerc. 826.** The scroll reaches from about plane 1,150 to 16,900 of the scan; below that lies the support of the scan, so nothing is lost there. The ten outermost windings are torn into ribbons and islands, and the 23 innermost ones exist only in the first quarter of the height. Between planes 4,000 and 10,000 the roll is crumpled. Up to about plane 4,000 our count and `sheetwalk`'s agree; further up ours is one to four windings ahead (closed windings of at least 1 cm²: `sheetwalk` 69, ours 79). Where the two differ by a jump of three or more windings on one patch, it is more often ours between planes 3,800 and 13,400 (65 patches against 21) and more often `sheetwalk`'s above that (78 against 15).
- **PHerc. 1203.** A large piece has broken out of the roll, so the same gap comes back in every winding from the rim nearly to the core. The ten or so outermost windings are ribbons and scraps, and above plane 17,000 of the scan only an open arc remains, with no core. From the core to about the 45th winding our count and `sheetwalk`'s agree; from there on `sheetwalk` counts one more, and in the outer quarter two (closed windings of at least 1 cm²: `sheetwalk` 94, ours 92). Nobody knows which is right.
- **PHerc. 1218.** The scroll reaches from about plane 1,150 to 22,300 of the scan; at both ends lies the support of the scan, so nothing is lost there. The eight outermost windings are only islands near the upper end, the next six are full of holes, and one small hole goes through nearly every winding near plane 16,400. Around plane 8,000 the roll is crumpled and its core folded aside. Our count and `sheetwalk`'s differ by one at most over most of the scroll and by up to three near the rim (closed windings of at least 1 cm²: 76 in both). Where the two differ by a jump of three or more windings on one patch, it is mostly `sheetwalk`'s (32 patches against 9 for us).
- **PHerc. 1447.** The scroll reaches from about plane 1,150 to 23,400 of the scan; at both ends lies the support of the scan, so nothing is lost there. The outer part is torn: the thirteen outermost windings are only strips near the lower end, the next fifteen or so exist only in patches, and two holes come back in the fifteen after them. Near the lower end one side of the roll is broken off, and above about plane 18,000 the roll is folded and cracked. Our count and `sheetwalk`'s differ by two at most over most of the scroll, but by four to six and more above about plane 21,000, both near the core and near the rim, so look at the place before you trust a number there (closed windings of at least 1 cm²: `sheetwalk` 116, ours 109). Where the two differ by a jump of three or more windings on one patch, it is mostly `sheetwalk`'s (46 patches against 13).
- **PHerc. 1545.** Up to about plane 6,000 of the scan the roll is round; above that it is pressed flat, with tears at the two sharp edges that come back in every winding of the outer half. The outermost windings appear only in the round end, and the twenty innermost ones span only part of the height. In the round end `sheetwalk` is two to five windings ahead of our count, in the pressed part mostly by one or not at all. Where this changes, between planes 5,800 and 7,700, `sheetwalk` jumps by three or more windings on 42 patches against 2 for us, so the slip is most likely its own (closed windings of at least 1 cm²: `sheetwalk` 87, ours 94).

### Where two unrollings of the same scroll part

![Maps of twelve whole prize scrolls, all windings side by side, coloured by how much the counts of TurnLinks and sheetwalk differ: large areas in one colour near the core, more and more colours towards the rim](figures/prize_two_counts.png)

*Each panel is a whole scroll, unrolled: the windings of sheetwalk side by side, the core on the left, the height upward. The colour says by how many windings our count and sheetwalk's differ at this place, less the difference that is commonest in this scroll. (The narrow white stripes in PHerc. 800, 813 and 826 come from the drawing: a winding beside them is drawn over the next one there.)*

TurnLinks (with sheetwalk as a witness) and sheetwalk begin with the same detected sheets. As long as both follow their sheet, the difference of their numbers stays the same. So at every border between two colours one of them has gone over to another sheet, or both have. **No prize scroll is counted alike throughout:** the commonest difference holds on 5 % (PHerc. 268, not in the picture) to 47 % (PHerc. 800) of the papyrus. Where the colour changes from left to right, one of the two has lost a winding or counted one twice. Where it changes from one height to the next, the whole count shifts. And fine stripes, once in every winding, are a place of the circumference, such as a fold or a crack, where one of them leaves the sheet every time and comes back after it.

So these borders are where a fibre that a person traces is worth most: [trace across one](#trace-in-one-of-them-nothing-to-install), and TurnLinks solves this part of the scroll again. Which of the two is wrong at a border the maps do not say ([a blind test](#a-blind-test-in-the-scan) found no difference). [`find_switches.py --picture`](USAGE.md#where-does-your-own-unrolling-switch-sheets) draws such a map of any two unrollings; for these it took 3 to 14 minutes each on one core, with at most 5.1 GB of memory.

## 9 mm of all 13

We took 9 mm from the middle of every scroll. Going from the public files to closed windings took 5 to 17 minutes with 16 threads, and 7 to 25 with the published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) as a witness (PHerc. 268: 62 and 96). It needed at most 7.9 GB of memory. We evaluated the result on the patches of [sheetvote](https://github.com/samvsnvsn/sheetvote), made by neither TurnLinks nor sheetwalk. With the witness, 91.3 % of the area of a patch lies on one winding (median of the 13; 81.6 to 96.7 %), against 89.9 % for TurnLinks alone and 85.5 % for sheetwalk itself. Two places 10 to 15 mm apart on one patch have the same number in 71 % of the cases with TurnLinks alone, in 75 % with sheetwalk, and in 82 % with both together. A solved slab loads in 1 to 13 seconds. A new mark is solved in 26 ms at a random patch, and in 92 ms where the numbers are torn (medians; the slowest took 39.6 s).

![The middle slice of all 13 slabs, every piece of sheet in the colour of its winding](figures/prize_scrolls.jpg)

*The middle plane of every slab, all at the same scale, with sheetwalk as a witness. Every line is a piece of detected sheet in the colour of its winding: ten windings in one colour, the next ten in another. So a border between two colours follows one sheet, once round the scroll. Where it breaks off or jumps, a winding has been lost or counted twice. The numbers count all closed windings of a slab, including small fragments at the rim and in the core. Scans and surface predictions: Vesuvius Challenge, CC BY-NC 4.0.*

## How good are the numbers?

| | closed windings, with sheetwalk (its own) | **area on one winding**, %: TurnLinks alone | with sheetwalk | sheetwalk itself | **touching patches one winding apart**, %: TurnLinks alone | with sheetwalk | sheetwalk itself | **the same number at 10 to 15 mm**, %: alone | with | sheetwalk |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 86 (94) | 93.4 | **93.7** | 90.1 | 94.5 | 95.8 | **96.2** | 92 | 91 | 88 |
| PHerc.&nbsp;191 | 99 (91) | 84.1 | **85.7** | 80.3 | 93.1 | **94.2** | 91.1 | 44 | 49 | 48 |
| PHerc.&nbsp;211 | 79 (80) | 92.2 | **92.9** | 86.8 | **95.9** | 94.6 | 94.0 | 84 | 86 | 77 |
| PHerc.&nbsp;257 | 88 (86) | **81.6** | **81.6** | 70.8 | 94.7 | **95.1** | 90.4 | 19 | 20 | 24 |
| PHerc.&nbsp;268 | 182 (156) | 84.1 | 85.5 | **86.1** | 87.9 | 89.0 | **92.5** | 41 | 49 | 55 |
| PHerc.&nbsp;358 | 116 (131) | **83.6** | 83.5 | 77.2 | **91.5** | 89.8 | 86.2 | 58 | 55 | 44 |
| PHerc.&nbsp;800 | 125 (122) | 92.8 | **93.0** | 86.4 | 92.5 | 94.1 | **94.5** | 84 | 86 | 79 |
| PHerc.&nbsp;813 | 80 (85) | 87.4 | **89.1** | 87.3 | **90.8** | 87.8 | 90.3 | 56 | 82 | 75 |
| PHerc.&nbsp;826 | 61 (58) | 87.0 | **88.3** | 84.0 | **92.1** | 91.1 | 92.0 | 60 | 71 | 59 |
| PHerc.&nbsp;1203 | 93 (87) | 89.9 | **91.6** | 85.2 | 93.0 | **93.8** | 92.0 | 71 | 82 | 78 |
| PHerc.&nbsp;1218 | 71 (71) | 91.9 | **92.1** | 85.5 | 92.5 | 94.8 | **95.7** | 74 | 74 | 72 |
| PHerc.&nbsp;1447 | 101 (100) | **96.8** | 96.7 | 94.7 | **96.9** | 96.4 | 96.8 | 94 | 95 | 93 |
| PHerc.&nbsp;1545 | 64 (67) | **91.4** | 91.3 | 82.6 | **94.7** | 94.4 | 92.7 | 90 | 85 | 84 |
| *median* | | 89.9 | 91.3 | 85.5 | 93.0 | 94.2 | 92.5 | 71 | 82 | 75 |

*Bold: the best of the three.*

- **Area on one winding.** All of a patch should have the same number, because it is a piece of one sheet. This is the area on the most common number of each patch, summed over all patches, as a share of their whole area. It says whether the numbers hold together, not whether they are right: one number for everything would score 100 %. And the same patches, moved by 0.1 to 0.6 mm, still score 53 to 66 %.
- **Touching patches** are the complementary test. The two patches lie 86 to 144 µm apart, from centre to centre. There is no room for a third sheet between them, so their numbers should differ by one. The same number means that a winding was lost there, a difference of two or more that one was added.

On these patches the area on one winding is larger with TurnLinks alone than with sheetwalk in 12 of 13 scrolls (in PHerc. 813 by 0.1 points only; not in 268), and with both together in 12 of 13 (not in PHerc. 268). For touching patches TurnLinks alone is ahead of sheetwalk in 9 of 13 (not in PHerc. 125, 268, 800 and 1218), both together in 6 of 13 (not in PHerc. 125, 268, 800, 813, 826, 1218 and 1447); over 10 to 15 mm it is 8 of 13 (not in PHerc. 191, 257, 268, 813 and 1203) and 11 of 13 (not in PHerc. 257 and 268). Adding sheetwalk as a witness changes the area by a median of +0.3 points, the touching patches by +0.4, and the places 10 to 15 mm apart by +1.4 (from the numbers before rounding). Differences in the area that may be due to chance: both together in PHerc. 268.

These tests show no more than that. Along the fibres that people have traced in other scrolls, TurnLinks alone slips to the next sheet more often than sheetwalk ([the test](RESULTS.md#fibres-that-people-trace)), and for these 13 no such fibres have been published. Nor can a patch say how many windings there are from the core to the rim: in PHerc. 125 we count 86 and sheetwalk 94, in PHerc. 358 it is 116 and 131, in PHerc. 268 it is 182 and 156, and nobody knows which is right.

### An independent check

Another AI agent (Claude, too), which had written none of our programs, made its own from the definitions above and asked four of the whole scrolls again: 19.8 million places on 54,213 patches of sheetvote. TurnLinks with sheetwalk as a witness / sheetwalk itself, in %; bold is ahead, and nothing is bold where the 95 % interval of the difference includes zero:

| | PHerc. 125 | PHerc. 211 | PHerc. 1203 | PHerc. 1545 |
|---|---:|---:|---:|---:|
| area of a patch on one winding | **93.1** / 89.6 | **93.9** / 90.9 | **92.7** / 89.4 | **91.6** / 88.5 |
| the same, every hole counted as wrong | **87.6** / 84.2 | **86.6** / 84.8 | **86.3** / 83.7 | **83.4** / 80.0 |
| the same as the first row, if either of two windings within 63 µm may be the right one | **94.0** / 91.7 | **94.6** / 93.3 | **93.8** / 92.1 | **92.5** / 90.9 |
| touching patches one apart | 95.6 / **96.2** | **96.1** / 95.6 | 93.0 / **93.4** | **96.0** / 95.2 |
| the same number at 10 to 15 mm | **85.1** / 79.1 | **87.3** / 83.6 | **85.7** / 81.9 | 73.1 / 72.2 |

- **It confirms the order of the table above.** Its first row is about 2 points higher for both, because it takes only a winding within 63 µm of the place itself and leaves out the edges of the patches, where `by_patches.py` also looks a little further.
- **Part of our lead in the first row comes from asking only the nearest winding.** At 6 to 8 % of the places sheetwalk has two of its windings within 63 µm, TurnLinks at 3 to 5 %. That is what the third row corrects for.
- **sheetwalk knew better where to trust itself.** On the surest half of the places, by each one's own confidence, it was ahead by 1 to 2.4 points in all four scrolls. So we have a [new estimate of trust](SURFACES.md#what-it-writes) since; with it the order is reversed, in the same measure.
- It also found that the areas of our first windings were too large, and that the first repair had lost good sheet ([what was wrong](SURFACES.md#how-it-works)). The files are made again since.

### A third unrolling, from another network

TurnLinks, sheetwalk and the patches of sheetvote all begin with one surface prediction, so where it is wrong they may be wrong together. On 29 and 30 December SuperOptimizer published [max-unroll](https://dl.ash2txt.org/community-uploads/forrest/) of all 13 scrolls, which follows the papyrus with another network, the team's Winding Surface Model v3. We asked its sheets about the 13 whole scrolls:

| | area of a sheet of **max-unroll** on one winding: TurnLinks / sheetwalk (difference, 95 % interval) |
|---|---|
| PHerc.&nbsp;125 | **66.2** / 62.7 (+3.5; +3.1 to +3.9) |
| PHerc.&nbsp;191 | 49.2 / **50.4** (−1.1; −1.5 to −0.8) |
| PHerc.&nbsp;211 | **47.4** / 46.1 (+1.4; +0.8 to +2.0) |
| PHerc.&nbsp;257 | **45.4** / 43.3 (+2.0; +1.6 to +2.4) |
| PHerc.&nbsp;268 | **31.6** / 28.4 (+3.2; +3.0 to +3.4) |
| PHerc.&nbsp;358 | **50.7** / 47.8 (+2.9; +2.4 to +3.4) |
| PHerc.&nbsp;800 | 66.2 / **67.2** (−1.0; −1.2 to −0.7) |
| PHerc.&nbsp;813 | **57.7** / 56.8 (+0.9; +0.5 to +1.3) |
| PHerc.&nbsp;826 | **64.8** / 63.5 (+1.3; +0.7 to +1.9) |
| PHerc.&nbsp;1203 | **62.7** / 60.7 (+2.0; +1.6 to +2.4) |
| PHerc.&nbsp;1218 | **49.9** / 47.2 (+2.7; +2.2 to +3.1) |
| PHerc.&nbsp;1447 | 61.8 / 61.7 (+0.0; −0.3 to +0.4) |
| PHerc.&nbsp;1545 | **57.9** / 56.6 (+1.3; +0.8 to +1.8) |
| *median* | **57.7** / 56.6 |

*In %, where both have a winding. TurnLinks: with sheetwalk as a witness, as in the table above. The sheets of max-unroll are its strips where it grades them as trusted or most likely, in 77,152 tiles of up to 20 x 20 mm (152,799 cm²). Where a strip lies in a new reconstruction of 23 December, it was first led back into the volume of the others. ([The program](../src/eval/max_unroll.py); max-unroll's own windings may not be passed on, so only what was measured on them is here.)*

**Our lead over sheetwalk does not come from the prediction that both share.** The sheets of another network, too, lie more on one winding with TurnLinks than with sheetwalk, in ten of 13 scrolls, by 0.9 to 3.5 points; in PHerc. 191 and 800 it is the other way round, by 1.1 and 1.0; in PHerc. 1447 they are level. (These numbers are lower than on the patches of sheetvote, because the tiles are far larger, and max-unroll changes sheets within them, too.)

**And max-unroll itself?** On the patches of sheetvote, the measure of the table further up, it holds together a little better than TurnLinks along a sheet, clearly better over 10 to 15 mm, and worse from sheet to sheet:

| | area of a patch on one winding: TurnLinks / max-unroll / sheetwalk | touching patches one apart | the same number at 10 to 15 mm |
|---|---|---|---|
| PHerc.&nbsp;125 | 92.1 / **92.5** / 88.3 | 95.4 / 94.7 / **96.0** | 84.4 / **87.3** / 78.7 |
| PHerc.&nbsp;191 | 89.4 / **90.1** / 86.6 | **93.4** / 93.0 / 92.4 | 73.0 / **75.4** / 72.6 |
| PHerc.&nbsp;211 | **92.5** / 90.3 / 89.0 | **95.9** / 92.2 / 95.4 | **83.9** / 83.7 / 79.9 |
| PHerc.&nbsp;257 | 87.6 / **89.1** / 83.2 | **96.1** / 90.5 / 94.7 | 59.1 / **72.5** / 61.2 |
| PHerc.&nbsp;268 | **91.3** / 90.6 / 86.1 | **95.4** / 93.4 / 93.4 | 72.7 / **73.5** / 66.6 |
| PHerc.&nbsp;358 | **88.8** / 88.1 / 83.2 | **90.9** / 89.3 / 88.7 | 73.8 / **75.0** / 65.1 |
| PHerc.&nbsp;800 | 92.8 / **93.6** / 91.0 | 95.5 / 94.2 / **95.9** | 86.8 / **90.9** / 85.5 |
| PHerc.&nbsp;813 | 90.0 / **91.6** / 86.3 | **93.0** / 91.9 / 85.9 | 74.1 / **84.1** / 75.9 |
| PHerc.&nbsp;826 | 89.7 / **91.5** / 86.5 | **94.9** / 93.2 / 94.0 | 78.4 / **81.9** / 71.7 |
| PHerc.&nbsp;1203 | 91.5 / **91.6** / 88.0 | 92.8 / 93.1 / **93.4** | 82.6 / **83.9** / 78.2 |
| PHerc.&nbsp;1218 | **89.8** / 86.7 / 85.1 | 93.8 / 91.6 / **93.9** | **72.8** / 65.8 / 69.3 |
| PHerc.&nbsp;1447 | **94.8** / 93.8 / 92.2 | 95.8 / 92.8 / **96.3** | **91.4** / 91.1 / 87.7 |
| PHerc.&nbsp;1545 | 90.3 / **90.6** / 86.8 | **95.2** / 93.8 / 94.8 | 73.3 / **76.9** / 72.3 |
| *median* | 90.3 / **90.6** / 86.6 | **95.2** / 93.0 / 94.0 | 74.1 / **81.9** / 72.6 |

*In %, where all three have a winding (61 to 88 % of the area; 186,040 patches, 35,445 cm²; measured in four parts of the height, so a patch that crosses a border between two of them counts twice). Bold: the best of the three. TurnLinks: with sheetwalk as a witness, as published. max-unroll: its author's own windings, without the points that it calls bridged.*

**Along a sheet max-unroll is ahead, from sheet to sheet TurnLinks.** A patch lies on one winding of max-unroll with 90.6 % of its area (median), on one of ours with 90.3 %. It is ahead in eight of 13 scrolls, by 0.7 points or more in PHerc. 191, 257, 800, 813 and 826; we are in five, by a point or more in PHerc. 211, 1218 and 1447. Over 10 to 15 mm its lead is larger: 81.9 to 74.1 %, ahead in ten. Touching patches are one winding apart more often with us than with max-unroll, in twelve of 13 (95.2 to 93.0 %); sheetwalk reaches 94.0 % and is ahead of both in five. So these unrollings come from two networks that know nothing of each other, and each is good at something else. Where they part is where somebody should look first.

*How its windings were cut: on 30 December max-unroll was one long strip, and we cut it into windings ourselves, round our centre line. Since 31 December its author offers it cut round a centre line of its own (`wraps/`), and that is what the table shows, every third point. With the same strip the two ways differ by 0.7 points at most, but for touching patches in PHerc. 257 (90.5 % as its author has cut it, 94.8 % as we had) and PHerc. 813 (91.9 and 93.5 %).*

### With max-unroll as a witness?

If it is good at something else, does it help to listen to it? Three of the scrolls, those whose pieces were still stored, were solved again from the same pieces and links, only the witness was another one. (In all three max-unroll had been ahead of us along a sheet.) [The plan](https://github.com/marttibot/turnlinks/blob/339ffc04941c5a072939bd2940d49dd03f8ccb65/.github/second.md) was online before the runs.

| Witness, and its weight | PHerc.&nbsp;191 | PHerc.&nbsp;826 | PHerc.&nbsp;1545 |
|---|---|---|---|
| sheetwalk, 0.5: as published | 89.6 / 93.3 / 73.2 | 89.9 / 95.0 / 78.6 | 90.4 / 95.4 / 73.5 |
| **max-unroll, 0.5: what we had asked** | 89.8 / 94.7 / 71.1 | 90.4 / 94.0 / 79.4 | 90.7 / 95.9 / 71.3 |
| both, 0.5 each | 90.5 / 94.2 / 76.3 | 90.9 / 95.0 / 81.5 | 90.8 / 95.8 / 71.6 |
| max-unroll, 4 | 90.3 / 95.7 / 75.0 | 90.5 / 94.5 / 80.0 | 90.8 / 96.2 / 77.0 |
| *max-unroll itself* | 90.3 / 93.0 / 75.6 | 91.4 / 93.3 / 81.3 | 90.7 / 94.5 / 77.0 |
| *sheetwalk itself* | 86.7 / 92.3 / 72.7 | 86.6 / 94.0 / 71.8 | 86.9 / 94.7 / 72.5 |

*In %: area of a patch on one winding / touching patches one winding apart / the same number at 10 to 15 mm. The 38,841 patches of these scrolls (7,210 cm²), where all six have a winding. All runs were solved to the proven minimum. max-unroll: as we had cut it into windings on 30 December.*

**It helps a little.** In place of sheetwalk it adds 0.2 to 0.5 points on one winding; we had expected about 1. Over 10 to 15 mm two of the three scrolls lost by it. With both, or with a weight of 4, it is 0.4 to 1.0 points on one winding, and over distance more in five of six runs. From sheet to sheet that is ahead of max-unroll itself in all three scrolls; along a sheet it is as good in two of them, and in PHerc. 826 max-unroll itself stays 0.9 points ahead, over distance 1.3. So today we would give it a weight of 4. These windings are not in our data: max-unroll's may be used, but not passed on. [`turnlinks.py witness`](USAGE.md#other-unrollings-as-witnesses) takes any unrolling that you have.

### A blind test in the scan

Patches say whether numbers hold together, not who follows the papyrus. So we asked the scan itself, at the places where TurnLinks (with sheetwalk as a witness) and sheetwalk part: which one keeps to its sheet? We drew 120 such places at random in PHerc. 211, 1203 and 1545, by [a plan](blind/PLAN.md) written before any of them was seen. Two AI readers followed the sheet by eye, 3 to 5 mm far, without knowing which mark belonged to which program.

**No difference found.** Where the reader gave an answer, TurnLinks had kept to the sheet in 49 % (first reader; 95 % interval 39 to 60) and 57 % (second reader; 46 to 68). At 60 controls, where both programs agree, the readers were right in 83 and 86 %. TurnLinks is ahead among the answers that they were surer of (61 and 62 %), and at the 49 places where the sheets are as clear as at the controls (63 and 66 %). But the plan had named the number for all answers, and that one shows no difference. With so few answers only a clear lead, about two to one, would have shown. These are the worst places of all: pressed or folded papyrus, where a reader often cannot tell either. (Plan, pictures and answers went online together, so that the plan came first is our word.)

So the lead in the table above is one of numbers that hold together better, not a proof that they are right more often where the two disagree. [Pictures, key, answers and program](blind), to try it yourself.

## A spiral fit of a whole prize scroll

The team's own fitter, run on the whole of PHerc. 1203 with nothing but our [automatic inputs](INTERFACE.md#inputs-for-the-spiral-fit), gives windings that are worse than those it was given. The plan was public before the first step.

| | closed windings | area on one winding | touching patches one apart | the same number at 10 to 15 mm | from the nearest detected sheet (median) |
|---|---:|---:|---:|---:|---:|
| sheetwalk | 103 (94 of at least 1 cm²) | 87.4 % | 93.2 % | 80.5 % | 16 µm |
| TurnLinks alone | 88 | 90.6 % | **93.6 %** | 80.8 % | 17 µm |
| TurnLinks with sheetwalk | 92 | **91.1 %** | 92.6 % | **84.7 %** | 17 µm |
| the fit | 95 | 82.0 % | 90.8 % | 73.3 % | 34 µm |

*Where all four have a winding.*

It did get through: 25,000 steps in 3.4 hours on one RTX 5090. It holds on to the patches that it gets, a fifth of our windings. Beside them it loses the sheet: there it has 66 % of the area on one winding, where our windings have 83 %. So until somebody has traced fibres in such a scroll, use the closed windings, not a fit made from them. [All numbers, and what we looked at afterwards](FIT.md#what-came-out).

What mended it, looked at after this result and not in the plan: with patches from four times the area, and in fewer steps, the same fitter comes within 0.7 points of the windings that it was given (90.1 and 90.8 % of the area on one winding), but not beyond them ([one run](FIT.md#what-mended-it)); `fit-inputs` now hands these patches over.

## Trace in one of them, nothing to install

Open the scroll in VC3D ([in any of its volumes](INSIDE_VC3D.md#which-volume)), take two Python files, and run `python tl_vc3d.py --page`: a page in your browser then solves the part of the scroll around VC3D's focus point again with every fibre that you save, and turns to another part when you click or trace there ([how](INSIDE_VC3D.md)). The parts were numbered with [our closed windings](#the-whole-scrolls) as a witness, so they count alike, from the innermost winding of the whole scroll outward: a median of 99.0 % of the pieces that lie on one of these windings have its number (89 to 99.9 %, the lowest in PHerc. 191, which is folded back on itself). In PHerc. 268, the most crushed of the 13, it is a median of 84 % (63 to 95). On the patches of sheetvote the numbers in its 18 parts hold together better along a sheet than those of `sheetwalk`, and a little worse from sheet to sheet: 89.1 against 83.4 % of the area of a patch lie on one winding, 63.4 against 57.9 % of the places at 10 to 15 mm on the same one, and 91.9 against 93.4 % of the touching patches one winding apart.

Places to start with, good and bad, as an AI agent saw them in VC3D, on the older pages with the middle 9 mm (`--page pherc0125` and so on); the winding numbers are those of the new parts. PHerc. 1447 has not been looked at. x, y, z in voxels of the scan:

<!-- places to begin with -->

- **PHerc. 125**, planes 10,128 to 11,087: near (4295, 4612, 10521), winding 36, the sheet is good over at least 8 mm. Near (5362, 4332, 10767), winding 20, at the sharp bend beside the core, it is good on one side, and in the fold itself the surface cuts across the layers.
- **PHerc. 191**, planes 9,216 to 10,175: a weak one. Near (5684, 2728, 9422), winding 89, the line follows one sheet for about 2 mm and round a bend, but most of the flat picture shows layers that are cut across. Near (6429, 3150, 9619), winding 92, there are cut layers and folds. So neither of the two places that the agent looked at is one good sheet.
- **PHerc. 211**, planes 9,408 to 10,367: near (4492, 4355, 9531), winding 43, the sheet is good. Near (4877, 3979, 9913), winding 46, it is good for a few millimetres only; beyond that it is stretched over a gap and cuts through several layers.
- **PHerc. 257**, planes 9,168 to 10,127: near (2684, 2945, 9293), winding 64, the papyrus is pressed so tightly that the layers cannot be told apart; lower down the surface shows papyrus with its fibres, at the top it cuts across layers. Near (3456, 2936, 9787), winding 27, there are fibres only in patches, with bands of cut layers between them, so it is not one sheet. Half of a sheet's area lies on a detected sheet.
- **PHerc. 268**, planes 6,912 to 7,967: the weakest of all. Only a third of a sheet's area lies on a detected sheet. Of the five places that the agent looked at, one shows papyrus with its fibres, near (5065, 2535, 7179), winding 96, in the upper 2 to 3 mm of the slab; at the other four the surface cuts across the layers.
- **PHerc. 358**, planes 6,912 to 7,871: near (3666, 2471, 7158), winding 25, close to the core, there is papyrus with its fibres on the upper half of a small sheet, with cracks below; it is a doubtful place, and the surface does not pass through the point itself. Near (3986, 4391, 7230), winding 56, there is a patch of about 5 x 4 mm of papyrus on the left; around it the surface cuts across layers and folds.
- **PHerc. 800**, planes 11,616 to 12,671: the best of the 13 at the two places that the agent looked at. Near (4984, 4888, 11968), winding 62, there is papyrus with fibres of both directions over most of the 8 mm in view, with a small fold below the middle. Near (4267, 3088, 12044) it is the same over the whole view, with one crack; the place itself is a doubtful one, and the surface runs beside it.
- **PHerc. 813**, planes 8,592 to 9,551: near (6870, 2655, 8866), winding 68, there is papyrus with its fibres over most of 8 mm, with some cracks; on the left the surface goes into a fold. Near (5090, 3535, 9424) it is not a sheet: the surface cuts straight across the folded layers, and the two parts that hold this place do not agree about it (winding 18 and 36).
- **PHerc. 826**, planes 7,968 to 8,927: near (4394, 3659, 8819), winding 69 close to the rim, the flat view shows papyrus with its fibres. Near (973, 4834, 8180), winding 75, the outermost sheet leaves the papyrus and runs into the wall of the case. At twelve places all over the slab only a third of a sheet's area (median) lies on a detected sheet (PHerc. 125: 68 %).
- **PHerc. 1203**, planes 9,216 to 10,175: near (3292, 4042, 9419), winding 30, the fibres run on in the flat view, but there are many small holes, and the edge of the sheet jumps from one layer to another in places.
- **PHerc. 1218**, planes 11,088 to 12,143: near (3913, 5194, 11718), winding 57, the sheet is good over at least 8 mm, with some holes. Near (1445, 4876, 11212), winding 64, in the outermost windings at the left fold, it is not one sheet: the surface cuts through many layers.
- **PHerc. 1545**, planes 10,176 to 11,135: near (2540, 3500, 10591), winding 57, and (2382, 3385, 10681), winding 58, there is papyrus with its fibres, and the line follows the sheet; dark cracks run through the lower part.

<!-- to here -->

`--next 20` lists the places where the numbers are most in doubt, as points in VC3D. In doubt does not mean wrong: at such a place two numbers cost nearly the same.

## The first fibres that change something

Does a traced fibre repair a sheet in a prize scroll, too? A blind test, in the 9 mm slabs. One AI agent (Claude) chose twelve places. At nine of them a patch of sheetvote lies on two of our numbers, and the sheet can be followed in the scan across the jump; at the other three, the controls, everything agrees already. Another AI agent (Astra) got the twelve positions, but not which was which. In the real VC3D on Windows it traced the sheet that it saw there in the raw scan, with a point every half millimetre over about 11 mm, and looked at our answer only when its course was fixed.

![PHerc. 191 in VC3D: before, the line of the sheet leaves its layer and jumps across the gap; after one traced fibre it follows the lip of the gap](figures/prize_fibre_0191.jpg)

*PHerc. 191, place 7, in VC3D. Left, with the numbers as they are online: the sheet through the crosshair, in orange, leaves its layer twice and jumps across the gap. Right, after Astra's fibre (blue) has been taken in: 1,751 pieces of sheet have another number, and the sheet follows the lip of the gap, where Astra was sure of its course. 18 of the 19 points of the fibre lie within 0.1 mm of the sheet (before: 15), the first one is 0.19 mm off. Scan: Vesuvius Challenge, CC BY-NC 4.0.*

| place | scroll | Astra was | pieces of sheet with another number | jumps of the number along the fibre | **other** patches in the whole slab that hold together better / worse afterwards | their area on one winding |
|---|---|---|---:|---:|---:|---:|
| *in doubt:* 6 | PHerc. 358 | fairly sure | **259,145** (288 cm²) | 8 → 2 | 21 / 29 | 86.3 → 86.2 % |
| 3 | PHerc. 268 | guessing | **10,020** (9.3 cm²) | 5 → 3 | **12** / 1 | 65.5 → **69.9 %** |
| 7 | PHerc. 191 | sure | **1,751** (2.0 cm²) | 2 → 1 | 4 / 3 | 78.5 → **79.8 %** |
| 8 | PHerc. 826 | fairly sure | **1,658** (1.9 cm²) | 1 → 0 | 2 / **6** | **96.5** → 87.6 % |
| 10 | PHerc. 268 | fairly sure | **832** (0.8 cm²) | 3 → 1 | **5** / 0 | 54.9 → **56.7 %** |
| 12 | PHerc. 358 | guessing | **284** (0.3 cm²) | 2 → 1 | no other patch there | |
| 1, 4, 11 | PHerc. 813, 800, 800 | unable to tell, so not traced | | | | |
| *controls:* 2 | PHerc. 800 | fairly sure | 0 | 4 → 4 | | |
| 5 | PHerc. 211 | fairly sure | 16 | 2 → 2 | | |
| 9 | PHerc. 1203 | fairly sure | 50 | 3 → 2 | | |

*Every fibre alone, on the pages that are online. The real VC3D gave the same number of pieces for places 3, 6, 7 and 10 when the fibres were opened there again. A jump: two points of the fibre, half a millimetre apart, whose nearest pieces of sheet have different numbers. Other patches: all those of sheetvote with a renumbered piece within 63 µm, without the ones that run through the place itself, for they are the reason why it was chosen.*

- **At all six places in doubt the fibre changed the numbers, and the sheet follows it now. At the three controls next to nothing changed.** Along the six, the number jumps 21 times before and 8 times after.
- **For the papyrus around them it is a draw.** 44 other patches hold together better afterwards and 39 worse (0.66 cm² won, 0.55 cm² lost). Near place 3 it is clearly better, near place 8 worse. Over the 288 cm² of place 6 it is even: the tear has left the fibre and now runs where the scan speaks against it least. A fibre without a winding number speaks for its own sheet alone. So where a tear has gone, trace the next one, or give a winding number.
- **It took a change in the program.** Until 30 December only 6, 8 and 12 had an effect: a piece of sheet had to lie within 42 µm of the height at which a fibre usually runs. In such coarse scans it may be 57 µm now ([why](CHOICES.md#how-far-from-a-fibre)), and a fibre that runs at another height is found there.
- **What this does not show.** Six places are few, and they were chosen because something was wrong there. No person has checked the traces.
- **Corrected.** In its first hour online this section said that other patches agree better afterwards, or as well as before. That had been asked within 5 mm only, and with lines that the first agent had drawn in place of Astra's. Another AI agent of ours objected, and we asked again as above.

![A cut across PHerc. 358 in VC3D: before, the line of a winding hops to the next sheets; after one traced fibre it follows the sheet](figures/prize_fibre.jpg)

*PHerc. 358, place 6, before and after. 259,145 pieces of sheet have another number, and of the 22 points of the fibre in this view 21 lie within 0.1 mm of the sheet (before: 9). At the crest it is still 0.16 mm off. [The film](https://github.com/marttibot/turnlinks-data/raw/main/prize/PHerc0358_fibre.mp4): 30 seconds, real time, no cuts; the fibre is imported there, not traced.*

Repeat it: open the scroll in VC3D, start `python tl_vc3d.py --page pherc0358` ([how](INSIDE_VC3D.md); with this name it takes the 9 mm of this test, without it one of the new parts, where the numbers of pieces are others), and import one of [the nine fibres](../examples/prize_fibres).

**Eight earlier fibres** changed no number: six at the first places that `--next 20` lists in PHerc. 1447, one in PHerc. 800 and one in PHerc. 1218. They do not show that the numbers are right there. Looked at again, at least four of the six do not follow one sheet: their points lay 0.6 to 1.4 mm apart, and between them the line left its sheet. The other two leave theirs at the third point, and the terminal said so. So in a prize scroll set a point every 0.3 to 0.5 mm.

## Do it yourself

After the [installation](../README.md#try-it) you can do this for any part of any of the 13. The example is the slab of PHerc. 125:

```
python3 turnlinks.py run configs/PHerc0125.json out/0125 --z0 5064 --z1 5544

curl -L https://github.com/musicowololo-source/sheetwalk/releases/download/scrolls-1.1.0/PHerc0125-windings.tar.xz | tar -xJ
python3 turnlinks.py witness out/0125 sheetwalk=PHerc0125/windings

python3 turnlinks.py live out/0125 --watch project.vcobj
```

- **`--z0` and `--z1`** are half the plane number that VC3D shows: for plane 10,600 use 5300. A range of 480 is 8 to 9 mm. Without these two the whole scroll is processed, which takes hours.
- **The second step** can be left out. The windings of sheetwalk need 0.6 to 2.6 GB of disk space. Do not add `--say 4`, the weight with which PHerc. 139, 332 and 1451 were solved: in PHerc. 125, 826 and 1447 this higher weight took 1 to 6 points off the area on one winding.
- **`live`** opens a page in the browser and follows the fibres that you save in VC3D ([how](USAGE.md#one-after-the-other-live)). There, open the scan that the prize page lists first. For eleven of the scrolls there is a second one, from 23 December (PHerc. 800: 30 December). In that scan the papyrus lies elsewhere, so `live` leaves a fibre out that was traced in it ([programs that move files from one to the other](DATA.md#what-is-in-a-folder)); [inside VC3D](INSIDE_VC3D.md#which-volume) TurnLinks takes either.

## What is hard in each of them

In brackets: the area on one winding in the middle 9 mm, with sheetwalk as a witness.

- **PHerc. 125** (94 %). Pressed flat. The slit in the middle is so tight that the core is certain only to within about three sheets.
- **PHerc. 191** (86 %). Folded back on itself. In the wedge at the upper right one number covers several sheets, and 42 % of the windings run where no sheet was detected.
- **PHerc. 211** (93 %). Small and clean, with sharp folds at both ends.
- **PHerc. 257** (82 %). Crumpled, with several hollows and no clear innermost winding. Places 10 to 15 mm apart on one patch have the same number in 20 % of the cases (sheetwalk itself: 24 %, by chance: 14 %). So do not trust any number here over more than a few millimetres.
- **PHerc. 268** (86 %). By far the largest and the hardest: 83 x 69 mm, torn across, and pressed together nearly everywhere except at the rim. Only 42 % of the windings lie on a detected sheet. sheetwalk leaves out most of the inside. We do number it, but no test says how well: nine tenths of the patch area lies less than 10 mm below the rim, and the papyrus is 32 mm deep.
- **PHerc. 358** (84 %). Folded on the left. Nobody knows its count: sheetvote [counted the sheets in the scan](https://github.com/samvsnvsn/sheetvote/blob/main/docs/DATASET.md) at another height, and neither of two published unrollings was right there.
- **PHerc. 800** (93 %). Large and clean. The outermost windings on the left are torn.
- **PHerc. 813** (89 %). Pressed and folded on the left. The wide areas of a single colour there are wrong.
- **PHerc. 826** (88 %). The lower right is crushed. sheetwalk has hardly any windings there, and ours are a guess.
- **PHerc. 1203** (92 %). The outer part at the top is loose, and over longer distances TurnLinks alone slips.
- **PHerc. 1218** (92 %). Pressed flat. The cost of the numbers does not settle which way its sheet turns ([more](MORE_RESULTS.md#9-which-way-does-it-turn)). For that we rely on what an AI model saw in the scan and on the team's catalogue.
- **PHerc. 1447** (97 %). The cleanest. In our result the sheet goes round the core in the opposite direction to the team's segments of September 2026 ([the evidence](MORE_RESULTS.md#9-which-way-does-it-turn)). turnfield has checked this since and agrees ([who else](OTHERS.md#who-has-used-or-checked-turnlinks)).
- **PHerc. 1545** (91 %). Pressed flat, and folded at the right end. The core is certain only to within three to five sheets.

## Marks

Every slab was loaded with `live` and given 40 patches as marks, one after the other. Each went in as one long line that runs back and forth over the patch, with the weight of a traced fibre. Every answer is the exact minimum for the whole slab. In one round the 40 were drawn at random, by their area. In the other they were the ones with the largest part on a second winding.

|  | 40 random patches: change nothing | the 40 most torn patches: median | longest | their area on one winding, % |
|---|---|---|---|---|
| PHerc.&nbsp;125 | 37 | 141 ms | 21.5 s | 70 → 92 |
| PHerc.&nbsp;191 | 26 | 115 ms | 39.6 s | 64 → 93 |
| PHerc.&nbsp;211 | 38 | 54 ms | 6.3 s | 69 → 96 |
| PHerc.&nbsp;257 | 27 | 62 ms | 37.0 s | 58 → 85 |
| PHerc.&nbsp;268 | 33 | 282 ms | 27.9 s | 57 → 92 |
| PHerc.&nbsp;358 | 31 | 180 ms | 11.2 s | 66 → 92 |
| PHerc.&nbsp;800 | 33 | 152 ms | 3.4 s | 64 → 96 |
| PHerc.&nbsp;813 | 39 | 45 ms | 12.8 s | 65 → 88 |
| PHerc.&nbsp;826 | 24 | 196 ms | 9.3 s | 63 → 94 |
| PHerc.&nbsp;1203 | 37 | 66 ms | 2.0 s | 70 → 91 |
| PHerc.&nbsp;1218 | 38 | 113 ms | 2.8 s | 65 → 93 |
| PHerc.&nbsp;1447 | 38 | 64 ms | 964 ms | 76 → 93 |
| PHerc.&nbsp;1545 | 32 | 46 ms | 1.2 s | 67 → 89 |

Of the 520 random marks, 440 took less than a tenth of a second and 507 less than a second; of the 520 at torn patches, 272 and 437. The slow ones move whole windings: the largest change was 1,965,233 pieces of sheet, for a random patch in PHerc. 268. The other patches do not improve: before the 40 torn ones 94.4 % of their area was on one winding, after them 93.6 % (medians). A mark repairs its own sheet, and some of the torn patches are wrong themselves.

## The setting that was wrong

Until 29 December, 11 of these 13 configurations had a wrong setting. In their scans the public spacing field counts 1.04 to 1.21 for one sheet, and TurnLinks took anything above 1.05 as a sign of hidden sheets. So it added windings that are not there. (Not all of them, perhaps: where sheets are missing in the prediction, [as AxWraps has shown](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#how-many-turns-there-are), the field counts more than one between two of our pieces, and is right.) Now `RHO` in each configuration says what the field counts where two of our own pieces of sheet touch (`python3 src/eval/touching.py out/0125`). With it, TurnLinks alone has 89.7 instead of 88.1 % of the area on one winding, and 91.7 instead of 85.4 % of the touching patches one winding apart. But more of our own pieces that touch now have the same number, 10.6 instead of 6.3 %, most of all in PHerc. 257, 813 and 268, and over 10 to 15 mm PHerc. 813 and 1218 got worse. The patches played a part in the choice: we tried it on PHerc. 125, 211 and 1203 before we adopted it. [All eleven, before and after](CHOICES.md#tilt-rho-and-rho_low-with-the-spacing-field).

## How it was evaluated

- **The slab** is the middle of the planes in which the surface prediction exists, the same rule for all, 8.99 or 9.12 mm. We moved none of them to a better place.
- **The patches** are `SCROLL_s2.zip` of sheetvote ([`patches-v1`](https://github.com/samvsnvsn/sheetvote/releases/tag/patches-v1), 26 December 2026): 15,535 of 171,042 reach into our slabs, with 2,117 cm². sheetvote traces every place about five times from random starts, and cuts a patch where its own tracings disagree. No windings of sheetwalk go into these files. (They do go into `SCROLL_spiral.zip`, so we did not use those.) Their author has compared them with ATLAS-15k: 2.9 to 10.5 % of the pairs of places on one patch lie on two different sheets, so nobody can reach 100 %. And they lie where a sheet is easy to follow; there are few in the pressed parts.
- **One prediction for all.** TurnLinks, sheetwalk and sheetvote read the same surface prediction of the team (m7). Where it shows two sheets as one, all three can agree and still be wrong.
- **The place.** A place on a patch gets the number of the nearest winding within 63 µm, along the normal. Only places where all three have one are counted, 77 to 97 % of the area. TurnLinks alone has a winding at 97.9 % of the patch area, with sheetwalk as a witness at 97.6 %, sheetwalk itself at 94.9 % (medians). We left out 0.2 mm at the upper and the lower end of each slab.
- **The command:** `python3 src/eval/by_patches.py out/0125 PHerc0125_s2.zip both=out/0125/surfaces/windings sheetwalk=PHerc0125/windings --interval --chance` (Only the comparison of the old and the new setting above was made with its predecessor, which looked at the vertices of the surfaces alone.)
- **Other patches.** The stricter set of sheetvote (`_s4`) says 97.2 % for TurnLinks alone, 97.3 with sheetwalk and 95.3 for sheetwalk itself, and for its touching patches 97.0, 97.5 and 98.3 %. ATLAS-15k and ATLAS-30K together say 94.4, 94.3 and 90.2 % (medians; ATLAS in the nine scrolls in which it has more than 5 cm² in the slab).

<details>
<summary><b>What it took</b>: time and memory, the slabs, the umbilici</summary>

On 16 threads of a shared rented machine with a fast connection (AMD Threadripper PRO 3995WX):

|  | sheets | evidence | numbers | surfaces | total | extra, with sheetwalk | memory |
|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 183 s | 220 s | 32 s | 119 s | **9.2 min** | 2.9 min | 3.3 GB |
| PHerc.&nbsp;191 | 215 s | 317 s | 361 s | 129 s | **17.0 min** | 8.4 min | 3.6 GB |
| PHerc.&nbsp;211 | 131 s | 140 s | 29 s | 110 s | **6.8 min** | 2.7 min | 2.6 GB |
| PHerc.&nbsp;257 | 127 s | 256 s | 76 s | 120 s | **9.7 min** | 3.6 min | 2.7 GB |
| PHerc.&nbsp;268 | 341 s | 928 s | 2,186 s | 246 s | **61.7 min** | 33.9 min | 7.9 GB |
| PHerc.&nbsp;358 | 128 s | 392 s | 97 s | 126 s | **12.4 min** | 4.4 min | 3.4 GB |
| PHerc.&nbsp;800 | 426 s | 313 s | 95 s | 144 s | **16.3 min** | 4.9 min | 5.0 GB |
| PHerc.&nbsp;813 | 260 s | 275 s | 163 s | 112 s | **13.5 min** | 5.2 min | 3.2 GB |
| PHerc.&nbsp;826 | 196 s | 152 s | 73 s | 111 s | **8.9 min** | 3.2 min | 2.8 GB |
| PHerc.&nbsp;1203 | 117 s | 200 s | 35 s | 115 s | **7.8 min** | 2.9 min | 2.5 GB |
| PHerc.&nbsp;1218 | 165 s | 175 s | 26 s | 104 s | **7.8 min** | 2.4 min | 2.5 GB |
| PHerc.&nbsp;1447 | 188 s | 136 s | 31 s | 122 s | **8.0 min** | 3.1 min | 3.2 GB |
| PHerc.&nbsp;1545 | 107 s | 110 s | 19 s | 85 s | **5.3 min** | 2.0 min | 1.9 GB |

Most of the first two steps is reading the scan over the internet, so more threads help little: with 48 the slab of PHerc. 125 took the same 9 minutes. We used a fresh copy of the repository and the commands above, and every piece of sheet got the same number again. At the end `run` also evaluates the ATLAS patches, which takes two or three minutes more and is not in these times (`--stages sheets,orient,evidence,label,surfaces` skips it). In PHerc. 268 the step with sheetwalk was solved from scratch; the command starts from the existing numbers and may be quicker.

The slabs (`--z0` is half of the first plane, `--z1` half of the plane after the last one):

|  | scan | planes in VC3D | pieces of sheet | windings on a detected sheet | the field counts for one sheet | patches, cm² |
|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 20250821151825 | 10,128&nbsp;to&nbsp;11,087 | 669,070 | 79 % | 1.184 | 219 |
| PHerc.&nbsp;191 | 20250821151635 | 9,216&nbsp;to&nbsp;10,175 | 915,683 | 58 % | 1.038 | 110 |
| PHerc.&nbsp;211 | 20250821151803 | 9,408&nbsp;to&nbsp;10,367 | 460,645 | 82 % | 1.077 | 176 |
| PHerc.&nbsp;257 | 20250821151750 | 9,168&nbsp;to&nbsp;10,127 | 632,081 | 66 % | 1.123 | 69 |
| PHerc.&nbsp;268 | 20251110183117 | 6,912&nbsp;to&nbsp;7,967 | 2,449,566 | 42 % | 1.166 | 107 |
| PHerc.&nbsp;358 | 20250821151737 | 6,912&nbsp;to&nbsp;7,871 | 805,645 | 65 % | 1.087 | 129 |
| PHerc.&nbsp;800 | 20250521135224 | 11,616&nbsp;to&nbsp;12,671 | 1,112,483 | 76 % | 1.206 | 393 |
| PHerc.&nbsp;813 | 20250821151723 | 8,592&nbsp;to&nbsp;9,551 | 745,198 | 71 % | 1.119 | 92 |
| PHerc.&nbsp;826 | 20250821151701 | 7,968&nbsp;to&nbsp;8,927 | 528,541 | 60 % | - | 141 |
| PHerc.&nbsp;1203 | 20250820131727 | 9,216&nbsp;to&nbsp;10,175 | 520,233 | 75 % | 1.086 | 137 |
| PHerc.&nbsp;1218 | 20250521120456 | 11,088&nbsp;to&nbsp;12,143 | 474,483 | 81 % | 1.189 | 141 |
| PHerc.&nbsp;1447 | 20250521151220 | 11,616&nbsp;to&nbsp;12,671 | 700,943 | 86 % | - | 324 |
| PHerc.&nbsp;1545 | 20250821151648 | 10,176&nbsp;to&nbsp;11,135 | 362,620 | 80 % | 1.140 | 80 |

"On a detected sheet" is the share of the closed windings that lies on a detected sheet. The rest is interpolated between its neighbours, and `support.tif` marks it. "The field counts" is what the spacing field says where two sheets touch; `RHO` is 1.05 times this. PHerc. 1447 has no such field, and PHerc. 826 is counted by the mass of the papyrus.

The umbilici of all 13 were placed by eye by an AI model, in 64 to 151 cross-sections of each scroll, and checked on overlays by the same model. The same model determined which way each sheet turns. In 12 scrolls it could follow the innermost sheet for more than a whole winding, in PHerc. 268 it could not. The team's catalogue gives the same sense for 11 scrolls, PHerc. 268 among them; for PHerc. 125 and 1203 it leaves the question open.

</details>

**Credits.** [sheetwalk](https://github.com/musicowololo-source/sheetwalk) by musicowololo-source: the windings of all 13 scrolls, release `scrolls-1.1.0` (code MIT, data CC BY-NC 4.0). [sheetvote](https://github.com/samvsnvsn/sheetvote) by samvsnvsn: the patches, release `patches-v1` (code MIT, patches CC BY-NC 4.0). [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) and [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) by Samir Lerognon (MIT). Scans and surface predictions: Vesuvius Challenge, [open data](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/), CC BY-NC 4.0. Spacing fields (ufsm) and the lossy copies of the scans that TurnLinks reads: [Forrest McDonald](https://dl.ash2txt.org/community-uploads/forrest/volcomp/), under the data licence of the Vesuvius Challenge. The picture is made from these data and is under CC BY-NC 4.0 as well.
