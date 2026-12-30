# TurnLinks

[![Checks](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/checks.yml) [![Inside the real VC3D](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml/badge.svg)](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml)

**Save a fibre in VC3D, and seconds later see its corrected sheet: the winding numbers of the whole scroll have been solved again, on one CPU core.**

Automatic unrollers still slip onto the neighbouring layer of papyrus, a **sheet switch**, every 10 to 50 cm, and feeding traced fibres back in has meant a spiral fit on a GPU. TurnLinks comes after any unroller. Through VC3D's own agent bridge (two Python files, VC3D stays as it is) it reads each fibre as you save it, gives every detected piece of sheet in the scroll its winding again, to the exact minimum of one cost (median under 0.4 seconds over the team's 3,304 fibres), and shows you the new sheet.

- **Fibres that it was not given:** 2 instead of 19 of 172 lie mostly on a wrong winding when it corrects `scrollturns`, 18 instead of 109 when it corrects `max-unroll` (PHerc. 332, a fifth of the fibres held back in turn).
- **The team's spiral fit:** with the inputs that `scrollturns` offers for it, a fit passes the team's own `promote.py`, against its present recipe, only after TurnLinks has corrected them.
- **Somebody else's test:** [PatchTies](https://github.com/mikulrai/PatchTies), another project of this month, used our winding numbers in a full run of the team's spiral fit of Scroll 1. 82.5 instead of 75.3 % of 1,244 hand-marked pairs came out right, exactly as many as with the counts of the team's neural winding model (one seed; [what others did with TurnLinks](#used-and-checked-by-others)).

![VC3D: the line of a winding hops to the next sheet, a fibre is traced across the jump, and two seconds later the line stays on its sheet and the flat papyrus is intact](docs/figures/inside_vc3d.webp)

*PHerc. 332 in the real VC3D, nothing else on the screen. Winding 56, numbered from the scan alone, hops to the next sheet (white rings): the orange line leaves its layer, and the flat papyrus is full of swirls. Three clicks trace a fibre across the jump, the whole scroll is solved again, and two seconds later the line stays on its layer and the papyrus is flat. Then Ctrl + click on two other sheets. Traced and filmed by an AI agent in one take; faster than real time only where it says ×4, and “Before” is shown a second time.*

