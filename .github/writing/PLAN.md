# Do the lines of writing run on where a traced fibre has put a sheet right?

*Written on 31 December 2026, 05:48 UTC, before any ink was read for it. Its result is published here and in the results, whatever it is.*

**The question.** When an annotator saves a fibre, TurnLinks gives the pieces of sheet around it other numbers, not only those that the fibre touches. Is the sheet that comes out the right one, over the papyrus on either side? On Scroll 1 the writing can tell, because the team has published [a 3D map of its ink](https://scrollprize.org/data_browser/PHercParis4). Where a winding goes over to another sheet, the lines of writing break off. If the repair is right, they run on afterwards.

**What is compared.** Before: six unrollings of Scroll 1 by others, by the numbers that they give to the same pieces of sheet (sheetwalk, VOLUTA, turncount, scrollturns, the team's fit of September and its segments of July). After: TurnLinks, once it has taken in all fibres of the team's annotators, one after the other.

**The places.** Every place where the number of such an unrolling changes along a traced fibre, if it stays the same for 1 cm on either side (at most 400 for each unrolling, drawn by lot). There this unrolling goes over to another sheet. [The program](../../src/eval/lines_run_on.py) lays the sheet flat, 26 mm to either side, as this unrolling has it and as TurnLinks has it afterwards. One half of the two pictures is the same papyrus. The other half is another sheet now. Counted are only the heights at which this is so: 8 mm of them at least.

TurnLinks as it is before any fibre is asked in the same way, but there is next to nothing to ask: its number changes at 65 places along the fibres, and at only 2 of them there are 8 mm to compare.

**The measure.** In either half the ink is averaged along straight lines, 16 mm wide; 2 mm on either side of the place are left out, so that no letter lies in both halves. Lines of writing are waves of this profile.

- `together` (the one that counts): do the waves of the two halves go up and down together? 1 = at the same heights, 0 = they know nothing of each other. A mean over all places, each by its height, with a 95 % interval from 2,000 drawings of areas (3 cm of height, an eighth of a turn, 5 windings; once more with wide areas of 5 cm and a quarter of a turn over all windings).
- *Lines meet*: the new half fits the other one best when it is moved by 1 mm or less (of 2.6 mm to either side).
- The half that stays, and the slope of its lines, is read once for both. In the other half only that papyrus counts which both have, before and after, so that neither has more ink to go by.
- Only places count at which the half that stays has writing at all (its profile repeats after 4 to 7 mm, 0.3 or more). The numbers for all places are given, too.

**Three yardsticks.** *By chance:* the half that stays beside the new half of some other place. *The sheets beside it:* the same with the next sheet inward and the next one outward, at the same place. If the ink shone through, or if the lines of all sheets lay at similar heights, these would fit as well as the right one. *Where nobody doubts:* places on the same fibres where the number does not change for 2 cm.

**The rule,** for the six unrollings together, at the places with writing:

- The writing runs on *better* after the fibres if the 95 % interval of the gain in `together` lies above 0, by the areas and by the wide areas; *worse* if it lies below 0; else *cannot tell*.
- The new sheet is *the right one of three* if the 95 % interval of its lead over the sheets beside it, by wide areas, lies above 0.
- The test is void if the gain differs from 0 by more than 0.03 at the places where nothing changes.

**What the rehearsal says.** The same program ran on the same places, with lines drawn on every sheet in the place of the ink, at other heights than on the sheets beside it ([run](https://github.com/marttibot/turnlinks/actions/runs/52908128215)): for the six unrollings together, `together` is −0.29 before the fibres and +0.81 after them, at 351 places in 164 areas (gain 1.11, by wide areas 1.01 to 1.18). The lines meet at 19 and at 97 % of the places, by chance at 38 %. The new sheet is the best of three at 95 %. Where nothing changes it is +0.88 and +0.89. So the program finds it if lines run on. (Before the fibres it lies below 0 because the drawn lines of neighbouring sheets always lie at other heights. Real ones need not.)

**Forecast.** Real writing has gaps, and the ink map has holes, so we expect much less than with drawn lines: `together` about 0.05 before the fibres, about 0.3 after them, and about 0.4 where nothing changes. The lines meet at about 40 % of the places before, which is chance, and at about 60 % after. The new sheet is the best of three at about half of the places. We expect *better*, with a probability of about five in six.

**What it cannot say.** The ink map is the answer of a network, and it is weak where the papyrus is pressed. A person has traced across every one of these places, so this asks whether the repair is right beside the fibre, not whether TurnLinks finds the place by itself. And it asks the numbers that the six unrollings give to our pieces of sheet, not their own surfaces.

A second AI agent (Neon) has read the program twice as a hostile referee before any ink was read. The gap at the place, the one profile for the half that stays, the same papyrus before and after, the sheets beside it and the check for void are its demands.

No letter is read, and no picture of ink is shown or kept: counts only. The text of this scroll is reserved for others until 25 June 2027.

## What came out

*Added on 31 December 2026, 07:00 UTC, after [the reading](https://github.com/marttibot/turnlinks/actions/runs/52911116968). Everything above is as it was before.*

By the rule: **cannot tell.** The new sheet is not shown to be the right one of three, either.

| 213 places with writing, in 132 areas | `together` | the lines meet within 1 mm |
|---|---:|---:|
| as the six unrollings have the sheet | +0.01 | 44 % |
| as TurnLinks has it after the fibres | −0.01 | 40 % |
| the sheets beside it | −0.01 | |
| by chance | 0.00 | 38 % |
| where no number changes (491 places) | −0.01 | 30 % |

The gain is −0.01 (95 %: −0.08 to +0.06; by wide areas −0.07 to +0.07). The new sheet is the best of three at 48 of 190 places.

The last row says why. The test finds no lines that run on even where nobody doubts the sheet, where we had expected 0.4. So it is blind, and says nothing for the repair or against it. The rehearsal had shown that the program finds lines if they are as clear as drawn ones; it had not shown that those of the ink map are clear enough. We looked for a mistake afterwards, [only at places where no number changes](https://github.com/marttibot/turnlinks/actions/runs/52918149817), and found none: there is ink in the map (12 % of the papyrus is above 70 of 255), but two bands of 4 mm agree only if they lie side by side (+0.3), and at 16 to 32 mm from each other no longer (+0.01 to +0.03). Even at [a place where the eye follows two lines of writing](../../README.md#do-it-yourself) such bands agree by only about 0.2.
