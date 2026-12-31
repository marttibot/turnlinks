# Does the papyrus itself run on where a fibre has put a sheet right?

*Written on 31 December 2026, 07:15 UTC, before any place at which a number changes was looked at in this way.*

**The question.** Along a fibre that a person has traced the winding number may not change. Where it does, the unrolling goes over to another sheet. Once the fibre has been taken in, TurnLinks has another sheet there. Is it the right one? We asked [the writing](../writing/PLAN.md), and it could not tell: the lines in the public ink map of Scroll 1 are too faint for the test. Now we ask the papyrus. Its fibres run along the winding for centimetres, each at a height of its own, so from top to bottom every sheet has a pattern like a bar code.

**How the measure was chosen.** At 268 places along the fibres of three scrolls *where no number changes* we tried 72 measures ([the program](look.py), [the run](https://github.com/marttibot/turnlinks/actions/runs/52919432989)). Taken is the one that parts best, in the mean of the three scrolls, a sheet that is continued on the other side from the sheet of another place: the inner half of the sheet, 3 mm on either side, 1 mm away from the place, a pattern of 0.15 to 1.5 mm. How far the two sides go up and down together at the same height (1: they are the same; 0: they know nothing of each other):

| | PHerc. 332 | PHerc. 1451 | Scroll 1 |
|---|---:|---:|---:|
| the same sheet on either side | +0.19 | +0.17 | +0.11 |
| sheets of two places | 0.00 | 0.00 | −0.01 |

So a single place says little (the values scatter by 0.12 at full height), and many must be taken together.

**The test** is `src/eval/grain_runs_on.py`. Places: every one at which the number changes along a traced fibre that keeps its number for 1 cm on either side, for the numbers of TurnLinks before any fibre and for every other published unrolling that is in the download (PHerc. 332: two, PHerc. 1451: two, Scroll 1: six). Before: the sheet as that unrolling has it. After: as TurnLinks has it once it has taken in all fibres. Only the heights count at which the sheet has changed on one side and not on the other. **The traced fibres themselves are left out,** the one that leads to the place and all others, 1 mm above and below each: they run on because a person has followed them. What is compared is the papyrus between them.

**The rule,** for the other unrollings together, in each scroll and in all three:

- *the papyrus agrees with the repair* if the gain (after minus before) is above zero with 95 %, areas of 5 cm of height and a quarter of a turn drawn again as a whole; *disagrees* if it is below; else *cannot tell*.
- *ours is the right one of three sheets* if it fits better than the next sheets inward and outward, in the same sense.
- The test is *void* in a scroll if at the places where nothing changes the value is under 0.05 (blind), or if there the two views differ by more than 0.03.

**Forecast.** Where nothing changes: +0.15, +0.13, +0.08, a little less than above, since the traced fibres are left out. Before: +0.02. After: +0.10, +0.08, +0.05, because sheets are switched where the papyrus is pressed. Our sheet is the best of three at 45 % of the places (by chance 33 %).

**What it cannot say.** TurnLinks looks at the fibres in the scan, too, when it weighs the links between neighbouring pieces of sheet. So for our own numbers this papyrus is not a stranger. The change that is asked about here comes from the traced fibres, however, and those are left out.

Numbers only: the program prints no places, and no picture is kept.

## What came out

*Added on 31 December 2026, 08:25 UTC, after [the run](https://github.com/marttibot/turnlinks/actions/runs/52921761989). Everything above is as it was before.*

By the rule: **cannot tell,** in each of the three scrolls and in all together. The test is not void: where no number changes the papyrus runs on by +0.10 (PHerc. 332 +0.20, PHerc. 1451 +0.17, Scroll 1 +0.06).

| the other unrollings together | places | before | after | gain (95 %) |
|---|---:|---:|---:|---:|
| PHerc. 332 | 5 | −0.19 | −0.14 | +0.06 (−0.08 to +0.26) |
| PHerc. 1451 | 26 | +0.06 | +0.06 | 0.00 (−0.09 to +0.08) |
| Scroll 1 | 163 | +0.07 | +0.07 | 0.00 (−0.03 to +0.04) |
| all three | 194 | +0.06 | +0.06 | 0.00 (−0.03 to +0.04) |

Our sheet fits better than the next ones inward and outward (+0.06 against +0.02, lead 95 % +0.01 to +0.08), as the rule asks for "the right one of three", but the sheet that was there before fits as well.

**Why it could not tell.** The two halves had a fixed place, 1 to 4 mm to either side. But the line along which two unrollings part does not run straight up and down. So only 194 of 1,461 places could be used, 5 mm high in the median, and up to 40 % of the half that should have changed was still the same papyrus in both. We saw this only when we drew the pieces of sheet around some places of a prize scroll.


## Once more, with a better program

*Planned on 31 December 2026, 09:31 UTC, before the new program was run at any place where a number changes.*

**What is different** ([`runs_on.py`](../../src/eval/runs_on.py)). The line along which the two sheets part is followed up and down from the place, by the pieces of sheet that both unrollings have there and those that only the one or only the other has. The halves begin 1 mm beside this line, farther than our own solver has looked at the fibres (0.9 mm), and are 3 mm wide. In the common half only the pieces count that both have, in the other one only those that the one or the other has alone. Each sheet had been laid flat for itself, so the pieces that both have did not lie at quite the same place in both pictures; now they do.

**The measure was chosen again,** and by a stricter question: at places where no number changes and nobody doubts, does the papyrus of the common half run on in the sheet itself or in the *next* sheet, inward or outward, at the same height? 160 measures and two widths of the halves were tried, at 8 mm of height each, in the 13 prize scrolls ([the run](https://github.com/marttibot/turnlinks/actions/runs/52937744801)) and along the fibres of these three ([the run](https://github.com/marttibot/turnlinks/actions/runs/52937748896)). Taken is the best one in the mean of all 16 scrolls: two depths, just inside the sheet and its outer half; a pattern of 0.06 to 0.4 mm; every half says for itself how its fibres slope; and the best fit within 0.2 mm up and down counts. (So two sheets that have nothing to do with each other have about +0.15 now, not 0.)

| where nobody doubts | places | the sheet itself | the next one | a sheet somewhere else | the sheet is ahead of the next one at | its lead, in standard deviations of a single comparison |
|---|---:|---:|---:|---:|---:|---:|
| PHerc. 332 | 143 | +0.29 | +0.18 | +0.16 | 71 % | 0.56 |
| PHerc. 1451 | 142 | +0.26 | +0.18 | +0.13 | 70 % | 0.45 |
| Scroll 1 | 93 | +0.18 | +0.17 | +0.14 | 53 % | 0.07 |
| *the 13 prize scrolls, mean* | *2,328* | *+0.20* | *+0.16* | *+0.15* | *61 %* | *0.28* |

So a single place says little again, and in Scroll 1 this measure hardly knows a sheet from the next one.

**More places.** For PHerc. 332 three more published unrollings are looked at, VOLUTA and the two versions of max-unroll. Their places were not asked in the first test.

**The other places are asked for the second time,** and the first answer is known: no difference. The program was changed without looking at any of them.

**The rule.** For the other unrollings together, in PHerc. 332 and 1451 taken together: *the papyrus agrees with the repair* if the gain (after minus before) is above zero with 95 %, areas of 5 cm of height and a quarter of a turn drawn again as a whole; *disagrees* if it is below; else *cannot tell*. Scroll 1 is run and reported in the same way, but it does not count for this rule, because the measure is nearly blind there. *Void* in a scroll if at the places where nothing changes the two views differ by more than 0.03.

And one question more. TurnLinks looks at the papyrus itself when it links neighbouring pieces of sheet. So where it was wrong before the fibres, its wrong sheet may look right to this test, too. How far, the places of "TurnLinks before them" say. *If the papyrus runs on by more on TurnLinks' own wrong sheets than on those of the other unrollings (95 %), this test is no judge between TurnLinks and somebody else where nobody knows the answer, and we will not use it as one.*

**Forecast.** The other unrollings in PHerc. 332 and 1451: before +0.19, after +0.23, half of the lead that we see where nobody doubts, because sheets are switched where the papyrus is pressed. Scroll 1: no difference that can be seen. TurnLinks' own wrong sheets: a gain of +0.02.

*09:40 UTC, before any answer of this run was read: started again after a review by another AI agent. Of the two sheets only those heights count now that count in both, also where each half has a slope of its own. And the same is told beside it with a plainer measure, with one slope for all halves and nothing looked for up or down; the rule goes by the first.*

## What came out, the second time

*Added on 31 December 2026, 10:59 UTC, after [the run](https://github.com/marttibot/turnlinks/actions/runs/52940929051). Everything above is as it was before.*

By the rule: **cannot tell,** again. In PHerc. 332 and 1451, by which it goes, 104 places could be asked instead of 31, and the gain is +0.01 (95 % −0.01 to +0.04). **In Scroll 1, which does not count for the rule, the papyrus agrees with the repair,** by a little: +0.02 (+0.01 to +0.03) at 548 places, better at 303 of them and worse at 239. We had taken the measure to be nearly blind there, and expected nothing. With five times as many places it was not.

| the other unrollings together | places | before | after | gain (95 %) | better, worse | our sheet, the one next to it | where nobody doubts: the sheet itself, the next one |
|---|---:|---:|---:|---:|---:|---:|---:|
| PHerc. 332 | 56 | +0.14 | +0.17 | +0.03 (−0.01 to +0.06) | 32, 24 | +0.17, +0.12 | +0.28, +0.19 |
| PHerc. 1451 | 48 | +0.17 | +0.16 | −0.01 (−0.03 to +0.01) | 21, 27 | +0.15, +0.14 | +0.25, +0.18 |
| **these two together, the rule** | 104 | +0.15 | +0.17 | +0.01 (−0.01 to +0.04) | 53, 51 | +0.16, +0.13 | +0.26, +0.18 |
| Scroll 1 | 548 | +0.14 | +0.15 | +0.02 (+0.01 to +0.03) | 303, 239 | +0.14, +0.12 | +0.20, +0.16 |
| all three | 652 | +0.14 | +0.16 | +0.02 (+0.01 to +0.03) | 356, 290 | +0.14, +0.12 | +0.23, +0.17 |

*"Our sheet, the one next to it": only where the next sheets could be asked, too.* With the plainer measure the gain is +0.04 (−0.02 to +0.08) in PHerc. 332, 0.00 (−0.03 to +0.03) in PHerc. 1451 and +0.01 (0.00 to +0.02) in Scroll 1.

**The second question.** TurnLinks' own wrong sheets (27 places in the three scrolls) look righter to this test than those of the others, +0.18 against +0.14. That is not beyond chance (difference 95 % 0.00 to +0.09), but it is twice what a repair gains. So we do not use this test as a judge between TurnLinks and somebody else where nobody knows the answer. We had meant to ask it where TurnLinks and `sheetwalk` part in the prize scrolls, and have not done so.

**What we take from it.** A sheet somewhere else has +0.11 at such places. So where an unrolling changes its sheet, the pattern runs on only a little, also in the sheet that the fibre proves (+0.16), and less than where nobody doubts (+0.23, a sheet somewhere else +0.15). The papyrus may be pressed or broken at just these places, and that may be why programs go wrong there. The sum of hundreds of places speaks for the repair. A single one says nothing.

*11:18 UTC, added after a review by another AI agent: the places that are better or worse had been counted from rounded numbers, which left out ties. Counted exactly, the repair is better at 308 places of Scroll 1 and worse at 240, and in all three scrolls better at 361 and worse at 291. Where no number changes (1,235 places in the three scrolls) both views show the same sheet, so they cannot differ, and by the rule the test is not void.*
