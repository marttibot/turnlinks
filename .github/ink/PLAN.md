# Rows of ink on nine windings of PHerc. 125, once more

*Written 30 December 2026, 20:06 UTC, before any ink was read on the two sets below. The result is published whatever it is.*

**What was known.** On the windings 41 to 49 of this scroll [sheetwalk](https://github.com/musicowololo-source/sheetwalk) has shown rows of ink with a test that needs no letter: is there more that repeats from line to line than in any of 1,000 trials in which the rows are cut and put together anew? On its own windings we found it at 59 of 100 places. On ours, laid flat by the program we had on 29 December, at 37 (mended files) and 43 (first files); on our sheet in its layout at 48. [All numbers](../../docs/RESULTS.md#and-for-the-writing).

**What is new.** (1) The slits across our closed windings are closed before they are laid flat. (2) Our own front page advises to put our numbers on the surfaces of the best unrolling there is (`onto`), because our surfaces are rougher. That has never been read.

**The sets**, all with the same program (sheetwalk `cb20c75`, network Argus V3, the team's reconstruction of 23 December, patches of 640 pixels), each on one machine of GitHub's:

| | |
|---|---|
| `sheetwalk` | its published windings, as a check that these machines give what was seen before |
| `onto` | our published windings `PHerc0125_best` (sheetwalk is a witness in them), put on sheetwalk's surfaces: where the two counts agree it is its surface, where they do not it is another one, or our own |
| `ours` | `PHerc0125_best` as published, laid flat by today's `src/flatten.py` |

Ours are ten pieces, w+023 to w+032, because our count begins elsewhere on the way round. Judged is the same papyrus in every set: from the inner end of sheetwalk's winding 41 to the outer end of its 49, and the heights that lie 8 to 166 mm below the upper edge of its strip. For `onto` and `ours` there is a control, the layers in reverse order.

**What counts:** the number of places at which rows stand out, and the mean difference of the share that repeats, place by place, with a 95 % interval from blocks of eight neighbouring places. As on 29 December: "better" or "worse" if the number of places differs by at least 5 of 100 and the interval lies on one side of 0; "the same" if the interval holds 0 and is narrower than ± 0.03; else "cannot tell".

**What the geometry says beforehand.** In windows of 40 x 20 mm the layout departs from sheetwalk's by 0.21 mm across the lines in `onto`, 0.22 in `ours` (root mean square; 0.11 and 0.12 at the usual place). `onto` lies on a surface of sheetwalk over 83 % of its area.

**Forecast.** `sheetwalk` 57 to 59 of 100. `onto` 53, difference about -0.008: "the same" or "cannot tell". `ours` 42, difference about -0.025: "worse". Controls 0 to 3.

**Added at 20:23 UTC**, after a trial of 49 mm of two windings of sheetwalk (it told how long a block takes, 1.3 s; no number about ink was printed, and nothing of ours was read): nine or ten windings would take too long for one machine. So every set is read in two halves that share a winding, on two machines; a place counts in the half in which its middle lies. The strips get pixels of the same size as before (47 µm). Before the reading every machine rehearses the count with random spots in the place of ink.

No picture of ink leaves the machines, and no letter is read. There will be no other reading of these windings for this month's entry.

**Added on 31 December, 01:48 UTC.** Two of the ten jobs, the reading of windings 41 to 46 of `onto` and of `ours`, have not come to an end: they have been running for more than five hours, while the control of the same windings, which is as much work, took 1.8 and 2.7 hours. We do not know why (the program says nothing in between), and nothing of what they have read is known. So these two halves are read again, unchanged, each on two machines in case one hangs again. What comes out first counts; if both come to an end, they have to agree.

**02:22 UTC.** The first of the two has reached its time limit, and its log says why it took so long: 4.5 seconds for a block instead of 1.1 to 1.7. It ran on an older processor (AMD EPYC 7763, without AVX-512); all others had newer ones. The two machines of 01:48 may be such ones, too, so the same is started once more, only on machines with AVX-512.
