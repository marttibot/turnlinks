# TurnLinks

**Correct the winding numbers of a whole scroll by hand, with an answer at once.** Click on a few places of a sheet, and TurnLinks works this mark into the exact solution for the whole scroll: everything that hangs on it gets its new number. One more key, and the corrected sheet is a surface for VC3D. No GPU, no new fit. In the whole of Scroll 1, 13.3 million pieces of sheet, nine of ten marks that change something take a second or less, the longest 14 s.

**Try it now, nothing to install: [18 mm of Scroll 1, with its writing, in your browser](https://marttibot.github.io/turnlinks-data/scroll1_slab/).** 1.8 million pieces of sheet, 66 MB, and the solver runs in the page. Press **7**, then **T**:

[![A sheet of Scroll 1 before and after two keys](docs/figures/walk_7.jpg)](https://marttibot.github.io/turnlinks-data/scroll1_slab/)<br>
*10 cm of one sheet in this page. Above: numbered by the program alone. A hole means that this part of the sheet has a wrong number. **7** shows the sheet as the team's own unrolling of July 2026 has it, and **T** takes 20 x 10 mm of that over. Four seconds later 192,599 pieces of sheet have another number, again the exact minimum for all of them, and fibres and writing run on (below). 1,118 patches that people have verified for the team lie where numbers changed: 90.8 % of their area was on one winding before, 92.8 % after. Papyrus: CT. Writing: the team's 3D ink prediction, without any reading of it.*

**A whole scroll in the browser: [PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/),** 1.4 million pieces of sheet, 45 MB ([five minutes with it, with pictures](docs/WALKTHROUGH.md)):

[![A sheet of PHerc0332 is put right in the browser](docs/figures/browser.webp)](https://marttibot.github.io/turnlinks-data/pherc0332/)<br>
*The page, 52 seconds of it. Every line is a piece of detected sheet in the colour of its winding; white: it has another number now. Below lies one sheet, laid flat by the numbers that its pieces have. At the end a winding that was lost all the way round comes back.*

Numbering the windings of a whole scroll without annotation has become possible in the last months. [Thomas Kelly](https://github.com/tf-kelly/scrolls) did it for traced patches, the team's [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md) for fibres, and [sheetwalk](https://github.com/musicowololo-source/sheetwalk), [VOLUTA](https://github.com/AndreasHad04/voluta-paris4), TurnLinks and [others](docs/OTHERS.md) for the detected sheets. On the marks of people in Scroll 1 the best that we could test are right for 92 to 94 % of the pairs. What was missing is a quick way to put the rest right. The team's [spiral workspace](https://scrollprize.org/tutorial_spiral) in VC3D takes corrections into a running fit: that needs a GPU, the fit follows step by step, and a preview of it can take minutes. The winding graph [does not take in](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph.md#current-input-and-solver-support) the links that annotators set. TurnLinks keeps the solved problem in memory: a mark changes the cost at one place, and only what has to move is solved again.

## What it does

| | |
|---|---|
| `run` | **Numbers a whole scroll** and lays a closed surface through every winding, without annotation. Scroll 1: 138 windings, 19,146 cm², 8 hours on two CPU cores |
| `live` | **Puts the numbers right**, in the browser, or with points and fibres that you set in VC3D. It goes from one doubtful place to the next, lays any sheet flat in a second, shows it as other unrollings have it, says what taking a part over from them would do, takes it over, and saves the sheet as a surface for VC3D. **One count brings a lost winding back**, all the way round the scroll |
| `marks` | Takes in thousands of marks at once: all that people have set in Scroll 1 in 32 minutes |
| `witness` | Lets other unrollings have a say in the solution where the scan leaves a number open |
| `pack`, `unpack`, `collect` | Hand a solved scroll on, and gather the marks that others send with a click from the page in the browser |
| `fit-inputs` | Relative windings, rays, patches and shell for the team's spiral fit, from the corrected numbers |
| `page` | The unrolled scroll with papyrus and writing, in the browser |

A mark is a few points in the format of VC3D, a fibre that was traced there, or a link between two fibres. Marks of many people add up, and they stay valid when the numbering gets better. The solver is one C++ header without dependencies, also for Python and WebAssembly, so it could put marks into VC3D or into the other programs that number scrolls ([how](docs/SOLVER.md)).

## How right are the numbers?

People have counted the sheets along 254 lines across Scroll 1, and verified 22,563 patches that lie on one sheet each (7,945 cm²). We put the same questions to every unrolling of the whole scroll that we know. Where one has no surface within 63 µm, this counts as wrong.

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

(Where both marks of a pair lie on a surface, TurnLinks, sheetwalk, VOLUTA and the team's two results are nearly equal, 94.5 to 95.4 %, with VOLUTA ahead. The team's winding graph is not here, because we know of no published result.)

![Where eight results for Scroll 1 are right, three of them ours](docs/figures/scroll1_where_right.jpg)<br>
*The verified patches on the whole of Scroll 1, all windings side by side from the core to the rim. Red: this place lies on another winding than most of its patch, so a sheet is torn or two are mixed up here. Grey: no surface.*

- **Joining the five** adds little to the pairs of marks and much to the patches. On the 702 large patches alone VOLUTA is still better ([all tables, all errors](docs/RESULTS.md#all-unrollings-of-scroll-1)).
- **What people trace in VC3D goes straight in,** fibres and the links between them: TurnLinks reads VC3D's object store while somebody works in it. We gave it the fibres that the team's annotators have traced, one after the other: the 307 of PHerc0332 took 4 minutes, the 424 of PHercMANB 10, the 912 of the whole of Scroll 1 19, half a second each in the median. Before, the winding number changed at 197, 228 and 457 places along them where it must not, afterwards at 43, 37 and 248 ([more, also of two other scrolls and of the other unrollings](docs/RESULTS.md#fibres-that-people-trace)). Seven of ten changed nothing, because the numbers were right there already. **Where does one help most?** `live --places` writes the most doubtful places as points for VC3D ([ready for five scrolls](https://github.com/marttibot/turnlinks-data/tree/main/places)): in PHerc0332 the first 100 fibres there did what took 180 in the order in which they were traced, in PHercMANB 180 what took 270 ([the test](docs/RESULTS.md#which-fibre-first)).
- **Many marks help each other, a few do not.** With every second line and patch given to TurnLinks, the area of the other large patches that lies on one winding went from 80.3 to 87.7 %, the pairs of the other marks only from 92.6 to 93.2 %. After 127 lines without patches the other 127 were as good as before ([more](docs/RESULTS.md#with-the-marks-of-people)).
- **One count can bring a whole winding back.** In PHerc0332 we lose one two thirds of the way out, and everything outside of it is wrong by one. The program compares its count with those of other unrollings, all the way round the core and over the height, and asks eight questions about this scroll. For one of them the other count is right: one key, and 350,000 pieces of sheet move. By the points that the team has numbered there, 63 instead of 52 % of the numbers are exactly right then, and 96 instead of 92 % right or one off. A wrong answer does as much harm, so somebody has to look ([all eight](docs/RESULTS.md#a-count-that-holds-all-the-way-round)). In Scroll 1 we took over three windings that VOLUTA and scrollturns count and we did not, 40 s each. The marks of people do not decide there. AI agents who did not know the counts saw the missing sheet at 44 of 48 places, and a person should look again ([picture](docs/RESULTS.md#a-count-that-holds-all-the-way-round)).
- **It says where to trust it.** `trust.tif` holds an estimate for every vertex. Where it is 90 % or more (19 % of the surface), 99 of 100 steps between marked sheets are right, where it is below 60 % (18 %), 18 of 30 ([table](docs/RESULTS.md#where-to-trust-it)).
- These marks were not out of sight while the program was written: [what was chosen how](docs/CHOICES.md).

![The scan along the surfaces of several unrollings, at the same places](docs/figures/side_by_side.jpg)<br>
*The middle of two scrolls: half the height, half the way out, a place set by a rule and not by eye. Left in every picture: the scan with the windings of the program, 4.2 mm wide. The red winding is the one that lies flat beside it, 11 x 5.2 mm, with its fibres. White: no surface. Bluish: no sheet was detected there, our surface follows its neighbours. [Nine places, also where others are better](docs/RESULTS.md#1-side-by-side).*

## A sheet that the team's two latest unrollings leave out

![A sheet that neither of the team's two latest unrollings has](docs/figures/scroll1_left_out.jpg)<br>
*Scroll 1, near the rim, a place that we chose because it is so clear. Inside the red line neither the team's newest fit nor its July segments have a winding on this sheet. Winding 122 of the fit lies on the next sheet towards the core, 123 on the next one towards the rim, and each of the three has its own writing. Below: in the right half of the scan the three sheets lie apart, with air between them. (Check it in VC3D: [our windings around it and its points](docs/look_here/README.md), 0.6 MB.)*

There are 607 larger places where TurnLinks follows a detected sheet between two windings of the newest fit, [with coordinates](docs/left_out_scroll1.csv) and [as winding constraints](docs/left_out_scroll1.json) for the next fit. Not each of them is a sheet of its own: of 20 random ones a second reader, an AI agent, judged 9 to be clearly right, 6 unclear and 5 wrong ([more](docs/RESULTS.md#sheets-that-the-published-unrollings-leave-out)).

## What does not work yet

- **No person but us has worked with it.** All marks in the tables are marks that people had set for the team before. Two AI agents who had never seen the page worked with it for half an hour or more, with the walkthrough alone: after eight of their 15 marks the verified patches agree better, after none worse, and what they stumbled over is mended ([the test](docs/RESULTS.md#two-annotators-who-had-never-seen-the-page)).
- **We have run neither VC3D nor the spiral fit** with our files. What the two ask for we took from their source and their documentation, and checked our files against it.
- **On PHerc0332 scrollturns counts better.** Along the fibres that the team has numbered there 88 % of its numbers are right, 57 % of ours, and 74 % after the one answer above ([table](docs/RESULTS.md#fibres-that-people-trace)).
- **What another unrolling has is a guess until somebody has looked.** We took 439 parts of sheets over from others without looking. Where the white dots became fewer, or at most 100 more, the verified patches agreed better 40 times and worse 10 times; where many more came, better 83 times and worse 117 times. The page says so. And on PHerc0332 a whole unrolling that has lost sheets took our count with it ([the test](docs/RESULTS.md#several-unrollings-in-one-solve)).
- **Crushed sheets.** In the crushed part of Scroll 1, 46 % of its area, only 67 % of the pairs are right (the others: 37 to 61 %).
- **Counting twice.** Where a sheet has split into its two layers, TurnLinks can give each of them a winding. At the rim of Scroll 1 it counts up to 12 windings more than the newest fit, and how many of these are there is open ([the witnesses](docs/RESULTS.md#who-is-right-at-the-rim)).
- **Places without a detected sheet.** The windings are closed, so on 30 % of the area of Scroll 1 they go on where the surface prediction shows nothing. `support.tif` marks these places. The lowest 2.4 cm of the scroll are left out.
- **All closed windings take long.** One sheet is saved in seconds, those of the whole of Scroll 1 are made again in about 110 minutes.
- **PHerc1447.** In our result its sheet goes round the core the other way than in the team's segments of September 2026, and it may be us ([both sides](docs/RESULTS.md#9-which-way-does-it-turn)).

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

[![Fibres are saved in the store of VC3D, and the numbers of the whole scroll follow](docs/figures/fibres.webp)](docs/USAGE.md#one-after-the-other-live)<br>
*31 seconds of it. Two fibres that the team's annotators have traced in PHerc0332 are saved again, in a copy of their store. The first one closes the holes of its sheet, and the second one moves the outer windings over half of the way round. Nobody touches the page meanwhile.*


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
*Scroll 1 rolls open, each winding with the shape that it has in the scan. [Roll it open yourself](https://marttibot.github.io/turnlinks/scroll1/open.html), or [see it as one long sheet](https://marttibot.github.io/turnlinks/scroll1/). Papyrus: CT. Writing: the team's public 3D ink prediction.*

[The closed windings of six scrolls](https://github.com/marttibot/turnlinks-data), 5.6 m² of surface, 4.1 m² of it on detected sheets: tifxyz for VC3D, with the number of every piece of sheet, trust, solved states and inputs for the spiral fit ([what is in the files](docs/DATA.md)). [Eight scrolls in one picture](docs/RESULTS.md#8-grand-prize-scrolls).

Scroll 1 is under a [publication notice](https://scrollprize.org/data_browser/PHercParis4) until 25 June 2027: its text is reserved for the teams named by the Vesuvius Challenge and the Institut de France. What we show is a technical test of the unrolling, without any reading of the text. Please use it the same way.

## More

[Step by step with pictures](docs/WALKTHROUGH.md), [results](docs/RESULTS.md), [running it](docs/USAGE.md), [method](docs/METHOD.md), [how the settings were chosen](docs/CHOICES.md), [evaluation](docs/EVALUATION.md), [tools](docs/TOOLS.md), [file formats](docs/INTERFACE.md), [the solver in your own program](docs/SOLVER.md), [surfaces](docs/SURFACES.md), [settings](docs/SETTINGS.md), [turning senses](docs/DIRECTIONS.md), [other programs](docs/OTHERS.md), [credits](CREDITS.md). Programs and files call a winding a `turn`.

What we have not seen elsewhere is that marks change the exact solution of a whole scroll while one looks on. We would be glad to see it in the other programs, too.

The code and the documents were written with AI assistance (Claude) under the direction of the authors. The code is under the [MIT licence](LICENSE). The data it reads have their own licences, and the umbilici of PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4 come from data under CC BY-NC 4.0.
