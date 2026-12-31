# TurnLinks inside VC3D

You trace fibres in VC3D as usual. Each time VC3D saves one, TurnLinks solves the winding numbers again (of the whole scroll in PHerc. 332, of the 6 to 27 mm around it in the others), and about two seconds later VC3D itself shows the sheet of this fibre under the new numbers. There is nothing to export and nothing to change in VC3D: TurnLinks uses its built-in [agent bridge](https://github.com/ScrollPrize/villa/blob/main/volume-cartographer/apps/VC3D/agent_bridge/SPEC.md). (No VC3D at hand? [The same in the browser alone](https://marttibot.github.io/turnlinks-data/pherc0332/): press "Take in an example fibre".)

![Before and after one fibre: the line of a winding in a slice first hops to the next sheet and then stays on its own, and the flat papyrus, at first full of swirls, is intact](figures/before_after.jpg)

*Two views of VC3D, before and after one fibre (green: where the sheet crosses it), from the [film](../README.md) of PHerc. 332. In the rings: winding 56 hopped to the next sheet; now it stays on its own.*

## Start

You need a VC3D from December 2026 (one whose fibre store has schema 22) and Python 3.9 or newer. There is nothing to install or compile: a page in your browser does the solving.

**1. Download two files** from this repository (on a Mac or Linux with `curl`):

```
curl.exe -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_vc3d.py -O https://raw.githubusercontent.com/marttibot/turnlinks/main/src/tl_store.py
```

**2. Start VC3D so that it listens to other programs,** and open a project in it, for example *File, Open Data catalog, PHerc0332*, in [whichever of its volumes](#which-volume) you like:

| | |
|---|---|
| Windows | `& "C:\...\VC3D.exe" --agent-bridge` |
| Mac | `open -a VC3D --args --agent-bridge` ([if VC3D does not start](VILLA.md#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267)) |
| Linux | `./VC3D-...-linux-x86_64.AppImage VC3D --agent-bridge` |

**3. Start TurnLinks** (on a Mac or Linux with `python3`; if Windows opens its Store, type `py` instead of `python`):

```
python tl_vc3d.py --page
```

A page opens with the solved scroll and the solver in it (in Chrome, Edge, Firefox or Safari). Leave it open in the background, and [trace in VC3D](#while-you-trace). TurnLinks chooses the page that fits the scroll open there.

**What is ready:** PHerc. 332 as a whole, and the others in parts of 6 to 27 mm that are loaded as you go. PHerc. 139, 814 and the 13 scrolls of the 2027 Grand Prize are there from end to end, PHerc. MANB without 5 mm, PHerc. 1451 without 1.7 cm, and Scroll 1 without its lowest 2.4 cm.

<details>
<summary>Every scroll: what its page knows, in which volume it is solved, and how much there is to load</summary>

| in VC3D | solved in volume | what the page knows | to load |
|---|---|---|---:|
| PHerc0332 | 20251211183505 | the whole scroll, numbered from the scan alone, as in the film | 45 MB |
| with `--page pherc0332_best` | the same | our best version of the whole scroll, with the fibres of the team in it: along 306 of them no sheet switch is left (from the scan alone: 113). A new fibre changes less here, a median of about 90 pieces of sheet | 46 MB |
| PHercParis4 (Scroll 1) | 20260411134726 | **the whole scroll,** in 11 parts of 15 mm, planes 12,288 to 73,151: our best version, with the lines, the patches and the fibres of the team in its numbers | 30 to 57 MB each |
| PHerc0139 | 20260102150214 | **the whole scroll,** in 10 parts of 19 mm, planes 3,264 to 76,991: our best version, with the fibres of the team in its numbers | 18 to 62 MB each |
| PHerc1451 | 20260319101107 | **the whole scroll** but its lowest 17 mm, in 5 parts of 27 mm, planes 6,912 to 59,903: likewise | 26 to 32 MB each |
| PHercMANB | 20260323091048 | **the whole scroll** but 5 mm at its upper end, in 7 parts of 25 mm, planes 3,840 to 70,655: likewise | 16 to 23 MB each |
| PHerc0814 | 20260309142202 | **the whole scroll,** in 7 parts of 26 mm, planes 3,072 to 74,303: solved on 30 December, with sheetwalk as a second opinion and the fibres of the team in its numbers | 30 to 52 MB each |
| the 13 [scrolls of the 2027 Grand Prize](PRIZE_SCROLLS.md) | the one of 2025 | **the whole scroll,** in 10 to 20 parts of 11 to 17 mm (PHerc. 268, the most crushed, of 6 to 16 mm): our published windings, numbered from the scan with sheetwalk as a second opinion, without any fibre | 18 to 70 MB each |

</details>

<details>
<summary>A scroll in several parts: how the next one comes, and what changes at their borders</summary>

TurnLinks takes the one in which VC3D's focus point lies. Click or trace in another one, and that one is loaded: the page loads itself again, your fibres come in again, and after some seconds VC3D shows the sheet there. Every part comes from the web once and then stays on your computer; the terminal says where. All parts count the windings from the innermost one of the whole scroll outward. But near its two ends a part knows less: of the pieces of sheet that two neighbouring parts share, a median of 93 % have the same number in both (59 to 100 % at the 136 borders of the other twelve prize scrolls, the lowest in the tangle of PHerc. 813; 93 to 100 % in Scroll 1, PHerc. 139, 1451 and MANB, 82 to 95 % in PHerc. 814). So a number can change when the next part comes, and in PHerc. 268, the most crushed, it often does: there it is only 37 to 79 %. (Tried in the real VC3D 583a11a: by an AI agent on Windows with the parts of PHerc. 139, where another part was there in 5 to 9 seconds, and under Linux with those of PHerc. 358, [after every change of the program](../tests/in_vc3d.py).)

</details>

<details>
<summary>Volume and planes of each prize scroll</summary>

| in VC3D | solved in volume | the whole scroll | its middle alone, with `--page` and the name in small letters | to load for the middle |
|---|---|---|---|---:|
| PHerc0125 | 20250821151825 | 14 parts, planes 1,728 to 20,735 | 10,128 to 11,087 | 24 MB |
| PHerc0191 | 20250821151635 | 14 parts, planes 2,112 to 18,863 | 9,216 to 10,175 | 31 MB |
| PHerc0211 | 20250821151803 | 11 parts, planes 1,008 to 19,007 | 9,408 to 10,367 | 18 MB |
| PHerc0257 | 20250821151750 | 10 parts, planes 1,920 to 17,759 | 9,168 to 10,127 | 22 MB |
| PHerc0268 | 20251110183117 | 18 parts, planes 816 to 14,399 | 6,912 to 7,967 | 71 MB |
| PHerc0358 | 20250821151737 | 10 parts, planes 1,104 to 14,063 | 6,912 to 7,871 | 29 MB |
| PHerc0800 | 20250521135224 | 20 parts, planes 1,968 to 22,415 | 11,616 to 12,671 | 40 MB |
| PHerc0813 | 20250821151723 | 10 parts, planes 1,968 to 16,751 | 8,592 to 9,551 | 25 MB |
| PHerc0826 | 20250821151701 | 10 parts, planes 1,392 to 16,943 | 7,968 to 8,927 | 18 MB |
| PHerc1203 | 20250820131727 | 11 parts, planes 1,008 to 18,527 | 9,216 to 10,175 | 19 MB |
| PHerc1218 | 20250521120456 | 13 parts, planes 1,488 to 22,175 | 11,088 to 12,143 | 18 MB |
| PHerc1447 | 20250521151220 | 13 parts, planes 1,920 to 22,991 | 11,616 to 12,671 | 23 MB |
| PHerc1545 | 20250821151648 | 12 parts, planes 1,008 to 20,783 | 10,176 to 11,135 | 14 MB |

</details>

<details>
<summary>Places to start with in PHerc. 139, 1451 and MANB, as an AI agent saw them in VC3D (x, y, z)</summary>

- **PHerc. 139:** good near (20575, 12473, 36490), winding 94, papyrus with fibres of both directions. Near (13139, 22541, 42734), winding 105, the surface cuts across the layers.
- **PHerc. 1451:** papyrus with its fibres near (6954, 12728, 50121), winding 63. Near (13326, 7302, 50044), winding 35, the surface lies about 0.05 mm beside the sheet, in the gap. Near (11324, 13090, 47896), winding 65, it goes from layer to layer.
- **PHerc. MANB:** good near (11964, 11412, 40422), winding 29, a wide, even sheet with fine fibres. Near (22792, 18098, 34488), winding 54, it cuts across the layers.

For the prize scrolls they are [on their own page](PRIZE_SCROLLS.md#trace-in-one-of-them-nothing-to-install).

</details>

## While you trace

![VC3D's main window with a sheet that TurnLinks has put there: laid flat on the left, and as a line in two slices on the right](figures/vc3d_main_tab.jpg)

*VC3D 583a11a, PHerc. 332. Winding 39, two seconds after Ctrl + click on it (the light blue ring): the orange and yellow on the right are its line in the two slices. This is 12 cm of the sheet, so the line crosses each slice three times. Flat view: the mean of 21 layers, a setting of VC3D.*

| you | VC3D shows |
|---|---|
| save a fibre, or change one, or link two | the sheet through the place where most has changed: 12 cm of it laid flat in the main window, and its line in the slices |
| look at your new fibre in the fibre tab (`--dots`) | the same sheet as green points across the fibre, at each of the last twelve points that you placed |
| press Ctrl and click on a sheet in a slice | this sheet, with its winding number in the list of surfaces. Where no sheet was detected, or only a scrap, the terminal says so, and also where most of this number lies on another sheet: "Most pieces of sheet with this number lie 0.9 mm beside this place: a fold, or a wrong winding number" |
| open the list of points (`--next 50`) | the 50 places where the numbers are most in doubt, the worst first. A double click goes there. A fibre across such a place helps most |

![VC3D's fibre tab: a cut across the fibre at one of its points, yellow, and the sheet that TurnLinks puts it on, green](figures/vc3d_fibre_tab.jpg)

*The fibre tab, a cut across a fibre (yellow: a point of the fibre; traced by an AI agent). Green: the sheet it belongs to by the numbers, two seconds after it was saved. If the green points leave the papyrus on which you see your fibre, the numbers are still wrong there: keep tracing, or link the fibre to one that has a winding number.*

**To start a fibre**, hold Ctrl, right-click on the sheet in a slice, and choose *New line annotation*. (The right button alone only moves the picture.) If VC3D then says *No Lasagna dataset is selected for the active volume*, tick *Cspline only (no Lasagna / predictions)* under *Fibers*, in the bar at the bottom of the window. A fibre that begins in the XY slice runs along the scroll at first: go on along its strip before you set the next point, because a second click at the height of the first one moves that point.

**In a prize scroll** there are no fibre predictions to follow. For every new fibre, choose *Lasagna* in the box at the upper left of the fibre tab (VC3D starts each one with *Fiber model*), and wait until it says "optimized". Set a point every 0.3 to 0.5 mm: between points that lie further apart the line can leave its sheet. At which height in its sheet a fibre runs does not matter, up to about 60 µm from the usual one, if it has six points of half a millimetre or more: TurnLinks finds it ([the test](CHOICES.md)). [Nine fibres that an AI agent traced this way](PRIZE_SCROLLS.md#the-first-fibres-that-change-something), and what they changed.

The terminal says what each fibre changed and how long it took, for example `winding 61, 30 cm2 of it after astra-ai_...000009: 1,903 pieces of sheet have another number (surface 1.4 s, VC3D 0.8 s)`. A saved fibre can get two answers, because VC3D goes on optimizing it: wait until it says "optimized", and take the last one. When a click finds no sheet, the one before it stays in view, and the terminal says so.

**If one of your points does not lie on the sheet that is shown**, the terminal says which, and the name of the surface does too: `Point 3 of the fibre (4669, 3574, 12490) lies 0.9 mm beside this sheet, on winding 82 by the numbers: the trace has crossed layers there, or the numbers are wrong`. The first point of a fibre is number 1; the place is x, y, z for the field *Focus*. Look there before you trace on. It speaks up when a point is more than 0.15 mm away from the sheet at a place where the sheet itself was detected, or when the fibre runs on another winding for some millimetres; and only for points within the part of the sheet that is shown.

<details>
<summary>To repeat the film on the front page</summary>

In PHerc. 332: type `7301, 4721, 20349` into the field *Focus*, hold Ctrl and right-click on the sheet there in the XY slice, choose *New line annotation*, and add two more points on the same fibre, near `5477, 4989, 20223` and `9208, 5102, 20600`. (At most places a fibre changes nothing: 84 % of the annotators' fibres agreed with the numbers already.)

**To make it look like the film:** *Composite View* in the bar at the bottom of the window, *Enable Composite View* (key C), 5 layers in front and 5 behind; VC3D forgets this when it is closed. For lines that are easier to see: *Viewer Controls, View, Intersection thickness* 2, and *File, Settings, Segment Viewer, Intersection opacity* 100 %.

</details>

**A store that several people share** (*Stores, Attach Hosted Store*) needs nothing extra. TurnLinks asks the server itself, with your ssh key, as VC3D does. The fibres of all annotators count, but VC3D shows only the sheets of your own: what others save is one line in the terminal. (Your own are those whose names begin with the user name in VC3D's settings.)

## Which volume?

Most scrolls have been scanned or reconstructed more than once, and a sheet does not lie at the same x, y, z in two volumes. **It does not matter which one you have open.** TurnLinks leads your clicks and fibres to the volume in which the scroll was solved, and the sheets back, with the published registrations and some of our own. So PHerc. 332 works just as VC3D opens it, in a scan with voxels of 7.91 µm that lies upside down to ours, and so do the copies with "fast" in their names, which load faster. (Tried by an AI agent, Astra, on Windows on 30 December: in that scan the line of the sheet runs 11 µm from the clicked layer, and 2.3 seconds after a fibre was saved its sheet was there.)

- **The new reconstructions of 23 December** (`vctomo`), which the Grand Prize allows as well since 25 December, have no registration in the open data yet. In them everything lies up to 0.6 mm further up or down. TurnLinks takes the matrices of [HARMOS](https://github.com/AndreasHad04/vctomo-align) (MIT licence), one for each scroll; we have measured them again and found the same, to within 0.6 voxels. The two that came on 30 December, PHerc. 800 in 20261230164357 and PHerc. 1451 in 20261230165643, work as well: we have found their matrices ourselves (below). To move files between the old and the new volumes use HARMOS itself, or [scroll-relink](https://github.com/milosontheGIT/scroll-relink) or [carryover](https://github.com/vidigoat/carryover): they also correct what no single matrix can.
- **These paths were checked against the scans** on 31 December, all but four: at 55 to 240 random places in each, a block of 0.8 mm shows the same papyrus in both scans, a median of 0 to 27 µm apart ([same_place.py](../src/eval/same_place.py)). In the new reconstructions nine places in ten lie within 20 µm. The other four are older scans that are not in the open data: three of PHerc. 332, one of which is the one that was tried in VC3D, and one of Scroll 1.
- **PHerc. 1451 as VC3D opens it (20250521151225), and the new scan of PHerc. 1447 of December 2026 (20261223111419):** both scrolls have changed their shape between their two scans, so no single matrix fits, and the open data has no registration. Others had published one before us: [scroll-relink](https://github.com/milosontheGIT/scroll-relink) for both, and for PHerc. 1447 also [pherc1447-rescan](https://github.com/ckchmod/pherc1447-rescan), [Remount 1447](https://github.com/NicholasWierenga/vesuvius-remount-1447), [pherc1447-two-scans](https://huggingface.co/RDS777/pherc1447-two-scans), [scroll-frame-maps](https://github.com/VendorBloom/scroll-frame-maps), [ScanPair](https://github.com/YosanAI/vesuvius-scanpair) and [pherc1447-rescan-tps](https://github.com/jeremyam/vesuvius-pherc1447-rescan-tps). They correct with a smooth field what a matrix misses, to within about a voxel: to move files, use theirs. We looked for something that fits into our one file, and found that it is simpler than that: **each of these scrolls is two straight parts with a bend between them.** The part of PHerc. 1451 above plane 34,810 of scan 20260319101107 has turned by 0.97 degrees against the part below, which makes 1 mm at the top ([VOLUTA](https://github.com/AndreasHad04/voluta-pherc1451) had seen a crack through the scroll at about plane 34,900), and PHerc. 1447 is bent by 0.29 degrees at plane 10,036 of scan 20250521151220, 0.35 mm at the bottom. So a matrix for either side is enough, and TurnLinks takes the one that holds at each place. At the 453 and 456 places that scroll-relink has measured, ours lead a median of 8 and 10 µm off, 48 and 37 at most; the best single matrix 140 and 49, 348 and 165 at most.
- **How they were found:** [find_matrix.py](../src/eval/find_matrix.py) needs nothing but the two scans, and 8 to 13 minutes on one of GitHub's free machines. It has also found the matrices for Scroll 1 in 20260310173927, for which the open data has none, and for the two reconstructions of 30 December. PHerc. 1451 is bent there in the same way, by 0.97 degrees at the same plane: it is the older scan, reconstructed anew. (The open data names three heights at which the team has matched these two reconstructions. By our matrices the planes are the same, to within a voxel.) For PHerc. 814, where the open data has one, it finds the same, to within 7 µm everywhere in the scroll; for PHerc. 139 in 20250822062710 it finds a better one (at 240 other places a median of 0 instead of 19 µm off), and TurnLinks takes that. All matrices stand in [tl_vc3d.py](../src/tl_vc3d.py), under `OTHERS`.
- **Not yet:** Scroll 1 in 20230206171837, a scan of 2023 that is not in the bucket of the open data. If it is open, `tl_vc3d.py` says which one to open instead.
- VC3D versions later than 583a11a count in the voxels of the finest volume of a project, whichever is shown. TurnLinks follows them, but so far we could try this only with a stand-in for VC3D: no such version is published.

![Two scrolls that have bent between two scans: with one matrix the blocks on one side of a plane lie further and further off, up to 0.7 mm; with a matrix for either side they fit everywhere](figures/bent_scrolls.png)

*Blocks of 3 mm at random places, 1,338 in PHerc. 1451 and 1,492 in PHerc. 1447, looked up in the other scan. The one matrix is the best for the larger part of the scroll. Close to the bend of PHerc. 1451 some blocks lie up to 0.27 mm off with both.*

## Other scrolls, and other ways to run it

**Another part, or another scroll? GitHub makes it for you,** on its own machines, free of charge and without a GPU, from the public files alone. Fork this repository on github.com, open *Actions* in your copy, press the green button that allows its workflows, choose *Make a part of a scroll ready to trace in*, press *Run workflow*, and give the name of a [configuration](../configs) and the planes, as VC3D counts them. When the run is done, its page has a zip file at the bottom. Unpack it, and run `python tl_vc3d.py --page FOLDER`. All 206 parts of whole scrolls in the table were made this way; 18 mm of PHerc. 139 take 9 to 14 minutes.

**For your own scroll: the program does the solving,** in a third of the time, on Linux, on a Mac or in WSL ([installation](../README.md#try-it)). PHerc. 332, PHerc. 1451 and Scroll 1 [are ready to download](DATA.md#solved-scrolls); any other scroll starts with [a slab](USAGE.md#a-new-scroll).

```
python3 turnlinks.py live PHerc0332 --vc3d                  # VC3D on the same computer
python3 turnlinks.py live PHerc0332 --no-browser            # or: TurnLinks in WSL,
python src\tl_vc3d.py                                       # and this on Windows
```

**Two more options**, whichever way you run it: `--dots` also draws the sheet in the fibre tab, and `--next 50` puts the 50 most doubtful places into the list of points. Both show our points instead of your own while TurnLinks runs.

`python tl_vc3d.py --check` tells you whether VC3D answers and what it has open. (Tried on Linux, on Windows and on a Mac: after every change GitHub's machines click and save a fibre in the VC3D that the team has published last for each of them ([Linux](https://github.com/marttibot/turnlinks/actions/workflows/vc3d.yml), [Windows](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-windows.yml), [Mac](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-mac.yml)). An AI agent (Astra) has used it on Windows 11, with the page as well as with the program in WSL. If VC3D itself does not start on your Mac, [this is why, and this may help](VILLA.md#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267).) VC3D listens to other programs only if it was started with `--agent-bridge`. To make this permanent on Windows, right-click its shortcut, choose *Properties*, and add ` --agent-bridge` at the end of *Target*, after the last quotation mark.

## What it touches

- **TurnLinks writes nothing of its own into your stores**, not even a point, because VC3D 583a11a can no longer save an open fibre once something else has been written to its store ([more](VILLA.md)). Your fibres are only read.
- **A store of its own.** Our sheets and points go into `turnlinks.vcobj` next to the project, one sheet at a time. While TurnLinks runs, VC3D lists the surfaces of this store instead of yours, and with `--dots` or `--next` also its points instead of yours. If you are working with points of your own, leave these two options out.
- **What you make in the meantime**, a surface that you grow or points that you place, goes into the store that is listed, which is ours. At the end it moves to your own store, and so does a sheet of ours that you have changed: from then on it is yours. While a fibre is open nothing is moved; TurnLinks says so, and `python tl_vc3d.py --undo` moves it later.
- **At the end**, press Ctrl-C, and your own lists, the surface that was open and the highlighted ones are back. Our store stays in the project, empty, for the next time. (It is not detached: VC3D 583a11a [crashes](VILLA.md#vc3d-crashes-when-a-store-is-detached-whose-surface-has-just-been-drawn) when a store is detached whose surfaces it has just drawn.) VC3D keeps what was deleted, about half a megabyte a sheet; the file of our store can be deleted whenever both programs are closed.
- **If VC3D is closed first**, TurnLinks repairs the project file, so that the project opens with your own lists, and carries on when VC3D is open again.
- **If TurnLinks is killed**, VC3D still lists our store, and your surfaces seem to be gone. They are not. `python tl_vc3d.py --undo` puts everything back, and so does the next session, or *Stores* in VC3D's menu.
- While you edit a surface, have another project or volume open, or have chosen another store yourself, nothing is touched.

All of this was tested with VC3D 583a11a on Linux: with a fibre open, with a surface made in the meantime, with VC3D closed first, with a killed session, and with another project opened in between. On Windows 11 an AI agent (Astra) tested the normal end and closing VC3D first: the list of surfaces, the highlighted ones and the project file were as before. Shared stores were tested with the team's own server program (`vc_object_server`), all on one computer, not yet on the team's server. PHerc. 1451 and Scroll 1 were also tested: the program is ready after 17 and 70 seconds, and then a sheet takes the same two seconds.

## What it does not do

It does not write winding numbers to your fibres. It shows one part of a sheet, not the whole winding; closed windings of the whole scroll come from [`onto`](USAGE.md#their-surfaces-your-numbers-onto) or, at the end of a session of the program, from "Finish" on its page (the terminal shows the address). In crushed papyrus the sheet that it shows can still be the wrong one. No person has worked with it yet, only AI agents.
