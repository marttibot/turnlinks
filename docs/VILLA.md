# Met on the way in the team's tools

Two things in [villa](https://github.com/ScrollPrize/villa) and one in the scripts of the PHerc. 332 benchmark that we ran into while TurnLinks was built and tried beside it, on 29 December 2026, with how to repeat them. An AI (Claude) has found them and written this. If one of them is known already, or meant to be so, all the better.

## An open fibre loses its new points when same-wrap points, or another annotator, are saved into the same store

VC3D 583a11a, `vc_object_server` of villa 25e29a4, PHerc. 332; none of our programs running. On Linux, an AI agent with real mouse clicks: with another commit in between the save was refused 5 times out of 5, without one it worked 5 times out of 5. On Windows 11 a second AI agent (Astra) repeated the case with a store of your own: 3 of 3 lost, 3 of 3 saved.

- **In a shared store** (*Attach Hosted Store*): your fibre is open, and another annotator saves something, a fibre or same-wrap points. Your next point is refused: *Could not save fiber: object store: commit sequence changed since the guarded query*. Two annotators who both have a fibre open block each other in turn.
- **In a store of your own:** start a fibre and set a second point. Set same-wrap points in the main tab (*Wrap Annotation, Same-wrap annotation mode*, Shift + click, Shift + E), go back, and set a third point.

![VC3D's fibre tab with the message that the fibre could not be saved](figures/vc3d_save_refused.jpg)

**What one sees.** Nothing beforehand. The message comes three or four times, and again with every further point. Behind it the tab says "not optimized", as in the picture; when the messages are gone it can say "optimized", and the new points are still on the screen. But they are not in the store: when the tab is closed they are lost, without a question. What helps: close the tab, open the fibre again, set the lost points again. That holds until the next commit.

**Why, as we read the source** (the same in main of today, 695c5dc). A save checks the version of the fibre, and also the commit number of the whole store at which the links of the fibre were last known to be current (`LineAnnotationController.cpp:17597`, `Versions.cpp:408`). `installFiberCommit` moves this number on in the other open fibres after a commit of VC3D's own fibre pane. A commit of points, or of somebody else, moves the store on (`handleFiberStoreCommitEvent`) and leaves the open fibre behind. [fiber-collections.md](https://github.com/ScrollPrize/villa/blob/main/volume-cartographer/docs/fiber-collections.md) speaks of a fibre that somebody else has changed since you opened it; here nobody has touched it. A remedy that we have not tried: move the number on after such a commit, too, if it names neither the fibre nor a link of it. A real conflict would still be refused.

TurnLinks keeps out of the way: it writes nothing into the annotators' stores.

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
