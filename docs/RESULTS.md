# Results

Words: a **winding** is one time round the roll (others also call it a wrap; programs, files and a few pictures say `turn`). **m7** is the team's public surface prediction, from which all sheets here are detected (on PHerc0139 it was an older one). A **tifxyz** is one surface as three pictures of x, y and z. The **umbilicus** is the axis of the
roll, the core its inner end. The **cut** is the half-plane from the core where the number steps to the next winding. How every test works: [EVALUATION.md](EVALUATION.md). Areas are true areas of the surfaces. Our files count the windings of Scroll 1 from -92 at the core; the pages, and the parts about [counts all the way round](#a-count-that-holds-all-the-way-round), from 1.

**What was used for choosing.** The numbers of Scroll 1 are made without the marks, patches and segments that they are compared with. Exceptions, said plainly:

- Scroll 1 has the settings of PHerc0332 and the mass of a sheet that was measured in its own scan. About ten other versions were scored on its marks while the program was written, and two changes were given up because they did worse there ([CHOICES.md](CHOICES.md)).
- The way in which a fibre is tied as a mark was chosen with the same fibres that are counted in the next section, on PHerc0332 and PHercMANB ([the versions](CHOICES.md)).
- The step costs and the weight of the fibres were measured on published windings of PHerc0139. `SHARE` and `SKIP` were chosen on slabs of Scroll 1, PHerc0139, PHerc0332 and PHerc1218, the first values of `TILT` and `RHO` also on four blocks of Scroll 1 against the July segments.
- The settings of PHerc0332 were chosen with the marks of PHerc0332. Its results show what the method can reach there, not how it does on a scroll that it has not seen.
- PHerc0257, 0813, 0826 and 1218 are counted with a public spacing field, the output of a neural network of the community. Scroll 1, PHerc0139, PHerc0332, PHerc1451 and PHercMANB are counted by the mass of the papyrus. For the scan of PHerc1447 there is no such field: it is numbered without a count.

## Fibres that people trace

Annotators of the team trace single fibres in VC3D, over centimetres and sometimes several times round the scroll, and link two fibres where they meet. The team publishes [the stores in which VC3D keeps them](https://dl.ash2txt.org/other/annotators/fibers_db/). On 27 December 2026 they held, in the parts of the scrolls that we have numbered, 306 in PHerc0332, 908 in PHerc0139, 759 in PHerc1451, 421 in PHercMANB and 910 in PHercParis4 (Scroll 1: the copy of 18 December), with the links that a person has set. We ask two things of the winding numbers. (Beside the unrollings above there are three more of PHerc0332: [VOLUTA](https://github.com/AndreasHad04/voluta-pherc0332) by AndreasHad, and nwc-spiral-20261222 and max-unroll-20261224 by SuperOptimizer, from the [community folder](https://dl.ash2txt.org/community-uploads/forrest/volcomp/PHerc0332/segments/) of the team's server.)

- *Along a fibre.* It stays on its sheet, so along it the number may only change at the cut where the counting begins anew. We follow every fibre from one piece of sheet to the next, with a point every half millimetre, and count where the number changes although it must not: there the numbers have **switched sheets**. This can only be asked where a numbered piece of sheet lies under the fibre, at 46 to 65 % of the points. (A few points that seem to lie on the next sheet, because the scan does not show the right one there, do not count; it takes several millimetres.)
- *At a link.* The annotator says that both fibres lie on one winding there, or on two neighbouring ones. Do the numbers of the two fibres fit this? Links where one of the two has no number are left out.

> **Corrected on 28 December.** VC3D goes on for about 3 mm beyond the last point that somebody has set, on either side, and stores these guessed ends with the line. Until then we had counted them, too: a fifth of the length. Most of the sheet switches of scrollturns, VOLUTA and sheetwalk that we had reported lay in them, for instance 85 of the 102 of scrollturns in PHerc0332. All tables here are made anew, with the part between the outermost points that a person has set, and only this part goes in as a mark now, as in the team's spiral fit.

| | | points of the fibres on a sheet with a number | one sheet switch in every | links on one winding that fit | links to a neighbour that fit |
|---|---|---|---|---|---|
| PHerc0332: 306 fibres, 15 m, 245 links | the team's best fit FR20, given 303 traced fibres | 52 % | 986 mm | 155 of 179 | 15 of 20 |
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

Along a fibre the best other unrolling of each scroll keeps to its sheet much longer than TurnLinks by itself: in PHerc0332 scrollturns nearly seven times, in PHerc0139 and PHerc1451 VOLUTA three times. (Not because they have numbers for fewer points: in Scroll 1, only at the points where both have one, ours by itself changes as often as at all points.) At the links most of them are about equally right.

So let TurnLinks [hear the best of them as a witness](USAGE.md#other-unrollings-as-witnesses), with a strong voice (`SAY` 4; in Scroll 1 it hears four, each with 0.5). Then most of this difference is gone, still without any mark of people, and TurnLinks has a number for more points of the fibres than its witness.

**One after the other, as while somebody traces.** What a fibre or a link says goes in as a mark ([how](USAGE.md#one-after-the-other-live): `live --watch` reads the store while somebody works in it). The pieces of sheet along a fibre are all tied to one of them, so that it keeps together, and a link ties two whole fibres ([why](CHOICES.md)). We gave all fibres of five scrolls in this way, always beginning with a version from before any fibre ([a solved scroll](DATA.md#solved-scrolls), in Scroll 1 `PHercParis4_best`), and then the links between them:

| | fibres | time for all | half of them within | the longest | changed something | sheet switches along them, before | after all fibres | after the links, too | links that fit, before | after |
|---|---|---|---|---|---|---|---|---|---|---|
| PHerc0332, by itself | 306, 15 m | 2 minutes | 0.05 s | 9 s | 73 | 113 | **2** | **1** | 181 of 217 | 206 of 227 |
| the same, with scrollturns as its witness | 306, 15 m | 2 minutes | 0.13 s | 7 s | 19 | 24 | **0** | **0** | 196 of 224 | 201 of 226 |
| PHercMANB, by itself | 421, 18 m | 11 minutes | 0.09 s | 66 s | 90 | 144 | **0** | **0** | 263 of 325 | 283 of 333 |
| the same, with sheetwalk as its witness | 421, 18 m | 8 minutes | 0.16 s | 107 s | 68 | 106 | **0** | **0** | 278 of 333 | 271 of 335 |
| PHerc0139, with VOLUTA as its witness | 908, 53 m | 22 minutes | 0.17 s | 34 s | 202 | 323 | **1** | **0** | 757 of 874 | 739 of 878 |
| PHerc1451, with VOLUTA as its witness | 759, 31 m | 6 minutes | 0.10 s | 44 s | 121 | 187 | **0** | **0** | 553 of 652 | 541 of 655 |
| Scroll 1, `PHercParis4_best` | 910, 63 m | 20 minutes | 0.39 s | 47 s | 130 | 182 | **4** | **4** | 314 of 363 | 325 of 366 |

*One CPU core, on a machine that did other work, too. Time: of the solver, for one fibre. PHercMANB is pressed flat, but orderly. `PHercParis4_best` has heard four witnesses and has the lines and patches of people already.*

So with marks it is the other way round than without. Along these fibres there are 8 sheet switches in FR20, the team's best fit of PHerc0332, which was made with 303 traced fibres, and none or 1 in TurnLinks; in Scroll 1 132 in the team's newest fit, which was made with the lines and patches of people, and 4 in TurnLinks, which had them, too, and these fibres (without the fibres: 182). The fibres were given to TurnLinks: this says how well marks are kept.

**And in the files to download?** `PHerc..._best` were solved with all fibres and links at once ([what is left in them](#four-whole-scrolls)). What counts for reading are their closed windings, and these can be asked like the surfaces of the others: in `PHerc0332_best` there are no sheet switches along the fibres (in 9.3 m), in `PHercMANB_best` there are 2 sheet switches along the fibres (one in 5.2 m), in `PHerc1451_best` there are 5 sheet switches along the fibres (one in 3.9 m), in `PHerc0139_best` there are 10 sheet switches along the fibres (one in 3.6 m).

**The links** do not fit better in the end than before: 383 of 2,460 do not, and 348 did not (every scroll counted once, with its witness). Why? In the three files `PHerc0332_best`, `PHerc1451_best` and `PHercMANB_best` it is 178 of 1,220. Of these, 174 join a fibre along the scroll, which lies on the back of its sheet, with one that goes round, and 168 are off by one winding. We looked for the sheet on which such a link wants the fibre along the scroll to be: at half of these links a piece of it was detected at 5 % of the fibre or less. So two sheets are pressed together there, only the other one was detected, and the fibre hangs on that. The numbers of the sheets can be right all the same.

The annotators are not wrong there. On one winding the fibre along the scroll has to run outside of the other one, on the back of the same sheet; at a link to the neighbour it has to run inside, on the back of the sheet before. This can be looked up without any number. In four scrolls (all but Scroll 1) it is so at 1,901 of the 1,922 links between two such fibres, and at 257 of the 263 that do not fit our numbers.

[![PHerc. MANB as one sheet: where the winding number has changed, and the fibres](figures/manb_fibres.jpg)](figures/manb_fibres.jpg)<br>
*What these fibres have changed, one after the other in the order in which they were traced, each link as soon as both of its fibres were there ([as a film](https://github.com/marttibot/turnlinks)). Orange: this papyrus lies one winding further out than before the first fibre. Blue: one further in. 25 % of the sheet has another number at the end, and 53 % of that lies more than 1 cm from any fibre. The picture shows changes, not proven corrections: how right they are away from the fibres is the next question.*

Single fibres can move much of a roll: with fibre 63 of this film, and its link, 30 % of all pieces of sheet got another number, and fibre 145 took 23 % of them back. For such a part the scan says nearly as much for one count as for the other, and one fibre decides. So the page names every mark that moves more than 3 % of a scroll, for somebody to look at it.

PHerc1451 is one of the scrolls in which the annotators trace at present, and by itself TurnLinks is the weakest of the three there. So there it hears VOLUTA, with the weight 4, which was chosen with these fibres. This version, before any fibre, is [ready to download](DATA.md#solved-scrolls). One place needs people. A tear goes through this scroll near plane 34,900 of the scan. The [author of VOLUTA](https://github.com/AndreasHad04/voluta-pherc1451) finds that below it the windings 20 to 48, and further down also the windings 49 to 61, are too short for their numbers, which must be one or two too high there; sheetwalk counts as VOLUTA does, and so do we. Of the fibres that people have traced across the tear, those on the inner windings say that the count goes on as it is. Six on VOLUTA's windings 38 to 66 say 0, 0, 1, 3, 6 and 7 windings more above it.

The first question to the unrollings of Scroll 1, with 645 fibres that the team keeps for tests, 51 m together. Most of them run along patches that people have verified, so for the two results that were given these patches it is no test on new ground:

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

So our numbers count the windings well and slip from one sheet to the next more often than those of VOLUTA, scrollturns and sheetwalk. This is the kind of mistake that a mark puts right.

### Do fibres help beside themselves?

After these marks the numbers are right along the fibres that were given. That is no test. So we gave every second fibre of a scroll and asked along the others, and then the other way round:

| | fibres given | sheet switches along the others, before | after | along the given ones, after | time for one half |
|---|---|---|---|---|---|
| PHercMANB | 208 and 208 | 144 (one in 71 mm) | **147** (70 mm) | 0 of 144 | 7 minutes |
| PHerc0332 | 153 and 153 | 113 (one in 76 mm) | **106** (81 mm) | 2 of 113 | 3 minutes |

No: along the others there are about as many sheet switches as before. A fibre is a line on one sheet, and the others lie millimetres or centimetres away from it, often on other windings. The solver keeps a mark at the least cost. The sheet closes at the fibre, and where it still has to be torn, the tear goes to the cheapest place, sometimes across another fibre. So fibres have to be traced where the numbers are wrong ([below](#which-fibre-first)). With marks that carry a number it is a little different, because a number counts through the whole scroll: given 161 of the numbered fibres of PHerc0332, the numbers of 22 others are right at 89 instead of 73 % of their points.

**Marks that count carry further.** scrollturns counts PHerc0332 best without any mark. Do marks beat it where nobody has set one? We let TurnLinks begin with it, as a witness with a strong voice (`SAY` 4), held back a fifth of all 182 numbered fibres, five times, each time another one, and let the others play a person who counts the sheets from the core to the rim. Where his count and the numbers part, by the same number, at three heights or more, he says once for all these heights that [a winding is missing there all the way round](#a-count-that-holds-all-the-way-round). Then he gives his fibres with their numbers. Asked along the fibres that were held back ([held_back.py](../src/eval/held_back.py)):

| along the fibres held back | right number | right or one off | points with a number |
|---|---|---|---|
| scrollturns, no mark | 93 % | 98 % | 11,590 |
| TurnLinks, started from scrollturns, no mark | 91 % | 98 % | 13,044 |
| after 1 to 2 counts all the way round | 94 % | 99 % | 13,024 |
| and after the fibres with their numbers | **95 %** | 100 % | 12,997 |
| TurnLinks by itself, no mark | 60 % | 94 % | 12,392 |
| after 4 counts all the way round | 84 % | 99 % | 12,300 |
| and after the fibres with their numbers | **88 %** | 99 % | 12,280 |

So a count that holds all the way round, said at several heights in one mark, helps far away from where somebody has counted, and one that is said of a single place does not ([below](#a-count-that-holds-all-the-way-round)). `PHerc0332_best` was made in this way, with all fibres.

### Which fibre first?

Most of these fibres say what the numbers said already. Something changed for 73 of 305 in PHerc0332, 90 of 412 in PHercMANB, 130 of 908 in Scroll 1. Can the program say beforehand where a fibre is needed? `live --places` lists the places where most of the clear links lie between two pieces of sheet with different numbers. We gave all fibres again, in the order in which people had traced them, at random, and those first that pass within 1.5 mm of the most doubtful places. In between we counted the sheet switches along all of them, also along those not yet given:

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

In PHerc0332 the first 100 fibres at doubtful places remove as many sheet switches as the first 180 that people traced, in PHercMANB 180 as many as 300. (A fibre mends its own line and little beside it. So this says how soon the wrong places are found, not that a fibre there helps others more.) In PHercMANB the very first ones bring little: only at 6 of the 30 heaviest places does one of these fibres run along the torn sheet itself, elsewhere the closest one runs past it on another sheet. (A fibre that is traced at the place itself should do more, but we could only give those that people had traced anyway. The order also matters a little for the end, because a fibre finds its sheet more easily where the numbers are right.) *To repeat it: `traced.py RUN FIBRES --give --order doubtful --every 20`, or `--order traced`.*

### And the number itself?

**A fibre does not say on which winding it lies.** The team has counted that, and has given a number for the whole scroll to most of the fibres of PHerc0332, in two parts for tests. Asked along these fibres, with one constant free:

| PHerc0332, points on the numbered fibres | right number | right or one off |
|---|---|---|
| *given the numbers of most of these fibres:* the team's fit FR20 | 95 % | 100 % |
| scrollturns | 93 % | 98 % |
| TurnLinks by itself | 60 % | 94 % |
| max-unroll | 52 % | 89 % |
| VOLUTA | 50 % | 63 % |
| sheetwalk | 50 % | 65 % |
| nwc-spiral | 48 % | 83 % |

Given without their numbers, the fibres mend the sheets and hardly the count; one answer to a question about the count [mends most of it](#a-count-that-holds-all-the-way-round). And with the numbers? We gave the 161 fibres of the first part with them and asked along the 22 of the second part: 73 % of their points had the right number before, 89 % after (right or one off: 92 and 99 %). ([traced.py](../src/eval/traced.py) asks all this. The shares are higher than at [single points](#4-pherc0332-against-the-teams-anchors), because a single point often finds the next sheet.) These tests with numbers use an earlier export of 255 fibres; 183 of them have a number, one of these has too few points that a person has set. With all 306 fibres, and the team's numbers of 194 of them, this scroll is [ready to download](DATA.md), as `PHerc0332_best`, PHerc0139 as `PHerc0139_best`, PHerc1451 as `PHerc1451_best`, PHercMANB as `PHercMANB_best`.

## 1. Side by side

All places here are set by a rule, not by eye.

**Writing.** Three places at half the height of Scroll 1, straight down from the umbilicus, a quarter, half and three quarters of the way out (counted in our windings). Papyrus from the CT, writing from the team's 3D ink prediction of 26 September 2026, read along all surfaces in the same way
and at the same depth. Ours are cut out of the long page, so they are laid flat. The others are shown as they were published: single windings, with a gap from each to the next.

![Three places of Scroll 1, unrolled three times](figures/scroll1_side_writing.jpg)

*10.4 x 14.6 cm each. Pale: no sheet was detected there, our surface follows its neighbours. The pictures are a technical test of the unrolling; we do not read, transcribe or interpret the text (see section 6).*

A quarter and half of the way out, all three show the same sheets. Three quarters of the way out, where the sheets are crushed and the three count differently, they show three different ones.

**Fibres.** The same places on the surfaces of TurnLinks, sheetwalk, VOLUTA, scrollturns and the team. They lie at a quarter, half and three quarters of the height, and on the winding a quarter, half and three quarters of the way out, always in the direction down from the core. On PHerc1447 they are the middles of the
three segments that the team has published with letters. Left in every picture: the scan with the windings of the method, 4.2 mm wide; the red winding is the one that lies flat beside it, 11 x 5.2 mm. All methods are laid flat by the same rule, one plane of the scan per row, and read at the same depth, that of the brightest
papyrus. White: no surface. Bluish: no sheet was detected there, our surface follows its neighbours. Black: the surface runs through air.

![Scroll 1](figures/side_scroll1.jpg)

![PHerc0332](figures/side_pherc0332.jpg)

*FR20 is the team's best published fit of this scroll. No surfaces of it are published. We made them from its published weights with a small program of our own; it gives the same winding numbers as the team's code (0.001 windings at most at 14,000 points).*

![PHerc1447](figures/side_pherc1447.jpg)

**Along a fibre.** The middle 12 cm of the longest fibre that somebody has traced round each scroll (one that windings back on its way is left out), on the closed windings of several programs: 12 mm high, laid flat, the scan at the depth of the brightest papyrus. The fibre runs between the two lines. Yellow: this winding follows it. Red: there the program has it on another winding. TurnLinks was given these fibres (in Scroll 1 only the lines and patches of people), FR20 303 fibres of its scroll, the others none. Single points do not count, only two millimetres or more. (In PHerc. MANB our closed windings lose this fibre where the sheet [folds back on itself](#10-what-goes-wrong). The numbers of the pieces under it are the same all along.)

![The papyrus along a traced fibre in five scrolls, on the windings of several programs](figures/along_fibres_all.jpg)

These pictures show how well each surface follows a sheet. They do not show who has the right number: the sheets look alike, and at some of the places one program lies on the next sheet ([who is right how often](#all-unrollings-of-scroll-1)). In the folded place a quarter of the way out in Scroll 1 sheetwalk follows its sheet better than we do.

## 2. Scroll 1 (PHercParis4) against people

We gave TurnLinks the surface prediction, the CT, and the published umbilicus, and no patch, point or segment. The sheets are counted by their mass alone. Planes 1536 to 9120 of the 19.2 µm level, 14.6 cm of height, 13.3 million pieces of sheet. This is 84 % of the papyrus of the scroll. Below it lie 2.4 cm that are crushed, and we left them out.

### Two marks on one line

The team publishes the inputs of its spiral fit for this scroll. Among them are 256 lines across the sheets, on which people have given a number to every sheet that is crossed (254 count within the line, 2 in the numbers of the whole scroll). Take two marks of one line: how many windings lie between them? There are 16,269 such pairs in
`relative_windings.json`. [windsync](https://github.com/mevlanayalcin/vesuvius-windsync) reports the same test; its numbers below are from its page of 22 December 2026. The newest published fit (26 September 2026) has these lines among its published inputs. Whether the segments of July were made with them we do not know. The lines lie between planes 3,264 and 8,626.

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

By the distance of the two marks, and by the place of the inner one (in our windings, the same marks for all; the team's windings are 99 higher):

| inner mark on windings | -90 to -76 | -75 to -61 | -60 to -46 | -45 to -31 | -30 to -16 | -15 to -1 | 0 to 14 | 30 to 44 |
|---|---|---|---|---|---|---|---|---|
| pairs | 4,929 | 5,763 | 2,274 | 1,911 | 331 | 331 | 247 | 64 |
| TurnLinks: right | 100 % | 99 % | 91 % | 86 % | 65 % | 69 % | 74 % | 88 % |
| TurnLinks: right or one off | 100 % | 100 % | 98 % | 95 % | 89 % | 98 % | 98 % | 100 % |
| newest published fit: right | 99 % | 99 % | 92 % | 86 % | 54 % | 66 % | 41 % | 96 % |
| July 2026: right | 100 % | 99 % | 91 % | 86 % | 56 % | 67 % | 53 % | 68 % |

- Inside, up to winding -61, nearly every pair is right, over up to 51 windings.
- Further out all results get worse at the same places. **Between windings -30 and 14, where the sheets are crushed into each other, 69 % of our pairs are right**, and 56 and 60 % of those on the published surfaces.
  These are only 66 lines, too few to tell the three results apart: when whole lines are drawn again at random, the lead over the newest fit lies between -6 and +32 points.
- Beyond winding 15 there are only few marks (from 15 to 29 only 25 pairs, too few for the table), and in the lowest 23 % of the height (28 % of our area) there are none. The scroll is crushed there: 47 % of our surface has no detected sheet under it, against 23 % further up, and on only 6 to 20 % of the area our number is the same as in the two published results.

**Asked again by a second program.** A checker (an AI agent that had not seen our test) wrote its own: the exact distance from every mark to the triangulated surfaces, and the windings followed along the line. It finds the same 254 lines and 16,269 pairs. TurnLinks / newest fit / July 2026:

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

Since 23 December 2026 others have published unrollings of this whole scroll, too: [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (136 windings), [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) by AndreasHad (133), [turncount](https://github.com/YKZidan/turncount) by Youssef Zidan (129) and [scrollturns](https://github.com/NikhilGogu/scrollturns) by Nikhil Gogu (136). All four were made without the marks of people, like ours. (Of the team's [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) we know no published result, so it is in none of these tables.) We asked all these surfaces the same questions, as they were on 26 December. (On 27 December the author of VOLUTA wrote that the lowest 5 cm of its windings, below plane 2,875 of the 19.2 µm level, go on on wrong sheets, and that the next version will mend it.)

| pairs of marks on one line: the number of windings between the two is right | TurnLinks | sheetwalk | VOLUTA | turncount | scrollturns | the team's July segments | the team's newest fit |
|---|---|---|---|---|---|---|---|
| only pairs of which both marks lie on a surface | 94.9 % | 94.8 % | **95.4 %** | 85.9 % | 89.6 % | 94.5 % | 94.7 % |
| ... of these only neighbouring marks | 96.2 % | 96.0 % | 96.6 % | **96.8 %** | 90.3 % | 95.5 % | 94.4 % |
| all pairs; a mark without a surface counts as wrong | **93.4 %** | 92.8 % | 91.7 % | 78.9 % | 79.9 % | 90.3 % | 89.4 % |
| all pairs whose inner mark lies on our windings -92 to -61 (10,809) | **99.6 %** | 98.9 % | 96.6 % | 88.3 % | 87.7 % | 98.6 % | 97.0 % |
| all pairs whose inner mark lies on our windings -60 to -46 (2,290) | 90.1 % | 90.6 % | **91.6 %** | 58.5 % | 73.0 % | 84.3 % | 87.6 % |
| all pairs whose inner mark lies on our windings -45 to -31 (1,974) | **83.5 %** | 81.4 % | 81.6 % | 64.5 % | 60.0 % | 75.8 % | 78.3 % |
| all pairs whose inner mark lies on our windings -30 to 14 (946) | **67.1 %** | 57.5 % | 60.6 % | 55.3 % | 54.8 % | 48.1 % | 37.2 % |

*The same 254 lines and 16,269 pairs as above. The zones are those of our windings, the same marks for all. Only 66 lines cross the last zone, so a few points there mean little.*

TurnLinks and sheetwalk say the same for 92.7 % of all pairs, and there they are right in 97.5 % of the cases. Where they differ, TurnLinks is right in 46 % of the cases, sheetwalk in 38 %, and in the rest neither. Taking for every pair what two of the three (TurnLinks, sheetwalk, VOLUTA) say would be right for 95.4 %. So the unrollings make different errors, and it is worth hearing all of them ([below](#several-unrollings-in-one-solve)).

| 22,563 verified patches | TurnLinks | sheetwalk | VOLUTA | turncount | scrollturns | the team's July segments | the team's newest fit |
|---|---|---|---|---|---|---|---|
| 702 large ones: area on one winding | 81.4 % | 85.9 % | 89.8 % | 65.3 % | 83.2 % | 79.7 % | **93.9 %** |
| 21,861 small ones: area on one winding | 95.7 % | 94.9 % | **96.7 %** | 84.7 % | 88.2 % | 92.9 % | 96.6 % |
| two that touch: one winding apart | 93.1 % | **93.3 %** | 92.1 % | 92.5 % | 83.0 % | 91.5 % | 88.8 % |

![Where eight results for Scroll 1 are right, three of them ours](figures/scroll1_where_right.jpg)<br>
*The verified patches on the whole of Scroll 1, all windings side by side from the core to the rim. Red: this place lies on another winding than most of its patch, so a sheet is torn or two are mixed up here. Grey: no surface.*

### Where two results count differently

Most pairs of marks are counted alike by all. So we looked only at the others: two marks of one line, at most two sheets apart, between which two results count differently. With whom do the people agree ([who_is_right.py](EVALUATION.md))?

| TurnLinks against | TurnLinks counts more: pairs of marks | people agree with TurnLinks | with the other | TurnLinks counts less: pairs of marks | with TurnLinks | with the other | all decided cases: TurnLinks is right |
|---|---|---|---|---|---|---|---|
| the newest fit | 143 on 67 lines | 71 | 62 | 107 on 51 lines | 78 | 18 | 65 % (57 to 74) |
| July 2026 | 136 on 58 lines | 61 | 67 | 89 on 41 lines | 55 | 31 | 54 % (46 to 62) |

*In a few pairs neither of the two is right. In brackets: the range that holds 90 % of the values when whole lines are drawn again at random. With the exact distances of the second program: 62 % (53 to 71) and 53 % (44 to 60).*

So against the newest fit TurnLinks is right more often, although the fit had these marks among its inputs. Against July it is about even. **But where TurnLinks counts a winding more than the newest fit, it is right only about half of the time.**

Of the 2,229 marked sheets 27 have no surface of TurnLinks within 63 µm, 111 have none of the newest fit, and 82 none of July. From one marked sheet to the next the number rises by one in 96.2, 94.5, 95.5 % of the steps. It rises by more, so that a sheet is counted twice, in 3.1, 3.7, 3.2 %, and it stays the same in 0.8, 1.8, 1.3 %.

### The tests that are used for spiral fits

[windsync](https://github.com/mevlanayalcin/vesuvius-windsync) has run the team's `fit_spiral.py` on a part of this scroll (planes 8500 to 17000 of the 9.6 µm level, 8 cm) without the annotations of people, and measured the fits with the marks that were held back. `src/eval/fits.py` puts the same questions to
surfaces of any origin: the same marks, the same pairs, the same 361 patches. The values of the fits are means of three runs of 4,000 steps, from the result files in its repository (22 December 2026).

| | fit from fibres and the team's neural rays | fit from fibres and windsync's field | TurnLinks: the field, asked like a fit | TurnLinks: surfaces | newest published fit, with annotations | July 2026 |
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

*A fit has a winding number with a fraction at every place, and so has the field behind our surfaces; these three columns are asked by the same rule, at every mark. The last three columns are surfaces: a mark has a number if one of them lies within 63 µm.
"The same number" and "right" mean less than half a winding away. The patches are measured strictly, as in the team's `satisfaction_metrics.py`: for surfaces and for our field the nearest winding must be the right one, for the fits the place must also lie within 0.45 spacings of it.
The newest published fit has these patches and marks among its inputs. windsync made these fits to compare two kinds of input, not to reach the best fit: 4,000 steps, where the team's default is 30,000.*

### Single marks, by the team's own rule

[OneSheet](https://github.com/praysimanjuntak/onesheet) and [windcon](https://github.com/praysimanjuntak/windcon) run the team's spiral fit in two parts of Scroll 1, each 9.6 mm high, and ask the marks of people one by one, as the fit itself does it for its inputs
(`get_unattached_pcl_satisfied_counts` in the team's `satisfaction_metrics.py`): the marks of a line belong together, the median says on which winding the line lies, and a mark is right if it is within 0.45 windings of that and at most 58 µm (6 voxels) from the surface.
`src/eval/fits.py --lines 9900:10900,13400:14400` asks any set of surfaces in this way. Marks without a surface near them count as wrong.

| marks on the right winding and at most 58 µm from it | best fit without annotation | best fit with patches that people have verified | **TurnLinks: the field, asked like a fit** | TurnLinks: surfaces | the team's newest fit | the team's July segments |
|---|---|---|---|---|---|---|
| planes 9,900 to 10,900: arcs along one winding (47 lines, 1,656 marks) | 79.0 % | 83.3 % | **93.1 %** | 94.1 % | 70.9 % | 88.4 % |
| planes 9,900 to 10,900: lines across the windings (34 lines, 214 marks) | 71.7 % | 72.3 % | **90.2 %** | 90.7 % | 84.1 % | 87.9 % |
| planes 9,900 to 10,900: fibres (292 lines, 13,658 marks) | 39.6 % | 41.2 % | **51.4 %** | 55.5 % | 60.1 % | 44.0 % |
| planes 13,400 to 14,400: arcs along one winding (8 lines, 273 marks) | 86.8 % | 93.4 % | **94.5 %** | 95.6 % | 81.3 % | 94.5 % |
| planes 13,400 to 14,400: lines across the windings (19 lines, 163 marks) | 48.6 % | 93.8 % | **97.5 %** | 99.4 % | 95.1 % | 96.9 % |
| planes 13,400 to 14,400: fibres (272 lines, 13,034 marks) | 49.1 % | 51.6 % | **59.6 %** | 64.7 % | 63.4 % | 53.0 % |

*Fits: for every kind of mark the best value of all variants that the two projects report (OneSheet, `results/fit-scores.json` and `fit-scores-w2.json`, 25 December 2026; windcon, README, round 7), 30,000 steps, one to three runs; OneSheet's best fits with verified patches 35,000 steps. The best without annotation use the team's surface tracks; the fit with its default inputs and no annotation keeps 29, 41 and 16 % in the first part.
The verified patches are 9,174 and 14,484; none of the asked marks was given to these fits. The newest fit of the team has the marks among its inputs. We ask all marks that lie in the two parts; OneSheet asks 1,229, 166 and 13,628 of them in the first and 273, 144 and 13,047 in the second (its count of the fibres differs a little from ours).*

The two sides do not measure quite the same. Our distance is taken at right angles to the winding. The team's code takes it to the place of the winding at the same spiral angle, which is never nearer. So here is the same table by the winding alone, without the 58 µm:

| marks on the right winding, at any distance | best fit without annotation | **TurnLinks: the field** | TurnLinks: surfaces | the team's newest fit | the team's July segments |
|---|---|---|---|---|---|
| planes 9,900 to 10,900: arcs along one winding (47 lines, 1,656 marks) | 94.3 % | **95.4 %** | 94.3 % | 73.2 % | 91.1 % |
| planes 9,900 to 10,900: lines across the windings (34 lines, 214 marks) | 86.1 % | **91.1 %** | 90.7 % | 86.4 % | 88.8 % |
| planes 9,900 to 10,900: fibres (292 lines, 13,658 marks) | 59.9 % | **54.6 %** | 56.6 % | 63.0 % | 45.6 % |
| planes 13,400 to 14,400: arcs along one winding (8 lines, 273 marks) | 90.5 % | **94.9 %** | 95.6 % | 83.2 % | 94.9 % |
| planes 13,400 to 14,400: lines across the windings (19 lines, 163 marks) | 65.3 % | **99.4 %** | 99.4 % | 96.9 % | 97.5 % |
| planes 13,400 to 14,400: fibres (272 lines, 13,034 marks) | 69.5 % | **65.0 %** | 66.0 % | 66.5 % | 55.3 % |

*Fits: windcon, `results/spiral_fit/results_ab.json` and `window2/`, "diag_scanfree".*

On arcs and lines TurnLinks keeps more marks than the fits without annotation. On fibres it keeps fewer by the winding alone: a fit is smooth and rarely leaves its winding, but it often runs beside the sheet.
Fibres are the hardest for every result: they run for centimetres along the sheet, and one slip puts all that follows on another winding.

### Where to trust it

Every place of a surface comes with an estimate of how likely it is that the winding has kept to its sheet there (`trust.tif`). It was fitted on lines of PHerc0332. The marks of Scroll 1:

| our surface there | steps from one marked sheet to the next | right | area of the verified patches | on the winding of the patch |
|---|---|---|---|---|
| **trust 90 % or more** | 1,094 | 99 % | 3,620 cm² | 95 % |
| 80 to 89 % | 692 | 96 % | 3,156 cm² | 90 % |
| 60 to 79 % | 112 | 79 % | 874 cm² | 80 % |
| below 60 % | 30 | 60 % | 176 cm² | 61 % |
| **on a detected sheet** with this number | 1,833 | 97 % | 7,359 cm² | 92 % |
| on a detected sheet with another number | 10 | 30 % | 89 cm² | 46 % |
| no detected sheet, only the field | 85 | 87 % | 378 cm² | 77 % |

Where our estimate is below 80 %, the published results do better: of the 158 steps there (counted by the second program) 83 % (newest fit) and 82 % (July) are right on their own surfaces, 75 % of ours. The marks lie mostly where the sheets are easy to follow: 93 % of the steps have an estimate of 80 % or more, but only 55 % of the area.

*Steps: from one marked sheet to the next on a line, counted for the weaker of the two marks. Verified patches: the part of their area that lies on the commonest number of the patch.*

![Where the windings can be trusted](figures/scroll1_trust.png)

*All of Scroll 1. Every row is a winding, every column a direction from the core, and the colour is the mean of the estimate over the height of the scroll. Circles: marked sheets from which the count to the next one is right; crosses: wrong.*

The numbers of the single pieces of sheet have a confidence too: how many numbers the links and neighbours of a piece would allow. 93 % of the steps between two marked sheets have a confidence of 950 or more, and 97 % of them are right. Of the others 67 % are.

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

The newest fit is far better on the large ones, but the fibres under them are among its inputs. Two sheets touch when their centres are only 86 to 144 µm apart. There is hardly room for a third one between them, so the number should rise by one. (Every result is asked at its own pairs of touching sheets. At the same pairs, on six slabs with a fifth of the height, it is 92.1, 87.1 and 91.5 %.)

### Older segments

The open data also hold 23 older segments of this scroll, laid into the 2.4 µm scan by the team: the 11 behind the Grand Prize text of 2023, and 12 from June 2026. They were traced sheet by sheet, 21 to 286 cm² each, all within 12 mm of the core. We did not use them; the published fits may have. A segment follows one sheet, so our number must stay the same along it, over several windings if it is long ([old_segments.py](EVALUATION.md)). 2,105 cm² of them lie in our planes:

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

*Second table: share of the whole area on the commonest number of the segment. The last two segments change from sheet to sheet by all three results, so they probably do so themselves. The segments 5753_0 to 5753_-7 follow eight neighbouring sheets: all three results number them one after the other, except for the innermost one, which all three put one step further in.*

We made this test once, when the surfaces were finished, and changed nothing after it. So near the core TurnLinks and the July version are about equally good, and the newest fit is behind both; what TurnLinks adds is further out, where no such segments exist.

### With the marks of people

All results above are without annotation. But TurnLinks can also take marks into the count ([how it does this](METHOD.md#3-winding-numbers-tl_labelcpp-tl_tensionh), [how to use it](USAGE.md#setting-it-right-with-marks)). We gave it what the newest fit had: the 384 collections of points, on lines across the sheets and along one sheet, and all 22,563 verified patches.
From the finished run this takes 32 minutes for the numbers of the whole roll, again a proven minimum, and then the surfaces.

| | TurnLinks without marks | **TurnLinks with the marks** | newest published fit, with the marks |
|---|---|---|---|
| 16,269 pairs of marks on one line: the number of windings between the two is right (a mark without a surface near it counts as wrong) | 93.4 % | 95.4 % | 89.4 % |
| ... only pairs of which both marks lie on a surface | 94.9 % | 97.2 % | 94.7 % |
| lines over 8 windings or more: every sheet right | 66 of 84 | 70 of 83 | 62 of 83 |
| 702 large verified patches: area on one winding | 81.4 % | 94.5 % | 93.9 % |
| 21,861 small ones: area on one winding | 95.7 % | 98.4 % | 96.6 % |
| two verified sheets that touch: one winding apart | 93.1 % | 93.7 % | 88.8 % |

These marks were given, so the table says how well each result keeps to them. It does not say how good the result is elsewhere. For this we gave TurnLinks only every second collection and every second patch, and asked at the others; then the same the other way round. Both tests together, by the numbers of the pieces of sheet:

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
*One of the heaviest marks: patch 21346 of the team's verified patches, planes 4704 to 4718 of the 19.2 µm level, given as 18 points on 1 cm of the sheet (yellow). 208,942 pieces of sheet have another number afterwards, and fibres and writing run on, also 2 cm away from the mark ([watch it](https://marttibot.github.io/turnlinks/live/), 13 MB). At the right a smaller hole has opened. The first time the search looked at 10.5 million pieces and took 8.4 s. When the mark is taken away and set again, the forces have found their ways, and it takes half a second. Is the change right? 452 other patches that people have verified lie where numbers changed, 133 cm² in all. Before the mark 88.3 % of their area had one number for each patch, after it 92.2 %.*

![Four more marks](figures/live_four_marks.jpg)<br>
*Four more marks of people, each alone, and the sheet through one of its points before and after. "Counted": a line across so many sheets. The two on the left and the one at the top right change little and close the sheet around them. We show marks that close their sheet well; most marks of people agree with the numbers and change nothing (table above). Planes 5,077, 5,446, 5,716 and 4,625.*

The answer is not an approximation. On a slab of 11 mm we gave all 14,828 groups of ties that the lines, the patches and the patches on top of each other make, one after the other, and compared the cost with that of one solve for all of them together: 513,717.3 in both cases. (That took 4 minutes instead of 23 seconds, so for thousands of marks `marks` is the better way.)

*To repeat it: `turnlinks.py marks OUT relative_windings.json abs_winding.json same_windings.json patches.npz --um 9.6 --part 0:2`, then `handmade.py score ... --part 1:2`.*

### Taking a sheet over from another unrolling

`turnlinks.py live` can lay a sheet flat as other unrollings have it ([how](USAGE.md#one-after-the-other-live)), and take a part of 20 x 10 mm over as a mark. Is the result right? On two slabs of Scroll 1 (planes 4,608 to 4,800 and 5,184 to 6,336) we went to the 650 places that the program itself finds most doubtful, and took the sheet over from sheetwalk, VOLUTA or turncount wherever theirs was more whole by 4 points or more: 439 times, each time by itself and then undone again. Then we asked the verified patches where numbers had changed:

| after the take, links along sheets are torn (the page says so: "white dots") | takes | patches agree better | worse | no change |
|---|---|---|---|---|
| fewer than before | 37 | 23 | 5 | 9 |
| up to 100 more | 59 | 17 | 5 | 37 |
| more than 100 more | 343 | 83 | 117 | 143 |

The lines across the sheets say the same: better 9 times and worse 2 times in the first two groups, 9 and 13 times in the third. In all three groups the sheet itself looked more whole afterwards, by about 10 points in the mean. So a whole sheet alone proves little: the holes can have gone somewhere else. Look at the white dots, too, and at the fibres. If the dots become fewer, the take is right in most cases; if there are many more, it is wrong more often than right.

**The program can look for such takes by itself, but not judge them.** `turnlinks.py live OUT --suggest 400` tries this at the 400 most doubtful places, and keeps what makes the sheet more whole and tears at most 100 more links elsewhere. The page then shows one suggestion after the other, before and after (key P). At the 650 places above there are 40 suggestions. The verified patches agree better after 14 of them, worse after 5, and do not change with 21. On PHerc0332 it is not so: there are only four suggestions, and after each of them fewer of the team's numbered points are right than before. So a suggestion is a place to look at, and no more.

![One sheet in four unrollings, and after a part of it was taken over](figures/live_take.jpg)<br>
*The place of this picture was chosen from these takes, because the sheet closes so well in the middle and the marks of people agree. (The percentages are for the 6 cm in the middle; at the left end the sheet has lost some of what it had.) Plane 5,484, 10 mm of height; about 312 white dots fewer. On the 292 patches where numbers changed (80 cm²) the area on one winding goes from 82.4 to 86.2 %.*

### Two annotators who had never seen the page

All marks in the tests above were set by people for other purposes. Can somebody who has never seen the page set good ones with it? We gave it to two AI agents (Claude), one after the other. They had [the walkthrough](WALKTHROUGH.md), without the sentences that say what is right, and a browser with 22 mm of Scroll 1 (planes 5,184 to 6,336; [the page](https://marttibot.github.io/turnlinks-data/scroll1_slab/) holds another part since 28 December): they saw pictures of the window and used keys and the mouse. The marks of people were out of their reach. They were asked to go through the eleven suggestions and the questions of the page, to decide by what they see, and then to set marks of their own. After the first report we mended what it had stumbled over, and the second one got the page as it was then.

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

Where a whole winding is lost, one sheet after the other looks fine, and everything outside is wrong by one. A mark at one place does not help: the solver keeps it at the least cost, with a small tear beside it. So a count can also be said to hold **all the way round the core** (key O, [how](USAGE.md#one-after-the-other-live)). Then the next eight windings on either side of it are asked, lightly: those outside to move along, those inside to stay. What lies further away hangs on them and follows. How far this goes up and down the scroll, and where between the two sheets the winding comes in, is left to the solver, and the answer is again the exact minimum.

**PHerc0332 is such a case.** By the team's numbered points we lose a winding near our winding 45 ([section 4](#4-pherc0332-against-the-teams-anchors)). Here these points play a person who counts the sheets from the core to the rim, first at one height and then at another, and sets a mark of two points wherever his count and the numbers part ([counts.py](../src/eval/counts.py)):

| | pieces of sheet that move | right number | right or one off | the same, only at points more than 4.8 mm above or below the two heights |
|---|---|---|---|---|
| the numbers as they are | | 51.5 % | 91.9 % | 53.3 and 92.7 % |
| at about 2.3 cm of height he counts 5 windings where the numbers say 4 | 237,597, between 0.6 and 5.1 cm of height, 17 s | 59.7 % | 96.0 % | 61.1 and 96.1 % |
| at 2.3 cm, near the core: 1 where they say 2 | 3,854 | 59.9 % | 96.0 % | 61.1 and 96.1 % |
| at about 4.6 cm: 6 where they say 5 | 105,679, 8 s | **61.6 %** | **96.3 %** | **62.0 and 96.3 %** |
| *the same three marks, each only for its place* | *79 in all* | *51.5 %* | *91.9 %* | *53.3 and 92.7 %* |

(Times of the program on one CPU core; the page in the browser takes about half as long again. To take such a mark back needs no search, only 0.05 s: so one can try an answer, look at a few sheets, and press Z.)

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

**So somebody had to count.** AI agents did it who did not know what any unrolling says, two for every place, each by itself. A place is two marked sheets in the scan, pictures of it at five heights, and the question how many sheets lie between them. Among them were places where all unrollings agree.

| | places | both see more sheets than our numbers say | one of the two does | neither |
|---|---|---|---|---|
| between our windings 75 and 78 | 16 | **15** | 1 | 0 |
| between 57 and 62 | 16 | **16** | 0 | 0 |
| between 91 and 94 | 16 | **13** | 1 | 2 |
| *where all unrollings agree* | *10* | *4* | *3* | *3* |

At 34 more places where all unrollings agree, one reader each: 25 times as many sheets as the numbers say, 8 times more, once fewer. So these readers sometimes see a sheet too many, where the two layers of one come apart. At the rings they see more nearly every time.

![Two sheets with one number, before and after](figures/scroll1_three_windings.jpg)<br>
*One place at each of the three rings: the scan (2.4 µm), our pieces of sheet, and their winding numbers. Above, before the answers: two sheets with air between them have the same number, 60 at the left, 78 in the middle, 93 at the right. Below, afterwards: every sheet has its own.*

So we gave the three answers ([as 27 marks of two points each](scroll1_three_counts.json)), and [the best version of Scroll 1](DATA.md) has them now: 139 windings instead of 135 (small rests at the rim count, too). 9.4 of the 13.3 million pieces of sheet have another number than before, counted from the core. In the page this is one key for each question, and an answer took about 40 s on one CPU core. The 254 lines and the patches, which were given, agree as well as before (at the pieces of sheet: 97.6 and 97.7 % of the pairs, 95.2 and 95.1 % of the large patches, 98.4 and 98.4 % of the small ones). A person who knows papyrus should look at these places again: the readers were programs.

### One sheet at once, or all closed windings

After a mark, one key in `live` saves the sheet as a surface for VC3D within seconds ([how](USAGE.md#one-sheet-as-a-surface-at-once-segment)). It is made of the pieces of this sheet alone, without the field through the whole scroll that the closed windings hang on. How much worse is it? We made such surfaces at random places, 12 cm wide and 24 mm high, and compared every vertex on a detected sheet with the closed windings of the same numbers:

| | Scroll 1 | PHerc0332 |
|---|---|---|
| sheets, at random places | 60 | 40 |
| their surface, on a detected sheet | 1,995 cm², 1,141 cm² | 1,135 cm², 890 cm² |
| time for one of them, in the median | 3.9 s | 0.6 s |
| the closed windings lie on a detected sheet there, too | 91 % of the vertices | 91 % |
| how far they are away there, in the median | 5 µm | 6 µm |
| within 20 µm, 40 µm, 100 µm | 91, 96, 99.2 % | 90, 97, 99.7 % |
| the nearest one is the winding with the same number | 97 % | 93 % |

(The other few percent: single pieces with a number that contradicts all around them. The closed windings overrule them, the single sheet follows them.) A sheet of papyrus is about 200 µm thick. So where the sheet was detected, the two differ by much less than a sheet is thick, and for a first look nobody has to wait for the closed windings. (How near both run to the sheet itself: [another question](#4-pherc0332-against-the-teams-anchors).) In holes and in crushed parts the closed windings are better, because they also listen to the sheets further away. ([segments.py](../src/eval/segments.py))

![Papyrus along three such sheets](figures/segment_ct.jpg)<br>
*The scan of Scroll 1 along three of these surfaces, each made in a few seconds: 12 cm x 24 mm, the mean of 40 µm of depth at 9.6 µm. In the first two the fibres run on from end to end. The third one lies in a crushed part. There the surface cuts through the layers of the papyrus at many places, which looks like contour lines.*

### Several unrollings in one solve

`turnlinks.py witness` takes other unrollings into the count: where two neighbouring pieces of sheet lie on one of them, it says how many windings are between them, with half the weight of a clear link in the scan ([how](METHOD.md#3-winding-numbers-tl_labelcpp-tl_tensionh)). We gave it sheetwalk, VOLUTA, turncount and scrollturns, all with the same weight, on the whole of Scroll 1. No mark of people was used, neither for the numbers nor for the choice of the weight (on a slab of 11 mm the weights 0.5, 1 and 2 gave nearly the same).

| | TurnLinks by itself | **with the four witnesses** | sheetwalk | VOLUTA | turncount | scrollturns |
|---|---|---|---|---|---|---|
| pairs of marks on one line, both on a piece of sheet with a number | 92.6 % | 93.7 % | **94.9 %** | 93.5 % | 85.0 % | 91.2 % |
| all pairs | 91.2 % | **92.3 %** | 91.1 % | 85.3 % | 75.4 % | 74.2 % |
| 702 large verified patches: area on one winding | 80.3 % | 86.8 % | 85.3 % | 87.3 % | 65.0 % | **88.0 %** |
| 21,861 small ones | 95.2 % | **96.8 %** | 94.9 % | 94.9 % | 84.6 % | 95.9 % |
| two that touch: one winding apart | 89.5 % | 90.2 % | 90.6 % | 87.7 % | **90.9 %** | 88.2 % |

*By the numbers of the pieces of sheet, since the surfaces of the others were made in other ways. For each unrolling the pieces have the number that they have there. (By our closed surfaces, asked like the surfaces in [the table of all unrollings](#all-unrollings-of-scroll-1), it is 93.6 % of all pairs and 87.8 % of the area of the large patches.)*

Every row gets better than TurnLinks by itself. Of all pairs, and of the small patches, more are right than in any of the five alone. Of 84 lines across eight sheets or more, 66 are right at every sheet (before 60; the best of the others is sheetwalk with 68). On the large patches VOLUTA and scrollturns are as good or better where they have a number, but they have none on 7 and 9 % of the area of the patches.

**Everything together.** The four witnesses and the marks of people can be heard in one solve. How good is the result where no mark was given? We gave every second collection and every second patch, and asked at the others; then the same the other way round. Both tests together, by the numbers of the pieces of sheet:

| only at marks that were not given | TurnLinks by itself | with the four witnesses | with the witnesses and the other half of the marks |
|---|---|---|---|
| pairs of marks on one line: the count between the two is right | 92.6 % | **93.7 %** | 91.8 % |
| large patches: area on one winding | 80.3 % | 86.8 % | **88.5 %** |
| small patches: area on one winding | 95.2 % | 96.8 % | **96.9 %** |

So the witnesses help everywhere. The marks help the patches that lie near them. The count between two far places gets worse with them, though: a mark is kept at the least cost, and that is often a small tear next to it.

With all marks given, 95.5 % of all pairs are right in the surfaces, and 94.5 % of the area of the large patches and 98.4 % of that of the small ones lies on one winding. This version of Scroll 1 is ready to download, as a [solved scroll](DATA.md#solved-scrolls) that you can correct further.

**A witness that has lost sheets does harm.** Of PHerc0332 we have heard two other unrollings of the whole roll as witnesses, sheetwalk's (67 windings) and scrollturns' (68). The [test of section 4](#4-pherc0332-against-the-teams-anchors) asks two things: does a number stay on its sheet, and is the count right on the way from the core to the rim?

| PHerc0332, numbers | on the lines | right or one off | windings lost or won at the rim |
|---|---|---|---|
| no witness | 82.6 % | 91.9 % | −1 |
| scrollturns | 84.3 % | 93.0 % | −1 |
| sheetwalk | 85.4 % | 70.7 % | −3 |
| both | 86.3 % | 70.9 % | −3 |

*Points on the 51 lines within half a winding of their line's median, and the 24,452 numbered points that are right or one off (one constant for all).*

Both help the numbers to stay on their sheets. But sheetwalk loses three windings on the way to the rim there, and the numbers follow it; scrollturns loses none, and with it alone everything gets a little better. Two witnesses do not outvote each other. So look at a witness before you listen to it: `witness` prints how many windings it has, and in `live` you can see where it goes. The surfaces in `PHerc0332` and the [solved scroll](DATA.md#solved-scrolls) are made without witnesses; `PHerc0332_best` has heard scrollturns.

## 3. Rays for the spiral fit, next to two neural winding models

The spiral fit asks for rays across the sheets, on which a count goes up from sheet to sheet. So far they come from neural networks. `turnlinks.py fit-inputs` writes the same format from a finished run. Every table asks all kinds of rays at the same pairs of marks that people have made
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

**PHerc0332, winding_surface_model.** This is the team's newer model. [TAUIL](https://github.com/TAUIL-Abd-Elilah/wsm-winding-constraints-0332) has published rays from it for the middle of PHerc0332 (14 December 2026; version 3 of the model came four days later), and beside them rays of `winding_model_9um` that windcon made along its own fit.
The marks are the team's winding anchors, see the next section. TurnLinks has an advantage here: its settings for this scroll were chosen with these same anchors. Before that, 37 % of its counts were right, against 31 % of the model's.

| windings apart | pairs | winding_surface_model | TurnLinks | pairs | winding_model_9um | TurnLinks |
|---|---|---|---|---|---|---|
| neighbours | 72 | 70.8 % (0.80) | 80.6 % (1.01) | 38 | 65.8 % (1.00) | 55.3 % (1.12) |
| 2 to 3 | 164 | 50.0 % (0.81) | 63.4 % (0.96) | 47 | 61.7 % (0.91) | 57.4 % (0.99) |
| 4 to 7 | 227 | 29.1 % (0.80) | 59.5 % (0.96) | 62 | 56.5 % (0.90) | 51.6 % (0.94) |
| 8 or more | 217 | 3.2 % (0.74) | 32.3 % (0.94) | 42 | 16.7 % (0.87) | 54.8 % (0.95) |
| **all** | 680 | 30.3 % (0.76) | 54.0 % (0.95) | 189 | 50.8 % (0.89) | 54.5 % (0.96) |

*Share of right counts; in brackets the number of windings counted for every winding that people count. All three kinds of rays lose windings.*

What `fit-inputs` writes for Scroll 1 besides the rays agrees with what the team uses: an outer shell that lies 0.1 mm inside of theirs (median; 90 % of it between 0.6 mm inside and 0.3 mm outside), and 139 windings, counted from the axis (their fit: 135). We have not run the fit with these files.

## 4. PHerc0332 against the team's anchors

PHerc0332 is the scroll on which the team measures its spiral fit. We took the scan at 19.2 µm and numbered the whole height, 74 mm: 1.43 million pieces, a few minutes and 0.5 GB for the numbers. The sheets are counted by their mass.

**Is the count right from the core to the rim?** The benchmark data hold 24,452 points on fibres that people have traced by hand, with the number of their winding over the whole scroll. One constant is free for all of them. 93.9 % of the points lie on one of our surfaces, and the table counts only these (a few hundred of them lie further in or out; of all points 87 % are within one winding and 52 % right):

| windings | 8 to 15 | 16 to 23 | 24 to 31 | 32 to 39 | 40 to 47 | 48 to 55 | 56 to 63 | all |
|---|---|---|---|---|---|---|---|---|
| anchors | 1,704 | 4,317 | 2,577 | 2,876 | 3,784 | 4,066 | 3,218 | 22,969 |
| windings lost (-) or too many (+), median | 0 | 0 | 0 | 0 | 0 | -1 | -1 | 0 |
| the number is right | 48 % | 79 % | 83 % | 78 % | 57 % | 28 % | 20 % | 55.1 % |
| right or one off | 98 % | 99 % | 99 % | 99 % | 95 % | 93 % | 68 % | **92.9 %** |

From winding 12 to 43 no winding is lost or added, at any height or side (at 8 to 11, near the core, one is lost at nearly all heights). Then the count falls behind by one or two windings up to the rim. windcon says of its fit without annotation that it is about three windings short in the outer part. An earlier version of ours lost seven; the anchors
showed it, and we changed the settings with their help.

**Does a number stay on its sheet?** 51 lines follow one sheet each for about three windings (windings 49 to 53). The scorer is the team's: share of all points that lie within a quarter and within half a winding of their line's median.

| | within 1/4 winding | within 1/2 winding |
|---|---|---|
| TurnLinks, numbers | 57.6 % | 82.6 % |
| TurnLinks, surfaces | 56.7 % | 82.6 % |
| spiral fit fed with rays of winding_model_9um only (windsync, two runs) | 5.8 % | 11.1 % |
| spiral fit fed with windsync's field only (two runs) | 22.5 % | 43.3 % |
| [windcon](https://github.com/praysimanjuntak/windcon), spiral fit without annotation of this scroll (November 2026) | 57.0 % | 85.1 % |
| FR20, the team's best fit, with 303 hand-traced fibres, 181,000 automatic ones, 50,789 patches and the anchors | 60.0 % | 88.0 % |
| [scrollturns](https://github.com/NikhilGogu/scrollturns), without annotation, by its own account (December 2026) | **83.1 %** | |

**How near to the sheet do the surfaces run?** The author of scrollturns has [asked several unrollings of this scroll](https://github.com/NikhilGogu/scrollturns#other-unrollings-of-pherc-332) on 28 December, along the same 51 lines: how many of their points lie within 38 µm of the surface of the right winding? In scrollturns 88.9 %, in VOLUTA 85.2, in nwc-spiral 81.2, in max-unroll 79.8, in TurnLinks without any mark 72.1, in FR20 70.3 and in sheetwalk 68.5 %. The first four start from a network that the team published on 18 December. It tells pressed sheets apart better than the older surface prediction from which sheetwalk and we start. We have repeated this test with a program of our own, which measures a little otherwise: `PHerc0332_best`, which has heard scrollturns and has the fibres in it, but none of these lines, holds 77 instead of 74 % of the points within 38 µm, and 96 instead of 94 % within 77 µm (scrollturns 86 and 94, VOLUTA 85 and 97 %). So where the exact place of the sheet matters, as for reading ink, a surface of ours should be moved onto it first.

## 5. PHerc0139 beside other unrollings

PHerc0139 (2.4 µm scan of January 2026, 17.7 cm high) was numbered with the settings of Scroll 1. New are only the scan, the published umbilicus, and the two constants of the count by mass. `src/tl_weigh.py` measures them in the scan itself (air 39, one sheet 276). With this mass a slab of 5.5 mm had too many windings, by the wraps below and by the fibres. So a sheet was set to 309, 12 % more ([how it was chosen](CHOICES.md#the-mass-of-a-sheet)).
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

*Papyrus is every voxel above the Otsu level of the plane. A closed winding goes on where no sheet was detected, so less of it lies on papyrus. "Detected" counts only the parts of our windings that rest on a detected sheet. A place chosen at random inside the roll lies on papyrus or one voxel beside it in 77 % of the cases (one plane), and the first row mostly tells how close the windings lie together.*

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

This measure favours TurnLinks, because TurnLinks is made from the same prediction. The marks of people point the same way, but less strongly: 27, 111 and 82 of 2,229 marked sheets have no surface ([above](#where-two-results-count-differently)). Of what the newest fit leaves out 93 % lie on our surfaces, of what July leaves out 91 %. Both together miss 163 cm².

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

The first row asks for everything at once: that a winding lies on the right side of its sheet, that no sheet is left out, and that none is counted twice. The windings of a spiral fit are smooth by design and often run beside the sheet, so they are at a disadvantage here. The other two rows do not ask where in the sheet a winding lies. So the second row is the fairest one: 0.042, 0.026 and 0.033. Between neighbouring marks of people, which lie where sheets are easy to tell apart, it is 0.078. Where a sheet is left out, the direction swings twice instead of once (third row). Pairs of marks of people show how much: between marks one sheet apart the second swing is 0.19 of the first (435 pairs), between marks two sheets apart 1.87 (400 pairs).

No part of TurnLinks uses this property of the papyrus. But the surface prediction may have learned it, and all three results follow the same prediction.

**How many sheets does a winding hold?** The table above asks every unrolling at places of its own. A second test gives all three the same columns of the scan, 1.2 mm deep, at random places of the newest fit's own windings: 617 places on its windings 97 to 135, the outer part of the roll, and 782 on its windings 10 to 96. It asks how often the direction of the fibres swings from one winding to the next ([rhythm.py](EVALUATION.md)): once if every winding holds one sheet, more often if sheets are left out.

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

*Counting by eye.* We let two AI models (Claude, the same kind that helped to write this program) count the sheets at 100 other places, each for itself, in pictures of the scan without any lines, and did not tell them what others count there. 25 of the places lie between sheets that people have numbered in the outer half of the roll. Of these they had 21 and 23 right, and all 6 mistakes were one sheet too many. The other 75 lie at the rim, from one winding of the newest fit to the next:

| from one winding of the fit to the next TurnLinks counts | places | the two counters see no winding | one | two | three or more |
|---|---|---|---|---|---|
| no winding | 8 | 5 and 7 | 3 and 1 | 0 and 0 | 0 and 0 |
| one winding, like the fit | 25 | 1 and 0 | 19 and 24 | 5 and 1 | 0 and 0 |
| two windings | 35 | 0 and 0 | 18 and 22 | 14 and 13 | 3 and 0 |
| three windings | 7 | 0 and 0 | 2 and 3 | 4 and 3 | 1 and 1 |

(Every cell: places of the first and of the second counter.) Where TurnLinks counts one winding more, the counters see the additional sheet at 39 % of the places and none at 57 %. Where the fit has a winding and TurnLinks has none, there mostly is none.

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
*One plane each of eight scrolls, numbered without annotation. Every line is a piece of detected sheet, half a millimetre long, and its colour is its winding, from the core (violet) to the rim (red). A sheet that is followed correctly keeps its colour all the way round. PHerc0813 and PHerc0826 have pressed parts: the wide patches of one colour there are wrong. PHerc0257, 0813, 0826 and 1218 are counted with a public spacing field, the output of a neural network; the others are not.*

| Scroll | height | closed windings | length of the sheet | surface | on a detected sheet | reference patches (ATLAS): area on one winding |
|---|---|---|---|---|---|---|
| Scroll 1 (PHercParis4), planes 1536 to 9120 | 145 mm | 138 | 12.1 m | 19,146 cm² | 70 % | - |
| PHerc0139 | 177 mm | 130 | 7.0 m | 13,628 cm² | 75 % | - |
| PHerc0332 | 74 mm | 75 | 2.5 m | 1,783 cm² | 81 % | 99.3 % (97 patches) |
| PHerc1447 | 146 mm | 108 | 6.2 m | 10,319 cm² | 79 % | 98.1 % (4,557 patches) |

All windings are closed. "On a detected sheet" is the part of their area where the surface prediction shows a sheet at this place; elsewhere the surface follows its neighbours. The files mark both (`support.tif`).
The number of windings counts every surface, also small rests at the rim: 6 of Scroll 1, 8 of PHerc0139 and 13 of PHerc0332 are smaller than 5 cm².


**Does a patch of sheet get one number?** The ATLAS patches (Samir Lerognon) are small pieces of single sheets, traced by another method from the same surface prediction. If the winding numbers are right, a patch lies on one winding. The published results of other methods, by the same test:

| Scroll | Result | patches | area on one winding | patches with >= 98 % on one winding |
|---|---|---|---|---|
| PHerc1447 | **TurnLinks, planes 768 to 9,216** | 4,557 | 98.1 % | 79.8 % |
| | HercUnwrap (November), 4.3 windings near the core, 772 cm² | 218 | 96.2 % | 62.8 % |
| PHerc1218 | **TurnLinks, whole scroll** | 1,183 | 91.7 % | 43.0 % |
| | the team's spiral fit, run by Jake-vc ([First Light](https://huggingface.co/datasets/Jake-vc/first-light-pherc1218)) with tracks and normals; 25 windows, their 1,162 best windings | 1,471 | 76.2 % | 18.6 % |
| PHerc0332 | **TurnLinks, whole scroll** | 97 | 99.3 % | 88.7 % |
| | FR20 | 97 | 98.0 % | 70.1 % |
| PHerc0813 | **TurnLinks, planes 827 to 8,496** | 665 | 90.6 % | 40.9 % |
| PHerc0826 | **TurnLinks, whole scroll** | 656 | 91.9 % | 51.1 % |
| PHerc0257 | **TurnLinks, whole scroll** | 310 | 86.8 % | 29.4 % |

Two linked patches of one surface, some millimetres apart, should carry the same number too: 98.4 % on PHerc1447 (6,722 pairs; HercUnwrap 79.7 % of 143), 78.3 % on PHerc1218, where the spiral fits are better (79 to 100 %, depending on the window).
Two patches on top of each other must not: 9 of 22,783 pairs share a number on PHerc1447, 43 of 1,193 on PHerc0813.

Where it fails: PHerc1447 is crushed beyond plane 10,000. In an earlier run two published segments there had only 4.5 and 5.1 % of their area on the right number, so the present run ends at plane 9,216. PHerc0813 has a pressed part at one side where one number covers many sheets, and so has PHerc0826.

### Four whole scrolls

[![Cuts through four scrolls with every winding, and the same papyrus as one sheet each](figures/scrolls.jpg)](https://marttibot.github.io/turnlinks-data/)<br>
*The four scrolls beside Scroll 1 in which the team's annotators trace fibres. Left: a cut through the roll, every winding in its colour, thin where no sheet was detected. Right: the same papyrus as one sheet, from the outermost scraps at the upper left to the core, all at one scale. Dark spots in the sheet: no sheet was detected there. Each of them [as a sheet to scroll along, and as a roll that opens](https://marttibot.github.io/turnlinks-data/).*

| | windings | surface | on a detected sheet | other unrolling heard | fibres traced there | sheet switches along them, TurnLinks by itself | in the corrected result | which was given of these fibres |
|---|---|---|---|---|---|---|---|---|
| PHerc0332 | 74 | 1,827 cm² | 79 % | scrollturns | 306, 15 m | 113 | **0** | all, and the winding numbers that the team has given to 194 of them |
| PHerc0139 | 124 | 13,409 cm² | 81 % | VOLUTA | 908, 53 m | 789 | **4** | all |
| PHerc1451 | 92 | 4,713 cm² | 79 % | VOLUTA | 759, 31 m | 428 | **1** | all |
| PHercMANB | 85 | 6,058 cm² | 71 % | none | 421, 18 m | 144 | **1** | all |

These are the files `PHerc..._best`. Every scroll was numbered without annotation first, and then solved with the fibres and the links between them. In three of them another published unrolling had a say, too. The files are described [here](DATA.md). The changes that are left say how well the numbers follow the fibres that they were given, not how right they are elsewhere: [fibres do not help beside themselves](#do-fibres-help-beside-themselves). Every surface counts as a winding here, also small rests at the rim and in the core: in PHercMANB 60 windings of the sheet and 25 of such rests.

What has broken out of a roll is missing once in every winding. So the same gap comes again in the sheet, one circumference further in and a little smaller each time. That is what one should see, but it is no sharp test: where the number slips to the next sheet, the outline of a gap changes only a little. For the numbers themselves see the table, and the tests with marks that were [not given](#with-the-marks-of-people).

### PHerc. MANB as one sheet

[![PHerc. MANB: a cut with all windings, and the whole sheet](figures/manb.jpg)](https://marttibot.github.io/turnlinks-data/manb/)<br>
*On the [data page](https://scrollprize.org/data_browser/PHercMANB) of the Vesuvius Challenge this scroll stands at "Scanned", with 0 segments; [sheetwalk](https://github.com/musicowololo-source/sheetwalk) has published windings of it since. These are the windings -12 to 47 of `PHercMANB_best`, 6,000 cm², 29 % of it on no detected sheet (pale on [the page](https://marttibot.github.io/turnlinks-data/manb/)). The other 25 windings in the files hold only scraps at the rim and in the core, 58 cm² in all. The roll was numbered without annotation (144 sheet switches along the fibres of the annotators) and then solved with these fibres and the links between them (1 sheet switches left; they were given, so this is no test). The surfaces took 31 minutes, laying them flat and reading the scan along them 45 minutes more, on two CPU cores.*

![Four windings of PHerc. MANB laid flat, 39 cm of papyrus](figures/manb_close.jpg)<br>
*Windings 24 to 27 from nearer by: 39 x 16 cm, with every fibre of the papyrus. Dark: the surface has left the sheet there. No ink is shown.*

## 9. Which way does it turn?

Following the sheet outward, one goes round the core either clockwise or counter-clockwise (x to the right, y down). A surface with the wrong sense has to leave its sheet twice in every revolution, and nothing in a local view shows it.

**PHerc1447 turns counter-clockwise, we think.** The evidence, the strongest first:

1. At z 14460 (level 0) the core is open, and the innermost sheet can be followed by eye from its free inner end over one and a half windings. After one winding it passes under its own beginning, one sheet further out.

   ![The innermost sheet of PHerc1447](figures/pherc1447_direction_z14460.png)

   [The place that decides, at six heights](figures/pherc1447_direction_detail.png): the sheet runs on under the free end without a break.
2. A second look by an AI model that did not know our answer found the same at four places along the scroll.
3. The open-data catalogue says the same: right-handed, z runs from top to bottom.
4. Our cost is lower with this sense in 5 of 6 blocks along the scroll, and by 0.35 % in their sum. Alone this would be weak; the program calls it "not decided", because one block disagrees.

The three published segments w058, w060 and w062 of this scroll (September 2026) and the HercUnwrap surface (November) go round the other way: the end of each winding lies one sheet outside its beginning, going clockwise. So one of us has it the wrong way round, and it may be us. If it is not us, it would explain why 18 to 29 % of the area of w058, w060 and w062 lies on detected sheets,
and 95 to 100 % of the four other published segments of the same scan that can be compared; eleven of May 2025 lie on no detected sheet and are left out ([EVALUATION.md](EVALUATION.md)). The segments show letters, and where they lie on detected sheets our numbers differ by 2 and 2 between them, as their names say. We would be glad if somebody looked at the place in the core with fresh eyes.

The same question for all 13 Grand Prize scrolls, answered by eye and with pictures: [DIRECTIONS.md](DIRECTIONS.md).

`turnlinks.py sense OUT --curve` makes test 4 for any scroll. It numbers six blocks along the scroll with every sense from -3 to +3 (on Scroll 1 they lie between planes 6,240 and 8,184). Where whole windings hang together well, the right sense is far cheaper, and the curve also says how firmly whole windings close:

| Scroll | sense | blocks for it | cheaper than the other sense by | lowest cost of the sum at |
|---|---|---|---|---|
| PHerc0332 | counter-clockwise | 6 of 6 | 8.25 % | -1 |
| PHercParis4 | clockwise | 6 of 6 | 3.75 % | +1 |
| PHerc1447 | counter-clockwise | 5 of 6 | 0.35 % | -1 |
| PHerc0826 | counter-clockwise | 2 of 6 | -0.03 % | not decided |
| PHerc0813 | clockwise | 4 of 6 | 0.20 % | not decided |
| PHerc1218 | clockwise | 4 of 7 | 0.02 % | not decided |

When the program cannot decide, the sense has to come from somebody's eye or from the catalogue.

## 10. What goes wrong

- **Sheet switches.** By itself TurnLinks switches to the next sheet every 4 to 8 cm along a fibre, more often than the best other unrollings of the same scrolls ([the table](#fibres-that-people-trace)). This is what marks put right, each on its own sheet.
- **Crushed sheets.** The share of the steps from one marked sheet to the next that are right on the numbers of Scroll 1, from the core outward:

  | our windings | -90 to -76 | -75 to -61 | -60 to -46 | -45 to -31 | -30 to -16 | -15 to -1 | 0 to 14 | 30 to 44 |
  |---|---|---|---|---|---|---|---|---|
  | right | 99 % | 99 % | 93 % | 95 % | 79 % | 84 % | 88 % | 95 % |

  Most often a sheet is counted twice (3.1 % of the steps on the surfaces); more rarely one is lost (0.8 %). Our windings -30 to 14 are the crushed part: 46 % of the area. Between two marks of people there the number of windings is right for 67 % of the pairs, in the other unrollings for 37 to 61 %.
- **Places without a detected sheet.** The windings are closed, so they go on where the sheet is torn and where the surface prediction shows nothing: 30 % of the area of Scroll 1, half of that in the crushed third at planes 1,536 to 3,780. In small holes the surface is right, in large ones it is a guess ([SURFACES.md](SURFACES.md#how-good-it-is)).
- **Sheets that fold back.** The closed windings come from a field that has to rise outward everywhere. Where a sheet turns back on itself they cannot follow it, although the numbers of its pieces do. This happens at one end of the flat roll of PHerc. MANB: 0.8 % of the pieces lie two windings or more beside the closed ones, nearly all of them there, and they lose the longest fibre.
- **Errors over long distances.** The large verified patches run along one sheet for many centimetres. 81.4 % of their area lies on one of our windings, the rest one sheet beside it. The newest fit, which was made with these patches, reaches 93.9 %.
- **The mass of a sheet is not the same everywhere.** Between two marks of people on Scroll 1 lies on average 1.08 times the papyrus that two touching sheets hold from centre to centre, 1.01 to 1.18 times inside, and in the outermost few windings, where the sheets are thick and loose, 1.8 times as much. So a count by
  mass is no proof over many windings, and `src/eval/papyrus_per_turn.py`, which measures the papyrus between the windings of any unrolling, can point to a place but cannot decide.
- **Some scrolls hang together badly**: PHerc0257, PHerc1218, the right side of PHerc0826 (section 8).
