# How TurnLinks works

The input is public: a surface prediction (we use the team's m7 network output), the CT volume and an umbilicus for each scroll; for the scans at 8 to 9 µm also a field of the sheet spacing, the output of another neural network.
The output is one number per piece of sheet (which winding of the scroll it belongs to) and one tifxyz surface per winding.
TurnLinks itself is not trained, no winding is annotated by hand, and no GPU is used. How its settings were chosen, and on what: [CHOICES.md](CHOICES.md).

```
surface prediction --> tl_sheetlets --> pieces of sheet ("sheetlets") and links between them
                                         |
CT ------------------> tl_texture -----> do the fibres run on across a link?
CT ------------------> tl_mass --------> how many sheets lie between two neighbours?  By the papyrus between them,
spacing field -------> tl_density -----> or by a public field of the sheet spacing
core line -----------> tl_orient ------> which side points outward?
                                         |
                       tl_label -------> one whole number per sheetlet: the proven minimum of one cost
                      (tl_join --------> only with too little memory: puts parts of the scroll together)
                                         |
                       tl_surfaces ----> one smooth field through all numbers; every winding is a closed surface (tifxyz)
```

## 1. Sheetlets and links (`tl_sheetlets.cpp`)

The scroll is divided into small windows, 28 x 28 x 24 voxels of level 1 (about 0.5 mm). Inside a window the predicted surface points are split into
separate sheets, ordered from one side to the other. One sheet in one window is a **sheetlet**: a small height map with a centre and a normal.
Two sheetlets of neighbouring windows are linked when they share surface points. The links of two windows must keep the order of the sheets,
so a link that jumps over another one is dropped. A whole scroll has 1 to 28 million sheetlets.

## 2. Evidence from the CT

**Fibres** (`tl_texture.cpp`, `tl_weights.py`). Papyrus has a pattern of crossed fibres, and each sheet has its own. If two sheetlets are the same sheet, the fibres
run on from one to the other. We sample the CT in five depths along both sheetlets, average it along the fibre direction into narrow strips and correlate
the strips on both sides of the cut. The result, a log-likelihood ratio, scales the weight of the link. Its few constants were measured on published wraps of PHerc0139, so this scroll is not an independent test of them. It also adds links between pieces that share no
surface points but meet with matching fibres. The lossy CT copy at half resolution is good enough.

**Sheet count.** How many sheets lie between two neighbouring sheetlets? About 1 for neighbours, 2 if one sheet was missed, 0.3 if one sheet was detected twice. There are two ways to count:

- *By a spacing field* (`tl_density.cpp`). A public neural network of the community ([ufsm](https://dl.ash2txt.org/community-uploads/forrest/) by Forrest McDonald) predicts the local distance between sheets. Its inverse is summed from one sheetlet to the next. We found no list of the scrolls
  that this field was trained on. A sister network of it was trained on published windings of Scroll 1.
- *By mass* (`tl_mass.cpp`). Where sheets are pressed into one block, no network can tell them apart, and the spacing field misses them too. But X-ray density adds up: every sheet on a line through the roll adds its own mass,
  pressed or not. So the CT value above the air in the gaps is summed from one sheetlet to the next, along nine lines, and divided by the mass of one sheet.

The count by mass needs the air level and the mass of one sheet, and `tl_weigh.py` measures both. The air level is the commonest CT value in the gaps. For the mass of a sheet it uses pairs of sheets that touch: their centres are only 90 to 145 µm apart,
so there is hardly room for a third sheet, and the papyrus from one centre to the other is one sheet. The mean over a whole scan is 285 for PHerc0332, 299 for Scroll 1 and 276 for PHerc0139 (CT value above air x voxels).

One mass for a whole scan is not quite right. In Scroll 1, sheets that touch have 1.25 times the mean mass at the lower end of the scan and 0.85 times at the upper end, and near the rim they are heavier than further in. `tl_place.py` can use the mass at each place instead (`"sheet_by_place"`), but on the whole of Scroll 1 this made the numbers worse, so it is not used ([what we tried](CHOICES.md#the-mass-of-a-sheet)).
So the mass is not an exact count over many windings; from one sheet to the next it varies by half a sheet. But over a few hundred steps it is a good sign of whether sheets are missing. The configuration says which count is used: `"air_level"` and `"sheet_mass"` select the mass,
without them the field is used. Scroll 1, PHerc0139, PHerc0332, PHerc1451 and PHercMANB are counted by mass alone in their 2.4 µm scans, PHerc0257, 0813, 0826 and 1218 with the field in scans at 9 µm (PHerc0826 in both ways). For the scan of PHerc1447 there is no field; its numbers rest on the links and on the log-odds of the steps alone. `"count_beyond"` leaves out what lies near the umbilicus: crumbs in the core have mass, too.

**Outward side** (`tl_orient.py`, `tl_label.cpp`). "Outward" is taken from a smooth angle field around the umbilicus. In flattened scrolls this field is wrong near the
sharp folds, so the side is then carried along the links (a sparse linear system) and corrected there.

## 3. Winding numbers (`tl_label.cpp`, `tl_tension.h`)

Every sheetlet `i` gets a whole number `k_i`. The cost has three parts:

- **same sheet**: `w |k_b - k_a - c|` for every link, with weight `w` from section 2. `c` is +1, 0 or -1: the numbering cut, a half-plane from the core outward,
  is where the number changes by one after each full winding.
- **next sheet**: for two neighbours in one window, seen from inside to outside, the number should rise by one. Rising by less means one sheet was seen twice, rising by more means a sheet
  is hidden between them. How likely each case is, given the sheet count, the distance and the support of the two pieces, was measured on 20,000 steps of PHerc0139, whose windings are published.
  The cost follows these log-odds. (A wide gap, for example, turned out to be no sign of a hidden sheet.) Two weights scale the two cases, `SHARE` and `SKIP`; see below.
- **crease**: in a flattened scroll the two flanks of a sheet face each other at the fold. They belong to the same winding: `F |k_b - k_a|`.

**Turning sense** (`tl_sense.py`). With increasing angle the number rises by one at the cut if the sheet runs clockwise on its way outward, and falls by one if it runs counter-clockwise.
The configuration gives this sense, or it is found from the data. With the wrong sense every sheet is two numbers off after each winding. Links then have to break on every winding, and that costs.
So a few chunks, spread over the height, are numbered with both senses, each chunk on its own, and the right sense costs less.
`python3 turnlinks.py sense OUT --curve` also tries the other whole numbers from -3 to +3. The curve has only one valley, because the cost is convex. Its steepness shows how firmly whole windings close.
On a slab of PHerc0139 every step away from the true sense costs 5.5 % more, and on a slab of PHerc0332 4.3 %.
Where links lead astray on the way round, the valley is wide and its lowest point can lie elsewhere. On PHerc1447 five of six chunks prefer -1 to +1,
and the sum of all six is lowest at -1, but in two chunks that were measured alone the lowest point is at -2 and at -3 or below. On PHerc1218 a step costs 0.1 %, and the chunks disagree:
there the sense cannot be told from the data ([RESULTS.md](RESULTS.md)).

**How many sheets are hidden depends on the place** (`Crowding` in `tl_cost.h`). Where the surface prediction is poor or sheets are pressed together, many sheets are missing, and a piece that stands for two sheets ties both of them to one
number. A single step does not show a hidden sheet, but the mean over many steps does. So in every cell of 3 layers x 4 x 4 windows, together with its neighbours, the log-odds of all steps are tilted by one amount, until the steps,
each taken on its own, are expected to rise by as much as the count says there. There are few steps compared with the many links along the sheets, so the tilt has a weight of its own, `TILT`. There is no tilt as long as the count lies between `RHO_LOW` and `RHO` per expected sheet.

**This weight decides whether whole windings are lost.** On PHerc0332 the team's winding anchors show this: 24,452 points throughout the scroll, each with the number of its winding. With the first settings (`TILT` = 5 and a wide range without tilt) the numbers lost one winding after another, seven by the
rim, although the mass between the sheets was right: the links along the sheets were stronger. With `TILT` = 25, no range above 1, and `SHARE` = 4 the numbers follow the count much better:

| windings lost (-) or too many (+), median | windings 12-23 | 24-35 | 36-43 | 44-51 | 52-63 | anchors within one winding |
|---|---|---|---|---|---|---|
| `TILT` = 5, count may be 0.93 to 1.08 | 0 | -1 | -1 to -2 | -3 to -5 | -5 to -7 | 46 % |
| **`TILT` = 25, 0.9 to 1, `SHARE` = 4, nothing counted within 3.8 mm of the umbilicus** | 0 | 0 | 0 | 0 to -1 | -1 to -2 | 91.9 % |

The price: where two sheets have been detected as one, only one of them can keep its number, so more sheets change their number on the way round. On the 51 hand-traced lines of this scroll, 82.6 % of the points lie within half a winding instead of 84.8 %. With `TILT` = 50 no winding is lost all the way to the rim (95 %),
but on the lines the share falls to 80.0 %. We chose the value in between ([CHOICES.md](CHOICES.md)).

**Scroll 1 and PHerc0139** are numbered with the same values. Only the air level, which `tl_weigh.py` measures in every scan, and the mass of a sheet are new. The marks of Scroll 1 are the main test ([RESULTS.md](RESULTS.md)); to what extent they were seen while this was chosen is in [CHOICES.md](CHOICES.md#the-mass-of-a-sheet).

Every part is convex in the difference of two numbers. Such a cost has no false minima: if no set of sheetlets can be moved by one to lower the cost, it is the
global minimum. The best set to move is a minimum cut. `tl_tension.h` keeps a force on every link, between the left and right slope of its cost. When these forces
balance at every sheetlet, the numbers are proven optimal; the program checks this at the end and says so. Small blocks are solved in parallel and then joined in
pairs along a space-filling curve. The forces are kept, so work is not repeated, and an interrupted run resumes from a checkpoint.
`tests/test_tension.cpp` compares the solver with exhaustive search on thousands of small random problems. Other programs can use it as it is, from C++, Python or a browser ([how](SOLVER.md)).

**Whole scrolls** (`tl_parts.py`, `tl_join.cpp`). The solver takes a whole scroll in one piece if it fits into memory, and the result is the exact minimum.
It needs about 0.3 GB per million sheetlets. The 1.43 million sheetlets of PHerc0332 took 158 s of CPU time and 0.47 GB, the 10.6 million of PHerc1447 72 minutes on two cores and 3.0 GB, the 13.3 million of Scroll 1 92 minutes on two cores and 3.3 GB.

Only a computer with too little memory works in parts: 8 chunks (200 voxels of height each) at a time, plus one more on either side. Then `tl_join` puts them together: sheetlets that are connected inside a small cube of windows move as one group, sheetlets at a conflict stay on their own, and the same
cost is minimised once more over these groups. This second minimum is exact for the groups, not for every sheetlet. On PHerc0332 it costs 0.7 % more than the exact one, and 97 % of the numbers are the same. `solve.json` says which way was taken (`solved`).

Optional: `<chunk>.pri` files give wanted numbers with weights, for example from another method or from a few hand annotations. They enter the same cost.

**Human marks** (`tl_marks.py`) enter the same cost, as further relations. A line across the sheets says how far apart the numbers of its points are. A patch says that everything on it has one number.
Every mark is put on the piece of sheet under it, and on the pieces of the same sheet within 1 mm. All pieces of one collection, or along one traced fibre, are tied to one piece in its middle, so that other marks cannot tear it: `w |k_b - k_a - d|`, where `d` comes from the marks. `w` is 12 for points and up to 6 for patches, less where a patch lies off the middle of a piece; a link between two neighbouring pieces weighs up to 1. Two patches on top of each other that are only 86 to 144 µm apart are two sheets that touch, so they are tied as well, one number apart. Two traced fibres that somebody has linked are tied to each other as wholes, with a weight of 400 ([why](CHOICES.md)).
So a single wrong mark gives way, and marks that agree take whole regions with them. The result is again the proven minimum. The solver starts from the forces of the first solve, which `RUN/state` keeps, so this takes about a quarter of the time. After that the marks go into the field like points of a detected sheet.

**One mark after the other** (`tl_live.py`, `Tension::settle` in `tl_tension.h`). After a solve every relation carries a force, a whole number within the slopes of its cost at the current difference, and the forces balance at every node. This is what proves the minimum. A mark adds a few relations. They pull with a force that nothing balances: some nodes now receive more than they give, others less.
Two searches start from all of these at once, one along relations that can take more force away from a node, one along those that can bring more to it. Where they meet, force is moved along the path between them. If one of the two cannot get any further, the set of nodes that it has reached is a cut: moving exactly these nodes by one number lowers the cost. So they move, and the search continues until all forces balance again. (The two searches keep their trees from path to path, as in the algorithm of Boykov and Kolmogorov, and the shorter queue goes first.)
Nothing beyond what the searches reach is touched. In Scroll 1 this is 123 times as many nodes as have to move. If more than half of all nodes would move together, the others move the other way instead, since only differences count. A mark is removed in the same way: its relations lose their weight, and their forces have to go elsewhere. For the last mark there is a shortcut. The solver records every force that a mark changes, and every piece that it moves, and puts them back (`Tension::back`): the old state was proven, so nothing has to be searched for. Then the mark before it is the last one.
**A count that holds all the way round.** Somebody says that between the sheet with the number n and the one with the number m there is one winding more than m - n, all the way round. Then every piece of sheet in this layer of windows (0.46 mm high) that lies on one of the next eight windings outside, with the numbers m to m + 7, gets a relation to the first point of the mark that asks for its number plus one, and every piece on the next eight inside, n - 7 to n, one that asks for the number it has. Those in between are free. What lies further away is attached to these windings by its own links and follows. (Before, everything inside and outside got such a relation. In PHerc0332 the result was the same, but several such counts in one scroll contradicted each other.) Each side pulls with 24,000 times the weight of the strongest link in total, spread over its pieces. In PHerc0332 that is 13 to 20 for a piece, compared with 1 for a link: together they can lift a lost winding, and each of them gives way to a later mark, which weighs 100. The rest is the same search. The layers above and below get no such relations, so the solver finds for itself where the winding ends. It tends to end too early, because every extra layer costs something and the relations of one layer have to pay for all. So where the program knows over which heights two unrollings count differently (`tl_counts.py`), the count is repeated about once per centimetre. That also makes the search shorter. And between two heights that belong to one mark, at most 29 mm apart, every fourth layer gets such relations as well, at the pieces with the same numbers nearest to the straight line from one place to the other. Nobody has looked there, so these are only wishes, not ties.
**A few numbered fibres** (`tl_numbered.py`). A fibre whose winding is known, far out in the scroll, says that a winding is missing somewhere further in. As a mark it is tied to the pieces of sheet around it with a weight of 12, and it is cheaper to tear the sheet a little beside it than to move everything outside of the lost winding. So all numbered fibres are first taken together. Every point lies on a piece of sheet and says by how much the number of that piece is off. Along the numbers, from the core outward, this difference is described by as few steps as pay (a step costs as much as 28 mm of fibre, 60 points of the team, or 2 % of all points). Fibres that are off by themselves, one or two side by side while those further in and further out agree with each other, have left their sheet or were miscounted, and do not count. As few as possible are left out. Where two ways need equally many, the one is taken that needs fewer places, or else the one against which less speaks in the scan (the least cost of all numbers rises less, for the length of the way round the core). The step with the most points behind it becomes a count that holds all the way round, between the outermost of the points inside and the innermost of the points outside, and it is repeated every 96 planes at the pieces with the same two numbers. These are wishes, not ties. If more of the points are right afterwards it stays, otherwise it is taken back, and then the next step is looked for.
The search can pause and resume, so that a page stays responsive, and it can be given up. Before the first move, the total force that flows is a proven lower bound for the cost of the change; with a limit, a hopeless change is recognised early (`live --suggest` tries hundreds of corrections in this way).
Two self-tests compare all this with a solve from scratch: `tests/test_tension.cpp` for 120 groups of random changes (and, for undoing, whether every state is the same again, to the last force), `tests/test_live.py` for marks on an artificial scroll. On a slab of Scroll 1 with 1.1 million sheetlets we gave all 14,828 lines, patches and touching pairs one after the other, and got the same cost, to the last digit, as `marks` gets for all at once.

**Other unrollings** (`tl_witness.py`) enter as witnesses. Every sheetlet is looked up on every one of them: the nearest vertices within 11 voxels, of which the best counts if its surface passes within 2 voxels of the middle of the sheetlet and runs the same way (cosine above 0.8). This gives the sheetlet a number there, the number of the winding plus the fraction of the way round since its beginning, and a quality from 0 to 1: how near the surface lies, and how much further away the next winding is.
Then the question for every link along a sheet and every step to a neighbour is: do both ends lie on this unrolling, and what is the difference between their numbers there? If it is the difference that the link expects, the link becomes stronger by `SAY` times the lower quality. If not, a second relation with the other difference is added, with this weight. For a step across the sheets the cost of every other number of windings rises by the same amount. So an unrolling only counts where it has a surface at both ends, and only for differences. If it has lost a sheet at one place, the damage stays near that place. If it has lost it most of the way round, all numbers beyond follow it, as on PHerc0332 ([the test](RESULTS.md#several-unrollings-in-one-solve)).

**A part that counts like the whole** (`tl_ends.py`). Where a roll is broken, two pieces of it can hang together only above or below the planes that are solved. A witness speaks of neighbours only, so nothing in the part says how many windings lie between the two pieces, and a few weak links decide: in 16 mm of PHerc. 826 half of all sheets came out four windings off. But the sheets go on beyond the first and the last plane, and the unrolling of the whole scroll has a number for them there. So up to 10,000 sheetlets of the first and the last layer are tied to the number that they have in it, each with the weight of one clear link. Afterwards 98.8 instead of 52.7 % of the sheetlets that lie on the windings of the whole scroll had their number. In between nothing is held, and a fibre moves what it moves.

## 4. Surfaces (`tl_surfaces.py`, `tl_surfaces.cpp`)

A winding that is put together from its own pieces has holes, and it jumps where a piece has a wrong number. So no pieces are joined. One smooth field is laid through all numbered pieces of the scroll at once: on a sheet of winding k it has the value k, plus the fraction of a winding since the numbering cut.
It is kept stiff along the sheets and may bend across them. A piece whose number does not fit those all around it loses its weight, and the field is made to rise outward everywhere. Winding k is the surface on which the field has the value of winding k.
So every winding is closed, and neighbours stay apart. Finally the surface moves onto the detected sheet, where there is one. `support.tif` says for every vertex whether there was one, and whether it had this number; `trust.tif` how likely it is that the winding is still on its sheet there, estimated from how well the numbers around it agree and how tightly the sheets are packed ([SURFACES.md](SURFACES.md)).

Another unrolling may follow its sheets better. Then the closed windings can be laid onto its surfaces: the pieces with a number say which of them belongs to this winding (`tl_onto.py`, [how](SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy)).

One sheet can also be made alone and at once, from its own pieces (`tl_segment.py`, [how](SURFACES.md#one-sheet-at-once-tl_segmentpy)).

## 5. From surfaces to a page (`make_page.py`)

**Flat** (`flatten.py`). A surface has one scan plane per row. Where the roll was squeezed, its sheets are bent up and down, and a line of writing then runs through many planes. Papyrus hardly stretches, so every strip of four
joined windings is laid out so that all its lengths are as in the scan ("as rigid as possible"). On PHerc1447 lengths are off by about 5 % before this step and 1 % after it. A strip that was wound a little like a cone comes out as an arc.
It is straightened by comparing every place with the same place one winding further on: the roll runs along the page from the one to the other.

**Papyrus and published ink** (`unroll_volume.py`). Any volume of the scan is read along the normals of the flat surface: the mean of the CT for the papyrus, the largest value of a 3D ink prediction for the writing.

**Ink from the scan** (`read_ink.py`). For most scrolls there is no ink prediction. The public ink readers for 9 µm scans need 17 layers of the CT around the sheet, one voxel apart. `layers.py` cuts them out of the original scan
along our surfaces, `reader_net.py` is our own short version of their network for the CPU, and the tiles are blended into one picture per strip. The written side of a roll faces the core, so the layers run from the outer side to the core;
`--toward out` reads the back as a control. We checked the chain on the segment w058 of PHerc1447: with the published surface volume our network gives the published Reader V4 picture (correlation 0.98). With layers that we cut out of the
scan ourselves it is 0.96, and 0.81 from the lossy copy of the scan. So the reader uses the original.

**The page** (`roll.py`). Strips are joined where both cross the numbering cut, so the page is one long sheet, with the place in the rolled-up scroll shown next to it.
`roll_open.py` makes a second page from the same strips, in which the scroll rolls open. Every point of the flat sheet knows its place in the scan. The part that is still closed is moved as a whole: turned so that the sheet lies flat where it leaves the roll,
and lifted until nothing lies below the table. Its shape stays as it is in the scan.

## What the method cannot do

- It needs a surface prediction. Where the network sees nothing, there is no sheetlet; where it fuses two sheets, we see one.
- A sheet that has split into two layers over a long distance can get two numbers.
- Where two sheets have been detected as one, one of them gets a wrong number there.
- The proof concerns the cost, not the scroll. A cheap wrong answer is still wrong; [RESULTS.md](RESULTS.md) shows how often that happens.
- Where sheets are broken or pressed together on the way round, few links hold whole windings together. Neighbouring sheets are still numbered well there, but a count over many windings must not be trusted.
  PHerc1218 is such a scroll: not even its turning sense can be told from the data.
- It needs an umbilicus. For PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4 the published umbilicus points were enough.
  For the other scrolls the points were placed by eye on cross-sections by an AI model (64 to 151 planes per scroll, 6 or 10 points in each) and checked on overlays.

## Credits

Whole-number winding variables with "equal" and "next winding" links were published before by [Thomas Kelly](https://github.com/tf-kelly/scrolls) (patches, exact, as a minimum-cost flow), by the team in the
[winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph.md) of villa (fibres, on the GPU), and by
[lattice-unroll](https://github.com/mrwatts88/lattice-unroll) and [HerculeX](https://github.com/adambetka2/HerculeX). Our code is independent. The set-moving algorithm follows K. Murota and
V. Kolmogorov and A. Shioura; the cut code follows Y. Boykov and V. Kolmogorov; joining blocks follows J. Liu and J. Sun. Surface predictions: Vesuvius Challenge team (m7).
Spacing fields and lossy CT: Forrest McDonald's community uploads (ufsm, volcomp).