**Do it yourself.** Two Python files, nothing else to install or compile (on a Mac or Linux `curl` and `python3`, [the steps in full](docs/INSIDE_VC3D.md#start)):

```
curl.exe -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_vc3d.py -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_store.py
python tl_vc3d.py --page
```

It says how to start VC3D, and opens a page in your browser that does the solving for the scroll that is open there. Then trace as always, or Ctrl + click on a sheet, in nearly every volume of the scroll, the new reconstructions of 23 December included ([the four exceptions](docs/INSIDE_VC3D.md#which-volume)). Ready now: six scrolls in which people have traced fibres (PHerc. 139, 332 and, new, 814 from end to end, Scroll 1 without its lowest 2.4 cm, PHerc. 1451 without 1.7 cm, PHerc. MANB without 5 mm), and from end to end twelve of the 13 scrolls of the 2027 Grand Prize (of PHerc. 268 9 mm).

**Or without VC3D:** [the whole of PHerc. 332 in the browser](https://marttibot.github.io/turnlinks-data/pherc0332/) (45 MB: press **Take in an example fibre**, click on sheets, or drop a fibre that VC3D has exported), or [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) (66 MB: press **7**, then **T**, and a torn sheet closes).

**To download:** the closed windings of [twelve whole scrolls of the 2027 Grand Prize](docs/DATA.md#whole-prize-scrolls), unrolled automatically, as they lie in the scan and laid flat for an ink model, and of [six scrolls](docs/DATA.md) in which people have traced fibres.

TurnLinks gives every detected piece of papyrus its **winding** (which wrap of the scroll it lies on). A fibre closes the sheet that it follows; fibres with winding numbers at several places, or one count that holds all the way round, also restore a wrap that the count had missed. And it lists the places most in doubt: 100 fibres traced there first remove nearly as many sheet switches as 180 in the order in which the annotators traced ([PHerc. 332; in PHerc. MANB 180 as many as 300](docs/RESULTS.md#which-fibre-first)).

![The same papyrus in two published unrollings and after TurnLinks: a cut across the scan, and the sheet laid flat](docs/figures/hero.jpg)

*PHerc. 332. Top: a cross-section of the scan. One winding of each unrolling is orange, the dots are a fibre that a person has traced. Below: 5 cm of this winding laid flat, the fibre between the two lines, red where the unrolling has it on another winding. Both programs jump to the next sheet, and the flat papyrus tears there, the black gap in the middle. After TurnLinks it is closed (the small islands on the right are places without a detected sheet). TurnLinks was not given this fibre, only others. We chose a place where both slip. (The team's fit FR20, which was given it, follows it.)*

**Does it hold along fibres that it was not given?** On PHerc. 332 we held back a fifth of the team's 172 numbered training fibres, corrected three published unrollings with the rest (one of them in two versions), and did this five times, each time from the start:

![Every held-back fibre on the unrolled scroll, before and after TurnLinks](docs/figures/held_back.png)

| | held-back points on a wrong winding | after TurnLinks | fibres that lie mostly on a wrong winding |
|---|---:|---:|---:|
| [`scrollturns`](https://github.com/NikhilGogu/scrollturns) | 18.9 % | **12.2 %** | 19 → **2** of 172 |
| [`max-unroll`](https://github.com/SuperOptimizer/max-public) of 24 December | 64.9 % | **21.5 %** | 109 → **18** |
| the same, new version of 29 December | 78.9 % | **35.1 %** | 131 → **43** |
| [`VOLUTA` 1.1](https://github.com/AndreasHad04/voluta-pherc0332) | 61.7 % | **30.1 %** | 95 → **37** |
| *the team's fit FR20, which was given all 172* | *17.6 %* | | *17* |

*Points: the share of each fibre that lies on a wrong winding, averaged over the fibres. 95 % bootstrap intervals of the gain: 3.6 to 10.2 points for `scrollturns`, 38.0 to 48.7 and 38.8 to 48.7 for the two of `max-unroll`, 25.4 to 37.7 for `VOLUTA` (which has since published [a table of offsets](https://github.com/AndreasHad04/voluta-pherc0332/blob/main/number_to_add.csv) for its winding numbers from 44 outwards; they are not applied here). The new `max-unroll` counts 57 windings instead of 65; by the annotators' numbers it [loses six to eight on the way to the rim](docs/RESULTS.md#max-unroll-of-29-december-57-windings-or-65). Carrying the numbers of the same fibres over to the places near them, without a solver, helps less: the best of [four simple rules](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling) reaches 16.1 % with `scrollturns` and 35.8 % with the `max-unroll` of 24 December.*

**In the team's own spiral fit.** To the team's own fitter, with its present recipe, inputs and scorer, we added the fit inputs that `scrollturns` offers: once as released, once corrected by TurnLinks. [The plan](docs/FIT.md) was online before any of these scores.

| inputs of the fit (two seeds) | held fibres: points on a wrong winding | lines within ½ winding | within ¼ | patches: area on one winding | `promote.py` against the first row |
|---|---:|---:|---:|---:|---|
| the team's inputs, its present recipe | 17.6, 17.3 % | 87.9, 88.0 % | 59.8, 60.0 % | 75.5, 75.9 % |  |
| + rays and patches of `scrollturns` | 13.7, 13.2 % | 92.2, 92.2 % | 68.2, 68.4 % | 74.8, 74.7 % | INCONCLUSIVE |
| + rays, patches and winding numbers of `scrollturns` | 16.7, 16.8 % | 92.7, 92.7 % | 69.9, 69.9 % | 76.4, 76.5 % | NOT PROMOTED |
| **+ the same three, corrected by TurnLinks** | **13.3, 13.1 %** | **92.7, 92.8 %** | **69.8, 70.0 %** | **77.0, 77.2 %** | **PROMOTE** |
| *FR20, the team's best published fit* | *18.0, 17.3 %* | *88.0, 88.0 %* | *60.0, 60.0 %* | *74.9, 75.4 %* |  |

*The last column is the verdict of `promote.py`, the team's program that decides whether a new fit may replace an old one. Only the TurnLinks row passes, and it passes again with inputs made by the version released here (13.6, 13.4 % · 92.9, 92.7 % · 70.1, 70.1 % · 77.4, 77.3 %). Against FR20 it passes, too, and so does the second row. A run repeated from a fresh clone (seed 1) gets the same verdict; the score at the held fibres moves by half a point from run to run.*

Most of the gain is the work of `scrollturns`. Its winding numbers as released cost the fit a held-back fibre near the core, where `scrollturns` counts a winding too many: 81 % of the fibre's points are wrong instead of 11, and 7 after the correction. The three rows with inputs of `scrollturns` are close to each other, and `promote.py` promotes none of them over another. On a whole prize scroll (PHerc. 1203) the same fitter, given nothing but our automatic inputs, came out worse than the windings behind them (82 instead of 91 % of the area of a patch on one winding), because it loses the sheet where it has no patches. With patches from four times the area, tried after that result, it comes within 0.7 points of them, but not beyond ([both](docs/FIT.md#what-came-out)). Until somebody has traced fibres there, use the closed windings, not a fit made from them. [Every run, fibre by fibre](docs/RESULTS.md#in-the-teams-own-spiral-fit), and [how to do it again](fit/README.md).

Without any fit, the closed windings of `scrollturns`, corrected in 25 minutes on two CPU cores, are ahead of FR20 on all four measures of [the team's benchmark](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling) (points of held fibres on a wrong winding: 11.5 against 20.6 %; of the 22 held fibres a single one makes the gain over `scrollturns` itself), and of a new fit on the same inputs, which took about three hours on an RTX 5090.

## The 13 scrolls of the 2027 Grand Prize

![Whole prize scrolls, each cut across and laid flat](docs/figures/prize_whole_all.jpg)

*All twelve that are unrolled whole.*

**Twelve of the 13 are unrolled whole and evaluated, without human work** (an AI model placed the umbilici), on 20 to 24 CPU threads in 2.2 to 7.6 hours each (PHerc. 800, the largest, in eight parts; PHerc. 191 on GitHub's free machines, [as you can, too](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own)), without a GPU. `sheetwalk` had published windings of all 13 before (and since 30 December [max-unroll](docs/PRIZE_SCROLLS.md#a-third-unrolling-from-another-network) has them, too). With these as a second opinion (a *witness*, 1.2 to 2.2 hours more), TurnLinks keeps more of a patch of sheet on one winding than `sheetwalk` itself, in all twelve:

| medians of the twelve whole scrolls | the published windings of [`sheetwalk`](https://github.com/musicowololo-source/sheetwalk) | TurnLinks with `sheetwalk` as a witness |
|---|---:|---:|
| area of a patch of sheet that lies on one winding | 86.0 % | **89.7 %** |
| patches that touch and lie one winding apart | 94.7 % | 95.2 % |
| places 10 to 15 mm apart on a patch that lie on one winding | 73.2 % | **76.0 %** |

*Evaluated on 166,976 patches of [sheetvote](https://github.com/samvsnvsn/sheetvote), made by neither of the two, where both have a winding. (Moved off their sheets by 0.1 to 0.6 mm, the same patches would still have 53 to 66 % in the first row.) For the touching patches it is only seven scrolls against five. A second program, by another AI agent that had not seen ours, [finds the same lead](docs/PRIZE_SCROLLS.md#an-independent-check). By the sheets of `max-unroll`, which come from another network, TurnLinks is ahead of `sheetwalk` [in nine of the twelve scrolls](docs/PRIZE_SCROLLS.md#a-third-unrolling-from-another-network) (`max-unroll` itself is ahead of TurnLinks along a sheet, 91.0 to 90.1 % on a patch and 82.5 to 76.4 % over 10 to 15 mm, and behind from sheet to sheet, 93.1 to 95.1 %; [every scroll](docs/PRIZE_SCROLLS.md#a-third-unrolling-from-another-network)). So these numbers hold together better. Whether they are right more often is open: at 120 places where the two part, two blind AI readers of the scan found [no difference](docs/PRIZE_SCROLLS.md#a-blind-test-in-the-scan), and nobody has checked the windings. [Every scroll, what is hard in it, and what goes wrong](docs/PRIZE_SCROLLS.md).*

**Does a traced fibre repair a prize scroll, too?** A blind test: one AI agent chose twelve places in the middle 9 mm of these scrolls, another (Astra) traced there in the real VC3D without knowing where our numbers were in doubt. At three places it could not tell where the sheet goes. At the six others in doubt every fibre changed the numbers, and the sheet follows the fibre now. At the three controls next to nothing changed. For the papyrus around them it is a draw: 44 patches that TurnLinks had not been given hold together better afterwards and 39 worse, because a fibre without a winding number speaks for its own sheet alone. [The table, and the nine fibres to repeat it](docs/PRIZE_SCROLLS.md#the-first-fibres-that-change-something).

![PHerc. 191 in VC3D: before, the line of the sheet leaves its layer and jumps across the gap; after one traced fibre it follows the lip of the gap](docs/figures/prize_fibre_0191.jpg)

*PHerc. 191, a prize scroll, in VC3D. Left: the sheet (orange) leaves its layer twice and jumps across the gap. Right: after one fibre (blue) it follows the lip of the gap.*

**All twelve are ready to trace in, from end to end:** open the scroll in VC3D, run `python tl_vc3d.py --page` as above, and trace where you like. Each is cut into 10 to 20 parts of 11 to 17 mm, and the one in which you click or trace is loaded in some seconds ([how](docs/INSIDE_VC3D.md#start)). Of PHerc. 268 it is the middle 9 mm. [The closed windings](docs/DATA.md#whole-prize-scrolls) of the whole ones are ready to download (14.3 m², `tifxyz` for VC3D), and once more laid flat, with lengths right to 1 or 2 %. Scroll along [PHerc. 125](https://marttibot.github.io/turnlinks-data/p0125/), [211](https://marttibot.github.io/turnlinks-data/p0211/), [1203](https://marttibot.github.io/turnlinks-data/p1203/) or [1545](https://marttibot.github.io/turnlinks-data/p1545/) in the browser, or roll them open.

## Used and checked by others

None of this was arranged with us. We found it in their repositories on 30 December 2026.

- **[PatchTies](https://github.com/mikulrai/PatchTies)** (mikulrai) ties verified patches of Scroll 1 together for the team's spiral fit, and tried our winding numbers at its 2,474 places in a full fit of 30,000 steps. Of 1,244 hand-marked pairs 82.5 % came out right instead of 75.3 % (+7.2 points, 95 % interval 3.7 to 11.2, one seed): as many as with the team's neural winding model v3 (82.5 %), and about as many as with its own counts (83.1 %). The counts by themselves, before any fit, at 7,450 hand-marked pairs: v3 is right for 6,962 of them, TurnLinks for 6,847, PatchTies for 6,739 and `sheetwalk` for 6,432 ([more](docs/RESULTS.md#in-somebody-elses-fits-of-scroll-1)).
- **[VOLUTA](https://github.com/AndreasHad04/voluta-pherc0332)** (AndreasHad) has published a table that corrects its winding numbers of PHerc. 332 from winding 44 outwards, and says that TurnLinks had measured the error before.
- **[turnfield](https://github.com/CarlQLange/vesuvius-turnfield)** (CarlQLange) is evaluated on three published windings of PHerc. 1447 that turn the wrong way round the core, as [we had found](docs/DIRECTIONS.md#published-surfaces-that-go-the-other-way). Its own check agrees, and it now gives its scores without the wrong part, too.
- **[RectoBridge](https://github.com/sqa2022/rectobridge/blob/main/FIBRES.md#choosing-a-side-from-winding-geometry)** (sqa2022) asks at places of PHerc. 139 where two unrollings part: which of two marks stays on the sheet? The team's traced fibres know the answer. Its own reading of the scan is right at 81 of 100 such places and at 40 of 57 others, our automatic windings at 81 and 47, both together at 84 and 48. (Our windings with the fibres and a witness in them: 83 and 40.)
- **[Unroll a scroll for free](https://github.com/tomfrengi1/unroll-a-scroll-for-free)** (tomfrengi1), a notebook that runs HerculeX on Kaggle's free graphics cards, has taken PHerc. 1447 off its list of scrolls whose direction is certain, because of [the same finding](docs/DIRECTIONS.md#published-surfaces-that-go-the-other-way), and says which of its scores this touches.
- **[scrollturns](https://github.com/NikhilGogu/scrollturns)** (Nikhil Gogu) measured our automatic surfaces of PHerc. 332, as of 27 December, beside seven other unrollings: 72.1 % of the points on the 51 lines that people have drawn along its sheets lie on the right winding, with its own 88.9 %. So on this scroll begin with `scrollturns`, and let TurnLinks correct it with fibres (the first table above).

## For people who trace in VC3D

- **The sheet comes to you.** Whenever you save or change a fibre, or link two, VC3D shows the sheet it belongs to under the current numbers: laid flat in the main window, as a line in the slices, and with `--dots` across your fibre in the fibre tab. Ctrl + click on a sheet in a slice shows that one, with its winding number. Your fibres are only read, and nothing in VC3D has to be changed ([what it touches](docs/INSIDE_VC3D.md#what-it-touches)).
- **It watches, you trace.** It reads the store in which VC3D keeps your fibres and links, on your disk or on the team's server (`--watch`), and changes none of them. We played the team's 3,304 fibres of five scrolls (180 m) and their links through it in about an hour (the slowest took 107 seconds; in a browser tab everything takes about 1.5 times as long): sheet switches along them fell from 822 to 4 (28 are left in the closed windings to download). So it follows its annotators; how right it is elsewhere is tested above.
- **It tells you where to trace next.** 84 % of these fibres agreed with the numbers already and changed nothing. `live --places` writes the places most in doubt as points for VC3D; [lists for 15 scrolls are ready](https://github.com/marttibot/turnlinks-data/tree/main/places).
- **It finds the sheet switches of your own unrolling.** Lay it (`tifxyz`, one surface per winding or a long strip) beside one of ours, and [`find_switches.py`](docs/USAGE.md#where-does-your-own-unrolling-switch-sheets) lists every place where the two part, as x, y, z and as points for VC3D: 52 mm of PHerc. 139 in two minutes on one core, without the scan. It also checks links: [31 of 2,736 in the public stores](docs/LINKS.md) look odd.
- **It gives surfaces back.** One sheet as `tifxyz` in a few seconds; closed windings of the whole scroll in 17 minutes for PHerc. 332 (two cores) or two hours for Scroll 1, on the surfaces of your preferred unroller where those follow the sheet better ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).
- **And the writing?** [One mark in Scroll 1](docs/RESULTS.md#with-the-marks-of-people) closes a sheet, and lines of ink run on where there was a hole. An ink network [reads rows on the corrected windings](docs/RESULTS.md#and-for-the-writing) of PHerc. 332; there it also shows where a correction of ours went wrong.

## For people who work on VC3D, villa or programs of their own

- **VC3D can lose an annotator's points** when somebody else saves into the same store while a fibre is open: in 0 of 15 trials the new point was saved, with [our fix of 64 lines](docs/VILLA.md) in 15 of 15. On the same page: a crash when a store is detached, and a benchmark script that silently drops one of its tests when it is started in a terminal.
- **An exact winding solver without a library, also for large graphs and for live use.** Since 29 December `villa` solves windings exactly with the library LEMON, for small graphs, and is built without this solver where LEMON is missing ([on a Mac and on Windows, as its build files say](docs/VILLA.md#on-a-mac-and-on-windows-vc3ds-fibre-map-is-built-without-its-solver)). [Our two headers](docs/SOLVER.md#in-the-place-of-lemon-in-villa) take the same arcs and reach the same minimum, to the last digit, on the ten million relations of PHerc. 332, in 3.4 minutes on four cores with 0.9 GB and in 5.5 minutes on one (LEMON with cost scaling: 5.5 minutes on one core, 2.1 GB; with the network simplex, which `villa` uses for small graphs, the first 2.8 million of them had no answer after half an hour). One more link afterwards takes 0.1 ms instead of a new solve.
- **The winding of any place, for your own program:** `python3 turnlinks.py at PHerc0125 places.csv` prints your list of x, y, z with [the winding of every place](docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own), for all 18 scrolls named above and their new reconstructions, within a minute on a CPU. Of 8,156 pairs of human marks in Scroll 1 it counts 91.4 % right from the scan alone, and 98.3 % where its own trust is 90 or more.
- **Rays for the spiral fit from the scan alone,** in the format of `villa`: 1.3 million for Scroll 1, [as accurate as those of the team's neural winding model](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models), which took 7 GPUs for 11 hours.

## Try it

**In the browser:** [PHerc. 332](https://marttibot.github.io/turnlinks-data/pherc0332/), [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) and [9 mm of PHerc. 1447](https://marttibot.github.io/turnlinks/pherc1447/) (2 GB of free memory). The pages save marks and `tifxyz` sheets ([help, with pictures](docs/WALKTHROUGH.md)). [Nine whole scrolls](https://marttibot.github.io/turnlinks-data/) to look at, laid flat or unrolling in 3D, and [the prize scrolls](https://github.com/marttibot/turnlinks-data/tree/main/prize) as pictures.

**On your computer** it is faster than in the browser, and takes any scroll (Linux, or Windows with WSL; Python 3.10 or newer, g++ with OpenMP; on a Mac first `brew install libomp`):

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/marttibot/turnlinks && cd turnlinks
git sparse-checkout set configs src tests web examples    # 7 MB; without this line also docs/, 260 MB of pages and pictures
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && make
python3 turnlinks.py unpack PHerc0332 https://github.com/marttibot/turnlinks-data/raw/main/PHerc0332_solved_{1,2,3}.zip
python3 turnlinks.py live PHerc0332 --vc3d                # VC3D started with --agent-bridge; or --watch project.vcobj, with a page of its own
```

This is PHerc. 332 with its solved state (283 MB), ready after 6.0 s. A store on the team's server: `--watch ssh://YOUR_USER@dl.ash2txt.org:PORT`, the address that you paste in VC3D. PHerc1451 and Scroll 1 [are available as well](docs/DATA.md#solved-scrolls). Any other scroll begins with [a slab of it](docs/USAGE.md), a few minutes of CPU time.

**On GitHub's machines, free of charge:** fork this repository, press a button, and [a whole scroll is unrolled](docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own), PHerc. 826 in 1 hour 55 minutes, PHerc. 191 in 5.3 hours.

## Limits

- **No person has traced with it yet, only AI agents.** One of them (Astra) has done so in the real VC3D: in PHerc. 332, where most of them agreed with the numbers and changed nothing (for the film we chose a place where one does), and in nine prize scrolls ([the blind test above, and eight earlier ones](docs/PRIZE_SCROLLS.md#the-first-fibres-that-change-something)). Shared stores were tested with the team's own server program (`vc_object_server`) on one computer, not on the team's live server.
- **By itself it is not the best unroller.** Without marks or a witness it switches sheets every 4 to 8 cm, and in pressed papyrus its own surfaces are up to half a sheet off. So start from the best unrolling there is, and use its surfaces (`onto`). On nine windings of the prize scroll PHerc. 125, rows of ink stood out [at fewer places than on `sheetwalk`'s](docs/RESULTS.md#and-for-the-writing) (37 against 59 of 100); we have mended the layout since then, but have not run the ink reader again.
- **We chose the settings while looking at PHerc. 332:** its lines and numbered training fibres for the defaults, the five rounds above for the last step (`onto`). The unrollings that we start from read a network that learned from cubes of this scan.
- **Where an unrolling was right already, a correction can harm.** In the five rounds, the fibres that lay mostly right before stay as they were with `scrollturns` (153 fibres, 10.1 → 10.4 %) and get worse with `VOLUTA` (77, 15.7 → 20.7 %), and so do its held patches (82.4 → 76.4 %) and those of the new `max-unroll` (86.2 → 78.7 %). On the benchmark the whole gain with `scrollturns` at the 22 held fibres is the one near the core.
- **A fibre without a winding number repairs its own sheet, not its neighbours** (the switches along others: PHerc. 332 113 → 106, MANB 144 → 147). A fibre with a number, or a count that holds all the way round, carries [across the sheets](docs/RESULTS.md#a-count-that-holds-all-the-way-round).
- **Pressed sheets, crushed zones, gaps.** 16 % of the annotators' links do not fit the numbers in the end; at half of them (in the three scrolls where we looked) two pressed sheets were detected as one. In the crushed part of Scroll 1 67 % of the pairs of human marks are counted correctly (others: 37 to 63 %). `support.tif` marks where a closed winding only bridges a gap.

[More of what goes wrong](docs/RESULTS.md#10-what-goes-wrong), and [how every setting was chosen](docs/CHOICES.md).

## How it works

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them weigh more where the fibres in the scan run on across them, and the X-ray density between two neighbours tells how many sheets lie there. Every piece gets a whole number; together they form the proven minimum of one cost, a network flow (it is the minimum that is proven, not that the numbers are true). Each fibre adds a constraint, and the flow resumes from where it was. All 138 windings of Scroll 1 take about 8 hours from the start, on two CPU cores.

The solver is [plain C++ without dependencies](docs/SOLVER.md), also for Python and WebAssembly, so it can run inside VC3D. It needs the umbilicus: published ones for PHerc. 139, 332, 1451, MANB and Scroll 1, points placed by an AI model for the others.

**Alongside the team's own tools.** [vc_wgraph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) gives the traced fibres their windings; here every detected piece of sheet gets one, and the fibres are its marks. The [spiral workspace](https://scrollprize.org/tutorial_spiral) of VC3D takes corrections into a running fit on a GPU; TurnLinks does not fit; it writes the inputs that a fit needs.

## Data and licence

[turnlinks-data](https://github.com/marttibot/turnlinks-data): the closed windings of six scrolls with traced fibres and of PHerc. 1447 (6.3 m², of which 4.6 m² on detected sheets) and of twelve whole prize scrolls (14.3 m²; PHerc. 1447 is in both) as `tifxyz` with support and trust, the number of every piece of sheet, solved states, and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

[Results](docs/RESULTS.md) · [all programs](docs/OTHERS.md) · [walkthrough](docs/WALKTHROUGH.md) · [usage](docs/USAGE.md) · [method](docs/METHOD.md) · [choices](docs/CHOICES.md) · [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written by an AI, Claude, under the direction of the author. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc. 139, 332, 1451, MANB and Scroll 1 come from data under CC BY-NC 4.0.
