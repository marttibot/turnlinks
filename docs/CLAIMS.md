# The main numbers, measured again

On 31 December 2026 one workflow has measured the main numbers of these pages again, three times, on GitHub's own machines (four cores, no graphics card), from files that anybody can fetch: this repository, [turnlinks-data](https://github.com/marttibot/turnlinks-data), the open data of the Vesuvius Challenge, and the releases of the unrollings that are compared. The unrollings themselves are taken as they were published; every correction with fibres is made again from the start, and every evaluation. These are the runs of [14:37](https://github.com/marttibot/turnlinks/actions/runs/52983127434), [16:25](https://github.com/marttibot/turnlinks/actions/runs/52999241001) and [22:01 UTC](https://github.com/marttibot/turnlinks/actions/runs/53045243158) (GitHub shows their tables and logs only to people who are signed in; the first and the last are copied below), and this is [the workflow](../.github/workflows/claims.yml).

**Do it yourself:** fork this repository and leave the copy public (in a private one the machines are not free). Open *Actions* in it, press the green button that allows its workflows, choose *The main numbers, measured again*, and press *Run workflow*. It costs nothing and takes about two hours. The same table stands at the end of your run. The two later runs differ from the one of 14:37 UTC by 0.3 points and by one fibre at most, except for the surfaces that are only renumbered (the reason is at the end of this page).

| | measured first | 31 December, 14:37 UTC | 31 December, 22:01 UTC |
|---|---:|---:|---:|
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `scrollturns` → corrected ↓ | 19 → 2 of 172 | 19 → 2 of 172 | 19 → 2 of 172 |
| their points on a wrong winding ↓ | 18.9 → 12.2 % | 18.8 → 12.3 % | 18.8 → 12.3 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | 3; 12.6 % | 2; 12.5 % | 2; 11.9 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `AxWraps` → corrected ↓ | 21 → 4 of 172 | 21 → 4 of 172 | 21 → 4 of 172 |
| their points on a wrong winding ↓ | 20.1 → 14.4 % | 20.1 → 14.4 % | 20.1 → 14.4 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | 4; 13.3 % | 4; 13.0 % | 4; 13.0 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `pelurus` → corrected ↓ | 21 → 8 of 172 | 21 → 8 of 172 | 21 → 8 of 172 |
| their points on a wrong winding ↓ | 21.1 → 17.6 % | 21.1 → 17.6 % | 21.1 → 17.6 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | – | 8; 17.3 % | 9; 16.9 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `max-unroll-24` → corrected ↓ | 109 → 18 of 172 | 109 → 19 of 172 | 109 → 18 of 172 |
| their points on a wrong winding ↓ | 64.9 → 21.5 % | 64.9 → 21.6 % | 64.9 → 21.5 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | – | 19; 20.9 % | 19; 20.9 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `max-unroll-29` → corrected ↓ | 131 → 43 of 172 | 131 → 40 of 172 | 131 → 39 of 172 |
| their points on a wrong winding ↓ | 78.9 → 35.1 % | 78.4 → 34.5 % | 78.4 → 34.5 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | – | 39; 34.2 % | 39; 34.2 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `VOLUTA` → corrected ↓ | 95 → 37 of 172 | 95 → 35 of 172 | 95 → 35 of 172 |
| their points on a wrong winding ↓ | 61.7 → 30.1 % | 60.7 → 30.0 % | 60.7 → 29.8 % |
| the same two, if its surfaces stay as they are and only their numbers change ↓ | – | 33; 29.0 % | 33; 29.0 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 22 fibres on a wrong winding ↓ | 15.3 → 11.5 % | 15.3 → 11.5 % | 15.3 → 11.5 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 51 lines within a quarter winding ↑ | 74.9 → 75.5 % | 74.9 → 75.5 % | 74.9 → 75.5 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 51 lines within half a winding ↑ | 91.4 → 93.1 % | 91.4 → 93.1 % | 91.4 → 93.1 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: area of 597 patches on one winding ↑ | 81.0 → 82.4 % | 81.0 → 82.4 % | 81.0 → 82.4 % |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): area of a patch of sheet on one winding ↑ | 86.0 → 89.7 %; ahead in 13 of 13 | 86.1 → 89.7 %; ahead in 13 of 13 | 86.0 → 89.6 %; ahead in 13 of 13 |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): touching patches one winding apart ↑ | 94.4 → 95.3 %; ahead in 8 of 13 | 94.4 → 95.3 %; ahead in 8 of 13 | 94.3 → 95.2 %; ahead in 8 of 13 |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): the same number at 10 to 15 mm ↑ | 71.8 → 74.1 %; ahead in 10 of 13 | 71.6 → 73.4 %; ahead in 10 of 13 | 71.5 → 73.4 %; ahead in 10 of 13 |
| **Pairs of human marks in Scroll&nbsp;1** counted right, without having seen one: all ↑ | 91.4 % of 8,156 | 91.1 % of 8,156 | 91.4 % of 8,156 |
| **Pairs of human marks in Scroll&nbsp;1** counted right, without having seen one: where our own trust is 90 or more ↑ | 98.3 %, 55 % of them | 98.3 %, 55 % of them | 98.3 %, 55 % of them |
| **The team's fibres of PHerc.&nbsp;332**, given one by one: sheet switches along them ↓ | 113 → 2, with the links 1 (306 fibres) | 113 → 2, with the links 1 (306 fibres) | 113 → 2, with the links 1 (306 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.05, 9 | 0.04, 5 | 0.07, 5 |
| seconds for a fibre that changes a number: half of them within, nine in ten within ↓ | 0.4, 2.0 | 0.4, 2.1 | 0.4, 2.1 |
| **The team's fibres of PHerc.&nbsp;1451**, given one by one: sheet switches along them ↓ | 187 → 0 (759 fibres) | 187 → 0, with the links 0 (759 fibres) | 187 → 0, with the links 0 (759 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.10, 44 | 0.08, 21 | 0.08, 22 |
| seconds for a fibre that changes a number: half of them within, nine in ten within ↓ | 0.3, 1.4 | 0.3, 1.4 | 0.3, 1.4 |
| **The team's fibres of Scroll&nbsp;1**, given one by one: sheet switches along them ↓ | 182 → 4 (910 fibres) | 180 → 4, with the links 4 (910 fibres) | 180 → 4, with the links 4 (910 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.39, 47 | 0.19, 27 | 0.36, 40 |
| seconds for a fibre that changes a number: half of them within, nine in ten within ↓ | 1.4, 7.9 | 0.9, 6.2 | 1.5, 7.7 |

