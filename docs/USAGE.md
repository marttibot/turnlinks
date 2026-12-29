# Running TurnLinks

The first steps are in the [README](../README.md) and in [examples/README.md](../examples/README.md).

## One command

```
python3 turnlinks.py run CONFIG.json OUT [--z0 A] [--z1 B] [--threads N] [--mem GB] [--stages LIST] [--redo]
```

| Stage | What it does | Writes |
|---|---|---|
| `sheets` | cuts the surface prediction into *sheetlets*, small pieces of sheet half a millimetre wide, and finds the links between them | `OUT/c*.sl .rel .nd .hg` |
| `orient` | which side of a sheetlet points outward | `OUT/c*.ori` |
| `evidence` | fibres across the links; sheet count between neighbours, by mass or by a public spacing field | `OUT/c*.wrel .den .mas` |
| `label` | one winding number per sheetlet | `OUT/c*.lab`, `OUT/solve.json` |
| `surfaces` | every winding as one closed surface (tifxyz) | `OUT/surfaces/` |
| `eval` | the numbers against public reference patches | `OUT/eval_patches.json` |

- Without `--z0` and `--z1` the whole scroll is done. Positions are voxels of the surface level (level 1 of the prediction).
- The same command goes on after an interruption (Ctrl-C is fine). Finished stages, chunks and parts are kept.
- `label` solves the whole scroll in one piece if it fits into `--mem` (default: three quarters of the free memory). This is the exact minimum. PHerc0332 with 1.4 million sheetlets takes 0.5 GB and 3 minutes on one core.
  Only with too little memory the scroll is cut into parts, which are then joined. That is less exact ([docs/METHOD.md](METHOD.md)). The output and `solve.json` say which way was taken.
- `surfaces` works on the numbered points alone and downloads nothing. It writes single windings and strips of four joined windings ([docs/SURFACES.md](SURFACES.md)).
- `--stages label,surfaces --redo` makes the numbers again, for example with other [settings](SETTINGS.md).
- `configs/*.json` are ready to run, one file per scroll, and two for PHerc0139 (the published results are from `PHerc0139_2um.json`).

**A whole scroll**, and what comes after it:

```
python3 turnlinks.py run configs/PHercParis4.json out/scroll1 --z0 1536 --z1 9120
python3 turnlinks.py witness out/scroll1 sheetwalk=FOLDER voluta=FOLDER     # tifxyz windings of others, if there are any
python3 turnlinks.py live out/scroll1
python3 turnlinks.py fit-inputs out/scroll1 FOLDER
python3 turnlinks.py page out/scroll1
```

The run takes about 8 hours on two cores, 5.5 GB of free memory and 20 GB of disk. `OUT/surfaces/windings/w+012` and the others are ordinary tifxyz folders. The [tools](TOOLS.md) for a finished run draw sections, read any volume along the surfaces, say on which windings your own patches lie, and compare two unrollings.

**In a container:**

```
docker build -t turnlinks .
docker run --rm -v "$PWD/out:/work/out" -v "$PWD/cache:/work/cache" turnlinks run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
```

**On a Mac** the compiler that Apple gives does it, after `brew install libomp`. We have compiled all programs for Apple's processors, but had no Mac to run them on: if something fails there, please open an issue. The pages in the browser we have tried in Chrome, in Firefox and in WebKit, the engine of Safari.

`make check` tests the solver, the live tool, the witnesses and a whole run on small artificial scrolls, `make test` also the pages and the evaluation, in about five minutes, without any data.

## Setting it right with marks

Where a number is wrong, a mark corrects it. There are two ways: one mark after the other with an answer at once, or many marks together.

### One after the other: `live`

(The same [step by step, with pictures](WALKTHROUGH.md), on a scroll that is ready to download.)

```
python3 turnlinks.py live OUT
```

This loads the solved run (PHerc0332: 6 s, Scroll 1: 70 s, or about three minutes with what six other unrollings say; 0.35 GB per million pieces of sheet) and opens a page in the browser. It shows one plane of the scan, with every piece of sheet in the colour of its winding. Windings are counted from 1 at the core here.

