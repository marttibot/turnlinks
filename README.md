# TurnLinks

**Whole scrolls that stay correctable.** While somebody traces a fibre in VC3D, or clicks on a sheet in the browser, TurnLinks works this mark into the winding numbers of the whole scroll. Seconds later everything that hangs on it has its new number, the same as if the whole scroll had been solved again. You see which sheets have closed and which have torn, and the program says where the next fibre helps most. One CPU core or a tab of the browser, no GPU.

[![The whole of PHerc. MANB: a cut through the roll with all windings, and the same papyrus as one sheet of 4.6 m](docs/figures/manb.jpg)](https://marttibot.github.io/turnlinks-data/manb/)<br>
*PHerc. MANB, the whole roll. Above: a cut through it, every winding in its colour. Below: the same papyrus as one sheet of 4.6 m, 60 windings, from the outer end at the upper left to the core. TurnLinks numbered it in an hour on two CPU cores, without annotation, and then worked in the 424 fibres that the team's annotators have traced there, in ten minutes. The winding number changed wrongly along them 228 times before and 7 times after (in the windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk), which has not seen them, 147 times). On 31 % of its area the surface lies on no detected sheet and follows its neighbours. [Scroll along it in the browser, or roll it open](https://marttibot.github.io/turnlinks-data/manb/).*

![Four windings of PHerc. MANB laid flat, 39 cm of papyrus](docs/figures/manb_close.jpg)<br>
*Four of these windings from nearer by: 39 x 16 cm, with every fibre of the papyrus. Dark: the surface has left the sheet there. No ink is shown.*

## A fibre is traced, and the scroll follows

[![Fibres are saved in the store of VC3D, and the numbers of the whole scroll follow](docs/figures/fibres.webp)](docs/USAGE.md#one-after-the-other-live)<br>
*PHerc0332, 31 seconds. The page follows the object store in which VC3D keeps what people trace, and only reads it. Two fibres of the team's annotators are saved again, in a copy of their store: the first one closes the holes of its sheet, the second one moves the outer windings over half of the way round. Nobody touches the page meanwhile.*

**Correct a scroll yourself, nothing to install:** [18 mm of Scroll 1, with its writing](https://marttibot.github.io/turnlinks-data/scroll1_slab/) (66 MB, 2 GB of free memory). Press **7**, then **T**: a torn sheet closes, two lines of writing run on, and 192,599 pieces of sheet have another number. Or [a whole scroll, PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/) (45 MB), with [five minutes of help, with pictures](docs/WALKTHROUGH.md).

## One mark

![Four marks, and the sheet before and after each of them](docs/figures/live_four_marks.jpg)<br>
*Four marks that people had set in Scroll 1, each by itself, and the sheet laid flat before and after it. A hole means that this part of the sheet had a wrong number. "Counted" is a line across so many sheets. In the whole scroll, 13.3 million pieces of sheet, the solver took 0.1 to 4 seconds for each. (These marks close their sheet well. Of the 379 that we set one after the other, 300 agreed with the numbers and changed nothing, and of the others nine in ten took a second or less, the longest 14 s. [All of them](docs/RESULTS.md#with-the-marks-of-people).)*

## What the marks of people bring

Asked only at marks that TurnLinks was **not** given:

| given | asked | before | after |
|---|---|---|---|
| 161 fibres of PHerc0332 that the team has numbered | the 22 others: points with the right number | 69&nbsp;% | **85&nbsp;%** |
| every second one of the 424 fibres of PHercMANB | the others: wrong changes of the number along them | 228 | **216** |
| every second hand-counted line and verified patch of Scroll 1 | the other large patches: area on one winding | 80.3&nbsp;% | **87.7&nbsp;%** |
| the same | the other lines: pairs of marks with the right number of windings between them | 92.6&nbsp;% | **93.2&nbsp;%** |

So a mark mends its sheet and what hangs on it, and says little about a sheet a centimetre away. Marks that carry a number help most, because a number counts through the whole scroll. Given all marks of people, and four other unrollings as witnesses, TurnLinks has the best numbers for Scroll 1 that we know: 95.5 % of the pairs are right, and 95.8 % of the area of all verified patches lies on the winding of its patch (in the team's newest fit, which had these marks too, 89.4 and 82.8 %; [all unrollings, all tests](docs/RESULTS.md#all-unrollings-of-scroll-1)).

**Where does the next fibre help most?** Seven of ten fibres that people have traced agreed with the numbers and changed nothing. So `live --places` lists where the numbers are in doubt, as points for VC3D ([ready for five scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places)). In PHerc0332 the first 100 fibres at such places did what took 180 in the order in which they were traced, in PHercMANB 180 what took 270 ([the test](docs/RESULTS.md#which-fibre-first)).

**And the spiral fit?** The [spiral workspace](https://scrollprize.org/tutorial_spiral) of VC3D takes corrections into a running fit: on a GPU, the fit follows step by step, and a preview of it can take minutes. TurnLinks does not fit. It gives whole numbers to the detected pieces of sheet, and a mark changes one term of a problem that it solves exactly, so the answer is there after seconds, and final. It goes back to the fit as relative windings, patches, rays and shell. The team's [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) numbers fibres from scratch, and [does not take in](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph.md#current-input-and-solver-support) the links that annotators set.

## What it does

| | |
|---|---|
| `run` | **Numbers a whole scroll** and lays a closed surface through every winding, without annotation. Scroll 1: 138 windings, 19,146 cm², 8 hours on two CPU cores |
| `live` | **Puts the numbers right**: in the browser, or with the fibres, links and points that people set in VC3D. It follows VC3D's object store, a file or a store on a server, and only reads it. It goes from one doubtful place to the next, lays any sheet flat in a second, shows it as other unrollings have it, takes a part over from them, and saves the sheet as a surface for VC3D |
| | **One count brings a lost winding back**, all the way round the scroll. In PHerc0332 one key moves 350,000 pieces of sheet, and 63 instead of 52 % of the numbers that the team has counted there are exactly right ([all eight such questions, and how to answer them](docs/RESULTS.md#a-count-that-holds-all-the-way-round)) |
| `marks` | Takes in thousands of marks at once: all that people have set in Scroll 1 in 32 minutes |
| `witness` | Lets other unrollings have a say in the solution where the scan leaves a number open |
| `pack`, `unpack`, `collect` | Hand a solved scroll on, and gather the marks that others send with a click from the page in the browser |
| `fit-inputs` | Relative windings, rays, patches and shell for the team's spiral fit, from the corrected numbers |
| `page` | The unrolled scroll with papyrus and writing, in the browser |

A mark is a few points in the format of VC3D, a fibre that was traced there, or a link between two fibres. Marks of many people add up, and they stay valid when the numbering gets better. The solver is one C++ header without dependencies, also for Python and WebAssembly, so it could put marks into VC3D or into the other programs that number scrolls ([how](docs/SOLVER.md)).

## Without any mark

[Thomas Kelly](https://github.com/tf-kelly/scrolls), [sheetwalk](https://github.com/musicowololo-source/sheetwalk), [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) and [others](docs/OTHERS.md) number whole scrolls, too. We put the same questions to all of them that we know:

| Scroll 1 | pairs of marks on one line: the number of windings between them is right | area of the verified patches that lies on the winding of its patch |
|---|---|---|
| **TurnLinks, with the four below as witnesses** | 93.6 % | 92.6 % |
| **TurnLinks** by itself | 93.4 % | 89.3 % |
| [sheetwalk](https://github.com/musicowololo-source/sheetwalk) | 92.8 % | 89.9 % |
| [VOLUTA](https://github.com/AndreasHad04/voluta-paris4) | 91.7 % | 90.5 % |
| [scrollturns](https://github.com/NikhilGogu/scrollturns) | 79.9 % | 81.7 % |
| [turncount](https://github.com/YKZidan/turncount) | 78.9 % | 70.5 % |
| the team's segments, July 2026 | 90.3 % | 81.0 % |
| *given these lines and patches:* the team's newest fit, September 2026 | 89.4 % | 82.8 % |
| *given these lines and patches:* **TurnLinks, with the four witnesses** | 95.5 % | 95.8 % |

*A place without a surface within 63 µm counts as wrong. The team's fit often runs beside its sheet, and where a surface is there, all but turncount and scrollturns are nearly equal, 94.5 to 95.4 % of the pairs. Along single fibres VOLUTA, scrollturns and sheetwalk keep to their sheet longer than we do ([all tables, and maps of the errors](docs/RESULTS.md#all-unrollings-of-scroll-1)).*

![Two columns of writing of Scroll 1 on the surfaces of TurnLinks and of the team's newest fit](docs/figures/scroll1_side_two.jpg)<br>
*Two places of Scroll 1, set by a rule and not by eye: half the height, straight down from the core. Each is 10 x 13 cm of one sheet. Above: TurnLinks without any mark. Below: the team's newest fit, which had the marks of people, as it was published, with a gap from each winding to the next. Papyrus: CT. Writing: the team's 3D ink prediction. Pale: no sheet was detected there, our surface follows its neighbours. [More places, also where others are better, and two other scrolls](docs/RESULTS.md#1-side-by-side), each with its cut through the scan. A technical test, without any reading of the text.*

**It says where to trust it.** `trust.tif` holds an estimate for every vertex. Where it is 90 % or more (19 % of the surface), 99 of 100 steps between marked sheets are right, where it is below 60 % (18 %), 18 of 30 ([table](docs/RESULTS.md#where-to-trust-it)).

## A sheet that the team's two latest unrollings leave out

![A sheet that neither of the team's two latest unrollings has](docs/figures/scroll1_left_out.jpg)<br>
*Scroll 1, near the rim, a place that we chose because it is so clear. Inside the red line neither the team's newest fit nor its July segments have a winding on this sheet. Winding 122 of the fit lies on the next sheet towards the core, 123 on the next one towards the rim, and each of the three has its own writing. Below: in the right half of the scan the three sheets lie apart, with air between them. (Check it in VC3D: [our windings around it and its points](docs/look_here/README.md), 0.6 MB.)*

There are 607 larger places where TurnLinks follows a detected sheet between two windings of the newest fit, [with coordinates](docs/left_out_scroll1.csv) and [as winding constraints](docs/left_out_scroll1.json) for the next fit. Not each of them is a sheet of its own: of 20 random ones a second reader, an AI agent, judged 9 to be clearly right, 6 unclear and 5 wrong ([more](docs/RESULTS.md#sheets-that-the-published-unrollings-leave-out)).

## What does not work yet

- **No person but us has worked with it.** Two AI agents who had never seen the page did, with the walkthrough alone: after eight of their 15 marks the verified patches agree better, after none worse ([the test](docs/RESULTS.md#two-annotators-who-had-never-seen-the-page)).
- **We have run neither VC3D nor the spiral fit** with our files. What the two ask for we took from their source and their documentation. The way to a store on a server is tried with a stand-in.
- **By itself it slips to the next sheet about every 4 cm** along a fibre, sheetwalk about every 5, VOLUTA and scrollturns every 7. On PHerc0332 scrollturns counts better ([table](docs/RESULTS.md#fibres-that-people-trace)).
- **Crushed sheets.** In the crushed part of Scroll 1, 46 % of its area, only 67 % of the pairs are right (the others: 37 to 61 %). At its rim we count up to 12 windings more than the newest fit, and how many of these are there [is open](docs/RESULTS.md#who-is-right-at-the-rim).
- **Closed windings also go on where no sheet was detected**, on 30 % of the area of Scroll 1. `support.tif` marks these places.
- **What another unrolling has is a guess until somebody has looked**, and a wrong answer to a question about the count does as much harm as a right one does good ([how often](docs/RESULTS.md#taking-a-sheet-over-from-another-unrolling)).
- **PHerc1447.** In our result its sheet goes round the core the other way than in the team's segments of September 2026, and it may be us ([both sides](docs/RESULTS.md#9-which-way-does-it-turn)).
- The marks in these tables were not out of sight while the program was written: [what was chosen how](docs/CHOICES.md).

## Quick start

Linux (or Windows with WSL), Python 3.10 or newer, g++ with OpenMP, no GPU. On a Mac first `brew install libomp`.

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && make
python3 turnlinks.py unpack PHerc0332 https://github.com/marttibot/turnlinks-data/raw/main/PHerc0332_solved_{1,2,3}.zip
python3 turnlinks.py live PHerc0332
```

This is PHerc0332 with its solved state (283 MB). The page is ready after 6.0 s, with the scan in full resolution, and [the walkthrough](docs/WALKTHROUGH.md) holds here, too. **The whole of Scroll 1** is there, too ([16 files, 1.3 GB](docs/DATA.md#solved-scrolls); 4.5 GB of memory, ready after 168 s), solved with four other unrollings as witnesses and all lines and patches of the team, but [without the points of its sheets](docs/DATA.md#solved-scrolls). With `--watch my_marks.json --um 2.4` it takes in the points that you set in VC3D whenever you save them, with `--watch project.vcobj` every fibre and every link as soon as VC3D has saved it in its object store. If you share a store on a server, give the address that you paste in VC3D: `--watch ssh://YOUR_USER@dl.ash2txt.org:8770`.

**If you trace fibres in PHerc1451:** this scroll is ready in the same way (9 files, 754 MB; 1.4 GB of memory), solved with [VOLUTA](https://github.com/AndreasHad04/voluta-pherc1451) as a witness with a strong voice. Give it the address of your store, or its file, and the numbers of the whole scroll follow what is traced there ([how good they are](docs/RESULTS.md#fibres-that-people-trace), and why the count is in doubt below a tear near plane 34,900):

```
python3 turnlinks.py unpack PHerc1451 https://github.com/marttibot/turnlinks-data/raw/main/PHerc1451_solved_{1,2,3,4,5,6,7,8,9}.zip
python3 turnlinks.py marks PHerc1451 ssh://YOUR_USER@dl.ash2txt.org:PORT --numbers   # all fibres and links that are there: 8 minutes for 793 fibres
python3 turnlinks.py live PHerc1451 --watch ssh://YOUR_USER@dl.ash2txt.org:PORT      # and what comes from now on, while you trace
```


To number a scroll yourself, begin with a slab. This one takes 7 minutes of CPU time:

```
python3 turnlinks.py run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
python3 turnlinks.py live out/slab
```

Whole scrolls, new scrolls, containers and all options: [docs/USAGE.md](docs/USAGE.md). `make test` tests everything on small artificial scrolls, without a download.

## How it works

1. The [surface prediction](https://huggingface.co/scrollprize/surface_m7_nnunet) is cut into small pieces of sheet, half a millimetre wide. Links between them count more if the fibres in the CT run on across them.
2. How many sheets lie between two neighbours? The papyrus between them tells, because X-ray density adds up, also where sheets touch.
3. Every piece gets a whole number, its winding. Links, neighbours, witnesses and marks enter one cost, and the numbers are its exact minimum for the whole scroll: a network flow. (The minimum is proven, not the truth of the numbers.)
4. For a mark the flow goes on from where it was. Two searches start at the mark, one on either side, and only the smaller side moves. So the time depends on the size of the change, not of the scroll. The last marks go again without any search.
5. A smooth field is laid through all numbered pieces, every closed winding is one of its level surfaces, and then each moves onto its detected sheet.

It needs the umbilicus: the published one for PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4; for the other scrolls an AI model placed its points by eye. [docs/METHOD.md](docs/METHOD.md) explains all this.

## Data

[![Scroll 1 rolls open](docs/figures/scroll1_opens.webp)](https://marttibot.github.io/turnlinks/scroll1/open.html)<br>
*Scroll 1 rolls open, each winding with the shape that it has in the scan. [Roll it open yourself](https://marttibot.github.io/turnlinks/scroll1/open.html), or [see it as one long sheet](https://marttibot.github.io/turnlinks/scroll1/). Papyrus: CT. Writing: the team's public 3D ink prediction. [PHerc. MANB](https://marttibot.github.io/turnlinks-data/manb/) is there in the same way.*

[The closed windings of six scrolls](https://github.com/marttibot/turnlinks-data), 5.6 m² of surface, 4.1 m² of it on detected sheets: tifxyz for VC3D, with the number of every piece of sheet, trust, solved states and inputs for the spiral fit ([what is in the files](docs/DATA.md)). [Eight scrolls in one picture](docs/RESULTS.md#8-grand-prize-scrolls).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

## More

[Step by step with pictures](docs/WALKTHROUGH.md), [results](docs/RESULTS.md), [running it](docs/USAGE.md), [method](docs/METHOD.md), [how the settings were chosen](docs/CHOICES.md), [evaluation](docs/EVALUATION.md), [tools](docs/TOOLS.md), [file formats](docs/INTERFACE.md), [the solver in your own program](docs/SOLVER.md), [surfaces](docs/SURFACES.md), [settings](docs/SETTINGS.md), [turning senses](docs/DIRECTIONS.md), [other programs](docs/OTHERS.md), [credits](CREDITS.md). Programs and files call a winding a `turn`.

What we have not seen elsewhere is that marks change the exact solution of a whole scroll while one looks on. We would be glad to see it in the other programs, too.

The code and the documents were written with AI assistance (Claude) under the direction of the authors. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4 come from data under CC BY-NC 4.0.
