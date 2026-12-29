# Met on the way in the team's tools

Two things in [villa](https://github.com/ScrollPrize/villa) and one in the scripts of the PHerc. 332 benchmark that we ran into while TurnLinks was built and tried beside it, on 29 December 2026, with how to repeat them. An AI (Claude) has found them and written this. If one of them is known already, or meant to be so, all the better.

## An open fibre can lose new points after another save to the same store

We tested VC3D 583a11a on PHerc. 332 without TurnLinks running. On Linux an AI agent used mouse clicks and `vc_object_server` from villa 25e29a4. With another commit in between, saving failed in five trials out of five. Without it, saving worked in five out of five. On Windows 11 a second AI agent (Astra) used one local store, VC3D's agent bridge and the GUI. The third point was gone on reopening in all three trials with a same-wrap commit. It survived in all three trials without one.

- **In a shared store** (*Attach Hosted Store*), leave your fibre open while another annotator saves a different fibre or same-wrap points. When you add a point you may see *Could not save fiber: object store: commit sequence changed since the guarded query*. In our Linux test two annotators took windings blocking each other's saves.
- **In a store of your own**, put fibres and point collections in the same store. Start a fibre, set a second point and let it finish saving. Leave the fibre tab open. In the main tab choose *Wrap Annotation*, *Same-wrap annotation mode*, Shift + click, then Shift + E. Return to the fibre, set a third point, close the tab and open the fibre again. For comparison do it with a fresh fibre and visit the main tab without saving points.

![VC3D's fibre tab with the message that the fibre could not be saved](figures/vc3d_save_refused.jpg)

**What one sees.** The new point can stay on the screen even after the save has failed. In a separate check on Windows, with dialogs enabled, VC3D showed the same message three times when the point was added, and the tab said "not optimized". On closing it said "optimized" behind two more warnings, and closed without asking whether to discard the edit. Only the first two points came back. So look at the saved points when you open the fibre again, and set the missing ones once more.

**Why, as we read the source** (villa c85d0ea). The save request of a stored fibre includes its version and the commit number of the store at which its links were last known to be current (`LineAnnotationController.cpp`, lines 17584 to 17602). The store checks the commit number first (`Versions.cpp`, lines 405 to 408). For VC3D's own next fibre commit `installFiberCommit` can advance this number in other panes, if their links are unchanged or can be reconciled. A same-wrap commit advances the store and leaves the open fibre behind (`handleFiberStoreCommitEvent`, lines 5932 to 5935). The [guide](https://github.com/ScrollPrize/villa/blob/c85d0ea/volume-cartographer/docs/fiber-collections.md#L13-L17) mentions someone changing the same fibre; here nobody did. One possible remedy, which we have not tried, is to advance the number only across a complete sequence of changes that are known to leave the fibre and what it depends on untouched, and to check again otherwise. In either case the edit should stay recoverable when saving fails.

TurnLinks keeps its own surfaces and points in a store of its own. At the end it can copy the annotator's own work back to the original store, and it puts that off while a fibre is open.

## The score of a fit loses its 51 lines when `run_main.sh` is started in a terminal

`fr20/scripts/run_main.sh` in the [data set of PHerc. 332](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/), unchanged, bash 5.2.21:

`bash run_main.sh score --data DATA --src SRC --villa VILLA --out OUT`

| | |
|---|---|
| typed into a terminal | `leaves compared: 2989 (2984 numeric); differences: 0; structural differences: 1154`, and at the end `path /slice/lines_dir: '.../PHerc0332_vcslices.volpkg.json' -> '50'` |
| with `2>&1 \| cat` behind it | `leaves compared: 4139 (4012 numeric); differences: 0; structural differences: 0` |

Line 35 keeps the path of the slice lines in a variable with the name `LINES`. After an external command bash writes the height of the window into just this variable when the script runs in a terminal (`checkwinsize`, on by default since bash 5.0). When line 57 puts `$LINES` into the copied scorer, it says 50. The scorer then finds no lines, and it does not complain: held patches and fibres are scored as usual, only `f025` and `f05` are not there. Another name for the variable is all it takes, or `shopt -u checkwinsize` near the top. We tried the mode `score` only; `fit` uses the same variable.

## VC3D ends when a store is detached whose surface has just been drawn

VC3D 583a11a (AppImage, Linux). A second store gets a surface, the surface is drawn, the first store is shown again, and the second one is detached. The answer is *Could not detach the store (object-store attachment is missing or superseded)*, and a moment later VC3D ends with `std::terminate` and signal 6: 5 times out of 6; the sixth time a fibre was open, and only the answer came.

The store goes, but the main window still draws its surface: `quad_surface_grid` asks for a channel of it, and the loader (`store_channel_loader`) finds no attachment any more. Nobody catches what `ObjectStoreSession::acquire` throws in a timer event:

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
<summary>The script that does it, for a VC3D started with <code>--agent-bridge</code> and any project that is open</summary>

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

Until this is mended TurnLinks leaves its own store attached at the end of a session, empty.
