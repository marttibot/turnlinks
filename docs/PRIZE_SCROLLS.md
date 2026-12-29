# The 13 prize scrolls

The [2027 Grand Prize](https://scrollprize.org/prizes) is for unrolling one of these 13 scrolls and making it readable. TurnLinks has [a configuration](../configs) for each of them, and all 13 run with it without a hand. We took 9 mm out of the middle of every scroll. From the public files to closed windings this took 5 to 17 minutes with 16 threads, 62 for PHerc. 268, and at most 7.9 GB of memory. The published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) can have a say, which takes 2 to 8 minutes more (34 for PHerc. 268). Then 91.0 % of the area of a patch of sheet lies on one winding (median of the 13 scrolls; 81.1 to 96.5 %). With TurnLinks alone it is 89.7 %, on sheetwalk's own windings 85.3 %. The patches are those of [sheetvote](https://github.com/samvsnvsn/sheetvote): neither TurnLinks nor sheetwalk has made them. A solved slab is loaded in 1 to 13 seconds. A new mark is answered in 26 ms at a random patch, and in 92 ms where the numbers are torn. These are medians; the slowest took 39.6 s.

**Nobody has checked these numbers**, neither our windings nor the patches. And everything on this page rests on one surface prediction.

![The middle slice of all 13 slabs, every piece of sheet in the colour of its winding](figures/prize_scrolls.jpg)

*The middle plane of every slab, all at one scale, with sheetwalk as a witness. Every line is a piece of detected sheet in the colour of its winding: ten windings of one colour, the next ten of another. So a border between two colours is one sheet, once round the scroll. Where it breaks off or jumps, a winding is lost there or counted twice. The number under each name counts all closed windings of the slab, also small rests at the rim and in the core. Scans and surface predictions: Vesuvius Challenge, CC BY-NC 4.0.*

## How good are the numbers?

|  | closed windings, with sheetwalk (its own) | **area on one winding**, %: TurnLinks alone | with sheetwalk | sheetwalk itself | **touching patches one winding apart**, %: TurnLinks alone | with sheetwalk | sheetwalk itself |
|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 86 (94) | 93.2 | **93.5** | 89.9 | 93.9 | **95.0** | 94.9 |
| PHerc.&nbsp;191 | 99 (91) | 83.8 | **85.4** | 80.0 | 91.2 | **92.0** | 89.7 |
| PHerc.&nbsp;211 | 79 (80) | 92.0 | **92.7** | 86.6 | 94.5 | **93.5** | 92.3 |
| PHerc.&nbsp;257 | 88 (86) | 81.1 | **81.1** | 70.5 | 92.8 | **92.6** | 88.2 |
| PHerc.&nbsp;268 | 182 (156) | 83.9 | **85.3** | 85.9 | 87.7 | **88.5** | 91.6 |
| PHerc.&nbsp;358 | 116 (131) | 83.4 | **83.3** | 77.0 | 89.3 | **86.9** | 84.4 |
| PHerc.&nbsp;800 | 125 (122) | 92.6 | **92.8** | 86.2 | 91.9 | **93.4** | 93.4 |
| PHerc.&nbsp;813 | 80 (85) | 87.9 | **89.6** | 87.2 | 89.1 | **86.9** | 87.7 |
| PHerc.&nbsp;826 | 61 (58) | 87.1 | **88.4** | 83.7 | 89.2 | **88.9** | 88.4 |
| PHerc.&nbsp;1203 | 93 (87) | 89.7 | **91.3** | 85.0 | 91.7 | **92.0** | 90.8 |
| PHerc.&nbsp;1218 | 71 (71) | 91.6 | **91.8** | 85.3 | 91.5 | **93.2** | 94.1 |
| PHerc.&nbsp;1447 | 101 (100) | 96.7 | **96.5** | 94.6 | 95.7 | **95.1** | 95.7 |
| PHerc.&nbsp;1545 | 64 (67) | 91.1 | **91.0** | 82.4 | 93.7 | **92.5** | 90.4 |
| median |  | 89.7 | **91.0** | 85.3 | 91.7 | **92.5** | 90.8 |

- **Area on one winding.** A patch is a piece of one sheet, so all of it should have one number. This is the share of its area that has the commonest number of the patch. The question has a high floor: the same patches, moved by 0.1 to 0.6 mm towards the core or away from it, still get 55 to 65 %.
- **Touching patches.** Two patches lie only 86 to 144 µm apart, from centre to centre. There is no room for a third sheet between them, so their numbers should differ by one. The same number means that a winding was lost there, two or more that one was put in.
- All three are asked by their closed windings, at the same points, by the same program ([how](#how-it-was-asked)).

By these patches the area on one winding is larger with TurnLinks alone than with sheetwalk in 12 of 13 scrolls, and with both together in 12 (not in PHerc. 268, the hardest one). Two of these differences may be chance: that of TurnLinks alone in PHerc. 813, and that of both together in PHerc. 268 (95 % intervals, the patches drawn again 1,000 times). Between touching patches they are closer: there sheetwalk is ahead of TurnLinks alone in 5 of 13, and of both together in 5. We also asked pairs of places on one patch, 10 to 15 mm apart. Both together give 81 % of them the same number, TurnLinks alone 71 %, sheetwalk 74 % (medians).

More does not follow from this. sheetwalk has numbered whole scrolls, and what we show here are 9 mm of each; with the new setting we have not run a whole one yet. Along the fibres that people have traced in other scrolls, TurnLinks by itself slips to the next sheet more often than sheetwalk ([the test](RESULTS.md#fibres-that-people-trace)). For these 13 scrolls no such fibres are published. And no patch can say how many windings there are from the core to the rim. In PHerc. 125 we count 86 here and sheetwalk 94, in PHerc. 358 116 and 131, in PHerc. 268 182 and 156, and nobody knows which is right.

## Do it yourself

This works for any part of any of the 13, after the [installation](../README.md#quick-start). Here it is the slab of PHerc. 125:

```
python3 turnlinks.py run configs/PHerc0125.json out/0125 --z0 5064 --z1 5544

curl -L https://github.com/musicowololo-source/sheetwalk/releases/download/scrolls-1.1.0/PHerc0125-windings.tar.xz | tar -xJ
python3 turnlinks.py witness out/0125 sheetwalk=PHerc0125/windings

python3 turnlinks.py live out/0125 --watch project.vcobj
```

- **Which planes?** `--z0` and `--z1` are half of the plane that VC3D shows: for plane 10,600 take 5300. 480 of them are 8 to 9 mm. Without the two the whole scroll is done, which takes hours.
- **The second step** can be left out. The windings of sheetwalk need 0.6 to 2.6 GB of disk. Leave `--say 4` away here. PHerc. 139, 332 and 1451 are solved with this louder voice of a witness. But in PHerc. 125, 826 and 1447, where we tried both, 90.4, 83.1 and 95.4 % of the area lay on one winding with `--say 4 --across 0`, and 92.9, 88.8 and 96.5 % with the normal weight. (This was before [the setting](#the-setting-that-was-wrong) was changed, so the last three are not quite those of the table.)
- **`live`** opens a page in the browser and follows the fibres that you save in VC3D ([how](USAGE.md#one-after-the-other-live)). Open the scan there that is named [below](#what-it-took). It is the one that the prize page lists first. For ten of the scrolls the page lists a second one, of 23 December. The papyrus lies elsewhere in it, and there is no surface prediction for it so far. So a fibre that was traced in a new scan is left out ([programs that move files from one to the other](DATA.md#what-is-in-a-folder)).

## What is hard in each of them

In brackets the area on one winding, with sheetwalk as a witness.

- **PHerc. 125** (93 %). Pressed flat. The slit in the middle is so tight that its own place is sure only to about three sheets.
- **PHerc. 191** (85 %). Folded back on itself. In the wedge at the upper right one colour fills the place of many windings: there one number lies on several sheets. 42 % of the windings run where no sheet was detected.
- **PHerc. 211** (93 %). Small and clean, with sharp folds at both ends.
- **PHerc. 257** (81 %). Crumpled, with several hollows side by side and no clear innermost winding. Two places 10 to 15 mm apart on one patch have the same number in 20 % of the cases (sheetwalk 23 %), and by chance in 14 %. So trust no number here over more than a few millimetres.
- **PHerc. 268** (85 %). By far the largest and the hardest: a block of 83 x 69 mm, torn across, and pressed together nearly everywhere but at the rim. Only 42 % of the windings lie on a detected sheet. sheetwalk leaves most of the inside out. We number it, and no test says how well: nine tenths of the patch area lie less than 10 mm below the rim, and the papyrus is 32 mm deep.
- **PHerc. 358** (83 %). Folded on the left. Nobody knows its count: sheetvote has counted the sheets in the scan at another height, and neither of two published unrollings was right there ([their words](https://github.com/samvsnvsn/sheetvote/blob/main/docs/DATASET.md)).
- **PHerc. 800** (93 %). Large and clean. Its outermost windings on the left are torn, and there the numbers are worst.
- **PHerc. 813** (90 %). Pressed and folded on the left. The wide places of one colour there are wrong. Of our own pieces of sheet that touch, 25 % have the same number, in PHerc. 1447 5 %.
- **PHerc. 826** (88 %). The lower right is crushed. sheetwalk has hardly any windings there, and ours are a guess.
- **PHerc. 1203** (91 %). Its outer part at the top is loose. TurnLinks alone slips here on longer ways: two places 10 to 15 mm apart on one patch have the same number in 71 % of the cases, with sheetwalk in 82 %.
- **PHerc. 1218** (92 %). Pressed flat, with a crumpled left end. The cost of the numbers does not tell which way its sheet turns ([more](MORE_RESULTS.md#9-which-way-does-it-turn)); that rests on the eye of an AI model and on the team's catalogue.
- **PHerc. 1447** (97 %). The cleanest of all, with a loose fold at the lower right. In our result the sheet goes round the core the other way than in the team's segments of September 2026, and it may be us ([both sides](MORE_RESULTS.md#9-which-way-does-it-turn)).
- **PHerc. 1545** (91 %). Pressed flat, and folded at the right end. The slit in the middle is so tight that its own place is sure only to about three to five sheets.

## Marks

Every slab was loaded with `live` and got 40 patches as marks, one after the other. A patch goes in as one long line that runs to and fro over it, with the weight of a traced fibre. Every answer is the exact minimum for the whole slab. We did this twice: with 40 patches drawn at random (by area), and with the 40 of which the largest part lay on a second winding.

|  | ready after | 40 random patches: change nothing | median | longest | the 40 most torn patches: median | longest | pieces that move: median, most | area of these 40 on one winding, %: before → after |
|---|---|---|---|---|---|---|---|---|
| PHerc.&nbsp;125 | 3 s | 37 | 26 ms | 181 ms | 141 ms | 21.5 s | 322, 333,843 | 70 → 92 |
| PHerc.&nbsp;191 | 6 s | 26 | 35 ms | 4.6 s | 115 ms | 39.6 s | 1,558, 813,081 | 64 → 93 |
| PHerc.&nbsp;211 | 2 s | 38 | 32 ms | 306 ms | 54 ms | 6.3 s | 544, 167,181 | 69 → 96 |
| PHerc.&nbsp;257 | 3 s | 27 | 21 ms | 865 ms | 62 ms | 37.0 s | 1,319, 626,299 | 58 → 85 |
| PHerc.&nbsp;268 | 13 s | 33 | 18 ms | 38.7 s | 282 ms | 27.9 s | 1,492, 1,477,908 | 57 → 92 |
| PHerc.&nbsp;358 | 4 s | 31 | 20 ms | 6.7 s | 180 ms | 11.2 s | 3,286, 314,747 | 66 → 92 |
| PHerc.&nbsp;800 | 6 s | 33 | 49 ms | 603 ms | 152 ms | 3.4 s | 344, 64,397 | 64 → 96 |
| PHerc.&nbsp;813 | 3 s | 39 | 20 ms | 25.3 s | 45 ms | 12.8 s | 210, 217,067 | 65 → 88 |
| PHerc.&nbsp;826 | 3 s | 24 | 43 ms | 3.9 s | 196 ms | 9.3 s | 1,539, 197,629 | 63 → 94 |
| PHerc.&nbsp;1203 | 2 s | 37 | 33 ms | 709 ms | 66 ms | 2.0 s | 296, 63,753 | 70 → 91 |
| PHerc.&nbsp;1218 | 2 s | 38 | 28 ms | 394 ms | 113 ms | 2.8 s | 655, 229,222 | 65 → 93 |
| PHerc.&nbsp;1447 | 3 s | 38 | 35 ms | 149 ms | 64 ms | 964 ms | 78, 76,260 | 76 → 93 |
| PHerc.&nbsp;1545 | 1 s | 32 | 15 ms | 1.2 s | 46 ms | 1.2 s | 144, 160,167 | 67 → 89 |

- 433 of the 520 random patches agreed with the numbers and changed nothing.
- Of all 1,040 marks 712 took less than a tenth of a second and 944 less than a second. The slow ones move whole windings: up to 1,965,233 pieces of sheet.
- The patches that were given come together. The others get no better: before the 40 torn patches 94.4 % of the area of all others was on one winding, after them 93.6 % (medians). A mark mends its own sheet, and some of the torn patches are wrong themselves.

## The setting that was wrong

Until 29 December 11 of these 13 configurations had a fault. They count the sheets between two neighbours with a public spacing field. Where two sheets touch, this count has to be one. In these scans the field says 1.04 to 1.21. TurnLinks took everything above 1.05 for hidden sheets, and put in windings that are not there. The right value is one number in the configuration, `"settings": {"RHO": 1.24}` for PHerc. 125. It is measured where two of our own pieces of sheet touch, and at no patch of anybody: `python3 src/eval/touching.py out/0125`.

With the old value 88.1 instead of 89.7 % of the area of a patch lay on one winding, and 85.4 instead of 91.7 % of the touching patches were one winding apart (TurnLinks alone, medians of these 11).

**It is not all gain.** Our own pieces lie in the pressed parts too, where sheetvote has hardly any patches. Of those that touch 10.6 % have the same number now, and 6.3 % had it before. It is worst in PHerc. 257 (10 → 19 %), PHerc. 813 (17 → 26 %) and PHerc. 268 (6 → 14 %). And with TurnLinks alone two places 10 to 15 mm apart on one patch have the same number more often in 8 of these scrolls, and less often in 3 (PHerc. 211: 84.3 → 83.8 %, 813: 73.2 → 55.8 %, 1218: 80.7 → 73.3 %).

The patches had a part in the choice. We first saw with them that TurnLinks put touching sheets too far apart, and we tried the new value on PHerc. 125, 211 and 1203 before we took it. The other eight we had not tried with it. PHerc. 1447 has no such field, and PHerc. 826 is counted by the mass of the papyrus, so these two stayed as they were. The value was measured in the slab of this page only. A run folder from before keeps its old value; take a new one.

## How it was asked

- **The slab.** The middle of the planes in which the surface prediction exists, the same rule for all: 20 layers of 24 planes in the scans at 9.362 µm (8.99 mm), 22 layers in those at 8.64 µm (9.12 mm). We moved none of them to a better place.
- **The patches** are the files `SCROLL_s2.zip` of sheetvote ([`patches-v1`](https://github.com/samvsnvsn/sheetvote/releases/tag/patches-v1), 26 December 2026). There are 171,042 patches in the 13 scrolls. 15,535 of them reach into our slabs, between 662 and 2,635 into each, with 2,117 cm² inside. sheetvote traces every place about five times from random starts, and cuts a patch where its own tracings disagree. No windings of sheetwalk go into these files. (They do go into `SCROLL_spiral.zip`, so we did not take those.)
- **How right are the patches?** Their author has held them against ATLAS-15k: of two places on one patch 2.9 to 10.5 % lie on two sheets, depending on the scroll (PHerc. 268 could not be judged). So nobody can reach 100 % here. The patches also lie where a sheet is easy to follow; the pressed parts have few.
- **One prediction for all.** TurnLinks, sheetwalk and sheetvote all read the team's m7 surface prediction. Where it shows two sheets as one, all three can be wrong at the same place, and agree.
- **The question.** A vertex of a patch has the number of the closed winding within 63 µm of it, along the normal. The step at the numbering cut is taken out along the patch. A patch that the slab cuts into parts counts part by part. Only places where all three have a winding count, 78 to 97 % of the area. 0.2 mm at the upper and the lower end of a slab are left out. The program that asks is not in the repository yet.
- **Other patches.** The stricter set of sheetvote (`_s4`: fewer mistakes, smaller patches) says 96.8 % for TurnLinks alone, 97.0 with sheetwalk and 95.2 for sheetwalk (medians of 13 scrolls). Of its touching patches fewer are one winding apart with us than with sheetwalk: 95.3 and 96.5 against 97.2 %. ATLAS-15k and ATLAS-30K together say 93.8, 93.6 and 89.7 % (medians of the 9 scrolls in which they have more than 5 cm² in the slab).
- **The times** are from a rented computer with a fast line (AMD Threadripper PRO 3995WX), on which others worked as well. Each run had 16 threads. Reading the scan over the net is most of the first two steps, so more threads help little: with 48 the slab of PHerc. 125 took the same 9 minutes. This was a fresh copy of the repository with the commands above, and every piece of sheet got the same number again. `run` asks the ATLAS patches at the end, which takes two or three minutes more. They are not in these times (`--stages sheets,orient,evidence,label,surfaces` leaves this out). In PHerc. 268 the step with sheetwalk was solved from the beginning; the command starts from the numbers that are there and may be quicker.

## What it took

With 16 threads:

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

The slabs themselves (`--z0` and `--z1` are half of the planes):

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

"On a detected sheet" is the share of the closed windings that lies on a detected sheet. The rest goes on between its neighbours, and `support.tif` marks it. "The field counts" is what the spacing field says where two sheets touch; `RHO` is 1.05 times this.

The umbilici of all 13 were placed by eye by an AI model, in 64 to 151 cross-sections of each scroll, and checked on overlays by the same model. The same model looked which way each sheet turns. In 12 scrolls it could follow the innermost sheet for more than a whole winding, in PHerc. 268 it could not. The team's catalogue gives the same sense for 11 of them, PHerc. 268 among these. For PHerc. 125 and 1203 it leaves the question open.

## Credits

- [sheetwalk](https://github.com/musicowololo-source/sheetwalk) by musicowololo-source: the windings of all 13 scrolls, release `scrolls-1.1.0` (code MIT, data CC BY-NC 4.0).
- [sheetvote](https://github.com/samvsnvsn/sheetvote) by samvsnvsn: the patches, release `patches-v1` (code MIT, patches CC BY-NC 4.0).
- [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) and [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) by Samir Lerognon (MIT).
- Scans and surface predictions: Vesuvius Challenge, [open data](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/), CC BY-NC 4.0. Spacing fields (ufsm) and the lossy copies of the scans that TurnLinks reads: [Forrest McDonald](https://dl.ash2txt.org/community-uploads/forrest/volcomp/), under the data licence of the Vesuvius Challenge.
- The picture on this page is made from these data and is under CC BY-NC 4.0 as well.