1. Press **N** for the next doubtful place. These are places where one sheet has two numbers, the heaviest first. The page says which two. White dots show them on the plane. Red dots show the opposite: two sheets that lie on each other and have one number. Or look around: drag, wheel, Shift + wheel for the next planes. If your last mark has torn a sheet at some other place (many new white dots), N goes there first, to the worst of these places: either the mark was wrong, and Z takes it back, or there is a second mistake there, and you go on with it.
2. **Count sheets** (E): click on one sheet after the other, from the core outward. Each click counts one more; `+` and `−` change the count, for example where a sheet has come loose. Yellow is the number by your count, red the one that the sheet has now. Or **follow a sheet** (Q): click on several places of the same sheet.
3. **Lay a sheet flat** (U, with the mouse on it): a strip of 12 cm and 24 mm of height, with the papyrus of the scan and, where there is one, the 3D ink prediction. It is put together from the pieces of sheet that have this winding at the moment, so where a number is wrong, there is a hole in it or a part of another sheet, and fibres and letters break off. The first time the scan is read along the sheet, which takes some seconds. The sheet that the strip shows has a white edge in the section. The wheel zooms into the strip, and a click goes to that place in the section. After every mark the strip is there again within a tenth of a second, and as long as it is open, N shows the sheet at the next doubtful place in it. It is a quick view and not one of the surfaces: in tight folds the pieces lie one over the other.
4. **See the same sheet as others have it.** If there are other unrollings of this scroll, `witness ... --look` looks them up once ([below](#other-unrollings-as-witnesses)). Then there are buttons under the strip, one for each of them (keys 1, 2, 3 ...), with the share of the sheet that is there within 3 cm to either side. The section has the colours and numbers of the other one then. Where it is right, **T** takes over what lies in the frame, 20 x 10 mm, as a mark; it has a yellow edge in the section. Drag the strip to choose the part. The page tries every such take at once, takes it back, and says over the strip what T would do: so many pieces move, so much of our sheet is there then, so many white and red dots come or go. (After eight seconds it gives up and says that much would move.)
   **Or let the program look.** `turnlinks.py live OUT --suggest 400` goes to the 400 most doubtful places, takes the sheet over from every unrolling that has more of it, looks at what follows, and undoes it again (PHerc0332: three minutes on one core). Afterwards the page has a button "Next suggestion" (**P**): it shows the sheet as it is and as it would be taken over. T takes it, X says no, P goes on, Shift + P goes back. Every one keeps its number. Those that another mark has settled are passed over, and those that would tear a sheet elsewhere by now. They are places to look at, not answers: [how often they are right](RESULTS.md#taking-a-sheet-over-from-another-unrolling).
5. **Enter** sets the mark. All numbers follow. The page says how many have changed, how long it took, whether the mark is kept, and about how many white and red dots there are fewer or more now. What has changed lights up, and new dots in the plane have a ring. Hold **B** to see the section and the strip as they were before. **Z** takes back what you did last, at once, however many pieces it has moved, and **Shift + Z** does it again. "Remove" in the list takes any mark away; if it is not the last one, that is a new search and can take longer.

   *What the dots tell.* A white dot is a place where two pieces look like one sheet and have two numbers. A right mark mostly takes some away. If there are many more afterwards, the sheet has been closed here and torn elsewhere: look again ([how often this is so](RESULTS.md#taking-a-sheet-over-from-another-unrolling)). Red dots show where to look closer, but they did not tell right marks from wrong ones when we tested it.
   **Has a whole winding been lost?** Then a mark at one place does not help. If your count and the numbers part in the same way at three or four sides of the core, press **O** instead of Enter: this count holds all the way round. Everything outside moves along, as far up and down as the scan agrees. This can take a minute on a whole scroll, and "Give it up" (Z) ends the search. [How much it brings, and when it does harm](RESULTS.md#a-count-that-holds-all-the-way-round).
   With other unrollings looked up, `--suggest` also finds the rings where one of them counts a winding more or fewer all the way round. They come first when you press **P**, as questions: two sheets, and how many windings lie between them by either count. A red line between them shows where the other one has its winding more or fewer: is there one sheet, or are there two? **1**, **2**, **3** ... show the section with the numbers of each unrolling, and **R** the same question at other sides of the core. O takes the other count, at all heights where the two differ, X says no, and P goes on.
6. **Save the sheet for VC3D** (S): the sheet in the strip becomes a surface, 12 cm wide and 24 mm high, as the numbers are now. It is there after a few seconds, a tifxyz folder like `OUT/live/surfaces/w-027_z01484_1`. In VC3D: *File > Stores > Import from Folder...*, choose it, and take the tick at *Bind* away, because the folder says itself to which scan it belongs. (In an older VC3D, which has no *Stores* in its menu, copy it into the `paths` of your volume package. What VC3D asks of such files we have from its source; we have not run it ourselves.) Or read the scan or an ink prediction along it ([more](#one-sheet-as-a-surface-at-once-segment)).
7. **Finish** writes the numbers into the run and makes the surfaces again, through the marks. Ctrl-C ends without this. For a whole roll the surfaces take long (Scroll 1: 110 minutes). `turnlinks.py live OUT --planes 5000:5400` makes only those of these planes, in minutes, in the run folder `OUT/planes_5000_5400`. `page`, `fit-inputs` and the other tools work on it as on any run.

All keys:

| | |
|---|---|
| N | the next doubtful place. If the last answer has torn a sheet elsewhere, first there |
| P, Shift + P | the next suggestion, the one before |
| X | no: this suggestion is wrong |
| 1, 2, 3 ... | our numbers, those of the other unrollings |
| T | takes over what has a yellow edge |
| U, S | lays the sheet under the mouse flat, saves it for VC3D |
| E, Q | count sheets, follow one sheet |
| C, Ctrl + V | copies the place under the mouse for the field *Focus* of VC3D, goes to a place that was copied there |
| + and −, Backspace, Esc | change the count at the last point, take this point back, take all back |
| Enter, O | sets the mark, sets it for all the way round |
| R | the same question at another side of the core |
| Z, Shift + Z | undo, redo |
| B, Space, while held | before the last mark, only the scan |
| arrows up and down, Page Up and Down | the next planes, 48 planes further |

The marks are in `OUT/live/marks.json`, as point collections of VC3D, and the next session begins with them. The numbers without marks stay in `OUT/unmarked`. These files are small and hold only positions in the scan. So several people can work on one scroll and put their marks together: `--marks A.json B.json` takes in the files of others.

**Marks that you set in VC3D.** VC3D can save its point collections to a file. Name this file, and the voxel size of the volume that is open there:

```
python3 turnlinks.py live OUT --watch my_marks.json --um 2.4
```

Whenever the file is saved, collections that are new or changed are taken in, and those that are gone are taken out. Collections with winding numbers are lines across the sheets, collections without numbers lie on one sheet. If the name of a collection ends with `all round`, its count holds all the way round the core.

**Fibres that you trace in VC3D** are marks as well, with the links between them. A fibre stays on one sheet, however often it goes round. A link says that two fibres lie on one winding where they meet, or, if it is one to an adjacent fibre, on two neighbouring ones: then the fibre along the scroll, on the back of its sheet, lies further in. VC3D keeps all of them in its object store, a file that ends with `.vcobj`:

```
python3 turnlinks.py live OUT --watch project.vcobj
```

TurnLinks only reads it, also while VC3D or its server has it open. What you trace or link counts as soon as VC3D has saved it: new marks come in, a changed one is put right, and one that you delete goes out. The page shows it within seconds and, as long as nobody is busy in it, goes to where the new fibre has changed most. If one fibre moves more than 3 % of the scroll, the page names it, so that somebody looks whether it is right. It also names a link between two fibres that cannot be right, because they do not come close to each other there, or because one runs on the wrong side of the other. [What that means, and all such links that we have found](LINKS.md); `live OUT --links STORE links.json` lists those of a whole store, as points for VC3D. So it can stay open beside VC3D.

**In VC3D itself, without a page.** VC3D takes commands from other programs of the same user on the same computer if it is started with `--agent-bridge` ([the team's description](https://github.com/ScrollPrize/villa/blob/main/volume-cartographer/apps/VC3D/agent_bridge/SPEC.md)). Then TurnLinks finds the open project by itself:

```
VC3D --agent-bridge                              # the AppImage of Linux: ./VC3D-...AppImage VC3D --agent-bridge
python3 turnlinks.py live OUT --vc3d             # on the same computer; Linux or Mac
```

- When VC3D has saved a fibre or a link, the sheet through the place where most has changed appears in VC3D: laid flat with the papyrus on it in the main window, and as a line in its slices. On PHerc. 332 that takes about two seconds, 1.4 for the surface and 0.8 for VC3D.
- **Ctrl + click** on a sheet in a slice (VC3D's own way to move the focus) shows this sheet, 12 cm of it, with its winding number in the list of surfaces.
- Nothing in VC3D has to be changed, and nothing is written into your stores. The surfaces go into a store of their own beside the project, `turnlinks.vcobj`, and each one goes when the next one comes. As long as the program runs, VC3D's list of surfaces shows this store instead of yours; Ctrl-C ends it, and your own list and surface are back. While you edit a surface nothing is touched.
- The volume that is open in VC3D has to be the one of the run (for PHerc. 332 20251211183505); the program says so if it is another.
- The tab in which fibres are traced draws no surfaces. With `--dots` (`live OUT --vc3d --dots`) the sheet is drawn there as green points, across the new fibre at each of the last twelve points that you have set, 0.8 mm to either side. VC3D keeps these points where your project keeps its own points; they go when the next fibre comes, and at the end. If that store is shared with others, TurnLinks leaves them out.

![VC3D's fibre tab: a cut across the fibre at a point that was set, yellow, and the sheet on which TurnLinks has it, green](figures/vc3d_fibre_tab.jpg)

*VC3D's own tab for fibres, PHerc. 332, a cut across a fibre (yellow: a point that was set; traced by an AI agent). The green points are the sheet to which the fibre belongs by the winding numbers, two seconds after it was saved.*

On Windows VC3D runs there and TurnLinks in WSL. Then `python3 turnlinks.py live OUT --no-browser` runs in WSL, and on Windows, with a Python of version 3.10 or newer that has NumPy, `python tl_vc3d.py` (with `tl_store.py` beside it, both from `src/`). It reads VC3D's fibres there and hands them over. `python tl_vc3d.py --check` says whether VC3D answers. (Tried on Linux with VC3D 583a11a of 29 December 2026; the Windows side is written after the source of VC3D and not tried yet.)

If several people share a store on a server, as the annotators of the Vesuvius Challenge do, give the address that you paste in VC3D under *Attach Hosted Store*, every scroll has its own port:

```
python3 turnlinks.py live OUT --watch ssh://YOUR_USER@dl.ash2txt.org:PORT
```

`ssh` makes the tunnel as it does for VC3D, with your key. Then TurnLinks asks the server every two seconds whether something is new, and fetches only the fibres and links that have changed, whoever has traced them. Nothing is written there. (We have no login on that server. So this is tried, through a real `ssh`, with a stand-in that answers as [the team's description](https://github.com/ScrollPrize/villa/blob/main/vc_object_store/docs/hosted.md) and the source of its server say: [test](../tests/test_store.py).)

**Where does a fibre help most?** Most of the fibres that people have traced so far agree with the numbers and change nothing. So let the program say where to begin:

```
python3 turnlinks.py live OUT --places places.json
```

This writes the 200 most doubtful places as points for VC3D, the heaviest first (`--most` for more, `--um` if another volume than the full scan is open there). VC3D's window imports only surfaces and fibres, so points go in with the program that comes with it, and then a double click on one in the list of points goes there:

```
vc_object_ingest --db project.vcobj --author YOU --point-collections places.json
```

Or without any file: **N** on the page goes to the next of these places, and **C** copies it for VC3D (below). Trace a fibre across the place, and the numbers follow. [What this order has saved in two scrolls](RESULTS.md#which-fibre-first). (Such lists for five scrolls are [in the data repository](https://github.com/marttibot/turnlinks-data/tree/main/places), with the fibres of the team worked in.)

**From one window to the other.** C on the page copies the place under the mouse as VC3D writes it, `x, y, z` in voxels of the full scan. In VC3D paste it into the field *Focus* and press Enter. The button beside this field copies a place there, and Ctrl + V on the page goes to it. This works in the page without installation, too.

Without VC3D's store, *Export* in VC3D's fibre panel writes all fibres into one file, and `--watch my_fibres.json` follows whenever you export again. `--watch` also takes a folder with single fibres (`"type": "vc3d_fiber"`). The same files go into `live OUT --marks`, and the exported ones into "Load marks" on the page in the browser; or drop the file anywhere on that page. (Chrome and Edge let the page look into this one file again. There it follows the file from then on, as `--watch` does: export into it again, and what is new comes in by itself.) With one fibre in the file the page goes to where the numbers part with it, or to its middle, and shows its sheet before and after.

For a store with many fibres begin with `marks OUT project.vcobj --numbers`, or with the address instead of the file: 75 s for the 306 fibres and 245 links of PHerc0332. `live OUT --watch project.vcobj` then starts with all of them in place, every time, and only takes in what has come since, and out what has gone. The team publishes [the stores of its annotators](https://dl.ash2txt.org/other/annotators/fibers_db/), so you can look at these: `objects-hosted-v22.vcobj` of a scroll, and for Scroll 1 the copy of 18 December. (For work the team asks to use the store on its server and no copy: a file that was fetched while somebody writes can be incomplete, and what was saved last lies in the file `-wal` beside it.) (Fibres that were traced in another scan of the scroll are left out. Their positions are in voxels of the scan, so they need no `--um`. `src/tl_store.py STORE` says what is in a store, and with a second name writes its fibres into a file.)

A fibre counts from the first to the last point that you have set (yellow in VC3D). At either end VC3D goes on by itself for about 3 mm; this is a guess, and it is left out. Where the scan does not show the sheet, a few points of a fibre can seem to lie on the next one. They are left out, and the fibre counts for another sheet only if several millimetres of it say so. A link counts where the two fibres run, not where the nearest sheet is. Links that VC3D has set by itself and that nobody has looked at yet are left out.

A mark weighs 100. The clearest link between two pieces weighs 1, or a little more if witnesses confirm it (up to 3 in the solved Scroll 1, up to 5 in PHerc1451). So the mark is kept unless another mark contradicts it; the page says so if this happens. It also holds the pieces of the same sheet within 0.6 mm. A traced fibre weighs less, 12 times the clearest link, as in `marks`. All pieces of sheet along it are tied to one of them, so that no other mark tears it, and a link ties two whole fibres ([how this was chosen](CHOICES.md)). Every answer is the exact minimum for the whole run with all marks so far, the same as a solve from the beginning finds.
The address of the page names the place that is laid flat, `#plane,x,y`: keep it, or send it to somebody who has the same scroll.
Only this computer can reach the page. For a run on another one: `ssh -L 8770:127.0.0.1:8770 HOST`, and `--no-browser` there.
`--marks FILE.json --write` takes marks from a file in this way without opening the page, and `--try FILE.json` only tells what each of them would change.

### In the browser alone

A solved run can become a page that needs no server and no installation. The solver runs in it, and nothing is sent by itself: [the whole of PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/), 1.4 million pieces of sheet, is such a page. It loads 45 MB, takes about 1 GB of memory, and is ready after that. A second one holds [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/), 1.8 million pieces with the writing (66 MB, 2 GB of memory). All keys are the same there. Marks stay in the browser; "Save marks" makes a file that VC3D and `turnlinks.py live --marks` read, "Load marks" takes one in. "Send marks" opens an issue on GitHub with the marks in it, and `turnlinks.py collect OWNER/REPOSITORY marks.json` gathers all that people have sent, each with its author. `live OUT --try marks.json` then tells what each of them would change. What it cannot do: closed windings, the full resolution of the scan, and numbering a scroll. So a team can hand out a link, and collect the marks.

**The page in the browser can follow a file, too.** Add `?marks=ADDRESS` to its address. The page takes the file in as if you had dropped it there, looks once a second whether it has changed, and takes in what is new. A fibre that has gone from the file goes from the page as well. The box near the top of the sidebar says which file is being followed, and whether it can be reached.

For a file on your own computer, `serve_marks.py` hands it to the page (Python only, nothing to install):

```
python3 src/serve_marks.py my_fibres.json
```

It prints the addresses of our pages with the parameter in them, for example `https://marttibot.github.io/turnlinks-data/pherc0332/?marks=http://127.0.0.1:8765/my_fibres.json`. Open one and leave it open beside VC3D: whenever you export into the same file again (*Fibers*, *Export*), the numbers follow. The file need not exist yet, and `--port` takes another port than 8765. The program hands out this one file, and only to programs on your own computer. Chrome and Edge ask once: "marttibot.github.io wants to: Access other apps and services on this device". Allow it, or the page gets nothing.

A file on the web works as well, if its server lets other pages read it (CORS); GitHub does. A plane and a place can stay in the address: with `?marks=...#3516,1103,758` the page stays there instead of going to the first fibre. Marks that come from an address are not kept in the browser. They come in again with the next visit, if they are still in the file.

How to make such a page of a scroll of your own: [web/README.md](../web/README.md).

### One sheet as a surface, at once: `segment`

```
python3 turnlinks.py segment OUT Z Y X FOLDER --um 9.6
```

This makes the sheet around one place into a surface for VC3D: 60 mm to either side and 12 mm up and down, or as much as `--wide` and `--high` say. Z Y X is a place on the sheet, in voxels of `--um` (without it, in those of the run). It needs a finished numbering and not its solver, so it also works on a scroll that was [handed on](#hand-a-numbered-scroll-on-pack-and-unpack). S in `live` does the same with the sheet that is shown.

It takes only the pieces of this sheet. Where the sheet has a hole, the surface goes on between the sheets on either side; `support.tif` says where that is, and further than 2 mm from the sheet there is no surface. On detected sheets it is nearly the same as the closed windings: 5 µm away in the median on Scroll 1, 96 % within 40 µm ([test](RESULTS.md#one-sheet-at-once-or-all-closed-windings)). Where a sheet is folded or crushed, take the closed windings.

To see the papyrus and the writing along all sheets that you have saved:

```
python3 src/unroll_volume.py OUT/live/surfaces CT.zarr/2 fibres --um 9.6 --px 0.03 --depth=-5:35 --mean
python3 src/unroll_volume.py OUT/live/surfaces INK.zarr/2 ink --um 9.6 --px 0.03 --depth=-45:35
```

(`/2` and 9.6 µm belong to a scan at 2.4 µm. For one at 8.64 µm take `/0` and `--um 8.64`.)

### Many together: `marks`

```
python3 turnlinks.py marks OUT relative_windings.json MY_PATCHES --um 9.6
```

The first file has marks as VC3D saves them. `relative_windings.json` is the team's own for Scroll 1 ([from its spiral data set](https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/)); `MY_PATCHES` is a folder of tifxyz surfaces, each on one sheet.

- Points **with a winding number** are a line across the sheets: from point to point the number has to rise as the marks say. Only the differences count, except in collections marked as absolute.
- Points **without a number**, or all with the same, lie on one sheet, in the order in which they were set. This helps where the sheet is hard to follow.
- **Patches** are tifxyz folders. Every patch lies on one sheet.
- `--um` is the voxel size of the volume in which the points were set, unless the file says it itself (`voxel_size_um`, as the files of `live` do). Patches are in voxels of the scan, unless their `meta.json` says something else.

All numbers are then found again, for the whole run at once and in about a quarter of the time of the first solve: every mark ties the pieces of sheet around it (within `--radius` 1 mm) to the others of its collection, with the weight 12, or up to 6 for patches (a link between two neighbouring pieces weighs at most 1; with witnesses it can weigh more, and marks then count as much more). A mark that contradicts everything around it is left alone.
On which pieces of sheet a fibre runs is read from the numbers. Where these were wrong, that can be the next sheet. So while a fibre still lies on two sheets, all fibres are tied again by the new numbers and everything is solved once more, up to three times (`--rounds`).
After that the surfaces are made again. They go through the marks, also where the surface prediction shows no sheet, or only the next one: a traced fibre goes in as a narrow strip of its sheet, which weighs four times as much as a detected one.
For a few dozen marks `live` is quicker, for thousands of patches `marks` is: it moves everything at once. Both find the exact minimum.

To add more marks later with `marks`, give all of them again, also `OUT/live/marks.json`. What marks bring on Scroll 1 is in [RESULTS.md](RESULTS.md#with-the-marks-of-people).

### Hand a numbered scroll on: `pack` and `unpack`

Numbering a whole scroll takes hours, correcting it does not. So one person can number it, and others go on from there:

```
python3 turnlinks.py pack OUT my_scroll.zip
python3 turnlinks.py unpack FOLDER my_scroll*.zip
```

`pack` writes files of at most 95 MB (`--mb`), about 200 bytes for every piece of sheet, 100 without the points, with the solved state, the marks so far and the other unrollings that were looked up. `unpack` makes the run folder of them again (it also takes their addresses, `https://...`), and `live FOLDER` is ready at once. Everything on which the numbers depend comes back bit by bit. The points of the sheets are rounded to 1/16 voxel; only the surfaces need them, and `--no-points` leaves them out. Then marks can be set, but surfaces are made on the computer that has the points: `turnlinks.py live OUT --marks marks.json`. `--planes 5000:5400` packs only a slab. The state fits the version of TurnLinks that has packed it; if the cost has changed since then, `unpack` says so.

[Three solved scrolls](DATA.md#solved-scrolls) are ready to download.

## Other unrollings as witnesses

Somebody else has unrolled the same scroll? Then let that result have a say:

```
python3 turnlinks.py witness OUT sheetwalk=FOLDER_1 voluta=FOLDER_2
```

Each folder holds one tifxyz folder per winding. The last whole number in its name is the number of the winding (`w+012`, `turn_012`). The voxel size of the positions comes from the `meta.json` files (`voxel_size_um` or `scale_factor`), else it is that of the scan; `NAME=FOLDER@9.6` says it yourself. All must belong to the scan of the run. The numbers may begin anywhere and at any angle, and may also fall on the way outward: only differences between places close to each other count.
Every piece of sheet of the run is looked up on every unrolling. Where two neighbours both lie on it, it says how many windings are between them, and this enters the cost with a weight of up to 0.5 per unrolling (`SAY`; VOLUTA in PHerc1451 and PHerc0139 and scrollturns in `PHerc0332_best` have 4, [why](RESULTS.md#fibres-that-people-trace)); a link that the scan shows weighs up to 1. So where the scan is clear, the scan decides, and where it leaves a number open, the others do.
Is there one that keeps to its sheets better than TurnLinks does by itself, as scrollturns in PHerc0332 or VOLUTA in PHerc0139 and PHerc1451? Then let it speak alone, and louder: `turnlinks.py witness OUT scrollturns=FOLDER --say 4`. Before any mark of people TurnLinks then slips [about as seldom as that one](RESULTS.md#fibres-that-people-trace), and marks go on from there.
A witness that has lost sheets takes the numbers with it. The command says how many windings each one has; look at it first with `--look`, and see [what happened on PHerc0332](RESULTS.md#several-unrollings-in-one-solve).
Then all numbers and the surfaces are made again. `turnlinks.py witness OUT --none` goes back. Marks that you have given before count further. What this brings on Scroll 1: [RESULTS.md](RESULTS.md#several-unrollings-in-one-solve).
**Only to look at them**, for example at a spiral fit of your own: `turnlinks.py witness OUT fit=FOLDER --look`. The numbers stay as they are, and the solver does not hear this one. But `live` [shows every sheet as it has it](#one-after-the-other-live), and asks where the two count differently all the way round. It comes beside those that are there already, also beside the witnesses.
Please name the unrollings that you have used, and mind their licences.

### Their surfaces, your numbers: `onto`

Does one of them run better inside its sheets than ours do, and only counts wrongly here and there? Then take its surfaces, with the numbers that your marks have corrected:

```
python3 turnlinks.py witness OUT scrollturns=FOLDER --say 4      # or --look, if it shall not be heard
python3 turnlinks.py marks OUT project.vcobj                     # or live: fibres, links, lines, patches
python3 turnlinks.py onto OUT scrollturns
```

`OUT/surfaces_onto_scrollturns/windings/` then holds a tifxyz folder per winding, twice as fine as `OUT/surfaces`. In PHerc0332 this takes about three minutes on two cores, and [on the team's own benchmark](RESULTS.md#the-teams-benchmark-for-every-unrolling) the result is ahead of scrollturns and of the team's best published fit in all four questions, and of our own surfaces in three (on the patches these are better). [How it works, and when it does not help](SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy).

## A new scroll

You need three things:

- **A surface prediction** as OME-Zarr (version 2). Every voxel above 0 counts as surface, so cut off a probability map at a threshold first. The level that is used must have voxels of 17 to 19 µm.
- **The CT scan** that it was made on, as OME-Zarr with 8 bits per voxel and pyramid levels down to 4 or 5. Both can be a path in the bucket of the Vesuvius Challenge, a URL, or a folder on your computer.
- **The umbilicus**: some points along the inner end of the roll, one row every 100-200 planes. You can place them in any viewer. `CORE.json` holds the name of the `scroll`, the rows of the `core` as `[z, x, y]`, or `[z, x1, y1, x2, y2, ...]` along a flat core with as many points in every row, all in voxels of the full scan, and `cut_deg`: the direction in which the counting begins anew, best one in which the sheets lie cleanly beside each other (0 = right, 90 = down). `configs/core/*.json` are examples with notes, and `src/mkcfg.py` explains the rest.

This makes the run configuration from them. `--level` is the level of the *surface prediction* that has voxels of 17 to 19 µm: 1 for the predictions of the team, both on scans at 8.6 to 9.4 µm and on those at 2.4 µm (these begin at 9.6 µm, `-L2-` in the name), and 3 for a prediction that begins at 2.4 µm.

```
python3 src/mkcfg.py CORE.json SURFACE.zarr CT.zarr my.json --level 1
```

For a scan at 2.4 µm there is mostly no public spacing field, so let the program count the sheets by the mass of the papyrus. This takes two more numbers, which it measures itself:

```
python3 turnlinks.py run my.json OUT --stages sheets,orient
python3 src/tl_weigh.py OUT        # says air_level and sheet_mass: write both into my.json
python3 turnlinks.py run my.json OUT
```

Is there a public spacing field for the scan? Then make a slab first and ask what the field counts where two sheets touch, because this differs from scan to scan: `python3 src/eval/touching.py OUT` prints the line `"settings": {"RHO": ...}` that belongs into `my.json` (why).

The configuration also says whether the sheet runs clockwise or counter-clockwise on its way outward. You can leave this out: `run` then finds it from the data before it numbers the sheets.
You can also find or check it by itself:

```
python3 turnlinks.py sense CONFIG.json OUT     # makes six chunks for this; a later run in the same folder keeps them
python3 turnlinks.py sense OUT --curve         # for a run folder that exists
```

A few chunks are numbered with both directions, and the right one costs less. The answer can also be "not decided". Then few links hold whole windings together
([docs/METHOD.md](METHOD.md)), and you have to read the direction from a cross-section.

## Requirements

- Memory, measured on PHerc1447: 2 GB for `sheets` and for `evidence`; 0.3 GB per million sheetlets for `label` (a whole scroll has 1 to 20 million); 3 to 4 GB for `surfaces` of a whole scroll. No GPU.
- Disk: about 1 MB per plane on PHerc1447 for the run folder, so roughly 10 GB for the whole scroll, plus the surfaces.
- Downloads for a whole scroll of this size (10,100 planes), extrapolated from the example: about 18 GB.
- Only free packages, see `requirements.txt`. PyTorch only for reading ink from the scan. The CT must have 8 bits per voxel.

