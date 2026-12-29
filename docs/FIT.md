# The team's own spiral fit of PHerc. 332, with TurnLinks' constraints: the plan

Written on 29 December 2026, 07:40 UTC, before the first of these fits was scored; the first version is in the history of this file. This second one, still from before the first score, makes the sentences more exact that a reviewer (Astra, another AI agent) found too broad, and settles how the runs are compared. Inputs and settings are those of the first version. Results go into docs/RESULTS.md, whatever they are.

**Question.** An annotator's fibres already go into the fit. Does it help the fit any further if TurnLinks takes the same fibres in first, solves the winding numbers of the whole scroll with them, and hands the fit the corrected numbers?

**Program, recipe, scoring.** The team's fitter at the commit of its published fits (villa 0bddf2757) with the settings of its present base NTW: the published FR20 settings and `input_use_tracks` false; 10,000 + 15,000 steps, seeds 1 and 2. The runner is the team's `fr20/scripts/run_main.sh`; a list of what had to change stands in our copy. The scores come from its frozen scorer, unchanged. On our machine (two RTX 5090) the scorer gives the published FR20 again: 4,139 values, no difference.

**Five sets of inputs.** The base in all of them is the team's store `m1121seam22_wc21.vcobj` as it is: its patches, strips, anchors and all of its training fibres.

| | rays and patches added | winding numbers added | what it shows |
|---|---|---|---|
| NTW | none | none | the team's present base, for which no score files are published |
| D | those of scrollturns 0.1.0, as released | none | fit D of its author again (68.2, 68.4 % within a quarter winding on his machine) |
| N | the same | on 9,759 of these patches, one each, as scrollturns counts them | what whole-scroll numbers do without anybody's marks |
| T | the same, corrected by TurnLinks | on the same 9,759 places, as TurnLinks counts them after it has taken in the 244 training fibres | what TurnLinks adds |
| S | as in T | as in T, but only the 5,229 places where TurnLinks gives its own number 80 % or more | whether its measure of confidence is worth something |

N adds scrollturns' numbers directly. T first uses the 244 training fibres to correct the numbers, the rays and the patches; the fit has these fibres in both. So T against N shows what it is worth to work them in on the whole scroll before the fit starts. It does not show what TurnLinks does without any fibre: that run is missing here, and so is a random half of T's numbers as a control for S, which has fewer numbers than T and not only surer ones.

The settings for rays and patches are those of scrollturns' fit D, those for numbers those by which FR20 reads the team's own absolute windings: weight 15, 64 collections of up to 8 points a step, which the fitter scales to 52 for this scroll. It draws them from the team's 209 collections and the new ones alike (N and T 1,336 collections with 9,759 points, S 1,330 with 5,229), so with the new numbers the team's own are drawn about seven times less often. No setting was chosen, and none will be, by a score of these fits.

**What is compared.** The first question is T against N, and the first measure the share of points on a wrong winding on the 22 held-back fibres: of every fibre its share, the mean of the 22, T less N for seed 1 and for seed 2, and the mean of these two differences (below 0: TurnLinks helps). Both seeds are shown, with all 22 fibres, and how far the mean moves if any one fibre is left out; if the two seeds differ in sign, we call it undecided. These fibres are a sample, 22 of them, but they also lie where the 51 lines do not reach. After that, in this order: the lines within a quarter and within half a winding, jumps along the fibres, the area of the held-back patches. Then the other pairs, D against NTW, N against D, S against T, and T against FR20 by the team's `promote.py`. A run that stops with an error is started again with the same seed and settings, and we say so. A run that ends with a bad score stands. Every run is reported, also those that turn out worse.

**What TurnLinks changes here.** Of the 9,759 numbers 315 become others. Of 3.4 million steps from one crossing to the next on the rays 0.6 % become others. 2,488 of the 12,456 patches lie on two windings by its count and are cut in two. How right are the two sets of surfaces at the 20,930 numbered points of the training fibres, which TurnLinks was given? scrollturns has the team's number at 17,895 of them (85.5 %), the corrected one at 19,120 (91.4 %). Where both have a surface within 58 µm of the point (16,592 points) it is 89.4 and 93.6 %.

**What has been seen before.** The 22 fibres, 51 lines and 597 patches that the team holds back went into none of these inputs. Earlier work did use this benchmark: TurnLinks' settings for this scroll were chosen with the lines and the numbered training fibres in view, and we know how the corrected surfaces do on all four questions (docs/RESULTS.md, section 3).
