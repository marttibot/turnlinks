# Where two unrollings part, on whose sheet does the papyrus run on?

*Written on 31 December 2026, @TIME@ UTC, before the papyrus was asked at any border in this way.*

**The question.** On patches of sheet TurnLinks holds together better than [sheetwalk](https://github.com/musicowololo-source/sheetwalk) in all 13 scrolls of the 2027 Grand Prize. But where the two part, who is right? A patch cannot say, and no person has checked. [Two AI readers](../../docs/PRIZE_SCROLLS.md#a-blind-test-in-the-scan) at 120 places found no difference; they could have seen only a large one. Now a program asks the scan itself, at thousands of places.

**How.** [`runs_on.py`](../../src/eval/runs_on.py) says it in full. The fibres of a sheet run along the winding for centimetres, each at a height of its own, so from top to bottom a sheet has a pattern like a bar code. At a border the two unrollings have the same papyrus on one side, and beyond it each has a sheet of its own. Three strips are cut out, 3 mm wide, half a millimetre from the border: the common one, that of the one, that of the other. *Together* says how far the pattern goes on from the common strip into either: 1, it is the same; 0, they know nothing of each other.

**How the measure was chosen.** Only at places where both unrollings agree, @CALM@ of them in the 13 scrolls ([the run](@LOOK@)): the depths, the fineness of the pattern and how its slope is found, in which the same sheet stands out best from the sheet of another place. @CHOSEN@

**First, where people know the answer** ([`grain_runs_on.py`](../../src/eval/grain_runs_on.py)). In PHerc. 332, PHerc. 1451 and Scroll 1 people have traced fibres. Where an unrolling changes its number along one, it is wrong, and TurnLinks with all these fibres has the right sheet there. Does the papyrus say so, too? The traced fibres themselves are left out, 1 mm above and below; only the papyrus between them is asked. (A first version of this test, [planned here](https://github.com/marttibot/turnlinks/blob/04ab9cb/.github/grain/PLAN.md), could not tell: 194 places, +0.058 before the fibres and +0.062 after them. It compared strips of a fixed place, so that it could use only one place in seven, and there both sheets were mixed. The program was mended with drawn patterns in the place of the scan, and at places without a border. So the places along the fibres are asked for the second time.)

**Then, where nobody knows.** All 166 parts of the 13 scrolls, 120 borders between TurnLinks (as published, with sheetwalk as a witness) and sheetwalk in each, drawn by lot, and 40 places where they agree. Both are treated alike in everything: with a pattern drawn by the numbers of the one in the place of the scan the program finds for it at 50 of 50 borders, with one drawn by the other's at 0 of 50.

**The rule.** 95 % intervals, areas (a quarter of a turn in a part, or in 5 cm of height) drawn again as a whole; every place counts by its height.

- *People:* the measure can be trusted if along the fibres, in the three scrolls together, TurnLinks after them is ahead of the other unrollings and the interval leaves out zero. If not, the rest is only printed, not used.
- *Prize scrolls:* the papyrus sides with TurnLinks, or with sheetwalk, if the lead over all 13 scrolls together leaves out zero; else there is no difference to be seen. Each scroll by itself is given, too.
- *Void* if the papyrus runs on by less than 0.05 where the two agree.

**Forecast.** Where people know: @F1@. In the prize scrolls TurnLinks has 55 % of what runs on, since the blind readers found 49 and 57 %.

**What it cannot say.** Borders lie where the papyrus is pressed or torn, so *together* will be lower there than where the two agree, for both. TurnLinks looks at the fibres of the scan, too, when it weighs the link between two neighbouring pieces of sheet, but only in the half millimetre at the cut between them, which is left out here. And at a border both can be wrong.

Published either way. Numbers only: no places along the traced fibres, and no pictures.
