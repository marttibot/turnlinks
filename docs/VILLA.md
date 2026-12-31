# Bugs that we found in the team's tools

Two bugs in [villa](https://github.com/ScrollPrize/villa) and one in the scripts of the PHerc. 332 benchmark, which we ran into on 29 December 2026 while building TurnLinks and testing it alongside these tools, with steps to reproduce them; since 30 December, two remarks on villa's new exact winding solver: where it is missing, and which of its settings suits a large graph; and, since 31 December, [a package for the Mac that does not start](#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267). An AI (Claude) found them and wrote this page. If one of them is already known, or intended, all the better.

## An open fibre can lose new points after another save to the same store

We tested VC3D 583a11a on PHerc. 332 without TurnLinks running. On Linux an AI agent used mouse clicks and `vc_object_server` from villa 25e29a4. With another commit in between, saving failed in five trials out of five. Without it, saving worked in five out of five. On Windows 11 a second AI agent (Astra) used one local store, VC3D's agent bridge and the GUI. The third point was gone on reopening in all three trials with a same-wrap commit. It survived in all three trials without one.

- **In a shared store** (*Attach Hosted Store*), leave your fibre open while another annotator saves a different fibre or same-wrap points. When you add a point you may see *Could not save fiber: object store: commit sequence changed since the guarded query*. In our Linux test two annotators alternately blocked each other's saves.
- **In a store of your own**, put fibres and point collections in the same store. Start a fibre, add a second point and let it finish saving. Leave the fibre tab open. In the main tab choose *Wrap Annotation*, *Same-wrap annotation mode*, Shift + click, then Shift + E. Return to the fibre, add a third point, close the tab and open the fibre again. For comparison, repeat this with a fresh fibre and visit the main tab without saving points.

![VC3D's fibre tab with the message that the fibre could not be saved](figures/vc3d_save_refused.jpg)

**What you see.** The new point can stay on the screen even after the save has failed. In a separate check on Windows, with dialogs enabled, VC3D showed the same message three times when the point was added, and the tab said "not optimized". When the tab was closed, it said "optimized" behind two more warnings and did not ask whether to discard the edit. Only the first two points came back. So check the saved points when you open the fibre again, and add the missing ones once more.

**Why, as we read the source** (villa c85d0ea). The save request of a stored fibre includes its version and the commit number of the store at which its links were last known to be current (`LineAnnotationController.cpp`, lines 17584 to 17602). The store checks the commit number first (`Versions.cpp`, lines 405 to 408). When the next commit is a fibre commit of VC3D's own, `installFiberCommit` can advance this number in other panes, if their links are unchanged or can be reconciled. A same-wrap commit advances the store and leaves the open fibre behind (`handleFiberStoreCommitEvent`, lines 5932 to 5935). The [guide](https://github.com/ScrollPrize/villa/blob/c85d0ea/volume-cartographer/docs/fiber-collections.md#L13-L17) mentions someone changing the same fibre; here nobody did. (In a store of your own the message is the same.)

**A fix that we have tested**, in a build of 583a11a. VC3D already advances this number after its own fibre commits; with the fix it does so after every commit that it hears of, provided that the commit has changed neither the open fibre nor one of its links. Otherwise everything stays as it is. (The second annotator's point stayed in the store in every trial.) Comparing the names in the commit is not enough: in an overlay store a new link does not give its two fibres a new version, and the next save would then silently delete another annotator's new link. So the fix also looks up which fibres a changed link joins.

| in between, while the fibre is open (real clicks, read from the store afterwards) | new point saved, 583a11a | with the fix |
|---|---|---|
| a store of your own: same-wrap points | 0 of 5 | **5 of 5** |
| a shared store: the second annotator starts a fibre | 0 of 5 | **5 of 5** |
| a shared store: the second annotator's same-wrap points | 0 of 5 | **5 of 5** |
| the same, with the next click straight away | 0 of 3 | 3 of 3, in two of them after the message |
| *the second annotator changes the open fibre itself, so that a save must not go through as it is* | *refused in 4 of 6; in 2 VC3D had reopened the fibre in between, and both points are kept* | *the same, 4 and 2* |

The team's `--test-object-store` (with new checks for this), `--test-surface-panel` and `--test-viewer-regressions` pass. VC3D hears of a commit within 0.25 s in a local store and 2 s in a shared one; a click before that still shows the message, and the point is stored with the next automatic save. The fix has 64 lines in `LineAnnotationController.cpp` and `.hpp`, was written by an AI, and nobody has reviewed it. Like volume-cartographer it is under the GPL, so it is not in this repository. We have posted the bug, with the change attached, in the forum #robots of the Vesuvius Challenge on Discord (30 December 2026); if you want it here, [ask us](https://github.com/marttibot/turnlinks/issues).

TurnLinks keeps its surfaces and points in a store of its own. At the end it can copy the annotator's own work back to the original store, but postpones this while a fibre is open.

## VC3D's package for the Mac does not start on macOS 15.8 and 26.7

**What happens.** `VC3D-583a11a-2026-12-29-macos-arm64`, the package that is offered now, ends before its window opens. On GitHub's machines with macOS 15.8.3 and with 26.7.3 (Apple M1, virtual) all 12 starts failed, `VC3D --version` included, with a segmentation fault or a trap ([the log](https://github.com/marttibot/turnlinks/actions/runs/52900962968)). The team tries every package with this same call before it is published, on another machine with macOS 15, and there it had passed. So it may work on some Macs; on how many it fails we do not know. In villa's issues we have found nothing about it.

**Why.** `main()` calls `QApplication::setWindowIcon(QIcon(":/images/logo.png"))` (`VCAppMain.cpp`, line 334). On a Mac Qt makes a picture of the system out of it:

```
  CoreFoundation   CF_IS_OBJC                      ends here
  CoreGraphics     CGColorSpaceGetType
  CoreGraphics     CGImageCreate
  QtGui            QImage::toCGImage() const
  QtGui            QGuiApplication::setWindowIcon(QIcon const&)
  VC3D             main
```

The package brings Qt 6.11.1. There the colour space that Qt gives to `CGImageCreate` has already been freed: in the debugger its address no longer holds an object. This happens with a picture that has a colour space of its own, and `logo.png` says `sRGB`. Qt has the fault as QTBUG-147602, and names the same cause in [the change that mended it](https://github.com/qt/qtbase/commit/08e464f85597), which came with 6.11.2. We tried the same call with the same picture in Qt as it comes for Python, on both machines ([the log](https://github.com/marttibot/turnlinks/actions/runs/52902179829)):

| | `logo.png` as it is | without its colour space |
|---|---|---|
| Qt 6.11.0 and 6.11.1 | ends in 12 of 12 tries | works in 12 of 12 |
| Qt 6.10.2, 6.11.2, 6.12.0 and 6.12.1 | works in 24 of 24 | works in 24 of 24 |

**A fix.** The best one is to build the package with Qt 6.11.2 or newer (Homebrew has 6.12.1 now): that mends it for every picture. For the start alone it is also enough to save `logo.png` without its `sRGB` entry, or to leave the call out on a Mac, where the icon comes from the package itself (`logo.icns`):

```cpp
#ifndef Q_OS_MACOS  // the bundle has the icon, and Qt 6.11.1 reads a freed colour space here
    QApplication::setWindowIcon(QIcon(":/images/logo.png"));
#endif
```

We have not built VC3D for the Mac ourselves. We took the published package and left out this one call, with [a few lines that are loaded before it](../tests/vc3d_no_icon.cpp): then it starts on both systems, and on macOS 15.8.3 TurnLinks works in it as it does on Linux and Windows. The same traced fibre gives the same 259,145 pieces of sheet another number, and VC3D draws the same winding 74 ([the log](https://github.com/marttibot/turnlinks/actions/runs/52901540152); [after every change](https://github.com/marttibot/turnlinks/actions/workflows/vc3d-mac.yml)). On the machine with 26.7.3 VC3D starts, too, but ends when a scroll is opened; it has no graphics card, and VC3D says itself that it does not go with that.

**Until there is another package:** if VC3D does not start on your Mac, this may help. It needs Apple's command line tools (`xcode-select --install`).

```
curl -O https://raw.githubusercontent.com/marttibot/turnlinks/main/tests/vc3d_no_icon.cpp
clang++ -dynamiclib -undefined dynamic_lookup -o no_icon.dylib vc3d_no_icon.cpp
DYLD_INSERT_LIBRARIES=$PWD/no_icon.dylib /Applications/VC3D.app/Contents/MacOS/VC3D --agent-bridge
```

## On a Mac and on Windows, VC3D's fibre map is built without its solver

This one we have only read, in villa 521da2e, and not tried: the last published VC3D, 583a11a, is a few hours older than the change. Since [#3097](https://github.com/ScrollPrize/villa/pull/3097) the fibre map gives the traced fibres their windings with a solver that needs the library LEMON. Where LEMON is missing, `vc_object_store` is [built without this solver](https://github.com/ScrollPrize/villa/blob/521da2e/vc_object_store/CMakeLists.txt#L83-L88), and the solve [ends with an error](https://github.com/ScrollPrize/villa/blob/521da2e/volume-cartographer/core/src/fiber_graph/ScaffoldWindingSolve.cpp#L734-L735). The comment in the build file names macOS and MSYS2 as systems that do not package LEMON, and we have found it neither in Homebrew (its `lemon` is something else, a parser generator) nor in MSYS2. The team's script for the Mac [does not install it](https://github.com/ScrollPrize/villa/blob/521da2e/volume-cartographer/scripts/build_macos.sh#L90-L137). The Windows version is [made with MSYS2](https://github.com/ScrollPrize/villa/blob/521da2e/.github/workflows/vc3d-windows.yml#L60-L74) and a bundle of packages [without it](https://github.com/ScrollPrize/vc3d-deps/blob/d84dfa0/windows/packages.txt). Only [the script for Linux](https://github.com/ScrollPrize/villa/blob/521da2e/volume-cartographer/scripts/install_build_deps.sh#L78) installs it.

A solver that needs no library is [here](SOLVER.md#in-the-place-of-lemon-in-villa): two C++ headers under the MIT licence, with the same problem as input and the same minimum as the result, tried beside LEMON on graphs of up to ten million arcs.

## On a large graph, the exact winding solve needs its other setting

This is no fault, but good to know for whoever builds on it. The same solver offers two methods of LEMON, and is [meant for small graphs](https://github.com/ScrollPrize/villa/blob/521da2e/vc_object_store/include/vc_object_store/geometry/FiberWindingFlow.hpp#L10-L16), such as a scaffold of hand-traced fibres. So the network simplex is the default, [in C++](https://github.com/ScrollPrize/villa/blob/521da2e/vc_object_store/include/vc_object_store/geometry/FiberWindingFlow.hpp#L22), [in Python](https://github.com/ScrollPrize/villa/blob/521da2e/vc_object_store/python/FiberWindingBindings.hpp#L568) and [in `vc_wgraph`](https://github.com/ScrollPrize/villa/blob/521da2e/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d/fiber_wgraph_geometry.py#L40). Where villa itself has a large graph, it asks for cost scaling ([`fiber_lemon.py`](https://github.com/ScrollPrize/villa/blob/521da2e/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d/fiber_lemon.py#L167)), and [the scaffold solve](https://github.com/ScrollPrize/villa/blob/521da2e/volume-cartographer/core/include/vc/fiber_graph/ScaffoldSolveProfile.hpp#L42) takes it, too. We gave LEMON 1.3.1, called in the way in which villa calls it, the relations between the pieces of sheet of PHerc. 332 and parts of them, one after the other on one machine (30 December):

| nodes | arcs | network simplex, the default | cost scaling |
|---:|---:|---:|---:|
| 5,000 | 30,462 | 0.26 s | 0.25 s |
| 20,000 | 131,550 | 4.0 s | 1.3 s |
| 100,000 | 696,649 | 195 s | **12 s** |
| 400,000 | 2,838,056 | no answer in 30 minutes | **58 s** |
| 1,428,713 | 9,992,583 | no answer in 30 minutes | **5.5 minutes** |

Both reach the same minimum, and for a small scaffold the setting makes no difference. If you call the function yourself with more than some ten thousand nodes, pass `backend="cost_scaling"` (in `vc_wgraph`: `lemon.backend`). These are graphs of pieces of sheet; a graph of fibres may behave differently, and villa itself was not built for this. ([The same table with our solver beside it](SOLVER.md#in-the-place-of-lemon-in-villa).)

## The score of a fit loses its 51 lines when `run_main.sh` is started in a terminal

`fr20/scripts/run_main.sh` in the [data set of PHerc. 332](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/), unchanged, bash 5.2.21:

`bash run_main.sh score --data DATA --src SRC --villa VILLA --out OUT`

| | |
|---|---|
| typed into a terminal | `leaves compared: 2989 (2984 numeric); differences: 0; structural differences: 1154`, and at the end `path /slice/lines_dir: '.../PHerc0332_vcslices.volpkg.json' -> '50'` |
| with `2>&1 \| cat` behind it | `leaves compared: 4139 (4012 numeric); differences: 0; structural differences: 0` |

Line 35 stores the path of the slice lines in a variable named `LINES`. When the script runs in a terminal, bash overwrites this very variable with the height of the window after an external command (`checkwinsize`, on by default since bash 5.0). By the time line 57 puts `$LINES` into the copied scorer, it says 50. The scorer then finds no lines and does not complain: held patches and fibres are scored as usual, only `f025` and `f05` are missing. Renaming the variable is enough to fix it, or `shopt -u checkwinsize` near the top. We tried only the mode `score`; `fit` uses the same variable.

## VC3D crashes when a store is detached whose surface has just been drawn

VC3D 583a11a (AppImage, Linux). A surface goes into a second store and is drawn, the first store is shown again, and the second one is detached. VC3D answers *Could not detach the store (object-store attachment is missing or superseded)*, and a moment later it crashes with `std::terminate` and signal 6: 5 times out of 6; the sixth time a fibre was open, and only the message came.

The store is gone, but the main window still draws its surface: `quad_surface_grid` asks for one of its channels, and the loader (`store_channel_loader`) no longer finds an attachment. Nothing catches what `ObjectStoreSession::acquire` throws in a timer event:

```
  std::terminate   what(): object-store attachment is missing or superseded
  vc::objects::ObjectStoreSession::acquire
  vc::objects::ObjectStoreSession::readStore
  store_channel_loader
  QuadSurface::loadChannel
  QuadSurface::channel
  quad_surface_grid
```

<details>
<summary>A script that reproduces it, for a VC3D started with <code>--agent-bridge</code> and any open project</summary>

```python
import sys, time, tl_vc3d                              # src/tl_vc3d.py of TurnLinks, only its client for the agent bridge is used
vc3d = tl_vc3d.Bridge()
first = vc3d.ask("state.get")["routes"]["surface"]
second = vc3d.ask("stores.create", path=f"/tmp/second_{int(time.time())}.vcobj")["storeId"]
vc3d.ask("stores.route", kind="surface", storeId=second)
vc3d.wait(vc3d.ask("objects.import", kind="surface", path=sys.argv[1], tags=[])["jobId"])  # any tifxyz folder
while not (some := vc3d.ask("segments.list")["segments"]):
    time.sleep(0.2)
vc3d.ask("segments.activate", segmentId=some[0]["id"])
time.sleep(4)                                          # it is drawn
vc3d.ask("stores.route", kind="surface", storeId=first)
vc3d.ask("stores.detach", storeId=second)
```

</details>

Until this is fixed, TurnLinks leaves its own store attached at the end of a session, but empty.
