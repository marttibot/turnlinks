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

- Without `--z0` and `--z1` the whole scroll is processed: all planes of the prediction, or those that the configuration names as `papyrus_planes` ([why](#a-new-scroll)). Positions are voxels of the surface level (level 1 of the prediction).
- The same command resumes after an interruption (Ctrl-C is fine). Finished stages, chunks and parts are kept.
- `label` solves the whole scroll in one piece if it fits into `--mem` (default: three quarters of the free memory). This is the exact minimum. PHerc0332 with 1.4 million sheetlets takes 0.5 GB and 3 minutes on one core.
  Only if there is too little memory is the scroll cut into parts, which are then joined. That is less exact ([docs/METHOD.md](METHOD.md)). The output and `solve.json` say which way was taken.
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

The run takes about 8 hours on two cores, 5.5 GB of free memory and 20 GB of disk. `OUT/surfaces/windings/w+012` and the others are ordinary tifxyz folders. The [tools](TOOLS.md) for a finished run draw sections, read any volume along the surfaces, say which windings your own patches lie on, and compare two unrollings.

**In a container:**

```
docker build -t turnlinks .
docker run --rm -v "$PWD/out:/work/out" -v "$PWD/cache:/work/cache" turnlinks run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
```

**On a Mac** Apple's own compiler is enough, after `brew install libomp`. The programs are built and pass all quick self tests [on a Mac of GitHub's](https://github.com/marttibot/turnlinks/actions/workflows/mac.yml) (Apple's processor); nobody has worked with them on a Mac yet. The pages are tried in Chrome, Firefox and Safari [after every change](../tests/in_browsers.py): the same fibre gives the same numbers in each.

`make check` tests the solver, the live tool, the witnesses and a whole run on small artificial scrolls; `make test` also tests the pages and the evaluation, in about five minutes, without any data.

## Setting it right with marks

Where a number is wrong, a mark corrects it. There are two ways: one mark after the other with an answer at once, or many marks together.

### One after the other: `live`

(The same [step by step, with pictures](WALKTHROUGH.md), on a scroll that is ready to download.)

```
python3 turnlinks.py live OUT
```

This loads the solved run (PHerc0332: 6 s; the whole of PHerc. 211, a prize scroll with 11 million pieces of sheet: one minute; Scroll 1: 70 s, or about three minutes with what six other unrollings say; 0.35 GB per million pieces) and opens a page in the browser. It shows one plane of the scan, with every piece of sheet in the colour of its winding. Windings are counted from 1 at the core here.

1. Press **N** for the next doubtful place. These are places where one sheet has two numbers, the heaviest first. The page says which two. White dots show them on the plane. Red dots show the opposite: two sheets that lie on top of each other but have one number. Or look around: drag, wheel, Shift + wheel for the next planes. If your last mark has torn a sheet at some other place (many new white dots), N goes there first, to the worst of these places: either the mark was wrong, and Z takes it back, or there is a second mistake there, and you carry on with that one.
2. **Count sheets** (E): click on one sheet after the other, from the core outward. Each click counts one more; `+` and `−` change the count, for example where a sheet has come loose. Yellow is the number by your count, red the one that the sheet has now. Or **follow a sheet** (Q): click on several places on the same sheet.
3. **Lay a sheet flat** (U, with the mouse on it): a strip 12 cm long and 24 mm high, with the papyrus of the scan and, where there is one, the 3D ink prediction. It is put together from the pieces of sheet that have this winding at the moment, so where a number is wrong, there is a hole in it or a part of another sheet, and fibres and letters break off. The first time, the scan is read along the sheet, which takes a few seconds. The sheet that the strip shows has a white edge in the section. The wheel zooms into the strip, and a click goes to that place in the section. After every mark the strip is drawn again within a tenth of a second, and as long as it is open, N shows the sheet at the next doubtful place in it. It is a quick view and not one of the surfaces: in tight folds the pieces lie on top of each other.
4. **See the same sheet as others have it.** If there are other unrollings of this scroll, `witness ... --look` looks them up once ([below](#other-unrollings-as-witnesses)). Then there are buttons under the strip, one for each of them (keys 1, 2, 3 ...), with the share of the sheet that is there within 3 cm to either side. The section then has the colours and numbers of that unrolling. Where it is right, **T** takes over the part in the frame, 20 x 10 mm, as a mark; it has a yellow edge in the section. Drag the strip to choose the part. The page tries every such take at once, takes it back, and says above the strip what T would do: how many pieces would move, how much of our sheet would be there, and how many white and red dots would appear or disappear. (After eight seconds it gives up and says that a lot would move.)
   **Or let the program look.** `turnlinks.py live OUT --suggest 400` goes to the 400 most doubtful places, takes the sheet over from every unrolling that has more of it, looks at the effect, and undoes it again (PHerc0332: three minutes on one core). Afterwards the page has a button "Next suggestion" (**P**): it shows the sheet as it is and as it would be taken over. T takes it, X says no, P goes on, Shift + P goes back. Every suggestion keeps its number. Those that another mark has settled are skipped, and so are those that would tear a sheet elsewhere by now. They are places to look at, not answers: [how often they are right](RESULTS.md#taking-a-sheet-over-from-another-unrolling).
5. **Enter** sets the mark. All numbers follow. The page says how many have changed, how long it took, whether the mark is kept, and about how many fewer or more white and red dots there are now. What has changed lights up, and new dots in the plane have a ring. Hold **B** to see the section and the strip as they were before. **Z** takes back what you did last, at once, however many pieces it has moved, and **Shift + Z** does it again. "Remove" in the list takes any mark away; if it is not the last one, that needs a new search and can take longer.

   *What the dots tell you.* A white dot is a place where two pieces look like one sheet but have two numbers. A correct mark mostly removes some. If there are many more afterwards, the sheet has been closed here and torn elsewhere: look again ([how often this is so](RESULTS.md#taking-a-sheet-over-from-another-unrolling)). Red dots show where to look closer, but they did not tell right marks from wrong ones when we tested it.
   **Has a whole winding been lost?** Then a mark at one place does not help. If your count and the numbers differ in the same way on three or four sides of the core, press **O** instead of Enter: this count holds all the way round. Everything outside moves along, as far up and down as the scan agrees. This can take a minute on a whole scroll, and "Give it up" (Z) ends the search. [How much it helps, and when it does harm](RESULTS.md#a-count-that-holds-all-the-way-round).
   With other unrollings looked up, `--suggest` also finds the rings where one of them counts a winding more or fewer all the way round. They come first when you press **P**, as questions: two sheets, and how many windings lie between them by each count. A red line between them shows where the other unrolling has a winding more or fewer: is there one sheet, or are there two? **1**, **2**, **3** ... show the section with the numbers of each unrolling, and **R** the same question on other sides of the core. O takes the other count, at all heights where the two differ, X says no, and P goes on.
6. **Save the sheet for VC3D** (S): the sheet in the strip becomes a surface, 12 cm wide and 24 mm high, by the current numbers. It is there after a few seconds, a tifxyz folder like `OUT/live/surfaces/w-027_z01484_1`. In VC3D: *File > Stores > Import from Folder...*, choose it, and untick *Bind*, because the folder itself says which scan it belongs to. (In an older VC3D, which has no *Stores* in its menu, copy it into the `paths` of your volume package. We know from its source what VC3D expects of such files; we have not run it ourselves.) Or read the scan or an ink prediction along it ([more](#one-sheet-as-a-surface-at-once-segment)).
7. **Finish** writes the numbers into the run and makes the surfaces again, through the marks. Ctrl-C ends the session without this. For a whole roll the surfaces take a long time (Scroll 1: 110 minutes). `turnlinks.py live OUT --planes 5000:5400` makes only those of these planes, in minutes, in the run folder `OUT/planes_5000_5400`. `page`, `fit-inputs` and the other tools work on it as on any run.

All keys:

| | |
|---|---|
| N | the next doubtful place. If the last answer has torn a sheet elsewhere, it goes there first |
| P, Shift + P | the next suggestion, the previous one |
| X | no: this suggestion is wrong |
| 1, 2, 3 ... | our numbers, those of the other unrollings |
| T | takes over the part with the yellow edge |
| U, S | lays the sheet under the mouse flat, saves it for VC3D |
| E, Q | count sheets, follow one sheet |
| C, Ctrl + V | copies the place under the mouse for the field *Focus* in VC3D, goes to a place that was copied there |
| + and −, Backspace, Esc | change the count at the last point, take this point back, take all back |
| Enter, O | sets the mark, sets it for all the way round |
| R | the same question on another side of the core |
| Z, Shift + Z | undo, redo |
| B, Space, while held | as it was before the last mark, only the scan |
| arrows up and down, Page Up and Down | the next planes, 48 planes further |

The marks are in `OUT/live/marks.json`, as point collections of VC3D, and the next session starts with them. The numbers without marks stay in `OUT/unmarked`. These files are small and hold only positions in the scan. So several people can work on one scroll and put their marks together: `--marks A.json B.json` takes in the files of others.

**Marks that you set in VC3D.** VC3D can save its point collections to a file. Give the name of this file, and the voxel size of the volume that is open there:

```
python3 turnlinks.py live OUT --watch my_marks.json --um 2.4
```

Whenever the file is saved, collections that are new or changed are taken in, and those that are gone are removed. Collections with winding numbers are lines across the sheets, collections without numbers lie on one sheet. If the name of a collection ends with `all round`, its count holds all the way round the core.

**Fibres that you trace in VC3D** are marks as well, and so are the links between them. A fibre stays on one sheet, however often it goes round. A link says that two fibres lie on one winding where they meet, or, if it is one to an adjacent fibre, on two neighbouring ones: then the fibre along the scroll, on the back of its sheet, lies further in. VC3D keeps all of them in its object store, a file whose name ends in `.vcobj`:

```
python3 turnlinks.py live OUT --watch project.vcobj
```

TurnLinks only reads it, even while VC3D or its server has it open. What you trace or link counts as soon as VC3D has saved it: new marks come in, a changed one is updated, and one that you delete is removed. The page shows it within seconds and, as long as nobody is working in it, goes to the place where the new fibre has changed most. If one fibre moves more than 3 % of the scroll, the page flags it, so that somebody can check whether it is right. It also flags a link between two fibres that cannot be right, because they do not come close to each other there, or because one runs on the wrong side of the other. [What that means, and all such links that we have found](LINKS.md); `live OUT --links STORE links.json` lists those of a whole store, as points for VC3D. So the page can stay open next to VC3D.

**In VC3D itself, without a page.** VC3D takes commands from other programs of the same user on the same computer if it is started with `--agent-bridge`. TurnLinks then finds the open project on its own, and shows in VC3D what a fibre has changed, about two seconds after it was saved:

```
VC3D --agent-bridge                                          # the AppImage of Linux: ./VC3D-...AppImage VC3D --agent-bridge
python3 turnlinks.py live OUT --vc3d --dots --next 50        # on the same computer; Linux or Mac
```

What you will see, what it touches, and how to do without this program, with a page in the browser that does the solving (also on Windows): [TurnLinks inside VC3D](INSIDE_VC3D.md).

If several people share a store on a server, as the annotators of the Vesuvius Challenge do, give the address that you paste in VC3D under *Attach Hosted Store*; every scroll has its own port:

```
python3 turnlinks.py live OUT --watch ssh://YOUR_USER@dl.ash2txt.org:PORT
```

`ssh` opens the tunnel as it does for VC3D, with your key. TurnLinks then asks the server every two seconds whether there is anything new, and fetches only the fibres and links that have changed, whoever has traced them. Nothing is written there. (We have no login on that server. So this was tested with the team's own server program, [`vc_object_server`](https://github.com/ScrollPrize/villa/blob/main/vc_object_store/docs/hosted.md), on one computer, and through a real `ssh` with a stand-in that answers as this program does: [test](../tests/test_store.py).)

**Where does a fibre help most?** Most of the fibres that people have traced so far agree with the numbers and change nothing. So let the program say where to start:

```
python3 turnlinks.py live OUT --places places.json
```

This writes the 200 most doubtful places as points for VC3D, the heaviest first (`--most` for more, `--um` if a volume other than the full scan is open there). VC3D's window imports only surfaces and fibres, so points go in with the program that comes with it, and then a double click on one in the list of points takes you there:

```
vc_object_ingest --db project.vcobj --author YOU --point-collections places.json
```

Or without any file: **N** on the page goes to the next of these places, and **C** copies it for VC3D (below). Trace a fibre across the place, and the numbers follow. [What this order saves in two scrolls](RESULTS.md#which-fibre-first). (Such lists for 15 scrolls are [in the data repository](https://github.com/marttibot/turnlinks-data/tree/main/places), in the six with traced fibres after all of these were used.)

**From one window to the other.** C on the page copies the place under the mouse as VC3D writes it, `x, y, z` in voxels of the full scan. In VC3D paste it into the field *Focus* and press Enter. The button next to this field copies a place there, and Ctrl + V on the page goes to it. This also works in the page that needs no installation.

Without VC3D's store, *Export* in VC3D's fibre panel writes all fibres to one file, and `--watch my_fibres.json` takes them in whenever you export again. `--watch` also takes a folder with single fibres (`"type": "vc3d_fiber"`). The same files go into `live OUT --marks`, and the exported ones into "Load marks" on the page in the browser; or drop the file anywhere on that page. (Chrome and Edge let the page read this one file again. There it follows the file from then on, as `--watch` does: export to it again, and whatever is new is taken in automatically.) With one fibre in the file the page goes to the place where the numbers disagree with it, or to its middle, and shows its sheet before and after.

For a store with many fibres, start with `marks OUT project.vcobj --numbers`, or with the address instead of the file: 75 s for the 306 fibres and 245 links of PHerc0332. `live OUT --watch project.vcobj` then starts with all of them in place, every time, and only adds what has come since and removes what has gone. The team publishes [the stores of its annotators](https://dl.ash2txt.org/other/annotators/fibers_db/), so you can look at these: `objects-hosted-v22.vcobj` of a scroll, and for Scroll 1 the copy of 18 December. (For real work the team asks you to use the store on its server and not a copy: a file that was fetched while somebody was writing can be incomplete, and what was saved last lies in the file `-wal` next to it.) (Fibres that were traced in another scan of the scroll are left out. Their positions are in voxels of the scan, so they need no `--um`. `src/tl_store.py STORE` says what is in a store, and with a second name writes its fibres to a file.)

A fibre counts from the first to the last point that you have placed (yellow in VC3D). At either end VC3D extends it by about 3 mm; this is a guess, and it is left out. Where the scan does not show the sheet, a few points of a fibre can seem to lie on the next one. They are left out, and the fibre counts for another sheet only if several millimetres of it say so. A link counts where the two fibres run, not where the nearest sheet is. Links that VC3D has made on its own and that nobody has looked at yet are left out.

A mark weighs 100. The clearest link between two pieces weighs 1, or a little more if witnesses confirm it (up to 3 in the solved Scroll 1, up to 5 in PHerc1451). So the mark is kept unless another mark contradicts it; the page says so if this happens. It also holds the pieces of the same sheet within 0.6 mm. A traced fibre weighs less, 12 times the clearest link, as in `marks`. All pieces of sheet along it are tied to one of them, so that no other mark tears it, and a link ties two whole fibres ([how this was chosen](CHOICES.md)). Every answer is the exact minimum for the whole run with all marks so far, the same as a solve from scratch finds.
The address of the page names the place that is laid flat, `#plane,x,y`: keep it, or send it to somebody who has the same scroll.
Only this computer can reach the page. For a run on another one: `ssh -L 8770:127.0.0.1:8770 HOST`, and `--no-browser` there.
`--marks FILE.json --write` takes marks from a file in this way without opening the page, and `--try FILE.json` only tells you what each of them would change.

### In the browser alone

A solved run can become a page that needs no server and no installation. The solver runs in it, and nothing is sent automatically: [the whole of PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/), 1.4 million pieces of sheet, is such a page. It loads 45 MB, takes about 1 GB of memory, and is ready after that. A second one holds [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/), 1.8 million pieces with the writing (66 MB, 2 GB of memory). All keys are the same there. Marks stay in the browser; "Save marks" makes a file that VC3D and `turnlinks.py live --marks` read, "Load marks" takes one in. "Send marks" opens an issue on GitHub with the marks in it, and `turnlinks.py collect OWNER/REPOSITORY marks.json` gathers all that people have sent, each with its author. `live OUT --try marks.json` then tells what each of them would change. What it cannot do: closed windings, the full resolution of the scan, and numbering a scroll. So a team can share a link and collect the marks.

**The page in the browser can also follow a file.** Add `?marks=ADDRESS` to its address. The page takes the file in as if you had dropped it there, checks once a second whether it has changed, and takes in what is new. A fibre that disappears from the file disappears from the page as well. The box near the top of the sidebar says which file is being followed, and whether it can be reached.

For a file on your own computer, `serve_marks.py` hands it to the page (Python only, nothing to install):

```
python3 src/serve_marks.py my_fibres.json
```

It prints the addresses of our pages with the parameter in them, for example `https://marttibot.github.io/turnlinks-data/pherc0332/?marks=http://127.0.0.1:8765/my_fibres.json`. Open one and leave it open next to VC3D: whenever you export to the same file again (*Fibers*, *Export*), the numbers follow. The file need not exist yet, and `--port` sets a port other than 8765. The program serves only this one file, and only to programs on your own computer. Chrome and Edge ask once: "marttibot.github.io wants to: Access other apps and services on this device". Allow it, or the page gets nothing.

A file on the web works as well, if its server lets other pages read it (CORS); GitHub does. A plane and a place can stay in the address: with `?marks=...#3516,1103,758` the page stays there instead of going to the first fibre. Marks that come from an address are not kept in the browser. They are taken in again on the next visit, if they are still in the file.

How to make such a page from a scroll of your own: [web/README.md](../web/README.md).

### One sheet as a surface, at once: `segment`

```
python3 turnlinks.py segment OUT Z Y X FOLDER --um 9.6
```

This makes a surface for VC3D from the sheet around one place: 60 mm to either side and 12 mm up and down, or as much as `--wide` and `--high` say. Z Y X is a place on the sheet, in voxels of `--um` (without it, in those of the run). It needs a finished numbering but not the solver, so it also works on a scroll that was [handed on](#hand-on-a-numbered-scroll-pack-and-unpack). S in `live` does the same with the sheet that is shown.

It uses only the pieces of this sheet. Where the sheet has a hole, the surface continues between the sheets on either side; `support.tif` says where that is, and further than 2 mm from the sheet there is no surface. On detected sheets it is nearly the same as the closed windings: a median of 5 µm away on Scroll 1, 96 % within 40 µm ([test](RESULTS.md#one-sheet-at-once-or-all-closed-windings)). Where a sheet is folded or crushed, use the closed windings.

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
- Points **without a number**, or all with the same, lie on one sheet, in the order in which they were set. This helps where the sheet is hard to follow. (If only some points of a collection have no number, these are left out, and the program says so.)
- **Patches** are tifxyz folders. Every patch lies on one sheet.
- `--um` is the voxel size of the volume in which the points were set, unless the file says it itself (`voxel_size_um`, as the files of `live` do). Patches are in voxels of the scan, unless their `meta.json` says something else.

All numbers are then found again, for the whole run at once and in about a quarter of the time of the first solve: every mark ties the pieces of sheet around it (within `--radius` 1 mm) to the others of its collection, with a weight of 12, or up to 6 for patches (a link between two neighbouring pieces weighs at most 1; with witnesses it can weigh more, and marks then count correspondingly more). A mark that contradicts everything around it is overruled.
Which pieces of sheet a fibre runs on is read from the numbers. Where these were wrong, that can be the next sheet. So while a fibre still lies on two sheets, all fibres are tied again by the new numbers and everything is solved once more, up to three times (`--rounds`).
After that the surfaces are made again. They go through the marks, even where the surface prediction shows no sheet, or only the next one: a traced fibre goes in as a narrow strip of its sheet, which weighs four times as much as a detected one.
For a few dozen marks `live` is quicker, for thousands of patches `marks` is: it moves everything at once. Both find the exact minimum.

To add more marks later with `marks`, give all of them again, including `OUT/live/marks.json`. What marks gain on Scroll 1 is in [RESULTS.md](RESULTS.md#with-the-marks-of-people).

### If you know the winding of a few fibres: `--rings`

A handful of fibres whose windings somebody has counted can put the count of a whole scroll right. One number for each is enough, in a table:

```
winding,x,y,z,fibre
-68,2310,4105,9120,first_fibre
-58,2544,3980,10230,another_fibre
```

`fibre` is the name of the fibre in VC3D, and `x`, `y`, `z` a place on it, in voxels of the scan (if they are missing, its middle). `winding` is the winding on which this place lies. Along the fibre the program counts on by itself. Then:

```
python3 turnlinks.py marks OUT project.vcobj --rings counted.csv
```

`project.vcobj` is the store with these fibres. All others in it come in as marks, as above.

**Which fibres, and [how few](RESULTS.md#how-many-fibres-does-it-take)?** Take the two or three innermost and the two or three outermost ones, each at least 3 cm long, and spread the others evenly between: nine can be enough. In a scroll whose [closed windings we publish](DATA.md#the-data-files) the program picks them, out of the fibres that people have traced there, and writes the table:

```
python3 src/tl_numbered.py PHerc1451 project.vcobj --choose 9 > counted.csv
```

The windings in it are ours. Go to each place in VC3D, count there, and where you come to another winding, correct the first column. Where the count begins does not matter, only how many windings lie between one row and the next. So you can leave the first row as it is, and count from there outward. A winding has one number all the way round the core, as in our closed windings (`w+012`). For PHerc. 139, PHerc. 1451, MANB and Scroll 1 [these are the nine](nine_fibres.csv).

**What it does.** All numbered fibres are first taken together, from the core outward: by how much is the count off along each of them? Where that changes from one fibre to the next, a winding is missing or counted twice between the two. If at least 3 cm of fibre say so, it is put right all the way round and at every height. Only then the fibres, these numbers and other marks go in, as above. Without `--rings` a few numbered fibres mostly do next to nothing, because each of them is content with a small tear in the sheet beside it. What is wrong further in than all of them, or further out, nobody can find; the program says from which winding to which it can. And one fibre by itself may have left its sheet: if those further in and further out agree with each other, it is not listened to, but at either end there is nobody to contradict it. `python3 src/tl_numbered.py OUT counted.csv project.vcobj` leaves the numbers of the run as they are, and only says where windings are missing or too many.

Instead of the table, `--rings` also reads points along the fibres that all have a number (with `--um 9.6`, or whatever the size of their voxels is):

- the records that the team makes for its spiral fit of PHerc. 332 ([`anchors_train_records.json`](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/)): a list of `{"p": [x, y, z], "w_cont": 23.41, "source_fiber": "NAME"}`. `w_cont` grows along the sheet, by one for every time round;
- point collections of VC3D whose winding numbers are absolute, one collection for each fibre. These are whole numbers. As in the files of the team they go up by one where the sheet, on its way outward, passes the side of the core that lies towards x (an angle of 0), so a fibre that crosses this side has two numbers.

<<<<<<< HEAD
All numbered fibres are first taken together, from the core outward: by how much is the count off along each of them? Where that changes from one fibre to the next, a winding is missing or counted twice between the two. If at least 3 cm of fibre say so, it is put right all the way round and at every height. Only then the fibres and other marks go in, as above. Without `--rings` a few numbered fibres mostly do next to nothing, because each of them is content with a small tear in the sheet beside it. (If you have the numbered points and no store of fibres: `marks OUT numbered.json --rings`.) `python3 src/tl_numbered.py OUT numbered.json` leaves the numbers of the run as they are, and only says where windings are missing or too many.

Which fibres, and [how few](RESULTS.md#how-many-fibres-does-it-take)? Take the two or three innermost and the two or three outermost ones, each at least 3 cm long, and spread the others evenly between. What is wrong further in than all of them, or further out, nobody can find; the program says from which winding to which it can. And one fibre by itself may have left its sheet: if those further in and further out agree with each other, it is not listened to, but at either end there is nobody to contradict it.

In a scroll whose [closed windings we publish](SURFACES.md) the program picks them, out of the fibres that people have traced there:

```
python3 src/tl_numbered.py PHerc1451 project.vcobj --choose 9
```

It prints the name of each, about which of our windings it runs along, how long it is, and a place in its middle to go to in VC3D. Then only their windings have to be counted. For PHerc. 139, PHerc. 1451, MANB and Scroll 1 [the nine are here](nine_fibres.csv).

=======
>>>>>>> table
### Hand on a numbered scroll: `pack` and `unpack`

Numbering a whole scroll takes hours, correcting it does not. So one person can number it, and others can continue from there:

```
python3 turnlinks.py pack OUT my_scroll.zip
python3 turnlinks.py unpack FOLDER my_scroll*.zip
```

`pack` writes files of at most 95 MB (`--mb`), about 200 bytes for every piece of sheet, 100 without the points, with the solved state, the marks so far and the other unrollings that were looked up. `unpack` makes the run folder from them again (it also takes their addresses, `https://...`), and `live FOLDER` is ready at once. Everything that the numbers depend on comes back bit for bit. The points of the sheets are rounded to 1/16 voxel; only the surfaces need them, and `--no-points` leaves them out. Then marks can be set, but surfaces are made on the computer that has the points: `turnlinks.py live OUT --marks marks.json`. `--planes 5000:5400` packs only a slab. The state belongs to the version of TurnLinks that packed it; if the cost has changed since then, `unpack` says so.

[Three solved scrolls](DATA.md#solved-scrolls) are ready to download.

## Other unrollings as witnesses

Has somebody else unrolled the same scroll? Then let that result have a say:

```
python3 turnlinks.py witness OUT sheetwalk=FOLDER_1 voluta=FOLDER_2
```

Each folder holds one tifxyz folder per winding. The last whole number in its name is the number of the winding (`w+012`, `turn_012`). The voxel size of the positions comes from the `meta.json` files (`voxel_size_um` or `scale_factor`), otherwise it is that of the scan; with `NAME=FOLDER@9.6` you set it yourself. All must belong to the scan of the run. The numbers may begin anywhere and at any angle, and may also decrease outward: only differences between places close to each other count.
Every piece of sheet of the run is looked up on every unrolling. Where two neighbours both lie on it, it says how many windings are between them, and this enters the cost with a weight of up to 0.5 per unrolling (`SAY`; VOLUTA in PHerc1451 and PHerc0139 and scrollturns in `PHerc0332_best` have 4, [why](RESULTS.md#fibres-that-people-trace)); a link that the scan shows weighs up to 1. So where the scan is clear, the scan decides, and where it leaves a number open, the others do.
Is there one that stays on its sheets better than TurnLinks alone does, as scrollturns in PHerc0332 or VOLUTA in PHerc0139 and PHerc1451? Then use it alone, and with a higher weight: `turnlinks.py witness OUT scrollturns=FOLDER --say 4`. Before any human mark TurnLinks then slips [about as rarely as that one](RESULTS.md#fibres-that-people-trace), and marks build on that.
A witness that has lost sheets takes the numbers with it. The command says how many windings each one has; look at it first with `--look`, and see [what happened on PHerc0332](RESULTS.md#several-unrollings-in-one-solve).
Then all numbers and the surfaces are made again. `turnlinks.py witness OUT --none` undoes this. Marks that you have given before still count. What this gains on Scroll 1: [RESULTS.md](RESULTS.md#several-unrollings-in-one-solve).
**Only to look at them**, for example at a spiral fit of your own: `turnlinks.py witness OUT fit=FOLDER --look`. The numbers stay as they are, and the solver ignores this one. But `live` [shows every sheet as it has it](#one-after-the-other-live), and asks where the two count differently all the way round. It is added to those that are there already, and to the witnesses.
Please credit the unrollings that you have used, and respect their licences.

### Their surfaces, your numbers: `onto`

Does one of them follow its sheets better than ours do, and only miscount here and there? Then use its surfaces, with the numbers that your marks have corrected:

```
python3 turnlinks.py witness OUT scrollturns=FOLDER --say 4      # or --look, if it shall not be heard
python3 turnlinks.py marks OUT project.vcobj                     # or live: fibres, links, lines, patches
python3 turnlinks.py onto OUT scrollturns
```

`OUT/surfaces_onto_scrollturns/windings/` then holds a tifxyz folder per winding, twice as fine as `OUT/surfaces`. In PHerc0332 this takes about three minutes on two cores, and [on the team's own benchmark](RESULTS.md#the-teams-benchmark-for-every-unrolling) the result is ahead of scrollturns and of the team's best published fit on all four measures, and of our own surfaces on three (on the patches our own are better). [How it works, and when it does not help](SURFACES.md#on-the-surfaces-of-another-unrolling-tl_ontopy).

If the surfaces shall stay exactly as they are, add `--renumbered FOLDER`. Then you also get the other unrolling itself, no vertex moved, with other numbers only where your run counts differently, and cut where they change ([more](SURFACES.md#or-as-it-is-only-renumbered---renumbered)).

## Where does your own unrolling switch sheets?

Two unrollings of a scroll seldom slip at the same place. So lay yours beside another one (one of ours, one that somebody else has published, or your own from last week), and you get every place where the two part, with its coordinates. For PHerc. 139, beside ours:

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/marttibot/turnlinks && cd turnlinks && git sparse-checkout set src configs
python3 -m venv .venv && . .venv/bin/activate && pip install numpy scipy tifffile imagecodecs requests matplotlib numcodecs
curl -LO https://github.com/marttibot/turnlinks-data/raw/main/PHerc0139_best_windings.zip && unzip -q PHerc0139_best_windings.zip
python3 src/find_switches.py configs/PHerc0139_2um.json mine=MY_FOLDER TurnLinks=PHerc0139_best/windings --csv places.csv --points places.json --picture map.png --look places
```

It needs no graphics card, and nothing is compiled. `MY_FOLDER` holds your `tifxyz` surfaces, one for every winding or long strips, however fine their grid is; the other unrolling needs one folder for every winding. **Or GitHub does it for you:** fork this repository on github.com, open *Actions* in your copy, choose *Where do two unrollings part?*, press *Run workflow*, and give the address where your surfaces lie. The list below took it five and a half minutes, with a picture of every place. For another scroll, [DATA.md](DATA.md) lists the files of our windings (some are in two parts), and each scroll has its file in [`configs/`](../configs).

**Both must lie in the same scan.** VC3D and [DATA.md](DATA.md) name it by its number: for `PHerc0139_best` 20260102150214, at 2.4 µm. If your surfaces are in voxels of one of its smaller levels, write their size behind the folder, `mine=MY_FOLDER@9.596`, unless `meta.json` says it (`voxel_size_um`, or VC3D's `scale_factor`). `--z 14848:36348` looks only between two heights.

**What it does.** It follows each of your sheets and asks at every place on which winding of the other unrolling it lies. As long as both keep to their sheets, the two counts differ by the same number. Where the difference changes, one of the two has slipped onto the next sheet. The list begins with the places that put the most papyrus onto other windings. `--look places` makes a picture of each of the first twelve: a level and an upright cut through the scan with the lines of both unrollings, so that you see which of them leaves its sheet. (Only this reads the scan, a few megabytes for each place. `src/tl_look.py` does the same for any place that you name.) `places.json` puts them into VC3D as points (`vc_object_ingest --db project.vcobj --author YOU --point-collections places.json`), and a double click on one takes you there.

![Map of the differences between two counts of PHerc. 139: grey for the first 65 windings, then one, two, up to five windings apart](figures/find_switches_0139.png)

*An example: the published windings of [sheetwalk](https://github.com/musicowololo-source/sheetwalk) in 52 mm of PHerc. 139 (planes 14,848 to 36,348), beside `PHerc0139_best`. 28 places in two minutes on one core. The first 65 windings agree nearly everywhere, and further out sheetwalk counts up to six more. Its author [reports nearly the same](https://github.com/musicowololo-source/sheetwalk/blob/main/docs/drift.md) (up to five) against a count that was joined from four projects.*

*Winding 73 of sheetwalk lies on our 19 on one side of a border of 51 mm, and on our 20 on the other. The 15 windings outside of it go along, so the border runs through 16; if sheetwalk is wrong there, 207 cm² of papyrus belong to other windings.*

| `sheetwalk` | on our windings | through | x, y, z | border | papyrus at stake |
|---:|---:|---:|---:|---:|---:|
| 73 | 19, then 20 | 16 windings | 7831, 10755, 33620 | 51 mm | 207 cm² |
| 108 | 51, then 52 | 16 | 5143, 18934, 32976 | 43 mm | 102 cm² |
| 63 | 10, then 11 | 9 | 17815, 9992, 30529 | 61 mm | 94 cm² |
| 98 | 42, then 43 | 14 | 9380, 20427, 29484 | 62 mm | 87 cm² |

![Place 5: a level and an upright cut through the scan with the lines of both unrollings. The orange line changes from one blue line to the next at the circle](figures/place_0139_5.jpg)

*What `--look` draws, here for the fifth place of the list. In the upright cut on the right, sheetwalk's winding 95 (orange) runs along our winding 40 up to the circle, and along our 41 above it. [The pictures of all 28 places](https://github.com/marttibot/turnlinks/releases/download/parts/PHerc0139_sheetwalk_places.zip) (6 MB, with the list and the points for VC3D). The list can also be empty: the strip of PHerc. 332 that ScrollFiesta has [published](https://huggingface.co/datasets/zappazappa/PHerc0332-line05-closeup), 59 cm² over six and a half windings, parts from ours nowhere.*

**What the list does not say** is which of the two is wrong, and not every border is a sheet switch. An AI agent (Astra) looked at one point of each of the nine largest places of this example in VC3D, first without any surface. At one of them, the fifth, sheetwalk's winding crosses to the next sheet, and ours stay on theirs. At five both leave the papyrus: they bridge a gap, or run on past a torn edge. At three the sheets are pressed so tightly that it cannot be told. Where people have traced fibres (`PHerc0139_best`, `PHerc0332_best`, `PHerc1451_best`, `PHercMANB_best`, `PHercParis4_best`), it is mostly the other one: along those of the team's fibres that go round PHerc. 139, [2 % of the way lies on another winding in ours, and 6 to 10 % in two others](RESULTS.md#fibres-that-people-trace), but ours was given these fibres. In the prize scrolls nobody has traced any, and there [it is open](PRIZE_SCROLLS.md#a-blind-test-in-the-scan). So look at the place in the scan. If you trace a fibre across it, [TurnLinks solves the whole scroll again](INSIDE_VC3D.md), and with your unrolling as a [witness](#other-unrollings-as-witnesses) it starts from yours.

## The winding of any place, for a program of your own

On which winding does a place of the scan lie, and how many windings are two places apart?

```
python3 turnlinks.py at PHerc0125 places.csv --out answer.csv
python3 turnlinks.py at PHercParis4 pairs.csv --pairs --level 2 --out answer.csv
```

`places.csv` has x, y, z of one place in a line, in voxels of the full scan. `--level 2`: they are voxels of its level 2. `--volume 20261223220532`: they lie in another scan of this scroll, for example in its new reconstruction of 23 December 2026. The program fetches [our closed windings](DATA.md) of the scroll once (30 to 170 MB, 19 scrolls), needs neither a solved run nor a GPU, and adds to every line:

| column | what it says |
|---|---|
| `winding` | the number of the winding, as its folder in the files is called. It grows by one from sheet to sheet outward. Empty: there is no surface within 63 µm (`--within`) |
| `turns` | the same counted along the sheet, with the part of the turn |
| `um` | how far the place lies from the surface, outward |
| `detected` | 1: a sheet was detected there. 0: the surface only bridges a gap |
| `trust` | how likely it is that the winding is still on its sheet there, in per cent |
| `second` | 1: another winding is within the distance, too |

With `--pairs` a line holds two places, and `apart` says how many windings the second one lies further out, seen from one side of the roll.

> **Corrected on 30 December, 23:00 UTC.** For three and a half hours before, `--volume` led the places of another scan the wrong way, so its answers were wrong: in the new reconstructions the places were up to 1 mm off. If you have used `--volume`, fetch the program again and ask again. Without `--volume` nothing was wrong, and neither was anything in VC3D.

**How often is it right?** In Scroll 1 people have marked rows of sheets, one number for every sheet. We take all pairs of marks in a row that lie one to six windings apart, and ask how many windings lie between them:

| | pairs | `apart` is right (95 % interval) |
|---|---:|---:|
| all | 8,156 | 91.4 % (88.1 to 94.1) |
| with an answer | 98 % of them | 93.5 % (90.9 to 95.6) |
| **`trust` of 90 or more at both places** | 55 % | **98.3 %** (97.0 to 99.3) |
| 80 to 89 at the lower one | 36 % | 91.9 % (88.3 to 95.0) |
| below 80 | 6 % | about 60 % |

This is with `--alone`: our windings from the scan alone, which know nothing of these marks. So take this option for a fair test; the best windings, which are taken without it, have such marks in them. To repeat it, in about a minute:

```
python3 src/eval/marked_pairs.py make pairs.csv
python3 turnlinks.py at PHercParis4 pairs.csv --pairs --level 2 --alone --out answer.csv
python3 src/eval/marked_pairs.py score answer.csv
```

In a program of your own:

```python
import sys; sys.path.insert(0, "src"); import tl_at
scroll = tl_at.Scroll("PHerc0125")
found = scroll.at(places)               # an array of x y z; found["winding"], found["trust"] ... are arrays
apart = scroll.apart(first, second)     # two arrays of x y z: whole numbers, NaN without an answer
```

[PatchTies](RESULTS.md#in-somebody-elses-fits-of-scroll-1) has made inputs for the team's spiral fit from such numbers of ours.

## A new scroll

*Only a part of a scroll that has a [configuration](../configs)? [GitHub can make it](INSIDE_VC3D.md#start), or [the whole of it](#a-whole-scroll-without-a-computer-of-your-own), without a computer of your own.*

You need three things:

- **A surface prediction** as OME-Zarr (version 2). Every voxel above 0 counts as surface, so cut off a probability map at a threshold first. The level that is used must have voxels of 17 to 19 µm.
- **The CT scan** that it was made on, as OME-Zarr with 8 bits per voxel and pyramid levels down to 4 or 5. Both can be a path in the bucket of the Vesuvius Challenge, a URL, or a folder on your computer.
- **The umbilicus**: a few points along the inner end of the roll, one row every 100-200 planes. You can place them in any viewer. `CORE.json` holds the name of the `scroll`, the rows of the `core` as `[z, x, y]`, or `[z, x1, y1, x2, y2, ...]` along a flat core with the same number of points in every row, all in voxels of the full scan, and `cut_deg`: the direction in which the count starts again, preferably one in which the sheets lie cleanly next to each other (0 = right, 90 = down). `configs/core/*.json` are examples with notes, and `src/mkcfg.py` explains the rest.

This makes the run configuration from them. `--level` is the level of the *surface prediction* that has voxels of 17 to 19 µm: 1 for the predictions of the team, both on scans at 8.6 to 9.4 µm and on those at 2.4 µm (these begin at 9.6 µm, `-L2-` in the name), and 3 for a prediction that begins at 2.4 µm.

```
python3 src/mkcfg.py CORE.json SURFACE.zarr CT.zarr my.json --level 1
```

For a scan at 2.4 µm there is usually no public spacing field, so let the program count the sheets by the mass of the papyrus. This needs two more numbers, which it measures itself:

```
python3 turnlinks.py run my.json OUT --stages sheets,orient
python3 src/tl_weigh.py OUT        # says air_level and sheet_mass: write both into my.json
python3 turnlinks.py run my.json OUT
```

Is there a public spacing field for the scan? Then make a slab first and check what the field counts where two sheets touch, because this differs from scan to scan: `python3 src/eval/touching.py OUT` prints the line `"settings": {"RHO": ...}` that belongs in `my.json` ([why](PRIZE_SCROLLS.md#the-setting-that-was-wrong)).

**Where does the papyrus begin and end?** Some predictions continue into the support in which the scroll stood during the scan, and find sheets there. TurnLinks numbers them as well. The numbers in the papyrus stay as they are, but such sheets spoil the smooth field from which the closed windings are made, over the whole height. So look at the first and the last planes, and name those with papyrus in `my.json`, for example `"papyrus_planes": [576, 11712]`, in voxels of the level that is used. The configurations of PHerc. 800, 826, 1218 and 1447 have it. A run that is finished already can be cut: `python3 src/tl_cut.py OUT NEW --z0 576 --z1 11712`.

The configuration also says whether the sheet runs clockwise or counter-clockwise on its way outward. You can leave this out: `run` then finds it from the data before it numbers the sheets.
You can also find or check it separately:

```
python3 turnlinks.py sense CONFIG.json OUT     # makes six chunks for this; a later run in the same folder keeps them
python3 turnlinks.py sense OUT --curve         # for a run folder that exists
```

A few chunks are numbered with both directions, and the right one costs less. The answer can also be "not decided". Then few links hold whole windings together
([docs/METHOD.md](METHOD.md)), and you have to read the direction from a cross-section.

## A whole scroll without a computer of your own

GitHub lends its machines (four cores, 16 GB, no graphics card) free of charge to public repositories, and that is enough for a whole prize scroll. PHerc. 191 went from the public files to 108 closed windings there in 5.3 hours, with nobody watching, and nothing had to be installed. PHerc. 826, [started with the button](https://github.com/marttibot/turnlinks/actions/runs/52798192443) that is described here, took 1 hour 55 minutes, with sheetwalk as a second opinion and to the exact minimum. PHerc. 814, for which there had been no configuration before that day, took three hours.

1. **Fork this repository** on github.com; a free account will do. Leave the copy public (in a private one the machines are not free). Open *Actions* in it, and press the green button that allows its workflows.
2. Choose ***Unroll a whole scroll*** in the list on the left. *Run workflow* on the right opens a small form. Give the name of a [configuration](../configs), for example `PHerc0191`, and press the green button in the form; a few seconds later the run stands in the list. (The other fields can stay as they are: *machines* is how many share the work, and *how*, *fibres* and *solve* are explained below.) For a second opinion give the address of another unrolling as well, with one `tifxyz` folder per winding: a `.zip`, a `.tar.xz`, or a folder on the web, with `/` at the end. [sheetwalk](https://github.com/musicowololo-source/sheetwalk)'s of this scroll is `https://github.com/musicowololo-source/sheetwalk/releases/download/scrolls-1.1.0/PHerc0191-windings.tar.xz`, and those of the other scrolls are named in the same way.
3. **Some hours later** the page of the run says what has come out, and has files at its bottom. (GitHub shows both only to people who are signed in.) `PHerc0191_windings` stays for 90 days. It holds the closed windings as `tifxyz` in a zip file of their own; if you gave another unrolling, a second one with a list and pictures of the places where the two part; and if that one was to be corrected, a third one with both ways of getting it back. `pieces-0`, `pieces-1` ... and `numbers` stay for a week: unpacked into one folder, these are the solved run, for [`turnlinks.py live`](#one-after-the-other-live). If you gave fibres, unpack `numbers-after-the-fibres` on top of it. (`ready` and `solved-0` ... are only steps in between.)

Up to 18 machines share the pieces of sheet (of PHerc. 191 the slowest needed 15 minutes), then the numbers are solved in parts, joined, and carried on from there to the exact minimum for the whole scroll. GitHub ends every job after six hours. If that is not enough for the last step, the numbers of the joined parts are kept, which are close to it; for a badly crushed scroll choose *in parts* under *solve* at once. The result is the same as on a computer of your own: the same programs with the same settings.

**With fibres that people have traced.** The field *fibres* takes the address of a VC3D store (`.vcobj`), of an export (`.json`) or of a `.zip` with one of them, or the word `team` for the public fibres of the team's annotators (PHerc. 139, 332, 814, 1451, MANB and Scroll 1). The numbers then follow them, and the page of the run says how often the winding changes along them, before and after. [PHerc. 332 with the team's 306 fibres](https://github.com/marttibot/turnlinks/actions/runs/52940657143) went from the public files to closed windings in 27 minutes, and the winding changes along the fibres fell from 113 to 9. [PHerc. 1451 with its 792](https://github.com/marttibot/turnlinks/actions/runs/52953698750) took exactly an hour, and they fell from 451 to 7. (Here all fibres go in at once. One after the other, as in `live`, [2 are left](CLAIMS.md) in PHerc. 332, and none in 1451.)

**An unrolling of your own is corrected in the same way,** of any scroll and from any program. Give its address under *other*, choose *to be corrected* under *how*, and fill in *fibres*. Your unrolling then has a strong say, the fibres go in, and beside our windings yours comes back with the corrected numbers, in two ways: as closed windings laid onto your surfaces, and as [your surfaces themselves, only renumbered](SURFACES.md#or-as-it-is-only-renumbered---renumbered). Along these 306 fibres the winding changes 16 times in [scrollturns' windings of PHerc. 332](https://github.com/marttibot/turnlinks/actions/runs/52942497451), and never after the correction; in [AxWraps'](https://github.com/marttibot/turnlinks/actions/runs/52988042746) it changes 10 times, and once afterwards. Each took 24 minutes. (Windings and fibres may lie in any scan of the scroll that [`tl_vc3d.py`](../src/tl_vc3d.py) knows. In which one, their `meta.json` or the store has to say.)

### Your own unrolling of PHerc. 332, corrected and scored

For PHerc. 332, in which the team numbers its fibres and scores its own fits, there is a button of its own. Under *Actions* in your fork (step 1 above) choose ***Correct an unrolling of PHerc. 332***, and give the address of a `.zip`, `.tar` or `.tar.xz` (on GitHub, Hugging Face or anywhere else), or of a folder on the web with `/` at the end, with one `tifxyz` folder for every winding. One of GitHub's machines corrects it with the 244 fibres that the team trains its fits with, 172 of them with their winding numbers. After about 25 minutes the file `corrected` lies under the run. It gives your unrolling back in two ways, with the same numbers. `windings` are closed windings, laid onto your surfaces. `renumbered` are your own surfaces: no vertex has moved, only the numbers have changed where the fibres say so ([which to take](SURFACES.md#or-as-it-is-only-renumbered---renumbered)). The page of the run says what that has done, also by [the team's own benchmark](RESULTS.md#the-teams-benchmark-for-every-unrolling), whose 22 fibres, 51 lines and 597 patches are not used for the correction. (You have to be signed in to GitHub to see both.) [For the windings of scrollturns](https://github.com/marttibot/turnlinks/actions/runs/52977780379) it says:

| | scrollturns | `windings` | `renumbered` |
|---|---:|---:|---:|
| **the fibres that were given:** so often the number changes along them ↓ | 12 | 0 | the same |
| **the team's benchmark, not given:** points of its 22 fibres on a wrong winding ↓ | 15.3 % | 11.2 % | 10.7 % |
| points of its 51 lines within a quarter winding ↑ | 74.9 % | 75.5 % | 75.2 % |
| the same, within half a winding ↑ | 91.4 % | 93.1 % | 92.4 % |
| area of its 597 patches that lies on one winding ↑ | 81.0 % | 82.3 % | 81.1 % |

*↓ less is better, ↑ more is better. From one run to the next the numbers can differ by up to 0.3 points.*

Two unrollings that came out on 31 December went through the same program. In [AxWraps](https://github.com/marttibot/turnlinks/actions/runs/52974652890) the number changes once instead of 9 times along the given fibres. Of the points of the held fibres 14.0 % lay on a wrong winding; it is 11.1 % in `windings` and 9.7 % in `renumbered`, which loses nothing on the lines (76.5 and 92.8 % within a quarter and half a winding; 76.0 and 92.8 % in `windings`). [pelurus](https://github.com/marttibot/turnlinks/actions/runs/52988265946) gains less at the held fibres: from 15.2 to 14.6 and 13.5 %.

Not every unrolling gains everywhere. In [VOLUTA's windings](https://github.com/marttibot/turnlinks/actions/runs/52988323635) the held fibres improve from 52.8 to 28.9 % on a wrong winding (renumbered: 28.5 %), but the points of the lines within a quarter winding fall from 77.0 to 61.9 % (63.2 %). If the windings are first counted by [the table of offsets](https://github.com/AndreasHad04/voluta-pherc0332/blob/main/number_to_add.csv) that its author has published, [it is](https://github.com/marttibot/turnlinks/actions/runs/52988359895) 33.0 to 26.4 % and 75.1 to 73.5 % (74.3 %). So the nearer an unrolling's own count is to the truth, the less there is to lose. And a fit that was made with these fibres [gains nothing from them](RESULTS.md#the-teams-benchmark-for-every-unrolling).

The name of every folder has to end in the number of its winding, as in `w+012` or `turn_012` (`w012b` is a second piece of it); a long strip has to be cut into windings first. If `meta.json` does not say how large a voxel is, give it under *um*. If there are several unrollings in one file, name the folder. What runs there is [`remake_0332.py`](../src/eval/remake_0332.py), and you can run it on your own computer as well.

## Requirements

- Memory, measured on PHerc1447: 2 GB for `sheets` and for `evidence`; 0.3 GB per million sheetlets for `label` (a whole scroll has 1 to 28 million); 3 to 4 GB for `surfaces` of a whole scroll. No GPU.
- Disk: about 1 MB per plane on PHerc1447 for the run folder, so roughly 10 GB for the whole scroll, plus the surfaces.
- Downloads for a whole scroll of this size (10,100 planes), extrapolated from the example: about 18 GB.
- Only free packages, see `requirements.txt`. PyTorch only for reading ink from the scan. The CT must have 8 bits per voxel.

