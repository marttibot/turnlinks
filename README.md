# TurnLinks

**Trace a fibre, and the unrolled scroll is mended along it, within seconds.**

Several programs unroll whole scrolls now. Without marks of people even the best of them switch to another sheet every 10 to 50 cm along the fibres that people trace. TurnLinks is the step after them. It gives every piece of sheet in a scroll its winding number, and can begin with an unrolling that somebody else has published. Then somebody traces a fibre in VC3D, or clicks on a sheet in the browser, and the whole scroll is solved again with this mark in it: exactly, on one CPU core or in a tab of the browser. Half of the fibres take less than 0.4 seconds, the slowest took 107. The sheet that one looks at is mended at once. Closed windings of the whole scroll for VC3D (tifxyz) then take 17 minutes for PHerc0332 on two cores, two hours for Scroll 1.

![One sheet of Scroll 1, laid flat before and after one mark](docs/figures/live_before_after.jpg)<br>
*A sheet of Scroll 1 before and after one mark, 1 cm long (yellow): a patch that people have verified. What closes the holes had been detected before, but carried the numbers of other windings. Is the change right? 452 other verified patches lie where numbers changed, and 92.2 instead of 88.3 % of their area is now on one winding. At the right a smaller hole has opened. This is one of the heaviest marks; [most change little](docs/RESULTS.md#with-the-marks-of-people).*

## On the team's own benchmark

The team measures its spiral fits of PHerc0332 [on fibres, lines and patches that the fits have not been given](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md). We took two unrollings of this scroll that others made in December without any annotation, [max-unroll](https://github.com/SuperOptimizer/max-public) by SuperOptimizer and [scrollturns](https://github.com/NikhilGogu/scrollturns) by Nikhil Gogu, and gave TurnLinks 244 of the traced fibres that the team trains its fits with, 172 of them with the number of their winding:

| | 22 held fibres: points on a wrong winding, mean of the fibres | 51 lines: points within half a winding | ... within a quarter | held patches: area on one winding |
|---|---|---|---|---|
| max-unroll | 50.0&nbsp;% | 84.4&nbsp;% | 68.7&nbsp;% | 78.6&nbsp;% |
| **max-unroll, corrected in TurnLinks** | **24.2&nbsp;%** | **92.5&nbsp;%** | **74.7&nbsp;%** | **80.7&nbsp;%** |
| scrollturns | 15.6&nbsp;% | 91.3&nbsp;% | 74.8&nbsp;% | 80.9&nbsp;% |
| **scrollturns, corrected in TurnLinks** | **11.7&nbsp;%** | **93.1&nbsp;%** | **75.4&nbsp;%** | **82.2&nbsp;%** |
| FR20, the team's best published fit, by its own account | 17.7&nbsp;% | 88.0&nbsp;% | 60.0&nbsp;% | 75.1&nbsp;% |

What gets better is the count, and holes are closed. max-unroll had lost windings: 15 of the 22 fibres are better afterwards, 3 worse. scrollturns had lost none, and was ahead of all eleven fits in the team's list before, in all four questions; there the gain comes from one of the 22 (the others: 11.6 % before, 12.0 % after). 22 fibres are few. So we made this correction five times more, each time from the start and with another fifth of the training fibres held back. **Of these 172 fibres 19 lay mostly on a wrong winding before, and 3 after.** (In FR20, which was given all of them, it is 17.) The others lose a little, from 10.1 to 11.6 % of their points on a wrong winding; all 172 together go from 18.9 to 13.8 % (FR20 17.6). Begun with VOLUTA the held fibres go from 58.8 to 42.0 %, the patches from 88.2 to 81.7 %.

![Every fibre that was held back, before and after the correction](docs/figures/held_fibres.png)<br>
*Every fibre that was held back: the share of its points on a wrong winding, before and after the correction. The nearest given fibre on the same winding is 6 mm away in the median.*

*A place without a surface counts as wrong here; on the lines max-unroll has none at 10 % of the points, scrollturns at 3 %. Where they have one, the corrected windings are not better on the lines but up to 1.3 points worse. Both unrollings read a network that the team published after FR20. It learned from cubes of this scan, and some of these fibres may have been among them. The team's program asks the model of a fit, ours the surfaces of any unrolling; for FR20 ours finds 20.6, 87.0, 57.9 and 78.9&nbsp;%. The winding volume of scrollturns, which it makes on a graphics card, is better on the lines than any surfaces: 94.4 and 83.1 %, by its author. On the patches VOLUTA, sheetwalk and TurnLinks by itself lead, with 88 to 91 %. [All unrollings, how it is asked, and what we had measured wrongly at first](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling).*

## With the fibres of the annotators

A fibre stays on one sheet. Where the winding number under it changes all the same, the unrolling has switched sheets. We gave TurnLinks the 3,304 fibres that the team's annotators have traced in five scrolls, 180 m, and the links between them, one after the other, as while somebody traces. **Sheet switches along them: 822 before, 4 after**, in 61 minutes of computing on one CPU core (each scroll begun with another unrolling as its witness). In the closed windings that one can download there are 28. Beside the surfaces of others, in metres of fibre for one sheet switch:

| | the best other unrolling, no marks of people | the team's fit, with marks | **TurnLinks, with the fibres** |
|---|---|---|---|
| PHerc. 332 | 0.50 m (scrollturns) | 0.99 m (FR20) | **4.1 m** |
| PHerc. 139 | 0.13 m (VOLUTA) |  | **3.6 m** |
| PHerc. 1451 | 0.12 m (VOLUTA) |  | **3.9 m** |
| PHerc. MANB | 0.11 m (sheetwalk) |  | **5.2 m** |
| Scroll 1 | 0.10 m (scrollturns) | 0.22 m (September 2026) | **4.6 m** |

*Counted where a numbered piece of sheet lies under the fibre, six tenths of its length. The fibres were given to TurnLinks: so the last column says that it follows the annotators, not how right it is elsewhere (next section). FR20 was made with about 280 of the team's traced fibres, the team's fit of Scroll 1 with the lines and patches of people. With these alone, without the fibres, TurnLinks is level with it there: 0.23 m. By itself, without marks, TurnLinks switches sheets more often than the best other unrollings, every 4 to 8 cm. So it begins with one of them, in Scroll 1 with four (the closed windings of PHerc. MANB come from a run without any). In PHerc. 332 the closed windings lie on the surfaces of scrollturns, and the team's winding numbers went in, too. [Every scroll, every program](docs/RESULTS.md#fibres-that-people-trace).*

[![The whole of PHerc. MANB as one sheet, and what each traced fibre changes in it](docs/figures/manb_fibres.webp)](docs/figures/manb_fibres.jpg)<br>
*PHerc. MANB as one sheet, and its 421 fibres (yellow) in the order in which they were traced. Orange: this papyrus lies one winding further out than before the first fibre. Blue: one further in.*

And asked at every half millimetre, whether a piece of sheet was detected there or not: along the 1,892 fibres that go round these scrolls, 102 m, the closed windings have them on another winding on 1.8 % of the way, the best other results (the team's fits, VOLUTA and sheetwalk; of these only FR20 had fibres) on 6.8 %.

![Three unrollings of PHerc. 1451 along one traced fibre](docs/figures/along_fibre_1451.jpg)<br>
*PHerc. 1451: 12 cm of papyrus along the longest fibre that somebody has traced round it, laid flat on the closed windings of three programs. The fibre runs between the two lines. Red: there the program has it on another winding. TurnLinks was given this fibre, the two others no marks. [The same for all five scrolls, and cuts through the scan at places set by a rule](docs/RESULTS.md#1-side-by-side), also where our windings lose the fibre.*

**For the annotators:** [31 of the 2,736 links in your stores that may be worth a second look](docs/LINKS.md), with place and reason, 18 of them with a picture of the scan. And [where to trace next](docs/RESULTS.md#which-fibre-first): 77 % of the fibres traced in PHerc0332 and PHercMANB agreed with the numbers and changed nothing, so `live --places` lists where the numbers are most in doubt ([ready for five scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places)).

## Where nobody has set a mark

| given | asked | before | after |
|---|---|---|---|
| PHerc0332, from the scan alone: the team's training fibres, with their numbers | the 22 fibres that the team holds back: points with the right number, at the detected pieces of sheet | 73&nbsp;% | **89&nbsp;%** (FR20: 87&nbsp;%) |
| Scroll 1: every second hand-counted line and verified patch | the other large patches: area on one winding | 80.3&nbsp;% | **87.7&nbsp;%** |
| the same, begun with the four other unrollings of Scroll 1 | the same | 86.8&nbsp;% | **88.5&nbsp;%** |
| every second traced fibre of PHercMANB, and of PHerc0332 | the other fibres: sheet switches along them | 144, 113 | 147, 106 |

So a fibre mends its own sheet. Beside it the numbers can change, too, but on the whole they [get no better](docs/RESULTS.md#do-fibres-help-beside-themselves). A count carries further: where a winding is missing all the way round, one mark puts it back over [centimetres of the height](docs/RESULTS.md#a-count-that-holds-all-the-way-round). Marks can also do harm: in the third row the count between two far marks got worse, from 93.7 to 91.8 % ([why](docs/RESULTS.md#several-unrollings-in-one-solve)).

## Winding constraints for the spiral fit

The team looks for ways to make [winding constraints](https://scrollprize.org/open_problems/winding_annotations) for whole scrolls: accurate, or with a measure of how sure they are, fast, and easy to verify. `turnlinks.py fit-inputs` writes them from the numbers of a scroll, in the formats of the fit: rays, relative windings, patches that lie on one winding, and the outer shell.

- **How right?** Scroll 1 from the scan alone, at marks of people that were not given: its rays count rightly between 84 % of the marks that lie two or more sheets apart, those of the team's neural model between 84 % ([all distances](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models)). In the closed windings the step from one marked sheet to the next is right in 99 % where `trust.tif` says 90 or more, and in 97 % on all detected sheets ([where to trust them](docs/RESULTS.md#where-to-trust-it)). In pressed PHerc0332 all rays are worse: ours are right in 49 %, with the team's training fibres in them in 51 %, those of the team's newer model in 27 %, at the same marks.
- **How fast?** The neural model took 7 GPUs for 11 hours for the rays of Scroll 1. TurnLinks takes less than 8 hours on two CPU cores for the numbers of the scroll, and then 90 seconds for 1.3 million rays. After a new fibre in PHerc0332 all rays of the scroll take 6 seconds.
- **Ready for a test.** [The inputs for a fit of PHerc0332](docs/DATA.md), from the run in the first table above that began with scrollturns. Nothing of what the team holds back went in, so a fit that is made with them can be scored on its benchmark. (Our settings for this scroll had been chosen with its marks in view.) That test runs since 29 December: [what is compared](docs/FIT.md), written down before the first score.

## Try it, nothing to install

- **[18 mm of Scroll 1, with its writing](https://marttibot.github.io/turnlinks-data/scroll1_slab/)** (66 MB, 2 GB of free memory). Press **7**, then **T**: this takes a part of a torn sheet over from the team's segments of July, and two lines of writing run on. **Z** takes it back.
- **[A whole scroll, PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/)** (45 MB). Click on sheets, or drop a fibre onto the page that you have exported from VC3D. In Chrome and Edge the page then follows this file. Marks and sheets can be saved for VC3D. [Five minutes of help, with pictures](docs/WALKTHROUGH.md).
- **[Five whole scrolls](https://marttibot.github.io/turnlinks-data/)**, rolled up or open, each sheet to scroll along.
- **Beside VC3D**, on your computer: `live --watch` follows the object store in which VC3D keeps what people trace, on your disk or on the team's server. It only reads it.

[![Five whole scrolls open](docs/figures/five_open.webp)](https://marttibot.github.io/turnlinks-data/)<br>
*The five scrolls, each winding with the shape that it has in the scan; filmed before the fibres went in. Writing on Scroll 1: the team's public 3D ink prediction.*

[![Fibres are saved in the store of VC3D, and the numbers of the whole scroll follow](docs/figures/fibres.webp)](docs/USAGE.md#one-after-the-other-live)<br>
*PHerc0332, 31 seconds. Two fibres of the team's annotators are saved again, in a copy of their store. The first one closes the holes of its sheet, the second one moves the outer windings over half of the way round. Nobody touches the page meanwhile.*

## What does not work yet

- **No person but us has worked with it, and we have run neither VC3D nor the spiral fit** with our files. What the two ask for we took from their source and their documentation; a store on a server is tried with a stand-in.
- **Surfaces of our own** rest on an older surface prediction, and in pressed papyrus they run up to half a sheet beside the right place: with the same numbers 25.5 instead of 11.7 % in the first column of the first table. So where another unrolling runs better inside its sheets, take its surfaces ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).
- **Links between fibres** go in as marks, too, but in the end 16 % of them do not fit the numbers, no fewer than before (14 %). The annotators are right there: at half of them two sheets are pressed together, and only one was detected.
- **Crushed sheets.** In the crushed part of Scroll 1, 46 % of its area, only 67 % of the pairs of people's marks are counted rightly (in the other unrollings 37 to 63 %).
- **Closed windings also go on where no sheet was detected**, on 30 % of the area of Scroll 1. `support.tif` marks these places.
- The marks in these tables were not out of sight while the program was written: [what was chosen how](docs/CHOICES.md). [More of what goes wrong](docs/RESULTS.md#10-what-goes-wrong).

## Quick start

Linux (or Windows with WSL), Python 3.10 or newer, g++ with OpenMP. On a Mac first `brew install libomp`.

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && make
python3 turnlinks.py unpack PHerc0332 https://github.com/marttibot/turnlinks-data/raw/main/PHerc0332_solved_{1,2,3}.zip
python3 turnlinks.py live PHerc0332
```

This is PHerc0332 with its solved state (283 MB). The page is ready after 6.0 s. PHerc1451 and Scroll 1 [are there, too](docs/DATA.md#solved-scrolls). Beside VC3D add `--watch project.vcobj`, or the address of a store on a server that you paste in VC3D: `--watch ssh://YOUR_USER@dl.ash2txt.org:PORT`. Then every fibre and every link goes in as soon as VC3D has saved it.

A scroll of your own: begin with a slab, 6 minutes of CPU time for this one. Whole scrolls, containers and all options: [docs/USAGE.md](docs/USAGE.md). `make test` tests everything on small artificial scrolls.

```
python3 turnlinks.py run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
python3 turnlinks.py live out/slab
```

## How it works

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them count more if the fibres in the scan run on across them, and the papyrus between two neighbours tells how many sheets lie there, because X-ray density adds up. Every piece gets a whole number, and these numbers are the exact minimum of one cost, a network flow. (The minimum is proven, not the truth of the numbers.) For a mark the flow goes on from where it was: so the time depends on how far the change reaches. Then a closed surface is laid through every winding. The whole of Scroll 1, 138 windings, takes less than 8 hours on two CPU cores, without any annotation.

It needs the umbilicus: a published one for PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4; for the other scrolls an AI model placed its points by eye. The solver is [one C++ header](docs/SOLVER.md) without dependencies, also for Python and WebAssembly, so it could work inside VC3D or another program. More in [docs/METHOD.md](docs/METHOD.md).

**And the team's own tools?** The [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) gives the traced fibres their windings; in TurnLinks every detected piece of sheet has a number, and the fibres are its marks. The [spiral workspace](https://scrollprize.org/tutorial_spiral) of VC3D takes corrections into a running fit, on a GPU; TurnLinks does not fit, it writes [what the fit asks for](#winding-constraints-for-the-spiral-fit).

## Data and licence

[The closed windings of six scrolls](https://github.com/marttibot/turnlinks-data), 5.6 m² of surface, 4.2 m² of it on detected sheets: tifxyz for VC3D, with the number of every piece of sheet, trust, solved states and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

[Results](docs/RESULTS.md), [all programs](docs/OTHERS.md), [step by step with pictures](docs/WALKTHROUGH.md), [running it](docs/USAGE.md), [method](docs/METHOD.md), [how the settings were chosen](docs/CHOICES.md), [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written by an AI, Claude, under the direction of the author. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4 come from data under CC BY-NC 4.0.