*The row of `sheetwalk` in the five rounds on the start page is not in this table. It was measured once, on 1 January, in [a run of its own](https://github.com/marttibot/turnlinks/actions/runs/53092903231).*

*↓ less is better, ↑ more is better. Measured first: on 28 to 31 December, on our own machines or in earlier runs. For the fibres that were held back the other pages quote the run of 14:37 UTC now, and for the surfaces that are only renumbered the one of 22:01 UTC. Fibres held back: [how](RESULTS.md#the-teams-benchmark-for-every-unrolling). "The same two, if its surfaces stay as they are": how many of the fibres lie mostly on a wrong winding, and the share of their points that does, if the other unrolling is [only renumbered](SURFACES.md#or-as-it-is-only-renumbered---renumbered) instead of being replaced by our closed windings. max-unroll-24 and -29: its versions of 24 and 29 December. For the pages we had cut the newer one into windings ourselves; here it is taken as its author has cut it since, so its own numbers differ, too. AxWraps and pelurus: both of 31 December. VOLUTA: its latest release, without the table of offsets that it has published since. The benchmark: [the team's four questions](RESULTS.md#the-teams-benchmark-for-every-unrolling), asked of the closed windings in the data. Prize scrolls: [the three measures](PRIZE_SCROLLS.md#how-good-are-the-numbers). In these runs each scroll is evaluated in four parts of its height, so that it fits into the memory of such a machine: a patch that crosses a border counts twice, and long patches are cut, which lowers the measure over 10 to 15 mm (ours by 1.3 points). The team's fibres: the three scrolls that can be downloaded solved, before any fibre; PHerc. 139 and MANB are not among them. The team's stores grow, so there can be more fibres now. Seconds depend on the machine.*

**What this does not cover.** The [spiral fits](RESULTS.md#in-the-teams-own-spiral-fit) need a graphics card for hours ([how to repeat them](../fit/README.md)). What happens inside VC3D itself is tested [after every change of the program](../.github/workflows/vc3d.yml), on such a machine, in the VC3D that the team has published last. The rounds with held-back fibres look at PHerc. 332 alone: only there have people given many fibres their winding number.

**It has found three mistakes of ours already.** The first run, in the night to 31 December, gave 13.3 instead of 12.2 % for the first unrolling. A change that we had made on 30 December for the prize scrolls had cost a point in this finer scan. [It is mended, and this is what each part of it did](CHOICES.md#how-far-from-a-fibre). The run of 14:37 UTC gave 91.1 instead of 91.4 % for the pairs of marks in Scroll 1, with 37 of 8,156 answers fewer. Since noon of that day a surface is read at finer steps, and the 24 nearest points of it that a place looks at did not reach as far any more. That is [mended](../src/eval/windings.py), too, and since the run of 16:25 UTC it is 91.4 % again. The third was in the reading of surfaces that are only renumbered. Their pieces may begin anywhere, and our reader had to guess at which angle the windings begin to count. In [a test with few fibres](RESULTS.md#how-many-fibres-does-it-take) it once guessed so wrong that half of the points seemed to lie on a wrong winding. The pieces say it themselves now, and the run of 22:01 UTC gives 11.9 instead of 12.5 % for scrollturns, and 16.9 instead of 17.3 % for pelurus.
