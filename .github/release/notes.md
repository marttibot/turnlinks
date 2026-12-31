**Save a fibre in VC3D, and seconds later see its corrected sheet.** TurnLinks solves the winding numbers around it again, exactly, on one CPU core, and shows you the sheet in VC3D itself: laid flat, and as a line in the slices. It comes after any automatic unrolling. VC3D stays as it is, and your fibres are only read.

![VC3D: the line of a winding hops to the next sheet, a fibre is traced across the jump, and two seconds later the line stays on its sheet](https://raw.githubusercontent.com/marttibot/turnlinks/main/docs/figures/inside_vc3d.webp)

*PHerc. 332 in the real VC3D, traced and filmed by an AI agent in one take, at a place that we chose. “Before” is shown twice.*

## Start

Download the two files below, start VC3D with `--agent-bridge`, open a scroll, and run

```
python tl_vc3d.py --page
```

Nothing to compile and nothing else to install, on Windows, Linux or a Mac: a page in your browser (Chrome, Edge, Firefox or Safari) does the solving. Then trace as always (hold Ctrl and right-click on a sheet, *New line annotation*), or Ctrl + click on any sheet to see it. [Every step](https://github.com/marttibot/turnlinks/blob/main/docs/INSIDE_VC3D.md#start). After every change this is tried in the VC3D that the team has published last, on Linux, on Windows and on a Mac. (If VC3D itself does not start on your Mac: [why, and what helps](https://github.com/marttibot/turnlinks/blob/main/docs/VILLA.md#vc3ds-package-for-the-mac-does-not-start-on-macos-158-and-267).)

## What is ready

- **To trace in, from end to end or nearly so:** the scrolls in which the team's annotators have traced fibres (PHerc. 139, 332, 814, 1451, MANB and Scroll 1), and all 13 scrolls of the 2027 Grand Prize, in whichever of their volumes is open ([one exception](https://github.com/marttibot/turnlinks/blob/main/docs/INSIDE_VC3D.md#which-volume)), the new scans and reconstructions of December included.
- **Where to trace next:** [lists of the places most in doubt](https://github.com/marttibot/turnlinks-data/tree/main/places) for 15 scrolls, as points for VC3D.
- **To download:** closed windings of [all 13 prize scrolls](https://github.com/marttibot/turnlinks/blob/main/docs/DATA.md#whole-prize-scrolls), as they lie in the scan and [laid flat](https://github.com/marttibot/turnlinks/releases/tag/flat), and of [six scrolls](https://github.com/marttibot/turnlinks/blob/main/docs/DATA.md) in which people have traced fibres; also AxWraps' unrolling of PHerc. 332 of 31 December, corrected with the team's fibres.
- **For any scroll with a configuration:** fork the repository, press a button, and GitHub's own machines [unroll the whole of it](https://github.com/marttibot/turnlinks/blob/main/docs/USAGE.md#a-whole-scroll-without-a-computer-of-your-own), free of charge, with the fibres that people have traced in it if there are any. [Another button](https://github.com/marttibot/turnlinks/blob/main/docs/USAGE.md#your-own-unrolling-of-pherc-332-corrected-and-scored) corrects your own unrolling of PHerc. 332 with the team's fibres, and scores it before and after. Your surfaces can stay as they are: then no vertex moves, only the numbers change.
- **Without VC3D:** [the whole of PHerc. 332 in the browser](https://marttibot.github.io/turnlinks-data/pherc0332/). Press **Take in an example fibre**.
- **For your own program:** [the winding of any x, y, z](https://github.com/marttibot/turnlinks/blob/main/docs/USAGE.md#the-winding-of-any-place-for-a-program-of-your-own), [the exact solver](https://github.com/marttibot/turnlinks/blob/main/docs/SOLVER.md) as two C++ headers without a library, and [the way from one scan to another](https://github.com/marttibot/turnlinks/blob/main/docs/INSIDE_VC3D.md#which-volume), found from the scans alone, also if the scroll has bent in between.

## What it does, measured

| | before | after |
|---|---:|---:|
| Held-back fibres of PHerc. 332 that lie mostly on a wrong winding: `scrollturns` | 19 of 172 | **2** |
| the same, `AxWraps` 1.2.0, out since 31 December | 21 | **4** |
| the same, `pelurus`, out since 31 December | 21 | **8** |
| the same, `max-unroll` of 24 and of 29 December | 109, 131 | **19, 40** |
| the same, `VOLUTA` 1.1 | 95 | **35** |
| Sheet switches along the 3,304 fibres of the team, once they are given | 822 | **4** |
| The team's `promote.py` for a spiral fit with the inputs of `scrollturns`, against its present recipe | NOT PROMOTED | **PROMOTE** |

One fibre takes a median of less than 0.4 seconds; the slowest of the 3,304 took 107 (in the browser about 1.5 times that). The main numbers have been [measured again](https://github.com/marttibot/turnlinks/blob/main/docs/CLAIMS.md) on 31 December from public files, on GitHub's own machines; a fork can do it once more with one button.

## Limits

By itself TurnLinks is not the best unroller: begin with the best one there is. No person has traced with it yet, only AI agents. A fibre without a winding number repairs its own sheet, not its neighbours. Where an unrolling was right already, a correction can harm. Nobody has checked the numbers of the prize scrolls, and where the published surface prediction passes over a sheet, a winding is missing in them. [What goes wrong](https://github.com/marttibot/turnlinks/blob/main/docs/RESULTS.md#10-what-goes-wrong)

Code: MIT. Data: CC BY-NC 4.0, made from the open data of the Vesuvius Challenge. Written by an AI, Claude, under the direction of the author.
