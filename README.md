# TurnLinks

**Trace a fibre, and see at once what it changes in the whole scroll.** TurnLinks gives every piece of sheet in a scroll its winding number, and keeps the solution at hand. It can begin with an unrolling that somebody else has published. When somebody then traces a fibre in VC3D, or clicks on a sheet in the browser, the whole scroll is solved again with this mark in it, exactly, and the unrolling comes back corrected. Half of the fibres take less than 0.4 seconds, the slowest took 107. The page goes there and shows the sheet before and after. One CPU core or a tab of the browser, no GPU. That marks change the exact solution of a whole scroll while one looks on, we have not seen elsewhere.

**On the team's own benchmark the result is ahead of all eleven fits in the team's list, in all four questions.** The team measures its spiral fits of PHerc0332 [on lines, patches and fibres that the fits have not been given](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/README.md). We gave TurnLinks an automatic unrolling of this scroll, [scrollturns](https://github.com/NikhilGogu/scrollturns), and the 231 fibres with which the team trains its fits:

| | f025 | f05 | held patches | held fibre off (lower is better) |
|---|---|---|---|---|
| FR20, the team's best published fit, by the team's own account | 60.0&nbsp;% | 88.0&nbsp;% | 75.1&nbsp;% | 17.7&nbsp;% |
| scrollturns | 70.0&nbsp;% | 87.0&nbsp;% | 76.4&nbsp;% | 19.5&nbsp;% |
| **scrollturns, corrected in TurnLinks with these fibres** | **75.4&nbsp;%** | **93.1&nbsp;%** | **82.0&nbsp;%** | **11.9&nbsp;%** |

*Within a quarter and half a winding along 51 lines; area of 597 patches on one winding; points of 22 fibres on a wrong winding. The team's program asks the model of a fit, ours the surfaces of any unrolling; for FR20 it finds 57.3, 85.9, 77.7 and 21.0&nbsp;%. On two CPU cores the fibres took two and a half minutes, the surfaces twenty. [All unrollings, and how it is asked](docs/RESULTS.md#the-teams-benchmark-for-every-unrolling).*

![Cuts through the scan at three fibres that the team holds back](docs/figures/onto.jpg)<br>
*The scan of PHerc0332 at the middle of the three longest fibres that the team holds back (ring). Red: the winding that should carry the fibre, by the team's number. In the second row scrollturns has it on the sheet below, and TurnLinks changes over to the right one.*

**For the team's annotators:** [31 of the 2,736 links in your stores that may be worth a second look](docs/LINKS.md), with place, picture and reason.

[![The whole of PHerc. MANB as one sheet, and what each traced fibre changes in it](docs/figures/manb_fibres.webp)](docs/figures/manb_fibres.jpg)<br>
*PHerc. MANB as one sheet, and the 421 fibres (yellow) that the team's annotators have traced in it, in the order in which they were traced. Orange: this papyrus lies one winding further out than before the first fibre. Blue: one further in. (Changes, not proven corrections.) Sheet switches along the fibres: 144 before the first of them, 0 after the last. 10 minutes of computing on one CPU core, begun without any other unrolling. ([The last picture, large](docs/figures/manb_fibres.jpg).)*

## What the fibres of the annotators have brought

A fibre stays on one sheet. Where the winding number under it changes all the same, the unrolling has switched sheets. We gave TurnLinks the 3,304 fibres that the team's annotators have traced in five scrolls, 180 m, and the links between them, one after the other, as while somebody traces. **Sheet switches along them: 822 before, 4 after.** This took 61 minutes of computing in all, on one CPU core. In metres of fibre for one sheet switch (counted where the fibre lies on a numbered piece of sheet, six tenths of its length):

| | no marks of people: best other unrolling | no marks: TurnLinks with it as a witness | with marks: the team's fit | with marks: **TurnLinks** |
|---|---|---|---|---|
| PHerc. 332 | 0.50 m (scrollturns) | 0.38 m | 0.99 m (FR20) | **none in 9.1 m** |
| PHerc. 139 | 0.13 m (VOLUTA) | 0.11 m |  | **none in 36.1 m** |
| PHerc. 1451 | 0.12 m (VOLUTA) | 0.10 m |  | **none in 19.0 m** |
| PHerc. MANB | 0.11 m (sheetwalk) | 0.10 m |  | **none in 10.3 m** |
| Scroll 1 | 0.10 m (scrollturns) | 0.06 m | 0.22 m (September 2026) | **10.3 m** |

By itself TurnLinks switches sheets more often than any of these, every 4 to 8 cm. So it can hear another unrolling as a witness, and then comes closer to it (second column; in Scroll 1 it heard four). The last column begins there. TurnLinks is made for this step: the marks.

*Not all had the same: FR20 was made with 303 traced fibres, and the team's fit of Scroll 1 with the lines and patches of people. TurnLinks had these, too (with them alone: 0.23 m), and then the fibres. They were given, so the last column says that the numbers follow the annotators, and not [how right they are elsewhere](#what-marks-bring-where-nobody-has-set-one). [Every scroll, every program](docs/RESULTS.md#fibres-that-people-trace).*

![12 cm of papyrus along a traced fibre, on the closed windings of two programs in each scroll](docs/figures/along_fibres.jpg)<br>
*The same in the closed windings that one can download: the papyrus along the middle 12 cm of the longest fibre that somebody has traced round each scroll, on the windings of the best other unrolling and on `PHerc..._best`. Yellow: this winding follows the fibre. Red: there the program has the fibre on another winding. In PHerc. MANB our closed windings lose it where the sheet folds back on itself. The same along all 1,325 fibres that go round these four scrolls, 63 m: `PHerc..._best`, which was given them, leaves them on 2.0 % of the way (and has no surface on 1.0 %), the best other unrollings on 8.8 % (and 2.1 %). [Every scroll, more programs](docs/RESULTS.md#1-side-by-side).*

[![Five whole scrolls open](docs/figures/five_open.webp)](https://marttibot.github.io/turnlinks-data/)<br>
*These five scrolls, each winding with the shape that it has in the scan. [Open them yourself, or scroll along each sheet](https://marttibot.github.io/turnlinks-data/). Writing on Scroll 1: the team's public 3D ink prediction.*

## Try it, nothing to install

- **[18 mm of Scroll 1, with its writing](https://marttibot.github.io/turnlinks-data/scroll1_slab/)** (66 MB, 2 GB of free memory). Press **7**, then **T**: this takes a part of a torn sheet over from the team's segments of July. Then 72 instead of 54 % of the sheet are there, two lines of writing run on, and 192,599 pieces of sheet have another number. (Of the patches that people have verified there, 92.8 instead of 90.8 % of the area lies on one winding.) **Z** takes it back.
- **[A whole scroll, PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/)** (45 MB). Click on sheets, or drop a fibre onto the page that you have exported from VC3D. In Chrome and Edge the page then follows this file: export again, and what is new comes in by itself. Marks and sheets can be saved for VC3D. [Five minutes of help, with pictures](docs/WALKTHROUGH.md).
- **Beside VC3D**, on your computer: `live --watch` follows the object store in which VC3D keeps what people trace, on your disk or on the team's server. It only reads it. [How to start it](#quick-start).

[![Fibres are saved in the store of VC3D, and the numbers of the whole scroll follow](docs/figures/fibres.webp)](docs/USAGE.md#one-after-the-other-live)<br>
*PHerc0332, 31 seconds. Two fibres of the team's annotators are saved again, in a copy of their store. The first one closes the holes of its sheet, the second one moves the outer windings over half of the way round. Nobody touches the page meanwhile.*

## What marks bring where nobody has set one

Asked only at marks that TurnLinks was **not** given:

| given | asked | before | after |
|---|---|---|---|
| PHerc0332: the fibres that the team uses for training (231, 160 of them with the number of their winding) | the 22 fibres that the team holds back to test its fits: points with the right number | 73&nbsp;% | **89&nbsp;%** |
| the same, with [scrollturns](https://github.com/NikhilGogu/scrollturns) as a witness (by itself 93 %) | | 92&nbsp;% | **96&nbsp;%** |
| every second hand-counted line and verified patch of Scroll 1 | the other large patches: area on one winding | 80.3&nbsp;% | **87.7&nbsp;%** |
| | the other lines: pairs of marks with the right number of windings between them | 92.6&nbsp;% | 93.2&nbsp;% |
| every second traced fibre of PHercMANB, and of PHerc0332 | the other fibres: sheet switches along them | 144, 113 | 147, 106 |

The team's best published fit, FR20, which has these training fibres and much more in it, has the right number at 87 % of the same points. With other fifths of the fibres held back [the picture is the same](docs/RESULTS.md#do-fibres-help-beside-themselves): 60&nbsp;% → 88&nbsp;%, and with the witness 91&nbsp;% → 95&nbsp;%.

So a fibre mends its own sheet, and one a centimetre away stays as it was. A count carries further: where a winding is missing all the way round, one mark puts it back over centimetres of the height. In PHerc0332 such a mark, over 4 cm, lifts the team's points with the right number [from 51.5 to 62.3&nbsp;%](docs/RESULTS.md#a-count-that-holds-all-the-way-round). It has to be sure, at three or four sides of the core: a wrong one does as much harm. (In Scroll 1, begun with four witnesses, the marks help the patches, too, but the count between two far lines gets worse: [both](docs/RESULTS.md#several-unrollings-in-one-solve).)

**Where to trace, then?** Of the fibres that people have traced in PHerc0332 and PHercMANB 77 % agreed with the numbers and changed nothing. `live --places` lists where the numbers are most in doubt, as points for VC3D ([ready for five scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places)). In PHerc0332 the first 100 fibres at such places removed nearly as many sheet switches as the first 180 that people traced, in PHercMANB 180 nearly as many as 300 ([the test](docs/RESULTS.md#which-fibre-first)).

## For the spiral fit

`fit-inputs` writes what the team's spiral fit asks for: rays across the sheets, relative windings, patches and an outer shell. On Scroll 1 its rays count as well as those of the team's neural model: between two marks of people that lie two sheets or more apart, 84 % of the counts are right, with the model 84 %. Making the model's rays took 7 GPUs for 11 hours, ours a minute and a half on one CPU core, after the run of 8 hours on two ([the test](docs/RESULTS.md#3-rays-for-the-spiral-fit-next-to-two-neural-winding-models)). For six scrolls they are [ready to download](docs/DATA.md). We have not run the fit itself.

## Beside other unrollings

Without any mark, on Scroll 1, the number of windings between two marks of people is right for 93.4 % of the pairs, with the four other whole unrollings as witnesses for 93.6 % (sheetwalk 92.8, VOLUTA 91.7, scrollturns 79.9, turncount 78.9). A place without a surface counts as wrong here; where both marks lie on one, VOLUTA leads with 95.4 % (TurnLinks 94.9). [All tables, and maps of the errors](docs/RESULTS.md#all-unrollings-of-scroll-1), [pictures side by side](docs/RESULTS.md#1-side-by-side), [all programs](docs/OTHERS.md).

**And the team's own tools?** The [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) gives the traced fibres their windings. In TurnLinks every detected piece of sheet has a number, and the fibres are its marks. The [spiral workspace](https://scrollprize.org/tutorial_spiral) of VC3D takes corrections into a running fit, on a GPU. TurnLinks does not fit. It numbers the detected pieces of sheet, and hands this to the fit.

## What does not work yet

- **No person but us has worked with it.** Two AI agents who had never seen the page did, with the walkthrough alone. [What came of it](docs/RESULTS.md#two-annotators-who-had-never-seen-the-page).
- **We have run neither VC3D nor the spiral fit** with our files. What the two ask for we took from their source and their documentation. A store on a server is tried with a stand-in.
- **Links between fibres.** Before any mark 14 % of the links did not fit the numbers, after all marks 16 % do not, although they were given, too. The annotators are right there, [as the side shows on which the two fibres pass each other](docs/RESULTS.md#fibres-that-people-trace). Nearly all are off by one winding at a fibre along the scroll, mostly where two sheets are pressed together and only one was detected.
- **Surfaces of our own.** They rest on an older surface prediction, and in pressed papyrus they run up to half a sheet beside the right place. With the same numbers, but on our own surfaces, 25.5 instead of 11.9 % of the points of the held-back fibres in PHerc0332 lie nearer to a wrong winding. So where another unrolling runs better inside its sheets, take its surfaces ([`onto`](docs/SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).
- **Crushed sheets.** In the crushed part of Scroll 1, 46 % of its area, only 67 % of the pairs are right (the others: 37 to 61 %).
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

The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet. Links between them count more if the fibres in the scan run on across them, and the papyrus between two neighbours tells how many sheets lie there, because X-ray density adds up. Every piece gets a whole number, and these numbers are the exact minimum of one cost, a network flow. (The minimum is proven, not the truth of the numbers.) For a mark the flow goes on from where it was: so the time depends on how far the change reaches. Then a closed surface is laid through every winding, onto the detected sheet. The whole of Scroll 1, 138 windings, takes less than 8 hours on two CPU cores, without any annotation.

It needs the umbilicus: a published one for PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4; for the other scrolls an AI model placed its points by eye. The solver is [one C++ header](docs/SOLVER.md) without dependencies, also for Python and WebAssembly, so it could work inside VC3D or another program. More in [docs/METHOD.md](docs/METHOD.md).

## Data

[The closed windings of six scrolls](https://github.com/marttibot/turnlinks-data), 5.6 m² of surface, 4.1 m² of it on detected sheets: tifxyz for VC3D, with the number of every piece of sheet, trust, solved states and inputs for the spiral fit ([what is in the files](docs/DATA.md)).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

## More

[Results](docs/RESULTS.md), [step by step with pictures](docs/WALKTHROUGH.md), [running it](docs/USAGE.md), [method](docs/METHOD.md), [how the settings were chosen](docs/CHOICES.md), [credits](CREDITS.md). Programs and files call a winding a `turn`.

The code and the documents were written with AI assistance (Claude) under the direction of the authors. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4 come from data under CC BY-NC 4.0.
