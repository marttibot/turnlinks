# The main numbers, measured again

On 31 December 2026 one workflow has measured the main numbers of these pages once more, on GitHub's own machines (four cores, no graphics card), from files that anybody can fetch: this repository, [turnlinks-data](https://github.com/marttibot/turnlinks-data), the open data of the Vesuvius Challenge, and the releases of the unrollings that are compared. The unrollings themselves are taken as they were published; every correction with fibres is made again from the start, and every evaluation. [This is the run](https://github.com/marttibot/turnlinks/actions/runs/52867303096) (GitHub shows its table and its logs only to people who are signed in; the table is copied below), and [this is the workflow](../.github/workflows/claims.yml).

**Do it yourself:** fork this repository and leave the copy public (in a private one the machines are not free). Open *Actions* in it, press the green button that allows its workflows, choose *The main numbers, measured again*, and press *Run workflow*. It costs nothing and takes about an hour and a half. The same table stands at the end of your run.

| | on the pages | measured again, 31 December |
|---|---:|---:|
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `scrollturns` → corrected ↓ | 19 → 2 of 172 | 19 → 2 of 172 |
| their points on a wrong winding ↓ | 18.9 → 12.2 % | 18.9 → 12.3 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `max-unroll-24` → corrected ↓ | 109 → 18 of 172 | 109 → 19 of 172 |
| their points on a wrong winding ↓ | 64.9 → 21.5 % | 64.9 → 21.5 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `max-unroll-29` → corrected ↓ | 131 → 43 of 172 | 137 → 40 of 172 |
| their points on a wrong winding ↓ | 78.9 → 35.1 % | 81.7 → 34.5 % |
| **Held-back fibres of PHerc.&nbsp;332** that lie mostly on a wrong winding: `VOLUTA` → corrected ↓ | 95 → 37 of 172 | 95 → 35 of 172 |
| their points on a wrong winding ↓ | 61.7 → 30.1 % | 61.0 → 30.0 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 22 fibres on a wrong winding ↓ | 15.6 → 11.5 % | 15.6 → 11.5 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 51 lines within a quarter winding ↑ | 74.8 → 75.5 % | 74.8 → 75.5 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: points of 51 lines within half a winding ↑ | 91.3 → 93.1 % | 91.3 → 93.1 % |
| **The team's benchmark** of PHerc.&nbsp;332, `scrollturns` → corrected: area of 597 patches on one winding ↑ | 80.9 → 82.4 % | 80.9 → 82.4 % |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): area of a patch of sheet on one winding ↑ | 86.0 → 89.7 %; ahead in 13 of 13 | 86.1 → 89.6 %; ahead in 12 of 12 |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): touching patches one winding apart ↑ | 94.4 → 95.3 %; ahead in 8 of 13 | 94.7 → 95.2 %; ahead in 7 of 12 |
| **Whole prize scrolls**, `sheetwalk` → TurnLinks with it as a witness (medians): the same number at 10 to 15 mm ↑ | 71.8 → 74.1 %; ahead in 10 of 13 | 73.0 → 74.7 %; ahead in 9 of 12 |
| **Pairs of human marks in Scroll 1** counted right, without having seen one: all ↑ | 91.4 % of 8,156 | 91.4 % of 8,156 |
| **Pairs of human marks in Scroll 1** counted right, without having seen one: where our own trust is 90 or more ↑ | 98.3 %, 55 % of them | 98.3 %, 55 % of them |
| **The team's fibres of PHerc.&nbsp;332**, given one by one: sheet switches along them ↓ | 113 → 2, with the links 1 (306 fibres) | 113 → 2, with the links 1 (306 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.05, 9 | 0.05, 5 |
| seconds for a fibre that changes a number: half of them within, nine in ten ↓ | – | 0.4, 2.0 |
| **The team's fibres of PHerc.&nbsp;1451**, given one by one: sheet switches along them ↓ | 187 → 0 (759 fibres) | 187 → 0, with the links 0 (759 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.10, 44 | 0.08, 21 |
| seconds for a fibre that changes a number: half of them within, nine in ten ↓ | – | 0.3, 1.4 |
| **The team's fibres of Scroll&nbsp;1**, given one by one: sheet switches along them ↓ | 182 → 4 (910 fibres) | 180 → 4, with the links 4 (910 fibres) |
| seconds for a fibre: half of them within, the slowest ↓ | 0.39, 47 | 0.27, 35 |
| seconds for a fibre that changes a number: half of them within, nine in ten ↓ | – | 1.4, 7.9 |

*↓ less is better, ↑ more is better. Fibres held back: [how](RESULTS.md#the-teams-benchmark-for-every-unrolling). max-unroll-24 and -29: its versions of 24 and 29 December. The newer one was one long strip (its author has cut it into windings since), and a newer program of ours cuts it here than for the pages, so its own numbers differ, too. VOLUTA: its latest release, without the table of offsets that it has published since. The benchmark: [the team's four questions](RESULTS.md#the-teams-benchmark-for-every-unrolling), asked of the closed windings in the data. Prize scrolls: [the three measures](PRIZE_SCROLLS.md#how-good-are-the-numbers). On the pages all 13 count, in this run twelve: PHerc. 268 was finished a few hours later. In this run each scroll is evaluated in four parts of its height, so that it fits into the memory of such a machine: a patch that crosses a border counts twice, and long patches are cut, which lowers the measure over 10 to 15 mm (ours by 1.3 points). The team's fibres: the three scrolls that can be downloaded solved, before any fibre; PHerc. 139 and MANB are not among them. The team's stores grow, so there can be more fibres now. Seconds depend on the machine. The times of the fibres that change a number come from [another run](https://github.com/marttibot/turnlinks/actions/runs/52871904855).*

**What this does not cover.** The [spiral fits](RESULTS.md#in-the-teams-own-spiral-fit) need a graphics card for hours ([how to repeat them](../fit/README.md)). What happens inside VC3D itself is tested [after every change of the program](../.github/workflows/vc3d.yml), on such a machine, in the VC3D that the team has published last. The rounds with held-back fibres look at PHerc. 332 alone: only there have people given many fibres their winding number.

**It has found a mistake of ours already.** The first run, in the night to 31 December, gave 13.3 instead of 12.2 % for the first unrolling. A change that we had made on 30 December for the prize scrolls had cost a point in this finer scan. [It is mended, and this is what each part of it did](CHOICES.md#how-far-from-a-fibre).
