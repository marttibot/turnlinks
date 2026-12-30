# The team's own spiral fit of PHerc. 332, with TurnLinks' constraints: the plan

Written on 29 December 2026, 07:40 UTC, before the first of these fits was scored; the first version is in the history of this file. This second one, still from before the first score, makes the sentences more exact that a reviewer (Astra, another AI agent) found too broad, and settles how the runs are compared. Inputs and settings are those of the first version. Results go into docs/RESULTS.md, whatever they are.

*Added on 29 December, 11:00 UTC, when the two fits NTW had been scored and none of the others:* a sixth set of inputs, U; on which machines the fits run; which runs were stopped and begun again, and why. Nothing else is changed.

*Added on 29 December, 12:30 UTC, when NTW (both seeds), T and N (seed 1) had been scored:* both fits of U are begun again, because its winding numbers had gone in as relative ones, a mistake of ours in the file. Nothing else is changed. The results stand in [docs/RESULTS.md](RESULTS.md#in-the-teams-own-spiral-fit), and come there as the fits end.

*Added on 29 December, 15:45 UTC, when all fits had been scored:* what a "jump along the fibres" is, which this plan does not say: a step of more than half a winding from one point of a held-back fibre to the next, with a point every 69 µm, the way in which the team's program counts them along its 51 lines ([fit/jumps.py](../fit/jumps.py)). It was chosen with the scores known.

**Question.** An annotator's fibres already go into the fit. Does it help the fit any further if TurnLinks takes the same fibres in first, solves the winding numbers of the whole scroll with them, and hands the fit the corrected numbers?

**Program, recipe, scoring.** The team's fitter at the commit of its published fits (villa 0bddf2757) with the settings of its present base NTW: the published FR20 settings and `input_use_tracks` false; 10,000 + 15,000 steps, seeds 1 and 2. The runner is the team's `fr20/scripts/run_main.sh`; what had to change stands in [fit/make_runner.py](../fit/make_runner.py), and [fit/README.md](../fit/README.md) says how to run it all again. The scores come from its frozen scorer, unchanged. On both of our machines (rented; two RTX 5090, and two RTX PRO 6000 Max-Q) the scorer gives the published FR20 again: 4,139 values, no difference.

**Six sets of inputs.** The base in all of them is the team's store `m1121seam22_wc21.vcobj` as it is: its patches, strips, anchors and all of its training fibres.

| | rays and patches added | winding numbers added | what it shows |
|---|---|---|---|
| NTW | none | none | the team's present base, for which no score files are published |
| D | those of scrollturns 0.1.0, as released | none | fit D of its author again (68.2, 68.4 % within a quarter winding on his machine) |
| N | the same | on 9,759 of these patches, one each, as scrollturns counts them | what whole-scroll numbers do without anybody's marks |
| T | the same, corrected by TurnLinks | on the same 9,759 places, as TurnLinks counts them after it has taken in the 244 training fibres | what TurnLinks adds |
| S | as in T | as in T, but only the 5,229 places where TurnLinks gives its own number 80 % or more | whether its measure of confidence is worth something |
| U | as in T, made once more at noon with TurnLinks as it is now released | on 9,833 places, as this version counts them | the same question as T, with the better last step: gaps closed, places that lay far off brought to their sheet, and scrollturns no longer heard about how many sheets lie between two of its own ([why](CHOICES.md#one-unrolling-in-the-place-of-the-scan)). It is a second answer to the first question, not a replacement for T |

N adds scrollturns' numbers directly. T first uses the 244 training fibres to correct the numbers, the rays and the patches; the fit has these fibres in both. So T against N shows what it is worth to work them in on the whole scroll before the fit starts. It does not show what TurnLinks does without any fibre: that run is missing here, and so is a random half of T's numbers as a control for S, which has fewer numbers than T and not only surer ones.

The settings for rays and patches are those of scrollturns' fit D, those for numbers those by which FR20 reads the team's own absolute windings: weight 15, 64 collections of up to 8 points a step, which the fitter scales to 52 for this scroll. It draws them from the team's 209 collections and the new ones alike (N and T 1,336 collections with 9,759 points, S 1,330 with 5,229), so with the new numbers the team's own are drawn about seven times less often. No setting was chosen, and none will be, by a score of these fits.

**What is compared.** The first question is T against N, and the first measure the share of points on a wrong winding on the 22 held-back fibres: of every fibre its share, the mean of the 22, T less N for seed 1 and for seed 2, and the mean of these two differences (below 0: TurnLinks helps). Both seeds are shown, with all 22 fibres, and how far the mean moves if any one fibre is left out; if the two seeds differ in sign, we call it undecided. These fibres are a sample, 22 of them, but they also lie where the 51 lines do not reach. After that, in this order: the lines within a quarter and within half a winding, jumps along the fibres, the area of the held-back patches. Then the other pairs, D against NTW, N against D, S against T, and T against FR20 by the team's `promote.py`. A run that stops with an error is started again with the same seed and settings, and we say so. (So far: N and T, seed 2, had been begun on a slower machine and were stopped there after 403 and 1,107 of 25,000 steps, to run on the faster one from the start. N, seed 1, found no room on its card when its second stage began, because the scoring pass of another fit was there; it goes on from the checkpoint of its first stage. The scoring pass of NTW, seed 2, was moved to the other card for the same reason. No score was known in any of these cases but that of NTW, seed 1. The numbers of U were in its file as absolute ones only where the store's program does not look for the word, and it took them for relative ones without a warning; the helper that wrote down these programs for publication saw it. Both runs of U were stopped, after 1,600 and 3,300 of 25,000 steps and without a score, their store was made again, and they run from the start. In T, N and S the fitter counts the numbers as absolute, 1,545 and 1,539 collections with the team's own 209.) A run that ends with a bad score stands. Every run is reported, also those that turn out worse.

**What TurnLinks changes here.** Of the 9,759 numbers 315 become others. Of 3.4 million steps from one crossing to the next on the rays 0.6 % become others. 2,488 of the 12,456 patches lie on two windings by its count and are cut in two. How right are the two sets of surfaces at the 20,930 numbered points of the training fibres, which TurnLinks was given? scrollturns has the team's number at 17,895 of them (85.5 %), the corrected one at 19,120 (91.4 %). Where both have a surface within 58 µm of the point (16,592 points) it is 89.4 and 93.6 %. With the version of U 387 of 9,833 numbers become others, 0.5 % of the steps on the rays, and 2,482 patches are cut in two. Its surfaces have the team's number at 94.2 % of the training points that lie on one of them (14,540 of the 20,930).

**What has been seen before.** The 22 fibres, 51 lines and 597 patches that the team holds back went into none of these inputs. Earlier work did use this benchmark: TurnLinks' settings for this scroll were chosen with the lines and the numbered training fibres in view, and we know how the corrected surfaces do on all four questions (docs/RESULTS.md, section 3).

## A whole prize scroll: the plan

*Written on 29 December 2026, 21:15 UTC, before the first step.*

**Question.** Nobody has fitted a whole prize scroll with our automatic inputs yet. Does the team's fitter get through, and is the result better or worse than what it was given?

**Scroll.** PHerc. 1203, the smallest of our three whole ones (18,001 planes): its model fits on a card of 32 GB.

**Inputs.** What `turnlinks.py fit-inputs` writes from our run with sheetwalk as a witness (821,679 rays, 2,898 patches, outer shell, 2,860 pieces of relative windings), and the team's surface normals. No mark of a person, no fibre.

**Settings** ([both stages](../fit/settings), PHerc1203). The team's recipe FR20, 10,000 and 15,000 steps, seed 1. Different: a lattice of 24 voxels instead of 20, the size of this scroll, weight 36 for the rays as in arm D, shell and overlaps of patches on. If 500 steps show that it cannot end by 03:45 UTC: 6,000 and 9,000.

**How it is asked.** Its closed windings (spliced onto the patches, as the fitter writes them for reading) beside TurnLinks alone, TurnLinks with sheetwalk, and sheetwalk, by `src/eval/by_patches.py` with sheetvote's patches, where all four have a winding: area on one winding, touching patches one apart, same number at 10 to 15 mm. Also the number of windings, the share of the area that has one, and the distance to the nearest detected sheet.

**What counts.** Better: area and touching patches both above TurnLinks with sheetwalk. Worse: both below. Otherwise mixed. We report it whatever comes out. Before, we ran up to 260 steps with a third of the scroll, to test the machine, and scored nothing.

*Added on 30 December 2026, 03:32 UTC.* The first step was on 29 December at 23:39 UTC, the last on 30 December at 03:03. Before the first step the inputs were made again: the closed windings of our whole scrolls had a fault. From one plane to the next their columns had slipped along the sheet, so that 8 % of the cells were stretched over more than three steps and lay beside it. From the mended windings came 3,041 patches (1,999 cm²) instead of 2,898 (2,166 cm²). Rays, outer shell, relative windings and axis came out the same, file by file. After 500 steps it did 3.7 steps per second, so it ran in full, 10,000 and 15,000 steps. Settings, steps and measure are those of the plan.

### What came out

**The team's fitter gets through on a whole prize scroll with nothing but automatic inputs. But its result is worse than what it was given.** Area on one winding and touching patches are both below TurnLinks with sheetwalk, by 9.1 points (90 % interval 8.8 to 9.4) and by 1.8.

| PHerc. 1203, 12,633 patches of sheetvote | closed windings | share of the area that has one | area on one winding | touching patches one apart | same number at 10 to 15 mm | median distance to a detected sheet, and share within 63 µm |
|---|---:|---:|---:|---:|---:|---:|
| sheetwalk | 103 | 95.6 % | 87.4 % | 93.2 % | 80.5 % | 16 µm, 82 % |
| TurnLinks alone | 88 | 94.1 % | 90.6 % | **93.6 %** | 80.8 % | 17 µm, 79 % |
| TurnLinks with sheetwalk | 92 | 95.9 % | **91.1 %** | 92.6 % | **84.7 %** | 17 µm, 79 % |
| the fit | 95 | 93.2 % | 82.0 % | 90.8 % | 73.3 % | 34 µm, 60 % |

*The three middle columns only where all four have a winding (85.7 % of the area). By chance, with the same windings moved by 0.1 to 0.6 mm, 55 to 67 % lie within 63 µm of a detected sheet. The windings of TurnLinks are those that are published now; the inputs of the fit came from the version before (29 December, 23:29 UTC). The fit's windings before they are laid onto the patches give the same numbers.*

**It took** 3 hours 26 minutes on one RTX 5090, with a slow and busy processor: 90 minutes for the first stage, 116 for the second. At most 18.5 GB of the card and 10 GB of main memory. The loss went from 3,031 at the first step to 83 after 10,000 and 57 at the end.

**Where it loses** (looked at afterwards, not in the plan). The fit is behind TurnLinks with sheetwalk in all 18 bands of 9 mm, most of all at the top, where only an open arc is left of the roll (68 against 92 %). And it holds on to what it was given. On our patches, where 65 % of the area of the test lies, it has 90.9 % on one winding (ours 95.5). Beside them it has 65.6 % (ours 83.3), no more than the same patches get by chance. Our patches cover a fifth of the windings, only the sure places. The rays say how many sheets lie between two places, not where one lies. So between the patches the fit loses the sheet.

**What to take from it.** Until somebody has traced fibres in such a scroll, use the closed windings, not a fit made from them.

### What mended it

*Added on 30 December 2026, 07:55 UTC. This was not in the plan. We looked at it after the first result: one run, one scroll.*

The fit had lost the sheet where it had no patches. So we gave it more of them and left everything else as it was: the windings behind the inputs, rays, outer shell, relative windings, seed, and the settings but for the number of steps. The patches now come from places where a sheet was detected on 40 instead of 70 % of the vertices around, with a trust of 60 instead of 85 %. That makes 4,048 patches with 8,352 instead of 1,999 cm², four fifths of our windings instead of a fifth. These limits are the first ones that we tried. There was time for a short run only: 6,000 steps in the first stage and 5,000 in the second, instead of 10,000 and 15,000, and what the recipe changes on the way comes earlier by as much.

| | steps | share of the area that has a winding | area on one winding | touching patches one apart | same number at 10 to 15 mm |
|---|---:|---:|---:|---:|---:|
| **After the first stage:** the fit above | 10,000 | 93.2 % | 80.5 % | 90.7 % | 72.7 % |
| with more patches | 6,000 | 96.1 % | 89.8 % | 92.3 % | 83.0 % |
| *TurnLinks with sheetwalk* | | 95.9 % | 90.8 % | 92.6 % | 84.0 % |
| **After both stages:** the fit above | 25,000 | 93.2 % | 81.6 % | 90.7 % | 73.3 % |
| with more patches | 11,000 | 96.2 % | 90.1 % | 92.4 % | 83.2 % |
| *TurnLinks with sheetwalk* | | 95.9 % | 90.8 % | 92.6 % | 84.0 % |

*The three last columns only where all three of a block have a winding (89 % of the area), so they differ a little from the table above.*

**The fit now comes within 0.7 points of the windings that it was given** (90 % interval 0.6 to 0.7), and does not reach them: it is a little behind in all 18 bands of 9 mm, by 0.1 to 4 points. Against the fit above it is ahead in all 18. Beside the patches of the first run, where the fit above has 64.8 % on one winding, it has 81.6 (our windings 82.8). Its distance to the nearest detected sheet is 22 µm in the median, instead of 34 (our windings 17).

So it was the inputs and not the fitter: `fit-inputs` had been too careful. It now hands over these patches. What this does not show: that a fit finds more than it is given. Four fifths of our windings are now in its inputs, and where they are wrong, it follows them.
