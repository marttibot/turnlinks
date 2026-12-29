# Which way do the scrolls turn?

Follow the sheet from its inner end outward. In a cross-section of the volume as it is stored (z fixed, x to the right, y down) it goes round the core either clockwise or counter-clockwise.
This has to be known before a surface is made. With the wrong sense a surface must cross two sheets in every winding, and nothing in a local view shows it.

An AI model (Claude) followed the innermost sheet by eye in the 13 Grand Prize scrolls, at the heights where the core is open and the sheets hang free. It was given nothing but the CT: no configuration, no catalogue entry and no
result of TurnLinks. In 12 of the 13 it could follow the sheet for more than a whole winding. This is the best height of each:

![The innermost sheets of the Grand Prize scrolls](figures/directions.jpg)
*White dot: start, the free inner end of the sheet or the innermost place where it can be followed. The line changes its colour on the way outward, from violet to red. White lines: a second layer that starts at the core and ends soon.
CT: Vesuvius Challenge open data, CC BY-NC 4.0.*

| Scroll | Sense outward | Sure | Heights at which the sheet was followed (level-0 z), the best first | Windings at the best height |
|---|---|---|---|---|
| PHerc0125 | clockwise | 96 % | 14596; one winding each near 5250 and 20400 | 2.3 |
| PHerc0191 | clockwise | 98 % | 12264, 11592 | 2.5 |
| PHerc0211 | counter-clockwise | 98 % | 8503, 9003, 8003, 9253, 7259, 5645, 13337 | 4.4 |
| PHerc0257 | clockwise | 97 % | 10770, 10640; one winding near 3300 | 1.4 |
| PHerc0268 | likely clockwise | 75 % | not followed for a whole winding: the core is folded and lies almost flat in the planes | - |
| PHerc0358 | counter-clockwise | 97 % | 10214, 10660, 11300 | 2.1 |
| PHerc0800 | clockwise | 96 % | 19686, 20692 | 2.3 |
| PHerc0813 | clockwise | 98 % | 12726, 13568, 11562 | 4.2 |
| PHerc0826 | counter-clockwise | 97 % | 8000, 3500, 8961, 2528, 4303, 10032, 10911, 12965 | 2.8 |
| PHerc1203 | clockwise | 99 % | 13200, 14840, 11056 | 2.3 |
| PHerc1218 | clockwise | 95 % | 9740, 9874 (1.2 mm apart; elsewhere the core is crushed) | 2.0 |
| PHerc1447 | counter-clockwise | 96 % | 14432, 13840, 11864, 4384 | 3.1 |
| PHerc1545 | counter-clockwise | 95 % | 3944, 3984, 3992 (all within 0.5 mm; elsewhere the core is crushed) | 2.9 |

"Sure" is the judgement of the model that looked. For 11 of these scrolls the open-data catalogue holds the same information in two flags, `z_direction_is_top_to_bottom` and `left_handed_coordinates` (equal means clockwise);
it agrees with every line of this table, also with the uncertain one of PHerc0268. For PHerc0125 and PHerc1203 the first flag is empty in the catalogue (December 2026).

Of the scrolls with published windings, PHercParis4 and PHerc1451 run clockwise, PHerc0139 and PHerc0332 counter-clockwise. PHercMANB runs clockwise by the cost of the numbering, in six of six blocks. `turnlinks.py sense` can also find the sense from the cost of the numbering; how sure this is on which scroll: [RESULTS.md](MORE_RESULTS.md#9-which-way-does-it-turn).

## Published surfaces that go the other way

Three published segments of PHerc1447, w058, w060 and w062 (September 2026), and the [HercUnwrap](https://github.com/jimmylomro/hercUNet/blob/main/submission/writeup/hercunwrap.md) surface of November go round clockwise: the end of each winding lies one sheet outside its beginning in this
direction. The sheet itself runs counter-clockwise ([more pictures of the place that decides](figures/pherc1447_direction_detail.png)).

So a whole winding of these surfaces has to cross two sheets. This may be why only 18 to 29 % of their area lies on a detected sheet, against 95 to 100 % for the four other published segments of this scan that can be compared. (Eleven segments of May 2025 lie on no detected sheet of this scan and are left out.)
Large parts of them are good all the same: they show letters, and where they lie on detected sheets our numbers differ by 2, 4 and 2 between them, as their names say, on 94 to 99 % of that area.

