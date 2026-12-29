# The team's own spiral fit of PHerc. 332, with TurnLinks' constraints: the plan

Written on 29 December 2026, 07:40 UTC, before the first of these fits was scored. Results go into docs/RESULTS.md, whatever they are.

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

The settings for rays and patches are those of scrollturns' fit D, those for numbers those by which FR20 reads the team's own absolute windings (weight 15, 64 collections of 8 points a step). Nothing was tuned, and nothing will be changed after the first score.

**What is compared.** First T with N: the two differ by nothing but TurnLinks and the fibres it was given. The measure that counts most is the share of points of the 22 held-back fibres on a wrong winding (mean of the fibres), because it is the only one that covers the whole scroll. Then the lines (within a quarter and half a winding) and the area of the held-back patches. Then T with FR20 by the team's `promote.py`. Every run is reported, also those that turn out worse.

**What TurnLinks changes here.** Of the 9,759 numbers 315 become others. Of 3.4 million steps from one crossing to the next on the rays 0.6 % become others. 2,488 of the 12,456 patches lie on two windings by its count and are cut in two. At the 20,930 numbered points of the training fibres (given to TurnLinks) scrollturns' surfaces have the team's number at 89.9 %, the corrected ones at 94.2 %, asked only where a surface lies within 58 µm.

**What has been seen before.** The 22 fibres, 51 lines and 597 patches that the team holds back went into none of these inputs. But TurnLinks' settings for this scroll were chosen in earlier work with the lines and the numbered training fibres in view, and we know how the corrected surfaces do on this benchmark (docs/RESULTS.md, section 3).
