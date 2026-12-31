# TurnLinks

[![Checks](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml) [![Inside the real VC3D](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml)

**Save a fibre in VC3D, and seconds later see its corrected sheet: the winding numbers have been solved again, to the exact minimum, on one CPU core.**

Automatic unrollers still slip onto the neighbouring layer of papyrus, a **sheet switch**, every 10 to 50 cm, and feeding traced fibres back in has meant an offline run: a spiral fit of PHerc. 332, for example, takes [about three hours on an RTX 5090](fit/README.md). TurnLinks comes after any unroller. It gives every detected piece of papyrus its **winding** (which wrap of the scroll it lies on) and keeps this solution open: each fibre that you trace is one more constraint. It works through VC3D's own agent bridge with two Python files. VC3D stays as it is, and your fibres are only read.

![VC3D: the line of a winding hops to the next sheet, a fibre is traced across the jump, and two seconds later the line stays on its sheet and the flat papyrus is intact](docs/figures/inside_vc3d.webp)

*PHerc. 332 in the real VC3D. Winding 56, numbered from the scan alone, hops to the next sheet (white rings), and the flat papyrus is full of swirls. Three clicks trace a fibre across the jump, the whole scroll is solved again, and two seconds later the line stays on its layer and the papyrus is flat. Traced and filmed by an AI agent in one take, at a place that we chose; faster than real time only where it says ×4, and “Before” is shown twice.*

| | |
|---|---|
| **Fibres that it was not given** | Of 172 numbered fibres of PHerc. 332, a fifth held back at a time, 2 instead of 19 lie mostly on a wrong winding when it corrects `scrollturns`, and 18 instead of 109 when it corrects `max-unroll` ([the test](#how-good-is-it)) |
| **The team's own spiral fit** | With the rays, patches and winding numbers of `scrollturns` the team's fit of PHerc. 332 does not pass its own `promote.py` against the present recipe. Once TurnLinks has corrected these numbers, it does. Most of the gain is the work of `scrollturns` ([the fits](#in-the-teams-own-spiral-fit)) |
| **What the team asks for** | [Winding constraints](https://scrollprize.org/open_problems/winding_annotations) that are accurate or know how sure they are, fast enough for entire scrolls, easy to verify, and fit for the spiral fit ([how TurnLinks meets each of these](#the-winding-constraints-that-the-team-asks-for)) |
| **In the hands of others** | Seven projects of this month have used or checked it, and nothing of this was arranged with us ([who, and what came out](#used-and-checked-by-others)) |
| **Ready to trace in** | PHerc. 139, 332, 814, 1451, MANB, Scroll 1, and all 13 scrolls of the 2027 Grand Prize, from end to end or nearly so |
| **For VC3D and villa** | A fix for points that VC3D loses when something else is saved into the same store, the reason why its present package for the Mac does not start on macOS 15.8 and 26.7, an exact winding solver without a library, and the bend of two scrolls between their scans ([all of it](#for-people-who-work-on-vc3d-villa-or-programs-of-their-own)) |
| **A whole scroll with one button** | On GitHub's free machines PHerc. 332 goes from the public files to closed windings that follow the 306 fibres of the team in 27 minutes. Or give your own unrolling, from whatever program: it comes back corrected by them ([how](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own)) |
| **To check** | One workflow measures our main numbers again from public files, free of charge: [what came out on 31 December, and how to start yours](docs/CLAIMS.md) |
| **To download** | The closed windings of all these scrolls as `tifxyz` ([files](docs/DATA.md)), the prize scrolls also laid flat for an ink model |
| **Limits** | By itself it is not the best unroller, and no person has traced with it yet, only AI agents ([all limits](#limits)) |

## Do it yourself

[Version 1.0](https://github.com/marttibot/turnlinks/releases/tag/v1.0) for VC3D is two Python files, with nothing else to install or compile (on a Mac or Linux `curl` and `python3`, [the steps in full](docs/INSIDE_VC3D.md#start)):

```
curl.exe -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_vc3d.py -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_store.py
python tl_vc3d.py --page
```

It says how to start VC3D, and opens a page in your browser that does the solving, for whichever scroll is open in VC3D: the whole of PHerc. 332, of the others the 6 to 27 mm around your click or fibre. Then trace as always, or Ctrl + click on a sheet, in whichever volume of the scroll is open, the new scans and reconstructions of December included ([one exception](docs/INSIDE_VC3D.md#which-volume)). Whenever you save a fibre or link two, VC3D shows you their sheet under the new numbers. (After every change of ours GitHub's machines do just this in the VC3D that the team has published last, [on Linux](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml), [on Windows](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-windows.yml) and [on a Mac](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-mac.yml).) What is ready: PHerc. 139, 332 and 814 from end to end, Scroll 1 without its lowest 2.4 cm, PHerc. 1451 without 1.7 cm, PHerc. MANB without 5 mm, and all 13 prize scrolls from end to end.

**Without VC3D:** [the whole of PHerc. 332 in the browser](https://marttibot.github.io/turnlinks-data/pherc0332/) (45 MB: press **Take in an example fibre**, click on sheets, or drop a fibre that VC3D has exported), or [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) (66 MB: press **7**, then **T**, and four seconds later a torn sheet closes, and its lines of writing run on). [Help, with pictures](docs/WALKTHROUGH.md).

**A whole scroll at once, without a computer of your own:** fork this repository, and [a button](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own) unrolls it on GitHub's free machines, with the fibres that people have traced. [Another one](docs/USAGE.md#your-own-unrolling-of-pherc-332-corrected-and-scored) takes your own unrolling of PHerc. 332, from whatever program, corrects it with the fibres that the team trains its fits with, and scores it by the team's benchmark before and after.

![6 cm of a sheet of Scroll 1 in this page. At first it is full of holes, with scraps of writing. After the two keys it is nearly whole, and two lines of writing run on](docs/figures/writing_runs_on.jpg)

*6 cm of a sheet of Scroll 1 in that page, at a place that we chose (the percentages are for 3 cm to either side of it). What the two keys take over is a part of the team's segments of July; the solver then gives 192,599 pieces of sheet another number, and the patches there that people have verified fit better (90.8 → 92.8 % of their area on one winding). Ink: the team's public 3D prediction. A technical test, without any reading of the text.*

## Used and checked by others

None of this was arranged with us. We found it in their repositories on 30 and 31 December 2026.

- **[PatchTies](https://github.com/mikulrai/PatchTies)** (mikulrai), which ties verified patches together for the team's spiral fit, tried our winding numbers in a full run of it, on 4.8 mm of Scroll 1. Of 1,244 hand-marked pairs 82.5 % came out right instead of 75.3 % (+7.2 points, 95 % interval 3.7 to 11.2, one seed): as many as with the team's neural winding model v3, and about as many as with its own counts (83.1 %). Before any fit, at 7,450 hand-marked pairs, v3 is right for 6,962, TurnLinks for 6,847, PatchTies for 6,739 and `sheetwalk` for 6,432, which answers more rarely, and then is right most often (95.0 %, TurnLinks 94.1, v3 93.4) ([more](docs/RESULTS.md#in-somebody-elses-fits-of-scroll-1)).
- **[AxWraps](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#turnlinks-on-the-same-scrolls)** (axquiles), an unroller of its own, measured our closed windings of twelve scrolls on 1,376 patches that were each traced on one sheet (ATLAS-15k). With ours 91.2 % of their points lie on the right wrap, with AxWraps 89.5 % if it starts from the same published prediction, with `sheetwalk` 81.5 %. If AxWraps marks the sheets in the scan itself, it is ahead: 94.6 to 86.8 % of 1,040 pairs of patches in three scrolls are counted right, and in Scroll 1 85.2 to 59.7 % of the points of 313 fibres lie within 38 µm of the right sheet. It also finds sheets that the published prediction passes over, and TurnLinks with it ([limits](#limits)). Its benchmark of PHerc. 332 asks surfaces in the way of our script, and gives our numbers for `scrollturns` and `max-unroll` within a point.
- **[RectoBridge](https://github.com/sqa2022/rectobridge/blob/main/FIBRES.md#choosing-a-side-from-winding-geometry)** (sqa2022) asks where two unrollings of PHerc. 139 part: which of two marks stays on the sheet? It has two lists of 100 and of 57 such places, which the team's traced fibres decide. Its own reading of the scan is right at 81 and at 40 of them, our automatic windings at 81 and 47, both together at 84 and 48. (Those of our windings that have the fibres and a witness in them: 83 and 40.)
- **[VOLUTA](https://github.com/AndreasHad04/voluta-pherc0332)** (AndreasHad) has published a table that corrects its winding numbers of PHerc. 332 from winding 44 outwards, and says that TurnLinks had measured the error before.
- **[turnfield](https://github.com/CarlQLange/vesuvius-turnfield)** (CarlQLange) is evaluated on three published windings of PHerc. 1447 that turn the wrong way round the core, as [we had found](docs/DIRECTIONS.md#published-surfaces-that-go-the-other-way). Its own check agrees, and it now gives its scores without the wrong part, too.
- **[Unroll a scroll for free](https://github.com/tomfrengi1/unroll-a-scroll-for-free)** (tomfrengi1), a notebook that runs HerculeX on Kaggle's free graphics cards, has taken PHerc. 1447 off its list of scrolls whose direction is certain, because of the same finding.
- **[scrollturns](https://github.com/NikhilGogu/scrollturns)** (Nikhil Gogu) measured our automatic surfaces of PHerc. 332, as of 27 December, beside seven other unrollings: 72.1 % of the points on the 51 lines that people have drawn along its sheets lie within 38 µm of the right winding, with its own 88.9 %, and of the points on the 22 fibres that the team holds back 59.7 and 84.7 %. So on this scroll begin with `scrollturns`, and let TurnLinks correct it with fibres.

## How good is it?

![The same papyrus in two published unrollings and after TurnLinks: a cut across the scan, and the sheet laid flat](docs/figures/hero.jpg)

*PHerc. 332. Top: a cut across the scan. One winding of each unrolling is orange, the dots are a fibre that a person has traced. Below: 5 cm of this winding laid flat, red where the unrolling has the fibre on another winding. Both programs jump to the next sheet, and the flat papyrus tears. After TurnLinks, which was given other fibres but not this one, it is closed (the small islands on the right are places without a detected sheet). The team's fit FR20, which was given this fibre, follows it. We chose a place where both slip; the next picture shows every fibre that was held back.*

**Along fibres that it was not given.** We held back a fifth of the team's 172 numbered training fibres of PHerc. 332, corrected three published unrollings with the rest (one of them in two versions), and did this five times, each time from the start:

![Every held-back fibre on the unrolled scroll, before and after TurnLinks](docs/figures/held_back.png)

| | held-back points on a wrong winding | after TurnLinks | fibres that lie mostly on a wrong winding |
|---|---:|---:|---:|
| [`scrollturns`](https://github.com/NikhilGogu/scrollturns) | 18.9 % | **12.2 %** | 19 → **2** of 172 |
| [`max-unroll`](https://github.com/SuperOptimizer/max-public) of 24 December | 64.9 % | **21.5 %** | 109 → **18** |
| the same, new version of 29 December | 78.9 % | **35.1 %** | 131 → **43** |
| [`VOLUTA` 1.1](https://github.com/AndreasHad04/voluta-pherc0332) | 61.7 % | **30.1 %** | 95 → **37** |
| *the team's fit FR20, which was given all 172* | *17.6 %* | | *17* |

*Points: the share of each fibre that lies on a wrong winding, averaged over the fibres. 95 % intervals of the gain: 3.6 to 10.2 points for `scrollturns`, 38.0 to 48.7 and 38.8 to 48.7 for `max-unroll` (whose newer version [counts 57 windings here instead of 65](docs/RESULTS.md#max-unroll-of-29-december-57-windings-or-65)), 25.4 to 37.7 for `VOLUTA` (without [the table of offsets](https://github.com/AndreasHad04/voluta-pherc0332/blob/main/number_to_add.csv) that it has published since). Without a solver, the best of [four simple rules](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling) that carry the same numbers to the places near them reaches 16.1 % with `scrollturns` and 35.8 % with the older `max-unroll`. Measured again on 31 December on GitHub's machines: 12.3, 21.5, 34.5 and 30.0 % ([all main numbers](docs/CLAIMS.md)).*

The fibres that we gave carried their winding numbers, and this is the only scroll in which people have numbered many. A second test, on Scroll 1 with the settings of PHerc. 332: given half of the marks and patches that people have made there, TurnLinks also does better on the other half. A large patch lies on one winding with 87.7 instead of 80.3 % of its area, and 93.2 instead of 92.6 % of the pairs of marks are counted right ([more](docs/RESULTS.md#with-the-marks-of-people)).

### In the team's own spiral fit

To the team's own fitter, with its present recipe, inputs and scorer, we added the inputs that `scrollturns` offers for it. [The plan](docs/FIT.md) was online before any of these scores.

| inputs of the fit, means of two seeds | held fibres: points on a wrong winding | lines within ¼ winding | `promote.py` against the first row |
|---|---:|---:|---:|
| the team's inputs, its present recipe | 17.4 % | 59.9 % | |
| + rays and patches of `scrollturns` | 13.4 % | 68.3 % | INCONCLUSIVE (patches 74.8 instead of 75.7 %) |
| + rays, patches and winding numbers of `scrollturns` | 16.8 % | 69.9 % | NOT PROMOTED |
| **+ the same three, corrected by TurnLinks** | **13.2 %** | **69.9 %** | **PROMOTE** |

Most of the gain is the work of `scrollturns`. `promote.py`, which decides whether a new fit may replace an old one, promotes the second row over FR20, the team's best published fit, just as the last, and none of these three rows over another. What the correction adds is one held-back fibre near the core, where `scrollturns` counts a winding too many: 81 % of its points are wrong in the fit with the numbers as released, 7 % with the corrected ones. On a whole prize scroll without fibres, a fit on our automatic inputs came out [worse than the closed windings behind them](docs/FIT.md#what-came-out). [Every run and every measure](docs/RESULTS.md#in-the-teams-own-spiral-fit), and [how to do it again](fit/README.md).

Without any fit, the closed windings of `scrollturns`, corrected in 25 minutes on two CPU cores, are ahead of FR20 on all four measures of [the team's benchmark](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling). Points of its held fibres on a wrong winding: 11.5 against 20.6 % (`scrollturns` as it is 15.6 %, AxWraps by its own account 14.3 %; what we gain on `scrollturns` comes from a single one of the 22 fibres). On its lines AxWraps leads, with 79.4 to 75.5 % of the points within a quarter winding.

### The winding constraints that the team asks for

The team [writes](https://scrollprize.org/open_problems/winding_annotations) that in its view the fastest way to unroll scrolls at scale is to develop methods for winding constraints that are precise and fast enough to be used widely, and names four things that such a method should be. TurnLinks is one, and its constraints follow every fibre that somebody traces:

| what the team asks for | TurnLinks |
|---|---|
| accurate, or able to say how accurate it is | Of 8,156 pairs of human marks in Scroll 1, one to six windings apart, it counts 91.4 % right, without having seen a mark of a person. For 55 % of them it is sure (its own trust is 90 or more), and there 98.3 % are right ([more](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own)) |
| fast enough for entire scrolls | From the surface prediction to all windings of a whole prize scroll takes 2 to 8 hours without a GPU, the fastest on [GitHub's free machines](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own) 1 hour 55 minutes; PHerc. 332, with the 306 fibres of the team in its numbers, 27 minutes; then 1.3 million rays for a fit of Scroll 1 a minute and a half on one core. One more fibre mostly takes less than half a second |
| easy to verify | Ctrl + click on a sheet in VC3D: its winding runs through the slices as a line, and lies flat beside them. [Lists for 15 scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places) say where to look first |
| general enough for global fitters like the spiral fit | [`fit-inputs`](docs/INTERFACE.md#inputs-for-the-spiral-fit) writes rays, patches, relative windings and the outer shell as the spiral fit reads them, and [`at`](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own) gives any other program the winding of any place. What came out of fits with our numbers stands above, for [PHerc. 332](#in-the-teams-own-spiral-fit) and for [Scroll 1](#used-and-checked-by-others) |

## The 13 scrolls of the 2027 Grand Prize

![Whole prize scrolls, each cut across and laid flat](docs/figures/prize_whole_all.jpg)

**All 13 are unrolled whole and evaluated, without human work** (an AI model placed the umbilici) and without a GPU: most of them in 2.2 to 7.6 hours each on 20 to 24 CPU threads, others on GitHub's free machines, [as you can, too](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own). `sheetwalk` had published windings of all 13 before, and since 30 December [max-unroll](docs/PRIZE_SCROLLS.md#a-third-unrolling-from-another-network) has them, too. With those of `sheetwalk` as a second opinion (a *witness*), TurnLinks keeps more of a patch of sheet on one winding than `sheetwalk` itself:

| medians of the 13 scrolls | the published windings of [`sheetwalk`](https://github.com/musicowololo-source/sheetwalk) | TurnLinks with `sheetwalk` as a witness | ahead in |
|---|---:|---:|---:|
| area of a patch of sheet that lies on one winding | 86.0 % | **89.7 %** | 13 of 13 |
| patches that touch and lie one winding apart | 94.4 % | 95.3 % | 8 of 13 |
| places 10 to 15 mm apart on a patch that lie on one winding | 71.8 % | **74.1 %** | 10 of 13 |

*Evaluated on 172,501 patches of [sheetvote](https://github.com/samvsnvsn/sheetvote), made by neither of the two, where both have a winding. In PHerc. 268, the most crushed of them, these are few, and `sheetwalk` had a stronger say. (Moved off their sheets by 0.1 to 0.6 mm, the patches would still have 53 to 66 % in the first row.) `max-unroll`, which starts from another network, is ahead of TurnLinks along a sheet (in twelve of them, where all three have a winding: 91.0 to 90.1 % on a patch, 82.5 to 76.4 % over 10 to 15 mm) and behind from sheet to sheet (93.1 to 95.1 %; `sheetwalk` 94.4 %). Whether our numbers are right more often is open: no person has checked them, and at 120 places where TurnLinks and `sheetwalk` part, two blind AI readers of the scan found [no difference](docs/PRIZE_SCROLLS.md#a-blind-test-in-the-scan). [Every scroll, a second program that finds the same, and what goes wrong](docs/PRIZE_SCROLLS.md).*

**Does a traced fibre repair a prize scroll, too?** In a blind test one AI agent chose twelve places, and another (Astra) traced there in the real VC3D without knowing where our numbers were in doubt. At the six doubtful places where it could trace (at two of them guessing) every fibre changed the numbers, and the sheet follows it now; at the three controls next to nothing changed. For the papyrus around them it was a draw ([the table, and the nine fibres to repeat it](docs/PRIZE_SCROLLS.md#the-first-fibres-that-change-something)).

[The closed windings](docs/DATA.md#whole-prize-scrolls) are ready to download (16.0 m²), as they lie in the scan and laid flat, with lengths right to 1 or 2 %. Scroll along [PHerc. 125](https://marttibot.github.io/turnlinks-data/p0125/), [211](https://marttibot.github.io/turnlinks-data/p0211/), [1203](https://marttibot.github.io/turnlinks-data/p1203/) or [1545](https://marttibot.github.io/turnlinks-data/p1545/) in the browser, or roll them open.

## For people who trace in VC3D

- **It follows its annotators.** We gave it the team's 3,304 fibres of five scrolls (180 m) one after the other, as if they were being traced: sheet switches along them fell from 822 to 4 (28 are left in the closed windings to download). 84 % agreed with the numbers already and changed nothing. Half of them took under 0.4 seconds, the slowest 107; of those that changed a number nine in ten took under 8 ([Scroll 1; under 2 in PHerc. 332 and 1451](docs/CLAIMS.md)). In a browser tab everything takes about 1.5 times as long.
- **It tells you where to trace next.** 100 fibres traced first at the places that it lists remove nearly as many sheet switches as 180 in the order in which the annotators traced ([PHerc. 332; in PHerc. MANB 180 as many as 300](docs/RESULTS.md#which-fibre-first)). [Lists for 15 scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places), as points for VC3D, are ready.
- **It finds the sheet switches of your own unrolling.** [`find_switches.py`](docs/USAGE.md#where-does-your-own-unrolling-switch-sheets) lays it beside one of ours and lists every place where the two part, without the scan. It also checks links between fibres: [31 of 2,736 in the public stores](docs/LINKS.md) look odd.
- **It gives surfaces back:** one sheet as `tifxyz` in a few seconds, or all closed windings, on the surfaces of the unroller that you prefer ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).

## For people who work on VC3D, villa or programs of their own

- **VC3D can lose an annotator's points** when something else is saved into the same store while a fibre is open, by a colleague or by themselves. In the real VC3D the new point was saved in 0 of 15 trials, and with [our fix of 64 lines](docs/VILLA.md), which is not in villa yet, in 15 of 15. On the same page: [why VC3D's present package for the Mac does not start on macOS 15.8 and 26.7](docs/VILLA.md#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267), and what helps; a crash when a store is detached; and a benchmark script that silently drops one of its tests.
- **An exact winding solver without a library.** `villa` solves windings exactly with the library LEMON since 29 December, and is built without this solver where LEMON is missing ([on a Mac and on Windows](docs/VILLA.md#on-a-mac-and-on-windows-vc3ds-fibre-map-is-built-without-its-solver)). [Our two headers](docs/SOLVER.md#in-the-place-of-lemon-in-villa) take the same arcs and reach the same minimum, to the last digit. Ten million relations take 5.5 minutes on one core, as long as LEMON with cost scaling, and 0.7 instead of 2.1 GB; on four cores 3.4 minutes. One more link afterwards takes 0.1 ms instead of a new solve.
- **The winding of any place, for your own program:** `python3 turnlinks.py at PHerc0125 places.csv` adds [the winding](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own) to your list of x, y, z, in the 19 scrolls with closed windings and in their new reconstructions. Of 8,156 pairs of human marks in Scroll 1 it counts 91.4 % right without having seen any mark of a person, and 98.3 % where its own trust is 90 or more.
- **Where one scan of a scroll lies in another:** PHerc. 1451 and PHerc. 1447 have changed their shape between their scans, and no single matrix fits. [`scroll-relink`](https://github.com/milosontheGIT/scroll-relink) and others follow that with a smooth field. [`find_matrix.py`](docs/INSIDE_VC3D.md#which-volume) finds from the two scans that each of these scrolls has one bend, and that a matrix for either side of it is enough.
- **Rays for the spiral fit, without any mark of a person:** 1.3 million for Scroll 1, [as accurate as those of the team's `winding_model_9um`](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models) (its newer model v3 counts a little better, see PatchTies above).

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

PHerc. 1451 and Scroll 1 [are available solved as well](docs/DATA.md#solved-scrolls); a store on the team's server is watched with `--watch ssh://YOUR_USER@dl.ash2txt.org:PORT`. Any other scroll begins with [a slab of it](docs/USAGE.md), a few minutes of CPU time. Or fork this repository and press a button: [GitHub's machines unroll a whole scroll](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own), PHerc. 826 in 1 hour 55 minutes, PHerc. 191 in 5.3 hours.

## Limits

- **No person has traced with it yet, only AI agents,** one of them in the real VC3D. Shared stores were tested with the team's own server program on one computer, not on its live server.
- **By itself it is not the best unroller.** Without marks or a witness it switches sheets every 4 to 8 cm, and in pressed papyrus its surfaces are up to half a sheet off. Start from the best unrolling there is, and use its surfaces.
- **Where the published prediction passes over a sheet, so does TurnLinks,** and a winding is missing from the count. [AxWraps](https://github.com/axquiles/AxWraps/blob/main/docs/measurements.md#how-many-turns-there-are) has counted the layers of fibres in the scan: of every 100 sheets that it finds, TurnLinks has 73 in PHerc. 211, 84 in 800, 86 in 1447 and 87 in Scroll 1. The patches above do not show this, because each lies along one sheet.
- **To read ink on a prize scroll, take `sheetwalk`'s windings.** On nine windings of PHerc. 125, rows of ink stand out at 57 of 97 places on them, at 48 of 99 on ours, and at 44 of 98 with our numbers on its surfaces ([planned beforehand](docs/RESULTS.md#and-for-the-writing)).
- **Whether the lines of writing run on after a repair, we cannot say.** A [planned test](docs/RESULTS.md#and-for-the-writing) at 213 places of the public ink map of Scroll 1 was blind: it saw no running lines even where nobody doubts the sheet. The picture above is one place that we chose.
- **We chose the settings while looking at PHerc. 332:** its lines and numbered training fibres for the defaults, the five rounds above for the last step (`onto`). The unrollings that we start from read a network that learned from cubes of this scan.
- **Where an unrolling was right already, a correction can harm.** Of the fibres that lay mostly right before, 10.1 % of the points were on a wrong winding with `scrollturns` and 10.4 % are afterwards; with `VOLUTA` they get worse (15.7 → 20.7 %). And less of the area of a held patch lies on one winding afterwards with `VOLUTA` (82.4 → 76.4 %) and with the new `max-unroll` (86.2 → 78.7 %).
- **A fibre without a winding number repairs its own sheet, not its neighbours.** A fibre with one, or a count that holds all the way round, carries [across the sheets](docs/RESULTS.md#a-count-that-holds-all-the-way-round).
- **Pressed sheets, crushed zones, gaps.** 16 % of the annotators' links do not fit the numbers in the end. In the crushed part of Scroll 1 67 % of the pairs of human marks are counted correctly (others: 37 to 63 %). `support.tif` marks where a closed winding only bridges a gap.

[More of what goes wrong](docs/RESULTS.md#10-what-goes-wrong), and [how every setting was chosen](docs/CHOICES.md).

## How it works

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them weigh more where the fibres in the scan run on across them, and the X-ray density between two neighbours tells how many sheets lie there. Every piece gets a whole number; together they form the proven minimum of one cost, a network flow (it is the minimum that is proven, not that the numbers are true). Each fibre adds a constraint, and the flow resumes from where it was. All 138 windings of Scroll 1 take about 8 hours from the start, on two CPU cores. The solver is [plain C++ without dependencies](docs/SOLVER.md), also for Python and WebAssembly. It needs the umbilicus: published ones for PHerc. 139, 332, 1451, MANB and Scroll 1, points placed by an AI model for the others. [How this relates to the team's winding graph and to other programs](docs/OTHERS.md).

## Data and licence

[turnlinks-data](https://github.com/marttibot/turnlinks-data): the closed windings of six scrolls with traced fibres and of all 13 prize scrolls as `tifxyz` with support and trust, the number of every piece of sheet, solved states, and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

[Results](docs/RESULTS.md) · [all programs](docs/OTHERS.md) · [walkthrough](docs/WALKTHROUGH.md) · [usage](docs/USAGE.md) · [tools](docs/TOOLS.md) · [method](docs/METHOD.md) · [choices](docs/CHOICES.md) · [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written by an AI, Claude, under the direction of the author. The code is under the [MIT licence](LICENSE), the [pictures](docs/figures) under CC BY-NC 4.0, as the scans in them. The data it reads have their own licences, and the umbilici of PHerc. 139, 332, 1451, MANB and Scroll 1 come from data under CC BY-NC 4.0.
