# TurnLinks inside VC3D

You trace fibres in VC3D as always. Whenever VC3D has saved one, the winding numbers of the whole scroll are solved again, and about two seconds later VC3D itself shows the sheet to which the fibre belongs, as the numbers are now. No page in a browser, no export, no change to VC3D: TurnLinks uses the interface that VC3D has for other programs, its [agent bridge](https://github.com/ScrollPrize/villa/blob/main/volume-cartographer/apps/VC3D/agent_bridge/SPEC.md).

![VC3D's main window with a sheet that TurnLinks has put there: laid flat on the left, and as a line in two slices on the right](figures/vc3d_main_tab.jpg)

*VC3D 583a11a, PHerc. 332. Winding 39, two seconds after Ctrl + click on it (the light blue ring). It is 12 cm of the sheet, so its line passes each slice three times. Flat view: the mean of 21 layers, a setting of VC3D*

## Start

You need VC3D of December 2026 (it has to be one whose fibre store has schema 22), and TurnLinks with a solved scroll. PHerc. 332, PHerc. 1451 and Scroll 1 [are there to download](DATA.md#solved-scrolls), any other scroll begins with [a slab](USAGE.md#a-new-scroll).

**Linux or Mac**

```
VC3D --agent-bridge                    # the AppImage: ./VC3D-...-linux-x86_64.AppImage VC3D --agent-bridge
python3 turnlinks.py live PHerc0332 --vc3d --dots --next 50
```

(`--dots` and `--next 50` add points to what is shown, see below; `--vc3d` alone shows the sheets.) Open the project first, for example *File, Open Data catalog, PHerc0332*, and choose the volume of the run, here 20251211183505 (2.4 µm). TurnLinks asks VC3D where the project keeps its fibres, and begins to watch them.

**Windows.** TurnLinks runs in WSL, VC3D on Windows, and a small program between them, with a Python on Windows that has NumPy:

```
& "C:\...\VC3D.exe" --agent-bridge                          # PowerShell
python3 turnlinks.py live PHerc0332 --no-browser            # in WSL
python src\tl_vc3d.py --dots --next 50                      # on Windows; it needs tl_vc3d.py and tl_store.py of src/ in one folder
```

`python src\tl_vc3d.py --check` says whether VC3D answers and what it has open. (the Windows side is written after the source of VC3D and not tried yet.)

VC3D listens to other programs only if it was started with `--agent-bridge`. To have it always: on Windows right-click its shortcut, *Properties*, and write ` --agent-bridge` at the end of *Target*, after the last quotation mark; on a Mac `open -a VC3D --args --agent-bridge`.

## While you trace

| you | VC3D shows |
|---|---|
| save a fibre, or change one, or link two | the sheet through the place where most has changed: 12 cm of it laid flat in the main window, and its line in the slices |
| look at your new fibre in the fibre tab (`--dots`) | the same sheet as green points across the fibre, at each of the last twelve points that you have set |
| press Ctrl and click on a sheet in a slice | this sheet, with its winding number in the list of surfaces |
| open the list of points (`--next 50`) | the 50 places where the numbers are most in doubt, the worst first. A double click goes there. A fibre across such a place helps most |

![VC3D's fibre tab: a cut across the fibre at a point that was set, yellow, and the sheet on which TurnLinks has it, green](figures/vc3d_fibre_tab.jpg)

*The fibre tab, a cut across a fibre (yellow: a point that was set; traced by an AI agent). Green: the sheet to which it belongs by the numbers, two seconds after it was saved. If the green points leave the papyrus on which you see your fibre, the numbers are still wrong there: go on tracing, or link the fibre to one that has its number.*

The terminal says what each fibre has done, for example

```
  astra-ai_20261229T105358560_000009.json: 23 points (5 of them on no sheet), 100 ms, 1,903 pieces of sheet have another number
  VC3D: winding 61, 30 cm2 of it after astra-ai_20261229T105358560_000009: 1,903 pieces of sheet have another number (surface 1.4 s, VC3D 0.8 s)
```

## What it touches

- **Your stores are only read.** Not even a point is written there, because VC3D 583a11a cannot save an open fibre any more once something else has been written to its store ("commit sequence changed since the guarded query").
- **A store of its own.** Our sheets and points go into `turnlinks.vcobj` beside the project, one sheet at a time. While TurnLinks runs, VC3D lists the surfaces of this store instead of yours, and with `--dots` or `--next` its points instead of yours, too. If you work with points of your own meanwhile, leave these two out.
- **What you make meanwhile**, a surface that you grow or points that you set, goes into the store that is listed, so into ours. At the end it moves to your own store, and so does a sheet of ours that you have changed: from then on it is yours. While a fibre is open nothing is moved; TurnLinks says so, and `python3 src/tl_vc3d.py --undo` moves it later.
- **The end.** Ctrl-C, and your own lists, the surface that was open and the highlighted ones are back. Our store stays in the project, empty, for the next time. (It is not detached: VC3D 583a11a crashes when a store goes whose surfaces it has just drawn.) VC3D keeps what was deleted, about half a megabyte a sheet; the file can be deleted whenever both programs are closed.
- **If VC3D is closed first**, TurnLinks puts the project file right, so that the project opens with your own lists, and goes on when VC3D is open again.
- **If TurnLinks is killed**, VC3D still lists our store, and your surfaces seem to be gone. They are not. `python3 src/tl_vc3d.py --undo` puts everything back, and so does the next session, or *Stores* in VC3D's menu.
- While you edit a surface, have another project or volume open, or have chosen another store yourself, nothing is touched.

All of this was tried on VC3D 583a11a on Linux: with a fibre open, with a surface made meanwhile, with VC3D closed first, with a killed session, with another project opened in between.

## What it does not do

It does not write winding numbers to your fibres. It shows one part of a sheet, not the whole winding; closed windings of the whole scroll come from [`onto`](USAGE.md#their-surfaces-your-numbers-onto) or at the end of a session with "Finish" on the page (its address stands in the terminal). In crushed papyrus the sheet that it shows can still be the wrong one. No person has worked with it yet, only AI agents.
