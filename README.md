# TurnLinks

[![Checks](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml) [![Inside the real VC3D](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml)

**Save a fibre in VC3D and see its corrected sheet seconds later. All winding numbers are solved again, exactly, on one CPU core.**

Automatic unrollers still slip onto the neighbouring layer of papyrus (a **sheet switch**) every 10 to 80 cm, and feeding traced fibres back in has meant an offline run: a spiral fit of PHerc. 332, for example, takes [about three hours on an RTX 5090](fit/README.md). TurnLinks runs after any unroller. It gives every detected piece of papyrus its **winding** (the number of its wrap) and keeps the solution open, so every fibre you trace adds a constraint. In VC3D it is two Python files that use the agent bridge. VC3D itself is untouched, and your fibres are only read.

![VC3D: the line of a winding hops to the next sheet, a fibre is traced across the jump, and two seconds later the line stays on its sheet and the flat papyrus is intact](docs/figures/inside_vc3d.webp)

*PHerc. 332 in the real VC3D. Winding 56, numbered from the scan alone, hops to the next sheet (white rings), and the flat papyrus is full of swirls. Three clicks trace a fibre across the jump, the whole scroll is solved again, and two seconds later the line stays on its layer and the papyrus is flat. Traced and filmed by an AI agent in one take, at a place that we chose; in real time except where marked ×4 (“Before” is shown twice).*

| In short | |
|---|---|
| **While you trace** | We replayed the 3,304 fibres that the team's annotators have traced in five scrolls, one by one. Sheet switches along them fell from 822 to 4. Half of the fibres took under 0.4 seconds; of those that changed a number, nine in ten took under 8 ([more](#for-people-who-trace-in-vc3d)) |
| **On fibres it was not given** | In five-fold cross-validation on the 172 numbered fibres of PHerc. 332, the fibres that lie mostly on a wrong winding fall from 19 to 2 when TurnLinks corrects `scrollturns`, from 21 to 4 with `AxWraps`, and from 109 to 19 with `max-unroll` ([the test](#how-good-is-it)). With the first two, [nine fibres with one counted number each](docs/RESULTS.md#how-many-fibres-does-it-take) do nearly as well as the 137 that were given |
| **In the team's own spiral fit** | With the rays, patches and winding numbers of `scrollturns`, the team's fit of PHerc. 332 does not pass its own `promote.py` against the present recipe. With the same numbers corrected by TurnLinks it does. Most of the gain comes from `scrollturns`; our part is one fibre near the core ([the fits](#in-the-teams-own-spiral-fit)) |
| **What the team asks for** | [Winding constraints](https://scrollprize.org/open_problems/winding_annotations) that are accurate or know how sure they are, fast enough for entire scrolls, easy to verify, and fit for the spiral fit ([point by point](#the-winding-constraints-that-the-team-asks-for)) |
| **Used by others** | Ten other projects have used or measured TurnLinks this month, without our involvement ([who, and with what result](#used-and-checked-by-others)) |
| **For VC3D and villa** | A fix for points that VC3D loses when something else is saved into the same store, the reason why its present Mac package does not start on macOS 15.8 and 26.7, and an exact winding solver in plain C++ that can replace LEMON ([details](#for-people-who-work-on-vc3d-villa-or-programs-of-their-own)) |
| **Ready to use** | PHerc. 139, 332, 814, 1451, MANB, Scroll 1 and all 13 scrolls of the 2027 Grand Prize are ready to trace in, from end to end or nearly so, and their closed windings [to download](docs/DATA.md) |
| **Without a computer of your own** | One button each, on GitHub's free machines: [unroll a whole scroll](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own) (PHerc. 332 with the team's 306 fibres in 27 minutes), [get your own unrolling of it back, corrected](docs/USAGE.md#your-own-unrolling-of-pherc-332-corrected-and-scored), or [measure our main numbers again](docs/CLAIMS.md) |
| **Limits** | On its own it is not the best unroller, and no person has traced with it yet, only AI agents ([all limits](#limits)) |

## Do it yourself

[Version 1.0](https://github.com/marttibot/turnlinks/releases/tag/v1.0) for VC3D is two Python files, with nothing else to install or compile (on a Mac or Linux use `curl` and `python3`; [all the steps](docs/INSIDE_VC3D.md#start)):

```
curl.exe -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_vc3d.py -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_store.py
python tl_vc3d.py --page
```

It tells you how to start VC3D, and opens a page in your browser that runs the solver (leave it open): for all of PHerc. 332, and in the other scrolls for the 6 to 27 mm around your click or fibre. When the terminal says that VC3D answers:

- **Press Ctrl and click on a sheet** in a slice, and VC3D shows this sheet, laid flat and as a line in the slices.
- **Or trace as always** ([how to start a fibre](docs/INSIDE_VC3D.md#while-you-trace), and [where one helps most](#for-people-who-trace-in-vc3d)). Each time you save a fibre or link two, VC3D shows you their sheet under the new numbers.

While it runs, VC3D lists our sheet in the place of your surfaces; Ctrl + C in the terminal brings yours back. All of this works in any volume of a scroll, the new scans and reconstructions of December included ([one exception](docs/INSIDE_VC3D.md#which-volume)). PHerc. 139, 332, 814 and all 13 prize scrolls are ready from end to end; PHerc. MANB lacks 5 mm, PHerc. 1451 1.7 cm, and Scroll 1 its lowest 2.4 cm. (After every change, GitHub's machines do exactly this in the team's latest VC3D, on [Linux](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml), on [Windows](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-windows.yml) and on [a Mac](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-mac.yml), there without the window icon that makes it crash.)

**Without VC3D:** open [the whole of PHerc. 332 in your browser](https://marttibot.github.io/turnlinks-data/pherc0332/) (45 MB: press **Take in an example fibre**, click on sheets, or drop in a fibre that VC3D has exported), or [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) (66 MB: press **7**, then **T**, and four seconds later a torn sheet closes and its lines of writing run on). [Help, with pictures](docs/WALKTHROUGH.md).

**A whole scroll, without a computer of your own:** fork this repository, and [one button](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own) unrolls a whole scroll on GitHub's free machines, with or without traced fibres. [Another](docs/USAGE.md#your-own-unrolling-of-pherc-332-corrected-and-scored) takes your own unrolling of PHerc. 332, from any program, corrects it with the team's 244 training fibres (without moving a vertex, if you like), and scores it by the team's benchmark before and after.

![6 cm of a sheet of Scroll 1 in this page. At first it is full of holes, with scraps of writing. After the two keys it is nearly whole, and two lines of writing run on](docs/figures/writing_runs_on.jpg)

*6 cm of a sheet of Scroll 1 in that page, at a place that we chose (the percentages are for 3 cm to either side of it). The two keys take over a part of the team's segments of July. The patches there that people have verified then fit better, too: 92.8 instead of 90.8 % of their area lies on one winding. Ink: the team's public 3D prediction. A technical test, without any reading of the text.*

## Used and checked by others

All of this was unsolicited. We found it in their repositories between 30 December and 1 January ([full numbers](docs/OTHERS.md#who-has-used-or-checked-turnlinks)).

| who | what they did | what came out |
|---|---|---|
| **[PatchTies](https://github.com/mikulrai/PatchTies/blob/main/results/README.md)** (mikulrai) | put our winding numbers into a full run of the team's spiral fit, on 4.8 mm of Scroll 1 | Of 1,244 hand-marked pairs, 82.5 instead of 75.3 % are right (+7.2 points, 95 % interval 3.7 to 11.2, one seed), as many as with the team's neural winding model v3 |
| **[AxWraps](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#turnlinks-on-the-same-scrolls)** (axquiles), another unroller | measured our closed windings of twelve scrolls on 1,376 traced patches | 91.2 % of the points lie on the right wrap, against 89.5 % with AxWraps from the same published prediction and 81.5 % with `sheetwalk`. When AxWraps marks the sheets in the scan itself, it is ahead of us, and finds sheets that the prediction, and so TurnLinks, misses ([limits](#limits)) |
| **[pelurus](https://github.com/neimasilk/pelurus)** (neimasilk), an unroller of 31 December | scored our closed windings on traced patches in seven windows of prize scrolls | In the four windows of its test it is ahead of us (90 against 86 % of the area of a patch on one winding). Over all seven we are ahead of its first readings (86 against 83 %) and behind its last ones (89 %) |
| **[RectoBridge](https://github.com/sqa2022/rectobridge/blob/main/FIBRES.md#choosing-a-side-from-winding-geometry)** (sqa2022) | joins the separate windings of TurnLinks or `sheetwalk` to [one surface that can be edited in VC3D](https://github.com/sqa2022/rectobridge/blob/main/STRIPS.md), and asked which of two unrollings of PHerc. 139 stays on the sheet | In PHerc. 332 it joins 69 of 74 pairs of neighbours among our windings, and 57 of 66 among `sheetwalk`'s. At two lists of places that the team's fibres decide, our automatic windings are right at 81 of 100 and 47 of 57, its own reading of the scan at 81 and 40, both together at 84 and 48 |
| **[windmend](https://github.com/m2-ic/windmend/blob/main/RESULTS.md)** (Moshe Marciano) | checked two of its repairs of `max-unroll` against our windings | In PHerc. 813 they lean to the repair, in PHerc. 1545 they do not back it |
| **[VOLUTA](https://github.com/AndreasHad04/voluta-pherc0332/blob/main/NOTES.md)** (AndreasHad), **[turnfield](https://github.com/CarlQLange/vesuvius-turnfield/blob/main/docs/results.md#pherc-1447)** (CarlQLange), **[Unroll a scroll for free](https://github.com/tomfrengi1/unroll-a-scroll-for-free)** (tomfrengi1) | looked into an error that we had found | Each confirmed or corrected it: a wrong count in PHerc. 332 from winding 44 outwards, and published windings of PHerc. 1447 [that turn the wrong way round the core](docs/DIRECTIONS.md#published-surfaces-that-go-the-other-way) |
| **[spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair/blob/main/docs/test.md#without-the-ends-that-nobody-set)** (TAUIL-Abd-Elilah) | measured its repair of finished spiral fits again, without the ends of traced fibres that VC3D draws by itself, which we had found | Without these ends, 19 to 28 % of the length, the repair gains more: 7.5 instead of 5.3 points in PHerc. 1451, 10.0 instead of 8.0 in PHerc. 139. Its scorer can leave them out now |
| **[scrollturns](https://github.com/NikhilGogu/scrollturns#other-unrollings-of-pherc-332)** (Nikhil Gogu) | measured our automatic surfaces of PHerc. 332 beside seven other unrollings | It is ahead of us: 88.9 against 72.1 % of the points on the team's 51 lines lie within 38 µm of the right winding. So on this scroll, start from `scrollturns` or `AxWraps`, and let TurnLinks correct it with fibres |

## How good is it?

![The same papyrus in two published unrollings and after TurnLinks: a cut across the scan, and the sheet laid flat](docs/figures/hero.jpg)

*PHerc. 332, at a place that we chose because both programs slip there; the next picture shows every fibre that was held back. Top: a cut across the scan, one winding of each unrolling in orange, the dots a fibre that a person has traced. Below: 5 cm of this winding laid flat, red where the unrolling has the fibre on another winding. After TurnLinks (given other fibres, not this one) the sheet is continuous; the small islands on the right are places without a detected sheet.*

**On fibres it was not given.** We held back a fifth of the team's 172 numbered training fibres of PHerc. 332, corrected six published unrollings with the rest (one of them in two versions), and did this five times, each time from scratch:

![Every held-back fibre on the unrolled scroll, before and after TurnLinks](docs/figures/held_back.png)

| | held-back points on a wrong winding | corrected: closed windings | corrected: its own surfaces, renumbered | fibres that lie mostly on a wrong winding |
|---|---:|---:|---:|---:|
| [`scrollturns`](https://github.com/NikhilGogu/scrollturns) | 18.8 % | 12.3 % | **11.9 %** | 19 → **2** of 172 |
| [`AxWraps` 1.2.0](https://github.com/axquiles/AxWraps), out since 31 December | 20.1 % | 14.4 % | **13.0 %** | 21 → **4** |
| [`pelurus`](https://github.com/neimasilk/pelurus), out since 31 December | 21.1 % | 17.6 % | **16.9 %** | 21 → **8** and **9** |
| [`max-unroll`](https://github.com/SuperOptimizer/max-public) of 24 December | 64.9 % | 21.6 % | **20.9 %** | 109 → **19** |
| `max-unroll` of 29 December | 78.4 % | 34.5 % | **34.2 %** | 131 → **40** and **39** |
| [`VOLUTA` 1.1](https://github.com/AndreasHad04/voluta-pherc0332) | 60.7 % | 30.0 % | **29.0 %** | 95 → **35** and **33** |
| [`sheetwalk`](https://github.com/musicowololo-source/sheetwalk) 1.1.0 | 70.5 % | **43.2 %** | 43.5 % | 111 → **64** and **63** |
| *the team's fit FR20, which was given all 172* | *10.8 %* | | | *8* |

*Points: the share of each fibre that lies on a wrong winding, averaged over the fibres. Renumbered: the surfaces of the unroller itself, [no vertex moved](docs/SURFACES.md#or-as-it-is-only-renumbered---renumbered); a second number in the last column is for these. The 95 % interval of the gain (closed windings) is 3.2 to 10.1 points for `scrollturns`, 2.2 to 9.6 for `AxWraps`, 0.3 to 7.0 for `pelurus`, and begins above 22 for the others. `AxWraps` and `pelurus` came out after our last change of a setting, so nothing was chosen with them; only the renumbering, which is younger, was tried with `AxWraps` in view. All of it was measured three times [on GitHub's machines](docs/CLAIMS.md) (`sheetwalk` [once](https://github.com/marttibot/turnlinks/actions/runs/53092903231), on 1 January), where you can start such a run yourself. `sheetwalk` reads the older surface prediction, as TurnLinks does, and the others the team's network of 18 December. [More about this table](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling): every round, what simple rules reach without a solver, and [a mistake of ours](docs/RESULTS.md#in-short) that made FR20 look worse until 31 December.*

**How many fibres does it take? Nine can be enough.** In each round above 34 or 35 of the 172 numbered fibres were held back, and the other 137 or 138 given, so that each was tested once. Now we gave only nine of the others, chosen from the core to the rim, with one number for each, as somebody writes it down who has counted. TurnLinks can now [look at such fibres together first](docs/USAGE.md#if-you-know-the-winding-of-a-few-fibres---rings): it finds between which of them a winding is missing or counted twice, and puts this right all the way round, before each of them becomes a mark. So nine numbers do nearly as well as all other fibres with `scrollturns`, `AxWraps` and `pelurus`. `max-unroll` goes wrong in several places, and needs more:

![Held-back fibres on a wrong winding against the number of fibres that were given, for four unrollings](docs/figures/few_fibres.png)

*Lower is better: how many of the 172 held-back fibres lie mostly on a wrong winding, in the closed windings. Blue: fibres chosen from the core to the rim, with one counted number each, and looked at together first. Grey: chosen at random, numbered all along, each a mark by itself. `max-unroll` is that of 24 December. It is one scroll, and the numbers come from the team. [All runs behind this, what went wrong in two of them, and what one miscounted fibre does](docs/RESULTS.md#how-many-fibres-does-it-take).*

The fibres that we gave carried their winding numbers, and PHerc. 332 is the only scroll in which people have numbered many. A second test ran on Scroll 1, with the settings of PHerc. 332. Given half of the marks and patches that people have made there, TurnLinks also does better on the other half: a large patch lies on one winding with 87.7 instead of 80.3 % of its area, and 93.2 instead of 92.6 % of the pairs of marks are counted right ([more](docs/RESULTS.md#with-the-marks-of-people)).

### In the team's own spiral fit

We took the team's own fitter with its present recipe, inputs and scorer, and added the inputs that `scrollturns` offers for it. [The plan](docs/FIT.md) was online before any of these scores.

| inputs of the fit, means of two seeds | held fibres: points on a wrong winding | lines within ¼ winding | `promote.py` against the first row |
|---|---:|---:|---:|
| the team's inputs, its present recipe | 17.4 % | 59.9 % | |
| + rays and patches of `scrollturns` | 13.4 % | 68.3 % | INCONCLUSIVE (patches 74.8 instead of 75.7 %) |
| + rays, patches and winding numbers of `scrollturns` | 16.8 % | 69.9 % | NOT PROMOTED |
| **+ the same three, corrected by TurnLinks** | **13.2 %** | **69.9 %** | **PROMOTE** |

Most of the gain comes from `scrollturns`. `promote.py`, which decides whether a new fit may replace an old one, promotes the second row over FR20, the team's best published fit, just like the last row, and none of these three rows over another. Our correction fixes one held-back fibre near the core, where `scrollturns` counts one winding too many: in the fit its wrong points fall from 81 to 7 %. On a whole prize scroll without fibres, a fit on our automatic inputs came out [worse than the closed windings behind them](docs/FIT.md#what-came-out). [Every run and every measure](docs/RESULTS.md#in-the-teams-own-spiral-fit), and [how to repeat it](fit/README.md).

**Without any fit.** [The team's benchmark](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling) of this scroll has 22 fibres, 51 lines and 597 patches that we have not given either. As released → our closed windings → only renumbered:

| | 22 fibres: points on a wrong winding | 51 lines: points within ¼ winding | 597 patches: area on one winding |
|---|---:|---:|---:|
| the team's fit FR20 | 17.3 % | 59.2 % | 79.0 % |
| `scrollturns` | 15.3 → 11.5 → **10.8 %** | 74.9 → 75.5 → 75.2 % | 81.0 → 82.4 → 81.0 % |
| `AxWraps` | 14.0 → 11.1 → **9.7 %** | 76.5 → 76.0 → 76.5 % | 81.9 → 82.3 → 81.4 % |

*A correction takes 25 minutes on two CPU cores. What it gains on the fibres comes from a single one of the 22, near the core; the five rounds above are the broader test. FR20 had been given these training fibres already, and gains nothing from a correction with them ([tried](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling): 17.3 → 18.4 %). The two unrollings read the team's network of 18 December, which FR20, a fit of 2 December, did not have.*

### The winding constraints that the team asks for

For unrolling at scale, the team [asks for](https://scrollprize.org/open_problems/winding_annotations) winding constraints that meet four criteria. This is how TurnLinks does on each of them (its constraints follow every fibre that is traced):

| what the team asks for | TurnLinks |
|---|---|
| accurate, or able to say how accurate it is | Of 8,156 pairs of human marks in Scroll 1, one to six windings apart, it counts 91.4 % right, without having seen a mark of a person. Where it is sure (55 % of the pairs, its own trust 90 or more), 98.3 % are right ([more](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own)) |
| fast enough for entire scrolls | From the surface prediction to all windings of a whole prize scroll it takes 2 to 8 hours without a GPU, on [GitHub's free machines](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own) 1 hour 55 minutes for the fastest. Then 1.3 million rays for a fit of Scroll 1 take a minute and a half on one core, and one more fibre mostly less than half a second |
| easy to verify | Ctrl + click on a sheet in VC3D: its winding runs through the slices as a line, and lies flat beside them. [Lists for 15 scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places) say where to look first |
| general enough for global fitters like the spiral fit | [`fit-inputs`](docs/INTERFACE.md#inputs-for-the-spiral-fit) writes rays, patches, relative windings and the outer shell in the form that the spiral fit reads, and [`at`](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own) gives any other program the winding of any place. Fits with our numbers: [PHerc. 332](#in-the-teams-own-spiral-fit), [Scroll 1](#used-and-checked-by-others) |

## The 13 scrolls of the 2027 Grand Prize

![Whole prize scrolls, each cut across and laid flat](docs/figures/prize_whole_all.jpg)

**All 13 are unrolled whole and evaluated, without human work** (an AI model placed the umbilici) and without a GPU: most of them in 2.2 to 7.6 hours each on 20 to 24 CPU threads, others on GitHub's free machines, [as you can, too](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own). `sheetwalk` had published windings of all 13 before us, and since 30 December [max-unroll](docs/PRIZE_SCROLLS.md#a-third-unrolling-from-another-network) has as well. With `sheetwalk` as a second opinion (a *witness*), TurnLinks keeps more of each patch of sheet on one winding than `sheetwalk` alone:

| medians of the 13 scrolls | the published windings of [`sheetwalk`](https://github.com/musicowololo-source/sheetwalk) | TurnLinks with `sheetwalk` as a witness | ahead in |
|---|---:|---:|---:|
| area of a patch of sheet that lies on one winding | 86.0 % | **89.7 %** | 13 of 13 |
| patches that touch and lie one winding apart | 94.4 % | 95.3 % | 8 of 13 |
| places 10 to 15 mm apart on a patch that lie on one winding | 71.8 % | **74.1 %** | 10 of 13 |

*Measured on 172,501 patches of [sheetvote](https://github.com/samvsnvsn/sheetvote), made by neither of the two, where both have a winding. This says whether the numbers hold together, not whether they are right: moved off their sheets by 0.1 to 0.6 mm, the same patches still get 53 to 66 % in the first row. (In PHerc. 268, the most crushed, `sheetwalk` had a stronger say.) `max-unroll`, which starts from another network, is a little ahead of TurnLinks along a sheet (where all three have a winding: 90.6 against 90.3 % on a patch, 81.9 against 74.1 % over 10 to 15 mm) and behind from sheet to sheet (93.0 against 95.2 %; `sheetwalk` 94.0 %). Whether our numbers are right more often is unproven: no person has checked them, and at 120 places where TurnLinks and `sheetwalk` disagree, two blind AI readers of the scan found [no difference](docs/PRIZE_SCROLLS.md#a-blind-test-in-the-scan). [Every scroll, a second program that finds the same, and what goes wrong](docs/PRIZE_SCROLLS.md).*

**Does a traced fibre repair a prize scroll, too?** In a blind test one AI agent chose twelve places, and another (Astra) traced there in the real VC3D without knowing where our numbers were in doubt. At the six doubtful places where it could trace (at two of them by guessing) every fibre changed the numbers, and the sheet follows it now. At the three controls next to nothing changed. For the papyrus around them it was a draw ([the table, and the nine fibres to repeat it](docs/PRIZE_SCROLLS.md#the-first-fibres-that-change-something)).

[The closed windings](docs/DATA.md#whole-prize-scrolls) are ready to download (16.0 m²), as they lie in the scan and laid flat, with lengths right to 1 or 2 %. Scroll along [PHerc. 125](https://marttibot.github.io/turnlinks-data/p0125/), [211](https://marttibot.github.io/turnlinks-data/p0211/), [1203](https://marttibot.github.io/turnlinks-data/p1203/) or [1545](https://marttibot.github.io/turnlinks-data/p1545/) in the browser, or roll them open.

## For people who trace in VC3D

- **It follows its annotators.** We replayed the team's 3,304 fibres of five scrolls (180 m) one by one, as if they were being traced. Sheet switches along them fell from 822 to 4 (28 are left in the closed windings to download). 84 % of the fibres agreed with the numbers already. Half of them took under 0.4 seconds, the slowest 107; of those that changed a number, nine in ten took under 8 ([Scroll 1; 2 or less in PHerc. 332 and 1451](docs/CLAIMS.md)). In a browser tab everything takes about 1.5 times as long.
- **It tells you where to trace next.** 100 fibres traced first at the places that it lists remove nearly as many sheet switches as 180 in the order in which the annotators traced ([PHerc. 332; in PHerc. MANB 180 as many as 300](docs/RESULTS.md#which-fibre-first)). [Lists for 15 scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places) are ready, as points for VC3D.
- **Nine counted fibres can put the count of a whole scroll right.** One command writes them into a table: the two innermost, the two outermost and five between them, each with a place to count at. Correct the numbers, give the table back with `--rings`, and the count is put right from the innermost of them to the outermost ([how](docs/USAGE.md#if-you-know-the-winding-of-a-few-fibres---rings), [the test](docs/RESULTS.md#how-many-fibres-does-it-take)). Begin with the best unrolling there is. With nothing but the scan and 209 traced fibres, 99 of 172 held-back ones lie mostly on a wrong winding in our own numbers, and counting nine of the traced ones [puts only half of these right](docs/RESULTS.md#how-many-fibres-does-it-take). So far only PHerc. 332 has many fibres with a number. For PHerc. 139, PHerc. 1451, MANB and Scroll 1 [these are the nine](docs/nine_fibres.csv) and our windings of them.
- **It finds the sheet switches of your own unrolling.** [`find_switches.py`](docs/USAGE.md#where-does-your-own-unrolling-switch-sheets) compares it with one of ours and lists every place where the two disagree, without the scan. It also checks links between fibres: [31 of 2,736 in the public stores](docs/LINKS.md) look odd.
- **It gives surfaces back:** one sheet as `tifxyz` in a few seconds, or all closed windings, on the surfaces of the unroller that you prefer ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)). Or it returns that unrolling itself, no vertex moved, only [renumbered](docs/SURFACES.md#or-as-it-is-only-renumbered---renumbered).

## For people who work on VC3D, villa or programs of their own

- **VC3D can lose an annotator's points** when something else is saved into the same store while a fibre is open, by a colleague or by the annotator. In the real VC3D the new point was saved in 0 of 15 trials, and in 15 of 15 with [our fix of 64 lines](docs/VILLA.md), which is not in villa yet. On the same page: [why VC3D's present package for the Mac does not start on macOS 15.8 and 26.7](docs/VILLA.md#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267), and what helps; a crash when a store is detached; and a benchmark script that silently drops one of its tests.
- **An exact winding solver in plain C++.** Since 29 December `villa` solves windings exactly with the library LEMON, and is built without this solver where LEMON is missing ([on a Mac and on Windows](docs/VILLA.md#on-a-mac-and-on-windows-vc3ds-fibre-map-is-built-without-its-solver)). [Our two headers](docs/SOLVER.md#in-the-place-of-lemon-in-villa) need no library, take the same arcs, and reach the same minimum to the last digit. Ten million relations take 5.5 minutes on one core, no longer than with LEMON's cost scaling, and 0.7 instead of 2.1 GB of memory; on four cores 3.4 minutes. One more link afterwards takes 0.1 ms instead of a new solve.
- **The winding of any place, for your own program:** `python3 turnlinks.py at PHerc0125 places.csv` adds [the winding](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own) to your list of x, y, z, in the 19 scrolls with closed windings and in their new reconstructions. (How often it is right: see [above](#the-winding-constraints-that-the-team-asks-for).)
- **Where one scan of a scroll lies in another:** PHerc. 1451 and PHerc. 1447 have changed their shape between their scans, and no single matrix fits. [`scroll-relink`](https://github.com/milosontheGIT/scroll-relink) and others follow that with a smooth field. [`find_matrix.py`](docs/INSIDE_VC3D.md#which-volume) finds from the two scans that each of these scrolls has one bend, and that a matrix for either side of it is enough.
- **Rays for the spiral fit, without any human mark:** 1.3 million for Scroll 1, [as accurate as those of the team's `winding_model_9um`](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models) (its newer model v3 [counts a little better](docs/OTHERS.md#who-has-used-or-checked-turnlinks)).

## Try it

On your own computer it is faster than in the browser, holds a whole scroll at once, and solves scrolls that are not ready yet (Linux, or Windows with WSL; Python 3.10 or newer, g++ with OpenMP; on a Mac first `brew install libomp`):

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/marttibot/turnlinks && cd turnlinks
git sparse-checkout set configs src tests web examples    # 7 MB; without this line also docs/, 260 MB of pages and pictures
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && make
python3 turnlinks.py unpack PHerc0332 https://github.com/marttibot/turnlinks-data/raw/main/PHerc0332_solved_{1,2,3}.zip
python3 turnlinks.py live PHerc0332 --vc3d                # VC3D started with --agent-bridge; or --watch project.vcobj, with a page of its own
```

PHerc. 1451 and Scroll 1 [are available solved as well](docs/DATA.md#solved-scrolls); a store on the team's server is watched with `--watch ssh://YOUR_USER@dl.ash2txt.org:PORT`. Any other scroll begins with [a slab of it](docs/USAGE.md), a few minutes of CPU time.

## Limits

- **No person has traced with it yet, only AI agents,** one of them in the real VC3D. Shared stores were tested with the team's own server program on one computer, not on its live server.
- **On its own it is not the best unroller.** Without marks or a witness it switches sheets every 4 to 8 cm, and in pressed papyrus its surfaces are up to half a sheet off. Start from the best unrolling there is, and use its surfaces.
- **Where the published prediction misses a sheet, so does TurnLinks,** and a winding is missing from the count. [AxWraps](https://github.com/axquiles/AxWraps/blob/main/docs/results.md#turns) has weighed the papyrus in the scan: of every 100 sheets that are there, TurnLinks counts 80 in PHerc. 211, 82 in 800 and 91 in 1447, and most of the others are missing far from the axis. In two parts of Scroll 1 it counts 93 and 99. (Until 20:00 UTC on 31 December this said 87 for Scroll 1; AxWraps [has corrected that](https://github.com/axquiles/AxWraps/blob/main/docs/results.md#correction).) The patches above do not show this, because each lies along one sheet.
- **To read ink on a prize scroll, take `sheetwalk`'s windings.** On nine windings of PHerc. 125, rows of ink stand out at 57 of 97 places on them, at 48 of 99 on ours, and at 44 of 98 with our numbers on its surfaces ([planned beforehand](docs/RESULTS.md#and-for-the-writing)).
- **We cannot say whether the lines of writing run on after a repair.** A [planned test](docs/RESULTS.md#and-for-the-writing) at 213 places of the public ink map of Scroll 1 was blind: it saw no running lines even where nobody doubts the sheet. (The picture above is one place that we chose.) By the rule that we had set beforehand, [the grain of the papyrus](docs/RESULTS.md#and-the-papyrus-itself) is inconclusive, too, in PHerc. 332 and 1451; in Scroll 1, which the rule left out, it continues slightly better after the repairs (better at 308 places, worse at 240).
- **We chose the settings while looking at PHerc. 332:** its lines and numbered training fibres for the defaults, the five rounds above for the last step (`onto`). The unrollings that we start from, all but `sheetwalk`, read a network that learned from cubes of this scan.
- **A correction can harm what was right already.** Of the fibres that lay mostly right before, 10.0 % of the points were on a wrong winding with `scrollturns`, and 10.6 % are in our closed windings afterwards; with `AxWraps` it was 10.7 and is 12.9 %, with `pelurus` 12.8 and 15.4 %, with `VOLUTA` 13.3 and 20.5 %, with `sheetwalk` 24.7 and 31.0 %. If their surfaces are only renumbered, less is lost: 9.8, 11.2, 14.6, 19.5 and 30.9 %. And less of the area of a held patch lies on one winding afterwards with `VOLUTA` (82.9 → 76.4 %), the new `max-unroll` (86.5 → 78.7 %) and `sheetwalk` (88.1 → 80.0 %).
- **A fibre without a winding number repairs its own sheet, not its neighbours.** What carries [across the sheets](docs/RESULTS.md#a-count-that-holds-all-the-way-round) is a count that holds all the way round, or fibres with a number: many, or a few that are [taken together first](docs/USAGE.md#if-you-know-the-winding-of-a-few-fibres---rings).
- **Pressed sheets, crushed zones, gaps.** 16 % of the annotators' links do not fit the numbers in the end. In the crushed part of Scroll 1, 67 % of the pairs of human marks are counted correctly (others: 37 to 63 %). `support.tif` marks where a closed winding only bridges a gap.

[More of what goes wrong](docs/RESULTS.md#10-what-goes-wrong), and [how every setting was chosen](docs/CHOICES.md).

## How it works

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them weigh more where the fibres in the scan run on across them, and the X-ray density between two neighbours tells how many sheets lie there. Every piece gets a whole number, and together they form the proven minimum of one cost, a network flow. (The minimum is proven, not that the numbers are true.) Each fibre adds a constraint, and the flow resumes from where it was. All 138 windings of Scroll 1 take about 8 hours from scratch, on two CPU cores. The solver is [plain C++ without dependencies](docs/SOLVER.md), also for Python and WebAssembly. It needs the umbilicus: published ones for PHerc. 139, 332, 1451, MANB and Scroll 1, points placed by an AI model for the others. [How this relates to the team's winding graph and to other programs](docs/OTHERS.md).

## Data and licence

[turnlinks-data](https://github.com/marttibot/turnlinks-data): the closed windings of six scrolls with traced fibres and of all 13 prize scrolls as `tifxyz` with support and trust, the number of every piece of sheet, solved states, and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

[Results](docs/RESULTS.md) · [all programs](docs/OTHERS.md) · [walkthrough](docs/WALKTHROUGH.md) · [usage](docs/USAGE.md) · [tools](docs/TOOLS.md) · [method](docs/METHOD.md) · [choices](docs/CHOICES.md) · [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written by an AI, Claude, under the direction of the author. The code is under the [MIT licence](LICENSE), the [pictures](docs/figures) under CC BY-NC 4.0, as the scans in them. The data it reads have their own licences, and the umbilici of PHerc. 139, 332, 1451, MANB and Scroll 1 come from data under CC BY-NC 4.0.
