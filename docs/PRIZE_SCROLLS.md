# The 13 prize scrolls

The [2027 Grand Prize](https://scrollprize.org/prizes) is for unrolling one of these 13 scrolls and making it readable. TurnLinks has [a configuration](../configs) for each of them, and all 13 run with it without any manual work.

- **Three are unrolled whole:** PHerc. 211, 1203 and 1545. Their closed windings are [there to download](DATA.md#whole-prize-scrolls). Scroll along [PHerc. 211](https://marttibot.github.io/turnlinks-data/p0211/), [1203](https://marttibot.github.io/turnlinks-data/p1203/) or [1545](https://marttibot.github.io/turnlinks-data/p1545/) in the browser, or roll them open.
- **9 mm from the middle of each are solved and online** (all 13): a fibre that you save in VC3D is worked in at once. [Trace in one of them](#trace-in-one-of-them-nothing-to-install).

**Nobody has checked these numbers**, neither our windings nor the patches by which we ask them. And all of them rest on one surface prediction.

## Three whole scrolls

![Whole prize scrolls, each cut across at half of its height, and all its windings laid flat, from the rim to the core](figures/whole_scrolls.jpg)

*Left a cut across the middle with all windings, right all of them laid flat, in rows from the rim to the core. It is the scan itself, in an invented colour. Dark brown: no sheet was detected there, and the surface only goes on between its neighbours. The black wedges every four windings are seams of the drawing. No ink is shown. Scans and surface predictions: Vesuvius Challenge, CC BY-NC 4.0. [Each of them, larger](https://github.com/marttibot/turnlinks-data/tree/main/prize).*

From the public files to closed windings this took 2.2 to 2.6 hours for each scroll, with 24 threads of a rented computer on which others worked as well, and 1.2 to 2.0 hours more with the published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) as a witness. It needs at most 4.0 GB of memory and no GPU. Together these are 32 million pieces of detected sheet, every scroll solved in one piece as a proven minimum, and 288 closed windings with 4.5 m², in the median 68 % of it on a detected sheet. (Proven is the minimum of the cost, not that the numbers are right.)

| | closed windings, with sheetwalk (its own) | cm² | hours, and more with sheetwalk | **area of a patch on one winding**, %: sheetwalk | TurnLinks alone | with sheetwalk | **touching patches one apart**, %: sheetwalk | alone | with | **the same number at 10 to 15 mm**, %: sheetwalk | alone | with |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;211 | 92 (94) | 16,593 | 2.6 + 2.0 | 88.6 | 91.3 | **91.4** | **95.3** | **95.3** | 95.2 | 81.8 | **85.8** | 85.3 |
| PHerc.&nbsp;1203 | 95 (103) | 14,546 | 2.2 + 1.2 | 86.9 | 89.6 | **90.0** | **93.3** | 92.8 | 92.0 | 79.8 | 79.8 | **83.4** |
| PHerc.&nbsp;1545 | 101 (92) | 13,514 | 2.3 + 1.3 | 85.9 | 88.2 | **88.7** | **94.9** | 94.1 | 94.2 | 70.3 | 66.0 | **70.8** |
| *median* | | | | 86.9 | 89.6 | 90.0 | 94.9 | 94.1 | 94.2 | 79.8 | 79.8 | 83.4 |

*Bold: the best of the three. Asked with 35,812 patches of [sheetvote](https://github.com/samvsnvsn/sheetvote) (7,093 cm²), which neither TurnLinks nor sheetwalk has made, at the places where all three have a winding (88 to 92 % of the area). What the three questions mean stands [below](#how-good-are-the-numbers).*

With sheetwalk as a witness the area on one winding is larger than on sheetwalk's own in 3 of 3 scrolls and in 53 of 57 bands of 9 mm; with TurnLinks alone in 3 of 3 scrolls and 52 bands. Between touching patches it is the other way round: there sheetwalk itself is ahead of both together in all three scrolls, by 0.1 to 1.3 points. Over 10 to 15 mm both together are ahead of sheetwalk in 3 of 3, TurnLinks alone in 1 of 3. By the patches of [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k), by which sheetwalk measures itself (three scrolls with 5 cm² of them or more, 245 cm²), the area on one winding is 92.6 % with both, 93.0 % with TurnLinks alone and 90.6 % on sheetwalk's own (medians).

**Tracing in a whole one.** After a run of your own `turnlinks.py live` opens the whole of PHerc. 211, 11 million pieces of sheet, in about a minute, with 6 GB of memory. We gave it patches of sheetvote as if somebody had traced to and fro over them. 40 patches drawn at random were answered in 0.3 seconds (median; the slowest 17), the 40 most torn ones in 2.1 seconds (the slowest 124, for 1.5 million pieces of sheet that got another number). Afterwards 96 % of the area of these 40 lies on one winding (before: 63), and of all other patches 92.7 % (before: 92.6). For 9 mm of every scroll there is nothing to run first: [trace in one of them](#trace-in-one-of-them-nothing-to-install).

**What a reader of these windings should know:**

- **PHerc. 211.** Above about plane 13,000 of the scan the roll is crumpled and its core folded over (at plane 16,100 one sees two centres side by side): there our count and that of `sheetwalk` part by five to seven windings near the core, and on the few patches that show it we jump more often than `sheetwalk` (10 against 2), so look at the place before you trust a number. Below that they agree from the core to about the 40th winding, and further out `sheetwalk` counts one to four more, and nobody knows which is right (closed windings: `sheetwalk` 94, we 92); the twelve outermost windings are only islands.
- **PHerc. 1203.** A large piece has broken out of the roll, so the same gap comes back in every winding from the rim nearly to the core; about the ten outermost windings are ribbons and scraps, and above plane 17,000 of the scan only an open arc is left, without the core. From the core to about the 45th winding our count and that of `sheetwalk` agree; from there on `sheetwalk` counts one more, and in the outer quarter two (it has 103 closed windings, we have 95), and nobody knows which is right.
- **PHerc. 1545.** Up to about plane 6,000 of the scan the roll is round, above that it is pressed flat, with tears at the two sharp edges that come back in every winding of the outer half; the ten outermost windings are there only in the round end, and the twenty innermost ones reach only through a part of the height. In the round end `sheetwalk` is two to five windings ahead of our count, in the pressed part mostly one or none; where this changes, between planes 5,800 and 7,700, `sheetwalk` jumps by three or more windings on 43 patches and we on 3, so the slip is most likely its own (closed windings: `sheetwalk` 92, we 101).

## 9 mm of all 13

We took 9 mm out of the middle of every scroll. From the public files to closed windings it took 5 to 17 minutes with 16 threads, and 7 to 25 with the published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) as a witness (PHerc. 268: 62 and 96). It needs at most 7.9 GB of memory. We tested the result with the patches of [sheetvote](https://github.com/samvsnvsn/sheetvote), which neither TurnLinks nor sheetwalk has made. 91.3 % of the area of a patch lies on one winding (median of the 13; 81.6 to 96.7 %). With TurnLinks alone it is 89.9 %, with sheetwalk itself 85.5 %. Two places 10 to 15 mm apart on one patch have the same number in 71 % of the cases with TurnLinks alone, in 75 % with sheetwalk, and in 82 % with both together. A solved slab is loaded in 1 to 13 seconds. A new mark is answered in 26 ms at a random patch, and in 92 ms where the numbers are torn (medians; the slowest took 39.6 s).

![The middle slice of all 13 slabs, every piece of sheet in the colour of its winding](figures/prize_scrolls.jpg)

*The middle plane of every slab, all at one scale, with sheetwalk as a witness. Every line is a piece of detected sheet in the colour of its winding: ten windings of one colour, the next ten of another. So a border between two colours is one sheet, once round the scroll. Where it breaks off or jumps, a winding is lost there or counted twice. The numbers count all closed windings of a slab, also small rests at the rim and in the core. Scans and surface predictions: Vesuvius Challenge, CC BY-NC 4.0.*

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

- **Area on one winding.** All of a patch should have one number, because it is a piece of one sheet. This is the area on the commonest number of every patch, added up over all patches, by their whole area. It says whether the numbers hold together, not whether they are right: one number for everything would get 100 %. And the same patches, moved by 0.1 to 0.6 mm, still get 53 to 66 %.
- **Touching patches** are the test beside it. Two patches lie 86 to 144 µm apart, from centre to centre. There is no room for a third sheet between them, so their numbers should differ by one. The same number means that a winding was lost there, two or more that one was put in.

By these patches the area on one winding is larger with TurnLinks alone than with sheetwalk in 11 of 13 scrolls (level in PHerc. 813, not in 268), and with both together in 12 of 13 (not in PHerc. 268). Between touching patches TurnLinks alone is ahead of sheetwalk in 9 of 13 (not in PHerc. 125, 268, 800 and 1218), both together in 6 of 13 (not in PHerc. 125, 268, 800, 813, 826, 1218 and 1447); over 10 to 15 mm it is 8 of 13 (not in PHerc. 191, 257, 268, 813 and 1203) and 11 of 13 (not in PHerc. 257 and 268). Taking in sheetwalk as a witness changes the area by +0.3 points in the median, the touching patches by +0.4, and the places 10 to 15 mm apart by +1.4. Differences in the area that may be chance: both together in PHerc. 268.

More does not follow. Along the fibres that people have traced in other scrolls TurnLinks by itself slips to the next sheet more often than sheetwalk ([the test](RESULTS.md#fibres-that-people-trace)), and for these 13 no such fibres are published. And no patch can say how many windings there are from the core to the rim: in PHerc. 125 we count 86 and sheetwalk 94, in PHerc. 358 116 and 131, in PHerc. 268 182 and 156, and nobody knows which is right.

## Trace in one of them, nothing to install

Open the scroll in VC3D (the first volume that the catalogue offers), take two Python files, and run `python tl_vc3d.py --page`: a page in your browser then solves these 9 mm again with every fibre that you save ([how](INSIDE_VC3D.md)). It holds the windings that were made with sheetwalk as a witness. Places to begin with, good and bad ones, as an AI agent saw them there in VC3D (x, y, z in voxels of the scan):

<!-- places to begin with -->

- **PHerc. 125**, planes 10,128 to 11,086: near (4295, 4612, 10521), windings 27 and 28, the sheet is good over at least 8 mm. Near (5362, 4332, 10767), winding 14, at the sharp bend beside the core, it is good on one side, and in the fold itself the surface cuts across the layers.
- **PHerc. 191**, planes 9,216 to 10,174: a weak one. Near (5684, 2728, 9422), winding 89, the line follows one sheet for about 2 mm and round a bend, but most of the flat picture shows layers that are cut across. Near (6429, 3150, 9619), winding 92, there are cut layers and folds. So neither of the two places that the agent looked at is one good sheet.
- **PHerc. 211**, planes 9,408 to 10,366: near (4492, 4355, 9531), winding 41, the sheet is good. Near (4877, 3979, 9913), winding 44, it is good for a few millimetres only; beyond that it is stretched over a gap and cuts through several layers.
- **PHerc. 257**, planes 9,168 to 10,126: near (2684, 2945, 9293), winding 60, the papyrus is pressed so tightly that the layers cannot be told apart; lower down the surface shows papyrus with its fibres, at the top it cuts across layers. Near (3456, 2936, 9787), winding 22, there are fibres only in patches, with bands of cut layers between them, so it is not one sheet. Half of a sheet's area lies on a detected sheet.
- **PHerc. 268**, planes 6,912 to 7,966: the weakest of all. Only a third of a sheet's area lies on a detected sheet. Of five places that were looked at one shows papyrus with its fibres, near (5065, 2535, 7179), winding 134, in the upper 2 to 3 mm of the slab; at the other four the surface cuts across the layers.
- **PHerc. 358**, planes 6,912 to 7,870: near (3666, 2471, 7158), winding 16, close to the core, there is papyrus with its fibres on the upper half of a small sheet, with cracks below; it is a doubtful place, and the surface does not pass through the point itself. Near (3986, 4391, 7230), winding 49, there is a patch of about 5 x 4 mm of papyrus on the left; around it the surface cuts across layers and folds.
- **PHerc. 800**, planes 11,616 to 12,670: at the two places looked at the best of the 13. Near (4984, 4888, 11968), winding 63, there is papyrus with fibres of both directions over most of the 8 mm in view, with a small fold below the middle. Near (4267, 3088, 12044) it is the same over the whole view, with one crack; the place itself is a doubtful one, and the surface runs beside it.
- **PHerc. 813**, planes 8,592 to 9,550: near (6870, 2655, 8866), winding 63, there is papyrus with its fibres over most of 8 mm, with some cracks; on the left the surface goes into a fold. Near (5090, 3535, 9424), winding 28, it is not a sheet: the surface cuts straight across the folded layers.
- **PHerc. 826**, planes 7,968 to 8,926: near (4394, 3659, 8819), windings 55 and 56 close to the rim, the flat view shows papyrus with its fibres. Near (973, 4834, 8180), winding 62, the outermost sheet leaves the papyrus and runs into the wall of the case. At twelve places all over the slab only a third of a sheet's area (median) lies on a detected sheet (PHerc. 125: 68 %).
- **PHerc. 1203**, planes 9,216 to 10,174: near (3292, 4042, 9419), windings 27 to 29, the fibres run on in the flat view, but there are many small holes, and the edge of the sheet jumps from one layer to another in places.
- **PHerc. 1218**, planes 11,088 to 12,142: near (3913, 5194, 11718), winding 59, the sheet is good over at least 8 mm, with some holes. Near (1445, 4876, 11212), winding 65, in the outermost windings at the left fold, it is not one sheet: the surface cuts through many layers.
- **PHerc. 1545**, planes 10,176 to 11,134: near (2540, 3500, 10591), winding 37, and (2382, 3385, 10681), winding 38, there is papyrus with its fibres, and the line follows the sheet; dark cracks run through the lower part.

<!-- to here -->

`--next 20` lists the places where the numbers are most in doubt. In PHerc. 1447, the cleanest, an AI agent (Astra) has traced a fibre across the first six of them, in VC3D on Windows. None of the six changed a number in the end. In doubt does not mean wrong: there two numbers cost nearly the same.

## Do it yourself

After the [installation](../README.md#try-it), for any part of any of the 13. Here it is the slab of PHerc. 125:

```
python3 turnlinks.py run configs/PHerc0125.json out/0125 --z0 5064 --z1 5544

curl -L https://github.com/musicowololo-source/sheetwalk/releases/download/scrolls-1.1.0/PHerc0125-windings.tar.xz | tar -xJ
python3 turnlinks.py witness out/0125 sheetwalk=PHerc0125/windings

python3 turnlinks.py live out/0125 --watch project.vcobj
```

- **`--z0` and `--z1`** are half of the plane that VC3D shows: for plane 10,600 take 5300. 480 of them are 8 to 9 mm. Without the two the whole scroll is done, which takes hours.
- **The second step** can be left out. The windings of sheetwalk need 0.6 to 2.6 GB of disk. Do not add `--say 4`, with which PHerc. 139, 332 and 1451 are solved: in PHerc. 125, 826 and 1447 this louder voice took 1 to 6 points off the area on one winding.
- **`live`** opens a page in the browser and follows the fibres that you save in VC3D ([how](USAGE.md#one-after-the-other-live)). Open the scan there that the prize page lists first. For ten of the scrolls it lists a second one, of 23 December. The papyrus lies elsewhere in it, so a fibre that was traced there is left out ([programs that move files from one to the other](DATA.md#what-is-in-a-folder)).

## What is hard in each of them

In brackets the area on one winding, with sheetwalk as a witness.

- **PHerc. 125** (94 %). Pressed flat. The slit in the middle is so tight that the core is sure only to about three sheets.
- **PHerc. 191** (86 %). Folded back on itself. In the wedge at the upper right one number lies on several sheets. 42 % of the windings run where no sheet was detected.
- **PHerc. 211** (93 %). Small and clean, with sharp folds at both ends.
- **PHerc. 257** (82 %). Crumpled, with several hollows and no clear innermost winding. Places 10 to 15 mm apart on one patch have the same number in 20 % of the cases, with sheetwalk itself in 23 %, and by chance in 14 %. So trust no number here over more than a few millimetres.
- **PHerc. 268** (86 %). By far the largest and the hardest: 83 x 69 mm, torn across, and pressed together nearly everywhere but at the rim. Only 42 % of the windings lie on a detected sheet. sheetwalk leaves most of the inside out. We number it, and no test says how well: nine tenths of the patch area lie less than 10 mm below the rim, and the papyrus is 32 mm deep.
- **PHerc. 358** (84 %). Folded on the left. Nobody knows its count: sheetvote [counted the sheets in the scan](https://github.com/samvsnvsn/sheetvote/blob/main/docs/DATASET.md) at another height, and neither of two published unrollings was right there.
- **PHerc. 800** (93 %). Large and clean. The outermost windings on the left are torn.
- **PHerc. 813** (89 %). Pressed and folded on the left. The wide places of one colour there are wrong.
- **PHerc. 826** (88 %). The lower right is crushed. sheetwalk has hardly any windings there, and ours are a guess.
- **PHerc. 1203** (92 %). The outer part at the top is loose, and over longer ways TurnLinks alone slips.
- **PHerc. 1218** (92 %). Pressed flat. The cost of the numbers does not tell which way its sheet turns ([more](MORE_RESULTS.md#9-which-way-does-it-turn)). That rests on the eye of an AI model and on the team's catalogue.
- **PHerc. 1447** (97 %). The cleanest. In our result the sheet goes round the core the other way than in the team's segments of September 2026, and it may be us ([both sides](MORE_RESULTS.md#9-which-way-does-it-turn)).
- **PHerc. 1545** (91 %). Pressed flat, and folded at the right end. The core is sure only to three to five sheets.

## Marks

Every slab was loaded with `live` and got 40 patches as marks, one after the other. Each went in as one long line that runs to and fro over the patch, with the weight of a traced fibre. Every answer is the exact minimum for the whole slab. Once the 40 were drawn at random, by their area. Once they were those of which the largest part lay on a second winding.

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

Of the 520 random marks 440 took less than a tenth of a second and 507 less than a second, of the 520 at torn patches 272 and 437. The slow ones move whole windings: the most were 1,965,233 pieces of sheet, for a random patch in PHerc. 268. The other patches get no better: before the 40 torn ones 94.4 % of their area was on one winding, after them 93.6 % (medians). A mark mends its own sheet, and some of the torn patches are wrong themselves.

## The setting that was wrong

Until 29 December 11 of these 13 configurations had a fault. In their scans the public spacing field counts 1.04 to 1.21 for one sheet, and TurnLinks took what is above 1.05 for hidden sheets. So it put in windings that are not there. Now `RHO` in each configuration says what the field counts where two of our own pieces of sheet touch (`python3 src/eval/touching.py out/0125`). TurnLinks alone has 89.7 instead of 88.1 % of the area on one winding with it, and 91.7 instead of 85.4 % of the touching patches one winding apart. But more of our own pieces that touch have the same number, 10.6 instead of 6.3 %, most of all in PHerc. 257, 813 and 268, and over 10 to 15 mm PHerc. 813 and 1218 got worse. The patches had a part in the choice: we tried it on PHerc. 125, 211 and 1203 before we took it. [All eleven, before and after](CHOICES.md#tilt-rho-and-rho_low-with-the-spacing-field).

## How it was asked

- **The slab** is the middle of the planes in which the surface prediction exists, the same rule for all, 8.99 or 9.12 mm. We moved none of them to a better place.
- **The patches** are `SCROLL_s2.zip` of sheetvote ([`patches-v1`](https://github.com/samvsnvsn/sheetvote/releases/tag/patches-v1), 26 December 2026): 15,535 of 171,042 reach into our slabs, with 2,117 cm². sheetvote traces every place about five times from random starts, and cuts a patch where its own tracings disagree. No windings of sheetwalk go into these files. (They do go into `SCROLL_spiral.zip`, so we did not take those.) Their author has held them against ATLAS-15k: of two places on one patch 2.9 to 10.5 % lie on two sheets, so nobody can reach 100 %. And they lie where a sheet is easy to follow; the pressed parts have few.
- **One prediction for all.** TurnLinks, sheetwalk and sheetvote read the same surface prediction of the team (m7). Where it shows two sheets as one, all three can be wrong, and agree.
- **The place.** A place on a patch has the number of the nearest winding within 63 µm, along the normal. Only places where all three have one count, 77 to 97 % of the area. By itself TurnLinks has a winding at 97.9 % of the patch area, with sheetwalk at 97.6 %, sheetwalk itself at 94.9 % (medians). 0.2 mm at the upper and the lower end of a slab are left out.
- **The command:** `python3 src/eval/by_patches.py out/0125 PHerc0125_s2.zip both=out/0125/surfaces/windings sheetwalk=PHerc0125/windings --interval --chance` (Only the comparison of the setting below is from its forerunner, which looked at the vertices of the surfaces alone.)
- **Other patches.** The stricter set of sheetvote (`_s4`) says 97.2 % for TurnLinks alone, 97.3 with sheetwalk and 95.3 for sheetwalk itself, and for its touching patches 97.0, 97.5 and 98.3 %. ATLAS-15k and ATLAS-30K together say 94.4, 94.3 and 90.2 % (medians; ATLAS in the nine scrolls in which it has more than 5 cm² in the slab).

<details>
<summary><b>What it took</b>: time and memory, the slabs, the umbilici</summary>

With 16 threads of a rented computer with a fast line (AMD Threadripper PRO 3995WX), on which others worked as well:

|  | sheets | evidence | numbers | surfaces | together | more, with sheetwalk | memory |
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

Reading the scan over the net is most of the first two steps, so more threads help little: with 48 the slab of PHerc. 125 took the same 9 minutes. This was a fresh copy of the repository with the commands above, and every piece of sheet got the same number again. `run` also asks the ATLAS patches at the end, two or three minutes more, which are not in these times (`--stages sheets,orient,evidence,label,surfaces` leaves this out). In PHerc. 268 the step with sheetwalk was solved from the beginning; the command starts from the numbers that are there and may be quicker.

The slabs (`--z0` and `--z1` are half of the planes):

|  | scan | planes in VC3D | pieces of sheet | windings on a detected sheet | the field counts for one sheet | patches, cm² |
|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 20250821151825 | 10,128&nbsp;to&nbsp;11,088 | 669,070 | 79 % | 1.184 | 219 |
| PHerc.&nbsp;191 | 20250821151635 | 9,216&nbsp;to&nbsp;10,176 | 915,683 | 58 % | 1.038 | 110 |
| PHerc.&nbsp;211 | 20250821151803 | 9,408&nbsp;to&nbsp;10,368 | 460,645 | 82 % | 1.077 | 176 |
| PHerc.&nbsp;257 | 20250821151750 | 9,168&nbsp;to&nbsp;10,128 | 632,081 | 66 % | 1.123 | 69 |
| PHerc.&nbsp;268 | 20251110183117 | 6,912&nbsp;to&nbsp;7,968 | 2,449,566 | 42 % | 1.166 | 107 |
| PHerc.&nbsp;358 | 20250821151737 | 6,912&nbsp;to&nbsp;7,872 | 805,645 | 65 % | 1.087 | 129 |
| PHerc.&nbsp;800 | 20250521135224 | 11,616&nbsp;to&nbsp;12,672 | 1,112,483 | 76 % | 1.206 | 393 |
| PHerc.&nbsp;813 | 20250821151723 | 8,592&nbsp;to&nbsp;9,552 | 745,198 | 71 % | 1.119 | 92 |
| PHerc.&nbsp;826 | 20250821151701 | 7,968&nbsp;to&nbsp;8,928 | 528,541 | 60 % | - | 141 |
| PHerc.&nbsp;1203 | 20250820131727 | 9,216&nbsp;to&nbsp;10,176 | 520,233 | 75 % | 1.086 | 137 |
| PHerc.&nbsp;1218 | 20250521120456 | 11,088&nbsp;to&nbsp;12,144 | 474,483 | 81 % | 1.189 | 141 |
| PHerc.&nbsp;1447 | 20250521151220 | 11,616&nbsp;to&nbsp;12,672 | 700,943 | 86 % | - | 324 |
| PHerc.&nbsp;1545 | 20250821151648 | 10,176&nbsp;to&nbsp;11,136 | 362,620 | 80 % | 1.140 | 80 |

"On a detected sheet" is the share of the closed windings that lies on a detected sheet. The rest goes on between its neighbours, and `support.tif` marks it. "The field counts" is what the spacing field says where two sheets touch; `RHO` is 1.05 times this. PHerc. 1447 has no such field, and PHerc. 826 is counted by the mass of the papyrus.

The umbilici of all 13 were placed by eye by an AI model, in 64 to 151 cross-sections of each scroll, and checked on overlays by the same model. The same model looked which way each sheet turns. In 12 scrolls it could follow the innermost sheet for more than a whole winding, in PHerc. 268 it could not. The team's catalogue gives the same sense for 11 of them, PHerc. 268 among these. For PHerc. 125 and 1203 it leaves the question open.

</details>

**Credits.** [sheetwalk](https://github.com/musicowololo-source/sheetwalk) by musicowololo-source: the windings of all 13 scrolls, release `scrolls-1.1.0` (code MIT, data CC BY-NC 4.0). [sheetvote](https://github.com/samvsnvsn/sheetvote) by samvsnvsn: the patches, release `patches-v1` (code MIT, patches CC BY-NC 4.0). [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) and [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) by Samir Lerognon (MIT). Scans and surface predictions: Vesuvius Challenge, [open data](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/), CC BY-NC 4.0. Spacing fields (ufsm) and the lossy copies of the scans that TurnLinks reads: [Forrest McDonald](https://dl.ash2txt.org/community-uploads/forrest/volcomp/), under the data licence of the Vesuvius Challenge. The picture is made from these data and is under CC BY-NC 4.0 as well.
