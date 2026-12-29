# TurnLinks

**Live, whole-scroll repair of sheet switches while you trace fibres in VC3D.**

Automatic unrollers now cover whole scrolls, but even the best still slip onto the neighbouring layer of papyrus, a **sheet switch**, every 10 to 50 cm. In Scroll 1 that is about once in every wrap, and from there on the text comes from another place. Repairing it has meant a new fit on a GPU.

TurnLinks is the step after the unroller. It gives every detected piece of papyrus its **winding** (which wrap of the scroll it lies on), takes in each fibre as an annotator saves it, and solves the whole scroll again: the exact minimum of its cost, on one CPU core or in a browser tab. Half of the fibres take less than 0.4 seconds, the slowest took 107. A fibre closes the sheet that it follows. With its winding number it also puts back a wrap that the count had lost, all the way round.

**Try it in two minutes, nothing to install:** [the whole of PHerc. 332](https://marttibot.github.io/turnlinks-data/pherc0332/) (45 MB: click a sheet, or drop a fibre that VC3D has exported) or [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) (66 MB: press **7**, then **T**, and a torn sheet closes).

![The same papyrus in two published unrollings and after TurnLinks: a cut across the scan, and the sheet laid flat](docs/figures/hero.jpg)

*PHerc. 332. Top: a cut across the scan. One winding of each unrolling is orange, the dots are a fibre that a person has traced. Below: 5 cm of this winding laid flat, the fibre between the two lines, red where the unrolling has it on another winding. Both programs jump to the next sheet, and the flat papyrus tears there, the black gap in the middle. After TurnLinks it is closed. TurnLinks was not given this fibre, only others. (The team's fit FR20, which was given it, follows it.)*

**Does it hold where it was given nothing?** On PHerc. 332 we held back a fifth of the team's 172 numbered training fibres, corrected three published unrollings with the rest, and did this five times, each time from the start:

![Every held-back fibre on the unrolled scroll, before and after TurnLinks](docs/figures/held_back.png)

| | held-back points on a wrong winding | after TurnLinks | fibres that lie mostly on a wrong winding |
|---|---:|---:|---:|
| [`scrollturns`](https://github.com/NikhilGogu/scrollturns) | 18.9 % | **12.2 %** | 19 → **2** of 172 |
| [`max-unroll`](https://github.com/SuperOptimizer/max-public) | 64.9 % | **21.5 %** | 109 → **18** |
| [`VOLUTA` 1.1](https://github.com/AndreasHad04/voluta-pherc0332) | 61.7 % | **30.1 %** | 95 → **37** |
| *the team's fit FR20, which was given all 172* | *17.6 %* | | *17* |

*The gain, with 95 % intervals from drawing the fibres anew: 3.6 to 10.2, 38.0 to 48.7 and 25.4 to 37.7 points.*

**In the team's own spiral fit.** We gave the team's own fitter, with its present recipe, inputs and scorer, what `scrollturns` offers for a fit as well: as released, and corrected by TurnLinks. [The plan](docs/FIT.md) was online before any of these scores.

| inputs of the fit (two seeds) | held fibres: points on a wrong winding | lines within ½ winding | within ¼ | patches: area on one winding | may it replace the first? |
|---|---:|---:|---:|---:|---|
| the team's inputs, its present recipe | 17.6, 17.3 % | 87.9, 88.0 % | 59.8, 60.0 % | 75.5, 75.9 % |  |
| + rays and patches of `scrollturns` | 13.7, 13.2 % | 92.2, 92.2 % | 68.2, 68.4 % | 74.8, 74.7 % | INCONCLUSIVE |
| + rays, patches and winding numbers of `scrollturns` | 16.7, 16.8 % | 92.7, 92.7 % | 69.9, 69.9 % | 76.4, 76.5 % | NOT PROMOTED |
| **+ the same three, corrected by TurnLinks** | **13.3, 13.1 %** | **92.7, 92.8 %** | **69.8, 70.0 %** | **77.0, 77.2 %** | **PROMOTE** |
| *FR20, the team's best published fit* | *18.0, 17.3 %* | *88.0, 88.0 %* | *60.0, 60.0 %* | *74.9, 75.4 %* |  |

*The last column is the word of `promote.py`, the team's program that decides whether a new fit may replace an old one. Only the row of TurnLinks passes. (Against FR20 it passes, too, and so does the second row.)*

Most of the gain is the work of `scrollturns`. Its winding numbers as released cost the fit a held-back fibre near the core, where `scrollturns` counts a winding too many: 81 % of the fibre's points are wrong instead of 11, and 7 after the correction. The last three rows lie close together, and among themselves `promote.py` lets none replace another. [Every run, fibre by fibre](docs/RESULTS.md#in-the-teams-own-spiral-fit), and [how to do it again](fit/README.md).

## For people who trace in VC3D

![VC3D on the left, the page on the right: a new fibre comes in, 1,902 pieces of sheet get another number, and a gap in the winding closes in part](docs/figures/vc3d_live.webp)

*Real VC3D on Windows (left), the page of PHerc. 332 (right). A fibre of 1 cm is exported, the page follows the file: 408 ms of solving later 1,902 pieces of sheet have another number, and part of a gap in winding 61 closes (blue). Traced and filmed by an AI agent, at a place where we knew that a fibre changes something.*

- **It watches, you trace.** `live --watch project.vcobj` reads the store in which VC3D keeps your fibres and links, on your disk or on the team's server, and never writes to it. We played the team's 3,304 fibres of five scrolls (180 m) and their links through it in 61 minutes: sheet switches along them fell from 822 to 4. So it follows its annotators; how right it is elsewhere, the test above asks.
- **It tells you where to trace next.** 84 % of these fibres agreed with the numbers already and changed nothing. `live --places` writes the places most in doubt as points for VC3D; [five scrolls are ready](https://github.com/marttibot/turnlinks-data/tree/main/places).
- **It checks links.** [31 of 2,736 links in the public stores](docs/LINKS.md) look odd, 18 of them with a picture of the scan.
- **It gives surfaces back.** One sheet as `tifxyz` in a second or a few; closed windings of the whole scroll in 17 minutes for PHerc. 332 (two cores), two hours for Scroll 1, on the surfaces of your favourite unroller where that runs better in the sheet ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).

**What one mark can do for the writing** (Scroll 1, the team's own mark and ink prediction):

![One sheet of Scroll 1 laid flat, before and after one mark: lines of writing appear where the sheet was torn](docs/figures/live_before_after.jpg)

*Above: the sheet by the numbers without any mark. Below: after one mark (yellow) 208,942 pieces of sheet have another number, and lines of writing run on where there was a hole. A technical test of the unrolling, without any reading of the text.*

## On the team's benchmark of PHerc. 332

The [benchmark](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md) by which the team measures its fits: 22 fibres, 51 lines and 597 patches that nobody was given. TurnLinks got the 244 training fibres of these fits, 172 of them with their winding number.

| | held fibres: points on a wrong winding | lines within ½ winding | within ¼ | patches: area on one winding |
|---|---:|---:|---:|---:|
| `max-unroll` | 49.8 % | 86.2 % | 70.8 % | 78.3 % |
| + TurnLinks | **21.0 %** | **93.3 %** | **75.8 %** | **82.1 %** |
| `scrollturns` | 15.6 % | 91.3 % | 74.8 % | 80.9 % |
| + TurnLinks | **11.5 %** | **93.1 %** | **75.5 %** | **82.4 %** |
| FR20, the team's best published fit | 17.7 % | 88.0 % | 60.0 % | 75.1 % |

The correction alone, 25 minutes on two CPU cores, goes further here than the team's fitter with the same corrected inputs, two hours on an RTX 5090 (asked in the same way: 21.6, 89.2, 64.3 and 81.5 %). [All unrollings, how it is asked, and what we had measured wrongly at first](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling).

## Try it

**In the browser**

- [The whole of PHerc. 332](https://marttibot.github.io/turnlinks-data/pherc0332/), 1.4 million pieces of sheet: save marks and `tifxyz` sheets, and in Chrome and Edge let the page follow the file that VC3D exports. [Five minutes of help, with pictures](docs/WALKTHROUGH.md).
- [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) needs 2 GB of free memory. **T** takes the torn part over from the team's July segments, **Z** takes it back.
- [Five whole scrolls](https://marttibot.github.io/turnlinks-data/), laid flat or unrolling in 3D.

**Beside VC3D on your computer** (Linux, or Windows with WSL; Python 3.10 or newer, g++ with OpenMP; on a Mac first `brew install libomp`):

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/marttibot/turnlinks && cd turnlinks
git sparse-checkout set configs src tests web examples    # 7 MB; without this line also docs/, 200 MB of pages and pictures
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && make
python3 turnlinks.py unpack PHerc0332 https://github.com/marttibot/turnlinks-data/raw/main/PHerc0332_solved_{1,2,3}.zip
python3 turnlinks.py live PHerc0332 --watch project.vcobj
```

This is PHerc. 332 with its solved state (283 MB), ready after 6.0 s. A store on the team's server: `--watch ssh://YOUR_USER@dl.ash2txt.org:PORT`, the address that you paste in VC3D. PHerc1451 and Scroll 1 [are there, too](docs/DATA.md#solved-scrolls). A new scroll begins with a slab, 6 minutes of CPU time for this one:

```
python3 turnlinks.py run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
python3 turnlinks.py live out/slab
```

Whole scrolls, containers and all options: [docs/USAGE.md](docs/USAGE.md). `make test` tests everything on small artificial scrolls.

## Limits

- **No annotator but an AI has used it yet.** An AI agent (Astra) has traced eight fibres in the real VC3D and exported them, the page has taken them in, and a sheet saved from the page opens in VC3D. Seven agreed with the numbers, the eighth is the one above. A store on the team's server is tried only with a stand-in.
- **By itself it is not the best unroller.** Without marks or another unrolling as a witness it switches sheets every 4 to 8 cm, and its own surfaces, which rest on the older `m7` prediction, run up to half a sheet beside the right place in pressed papyrus. So begin with the best unrolling there is, and take its surfaces (`onto`).
- **PHerc. 332 was in view while we built this.** The settings for this scroll were chosen with its lines and numbered training fibres in view, the last step (`onto`) on 29 December by the five rounds above, and the unrollings that we start from read a network that learned from cubes of this scan.
- **Where an unrolling was right already, there is nothing to gain, and something to lose.** The 153 other fibres of the five rounds stay as they are with `scrollturns` (10.1 → 10.4 %) and get worse with `VOLUTA` (15.7 → 20.7 %), and so do its held patches (82.4 → 76.4 %). On the benchmark the whole gain with `scrollturns` at the 22 held fibres comes from one of them (the others: 11.6 → 11.7 %).
- **A fibre without a winding number mends its own sheet, not its neighbours.** Holding back every second one hardly changes the switches along the others (PHerc. 332: 113 → 106, MANB: 144 → 147). A fibre with a number, or a count that holds all the way round, carries [across the sheets](docs/RESULTS.md#a-count-that-holds-all-the-way-round).
- **Links, crushed zones, gaps.** 16 % of the annotators' links do not fit the numbers in the end. In the three scrolls where we looked, two sheets are pressed together at half of them and only one was detected. In the crushed part of Scroll 1 (46 % of its area) 67 % of the pairs of people's marks are counted rightly (other unrollings: 37 to 63 %). Closed windings bridge the 30 % of Scroll 1 where no sheet was detected; `support.tif` marks these places.

[More of what goes wrong](docs/RESULTS.md#10-what-goes-wrong), and [how every setting was chosen](docs/CHOICES.md).

## How it works

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them weigh more where the fibres in the scan run on across them, and the X-ray density between two neighbours tells how many sheets lie there. Every piece gets a whole number; together they are the proven minimum of one cost, a network flow (the minimum is proven, not the truth of the numbers). A fibre or a count is one more relation, and the flow goes on from where it was, so the time depends on how far the change reaches. All 138 windings of Scroll 1 take about 8 hours from the start, on two CPU cores.

The solver is [one C++ header without dependencies](docs/SOLVER.md), also for Python and WebAssembly, so it can run inside VC3D. It needs the umbilicus: published ones for PHerc. 139, 332, 1451, MANB and Scroll 1, points placed by an AI model for the other scrolls.

**Without marks and without a GPU** `turnlinks.py fit-inputs` also writes winding constraints for the spiral fit from the scan alone, in the formats of `villa`: the 1.3 million rays of Scroll 1 are as right as those of the team's neural winding model (84 and 84 % between marks two or more sheets apart), which took 7 GPUs for 11 hours; here 90 seconds after the run. After a new fibre all rays of PHerc. 332 are renewed in 6 seconds. [More](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models).

**Beside the team's own tools.** [vc_wgraph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) gives the traced fibres their windings; here every detected piece of sheet gets one, and the fibres are its marks. The [spiral workspace](https://scrollprize.org/tutorial_spiral) of VC3D takes corrections into a running fit on a GPU; TurnLinks does not fit, it writes what the fit asks for.

## Data and licence

[turnlinks-data](https://github.com/marttibot/turnlinks-data): the closed windings of six scrolls (5.6 m², of which 4.2 m² on detected sheets) as `tifxyz` with support and trust, the number of every piece of sheet, solved states, and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

[Results](docs/RESULTS.md) · [all programs](docs/OTHERS.md) · [walkthrough](docs/WALKTHROUGH.md) · [usage](docs/USAGE.md) · [method](docs/METHOD.md) · [choices](docs/CHOICES.md) · [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written by an AI, Claude, under the direction of the author. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc. 139, 332, 1451, MANB and Scroll 1 come from data under CC BY-NC 4.0.
