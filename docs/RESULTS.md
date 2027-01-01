# Results

## In short

| | | |
|---|---|---|
| Do the annotators' fibres improve an unrolling? | On the team's benchmark of PHerc0332 they improve the count, and holes are closed. Points of the held-back fibres on a wrong winding, averaged over the fibres: max-unroll 49.8 % before, 21.0 % after; scrollturns 15.3 and 11.5 %; AxWraps 14.0 and 11.1 %, or 9.7 % if its surfaces stay as they are; the team's best published fit 17.3 % (17.7 % by the team's own program, which asks the model of the fit). Of 172 more fibres, held back in five rounds, 19 lay mostly on a wrong winding in scrollturns, and 2 after the correction; in AxWraps 21 and 4. With VOLUTA the fibres improve and the patches get worse | [the team's benchmark](#the-teams-benchmark-for-every-unrolling) |
| Does it help the spiral fit? | On PHerc. 332, in the team's own fitter with its present recipe, the rays, patches and numbers of scrollturns do not pass the team's test for a new fit; once TurnLinks has corrected them, they do. Held-back fibres 17.4 → 13.2 % on a wrong winding, lines 59.9 → 69.9 % within a quarter winding | [the fits](#in-the-teams-own-spiral-fit) |
| Does it run on the 13 scrolls of the 2027 Grand Prize? | On all of them, as they are, from end to end. Evaluated on patches of sheet made by neither program, 89.7 % of the area of a patch lies on one winding, with the windings of sheetwalk as a witness, and 86.0 % in sheetwalk itself; with TurnLinks alone, in the six that were also solved without it, 90.0 against 86.6 % (medians) | [the 13 scrolls](PRIZE_SCROLLS.md) |
| Do the numbers follow what people trace? | 3,304 fibres in five scrolls, given one after the other: 822 sheet switches along them before, 4 after | [fibres](#fibres-that-people-trace) |
| Do the closed windings follow it as well? | Along the fibres that go round five scrolls, 102 m, they lie on a different winding from the fibre for 1.6 % of the way, the best other results for 5.9 % | [side by side](#1-side-by-side) |
| Do marks help where nobody has set one? | On the 22 fibres that the team holds back from its own fits, 89 % of the points have the right number instead of 73 when TurnLinks starts from the scan alone, and 96 instead of 92 when it starts from scrollturns (scrollturns itself: 93); in the team's fit FR20 it is 88 %, in AxWraps 96 % before any fibre. But a fibre without a number repairs only its own sheet | [the team's test](#and-the-number-itself), [every second fibre](#do-fibres-help-away-from-their-own-line) |
| And without any mark? | In Scroll 1, 93.4 % of the pairs of human marks are counted correctly, in the best other unrolling 93.0 % (a mark without a surface counts as wrong; where both marks have one, VOLUTA and sheetwalk are ahead). Along traced fibres TurnLinks alone switches sheets more often than the best others | [pairs](#all-unrollings-of-scroll-1), [fibres](#fibres-that-people-trace) |
| And from the scan alone? | Rays that count as well as those of the team's neural model: 84 and 84 % right between marks two sheets or more apart | [rays](#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models) |
| Where is it weaker than others? | In the exact position of its surfaces, and before the first mark | [the team's benchmark](#the-teams-benchmark-for-every-unrolling), [what goes wrong](#10-what-goes-wrong) |

> **Corrected on 31 December, 13:00 UTC.** (1) **The team's own fit FR20 is better than our tables said.** Only its weights are published, so we draw its surfaces ourselves, and our first ones, of 29 December, were not good enough. [Drawn anew](../src/eval/fr20.py), with a point every 48 µm, 17.3 % of the points of the held fibres lie on a wrong winding, not 20.6 %. Of the 172 training fibres 8 lie mostly on a wrong one, not 17, with 10.8 % of their points, not 17.6 %. (The text that we sent in for the prize that morning still says 17.) The lines and the held fibres now come out within a point of the team's own scores. (2) Our program read some other surfaces with gaps: if the points of a grid lie 80 to 100 µm apart, a part of the surface between them was passed over. Read in full, scrollturns, VOLUTA and max-unroll of 29 December move by 0.1 to 0.5 points, sheetwalk, max-unroll of 24 December and our own windings hardly at all. We noticed it because AxWraps came out at 74.6 % within a quarter winding with our program and at 79.4 % with its own; now it is 76.5 %. The tables below have the new values.

> **Corrected on 30 December.** The areas of closed windings that we measured before this day were too large, because torn cells between two rows were counted as papyrus: by 5 % in Scroll 1, 7 % in PHerc0139 and 15 % in PHerc1447, and by up to 62 % in the crushed prize scrolls. Shares (on a detected sheet, on one winding) hardly change, and the numbers of the pieces of sheet not at all, because the surfaces come after them. [What was wrong](SURFACES.md#how-it-works), and [which files are made anew](DATA.md#the-columns-of-the-closed-windings). In sections [5](MORE_RESULTS.md#5-pherc0139-next-to-other-unrollings), [6](MORE_RESULTS.md#6-the-surfaces-of-scroll-1), [7](MORE_RESULTS.md#7-reading-along-the-surfaces-pherc1447) and [8](MORE_RESULTS.md#8-more-scrolls) the areas of `PHercParis4`, `PHerc0139` and `PHerc1447` are still the old ones.

> **Corrected on 29 December, 04:00 UTC.** The windings of scrollturns run about a twelfth of a winding past the place where the next one begins. Two of our programs gave this part the wrong number, so scrollturns looked worse than it is: on the team's benchmark (70.0, 87.0, 76.4 and 19.5 % instead of 74.8, 91.3, 80.9 and 15.6 %), along the fibres in closed windings, and at the marks and patches of Scroll 1. It was found by an AI agent that we had asked to repeat the measurement with a program of its own. These tables have been remade.

Terms: a **winding** is one circuit of the roll (others also call it a wrap; programs, files and a few pictures say `turn`). **m7** is the team's public surface prediction, from which all sheets here are detected (on PHerc0139 it was an older one). A **tifxyz** is one surface stored as three images of x, y and z. The **umbilicus** is the axis of the
roll, the core its inner end. The **cut** is the half-plane from the core where the number steps to the next winding. How every test works: [EVALUATION.md](EVALUATION.md). Areas are true areas of the surfaces. Our files count the windings of Scroll 1 from -92 at the core; the pages, and the parts about [counts all the way round](#a-count-that-holds-all-the-way-round), from 1.

**What the settings were chosen with.** The numbers of Scroll 1 were made without the marks, patches and segments that they are compared with. The exceptions, stated plainly:

- Scroll 1 uses the settings of PHerc0332 and the mass of a sheet measured in its own scan. About ten other versions were scored on its marks while the program was being written, and two changes were dropped because they did worse there ([CHOICES.md](CHOICES.md)).
- The way a fibre is tied in as a mark was chosen with the same fibres that are evaluated in the next section, on PHerc0332 and PHercMANB. So were the weight of 4 for the witness in four scrolls (with the fibres of PHerc1451) and the strip that a fibre gets in the closed windings ([the versions](CHOICES.md)).
- The step costs and the weight of the fibres were measured on published windings of PHerc0139. `SHARE` and `SKIP` were chosen on slabs of Scroll 1, PHerc0139, PHerc0332 and PHerc1218, the first values of `TILT` and `RHO` also on four blocks of Scroll 1 against the July segments.
- The settings of PHerc0332 were chosen with the marks of PHerc0332. Its results show what the method can reach there, not how it does on a scroll that it has not seen.
- PHerc0257, 0813 and 1218 are counted with a public spacing field, the output of a neural network of the community. Scroll 1, PHerc0139, PHerc0332, PHerc0814, PHerc0826, PHerc1451 and PHercMANB are counted by the mass of the papyrus. For the scan of PHerc1447 there is no such field: it is numbered without a count.

## Fibres that people trace

The team's annotators trace individual fibres in VC3D, over centimetres and sometimes several times round the scroll, and link two fibres where they meet. The team publishes [the stores in which VC3D keeps them](https://dl.ash2txt.org/other/annotators/fibers_db/). On 27 December 2026 they held this many fibres in the parts of the scrolls that we have numbered: 306 in PHerc0332, 908 in PHerc0139, 759 in PHerc1451, 421 in PHercMANB and 910 in PHercParis4 (Scroll 1: the copy of 18 December), with the links that a person has set. We check the winding numbers in two ways. (Besides the [four unrollings](#all-unrollings-of-scroll-1) that others have published for several scrolls there are three more of PHerc0332: [VOLUTA](https://github.com/AndreasHad04/voluta-pherc0332) by AndreasHad, and nwc-spiral-20261222 and max-unroll-20261224 by SuperOptimizer, from the [community folder](https://dl.ash2txt.org/community-uploads/forrest/volcomp/PHerc0332/segments/) of the team's server.)

- *Along a fibre.* A fibre stays on its sheet, so along it the number may change only at the cut, where the count starts again. We follow every fibre from one piece of sheet to the next, with a point every half millimetre, and count the places where the number changes although it must not: there the numbers have **switched sheets**. This can be checked only where a numbered piece of sheet lies under the fibre, at 46 to 68 % of the points (in PHerc. 814 at 28 to 59 %). (A few points that seem to lie on the next sheet, because the scan does not show the right one there, do not count; a switch takes several millimetres.)
- *At a link.* The annotator says that both fibres lie on one winding there, or on two neighbouring ones. Do the numbers of the two fibres fit this? Links where one of the two has no number are left out.

> **Corrected on 28 December.** VC3D extends a line about 3 mm beyond the last point that somebody has placed, at both ends, and stores these guessed ends with it. Until then we had counted them as well: a fifth of the length. Most of the sheet switches of scrollturns, VOLUTA and sheetwalk that we had reported lay in them, for instance 85 of the 102 of scrollturns in PHerc0332. All tables here have been remade with only the part between the outermost points placed by a person, and only this part now goes in as a mark, as in the team's spiral fit.

| | | points of the fibres on a sheet with a number | one sheet switch in every | links on one winding that fit | links to a neighbour that fit |
|---|---|---|---|---|---|
| PHerc0332: 306 fibres, 15 m, 245 links | the team's best fit FR20, given about 280 traced fibres | 52 % | 880 mm | 165 of 191 | 18 of 20 |
|  | AxWraps 1.2.0 | 54 % | 822 mm | 181 of 198 | 17 of 22 |
|  | scrollturns | 52 % | 496 mm | 172 of 197 | 16 of 20 |
|  | max-unroll | 53 % | 245 mm | 175 of 200 | 14 of 18 |
|  | VOLUTA | 56 % | 164 mm | 181 of 203 | 21 of 23 |
|  | nwc-spiral | 48 % | 144 mm | 155 of 177 | 14 of 18 |
|  | sheetwalk | 55 % | 109 mm | 173 of 197 | 12 of 20 |
|  | TurnLinks by itself | 57 % | 76 mm | 168 of 198 | 13 of 19 |
|  | TurnLinks with scrollturns as its witness | 60 % | 378 mm | 179 of 204 | 17 of 20 |
|  | **TurnLinks, given these fibres and links** | 58 % | 8,762 mm | 189 of 206 | 17 of 21 |
| PHerc0139: 908 fibres, 53 m, 938 links | VOLUTA | 62 % | 130 mm | 630 of 692 | 94 of 124 |
|  | sheetwalk | 63 % | 88 mm | 618 of 706 | 88 of 119 |
|  | TurnLinks by itself | 65 % | 44 mm | 629 of 716 | 82 of 120 |
|  | TurnLinks with VOLUTA as its witness | 68 % | 111 mm | 659 of 745 | 98 of 129 |
|  | **TurnLinks with VOLUTA as its witness, given these fibres and links** | 68 % | none in 36 m | 645 of 749 | 94 of 129 |
| PHerc1451: 759 fibres, 31 m, 721 links | VOLUTA | 55 % | 116 mm | 417 of 467 | 119 of 156 |
|  | sheetwalk | 54 % | 71 mm | 364 of 439 | 112 of 156 |
|  | TurnLinks by itself | 55 % | 40 mm | 355 of 454 | 88 of 146 |
|  | TurnLinks with VOLUTA as its witness | 60 % | 101 mm | 428 of 484 | 125 of 168 |
|  | **TurnLinks with VOLUTA as its witness, given these fibres and links** | 60 % | none in 19 m | 416 of 486 | 125 of 169 |
| PHercMANB: 421 fibres, 18 m, 381 links | sheetwalk | 56 % | 109 mm | 208 of 233 | 60 of 87 |
|  | TurnLinks by itself | 58 % | 71 mm | 214 of 235 | 49 of 90 |
|  | TurnLinks with sheetwalk as its witness | 58 % | 97 mm | 218 of 245 | 60 of 88 |
|  | **TurnLinks, given these fibres and links** | 58 % | none in 10 m | 217 of 241 | 66 of 92 |
| PHercParis4: 910 fibres, 63 m, 409 links | TurnLinks with four others as witnesses, given the lines and patches of people | 65 % | 226 mm | 218 of 239 | 96 of 124 |
|  | the team's newest fit, September 2026, given these lines and patches | 46 % | 222 mm | 160 of 190 | 67 of 96 |
|  | scrollturns | 53 % | 100 mm | 199 of 208 | 96 of 116 |
|  | VOLUTA | 57 % | 94 mm | 223 of 229 | 100 of 114 |
|  | sheetwalk | 59 % | 58 mm | 197 of 221 | 101 of 120 |
|  | TurnLinks by itself | 61 % | 44 mm | 204 of 225 | 93 of 123 |
|  | the team's segments, July 2026 | 51 % | 30 mm | 177 of 197 | 72 of 100 |
|  | turncount | 49 % | 24 mm | 164 of 189 | 77 of 99 |
|  | TurnLinks with the four others as its witnesses | 62 % | 60 mm | 212 of 230 | 100 of 128 |
|  | **TurnLinks with four others as witnesses, given the lines and patches and these fibres and links** | 65 % | 10,306 mm | 226 of 240 | 99 of 126 |
| PHerc0814: 74 fibres, 2.2 m, 65 links (as of 30 December) | max-unroll | 36 % | 47 mm | 24 of 26 | 4 of 10 |
|  | TurnLinks with sheetwalk as its witness (0.5) | 52 % | 22 mm | 30 of 35 | 10 of 17 |
|  | sheetwalk | 28 % | 21 mm | 16 of 19 | 6 of 8 |
|  | **TurnLinks with sheetwalk as its witness, given these fibres and links** | 59 % | none in 1.3 m | 32 of 39 | 6 of 19 |

**PHerc. 814 came last, and nothing of ours was chosen with it.** Its fibres are short, and it is the hardest of the six: without them our numbers change sheets as often as sheetwalk's, every 2 cm, but they cover nearly twice as many of the points; max-unroll stays on its sheets twice as long. With the 74 fibres in the solve no switch is left along them, but a third of the links do not fit in the end (20 of 58; before 12 of 52), more than in any other scroll. So this one needs its annotators most: [200 places](https://github.com/marttibot/turnlinks-data/tree/main/places) are listed where the next fibre says the most. (max-unroll in its version of 28 December, led back from the new reconstruction with the registration of scroll-relink.)

Along a fibre, the best other unrolling of each scroll stays on its sheet much longer than TurnLinks alone: in PHerc0332 scrollturns nearly seven times as long, in PHerc0139 and PHerc1451 VOLUTA three times. (This is not because they have numbers for fewer points: in Scroll 1, counting only the points where both have one, TurnLinks alone switches as often as it does at all points.) At the links, too, the others are ahead in four of the first five scrolls.

So we let TurnLinks [use the best of them as a witness](USAGE.md#other-unrollings-as-witnesses), with a high weight (`SAY` 4; in Scroll 1 it uses four, each with 0.5). Then most of this difference disappears (not in Scroll 1), still without any human mark, and TurnLinks has a number for more points of the fibres than its witness.

**One after the other, as when somebody is tracing.** Each fibre and each link goes in as a mark ([how](USAGE.md#one-after-the-other-live): `live --watch` reads the store while somebody works in it). The pieces of sheet along a fibre are all tied to one of them, so that the fibre stays together, and a link ties two whole fibres to each other ([why](CHOICES.md)). We gave TurnLinks all fibres of five scrolls in this way, always starting from a version made before any fibre (three of them are [ready to download](DATA.md#solved-scrolls): PHerc0332 by itself, PHerc1451 with VOLUTA, Scroll 1 with four witnesses and the lines and patches), and then the links between them:

| | fibres | time for all fibres | half of them within | the longest | changed something | sheet switches along them, before | after all fibres | after the links, too | links that fit, before | after |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc0332, by itself | 306, 15 m | 2 minutes | 0.05 s | 9 s | 73 | 113 | **2** | **1** | 181 of 217 | 206 of 227 |
| the same, with scrollturns as its witness | 306, 15 m | 2 minutes | 0.13 s | 7 s | 19 | 24 | **0** | **0** | 196 of 224 | 201 of 226 |
| PHercMANB, by itself | 421, 18 m | 11 minutes | 0.09 s | 66 s | 90 | 144 | **0** | **0** | 263 of 325 | 283 of 333 |
| the same, with sheetwalk as its witness | 421, 18 m | 8 minutes | 0.16 s | 107 s | 68 | 106 | **0** | **0** | 278 of 333 | 271 of 335 |
| PHerc0139, with VOLUTA as its witness | 908, 53 m | 22 minutes | 0.17 s | 34 s | 202 | 323 | **1** | **0** | 757 of 874 | 739 of 878 |
| PHerc1451, with VOLUTA as its witness | 759, 31 m | 6 minutes | 0.10 s | 44 s | 121 | 187 | **0** | **0** | 553 of 652 | 541 of 655 |
| Scroll 1, with four witnesses and the lines and patches of people | 910, 63 m | 20 minutes | 0.39 s | 47 s | 130 | 182 | **4** | **4** | 314 of 363 | 325 of 366 |

*One CPU core, on a machine that was also doing other work. Time: the solver's, for one fibre, with all of them given one after the other. PHercMANB is pressed flat, but neatly. A fibre that comes alone, as the first of a session, can take longer: of 43 tried in PHerc. 332, numbered from the scan alone, half took under 0.03 s, four over 10 s, and the longest 134 s.*

So with marks the picture is reversed. Along these fibres there are 9 sheet switches in FR20, the team's best fit of PHerc0332, which was made with about 280 traced fibres, and none or 1 in TurnLinks; in Scroll 1 132 in the team's newest fit, which was made with the lines and patches of people, and 4 in TurnLinks, which had those as well as these fibres (without the fibres: 182). The fibres were given to TurnLinks, so this only says how well it keeps to its marks.

**And in the files to download?** `PHerc..._best` were solved with all fibres and links at once ([what is left in them](MORE_RESULTS.md#four-whole-scrolls)). What matters for reading is their closed windings, and these can be evaluated like the surfaces of the others: in `PHerc0332_best` there are 2 sheet switches along the fibres (one in 4.2 m), in `PHercMANB_best` there are 2 sheet switches along the fibres (one in 5.2 m), in `PHerc1451_best` there are 5 sheet switches along the fibres (one in 3.9 m), in `PHerc0139_best` there are 10 sheet switches along the fibres (one in 3.6 m), in `PHercParis4_best` there are 9 sheet switches along the fibres (one in 4.6 m).

**The links** fit no better in the end than before: 383 of 2,460 do not fit, and before it was 348 (every scroll counted once, with its witness). Why? In the three files `PHerc0332_best`, `PHerc1451_best` and `PHercMANB_best` it is 178 of 1,220. Of these, 174 join a fibre along the scroll, which lies on the back of its sheet, to one that goes round, and 168 are off by one winding. We looked for the sheet on which the fibre along the scroll would have to lie by such a link: at half of these links a piece of it was detected along 5 % of the fibre or less. So two sheets are pressed together there, only the other one was detected, and the fibre is attached to that one. The numbers of the sheets can still be right.

The annotators are not wrong there. On one winding the fibre along the scroll has to run outside the other one, on the back of the same sheet; at a link to the neighbouring winding it has to run inside, on the back of the sheet before. This can be checked without any number. In four scrolls (all but Scroll 1) it holds at 1,901 of the 1,922 links between two such fibres, and at 257 of the 263 that do not fit our numbers. Over all five stores 31 of 2,736 links stand out, for this reason or because the two fibres do not come close to each other: [the list, with pictures](LINKS.md). `live --watch` reports such a link as soon as it is set. (All of them were given to TurnLinks here, like the others.)

[![PHerc. MANB as one sheet: where the winding number has changed, and the fibres](figures/manb_fibres.jpg)](figures/manb_fibres.jpg)<br>
*What these fibres have changed, one after the other in the order in which they were traced, each link as soon as both of its fibres were there. Orange: this papyrus lies one winding further out than before the first fibre. Blue: one further in. In the end 25 % of the sheet has a different number, and 53 % of that lies more than 1 cm from any fibre. The picture shows changes, not proven corrections: how right they are away from the fibres is the next question.*

A single fibre can move much of a roll: with fibre 63 of this film, and its link, 30 % of all pieces of sheet got a different number, and with fibre 145, 23 % of all pieces went back. For such a part the scan supports one count nearly as much as the other, and one fibre decides. So the page flags every mark that moves more than 3 % of a scroll, so that somebody can look at it.

PHerc1451 is one of the scrolls in which the annotators are tracing at present, and TurnLinks alone is the weakest of the three there. So there it uses VOLUTA as a witness, with a weight of 4, which was chosen with these fibres. This version, from before any fibre, is [ready to download](DATA.md#solved-scrolls).

At a crack near plane 34,900 the [author of VOLUTA](https://github.com/AndreasHad04/voluta-pherc1451/blob/86d424eb4d/README.md#L65-L66) advises subtracting one from the numbers of windings 20 to 51 below it (29 December). The first [warning](https://github.com/AndreasHad04/voluta-pherc1451/blob/722bb4abe9/README.md#L66), drawn from the lengths of the windings, preceded our run.

Our run without witnesses or traced fibres gives some support to that advice. We compared our numbers with VOLUTA's at about 700,000 pieces of sheet, and took for each of its windings the commonest difference below the crack (planes 24,000 to 33,500) and above it (36,000 to 46,000). For the 32 windings from 20 to 51 it is one lower below in 28, two lower in three, and unchanged in one. For the windings 55 to 61, which are called right there, it is unchanged in all seven. But it also falls by one at 15 to 19 and 52 to 54, where no change is advised or no number is known, and rises by one at most windings further out. The commonest difference stands for 40 to 97 % of the pieces of a winding. These are differences between counts in broad bands; they cannot tell where exactly a sheet changes, or which number is right.

For sheetwalk relative to VOLUTA we saw no such shift from 20 to 70. Even in TurnLinks the step disappeared when we used VOLUTA on each side and left out only its links across the crack. So the numbers in `PHerc1451_best` and in the solved run may be one too high on some sheets below the crack. The fibres that people have traced across it do not settle the question: on the inner windings the count stays the same, and six fibres on VOLUTA's windings 38 to 66 give 0, 0, 1, 3, 6 and 7 windings more above than below. A trace that follows a known sheet across the crack would help to check that winding.

The first of the two checks for the unrollings of Scroll 1, with 645 fibres that the team keeps for tests, 51 m in total. Most of them run along patches that people have verified, so for the two results that were given these patches this is not a test on unseen ground:

| Scroll 1, 645 fibres | points on a sheet with a number | sheet switches | one in every | fibres of 1 cm or more without any |
|---|---|---|---|---|
| scrollturns | 52 % | 279 | 95 mm | 449 of 631 |
| VOLUTA | 56 % | 309 | 92 mm | 421 of 631 |
| TurnLinks, with the four others as witnesses | 61 % | 561 | 55 mm | 325 of 631 |
| sheetwalk | 58 % | 535 | 55 mm | 333 of 631 |
| TurnLinks by itself | 60 % | 750 | 41 mm | 259 of 631 |
| the team's segments, July 2026 | 51 % | 911 | 28 mm | 214 of 631 |
| turncount | 49 % | 1,072 | 23 mm | 179 of 631 |
| *given these patches:* the team's newest fit, September 2026 | 46 % | 56 | 418 mm | 592 of 631 |
| *given these patches:* TurnLinks with the witnesses and all lines and patches of people | 65 % | 100 | 330 mm | 566 of 631 |

So our numbers count the windings well, but slip from one sheet to the next more often than those of VOLUTA, scrollturns and sheetwalk. This is the kind of mistake that a mark corrects.

### Do fibres help away from their own line?

After these marks the numbers are right along the fibres that were given. That is no test. So we gave TurnLinks every second fibre of a scroll and evaluated it along the others, and then the other way round:

| | fibres given | sheet switches along the others, before | after | along the given ones, after | time for one half |
|---|---|---|---|---|---|
| PHercMANB | 208 and 208 | 144 (one in 71 mm) | **147** (70 mm) | 0 of 144 | 7 minutes |
| PHerc0332 | 153 and 153 | 113 (one in 76 mm) | **106** (81 mm) | 2 of 113 | 3 minutes |

No: along the others there are about as many sheet switches as before. A fibre is a line on one sheet, and the others lie millimetres or centimetres away from it, often on other windings. The solver satisfies a mark at the lowest cost. The sheet closes at the fibre, and where it still has to be torn, the tear goes to the cheapest place, sometimes across another fibre. So fibres have to be traced where the numbers are wrong ([below](#which-fibre-first)). Marks that carry a number are a little different, because a number applies to the whole scroll: given 161 of the numbered fibres of PHerc0332, the numbers along 22 others are right at 89 instead of 73 % of their points.

**Marks that carry a count reach further.** Without any mark, scrollturns counts PHerc0332 best. Can marks beat it where nobody has set one? We started TurnLinks from it, as a witness with a high weight (`SAY` 4), held back a fifth of all 182 numbered fibres, five times, a different fifth each time, and let the others play a person who counts the sheets from the core to the rim. Where that count and the numbers differ by the same amount at three heights or more, the person says once for all these heights that [a winding is missing there all the way round](#a-count-that-holds-all-the-way-round). Then come the fibres with their numbers. Evaluated along the fibres that were held back ([held_back.py](../src/eval/held_back.py)):

| along the fibres held back | right number | right or one off | points with a number |
|---|---|---|---|
| scrollturns, no mark | 93 % | 98 % | 11,590 |
| TurnLinks, started from scrollturns, no mark | 91 % | 98 % | 13,044 |
| after 1 to 2 counts all the way round | 94 % | 99 % | 13,024 |
| and after the fibres with their numbers | **95 %** | 100 % | 12,997 |
| TurnLinks by itself, no mark | 60 % | 94 % | 12,392 |
| after 4 counts all the way round | 84 % | 99 % | 12,300 |
| and after the fibres with their numbers | **88 %** | 99 % | 12,280 |

So a count that holds all the way round, given at several heights in one mark, helps far away from where somebody has counted, while one that is given at a single place does not ([below](#a-count-that-holds-all-the-way-round)). `PHerc0332_best` was made in this way, with all fibres.

### Which fibre first?

Most of these fibres say what the numbers already said. Something changed for 73 of 305 in PHerc0332, 90 of 412 in PHercMANB, 130 of 908 in Scroll 1. Can the program say beforehand where a fibre is needed? `live --places` lists the places where most of the clear links lie between two pieces of sheet with different numbers. We gave all fibres again, in the order in which people had traced them, at random, and those first that pass within 1.5 mm of the most doubtful places. In between we counted the sheet switches along all of them, also along those not yet given:

| PHerc0332: fibres given | none | 40 | 100 | 140 | 200 | all 306 |
|---|---|---|---|---|---|---|
| as they were traced | 113 | 91 | 79 | 70 | 24 | 2 |
| at random | 113 | 107 | 76 | 67 | 36 | 2 |
| at random, once more | 113 | 99 | 80 | 52 | 36 | 2 |
| the most doubtful places first | 113 | 91 | 34 | 25 | 12 | 2 |

| PHercMANB: fibres given | none | 30 | 90 | 180 | 270 | all 421 |
|---|---|---|---|---|---|---|
| as they were traced | 144 | 112 | 93 | 54 | 41 | 1 |
| at random | 144 | 144 | 133 | 86 | 47 | 0 |
| the most doubtful places first | 144 | 130 | 89 | 38 | 8 | 0 |

In PHerc0332 the first 100 fibres at doubtful places remove nearly as many sheet switches as the first 180 that people traced, in PHercMANB 180 nearly as many as 300. (A fibre repairs its own line and little else. So this says how soon the wrong places are found, not that a fibre there helps others more.) In PHercMANB the very first ones gain little: only at 6 of the 30 heaviest places does one of these fibres run along the torn sheet itself, elsewhere the closest one runs past it on another sheet. (A fibre that is traced at the place itself should do more, but we could only give those that people had traced anyway. The order also matters a little for the end, because a fibre finds its sheet more easily where the numbers are right.) *To repeat it: `traced.py RUN FIBRES --give --order doubtful --every 20`, or `--order traced`.*

### And the number itself?

**A fibre does not say which winding it lies on.** The team has counted that, and has given most of the fibres of PHerc0332 a number in the count of the whole scroll, in two sets for tests. Evaluated along these fibres, with one free constant:

| PHerc0332, points on the numbered fibres | right number | right or one off |
|---|---|---|
| *given the numbers of most of these fibres:* the team's fit FR20 | 97 % | 100 % |
| scrollturns | 93 % | 98 % |
| AxWraps 1.2.0 | 93 % | 100 % |
| TurnLinks by itself | 60 % | 94 % |
| max-unroll | 52 % | 89 % |
| VOLUTA | 50 % | 63 % |
| sheetwalk | 50 % | 65 % |
| nwc-spiral | 48 % | 83 % |

Given without their numbers, the fibres repair the sheets but hardly the count; one answer to a question about the count [brings back a winding that is missing](#a-count-that-holds-all-the-way-round).

**The team's own test.** The team trains its spiral fits on one part of these fibres and tests them on the other, 22 fibres. So we gave TurnLinks only the first part (231 fibres that were in the annotators' store in December, 160 of them numbered, and the links between them), solved the scroll in the same way as `PHerc0332_best`, with counts all the way round where they show that a winding is missing, and evaluated it along the second part:

| the team's 22 test fibres: points with the right number | before | with the training fibres |
|---|---|---|
| TurnLinks from the scan alone | 73 % | **89 %** |
| TurnLinks with scrollturns as a witness | 92 % | **96 %** |
| scrollturns | 93 % | |
| the team's fit FR20, with these training fibres, 181,000 automatic ones and 50,789 patches | | 88 % |
| AxWraps 1.2.0, out since 31 December | 96 % | |

The other measures of this test, and its own way of evaluating along the fibres, are in [section 4](#the-teams-benchmark-for-every-unrolling). With the fibres given one after the other, without counts all the way round, it was 73 and 89 %. ([traced.py](../src/eval/traced.py) computes all this. The shares are higher than at [single points](#4-pherc0332-against-the-teams-anchors), because a single point often hits the next sheet.) These tests with numbers use an earlier export of 255 fibres; 183 of them have a number, and one of these has too few points placed by a person. FR20 (with [its new surfaces](../src/eval/fr20.py)) and AxWraps were asked [on 31 December](https://github.com/marttibot/turnlinks/actions/runs/52977478979), with all 306. With all 306 fibres, and the team's numbers of 194 of them, this scroll is [ready to download](DATA.md), as `PHerc0332_best`, PHerc0139 as `PHerc0139_best`, PHerc1451 as `PHerc1451_best`, PHercMANB as `PHercMANB_best`.

## 1. Side by side

All places here were chosen by a rule, not by eye.

**Writing.** Three places at half the height of Scroll 1, straight down from the umbilicus, a quarter, half and three quarters of the way out (counted in our windings). Papyrus from the CT, writing from the team's 3D ink prediction of 26 September 2026, read along all surfaces in the same way
and at the same depth. Ours are cut out of the long page, so they are laid flat. The others are shown as they were published: single windings, with a gap from each to the next.

![Three places of Scroll 1, unrolled three times](figures/scroll1_side_writing.jpg)

*10.4 x 14.6 cm each. Pale: no sheet was detected there, our surface follows its neighbours. The pictures are a technical test of the unrolling; we do not read, transcribe or interpret the text ([section 6](MORE_RESULTS.md#6-the-surfaces-of-scroll-1)).*

A quarter and half of the way out, all three show the same sheets. Three quarters of the way out, where the sheets are crushed and the three count differently, they show three different ones.

**Fibres.** The same places on the surfaces of TurnLinks and of others: on Scroll 1 sheetwalk, VOLUTA and the team, on PHerc0332 sheetwalk, scrollturns and the team, on PHerc1447 the team's published segments. They lie at a quarter, half and three quarters of the height, and on the winding a quarter, half and three quarters of the way out, always in the direction down from the core. On PHerc1447 they are the middles of the
three segments that the team has published with letters. On the left of every picture: the scan with the windings of the method, 4.2 mm wide; the red winding is the one laid flat next to it, 11 x 5.2 mm. All methods are laid flat by the same rule, one plane of the scan per row, and read at the same depth, that of the brightest
papyrus. White: no surface. Bluish: no sheet was detected there, our surface follows its neighbours. Black: the surface runs through air.

![Scroll 1](figures/side_scroll1.jpg)

![PHerc0332](figures/side_pherc0332.jpg)

*FR20 is the team's best published fit of this scroll. Its surfaces are not published. We made them from its published weights with [a small program of our own](../src/eval/fr20.py), which needs no PyTorch and no GPU.*

![PHerc1447](figures/side_pherc1447.jpg)

**Along a fibre.** The middle 12 cm of the longest fibre that somebody has traced round each scroll (one that doubles back is left out), on the closed windings of several programs: 12 mm high, laid flat, the scan at the depth of the brightest papyrus. The fibre runs between the two lines. Yellow: this winding follows it. Red: there the program has it on another winding. TurnLinks was given these fibres, FR20 about 280 fibres of its scroll, the others none. Single points do not count, only two millimetres or more. (In PHerc. MANB our closed windings lose this fibre where the sheet [folds back on itself](#10-what-goes-wrong). The numbers of the pieces under it are the same all along.)

![The papyrus along a traced fibre in five scrolls, on the windings of several programs](figures/along_fibres_all.jpg)

And along all fibres? A fibre that goes round the scroll lies on the front of one sheet, however often it goes round. So all of it should lie on one winding. Every half millimetre [along.py](../src/eval/along.py) looks for the nearest closed winding, whether or not a piece of sheet was detected there. As a share of the length of all fibres that go round:

| | closed windings of | of the way on the fibre's own winding | on another one | without a surface | places on another one | fibres of 1 cm or more that never leave their winding |
|---|---|---|---|---|---|---|
| PHerc0332: 176 fibres, 9.8 m | sheetwalk | 87.3 % | 10.5 % | 2.2 % | 282 | 52.0 of 144 |
|  | TurnLinks by itself, no mark | 88.1 % | 10.7 % | 1.2 % | 246 | 50.0 of 144 |
|  | VOLUTA 1.1, its finer files | 91.9 % | 5.4 % | 2.7 % | 134 | 90.0 of 144 |
|  | scrollturns | 94.9 % | 1.6 % | 3.5 % | 36 | 118.0 of 144 |
|  | the team's fit FR20, with about 280 fibres | 96.0 % | 0.8 % | 3.3 % | 20 | 130.0 of 144 |
|  | AxWraps 1.2.0, of 31 December | 96.7 % | 2.4 % | 0.9 % | 65 | 103.0 of 144 |
|  | TurnLinks, `PHerc0332_axwraps`: AxWraps corrected with these fibres | 97.9 % | 1.3 % | 0.8 % | 44 | 113.0 of 144 |
|  | **TurnLinks, `PHerc0332_best`, with these fibres** | 98.3 % | **0.6 %** | 1.1 % | 23 | 125.0 of 144 |
| PHerc0139: 517 fibres, 27.6 m | TurnLinks by itself, no mark | 81.6 % | 14.8 % | 3.6 % | 857 | 137.0 of 449 |
|  | VOLUTA | 85.4 % | 6.3 % | 8.3 % | 357 | 252.0 of 449 |
|  | sheetwalk | 87.0 % | 10.3 % | 2.7 % | 693 | 173.0 of 449 |
|  | **TurnLinks, `PHerc0139_best`, with these fibres** | 94.7 % | **2.0 %** | 3.2 % | 203 | 333.0 of 449 |
| PHerc1451: 381 fibres, 17.6 m | sheetwalk | 83.6 % | 13.4 % | 3.0 % | 593 | 85.0 of 282 |
|  | VOLUTA | 85.6 % | 7.2 % | 7.2 % | 312 | 127.0 of 282 |
|  | **TurnLinks, `PHerc1451_best`, with these fibres** | 95.6 % | **2.1 %** | 2.3 % | 125 | 210.0 of 282 |
| PHercMANB: 251 fibres, 8.4 m | sheetwalk | 87.0 % | 9.7 % | 3.3 % | 152 | 132.0 of 213 |
|  | VOLUTA, of 29 December | 90.3 % | 5.7 % | 4.0 % | 94 | 171.0 of 213 |
|  | **TurnLinks, `PHercMANB_best`, with these fibres** | 96.2 % | **1.7 %** | 2.1 % | 36 | 189.0 of 213 |
| Scroll 1: 567 fibres, 38.8 m | scrollturns | 73.6 % | 7.7 % | 18.7 % | 641 | 266.0 of 539 |
|  | VOLUTA | 80.7 % | 8.7 % | 10.7 % | 658 | 275.0 of 539 |
|  | sheetwalk | 81.0 % | 15.2 % | 3.8 % | 1366 | 126.0 of 539 |
|  | the team's newest fit, with lines and patches | 89.1 % | 6.3 % | 4.6 % | 712 | 296.0 of 539 |
|  | **TurnLinks, `PHercParis4_best`, with these fibres** | 96.7 % | **1.3 %** | 2.0 % | 194 | 407.0 of 539 |

*Each fibre is assigned to the winding on which most of it lies. On another one: stretches of 2 mm or more. Without a surface: none within half the distance to the next sheet. (Until 29 December such a place next to a single surface counted as the next winding, a bug that Astra found; so the numbers of all programs have changed a little. On 31 December we asked all published windings [once more](https://github.com/marttibot/turnlinks/actions/runs/52967442074), read in full: see the note [at the top](#in-short). The rows that changed by more than a few tenths have the new values, and two are new.) FR20, the versions of TurnLinks with fibres, and in Scroll 1 also the newest fit had human marks, the others did not. Fibres along the scroll lie on the back of their sheet, nearly as close to the front of the next one, so they are left out here (on `PHerc..._best` 6.2 % of their length lies nearer to another winding).*

These pictures show how well each surface follows a sheet. They do not show who has the right number: the sheets look alike, and at some of the places one program lies on the next sheet ([who is right, and how often](#all-unrollings-of-scroll-1)). At the folded place a quarter of the way out in Scroll 1, sheetwalk follows its sheet better than we do.

## 2. Scroll 1 (PHercParis4) against people

We gave TurnLinks the surface prediction, the CT, and the published umbilicus, but no patch, point or segment. The sheets are counted by their mass alone. We used planes 1536 to 9120 of the 19.2 µm level: 14.6 cm of height, 13.3 million pieces of sheet. This is 84 % of the papyrus of the scroll. The 2.4 cm below it are crushed, and we left them out.

### Two marks on one line

The team publishes the inputs of its spiral fit for this scroll. Among them are 256 lines across the sheets, on which people have given a number to every sheet that is crossed (254 count within the line, 2 in the numbers of the whole scroll). Take two marks of one line: how many windings lie between them? There are 16,269 such pairs in
`relative_windings.json`. [windsync](https://github.com/mevlanayalcin/vesuvius-windsync) reports the same test; its numbers below are from its page of 22 December 2026. The newest published fit (26 September 2026) has these lines among its published inputs. We do not know whether the July segments were made with them. The lines lie between planes 3,264 and 8,626.

| | TurnLinks: numbers | TurnLinks: surfaces | windsync | newest published fit | July 2026 |
|---|---|---|---|---|---|
| pairs that have a count | 16,029 (98.5 %) | 16,009 (98.4 %) | 16,230 (99.8 %) | 15,358 (94.4 %) | 15,548 (95.6 %) |
| **the count is right** | **92.6 %** | **94.9 %** | 73.1 % | 94.7 % | 94.5 % |
| right or one winding off | 98.5 % | 98.7 % | 96.3 % | 99.1 % | 99.1 % |
| mean error, windings | 0.09 | 0.07 | 0.42 | 0.06 | 0.06 |
| marks 1 or 2 windings apart: right | 93 % | 95 % | 89 % | 93 % | 95 % |
| 3 to 5 windings apart | 90 % | 92 % | 79 % | 92 % | 92 % |
| 6 to 15 | 91 % | 94 % | 73 % | 96 % | 94 % |
| more than 15 | 96 % | 99 % | 51 % | 98 % | 98 % |

By the distance between the two marks, and by the position of the inner one (in our windings, the same marks for all; the team's numbers are 99 higher):

| inner mark on windings | -90 to -76 | -75 to -61 | -60 to -46 | -45 to -31 | -30 to -16 | -15 to -1 | 0 to 14 | 30 to 44 |
|---|---|---|---|---|---|---|---|---|
| pairs | 4,929 | 5,763 | 2,274 | 1,911 | 331 | 331 | 247 | 64 |
| TurnLinks: right | 100 % | 99 % | 91 % | 86 % | 65 % | 69 % | 74 % | 88 % |
| TurnLinks: right or one off | 100 % | 100 % | 98 % | 95 % | 89 % | 98 % | 98 % | 100 % |
| newest published fit: right | 99 % | 99 % | 92 % | 86 % | 54 % | 66 % | 41 % | 96 % |
| July 2026: right | 100 % | 99 % | 91 % | 86 % | 56 % | 67 % | 53 % | 68 % |

- In the inner part, up to winding -61, nearly every pair is right, across up to 51 windings.
- Further out, all results get worse at the same places. **Between windings -30 and 14, where the sheets are crushed into each other, 69 % of our pairs are right**, and 56 and 60 % of those on the published surfaces.
  These are only 66 lines, too few to tell the three results apart: when whole lines are resampled at random, the lead over the newest fit lies between -6 and +32 points.
- Beyond winding 15 there are only a few marks (from 15 to 29 only 25 pairs, too few for the table), and in the lowest 23 % of the height (28 % of our area) there are none. The scroll is crushed there: 47 % of our surface has no detected sheet under it, against 23 % further up, and on only 6 to 20 % of the area our number is the same as in the two published results.

**Checked again by a second program.** A checker (an AI agent that had not seen our test) wrote its own: the exact distance from every mark to the triangulated surfaces, and the windings followed along the line. It finds the same 254 lines and 16,269 pairs. TurnLinks / newest fit / July 2026:

| a surface counts within | all pairs; a mark without a surface counts as wrong | only pairs of which both marks lie on a surface |
|---|---|---|
| 30 µm | 74.0 / 61.9 / 60.8 % | 95.4 / 96.6 / 96.2 % |
| 63 µm | 92.6 / 84.1 / 87.7 % | 95.5 / 95.1 / 94.5 % |
| 120 µm | 93.8 / 90.7 / 91.0 % | 94.7 / 92.8 / 92.6 % |
| at any distance | 94.1 / 91.6 / 91.7 % | the same |

Our own program measures to the plane of the nearest vertex and is a little more generous, above all to the published results. On the 13,458 pairs that all three can count at 63 µm, 97.0, 96.0 and 95.8 % are right.
So on these lines the three results count about equally well, and TurnLinks has a surface near more of the marks. The ten longest lines hold half of all pairs, so a difference of one or two points decides nothing.

Every sheet of a line is right on 66 of 84 lines over 8 windings or more (newest fit 62 of 83, July 64 of 84). The four longest, laid out straight:

![Four lines that people counted by hand](figures/scroll1_counted_by_hand.jpg)

*Yellow: the sheets as a person numbered them. Blue: our windings at the same sheets, both beginning at 1. Red: a sheet with a wrong number. A dash: none of our surfaces is near this mark.*

### All unrollings of Scroll 1

Since 23 December 2026 others have also published unrollings of this whole scroll: [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (136 windings), [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) by AndreasHad (133), [turncount](https://github.com/YKZidan/turncount) by Youssef Zidan (129) and [scrollturns](https://github.com/NikhilGogu/scrollturns) by Nikhil Gogu (136). All four were made without human marks, like ours. (We know of no published result of the team's [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md), so it is in none of these tables.) We evaluated all these surfaces in the same way, as they were on 26 December. (On 27 December the author of VOLUTA wrote that the lowest 5 cm of its windings, below plane 2,875 of the 19.2 µm level, continue on wrong sheets. Version 1.2 of 28 December gives this part without numbers.)

| pairs of marks on one line: the number of windings between the two is right | TurnLinks | sheetwalk | VOLUTA | turncount | scrollturns | the team's July segments | the team's newest fit |
|---|---|---|---|---|---|---|---|
| only pairs of which both marks lie on a surface | 94.9 % | 95.0 % | **95.3 %** | 86.1 % | 94.5 % | 94.5 % | 94.7 % |
| ... of these only neighbouring marks | 96.2 % | 96.7 % | 96.7 % | **96.9 %** | 96.1 % | 95.5 % | 94.4 % |
| all pairs; a mark without a surface counts as wrong | **93.4 %** | 93.0 % | 91.7 % | 79.0 % | 84.2 % | 90.3 % | 89.4 % |
| all pairs whose inner mark lies on our windings -92 to -61 (10,809) | **99.6 %** | 99.1 % | 96.6 % | 88.3 % | 91.4 % | 98.6 % | 97.0 % |
| all pairs whose inner mark lies on our windings -60 to -46 (2,290) | 90.1 % | 91.0 % | **91.5 %** | 59.2 % | 78.1 % | 84.3 % | 87.6 % |
| all pairs whose inner mark lies on our windings -45 to -31 (1,974) | **83.5 %** | 81.4 % | 81.6 % | 64.5 % | 63.9 % | 75.8 % | 78.3 % |
| all pairs whose inner mark lies on our windings -30 to 14 (946) | **67.1 %** | 57.5 % | 60.6 % | 55.3 % | 63.3 % | 48.1 % | 37.2 % |

*The same 254 lines and 16,269 pairs as above. The zones are those of our windings, the same marks for all. Only 66 lines cross the last zone, so a few points there mean little.*

TurnLinks and sheetwalk agree on 92.7 % of all pairs, and there they are right in 97.5 % of the cases. Where they differ, TurnLinks is right in 46 % of the cases, sheetwalk in 38 %, and in the rest neither is. A majority vote of the three (TurnLinks, sheetwalk, VOLUTA) would be right for 95.4 % of the pairs. So the unrollings make different errors, and it is worth using all of them ([below](#several-unrollings-in-one-solve)).

| 22,563 verified patches | TurnLinks | sheetwalk | VOLUTA | turncount | scrollturns | the team's July segments | the team's newest fit |
|---|---|---|---|---|---|---|---|
| 702 large ones: area on one winding | 81.4 % | 86.8 % | 89.8 % | 65.5 % | 90.8 % | 79.7 % | **93.9 %** |
| 21,861 small ones: area on one winding | 95.7 % | 95.7 % | 96.7 % | 85.1 % | **97.6 %** | 92.9 % | 96.6 % |
| two that touch: one winding apart | 93.1 % | **94.0 %** | 92.1 % | 92.8 % | 92.6 % | 91.5 % | 88.8 % |

![Where eight results for Scroll 1 are right, three of them ours](figures/scroll1_where_right.jpg)<br>
*The verified patches on the whole of Scroll 1, all windings side by side from the core to the rim. Red: this place lies on a different winding from most of its patch, so a sheet is torn or two are mixed up here. Grey: no surface.*

### Where two results count differently

Most pairs of marks are counted the same by all. So we looked only at the others: two marks on one line, at most two sheets apart, between which two results count differently. Which of the two do the people agree with ([who_is_right.py](EVALUATION.md))?

| TurnLinks against | TurnLinks counts more: pairs of marks | people agree with TurnLinks | with the other | TurnLinks counts less: pairs of marks | with TurnLinks | with the other | all decided cases: TurnLinks is right |
|---|---|---|---|---|---|---|---|
| the newest fit | 143 on 67 lines | 71 | 62 | 107 on 51 lines | 78 | 18 | 65 % (57 to 74) |
| July 2026 | 136 on 58 lines | 61 | 67 | 89 on 41 lines | 55 | 31 | 54 % (46 to 62) |

*In a few pairs neither of the two is right. In brackets: the range that contains 90 % of the values when whole lines are resampled at random. With the exact distances of the second program: 62 % (53 to 71) and 53 % (44 to 60).*

So against the newest fit TurnLinks is right more often, although the fit had these marks among its inputs. Against July it is about even. **But where TurnLinks counts a winding more than the newest fit, it is right only about half of the time.**

Of the 2,229 marked sheets, 27 have no surface of TurnLinks within 63 µm, 111 have none of the newest fit, and 82 none of July. From one marked sheet to the next the number rises by one in 96.2, 94.5, 95.5 % of the steps (in the same order). It rises by more, so that a sheet is counted twice, in 3.1, 3.7, 3.2 %, and it stays the same in 0.8, 1.8, 1.3 %.

### The tests that are used for spiral fits

[windsync](https://github.com/mevlanayalcin/vesuvius-windsync) has run the team's `fit_spiral.py` on a part of this scroll (planes 8500 to 17000 of the 9.6 µm level, 8 cm) without human annotations, and evaluated the fits on the marks that were held back. `src/eval/fits.py` applies the same tests to
surfaces of any origin: the same marks, the same pairs, the same 361 patches. The values of the fits are means of three runs of 4,000 steps, from the result files in its repository (22 December 2026).

| | fit from fibres and the team's neural rays | fit from fibres and windsync's field | TurnLinks: the field, evaluated like a fit | TurnLinks: surfaces | newest published fit, with annotations | July 2026 |
|---|---|---|---|---|---|---|
| 14,663 pairs of marks on a line: right | 40.6 % | 56.6 % | 93.3 % | 94.5 % | 94.9 % | 94.5 % |
| right or one off | 72.1 % | 89.6 % | 98.4 % | 98.6 % | 99.2 % | 99.1 % |
| mean error, windings | 1.20 | 0.69 | 0.19 | 0.08 | 0.06 | 0.06 |
| 73,674 pairs of marks on one winding: the same number | 32.8 % | 62.1 % | 97.6 % | 97.7 % | 90.2 % | 97.2 % |
| 51 marks with an absolute winding: right | 53.6 % | 68.6 % | 96.1 % | 98.0 % | 98.0 % | 98.0 % |
| 618 evaluation fibres: drift of the number along 1,000 voxels (9.6 mm), median | 1.02 | 0.59 | 0.15 | 0.15 | 0.17 | 0.20 |
| jumps to another winding along 1,000 voxels | 8.7 | 7.8 | 4.6 | 5.2 | 2.5 | 5.2 |
| 361 verified patches: area on the right winding and at most 58 µm away | 16.0 % | 31.5 % | 91.8 % | 92.2 % | 84.6 % | 83.5 % |
| pairs of marks on a line that both have a number | 100 % | 100 % | 100.0 % | 98.4 % | 94.4 % | 96.1 % |

*A fit has a winding number with a fraction at every place, and so has the field behind our surfaces; these three columns are evaluated by the same rule, at every mark. The last three columns are surfaces: a mark has a number if one of them lies within 63 µm.
"The same number" and "right" mean less than half a winding away. The patches are measured strictly, as in the team's `satisfaction_metrics.py`: for surfaces and for our field the nearest winding must be the right one, for the fits the place must also lie within 0.45 spacings of it.
The newest published fit has these patches and marks among its inputs. windsync made these fits to compare two kinds of input, not to reach the best fit: 4,000 steps, where the team's default is 30,000.*

### Single marks, by the team's own rule

[OneSheet](https://github.com/praysimanjuntak/onesheet) and [windcon](https://github.com/praysimanjuntak/windcon) run the team's spiral fit in two parts of Scroll 1, each 9.6 mm high, and check the human marks one by one, as the fit itself does for its inputs
(`get_unattached_pcl_satisfied_counts` in the team's `satisfaction_metrics.py`): the marks of a line belong together, the median says on which winding the line lies, and a mark is right if it is within 0.45 windings of that and at most 58 µm (6 voxels) from the surface.
`src/eval/fits.py --lines 9900:10900,13400:14400` evaluates any set of surfaces in this way. Marks without a surface near them count as wrong.

| marks on the right winding and at most 58 µm from it | best fit without annotation | best fit with patches that people have verified | **TurnLinks: the field, evaluated like a fit** | TurnLinks: surfaces | the team's newest fit | the team's July segments |
|---|---|---|---|---|---|---|
| planes 9,900 to 10,900: arcs along one winding (47 lines, 1,656 marks) | 79.0 % | 83.3 % | **93.1 %** | 94.1 % | 70.9 % | 88.4 % |
| planes 9,900 to 10,900: lines across the windings (34 lines, 214 marks) | 71.7 % | 72.3 % | **90.2 %** | 90.7 % | 84.1 % | 87.9 % |
| planes 9,900 to 10,900: fibres (292 lines, 13,658 marks) | 39.6 % | 41.2 % | **51.4 %** | 55.5 % | 60.1 % | 44.0 % |
| planes 13,400 to 14,400: arcs along one winding (8 lines, 273 marks) | 86.8 % | 93.4 % | **94.5 %** | 95.6 % | 81.3 % | 94.5 % |
| planes 13,400 to 14,400: lines across the windings (19 lines, 163 marks) | 48.6 % | 93.8 % | **97.5 %** | 99.4 % | 95.1 % | 96.9 % |
| planes 13,400 to 14,400: fibres (272 lines, 13,034 marks) | 49.1 % | 51.6 % | **59.6 %** | 64.7 % | 63.4 % | 53.0 % |

*Fits: for every kind of mark the best value of all variants that the two projects report (OneSheet, `results/fit-scores.json` and `fit-scores-w2.json`, 25 December 2026; windcon, README, round 7), 30,000 steps, one to three runs; OneSheet's best fits with verified patches 35,000 steps. The best without annotation use the team's surface tracks; the fit with its default inputs and no annotation keeps 29, 41 and 16 % in the first part.
There are 9,174 and 14,484 verified patches; none of the marks checked here was given to these fits. The newest fit of the team has the marks among its inputs. We check all marks that lie in the two parts; OneSheet checks 1,229, 166 and 13,628 of them in the first and 273, 144 and 13,047 in the second (its count of the fibres differs a little from ours).*

The two sides do not measure quite the same thing. Our distance is taken at right angles to the winding. The team's code takes it to the place of the winding at the same spiral angle, which is never nearer. So here is the same table by winding alone, without the limit of 58 µm:

| marks on the right winding, at any distance | best fit without annotation | **TurnLinks: the field** | TurnLinks: surfaces | the team's newest fit | the team's July segments |
|---|---|---|---|---|---|
| planes 9,900 to 10,900: arcs along one winding (47 lines, 1,656 marks) | 94.3 % | **95.4 %** | 94.3 % | 73.2 % | 91.1 % |
| planes 9,900 to 10,900: lines across the windings (34 lines, 214 marks) | 86.1 % | **91.1 %** | 90.7 % | 86.4 % | 88.8 % |
| planes 9,900 to 10,900: fibres (292 lines, 13,658 marks) | 59.9 % | **54.6 %** | 56.6 % | 63.0 % | 45.6 % |
| planes 13,400 to 14,400: arcs along one winding (8 lines, 273 marks) | 90.5 % | **94.9 %** | 95.6 % | 83.2 % | 94.9 % |
| planes 13,400 to 14,400: lines across the windings (19 lines, 163 marks) | 65.3 % | **99.4 %** | 99.4 % | 96.9 % | 97.5 % |
| planes 13,400 to 14,400: fibres (272 lines, 13,034 marks) | 69.5 % | **65.0 %** | 66.0 % | 66.5 % | 55.3 % |

*Fits: windcon, `results/spiral_fit/results_ab.json` and `window2/`, "diag_scanfree".*

On arcs and lines TurnLinks keeps more marks than the fits without annotation. On fibres it keeps fewer by winding alone: a fit is smooth and rarely leaves its winding, but its surface is often off the sheet.
Fibres are the hardest for every result: they run for centimetres along the sheet, and one slip puts all that follows on another winding.

### Where to trust it

Every place on a surface comes with an estimate of how likely it is that the winding is still on its sheet there (`trust.tif`). The estimate was fitted on lines of PHerc0332. Tested on the marks of Scroll 1:

| our surface there | steps from one marked sheet to the next | right | area of the verified patches | on the winding of the patch |
|---|---|---|---|---|
| **trust 90 % or more** | 1,094 | 99 % | 3,620 cm² | 95 % |
| 80 to 89 % | 692 | 96 % | 3,156 cm² | 90 % |
| 60 to 79 % | 112 | 79 % | 874 cm² | 80 % |
| below 60 % | 30 | 60 % | 176 cm² | 61 % |
| **on a detected sheet** with this number | 1,833 | 97 % | 7,359 cm² | 92 % |
| on a detected sheet with another number | 10 | 30 % | 89 cm² | 46 % |
| no detected sheet, only the field | 85 | 87 % | 378 cm² | 77 % |

Where our estimate is below 80 %, the published results do better: of the 158 steps there (counted by the second program) 83 % (newest fit) and 82 % (July) are right on their own surfaces, against 75 % on ours. The marks lie mostly where the sheets are easy to follow: 93 % of the steps have an estimate of 80 % or more, but only 55 % of the area.

*Steps: from one marked sheet to the next on a line, counted for the weaker of the two marks. Verified patches: the part of their area that lies on the commonest number of the patch.*

![Where the windings can be trusted](figures/scroll1_trust.png)

*All of Scroll 1. Every row is a winding, every column a direction from the core, and the colour is the mean of the estimate over the height of the scroll. Circles: marked sheets from which the count to the next one is right; crosses: wrong.*

The number of each piece of sheet also has a confidence: how many numbers the links and neighbours of the piece would allow. Of the steps between two marked sheets, 93 % have a confidence of 950 or more, and 97 % of these are right. Of the others, 67 % are.

### Patches

The team also publishes 22,563 verified patches of surface (7,900 cm²), marked or checked by people. The large ones are mostly ribbons around fibres that were traced by hand.

| | TurnLinks: surfaces | newest published fit | July 2026 |
|---|---|---|---|
| verified patches: area that lies on a winding | 98.5 % | 86.6 % | 91.9 % |
| 702 large patches, mostly along hand-traced fibres: area on one winding | 81.4 % | 93.9 % | 79.7 % |
| 21,861 small patches, grown by a program and verified: area on one winding | 95.7 % | 96.6 % | 92.9 % |
| small patches with 98 % or more of their area on one winding | 67.7 % | 61.8 % | 64.9 % |
| two verified sheets that touch: one winding apart | 93.1 % | 88.8 % | 91.5 % |
| two verified sheets that touch: the same number (a lost winding) | **1.2 %** | 4.5 % | 4.3 % |
| two verified sheets that touch: two windings apart or more, or the wrong way round | 5.6 % | 6.7 % | 4.2 % |

The newest fit is far better on the large ones, but the fibres under them are among its inputs. Two sheets touch when their centres are only 86 to 144 µm apart. There is hardly room for a third one between them, so the number should rise by one. (Every result is evaluated on its own pairs of touching sheets. On the same pairs, on six slabs with a fifth of the height, it is 92.1, 87.1 and 91.5 %.)

### Older segments

The open data also contain 23 older segments of this scroll, transferred into the 2.4 µm scan by the team: the 11 behind the Grand Prize text of 2023, and 12 from June 2026. They were traced sheet by sheet, 21 to 286 cm² each, all within 12 mm of the core. We did not use them; the published fits may have. A segment follows one sheet, so our number must stay the same along it, over several windings if it is long ([old_segments.py](EVALUATION.md)). Of these segments, 2,105 cm² lie in our planes:

| | TurnLinks | newest published fit | July 2026 |
|---|---|---|---|
| area within 63 µm of a winding | 93.9 % | 86.6 % | 92.7 % |
| of this on the commonest number of the segment | 83.8 % | 78.4 % | 84.7 % |
| **of the whole area on this number** | 78.7 % | 67.9 % | 78.5 % |
| of the whole area, the 11 segments of 2023 | 87.1 % | 76.8 % | 85.6 % |
| of the whole area, the 10 segments of June 2026 that keep to one sheet | 79.8 % | 60.2 % | 82.3 % |

| segment | cm² | TurnLinks | newest published fit | July 2026 |
|---|---|---|---|---|
| 20230702185753 | 91 | 95 % | 82 % | 92 % |
| 20230929220926 | 121 | 71 % | 73 % | 76 % |
| 20231005123336 | 171 | 84 % | 74 % | 84 % |
| 20231007101619 | 286 | 83 % | 76 % | 82 % |
| 20231012184424 | 198 | 94 % | 81 % | 92 % |
| 20231016151002 | 78 | 93 % | 77 % | 87 % |
| 20231022170901 | 126 | 92 % | 75 % | 87 % |
| 20231031143852 | 73 | 87 % | 77 % | 87 % |
| 20231106155351 | 91 | 85 % | 74 % | 83 % |
| 20231210121321 | 103 | 92 % | 82 % | 90 % |
| 20231221180251 | 70 | 89 % | 72 % | 88 % |
| 5753_-7 | 21 | 43 % | 35 % | 57 % |
| 5753_0 | 44 | 84 % | 64 % | 85 % |
| 20230702185753_v14 | 87 | 76 % | 61 % | 80 % |
| 5753_-1 | 42 | 83 % | 62 % | 84 % |
| 5753_-2 | 40 | 90 % | 65 % | 90 % |
| 5753_-3 | 38 | 88 % | 64 % | 89 % |
| 5753_-4 | 36 | 82 % | 60 % | 83 % |
| 5753_-6 | 30 | 66 % | 50 % | 70 % |
| 5753_-5 | 33 | 80 % | 59 % | 83 % |
| 5753_-1_copy | 36 | 91 % | 69 % | 92 % |
| 20231005123336_v2_flatboi | 130 | 34 % | 35 % | 38 % |
| 20231210121321_v8 | 158 | 38 % | 35 % | 39 % |

*Second table: share of the whole area on the commonest number of the segment. The last two segments change from sheet to sheet according to all three results, so they probably do so themselves. The segments 5753_0 to 5753_-7 follow eight neighbouring sheets: all three results number them one after the other, except for the innermost one, which all three put one step further in.*

We made this test once, when the surfaces were finished, and changed nothing after it. So near the core TurnLinks and the July version are about equally good, and the newest fit is behind both; what TurnLinks adds is further out, where no such segments exist.

### With the marks of people

All results above are without annotation. But TurnLinks can also use marks in the count ([how it does this](METHOD.md#3-winding-numbers-tl_labelcpp-tl_tensionh), [how to use it](USAGE.md#setting-it-right-with-marks)). We gave it what the newest fit had: the 384 collections of points, on lines across the sheets and along one sheet, and all 22,563 verified patches.
From the finished run this takes 32 minutes for the numbers of the whole roll, again a proven minimum, and then the surfaces.

| | TurnLinks without marks | **TurnLinks with the marks** | newest published fit, with the marks |
|---|---|---|---|
| 16,269 pairs of marks on one line: the number of windings between the two is right (a mark without a surface near it counts as wrong) | 93.4 % | 95.4 % | 89.4 % |
| ... only pairs of which both marks lie on a surface | 94.9 % | 97.2 % | 94.7 % |
| lines over 8 windings or more: every sheet right | 66 of 84 | 70 of 83 | 62 of 83 |
| 702 large verified patches: area on one winding | 81.4 % | 94.5 % | 93.9 % |
| 21,861 small ones: area on one winding | 95.7 % | 98.4 % | 96.6 % |
| two verified sheets that touch: one winding apart | 93.1 % | 93.7 % | 88.8 % |

These marks were given, so the table says how well each result keeps to them. It does not say how good the result is elsewhere. To test that, we gave TurnLinks only every second collection and every second patch, and evaluated it on the others; then the same the other way round. Both tests together, by the numbers of the pieces of sheet:

| only at marks that were not given | TurnLinks without marks | with the other half of the marks |
|---|---|---|
| pairs of marks on one line: the count between the two is right | 92.6 % | 93.2 % |
| ... right or one off | 98.5 % | 98.4 % |
| large patches: area on one winding | 80.3 % | 87.7 % |
| small patches: area on one winding | 95.2 % | 96.6 % |
| two verified sheets that touch: one winding apart | 90.0 % | 89.9 % |

So many marks together also help what lies between them, above all the patches, which lie close to each other. A few marks do not. We gave every second one of the 254 lines across the sheets to the running solver, one after the other. Each of them was right afterwards. But at the other 127 lines as many pairs were right as before (91.9 %), and of the large patches 81.5 instead of 81.9 % of the area lay on one winding.
It made no difference whether the lines in the most doubtful places came first or any others, and on a slab of 22 mm it did not help to tie a mark to more of its sheet (2, 4 or 8 mm around each point instead of 1). The solver keeps a mark at the least cost, and mostly that is a small change close by ([live_marks.py](../src/eval/live_marks.py)). The errors are like this, too: small, and many. On all lines 4.9 % of the steps from one marked sheet to the next are wrong in the numbers. On another line within 3 mm of such a place it is 16 %, two thirds of them in the same direction, and within 12 mm 7 %. So what lies a centimetre away is mostly right already, or wrong for a reason of its own.

**One mark after the other** (`turnlinks.py live`). We loaded the whole of Scroll 1, 13.3 million pieces of sheet, and set the marks of people one by one, as somebody would who clicks on the sheets:

| marks | how many | of them change something | median time of these | nine of ten of these within | the longest |
|---|---|---|---|---|---|
| lines across the sheets | 254 | 56 | 44 ms | 3.5 s | 21 s (1,200,771 pieces of sheet changed) |
| sheets that people followed | 125 | 23 | under 1 ms | 4 ms | 6 ms (17 pieces of sheet changed) |
| all, one after the other | 379 | 79 | 9 ms | 1.0 s | 14 s; 36 s for all together |

*One core of a small cloud machine, 3.5 GB of memory, ready after 70 s. "Sheets that people followed": `same_windings.json`. The time is that of the solver; the page needs a moment more to draw. Most marks agree with the numbers, change nothing, and take less than a millisecond. The time depends on how far the search has to go: the longest ones move a tenth of the scroll.*

![One sheet, laid flat before and after a mark](figures/live_before_after.jpg)<br>
*One of the heaviest marks: patch 21346 of the team's verified patches, planes 4704 to 4718 of the 19.2 µm level, given as 18 points on 1 cm of the sheet (yellow). 208,942 pieces of sheet have another number afterwards, and fibres and writing run on, also 2 cm away from the mark. At the right a smaller hole has opened. The first time the search looked at 10.5 million pieces and took 8.4 s. When the mark is taken away and set again, the forces have found their ways, and it takes half a second. Is the change right? 452 other patches that people have verified lie where numbers changed, 133 cm² in all. Before the mark 88.3 % of their area had one number for each patch, after it 92.2 %.*

![Four more marks](figures/live_four_marks.jpg)<br>
*Four more marks of people, each alone, and the sheet through one of its points before and after. "Counted": a line across so many sheets. The two on the left and the one at the top right change little and close the sheet around them. We show marks that close their sheet well; most marks of people agree with the numbers and change nothing (table above). Planes 5,077, 5,446, 5,716 and 4,625.*

The answer is not an approximation. On a slab of 11 mm we gave all 14,828 groups of ties that the lines, the patches and the patches on top of each other make, one after the other, and compared the cost with that of one solve for all of them together: 513,717.3 in both cases. (That took 4 minutes instead of 23 seconds, so for thousands of marks `marks` is the better way.)

*To repeat it: `turnlinks.py marks OUT relative_windings.json abs_winding.json same_windings.json patches.npz --um 9.6 --part 0:2`, then `handmade.py score ... --part 1:2`.*

### Taking a sheet over from another unrolling

`turnlinks.py live` can lay a sheet flat as other unrollings have it ([how](USAGE.md#one-after-the-other-live)), and take a part of 20 x 10 mm over as a mark. Is the result right? On two slabs of Scroll 1 (planes 4,608 to 4,800 and 5,184 to 6,336) we went to the 650 places that the program itself finds most doubtful, and took the sheet over from sheetwalk, VOLUTA or turncount wherever theirs was more whole by 4 points or more: 439 times, each time on its own and then undone again. Then we evaluated the verified patches where numbers had changed:

| after the take, links along sheets are torn (the page says so: "white dots") | takes | patches agree better | worse | no change |
|---|---|---|---|---|
| fewer than before | 37 | 23 | 5 | 9 |
| up to 100 more | 59 | 17 | 5 | 37 |
| more than 100 more | 343 | 83 | 117 | 143 |

The lines across the sheets say the same: better 9 times and worse 2 times in the first two groups, 9 and 13 times in the third. In all three groups the sheet itself looked more whole afterwards, by about 10 points on average. So a whole sheet alone proves little: the holes can have gone somewhere else. Look at the white dots, too, and at the fibres. If the dots become fewer, the take is right in most cases; if there are many more, it is wrong more often than right.

**The program can look for such takes by itself, but not judge them.** `turnlinks.py live OUT --suggest 400` tries this at the 400 most doubtful places, and keeps what makes the sheet more whole and tears at most 100 more links elsewhere. The page then shows one suggestion after the other, before and after (key P). At the 650 places above there are 40 suggestions. The verified patches agree better after 14 of them, worse after 5, and do not change with 21. On PHerc0332 it is not so: there are only four suggestions, and after each of them fewer of the team's numbered points are right than before. So a suggestion is a place to look at, and no more.

![One sheet in four unrollings, and after a part of it was taken over](figures/live_take.jpg)<br>
*The place of this picture was chosen from these takes, because the sheet closes so well in the middle and the marks of people agree. (The percentages are for the 6 cm in the middle; at the left end the sheet has lost some of what it had.) Plane 5,484, 10 mm of height; about 312 white dots fewer. On the 292 patches where numbers changed (80 cm²) the area on one winding goes from 82.4 to 86.2 %.*

### Two AI agents as annotators

All marks in the tests above were set by people for other purposes. Can somebody who has never seen the page set good ones with it? We gave it to two AI agents (Claude), one after the other. They had [the walkthrough](WALKTHROUGH.md), without the sentences that say what is right, and a browser with 22 mm of Scroll 1 (planes 5,184 to 6,336; [the page](https://marttibot.github.io/turnlinks-data/scroll1_slab/) holds another part since 28 December): they saw pictures of the window and used keys and the mouse. They had no access to the human marks. They were asked to go through the eleven suggestions and the questions on the page, to decide by what they saw, and then to set marks of their own. After the first report we fixed what that agent had stumbled over, and the second one got the page as it was then.

| 22 mm of Scroll 1, 2.2 million pieces of sheet | before | the first one | the second one |
|---|---|---|---|
| minutes in the page, keys and clicks | | 45, 258 | 31, 248 |
| marks that it kept | | 6 | 9 |
| after so many of them the verified patches agree better / worse | | 4 / 0 | 4 / 0 |
| area on one winding, of the patches with a changed number | | 52.4 -> 55.9 of 62.3 cm² | 237.8 -> 248.7 of 294.6 cm² |
| area of all large patches on one winding | 83.3 % | 83.6 % | 84.9 % |
| pairs of marks on one line | 77.6 % | 77.6 % | 76.7 % |

Both tried a take that the patches call worse, and both took it back when they saw what it did. The second one kept the largest suggestion, 177,000 pieces of sheet: the patches agree much better after it, but the lines across the sheets a little less. The first one took back all marks of its own, and those of the second changed little. Where sheets are pressed together both answered the questions about the count with "cannot tell".

Their reports were worth more than their marks. The first one asked for a real undo, for the numbers of the others in the section, for a sign where two sheets have one number, and for a word about whether a mark is kept. The second one asked to know what **T** does before it is pressed, for a "no", for the scan in its full resolution where one has to count, and for a sentence with every doubtful place. All this is in the page now. An agent is not a person, and an annotator of the team would see more in the scan. We would like to watch one.

### A count that holds all the way round

Where a whole winding is lost, each sheet by itself looks fine, and everything outside is off by one. A mark at one place does not help: the solver satisfies it at the lowest cost, with a small tear next to it. So you can also say that a count holds **all the way round the core** (key O, [how](USAGE.md#one-after-the-other-live)). Then the next eight windings on either side of it are given light constraints as well: those outside to move along, those inside to stay. What lies further away is attached to them and follows. How far this goes up and down the scroll, and where between the two sheets the winding is inserted, is left to the solver, and the answer is again the exact minimum.

**PHerc0332 is such a case.** By the team's numbered points we lose a winding near our winding 45 ([section 4](#4-pherc0332-against-the-teams-anchors)). Here these points play a person who counts the sheets from the core to the rim, first at one height and then at another, and sets a mark of two points wherever his count and the numbers part ([counts.py](../src/eval/counts.py)):

| | pieces of sheet that move | right number | right or one off | the same, only at points more than 4.8 mm above or below the two heights |
|---|---|---|---|---|
| the numbers as they are | | 51.5 % | 91.9 % | 53.3 and 92.7 % |
| at about 2.3 cm of height he counts 5 windings where the numbers say 4 | 237,597, between 0.6 and 5.1 cm of height, 17 s | 59.7 % | 96.0 % | 61.1 and 96.1 % |
| at 2.3 cm, near the core: 1 where they say 2 | 3,854 | 59.9 % | 96.0 % | 61.1 and 96.1 % |
| at about 4.6 cm: 6 where they say 5 | 105,679, 8 s | **61.6 %** | **96.3 %** | **62.0 and 96.3 %** |
| *the same three marks, each only for its place* | *79 in all* | *51.5 %* | *91.9 %* | *53.3 and 92.7 %* |

(Times of the program on one CPU core; the page in the browser takes about 1.5 times as long. To take such a mark back needs no search, only 0.05 s: so one can try an answer, look at a few sheets, and press Z.)

**It is a strong statement, and wrong more often than right if one count is all that stands behind it.** On a slab of Scroll 1 (planes 5,184 to 6,336) we took the 28 lines of people on which our count is wrong, one by one, and said of each that it holds all the way round. The marks that were not given agreed better after 7 of them and worse after 15. Most errors there are a few millimetres wide, and for these a mark at the place is right. So count at three or four sides of the core first. If the count is off by the same number everywhere, a winding is lost.

**Where to count.** If other unrollings have been looked up, the program compares the counts ring by ring ([tl_counts.py](../src/tl_counts.py), 10 s for the whole of Scroll 1): where does another one have a winding more or fewer, on at least 8 of 12 sides of the core and over 3 mm of height or more? Each such ring becomes a question in the page (`--suggest`, then P), with four places to count at. If a person says that the other one is right, the mark is set about once per centimetre of the height over which the two differ, all in one search. In PHerc0332 there are eight questions. This is what each answer "the other one is right" would do, by the team's numbered points:

| who counts differently, and where | how | pieces that would move | right number | right or one off |
|---|---|---|---|---|
| *the numbers as they are* | | | *51.5 %* | *91.9 %* |
| **scrollturns, between our windings 43 and 47, over 4.1 cm of height** | +1 | 357,510 | **62.3 %** | **96.4 %** |
| scrollturns, 11 and 14, 2.6 cm | +1 | 62,913 | 50.5 % | 89.0 % |
| scrollturns, 11 and 17, 1.5 cm | +2 | 23,678 | 51.5 % | 91.9 % |
| sheetwalk, 44 and 51, 5.9 cm | -1 | 506,671 | 43.9 % | 75.5 % |
| sheetwalk, 50 and 52, 1.1 cm | -1 | 131,941 | 49.2 % | 89.9 % |
| sheetwalk, 25 and 29, 1.5 cm | -1 | 52,141 | 51.5 % | 92.0 % |
| sheetwalk, 58 and 61, 2.2 cm | -1 | 24,639 | 51.2 % | 90.9 % |
| sheetwalk, 12 and 16, 1.5 cm | -1 | 17,047 | 51.5 % | 91.9 % |

One of the eight is our mistake, and that answer puts more right than all other marks that we have tried on this scroll. The others are windings that the other unrolling has lost or has too many, or places where the points do not decide. A wrong answer does as much harm as the right one does good. So these are questions for somebody who looks, and the program does not answer them.

**Scroll 1 had three such rings.** With the four witnesses and all lines and patches of people, sheetwalk, VOLUTA and scrollturns still counted one winding more than we did between our windings 57 and 62, over 9 cm of height, and once more between 75 and 78, over 8 cm. VOLUTA and scrollturns did so a third time between 91 and 94, over 10 cm. So in these rings they have two or three windings more than we had. (Over the whole scroll we had 135; they have 136, 133 and 136, because each of them loses or doubles others elsewhere.) The marks of people do not decide it. Hardly one of their lines crosses such a ring where the counts part, and with either answer the 254 lines and the verified patches agree about equally well. We tried it on two results that had seen no mark (here at the pieces of sheet, not at closed surfaces, and only where one lies on a mark: so the shares are a little higher than [below](#several-unrollings-in-one-solve)):

| | pieces that move | white dots | pairs of marks right | large patches on one winding | small patches |
|---|---|---|---|---|---|
| *TurnLinks by itself* | | | *92.9 %* | *81.9 %* | *96.1 %* |
| one more: the team's newest fit, VOLUTA, sheetwalk, scrollturns (1.1 cm of height) | 5.9 million | +3,500 | 92.8 % | 82.8 % | 96.3 % |
| one more: scrollturns, sheetwalk, VOLUTA (5.0 cm) | 6.2 million | +12,100 | 93.3 % | 81.6 % | 96.2 % |
| one more: scrollturns, VOLUTA, the July segments (3.1 cm) | 5.2 million | +4,600 | 93.0 % | 83.5 % | 96.4 % |
| *TurnLinks with four witnesses* | | | *94.0 %* | *88.6 %* | *97.7 %* |
| one more: scrollturns, VOLUTA, the July segments (6.8 cm) | 4.7 million | +27,400 | 94.3 % | 87.9 % | 97.5 % |
| one more: VOLUTA, scrollturns (4.6 cm) | 2.1 million | +22,800 | 94.0 % | 88.8 % | 97.6 % |

Between a sixth and nearly a half of the scroll moves, and the agreement changes by less than two points, up here and down there.

**So somebody had to count.** AI agents that did not know what any unrolling says did this, two for every place, each on its own. A place is two marked sheets in the scan, pictures of it at five heights, and the question how many sheets lie between them. Among them were places where all unrollings agree.

| | places | both see more sheets than our numbers say | one of the two does | neither |
|---|---|---|---|---|
| between our windings 75 and 78 | 16 | **15** | 1 | 0 |
| between 57 and 62 | 16 | **16** | 0 | 0 |
| between 91 and 94 | 16 | **13** | 1 | 2 |
| *where all unrollings agree* | *10* | *4* | *3* | *3* |

At 34 more places where all unrollings agree, with one reader each, the count equalled the numbers in 25 cases, was higher in 8 and lower in one. So these readers sometimes see a sheet too many, where the two layers of one come apart. At the rings they see more nearly every time.

![Two sheets with one number, before and after](figures/scroll1_three_windings.jpg)<br>
*One place at each of the three rings: the scan (2.4 µm), our pieces of sheet, and their winding numbers. Above, before the answers: two sheets with air between them have the same number, 60 at the left, 78 in the middle, 93 at the right. Below, afterwards: every sheet has its own.*

So we gave the three answers ([as 27 marks of two points each](scroll1_three_counts.json)), and [the best version of Scroll 1](DATA.md) has them now: 134 windings instead of 135 (small remnants at the rim count as well). 9.4 of the 13.3 million pieces of sheet have a different number than before, counted from the core. In the page this is one key for each question, and an answer took about 40 s on one CPU core. The 254 lines and the patches, which were given, agree as well as before (at the pieces of sheet: 97.6 and 97.7 % of the pairs, 95.2 and 95.1 % of the large patches, 98.4 and 98.4 % of the small ones). A person who knows papyrus should look at these places again: the readers were programs.

### One sheet at once, or all closed windings

After a mark, one key in `live` saves the sheet as a surface for VC3D within seconds ([how](USAGE.md#one-sheet-as-a-surface-at-once-segment)). It is made from the pieces of this sheet alone, without the field through the whole scroll on which the closed windings depend. How much worse is it? We made such surfaces at random places, 12 cm wide and 24 mm high, and compared every vertex on a detected sheet with the closed windings of the same numbers:

| | Scroll 1 | PHerc0332 |
|---|---|---|
| sheets, at random places | 60 | 40 |
| their surface, on a detected sheet | 1,995 cm², 1,141 cm² | 1,135 cm², 890 cm² |
| median time for one of them | 3.9 s | 0.6 s |
| the closed windings lie on a detected sheet there, too | 91 % of the vertices | 91 % |
| how far away they are there (median) | 5 µm | 6 µm |
| within 20 µm, 40 µm, 100 µm | 91, 96, 99.2 % | 90, 97, 99.7 % |
| the nearest one is the winding with the same number | 97 % | 93 % |

(The other few percent: single pieces with a number that contradicts all around them. The closed windings overrule them, the single sheet follows them.) A sheet of papyrus is about 200 µm thick. So where the sheet was detected, the two differ by much less than a sheet is thick, and for a first look nobody has to wait for the closed windings. (How near both run to the sheet itself: [another question](#4-pherc0332-against-the-teams-anchors).) In holes and in crushed parts the closed windings are better, because they also listen to the sheets further away. ([segments.py](../src/eval/segments.py))

![Papyrus along three such sheets](figures/segment_ct.jpg)<br>
*The scan of Scroll 1 along three of these surfaces, each made in a few seconds: 12 cm x 24 mm, the mean of 40 µm of depth at 9.6 µm. In the first two the fibres run on from end to end. The third one lies in a crushed part. There the surface cuts through the layers of the papyrus at many places, which looks like contour lines.*

### Several unrollings in one solve

`turnlinks.py witness` takes other unrollings into the count: where two neighbouring pieces of sheet lie on one of them, it says how many windings are between them, with half the weight of a clear link in the scan ([how](METHOD.md#3-winding-numbers-tl_labelcpp-tl_tensionh)). We gave it sheetwalk, VOLUTA, turncount and scrollturns, all with the same weight, on the whole of Scroll 1. No human mark was used, either for the numbers or for the choice of the weight (on a slab of 11 mm the weights 0.5, 1 and 2 gave nearly the same).

| | TurnLinks by itself | **with the four witnesses** | sheetwalk | VOLUTA | turncount | scrollturns |
|---|---|---|---|---|---|---|
| pairs of marks on one line, both on a piece of sheet with a number | 92.6 % | 93.7 % | **94.9 %** | 93.5 % | 85.0 % | 91.2 % |
| all pairs | 91.2 % | **92.3 %** | 91.1 % | 85.3 % | 75.4 % | 74.2 % |
| 702 large verified patches: area on one winding | 80.3 % | 86.8 % | 85.3 % | 87.3 % | 65.0 % | **88.0 %** |
| 21,861 small ones | 95.2 % | **96.8 %** | 94.9 % | 94.9 % | 84.6 % | 95.9 % |
| two that touch: one winding apart | 89.5 % | 90.2 % | 90.6 % | 87.7 % | **90.9 %** | 88.2 % |

*By the numbers of the pieces of sheet, since the surfaces of the others were made in other ways. For each unrolling the pieces have the number that they have there. (By our closed surfaces, evaluated like the surfaces in [the table of all unrollings](#all-unrollings-of-scroll-1), it is 93.6 % of all pairs and 87.8 % of the area of the large patches.)*

Every row is better than with TurnLinks alone. Of all pairs, and of the small patches, more are right than in any of the five alone. Of 84 lines across eight sheets or more, 66 are right at every sheet (before 60; the best of the others is sheetwalk with 68). On the large patches VOLUTA and scrollturns are as good or better where they have a number, but they have none on 7 and 9 % of the area of the patches.

**Everything together.** The four witnesses and the human marks can be used in one solve. How good is the result where no mark was given? We gave every second collection and every second patch, and evaluated on the others; then the same the other way round. Both tests together, by the numbers of the pieces of sheet:

| only at marks that were not given | TurnLinks by itself | with the four witnesses | with the witnesses and the other half of the marks |
|---|---|---|---|
| pairs of marks on one line: the count between the two is right | 92.6 % | **93.7 %** | 91.8 % |
| large patches: area on one winding | 80.3 % | 86.8 % | **88.5 %** |
| small patches: area on one winding | 95.2 % | 96.8 % | **96.9 %** |

So the witnesses help everywhere. The marks help the patches that lie near them. The count between two distant places gets worse with them, though: a mark is satisfied at the lowest cost, and that is often a small tear next to it.

With all marks given, 95.5 % of all pairs are right in the surfaces, and 94.5 % of the area of the large patches and 98.4 % of that of the small ones lies on one winding. This version of Scroll 1 is ready to download, as a [solved scroll](DATA.md#solved-scrolls) that you can correct further.

**A witness that has lost sheets does harm.** For PHerc0332 we have used two other unrollings of the whole roll as witnesses, sheetwalk's (67 windings) and scrollturns' (68). The [test of section 4](#4-pherc0332-against-the-teams-anchors) checks two things: does a number stay on its sheet, and is the count right on the way from the core to the rim?

| PHerc0332, numbers | on the lines | right or one off | windings lost or won at the rim |
|---|---|---|---|
| no witness | 82.6 % | 91.9 % | −1 |
| scrollturns | 84.3 % | 93.0 % | −1 |
| sheetwalk | 85.4 % | 70.7 % | −3 |
| both | 86.3 % | 70.9 % | −3 |

*Points on the 51 lines within half a winding of their line's median, and the 24,452 numbered points that are right or one off (one constant for all).*

Both help the numbers to stay on their sheets. But sheetwalk loses three windings on the way to the rim there, and the numbers follow it; scrollturns loses none, and with it alone everything gets a little better. Two witnesses do not outvote each other. So look at a witness before you listen to it: `witness` prints how many windings it has, and in `live` you can see where it goes. The surfaces in `PHerc0332` and the [solved scroll](DATA.md#solved-scrolls) are made without witnesses; `PHerc0332_best` has heard scrollturns.

## 3. Rays for the spiral fit, next to two neural winding models

The spiral fit needs rays across the sheets, along which a count goes up from sheet to sheet. So far they come from neural networks. `turnlinks.py fit-inputs` writes the same format from a finished run. Every table evaluates all kinds of rays on the same pairs of human marks
(`src/eval/rays.py`, `src/eval/anchors.py`): a ray that passes two marks says how many sheets lie between them.

**Scroll 1, [winding_model_9um](https://huggingface.co/scrollprize/winding_model_9um).** Its rays are part of the public data set of the fit: 1.1 million rays, planes 3750 to 8750 of our level. The model was trained on three scrolls, this one among them, and its rays began from an earlier fit of
this scroll. Making them took 7 GPUs for 11 hours. Ours: 1.3 million rays, a minute and a half on one core after the run.

| marks that lie apart by | pairs of marks | neural model: right | TurnLinks: right |
|---|---|---|---|
| neighbouring sheets | 1,619 | 95 % | 94 % |
| 2 to 3 sheets apart | 1,860 | 86 % | 87 % |
| 4 to 7 sheets apart | 1,032 | 81 % | 82 % |
| 8 or more sheets apart | 96 | 65 % | 65 % |
| 2 or more sheets apart | 2,988 | 84 % | 84 % |

By the place of the inner mark:

| windings | -90 to -76 | -75 to -61 | -60 to -46 | -45 to -31 | -30 to -16 | -15 to -1 | 0 to 14 |
|---|---|---|---|---|---|---|---|
| pairs of marks | 881 | 889 | 382 | 489 | 116 | 113 | 114 |
| neural winding model: right | 95 % | 96 % | 74 % | 76 % | 54 % | 41 % | 40 % |
| TurnLinks: right | 94 % | 95 % | 63 % | 81 % | 59 % | 61 % | 66 % |

All in all the two are nearly equal: the model is better on our windings -60 to -46, TurnLinks further out. Where both count the same (86 % of the pairs two or more sheets apart), 89 % of the counts are right. Where they differ, each of the two is right about half of the time.
A ray passes up to 0.27 mm beside a mark, and this costs both kinds some accuracy.

![Both kinds of rays near the rim](figures/scroll1_rays_both.jpg)

*A place near the rim, 4.7 mm wide (plane 5530, our windings 12 to 42). Every dot is a crossing, and its colour is the winding (six colours, over and over). Here the two count differently; no marks of people decide between them.*

**PHerc0332, winding_surface_model.** This is the team's newer model. [TAUIL](https://github.com/TAUIL-Abd-Elilah/wsm-winding-constraints-0332) has published rays from it for the middle of PHerc0332 (14 December 2026; version 3 of the model came four days later), together with rays of `winding_model_9um` that windcon made along its own fit.
The marks are the team's winding anchors, see the next section. TurnLinks has an advantage here: its settings for this scroll were chosen with these same anchors. Before that, 37 % of its counts were right, against 31 % of the model's.

| windings apart | pairs | winding_surface_model | TurnLinks | pairs | winding_model_9um | TurnLinks |
|---|---|---|---|---|---|---|
| neighbours | 72 | 70.8 % (0.80) | 80.6 % (1.01) | 38 | 65.8 % (1.00) | 55.3 % (1.12) |
| 2 to 3 | 164 | 50.0 % (0.81) | 63.4 % (0.96) | 47 | 61.7 % (0.91) | 57.4 % (0.99) |
| 4 to 7 | 227 | 29.1 % (0.80) | 59.5 % (0.96) | 62 | 56.5 % (0.90) | 51.6 % (0.94) |
| 8 or more | 217 | 3.2 % (0.74) | 32.3 % (0.94) | 42 | 16.7 % (0.87) | 54.8 % (0.95) |
| **all** | 680 | 30.3 % (0.76) | 54.0 % (0.95) | 189 | 50.8 % (0.89) | 54.5 % (0.96) |

*Share of right counts; in brackets the number of windings counted for every winding that people count. All three kinds of rays lose windings.*

What `fit-inputs` writes for Scroll 1 besides the rays agrees with what the team uses: an outer shell that lies 0.1 mm inside of theirs (median; 90 % of it between 0.6 mm inside and 0.3 mm outside), and 139 windings, counted from the axis (their fit: 135). We have not run a fit of Scroll 1 with these files; [of PHerc. 332 we have](FIT.md).

**Constraints that follow the fibres.** The team writes that methods for [winding constraints](https://scrollprize.org/open_problems/winding_annotations), precise and fast enough for whole scrolls, are in its view the fastest way to unroll scrolls at scale. `fit-inputs` takes them from the numbers, so they follow every fibre that somebody traces: for the whole of PHerc0332 about 100,000 rays take 6 seconds on one core. (The patches are cut out of the closed windings, and these take 17 minutes more.) [`PHerc0332_benchmark_spiral_fit.zip`](DATA.md) holds them from the run of the [next section](#the-teams-benchmark-for-every-unrolling): begun with scrollturns, with 244 training fibres of the team in it, and nothing of what the team holds back. So a fit that is made with them can be scored on the team's benchmark, though our settings for this scroll, the estimate of trust and the choice of the patches were made with its lines and numbered fibres in view ([CHOICES.md](CHOICES.md)). Fits of this kind run since 29 December 2026; [what is compared](FIT.md) was written down before the first score.

How accurate are they? The numbers behind these rays are right at 96 % of the points of the fibres that the team holds back (92 % before the fibres went in, evaluated at the detected pieces of sheet). Evaluated as in the table above, at pairs with at least one mark on a held fibre, the rays count correctly in 58 % of the cases (536 pairs; rays from the scan alone: 51 %). Where winding_surface_model has rays as well, it is 60 against its 32 % (161 pairs; ours from the scan alone: 52 %). This test is hard on all rays: the sheets lie 0.12 mm apart here, and a ray passes up to 0.15 mm beside a mark.

## 4. PHerc0332 against the team's anchors

PHerc0332 is the scroll on which the team measures its spiral fit. We took the scan at 19.2 µm and numbered the whole height, 74 mm: 1.43 million pieces, a few minutes and 0.5 GB for the numbers. The sheets are counted by their mass.

**Is the count right from the core to the rim?** The benchmark data contain 24,452 points on fibres that people have traced by hand, with the number of their winding in the count of the whole scroll. One constant is free for all of them. 93.9 % of the points lie on one of our surfaces, and the table counts only these (a few hundred of them lie further in or out; of all points 87 % are within one winding and 52 % right):

| windings | 8 to 15 | 16 to 23 | 24 to 31 | 32 to 39 | 40 to 47 | 48 to 55 | 56 to 63 | all |
|---|---|---|---|---|---|---|---|---|
| anchors | 1,704 | 4,317 | 2,577 | 2,876 | 3,784 | 4,066 | 3,218 | 22,969 |
| windings lost (-) or too many (+), median | 0 | 0 | 0 | 0 | 0 | -1 | -1 | 0 |
| the number is right | 48 % | 79 % | 83 % | 78 % | 57 % | 28 % | 20 % | 55.1 % |
| right or one off | 98 % | 99 % | 99 % | 99 % | 95 % | 93 % | 68 % | **92.9 %** |

From winding 12 to 43 no winding is lost or added, at any height or side (at 8 to 11, near the core, one is lost at nearly all heights). Then the count falls behind by one or two windings up to the rim. windcon says of its fit without annotation that it is about three windings short in the outer part. An earlier version of ours lost seven; the anchors
showed it, and we changed the settings with their help.

### The team's benchmark, for every unrolling

The team measures its spiral fits of this scroll [in four ways](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md): along 51 lines that people have traced, on 597 patches and along 22 fibres that the fits have not been given. Its program evaluates the model of a fit. [benchmark_0332.py](../src/eval/benchmark_0332.py) applies the same tests to the closed windings of any unrolling:

| | 51 lines: within 1/4 winding | within 1/2 winding | 597 patches: area on one winding | 22 fibres: points on a wrong winding, mean of the fibres | of all their points |
|---|---|---|---|---|---|
| the team's fit FR20, as the team has published it | 60.0 % | 88.0 % | 75.1 % | 17.7 % | 14.0 % |
| the same fit, evaluated by our program | 59.2 % | 87.5 % | 79.0 % | 17.3 % | 14.6 % |
| scrollturns | 74.9 % | 91.4 % | 81.0 % | 15.3 % | 13.5 % |
| [AxWraps](https://github.com/axquiles/AxWraps) 1.2.0, of 31 December | 76.5 % | 92.8 % | 81.9 % | 14.0 % | 11.9 % |
| [pelurus](https://github.com/neimasilk/pelurus), of 31 December | 76.7 % | **93.7 %** | 73.3 % | 15.2 % | 12.4 % |
| VOLUTA 1.1, its coarser files | 75.3 % | 93.0 % | 82.9 % | 53.1 % | 36.9 % |
| VOLUTA 1.1, its finer files | **77.0 %** | 93.4 % | 80.3 % | 52.8 % | 36.5 % |
| max-unroll of 24 December | 70.8 % | 86.2 % | 78.3 % | 49.8 % | 35.8 % |
| max-unroll of 29 December | 73.5 % | 91.6 % | 86.5 % | 80.2 % | 74.0 % |
| sheetwalk | 56.5 % | 81.7 % | 88.1 % | 61.4 % | 46.3 % |
| nwc-spiral | 60.6 % | 83.3 % | 64.1 % | 54.4 % | 40.5 % |
| TurnLinks by itself, no mark | 58.6 % | 83.9 % | **91.3 %** | 51.0 % | 39.7 % |
| TurnLinks with the team's training fibres and their numbers | 56.9 % | 81.7 % | 90.3 % | 32.5 % | 25.4 % |
| the same, begun with scrollturns as a witness | 61.8 % | 87.2 % | 89.7 % | 25.6 % | 21.5 % |
| **the same, laid onto the surfaces of scrollturns** | 75.5 % | 93.1 % | 82.4 % | 11.5 % | 9.7 % |
| the same, begun with AxWraps and laid onto its surfaces | 76.0 % | 92.8 % | 82.3 % | 11.1 % | 8.7 % |
| **the surfaces of scrollturns as they are, only [renumbered](SURFACES.md#or-as-it-is-only-renumbered---renumbered)** | 75.2 % | 92.4 % | 81.0 % | 10.8 % | 9.0 % |
| **the surfaces of AxWraps, only renumbered** | 76.5 % | 92.8 % | 81.4 % | **9.7 %** | **7.7 %** |

*Bold: the best of what our program has evaluated. AxWraps asks surfaces in the same way with [a program of its own](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#the-four-figures-by-which-the-team-judges-its-spiral-fits). (Of its version 1.3.0, which came out on 1 January, it says that the surfaces of this scroll to download are [still those of 1.2.0](https://github.com/axquiles/AxWraps/blob/main/docs/releases/v1.3.0.md).) For scrollturns that gives 75.4, 91.6, 81.6 and 15.0 %, within 0.6 points of ours, and for its own sheets 79.4, 93.7, 81.0 and 14.3 %; within a quarter winding that is 2.9 points more than our program finds on the published files. Between two surfaces, the winding of a point is read off from the distances to both. One constant is free for each unrolling, because its numbers may begin anywhere and its surfaces may run through any layer of their sheets; it is taken from the training fibres. On the lines scrollturns has no surface at 2.9 % of the points, max-unroll of 24 December at 8.7 %, AxWraps and the corrected ones at 0.1 %. The best values among the eleven fits in the team's list are 60.0, 88.0, 75.9 and 17.2 % (fits FR20 and NTW; NTW is not published separately).*

Four things are not equal here:

- **The network.** scrollturns, VOLUTA, max-unroll, nwc-spiral, AxWraps and pelurus start from or ask a network that the team published on 18 December, after its fits (FR20 is of 2 December). It learned from cubes of this scan, too. "Some of the fibres measured here may have been among them," writes [the author of scrollturns](https://github.com/NikhilGogu/scrollturns).
- **Points without a surface.** They count as wrong here. The team leaves them out, which makes no difference for a fit: it has a winding everywhere.
- **The patches.** A program has grown them from the surface prediction that TurnLinks reads. So TurnLinks alone does best on them, and every step towards what people have traced costs some of that.
- **Our settings** for this scroll were chosen with the marks of this scroll, these lines and fibres among them ([CHOICES.md](CHOICES.md)). The step `onto`, below, was begun on 29 December with these measures in view; since noon of that day it was chosen by the training fibres alone.

**What do the fibres of the annotators add?** We let TurnLinks begin with one of these unrollings, as a witness beside the scan. Then we gave it 244 of the traced fibres with which the team trains its fits, as marks, and the winding numbers that the team has given to 172 of them. (Without these numbers the fibres repair the sheets but hardly the count, [above](#and-the-number-itself). FR20 had about 280 traced fibres, 181,000 automatic ones and 50,789 patches.) At the end [`turnlinks.py onto`](SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy) lays the corrected windings on the surfaces of the unrolling that it began with. By itself → corrected, bold where it got better:

| begun with | within 1/4 winding | within 1/2 winding | patches on one winding | fibres: points on a wrong winding, mean of the fibres | of all their points |
|---|---|---|---|---|---|
| scrollturns | 74.9 → **75.5 %** | 91.4 → **93.1 %** | 81.0 → **82.4 %** | 15.3 → **11.5 %** | 13.5 → **9.7 %** |
| AxWraps 1.2.0 | 76.5 → 76.0 % | 92.8 → 92.8 % | 81.9 → **82.3 %** | 14.0 → **11.1 %** | 11.9 → **8.7 %** |
| pelurus | 76.7 → 76.4 % | 93.7 → 93.7 % | 73.3 → 73.5 % | 15.2 → **14.6 %** | 12.4 → **9.7 %** |
| VOLUTA 1.1, its coarser files | 75.3 → 72.5 % | 93.0 → 90.4 % | 82.9 → 76.4 % | 53.1 → **36.4 %** | 36.9 → 37.8 % |
| max-unroll of 24 December | 70.8 → **75.8 %** | 86.2 → **93.3 %** | 78.3 → **82.1 %** | 49.8 → **21.0 %** | 35.8 → **15.0 %** |
| sheetwalk | 56.5 → 50.3 % | 81.7 → 74.1 % | 88.1 → 80.0 % | 61.4 → **38.6 %** | 46.3 → **31.9 %** |
| nwc-spiral | 60.6 → **68.1 %** | 83.3 → **90.3 %** | 64.1 → **70.5 %** | 54.4 → **26.4 %** | 40.5 → **19.8 %** |
| *the team's fit FR20, which had these fibres already* | 59.2 → 59.0 % | 87.5 → 87.4 % | 79.0 → **80.4 %** | 17.3 → 19.8 % | 14.6 → 16.3 % |

With scrollturns, 4 of the 22 held fibres got better by more than 2 % of their points, and 3 got worse. All of the gain comes from one of them near the core (`kb_20260820T151152927_000020`: 99 → 8 %); the others stand at 11.3 % before and 11.7 % after. With AxWraps it is the same fibre (97 → 6 %), and the others go from 10.1 to 11.4 %: 3 got better by more than 2 %, and 7 got worse. With VOLUTA, 12 of the 22 held fibres got better by more than 2 % of their points, and 8 got worse. With max-unroll, 15 of the 22 held fibres got better by more than 2 % of their points, and 3 got worse. With sheetwalk, 14 of the 22 held fibres got better by more than 2 % of their points, and 5 got worse. With nwc-spiral, 18 of the 22 held fibres got better by more than 2 % of their points, and 2 got worse.

**With VOLUTA the patches get worse.** VOLUTA tears the patches less than any other: 5 % of their area lies on a different winding from the rest of the patch. After the correction it is 11 %. Our numbers do that: they are the minimum of a cost over many pieces of sheet, and marks and a witness that disagree are paid with small tears. In scrollturns it is 9 % before and after, and on another 5.5 % the winding is right, but more than 58 µm away from the patch.

**On the lines the gain is that holes are closed.** At the points of the 51 lines where scrollturns has a surface, 77.1 and 94.2 % lie within a quarter and half a winding in its own surfaces, and 76.6 and 94.0 % after the correction. With max-unroll it is 77.6 and 94.4 %, and 76.6 and 93.9 %. So where the original runs well, the corrected windings follow it closely, but not quite. What they add are the 3 and 9 % of the points where it has none; there they are less exact.

**A fit that had the fibres already gains nothing from them.** FR20 was made with these training fibres. We corrected it with them all the same, both seeds, with the program and the settings of all the others ([the run](https://github.com/marttibot/turnlinks/actions/runs/53004001425)). Along the given fibres its number then changes 0 and 1 times instead of 5 and 7 times. But on the 22 held fibres nothing is gained: 17.3 → 19.8 % of the points on a wrong winding in our closed windings, and 18.4 % if the fit is only renumbered (second seed: 17.6 → 18.7 and 17.7 %). None of the 22 lies mostly on a wrong winding in FR20. What is wrong along them are stretches where the fit runs more than half a winding beside the sheet, and other numbers do not mend that. The lines stay as they are (59.2 → 59.0 and 59.4 %), and on the patches it is 80.4 and 79.5 % instead of 79.0. So a correction helps an unrolling that has not seen the fibres; such a fit needs new ones.

**Does it hold along fibres that it was not given?** The benchmark has only 22 fibres, and with scrollturns and AxWraps the whole gain depends on one of them. So we split the 172 training fibres that have a number into five parts at random. Each time the correction was made again from the start with the other four parts (and the fibres without a number), by the same program ([remake_0332.py](../src/eval/remake_0332.py) `--part`), and evaluated on the fifth. It gives an unrolling back in two ways, with the same numbers. *Closed windings:* ours, laid onto the surfaces of the other one. *Only renumbered:* [the other one as it is](SURFACES.md#or-as-it-is-only-renumbered---renumbered). No vertex moves, a winding is cut where its number changes, and parts of our closed windings fill its gaps. [One run on GitHub's machines](https://github.com/marttibot/turnlinks/actions/runs/52983127434) did all this on 31 December, for five published unrollings, one of them in two versions. sheetwalk came in on 1 January, in [one run of its own](https://github.com/marttibot/turnlinks/actions/runs/53092903231), whose plan was written first. (In this run the jobs for nwc-spiral failed: we had its address wrong.) [Two more](CLAIMS.md) differ from the run of 31 December by 0.3 points and one fibre at most in the closed windings. What is only renumbered stands here as [the last of the three](https://github.com/marttibot/turnlinks/actions/runs/53045243158) has it: until then our reader had to guess at which angle the pieces begin to count, and in some rounds it had guessed wrong, which cost scrollturns 0.6 points and pelurus 0.4. Points on a wrong winding, mean of the fibres (in brackets: of all points):

| | as published | closed windings | only renumbered | fibres mostly on a wrong winding, of 172 | the other fibres, mean | better, worse by more than 2 % |
|---|---|---|---|---|---|---|
| scrollturns | 18.8 % (14.5) | 12.3 % (9.5) | **11.9 % (9.0)** | 19 → 2, 2 | 10.0 → 10.6, 9.8 % | 44, 32; 46, 11 |
| AxWraps 1.2.0, of 31 December | 20.1 % (14.1) | 14.4 % (10.1) | **13.0 % (9.0)** | 21 → 4, 4 | 10.7 → 12.9, 11.2 % | 31, 50; 28, 10 |
| pelurus, of 31 December | 21.1 % (15.9) | 17.6 % (12.4) | **16.9 % (11.8)** | 21 → 8, 9 | 12.8 → 15.4, 14.6 % | 48, 51; 42, 30 |
| max-unroll of 24 December | 64.9 % (51.4) | 21.6 % (16.5) | **20.9 % (15.9)** | 109 → 19, 19 | 18.7 → 12.0, 11.2 % | 145, 13; 146, 11 |
| max-unroll of 29 December | 78.4 % (72.7) | 34.5 % (28.0) | **34.2 % (27.9)** | 131 → 40, 39 | 19.8 → 17.0, 16.3 % | 147, 11; 146, 9 |
| VOLUTA 1.1 | 60.7 % (49.0) | 30.0 % (25.0) | **29.0 % (24.3)** | 95 → 35, 33 | 13.3 → 20.5, 19.5 % | 101, 31; 103, 17 |
| sheetwalk, its release scrolls-1.1.0 | 70.5 % (58.5) | **43.2 % (35.6)** | 43.5 % (35.8) | 111 → 64, 63 | 24.7 → 31.0, 30.9 % | 128, 21; 123, 24 |
| *the team's fit FR20, which was given all of them* | 10.8 % (6.7) | | | 8 | | |

*After an arrow or a semicolon: first the closed windings, then only renumbered.* The rounds one by one:

| rounds 1 to 5 | as published | closed windings | only renumbered |
|---|---|---|---|
| scrollturns | 23.9, 22.7, 16.7, 18.0, 12.4 % | 12.6, 11.9, 14.5, 11.1, 11.4 % | 13.3, 11.4, 13.6, 10.4, 10.7 % |
| AxWraps 1.2.0 | 24.2, 22.9, 20.2, 19.8, 13.3 % | 13.1, 13.2, 18.5, 14.1, 13.2 % | 11.8, 13.0, 17.2, 11.5, 11.4 % |
| pelurus | 24.8, 23.1, 19.3, 21.4, 17.0 % | 15.5, 15.3, 19.8, 18.4, 19.0 % | 15.2, 14.8, 19.3, 16.8, 18.3 % |
| max-unroll of 24 December | 69.2, 60.4, 59.9, 67.1, 67.8 % | 21.8, 18.4, 24.9, 18.3, 24.5 % | 21.5, 17.8, 23.2, 17.5, 24.4 % |
| max-unroll of 29 December | 77.4, 67.7, 81.2, 78.4, 87.9 % | 32.5, 32.6, 39.5, 28.9, 39.3 % | 32.2, 32.4, 38.9, 28.7, 38.8 % |
| VOLUTA 1.1 | 61.9, 53.8, 63.5, 59.1, 65.0 % | 24.9, 24.4, 35.2, 29.2, 36.3 % | 24.0, 23.4, 35.1, 27.4, 35.5 % |
| sheetwalk | 74.4, 68.0, 67.5, 71.0, 71.5 % | 36.8, 41.1, 49.2, 40.8, 48.3 % | 37.6, 42.4, 48.7, 41.6, 47.5 % |

*Each constant comes from the four parts that were given. FR20 is there for scale: it was given all of these fibres, and it is another program with other data; [its five parts](https://github.com/marttibot/turnlinks/actions/runs/52969991162) have 11.8, 9.1, 15.7, 11.5 and 5.7 %. (Asked of the fit itself, in the way of the team's scorer, the mean of the 172 fibres is 7.2 %, against 10.8 % on the surfaces that we have drawn.) VOLUTA has since published [a table of offsets](https://github.com/AndreasHad04/voluta-pherc0332/blob/main/number_to_add.csv) that is not included here.*

**AxWraps and pelurus came out after our last change of a setting,** on 31 December. So nothing was chosen with them, and most of the fibres that lay on a wrong winding as a whole are put right all the same. The way that only renumbers is newer. We thought of it on that day, after we had seen the closed windings of AxWraps, and tried it twice, with AxWraps and scrollturns in view ([how](CHOICES.md#one-unrolling-in-place-of-the-scan)).

**What does it cost?** Where an unrolling was right already, our closed windings follow the sheet a little less exactly. With AxWraps, 1.4 % of the points on the 151 fibres that lay right before come to the right winding and 2.5 % to a wrong one, half of these by less than a tenth of a winding ([where](https://github.com/marttibot/turnlinks/actions/runs/52964528710)). If its surfaces stay as they are, less is lost, and fewer fibres get worse. On [the team's benchmark](https://github.com/marttibot/turnlinks/actions/runs/52974652890) this way does best, too: with AxWraps 9.7 % of the points of the 22 held fibres lie on a wrong winding, and on the lines nothing changes.

**Would simple rules do?** The same given fibres, without a solver: every held-back point takes over by how much the unrolling is off at given points near it ([no_solver.py](../src/eval/no_solver.py)). Points on a wrong winding, mean of the fibres (in brackets: fibres mostly on a wrong one; max-unroll in its version of 24 December):

| | scrollturns | max-unroll |
|---|---|---|
| as published | 18.9 % (19) | 64.9 % (109) |
| the nearest given point on the same winding | 27.4 % (24) | 42.2 % (56) |
| the median of the three nearest fibres there | 22.0 % (17) | 35.8 % (38) |
| one number for every winding and 9 mm of height | 16.1 % (7) | 38.1 % (51) |
| the nearest given point in space | 22.2 % (14) | 45.3 % (69) |
| **TurnLinks** | **12.2 % (2)** | **21.5 % (18)** |

*An unrolling is off by whole blocks, each between two switches, and such a rule does not know where a block ends. The solver looks for the place where a step costs least in the scan. (This table is from 29 December. In the run above TurnLinks has 12.3 % (2) and 21.6 % (19).)*

![Every fibre that was held back, on the unrolled scroll, before and after the correction](figures/held_back.png)

*The whole scroll laid flat, core left, rim right. Every line is a fibre in the round in which it was held back; red: more than half of its points lie on a wrong winding. After TurnLinks: in the closed windings. max-unroll in its version of 24 December.*

**The fibres that improve are those that lay on a wrong winding as a whole.** In scrollturns these were 19 near the core and at the rim, and 2 are left; none is new. On average they went from 90 to 26 %. max-unroll and VOLUTA lose a winding further out, and all fibres beyond it lie wrong; most of them come back. The other 153 fibres of scrollturns stay about where they are (10.0 and 10.6 %), those of max-unroll get better, those of VOLUTA worse (13.3 and 20.5 %): a number that fits the fibres on one side does not always fit on the other, and the solver then tears a sheet where VOLUTA had none torn.

*On average the share of a fibre's points on a wrong winding falls by 3.2 to 10.1 points with scrollturns, 2.2 to 9.6 with AxWraps, 0.3 to 7.0 with pelurus, 38.0 to 48.5 and 39.0 to 48.9 with the two versions of max-unroll, 24.4 to 37.0 with VOLUTA, and 22.2 to 32.3 with sheetwalk; only renumbered, by 3.8 to 10.4, 3.8 to 10.9, 1.1 to 7.6, 38.7 to 49.2, 39.3 to 49.2, 25.4 to 37.9 and 21.9 to 31.9 (95 % bootstrap intervals over the fibres; fibres on one sheet are not independent, so take them as a description). The nearest given fibre on the same winding is a median of 6 mm away (for the team's 22 fibres 7 mm). The weights of the witness and the last step were chosen by these same five rounds ([CHOICES.md](CHOICES.md#one-unrolling-in-place-of-the-scan)). A reviewer, the AI agent Astra, found that the program took one constant, the part of a winding by which our count and the team's begin apart, from all numbered points, the held-back ones included. It takes it from the given ones now. It made no difference: without this part every one of the 24,452 points lies within 0.03 of a whole number, and not one number changes in any round.*

**Where do they lose a winding?** The same correction says it for the whole sheet, not only along the fibres:

![Where the numbers of three unrollings lie apart from the corrected ones](figures/count_map.png)

*The whole of PHerc. 332 laid flat, core left, rim right; white: no sheet detected. Colour: by how much the number of the unrolling lies apart from the corrected one, which has all 244 training fibres in it, with one constant for each unrolling. Where the colour changes from left to right, a winding is lost (grey to orange to red) or counted twice (red to orange to grey). So scrollturns counts one winding too many at winding 12, in the lower half two. max-unroll counts one too many there, too, and loses one at winding 43 and another one at the rim. VOLUTA is right in the core and loses up to four, one after the other, from winding 26 on. The points of the team's fibres say the same: near the core they lie one or two windings lower in scrollturns, beyond winding 44 one or two lower in max-unroll. In the core below 55 mm nobody has numbered a fibre. There the corrected numbers rest on the scan and the witness alone, so that the change of colour of max-unroll at 60 mm may as well be an error of ours.*

![The same papyrus in two unrollings and after TurnLinks: a cut across the scan, and the sheet laid flat](figures/hero.jpg)

*One of the held-back fibres (`dj_20260828T133213319_000008`, in the round in which TurnLinks was not given it). Top: a cut across the scan, 4 mm wide. The winding that should carry the fibre is orange, the dots are the fibre. Below: 5 cm of this winding laid flat, the fibre between the two lines, red where the unrolling has it on another winding. We chose the place because both programs change sheets along this one fibre. It shows what a switch looks like, not how frequent it is: that is what the tables are for. The corrected winding holds the fibre here all the way; the small islands in its right half are places without a detected sheet.*

![The same place in two windings of scrollturns and in the corrected one, drawn by the team's renderer](figures/vc_render.jpg)

*Such a repair, drawn by the team's own renderer (`vc_render_tifxyz` of villa): 11 x 50 mm of PHerc. 332. Two windings of scrollturns, as published, tear along the same line (white: no surface there). The corrected winding follows the one on the left of this line and the other on the right of it, and runs through. The dark places are gaps in the papyrus. These are the windings that you can download, with all training fibres in them.*

**Where can the corrected windings be trusted?** `trust.tif` tells you here as well. Where it is 80 or more (52 % of the points of the held fibres, 60 % of those of the lines), 95 and 96 % of them lie on the right winding, evaluated as above within half a winding. Below 60 (22 and 14 % of the points) it is 81 and 82 %. (The estimate was fitted on these lines, so only the fibres are a test of it.)

**scrollturns has a better answer for the lines, in another form.** It also makes a winding volume, which says for every voxel how far it lies between one sheet and the next. For this volume its author [reports](https://github.com/NikhilGogu/scrollturns#the-networks-share-and-ours) 83.1 and 94.4 % within a quarter and half a winding, with the team's own scorer, and at the held fibres a wrong count on 13 % of the points. The volume is not among its files: it takes a graphics card and about two hours to make it. We evaluate surfaces, as VC3D opens them. By another measure of the same author, points of the lines within 38 µm of the surface of their own winding, scrollturns and its corrected windings are nearly level: 87.5 and 89.1 % (AxWraps 89.9, VOLUTA 86.4 %; that test, [repeated with a program of our own](https://github.com/marttibot/turnlinks/actions/runs/52968570118)).

**On its own surfaces TurnLinks does not get that far,** although nearly all pieces of sheet along these fibres have the right number ([above](#and-the-number-itself)): 21.5 % of the points lie nearer to a wrong winding. Our closed windings rest on an older surface prediction. This scroll is pressed: from sheet to sheet it is 120 µm, and a point that lies 60 µm off already belongs to the next winding. (We also tried to move them into the sheets that the scan itself shows, with a filter learned from the training fibres. It confused neighbouring sheets, and we dropped it: [CHOICES.md](CHOICES.md).)

*To check it:* the corrected windings of scrollturns are `PHerc0332_benchmark_windings.zip` among [the data](DATA.md); `python3 src/eval/benchmark_0332.py corrected=PHerc0332_benchmark/windings` evaluates them, and fetches the lines, patches and numbered fibres from the team's server. *To make them again* from the files that you can download, in about 25 minutes on two CPU cores: `python3 src/eval/remake_0332.py PHerc0332 scrollturns=FOLDER_OF_ITS_WINDINGS OUT`, with the solved scroll [`PHerc0332`](DATA.md#solved-scrolls). It fetches the team's training fibres, and with `--part K` it holds back a fifth of them. The other rows are made in the same way, with `max-unroll=FOLDER` and [its windings](https://dl.ash2txt.org/community-uploads/forrest/volcomp/PHerc0332/segments/max-unroll-20261224/segments/) from the team's server, `VOLUTA=FOLDER` with [those of its author](https://github.com/AndreasHad04/voluta-pherc0332) (version 1.1), and so on. (Until 29 December we had taken only every second vertex of max-unroll and nwc-spiral. In full both are better: 86.2 instead of 84.4 % and 83.3 instead of 77.4 % of the points of the lines within half a winding.)

### How many fibres does it take?

In the five rounds above every correction had 209 or 210 of the team's training fibres, 137 or 138 of them with the number of their winding; the other 34 or 35 numbered ones were held back. Somebody who begins with a new scroll has far fewer. So four of the unrollings went through the same rounds again, with the same fibres held back and only a few of the others given. [The plan](../.github/workflows/share.yml) of every run was written down before its first number.

![Held-back fibres on a wrong winding against the number of fibres that were given, for four unrollings](figures/few_fibres.png)

*Lower is better: how many of the 172 held-back fibres lie mostly on a wrong winding (closed windings), against how many fibres with a number were given. Blue: chosen from the core to the rim, with one counted number each, and first taken together. Grey: chosen at random, numbered all along, each a mark by itself. max-unroll has a scale of its own.*

**As marks by themselves, a few fibres do next to nothing.** [The first run](https://github.com/marttibot/turnlinks/actions/runs/53014050101) gave a half, a quarter, an eighth and a sixteenth of the others, chosen at random; 69, 35, 17 and 9 of them had a number, in the mean of the rounds. With a half, part of the gain is left. With a quarter or less, three of the four unrollings gain next to nothing. Each fibre is content with a small tear in the sheet beside it, because that costs less than to move everything outside of the place where a winding has been lost or counted twice.

**Taken together first, they find that place.** This is what [`--rings`](USAGE.md#if-you-know-the-winding-of-a-few-fibres---rings) does, for any scroll. It goes through all numbered fibres from the core outward. Where the count is off by another step from one fibre to the next, and at least 3 cm of fibre say so, it puts this right all the way round and at every height. Then the fibres become marks, as before. The fibres are best chosen for this: the two or three innermost and outermost ones, and the others spread evenly between. **Nine of them, with one counted number each, do nearly as much as 137** for scrollturns, AxWraps and pelurus, which go wrong mostly at one place, near the core. max-unroll goes wrong at three places or more. There nine take away most of it, too, but even 35 leave more than all 137 do ([nine](https://github.com/marttibot/turnlinks/actions/runs/53071586507), [17 and 35](https://github.com/marttibot/turnlinks/actions/runs/53075313671), [three rounds of these once more](https://github.com/marttibot/turnlinks/actions/runs/53083933012)):

| fibres with a number that were given | none | 9 | 17 | 35 | 69 | 137 |
|---|---:|---:|---:|---:|---:|---:|
| `scrollturns`: chosen at random, each a mark by itself | 19 (18.8) | 20 (19.7) | 20 (19.5) | 21 (20.2) | 11 (14.9) | 2 (12.3) |
| **from the core to the rim, one number each, first taken together** |  | **4 (13.1)** | **8 (14.3)** | **6 (13.0)** |  |  |
| *the same fibres, numbered all along* |  | 6 (13.7) | 5 (13.4) | 4 (13.0) |  |  |
| `AxWraps` 1.2.0: chosen at random, each a mark by itself | 21 (20.1) | 22 (21.8) | 22 (21.5) | 19 (20.5) | 11 (16.8) | 4 (14.4) |
| **from the core to the rim, one number each, first taken together** |  | **4 (14.2)** | **8 (15.5)** | **3 (13.5)** |  |  |
| *the same fibres, numbered all along* |  | 4 (14.0) | 6 (15.0) | 4 (13.7) |  |  |
| `pelurus`: chosen at random, each a mark by itself | 21 (21.1) | 23 (23.0) | 22 (22.6) | 25 (22.7) | 14 (19.9) | 8 (17.6) |
| **from the core to the rim, one number each, first taken together** |  | **11 (17.9)** | **10 (18.4)** | **9 (17.0)** |  |  |
| *the same fibres, numbered all along* |  | 10 (17.1) | 9 (17.6) | 8 (16.5) |  |  |
| `max-unroll` of 24 December: chosen at random, each a mark by itself | 109 (64.9) | 117 (66.9) | 92 (54.4) | 65 (40.8) | 33 (26.2) | 19 (21.6) |
| **from the core to the rim, one number each, first taken together** |  | **39 (31.5)** | **42 (30.8)** | **32 (25.9)** |  |  |
| *the same fibres, numbered all along* |  | 54 (37.3) | 38 (28.5) | 36 (27.9) |  |  |

*Fibres mostly on a wrong winding, of 172; in brackets the share of the points that lies on a wrong winding, in per cent, mean of the fibres. In the closed windings; if the surfaces are only renumbered, nine fibres leave 5, 4, 8 and 38. That 17 or 35 fibres sometimes leave a few more than nine is probably chance: other fibres are given each time.*

**sheetwalk is the hardest case.** It reads the older surface prediction, as TurnLinks does, and not [the network of 18 December](#the-teams-benchmark-for-every-unrolling), and it loses [three windings on the way to the rim](#several-unrollings-in-one-solve) of this scroll. Nine counted fibres take its 111 fibres on a wrong winding down to 77, and all 137 to 64 ([one run](https://github.com/marttibot/turnlinks/actions/runs/53092903231), closed windings).

**One number for each fibre is enough.** Somebody who counts writes down one whole number for a fibre, in [a table](USAGE.md#if-you-know-the-winding-of-a-few-fibres---rings), and the program goes on along the fibre by itself. The team's fibres have a number at every half millimetre. Given like that ([the fourth run](https://github.com/marttibot/turnlinks/actions/runs/53051180863)), nine fibres find the same windings missing or counted twice in 19 of the 20 rounds, and the table shows no gain from it at nine. At 17 it leaves one to four fibres fewer on a wrong winding, at 35 it goes either way.

[The team's benchmark](#the-teams-benchmark-for-every-unrolling) says the same. With nine fibres 12.6, 11.8 and 12.1 % of the points of its 22 fibres lie on a wrong winding in scrollturns, AxWraps and pelurus, instead of 15.3, 14.0 and 15.2 % before, and 11.5, 11.1 and 14.6 % with all training fibres; on the lines and patches less than a point is lost. With max-unroll it is 49.8 % before, 31.1, 30.7 and 24.1 % with nine, 17 and 35 fibres, and 21.0 % with all; of the points on the lines 72.2, 75.3 and 76.2 % lie within a quarter winding, 70.8 % before.

**And if one of the nine is miscounted?** A [ninth run](https://github.com/marttibot/turnlinks/actions/runs/53085934265) made each of the nine numbers in turn one too high and one too low, in all rounds, and asked before the fibres become marks ([`miscounted_0332.py`](../src/eval/miscounted_0332.py)). With scrollturns, AxWraps and pelurus a wrong number among the outer six hardly ever changes anything: in 178 of 180 cases the same is put right as with nine right numbers, and in 131 the program names the wrong one (in four of them as one of two). Among the three innermost it matters. If one of the first two is wrong, often nothing is found, and then nothing is lost either (20 of 60 cases). If it is the third, which lies right beside the place, the winding goes in or out on the wrong side of it, and in 15 of 30 cases more fibres lie on a wrong winding than before. No other fibre can contradict that one. So the program names the fibres beside every place that it puts right: count these again. With max-unroll nine numbers are too few to make up for a wrong one. There the same is put right in 35 of 90 cases, though it never gets worse than without any number.

**What went wrong on the way.** Two runs lie between the first and the fourth.

- *Chosen at random* ([second run](https://github.com/marttibot/turnlinks/actions/runs/53025839575)), with the same first step, 17 numbered fibres leave 9, 11, 11 and 56 fibres on a wrong winding. In most rounds they do as well as all of them, in others nothing: there no numbered fibre lies further in than the place near the core.
- *Spread evenly* ([third run](https://github.com/marttibot/turnlinks/actions/runs/53041067808)), 9 and 17 fibres still found nothing in the first round with three of the unrollings, because only one of them lay further in than that place, and less than 3 cm of it said so. Therefore two or three are taken at either end now. And in the second round with scrollturns and with AxWraps, 35 fibres made it worse: 40.5 and 40.2 % of the points on a wrong winding instead of 22.7 and 22.9 %. The new step had put the right place right. But then came a step of the older recipe, counts at single heights, and with AxWraps it [put in three windings](https://github.com/marttibot/turnlinks/actions/runs/53052433551) at one place where none was missing. It was made for hundreds of fibres. Where only a few are given it is left out now.

How the new step itself decides was fixed with made-up fibres before the second run. It was changed once since then, after the sixth run, for the case that somebody miscounts ([CHOICES.md](CHOICES.md#one-unrolling-in-place-of-the-scan)). With nine right numbers the old and the new rule put the same right in all twenty rounds, with 17 and 35 in 37 of forty. The other three [were made again](https://github.com/marttibot/turnlinks/actions/runs/53083933012) and stand in the table. They changed it by one fibre: max-unroll with 35 had 31 on a wrong winding before, and has 32 now.

**With all 137 the new step is not needed.** The second run gave them as well, and left 4, 5, 10 and 29 fibres on a wrong winding, against 2, 4, 8 and 19 without it. So the tables further up stand without it, and [the button](USAGE.md#your-own-unrolling-of-pherc-332-corrected-and-scored) for unrollings of PHerc. 332, which gives all of the team's training fibres, does not use it.

**Which nine would it be in the other scrolls?** In four more the team's annotators have traced fibres, from close to the core far outward. What is missing are the numbers of their windings. So [this list](nine_fibres.csv) names nine in each of them that we would count first, chosen in the same way (`python3 src/tl_numbered.py SCROLL FIBRES --choose 9`): the two innermost, the two outermost, and five between them. Our closed windings only say about how far out each fibre lies. Whether their own count is right, these nine would tell.

| scroll | fibres of 3 cm or more | on our windings | our windings in all |
|---|---:|---:|---:|
| PHerc. 139 | 549 | −49 to 63 | −50 to 67 |
| PHerc. 1451 | 350 | −68 to 1 | −71 to 13 |
| MANB | 243 | −11 to 42 | −14 to 65 |
| Scroll 1 | 674 | −117 to 11 | −118 to 15 |
| *PHerc. 332, for comparison* | 167 | −42 to 19 | −46 to 27 |

A winding that is missing further out than the outermost fibre cannot be found in this way. In MANB 23 of our windings lie out there, in PHerc. 1451 twelve: one more fibre near the rim would be worth the most in these two. So far this is only prepared. [In a dry run](https://github.com/marttibot/turnlinks/actions/runs/53084541688) on PHerc. 1451 with our own numbers nothing was missing between the nine, and when we made the five outer ones one higher, as if somebody had counted one winding more, one was put in between the fourth and the fifth.

**And if nothing but our own numbers is there?** All rounds above begin with another unrolling. The windings in this list are ours. They rest on all fibres that people have traced there, in three of the four scrolls on other unrollings as well, and in MANB on nothing else. So we asked PHerc. 332 the same once more and began with [our numbers from the scan alone](DATA.md#solved-scrolls): the same rounds, the same nine, 17 and 35 fibres ([the plan](https://github.com/marttibot/turnlinks/blob/941f0b7/.github/workflows/own332.yml), written before the first number, [the run](https://github.com/marttibot/turnlinks/actions/runs/53089410293), and [`own_0332.py`](../src/eval/own_0332.py)).

| given to our numbers from the scan alone | held-back fibres mostly on a wrong number | points with a wrong number |
|---|---:|---:|
| nothing | 98 of 172 | 58.2 % |
| 209 or 210 traced fibres, none of them counted | 99 | 57.6 % |
| **the same, nine of them counted** | **49** | **40.2 %** |
| the same, 17 and 35 of them counted | 55 and 61 | 41.7 and 42.7 % |
| only the nine, 17 or 35 counted ones | 77, 57 and 62 | 50.0, 43.2 and 43.7 % |

*Asked at the numbers of the pieces of sheet, not at closed windings. Points: mean of the fibres.*

Traced fibres alone do nothing for the count. Nine counted numbers put half of the wrong fibres right. But with scrollturns, AxWraps and pelurus only four to eleven fibres are left over. From the scan alone we switch sheets too often, and this step only puts right what is wrong all the way round. More counted fibres do not help here. They find a second place, [near our winding 45](#a-count-that-holds-all-the-way-round). There our numbers lack a winding only in the lower three fifths of the scroll, but the step puts it in at every height. (To put it in only where the given fibres say so was better in four trials and worse in three, [so this stays as it is](https://github.com/marttibot/turnlinks/actions/runs/53091735446).) So begin with the best unrolling that there is, and count then.

*This is one scroll, and its numbers come from the team, who hardly ever err. Who counts for a few fibres alone has to count well, above all for the outermost and innermost ones: of the others, one or two that contradict those further in and further out are not listened to. To repeat the runs with the first four unrollings, fork the repository and start **How many fibres does it take?** under **Actions**; it takes about an hour and a half.*

### max-unroll of 29 December: 57 windings or 65?

On 29 December the author of `max-unroll` published [a new unrolling of PHerc. 332](https://dl.ash2txt.org/community-uploads/forrest/volcomp/PHerc0332/segments/max-unroll-20261229/). It has 57 windings, the one of 24 December has 65, and its README says that it is not settled which count is right. The team's annotators have given the number of their winding to 194 of their fibres, 24,452 points from winding 1 to 66. We evaluated both unrollings there, and corrected the new one in the same way as the others. (On that day it came as one long strip. We cut it into its windings by its path round the centre line and kept everything that is drawn, including the bridges: with them it does better than without. Since 31 December its author offers it cut into windings, 57 there, too, and [with those](https://github.com/marttibot/turnlinks/actions/runs/52960876702) the four numbers of the benchmark in the third row of the table are the same.)

![How far two versions of max-unroll count apart from the numbers that people gave, from the core to the rim, and where on the unrolled scroll](figures/count_max.png)

*Top: the count of each version less the number that people gave, the mean over the points of a winding, both set to be right at windings 1 to 9. Below: the whole of PHerc. 332 laid flat, core left, rim right. The colour says how far the number of a place lies apart from the corrected one (for both maps the correction that began with the version of 24 December; it has the number of the people at 88 % of their points). White: no sheet detected, or no surface with this number. In the core beyond 60 mm of height nobody has numbered a fibre.*

**By the numbers of the annotators 65 is nearly right, and 57 is six to eight too few.** The new version loses its windings one after the other, each at nearly the same place at all heights: at winding 21 to 27, 37 to 39, 43 or 44, 46 to 48, 54 or 55, and 58 to 61. Above plane 21,000 one more goes at 59 to 62, and near the top of the scroll an eighth at 63. This fits what its README suspects: in pressed packets the scan at its own size does not part all sheets. The version of 24 December counts one too many at winding 12, loses one at 43 to 45, and one or two from 57 on. (At winding 12 the people may be wrong: scrollturns, sheetwalk, and TurnLinks from the scan alone count one more there, too.)

Along its sheets the new version is better than the old one:

| PHerc. 332 | lines within ½ winding | within ¼ | held patches: area on one winding | held fibres: points on a wrong winding | five rounds: held-back points on a wrong winding | fibres mostly on a wrong winding |
|---|---:|---:|---:|---:|---:|---:|
| `max-unroll`, 24 December | 86.2 % | 70.8 % | 78.3 % | 49.8 % | 64.9 % | 109 of 172 |
| + TurnLinks | 93.3 % | 75.8 % | 82.1 % | **21.0 %** | **21.6 %** | **19** |
| `max-unroll`, 29 December | 91.6 % | 73.5 % | 86.5 % | 80.2 % | 78.4 % | 131 |
| + TurnLinks | 90.8 % | 72.2 % | 78.7 % | **45.5 %** | **34.5 %** | **40** |

In the five rounds the new version gains 43.9 points (95 %: 39.0 to 48.9), 91 fibres that lay mostly on a wrong winding are put right, and none is spoiled. With all 244 fibres one winding is missing at the rim instead of eight, and the numbers agree with the annotators' at 68 instead of 27 % of their points. But this version does not get as good as the older one, and the correction loses what it had gained on the held patches: they fall from 86.5 to 78.7 %, about where the older version stood before (78.3 %). The loss is spread over windings 12 to 45, between the places where windings had been lost. We think that two influences pull against each other there: the other unrolling, which is a witness with a weight of 4 along its sheets, and the fibres, which call for one to four windings more there. We do not know whether that is all. We made two trials, both thought of after we had seen the result. Allowing more than the recipe's twelve counts all the way round changes nothing (the counting stops on its own after 18). Without the bridges, the ground that its author calls a guess, the held fibres come to 40.0 % and the patches to 80.9 %, but the lines to 90.1 %. So the bridges play a part in it, but not the main one.

### In the team's own spiral fit

Does it help a fit if TurnLinks takes in the annotators' fibres first? [The plan](FIT.md) was published before the first score: which inputs, which settings, what is compared, and what the runs cannot show. The program is the team's own, at the commit of its published fits; the scores come from its frozen scorer. On our machines its present recipe gives what the team has published (59.9 and 59.8 % of the lines within a quarter winding, 17.5 and 17.2 % at the held fibres).

| inputs of the fit | 22 held fibres: points on a wrong winding | lines within ½ winding | within ¼ | patches: area on one winding | jumps in 1,000 points of the lines |
|---|---:|---:|---:|---:|---:|
| NTW: the team's inputs alone (its present recipe) | 17.6 and 17.3 % | 87.9 and 88.0 % | 59.8 and 60.0 % | 75.5 and 75.9 % | 1.0 and 1.1 |
| D: with scrollturns' rays and patches | 13.7 and 13.2 % | 92.2 and 92.2 % | 68.2 and 68.4 % | 74.8 and 74.7 % | 0.7 and 0.7 |
| N: with scrollturns' rays, patches and winding numbers | 16.7 and 16.8 % | 92.7 and 92.7 % | 69.9 and 69.9 % | 76.4 and 76.5 % | 0.7 and 0.7 |
| **T**: the same three, corrected by TurnLinks first | **13.3 and 13.1 %** | **92.7 and 92.8 %** | **69.8 and 70.0 %** | **77.0 and 77.2 %** | 0.7 and 0.7 |
| S: as T, only the numbers it is sure of | 13.4 and 13.0 % | 92.6 and 92.6 % | 69.7 and 69.5 % | 76.6 and 76.9 % | 0.8 and 0.8 |
| **U**: as T, made with the released version | **13.6 and 13.4 %** | **92.9 and 92.7 %** | **70.1 and 70.1 %** | **77.4 and 77.3 %** | 0.7 and 0.7 |

*Two seeds each, seed 1 first. Scored by the team's program, which evaluates the model of the fit. The tables above evaluate closed windings, so the two should not be compared line by line.*

**TurnLinks against the same inputs without it (T against N).** The first measure of the plan is the share of a held-back fibre's points on a wrong winding, averaged over the 22. T is 3.4 and 3.7 points below N (seed 1 and seed 2). So by the plan TurnLinks helps, with both seeds. But nearly all of it comes from one fibre near the core, `kb_20260820T151152927_000020` on windings 6 to 11, 36 to 38 mm down: in N 79 and 82 % of its points are off, in T 6 and 8 %. Without this fibre −0.1 and −0.4 points remain. (Whichever single fibre is left out, the mean lies between −3.8 and −0.1 with seed 1, between −4.1 and −0.4 with seed 2. The two seeds are two fits evaluated on the same 22 fibres, not 44 tests.) On the 21 others, on the lines and in the jumps along them the two are level; on the patches T is 0.6 points ahead.

![The held-back fibre near the core, pulled straight, in three of the fits](figures/fit_core.jpg)

*This fibre, seed 1, pulled straight: the scan is cut along it (75 mm, almost five times round the core), its own sheet runs along the middle, the neighbouring sheets above and below. Orange is where each fit has the winding that people have counted for this fibre. It is the only held-back fibre in the part that `scrollturns` counts wrongly, and the extreme case: at the 21 others N and T are at most five points apart with this seed (ten with the other), in both directions.*

Is it the numbers? D has the same rays and patches as N but no numbers, and has 11 % of this fibre wrong. With the numbers of `scrollturns` this becomes 79 and 82 %. That fits the map above ("Where do they lose a winding?"): `scrollturns` counts one winding too many at winding 12. In T the numbers are corrected, and 0.6 % of the steps on the rays and 2,488 patches as well, so we cannot say what each of these does on its own. The lesson: correct the numbers of an automatic unrolling with traced fibres before a fit gets them.

**May they replace the team's fits?** The team decides that with a program, `promote.py`: the lines have to gain a point or more, and it has to be unlikely that the held fibres lose one. In its words:

| | seeds | lines within ¼ winding | held fibres: on a wrong winding | patches | `promote.py` |
|---|---:|---:|---:|---:|---|
| T against N | 2 | +0.0 (−0.1 to +0.2) | −3.6 (−10.1 to +0.3) | +0.6 (−0.3 to +1.6) | NOT PROMOTED |
| D against NTW | 2 | +8.4 (+7.1 to +9.7) | −4.0 (−6.5 to −1.4) | −0.9 (−2.1 to +0.1) | INCONCLUSIVE |
| N against NTW | 2 | +10.0 (+8.3 to +11.7) | −0.6 (−6.0 to +5.7) | +0.7 (−0.7 to +2.0) | NOT PROMOTED |
| T against NTW | 2 | +10.0 (+8.4 to +11.7) | −4.2 (−7.5 to −0.9) | +1.4 (−0.1 to +2.8) | **PROMOTE** |
| N against D | 2 | +1.6 (+1.1 to +2.1) | +3.4 (−0.5 to +9.5) | +1.7 (+0.2 to +3.2) | NOT PROMOTED |
| T against D | 2 | +1.6 (+1.2 to +2.0) | −0.2 (−1.4 to +1.1) | +2.3 (+0.9 to +3.6) | NOT PROMOTED |
| D against FR20 | 2 | +8.3 (+7.1 to +9.5) | −4.3 (−6.7 to −1.7) | −0.4 (−1.9 to +1.1) | **PROMOTE** |
| T against FR20 | 2 | +9.9 (+8.4 to +11.5) | −4.5 (−7.7 to −1.1) | +1.9 (+0.3 to +3.5) | **PROMOTE** |
| S against T | 2 | −0.3 (−0.7 to +0.1) | +0.0 (−0.7 to +0.7) | −0.3 (−1.0 to +0.2) | NOT PROMOTED |
| U against NTW | 2 | +10.2 (+8.6 to +11.9) | −3.9 (−7.3 to −0.5) | +1.6 (+0.1 to +3.1) | **PROMOTE** |
| U against FR20 | 2 | +10.1 (+8.5 to +11.7) | −4.2 (−7.4 to −0.8) | +2.2 (+0.4 to +3.9) | **PROMOTE** |
| U against N | 2 | +0.2 (+0.1 to +0.3) | −3.3 (−9.9 to +0.4) | +0.9 (−0.4 to +2.1) | NOT PROMOTED |
| NTW against FR20 | 2 | −0.1 (−0.3 to +0.1) | −0.3 (−0.9 to +0.4) | +0.6 (+0.0 to +1.2) | NOT PROMOTED |

*Differences in points, with the program's 90 % intervals. For the held fibres, lower is better.*

Against the team's present recipe (NTW) only T and U pass, the two that TurnLinks has corrected. The rays and patches of `scrollturns` alone (D) narrowly miss: the lines gain 8.4 points and the held fibres 4.0, but on the patches up to 2.1 points could be lost, and the program allows 2.0. With its winding numbers as released (N; these are the numbers that `scrollturns` publishes, at all 9,759 points 10 lower, which puts them into the team's count) up to 5.7 points could be lost at the held fibres. Against FR20 both D and T pass; for D its author has reported this.

None of the three may replace another. T gains 1.6 points on the lines and 2.3 on the patches over D, but on the held fibres the two are level, and 1.1 points could be lost where the program allows 1.0. Against N the gain of T is mostly the one fibre above, and its interval reaches past zero. (With seed 1 alone, D would have passed against the team's recipe, and T against D: that is how close to the limit these two are.)

T has 4.2 points less wrong than the team's recipe, averaged over the 22 held fibres and both seeds, and between 3.1 and 5.3 whichever single fibre is left out. 15 of them gain more than two points from the team's recipe (NTW) to T with both seeds, and 3 lose as much, above all `kb_20261014T212252875_000096` (7 and 7 to 24 and 24 %) and `lt_20261014T055552490_000033` (19 and 14 to 33 and 33 %), both at the rim. Every fit with inputs of `scrollturns` loses them.

**Two kinds of fibres** (looked at afterwards, not in the plan). Twelve of the 22 held fibres run up and down the scroll, ten around it, and the fits treat them differently:

| | held, around the scroll | held, up and down | training, around the scroll | training, up and down |
|---|---:|---:|---:|---:|
| fibres | 10 | 12 | 102 | 70 |
| NTW | 8.9 / 8.6 % (+0.02) | 24.8 / 24.5 % (+0.06) | 5.9 / 5.9 % (+0.04) | 8.6 / 8.7 % (+0.03) |
| D | 3.7 / 3.3 % (+0.02) | 21.9 / 21.4 % (+0.13) | 4.4 / 4.7 % (+0.04) | 7.2 / 7.0 % (+0.06) |
| N | 10.0 / 10.5 % (+0.04) | 22.4 / 22.1 % (+0.16) | 3.4 / 3.3 % (+0.04) | 13.0 / 12.8 % (+0.14) |
| T | 3.1 / 2.7 % (+0.05) | 21.8 / 21.7 % (+0.16) | 2.3 / 2.2 % (+0.05) | 12.2 / 12.6 % (+0.15) |
| S | 2.8 / 2.9 % (+0.05) | 22.2 / 21.4 % (+0.14) | 2.4 / 2.3 % (+0.05) | 10.8 / 10.4 % (+0.11) |
| U | 2.9 / 2.8 % (+0.06) | 22.6 / 22.3 % (+0.16) | 2.4 / 2.5 % (+0.05) | 12.5 / 12.8 % (+0.15) |

*Share of the points on a wrong winding, mean of the fibres, seed 1 / seed 2. In brackets: how far outside the fit's own sheet the points lie (median, in windings). A point counts as wrong from half a winding onwards.*

Around the scroll the corrected inputs leave a third of the errors of the team's recipe. (The fibre near the core is one of these ten. Without it: NTW 8.2 and 8.0, D 2.9 and 2.6, N 2.3 and 2.6, T 2.7 and 2.2 %.) Up and down it they change little on the held fibres and make things worse on the training fibres. That comes with the winding numbers: N shows it as well, the fit on rays and patches alone (D) hardly does. A possible explanation, not tested: fibres around the scroll lie on the inner face of the papyrus, those up and down on the outer one, and a point counts by the nearest whole winding. The numbers are given at 9,759 points of `scrollturns`' surfaces, and may hold the fit's sheet nearer to the inner face. The fibres up and down then lie a median of 0.15 windings (about 20 µm) outside it instead of 0.03, and more of their points round to the next winding.

**Once more with the released version (U).** T's inputs were made the evening before; U's at noon on 29 December, while T was running, with TurnLinks as it is released here. The result does not depend on the version: U passes `promote.py` as T does, has 0.2 and 0.4 points more on the lines within a quarter winding and on the patches, and 0.3 points more wrong at the held fibres. Compared with N it is ahead on these fibres by 3.1 and 3.4 points, and here, too, all of that comes from the one fibre near the core.

**The whole of it once more, from a fresh clone.** On the evening of 29 December we ran arm T, seed 1, a second time, on another machine and with nothing but a fresh clone of this repository and the commands of [fit/README.md](../fit/README.md). (Seed 2 was not run again.) The verdict of `promote.py` against NTW is the same, `PROMOTE`: lines +10.0 points, held fibres −3.7, patches +1.1 (first run +10.0, −4.3, +1.5). The scores: 69.84 % of the points of the lines within a quarter winding and 92.72 % within half (first run 69.83 and 92.72), 76.6 % of the area of the held patches (77.0), 13.9 % of the points of the held fibres on a wrong winding (13.3). The two fits are nearly the same. At the 3,522 points of the held fibres they lie 0.005 windings apart in the median, and 99 % lie within 0.05; two fits with different seeds are 0.025 apart. What moves is the score: 17 of these points lie almost exactly half a winding off, in both runs, and have changed sides, and a fibre with 21 points counts as much as one with 371. **So the held-fibre score is only good to about half a point**, in the table above as well.

**Jumps along the held fibres.** The plan promised to count them and did not say how, so this was chosen when the scores were known: a jump is a step of more than half a winding from one point of a fibre to the next, with a point every 69 µm, as the team's program counts them along its 51 lines.

| fit | jumps along the 22 fibres | in 1,000 points | fibres with a jump |
|---|---:|---:|---:|
| FR20, as published | 129 / 115 | 5.3 / 4.7 | 17 / 15 |
| NTW | 118 / 122 | 4.9 / 5.0 | 15 / 15 |
| N | 90 / · | 3.7 | 13 |
| T | 79 / · | 3.2 | 11 |
| U | 91 / 84 | 3.7 / 3.5 | 11 / 11 |

*Seed 1 / seed 2. The files of the other fits were lost with a rented machine before we counted.* The inputs of `scrollturns` save a quarter to a third of the jumps. N, T and U cannot be told apart.

**Only the numbers that it is sure of (S against T).** With the 5,229 of the 9,759 numbers to which TurnLinks gives 80 % or more, the fit is level with T: −0.3 points on the lines within a quarter winding, +0.0 at the held fibres, −0.3 on the patches. So the less certain numbers neither help nor harm here, and these runs do not show that the measure of confidence is of any use to a fit.

**And without a fit?** These tables evaluate the model of the fit. Evaluated by its closed windings, like every unrolling [above](#the-teams-benchmark-for-every-unrolling), and spliced onto the patches as the fitter writes them for reading:

| closed windings of | held fibres: points on a wrong winding | lines within ½ winding | within ¼ | patches: area on one winding |
|---|---:|---:|---:|---:|
| the team's fitter, its present recipe (NTW), seed 1 | 22.3 % | 85.4 % | 57.9 % | 79.8 % |
| the same with scrollturns' rays and patches (D), seed 1 | 20.2 % | 88.7 % | 63.4 % | 80.8 % |
| the same with its numbers as well (N), seed 1 | 24.9 % | 89.3 % | 64.3 % | 80.0 % |
| the same with its numbers as well (N), seed 2 | 24.1 % | 89.2 % | 64.3 % | 80.2 % |
| all three corrected by TurnLinks (T), seed 1 | 21.6 % | 89.2 % | 64.3 % | 81.5 % |
| all three corrected by TurnLinks (T), seed 2 | 21.1 % | 89.1 % | 64.3 % | 81.3 % |
| the same, corrected with the released version (U), seed 1 | 20.7 % | 89.3 % | 64.3 % | 82.0 % |
| the same, corrected with the released version (U), seed 2 | 21.2 % | 89.1 % | 64.5 % | 82.0 % |
| **`scrollturns` corrected by TurnLinks, no fit** | **11.5 %** | **93.1 %** | **75.5 %** | **82.4 %** |

So on this scroll the correction alone scores higher than a new fit with the same inputs, on all four measures, in 25 minutes on two CPU cores instead of about three hours on an RTX 5090 (two of them for the 25,000 steps). (The fitter writes a vertex every 0.19 mm, so evaluating its surfaces is harder on it than evaluating its model; but by the model, in the first table, it stays behind on all four as well.) What a fit adds is one smooth surface without gaps.

**Six fibres that the team may want to look at.** FR20 and NTW, each with both seeds, have six of the training fibres that they were given entirely on a wrong winding, all near the rim. With the numbers of `scrollturns`, corrected or not, all six lie mostly on the right winding: three without a wrong point, two with 8 to 15 %, the sixth with 41 to 43 %.

| training fibre | winding | a point on it (z, y, x) | z from, to | FR20 | NTW | D | N | T | S | U |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| dj_20261021T180728527_000039 | 57 | 2498, 1103, 562 | 2496 to 2500 | 100 / 100 | 100 / 100 | 5 / 5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| dj_20261022T132938878_000045 | 60 | 2405, 1027, 487 | 2051 to 2837 | 100 / 100 | 100 / 100 | 0 / 0 | 43 / 43 | 41 / 43 | 43 / 41 | 41 / 41 |
| dj_20261022T133246051_000046 | 61 | 2199, 923, 373 | 2183 to 2216 | 100 / 100 | 100 / 100 | 92 / 92 | 8 / 8 | 8 / 8 | 8 / 4 | 8 / 8 |
| dj_20261022T152714932_000052 | 61 | 2241, 851, 360 | 1880 to 2577 | 100 / 100 | 100 / 100 | 59 / 56 | 15 / 12 | 9 / 15 | 12 / 9 | 15 / 15 |
| dj_20261022T181520615_000056 | 61 | 1935, 773, 350 | 1933 to 1939 | 100 / 100 | 100 / 100 | 93 / 93 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| dj_20261022T181520615_000057 | 61 | 1947, 961, 391 | 1947 to 1951 | 100 / 100 | 100 / 100 | 100 / 100 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

*Per cent of the points on a wrong winding, by the team's scorer, seed 1 / seed 2. z, y and x in voxels of the 19.2 µm level (times 8: the full scan).*

<details><summary>All 22 held-back fibres in every fit</summary>

| fibre | winding | height, mm | points | FR20 | NTW | D | N | T | S | U |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| kb_20260820T151152927_000020 | 6 to 11 | 36 to 38 | 157 | 15 / 14 | 15 / 14 | 11 / 10 | 79 / 82 | 6 / 8 | 8 / 8 | 7 / 6 |
| kb_20261019T182355177_000101 | 20 | 7 to 62 | 133 | 38 / 40 | 41 / 41 | 35 / 33 | 35 / 36 | 38 / 38 | 37 / 35 | 38 / 37 |
| lt_20261014T091434689_000044 | 20 to 24 | 57 to 60 | 260 | 2 / 2 | 2 / 2 | 1 / 1 | 2 / 2 | 3 / 2 | 2 / 3 | 2 / 2 |
| lt_20261015T071645041_000052 | 22 | 8 to 67 | 148 | 25 / 26 | 26 / 24 | 20 / 20 | 18 / 16 | 17 / 19 | 18 / 17 | 18 / 18 |
| lt_20261016T084726310_000070 | 24 to 28 | 53 to 58 | 311 | 8 / 8 | 9 / 8 | 3 / 3 | 2 / 2 | 3 / 2 | 2 / 2 | 2 / 2 |
| lt_20261016T092817272_000071 | 31 | 7 to 77 | 178 | 11 / 9 | 7 / 4 | 3 / 5 | 4 / 3 | 4 / 4 | 3 / 3 | 4 / 4 |
| lt_20261014T095124662_000046 | 32 to 33 | 10 to 73 | 159 | 1 / 1 | 0 / 0 | 0 / 0 | 2 / 3 | 2 / 2 | 0 / 1 | 2 / 3 |
| lt_20261015T092618871_000061 | 33 to 35 | 59 to 60 | 271 | 8 / 7 | 8 / 7 | 2 / 3 | 2 / 1 | 2 / 1 | 2 / 2 | 2 / 2 |
| lt_20261016T073323561_000068 | 35 to 37 | 68 to 70 | 173 | 9 / 9 | 10 / 10 | 3 / 2 | 0 / 1 | 1 / 1 | 2 / 1 | 1 / 2 |
| dj_20260901T161301263_000014 | 38 to 42 | 21 to 22 | 371 | 6 / 6 | 6 / 6 | 3 / 3 | 3 / 4 | 4 / 3 | 3 / 3 | 3 / 3 |
| dj_20261021T161111211_000032 | 41 to 43 | 36 to 38 | 196 | 7 / 7 | 6 / 7 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| lt_20261020T065435715_000093 | 43 | 8 to 76 | 168 | 35 / 34 | 34 / 35 | 27 / 25 | 26 / 24 | 26 / 24 | 29 / 27 | 22 / 21 |
| lt_20261020T070106089_000094 | 45 | 11 to 46 | 82 | 20 / 20 | 18 / 18 | 24 / 23 | 23 / 22 | 23 / 22 | 22 / 20 | 24 / 24 |
| lt_20261020T094920047_000103 | 46 | 13 to 55 | 102 | 43 / 43 | 43 / 44 | 24 / 24 | 17 / 16 | 16 / 16 | 15 / 14 | 17 / 17 |
| lt_20261012T064223338_000005 | 47 | 14 to 74 | 152 | 34 / 32 | 34 / 34 | 30 / 30 | 28 / 28 | 28 / 28 | 26 / 28 | 29 / 27 |
| lt_20261014T074939731_000037 | 53 to 54 | 68 to 69 | 108 | 6 / 7 | 6 / 7 | 3 / 2 | 3 / 4 | 4 / 4 | 3 / 3 | 4 / 4 |
| dj_20261021T172922352_000036 | 55 to 57 | 30 to 33 | 354 | 11 / 11 | 11 / 10 | 8 / 9 | 6 / 5 | 6 / 6 | 5 / 5 | 7 / 7 |
| dj_20261022T112602488_000044 | 55 | 21 to 51 | 71 | 38 / 38 | 35 / 38 | 27 / 27 | 34 / 30 | 31 / 31 | 25 / 28 | 32 / 31 |
| kb_20261014T211547317_000093 | 59 | 12 | 42 | 14 / 7 | 17 / 14 | 2 / 0 | 2 / 2 | 2 / 0 | 0 / 2 | 0 / 0 |
| lt_20261013T082112091_000022 | 60 | 71 to 78 | 20 | 40 / 40 | 35 / 35 | 25 / 25 | 25 / 30 | 20 / 20 | 30 / 20 | 25 / 25 |
| kb_20261014T212252875_000096 | 60 | 12 to 31 | 45 | 7 / 7 | 7 / 7 | 16 / 11 | 20 / 20 | 24 / 24 | 24 / 27 | 22 / 22 |
| lt_20261014T055552490_000033 | 62 | 71 to 79 | 21 | 19 / 14 | 19 / 14 | 33 / 33 | 38 / 38 | 33 / 33 | 38 / 38 | 38 / 38 |

*Per cent of the points of a fibre on a wrong winding, seed 1 / seed 2.*

</details>

### In somebody else's fits of Scroll 1

[PatchTies](https://github.com/mikulrai/PatchTies) by mikulrai, published on 30 December 2026, ties two verified patches together with the number of windings between them, as an input for the team's spiral fit. We had no part in it. At the same 2,474 places it also tried the counts of others, in full fits of 30,000 steps (planes 8,500 to 9,000 of the 9.6 µm level, 4.8 mm, seed 101):

| where the counts come from | of 1,244 hand-marked pairs, right after the fit | gain (95 % interval) |
|---|---:|---:|
| no such ties | 937 (75.3 %) | |
| PatchTies, its own count | 1,034 (83.1 %) | +7.8 (4.2 to 12.3) |
| the team's neural winding model v3 | 1,026 (82.5 %) | +7.2 (3.7 to 11.3) |
| **TurnLinks** | **1,026 (82.5 %)** | **+7.2 (3.7 to 11.3)** |
| the plain winding density | 968 (77.8 %) | +2.5 (−3.1 to 9.3) |

*Counted again by us from [its table of all pairs](https://github.com/mikulrai/PatchTies/blob/main/results/other_counts/pairs.csv); whole groups of marks are resampled (its own page has 3.7 to 11.2 for the last interval but one). The same fit run twice differs by 0.5 points, so the three good counts are level. TurnLinks gave no answer at 49 of the places; there the count of PatchTies was used.*

The counts by themselves, at 7,450 hand-marked pairs ([its page](https://github.com/mikulrai/PatchTies/blob/main/docs/OTHER_TOOLS.md)):

| | answers | right | right where there is an answer |
|---|---:|---:|---:|
| the team's neural winding model v3 | 7,450 | 6,962 | 93.4 % |
| **TurnLinks** | 7,273 | 6,847 | 94.1 % |
| PatchTies | 7,450 | 6,739 | 90.5 % |
| sheetwalk | 6,768 | 6,432 | 95.0 % |
| turncount | 5,911 | 5,598 | 94.7 % |

*Its page does not say which of our files it took. The share of right ones fits the numbers that were made without any human marks (94.9 % in [our own test](#all-unrollings-of-scroll-1)); our best files of Scroll 1 have such marks in them. The team has published [a newer model](https://github.com/ScrollPrize/villa/commit/f1fe84e) on 31 December, which is not in this comparison.*

### And for the writing?

![Windings 30 and 29 of PHerc. 332 laid flat, with rows of ink, the ink alone, and a control](figures/ink_0332.jpg)

*Windings 30 and 29 of PHerc. 332, laid flat from the corrected windings of scrollturns: papyrus from the scan (9.6 µm), with the answer of the ink network [Reader V5](https://huggingface.co/domenicor046/reader-v5) by Domenico Russo (code MIT, weights CC BY-NC 4.0) in black. The rows at this place were first shown by the network's author, in its README. Below: the ink alone, and as a control the same place with the layers of the scan in reverse order. A technical test, without any reading.*

So the corrected windings can be read by an ink network as they are. Does the correction help the reading? On this scroll we cannot show it. This is the only place where we found clear rows, and all seven published unrollings that we know agree about the sheet there (but for spots of 0.9 of 29 cm² at most); the large changes of the count lie where we have seen no writing. With two of them the correction even does harm: after it, `sheetwalk` leaves the sheet here on 5.9 of 29 cm² and `VOLUTA` 1.0 on 3.6, and the fifth row is mostly lost (`scrollturns` stays on it, `VOLUTA` 1.1 leaves it on 0.8 cm²). Both lose windings further out. The numbered fibres say that a winding is missing, but not where, and it seems that the solver has put it back here, at the wrong sheet. That fits their patches in the table above, which get worse as well. So where a winding has been put back, somebody should look (`live --places` lists the doubtful places).

**Do rows of ink run on better on our unrolling of a prize scroll? No, worse.** On nine windings of PHerc. 125 [sheetwalk](https://github.com/musicowololo-source/sheetwalk) has shown rows of ink with a test that needs no letter. We gave our surfaces of the same windings to the same ink network (Argus V3), scan and test; plan and rule were fixed before we saw any ink on them. Rows stand out beyond chance at 59 of 100 places on sheetwalk's sheet, at 43 of 100 on ours with sheetwalk as a witness, at 31 of 103 on ours alone; in the control at one or two. Then we found a fault: our columns had slipped sideways, so the sheet lay torn. We mended it, wrote down what we expected (about 50 and 38 places) and read again: 37 and 39 of 100, still worse. Checked afterwards: our sheet in sheetwalk's layout shows rows at 48 of 100 places, and the share of the ink that repeats differs by −0.009 (95 %: −0.020 to +0.004), by our rule the same. So a part of the loss (two thirds by the ink that repeats, a third by the count of places) comes from how our windings come out when they are laid flat, not from which sheet we follow. Our program for laying flat is not the reason: laid flat with sheetwalk's own, our windings show rows at 41 of 100 places, and the same ink, moved point by point into sheetwalk's layout, at 46. So on our closed windings themselves the lines come out bent, by about 0.3 mm. Where that happens is open. Where the unrollings part, the ink does not decide. The nine windings are sheetwalk's choice, which may favour it. No letter was read.

| PHerc. 125, windings 41 to 49 | sheetwalk | ours, sheetwalk as a witness | ours alone |
|---|---:|---:|---:|
| Places where rows stand out, first files (as planned) | 59 of 100 | 43 of 100 | 31 of 103 |
| The same, mended files (expected: about 50 and 38) | | 37 of 100 | 39 of 100 |
| Share of the ink that repeats, ours minus sheetwalk's (95 %), first; mended | | −0.027 (−0.048 to −0.009); −0.029 (−0.043 to −0.014) | −0.037 (−0.059 to −0.017); −0.030 (−0.048 to −0.012) |
| Our sheet in sheetwalk's layout (looked at afterwards) | | 48 of 100; −0.009 (−0.020 to +0.004) | not read |
| Our windings laid flat with sheetwalk's program (looked at afterwards) | | 41 of 100 | not read |
| Control, layers in reverse order: first; mended; sheetwalk's layout; sheetwalk's program | 1 | 2; 1; 0; 1 | 1; 0 |

**Once more, with two changes: nearer, and still behind.** Since then the slits across our closed windings are closed before they are laid flat, and our numbers can be put on sheetwalk's own surfaces (`onto`), which these pages advised for reading. [Plan, rule and forecast](https://github.com/marttibot/turnlinks/blob/bde35ec04b881e6ee7762e9c9627271d9295b6e4/.github/ink/PLAN.md) were online before any ink was read, and GitHub's machines read it with sheetwalk's program ([the run](https://github.com/marttibot/turnlinks/actions/runs/52832847973)). They printed counts only; no picture of ink was kept, and no letter was read. (Two of the ten jobs met a processor that is three times slower and ran out of time; the same two halves were read again on others, [`onto`](https://github.com/marttibot/turnlinks/actions/runs/52881079702) and [ours](https://github.com/marttibot/turnlinks/actions/runs/52885323504).)

| PHerc. 125, windings 41 to 49, 30 and 31 December | sheetwalk, read again | our numbers on its surfaces (`onto`) | ours as published |
|---|---:|---:|---:|
| Places where rows stand out | 57 of 97 (59 %) | 44 of 98 (45 %) | 48 of 99 (48 %) |
| Expected beforehand | 57 to 59 % | 53 % | 42 % |
| Share of the ink that repeats, less sheetwalk's (95 %) | | −0.026 (−0.040 to −0.013) | −0.019 (−0.034 to −0.004) |
| By the rule of the plan | | worse | worse |
| Control, layers in reverse order | not read again (1 of 100 before) | 0 of 98 | 2 of 99 |

So on this scroll read sheetwalk's windings. (The places lie 1 cm apart along the strip, so their number depends on its length. The differences are taken at the 96 and 97 places that both have.) With the slits closed ours have rows at more places than before, 48 of 99 after 37 of 100. Our numbers on sheetwalk's surfaces did not do better than on our own, although we had expected it: over 83 % of the area they are its surfaces unchanged, and where the two counts part they go over to another one. Every such seam is a step for a line of writing. Whether the seams do the harm or the numbers, this test cannot tell.

**Where a fibre has put a sheet right, do the lines of writing run on? We cannot tell.** For Scroll 1 the team has published [a 3D map of the ink](https://scrollprize.org/data_browser/PHercParis4). At every place where one of six published unrollings changes its winding along a traced fibre, [a program](../src/eval/lines_run_on.py) laid the sheet flat on either side, as that unrolling has it and as TurnLinks has it once it has taken in all fibres, and compared the heights of the lines of writing on the two sides. [Plan, rule, forecast and a rehearsal with drawn lines](../.github/writing/PLAN.md) were online before any ink was read; [counts only](https://github.com/marttibot/turnlinks/actions/runs/52911116968), no letter was read and no picture kept. At 213 places the two sides agree by +0.01 before and by −0.01 after the fibres (1 = lines at the same heights; gain −0.01, 95 % −0.08 to +0.06). But where no number changes and nobody doubts the sheet, it is −0.01 as well, and there we had expected 0.4. So the test is blind: the lines in this map are too faint for it. It says nothing for the repair or against it ([what we found when we looked for the reason](../.github/writing/PLAN.md#what-came-out)).

### And the papyrus itself?

**By the rule that we had set it cannot tell. In Scroll 1 it agrees with the repair, by a little.** The fibres of a papyrus run along the winding for centimetres, each at a height of its own. So from top to bottom a sheet has a pattern like a bar code, and where the sheet goes on, so does the pattern. At the places where a published unrolling changes its winding along a traced fibre, two programs ([`runs_on.py`](../src/eval/runs_on.py), [`grain_runs_on.py`](../src/eval/grain_runs_on.py)) laid the sheet flat as that unrolling has it, and as TurnLinks has it once it has taken in all fibres, and compared the pattern on either side of the border. The traced fibres themselves were left out. [Both plans, with rules and forecasts, were online first](../.github/grain/PLAN.md).

| how well the pattern runs on | places | as the unrolling had it | after TurnLinks | gain (95 %) |
|---|---:|---:|---:|---:|
| PHerc. 332 and 1451, by which the rule goes | 104 | +0.15 | +0.17 | +0.01 (−0.01 to +0.04) |
| Scroll 1 | 548 | +0.14 | +0.15 | +0.02 (+0.01 to +0.03) |
| all three | 652 | +0.14 | +0.16 | +0.02 (+0.01 to +0.03) |
| *where nobody doubts the sheet* | *1,235* | | *+0.23* | *the sheet next to it: +0.17* |

*1 would be the same pattern on both sides. A sheet from somewhere else in the scroll has about +0.11 at such places.*

In Scroll 1 we had expected nothing, because the measure hardly knew a sheet from the next one there. That is why it was not to count. But at 308 of its places the pattern runs on better after the repair, and at 240 worse. (A first program had usable halves at only 194 places, and found no difference.) So in the sum of hundreds of places in Scroll 1 the papyrus leans a little towards the repair (by a plainer measure +0.01, 0.00 to +0.02), and at a single place it says nothing. Nor is it a judge between TurnLinks and others where nobody knows the answer: our own wrong sheets look a little righter to it than those of others (+0.18 at 27 places, which may be chance), and our links look at the same papyrus.

### The lines, and how near the surfaces run

**Does a number stay on its sheet?** 51 lines follow one sheet each for about three windings (windings 49 to 53). This test uses an older program of ours ([lines0332.py](../src/eval/lines0332.py)). It measures the same as the benchmark above does on the lines, but finds the two sheets on either side of a point in another way, so the two differ by 1 to 2 points. The rows of the others are their own published values. The scorer is the team's: share of all points that lie within a quarter and within half a winding of their line's median.

| | within 1/4 winding | within 1/2 winding |
|---|---|---|
| TurnLinks, numbers | 57.6 % | 82.6 % |
| TurnLinks, surfaces | 56.7 % | 82.6 % |
| spiral fit fed with rays of winding_model_9um only (windsync, two runs) | 5.8 % | 11.1 % |
| spiral fit fed with windsync's field only (two runs) | 22.5 % | 43.3 % |
| [windcon](https://github.com/praysimanjuntak/windcon), spiral fit without annotation of this scroll (November 2026) | 57.0 % | 85.1 % |
| FR20, the team's best fit, with about 280 hand-traced fibres, 181,000 automatic ones, 50,789 patches and the anchors | 60.0 % | 88.0 % |
| [scrollturns](https://github.com/NikhilGogu/scrollturns), its winding volume, without annotation, by its own account (December 2026) | **83.1 %** | **94.4 %** |

**How close to the sheet do the surfaces run?** The author of scrollturns [evaluated several unrollings of this scroll](https://github.com/NikhilGogu/scrollturns#other-unrollings-of-pherc-332) on 28 December, along the same 51 lines: how many of their points lie within 38 µm of the surface of the right winding? In scrollturns 88.9 %, in VOLUTA 85.2, in nwc-spiral 81.2, in max-unroll 79.8, in TurnLinks without any mark 72.1, in FR20 70.3 and in sheetwalk 68.5 %. Along the fibres that the team has numbered (22 and 172) TurnLinks without any mark is last there, with 59.7 and 55.7 % (sheetwalk 60.2 and 56.5). The first four start from a network that the team published on 18 December. It tells pressed sheets apart better than the older surface prediction from which sheetwalk and we start. We have repeated this test with a program of our own, which measures slightly differently: `PHerc0332_best`, which had scrollturns as a witness and has the fibres in it, but none of these lines, has 88 instead of 74 % of the points within 38 µm, and 97 instead of 94 % within 77 µm (scrollturns 86 and 94, VOLUTA 85 and 97 %). So where the exact place of the sheet matters, a surface of ours should be laid onto a better one first (`PHerc0332_best` is, since 29 December). For reading ink that was not enough in [the one test that we have](#and-for-the-writing).

## 5 to 9. More scrolls and more surfaces

[MORE_RESULTS.md](MORE_RESULTS.md) holds [PHerc0139 next to other unrollings](MORE_RESULTS.md#5-pherc0139-next-to-other-unrollings), [the surfaces of Scroll 1](MORE_RESULTS.md#6-the-surfaces-of-scroll-1), [reading along the surfaces: PHerc1447](MORE_RESULTS.md#7-reading-along-the-surfaces-pherc1447), [more scrolls](MORE_RESULTS.md#8-more-scrolls), [which way does it turn?](MORE_RESULTS.md#9-which-way-does-it-turn).

## 10. What goes wrong

- **Sheet switches.** By itself TurnLinks switches to the next sheet every 4 to 8 cm along a fibre, more often than the best other unrollings of the same scrolls ([the table](#fibres-that-people-trace)). This is what marks correct, each on its own sheet.
- **Crushed sheets.** The share of the steps from one marked sheet to the next that are right on the numbers of Scroll 1, from the core outward:

  | our windings | -90 to -76 | -75 to -61 | -60 to -46 | -45 to -31 | -30 to -16 | -15 to -1 | 0 to 14 | 30 to 44 |
  |---|---|---|---|---|---|---|---|---|
  | right | 99 % | 99 % | 93 % | 95 % | 79 % | 84 % | 88 % | 95 % |

  Most often a sheet is counted twice (3.1 % of the steps on the surfaces); more rarely one is lost (0.8 %). Our windings -30 to 14 are the crushed part: 46 % of the area. There the number of windings between two human marks is right for 67 % of the pairs, in the other unrollings for 37 to 63 %.
- **Places without a detected sheet.** The windings are closed, so they continue where the sheet is torn and where the surface prediction shows nothing: 30 % of the area of Scroll 1, half of that in the crushed third at planes 1,536 to 3,780. In small holes the surface is right, in large ones it is a guess ([SURFACES.md](SURFACES.md#how-good-it-is)).
- **Sheets that fold back.** The closed windings come from a field that has to rise outward everywhere. Where a sheet turns back on itself they cannot follow it, although the numbers of its pieces do. This happens at one end of the flat roll of PHerc. MANB: 0.8 % of the pieces lie two windings or more away from the closed ones, nearly all of them there, and the closed windings lose the longest fibre.
- **Errors over long distances.** The large verified patches run along one sheet for many centimetres. 81.4 % of their area lies on one of our windings, the rest one sheet off. The newest fit, which was made with these patches, reaches 93.9 %.
- **The mass of a sheet is not the same everywhere.** Between two human marks on Scroll 1 there is on average 1.08 times the papyrus that two touching sheets hold from centre to centre, 1.01 to 1.18 times in the inner part, and in the outermost few windings, where the sheets are thick and loose, 1.8 times as much. So a count by
  mass is no proof over many windings, and `src/eval/papyrus_per_turn.py`, which measures the papyrus between the windings of any unrolling, can point to a place but cannot decide.
- **Some scrolls are poorly connected**: PHerc0257, PHerc1218, the right side of PHerc0826 (section 8).
