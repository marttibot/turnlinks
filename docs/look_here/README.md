# One place to check in VC3D

The sheet in the first picture of [A sheet that the team's two latest unrollings leave out](../../README.md#a-sheet-that-the-teams-two-latest-unrollings-leave-out): Scroll 1 (PHercParis4), scan 20260411134726 at 2.4 µm, x y z 18302 26275 50884 in voxels of the full scan.

- `w+032`, `w+033`, `w+034`: our windings around the place, each about 4.8 x 3.6 cm, as tifxyz. `w+033` is the sheet that the team's newest fit and its segments of July 2026 leave out.
- `points.json`: sets of points on this sheet and on the two sheets beside it, with relative windings, in the point format of VC3D (voxels of 9.6 µm, level 2 of the scan, like the team's own marks).

All of them say to which scan they belong. In VC3D: *File > Stores > Import from Folder...*, choose this folder, press *New* beside *UUID namespace* and take the tick at *Bind* away. For the points: `vc_object_ingest --db project.vcobj --author YOU --point-collections points.json`.

Compare them with windings 122 and 123 of the segment `20260926044226-spiral-output-generation-19`: at this place 122 lies on the sheet of our `w+032`, and 123 on the sheet of our `w+034`. Some centimetres away the numbers can differ.

The other places are in [left_out_scroll1.csv](../left_out_scroll1.csv) and [left_out_scroll1.json](../left_out_scroll1.json).
