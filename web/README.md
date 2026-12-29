# A live session without a server

`export_live.py` turns a small run into a folder of files that any web server can serve, for example GitHub Pages. The solver itself runs in the page (`live.wasm`, 60 KB), and nothing is sent automatically. A small one, 4.1 mm of Scroll 1, is made like this:

```
SC=32 python3 turnlinks.py run configs/PHercParis4.json out/small --z0 4608 --z1 4800 --stages sheets,orient,evidence,label
SC=32 python3 web/export_live.py out/small FOLDER --fine 4692 4716 --um 9.6 --example web/examples.json:patch583@10 --example web/examples.json:patch6433@3 --example relative_windings.json:col63@3
python3 -m http.server --directory FOLDER 8000          # then open http://127.0.0.1:8000
```

It has to come from a web server, even if it is only this one. Opened as a file, the page does not start, because a browser does not let it read the files next to it.

**A whole scroll, for work.** With `--whole` the page is not a demonstration but a tool: every sheet can be laid flat, "Save for VC3D" makes a tifxyz surface from it, and marks are kept, saved and loaded. [PHerc0332](https://marttibot.github.io/turnlinks-data/pherc0332/) and [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/) are made like this, the first one from the [solved scroll](../docs/DATA.md#solved-scrolls):

```
python3 turnlinks.py unpack scroll PHerc0332_solved_{1,2,3}.zip
SC=32 python3 src/tl_parts.py scroll                               # solved once more with rounded weights: 4 minutes
SC=32 python3 web/export_live.py scroll FOLDER --whole --tiles 2,0,-1 --start 3511,757,1098
```

If other unrollings have been looked up in the run, `SC=32 python3 turnlinks.py live scroll --suggest 400`, run before the export, finds the rings where one of them counts a different number of windings all the way round, and places where one of them has more of a sheet. The page then goes through them with P. With `--send https://github.com/OWNER/REPOSITORY/issues/new` it gets a button "Send marks", which opens this form with the marks in it (or puts them on the clipboard if there are many). `python3 turnlinks.py collect OWNER/REPOSITORY marks.json` gathers what people have sent.

Where somebody will look closely, at the suggestions, the questions and the 100 most doubtful places (`--close 100`), the page has the scan in its full resolution as well, 2.6 x 1.6 mm around each, 0.1 MB that is loaded when somebody goes there.

**A prize scroll.** [9 mm of PHerc. 1447](https://marttibot.github.io/turnlinks/pherc1447/) is a page of the same kind. The slab is made like [that of PHerc. 125](../docs/PRIZE_SCROLLS.md#do-it-yourself) (planes 5808 to 6336), but sheetwalk is only looked up and has no say:

```
python3 turnlinks.py witness out/1447 sheetwalk=PHerc1447/windings --look
SC=32 python3 src/tl_parts.py out/1447
SC=32 python3 turnlinks.py live out/1447 --suggest 400
SC=32 python3 web/export_live.py out/1447 FOLDER --whole --tiles 2,0,-1 --fine 6060 --near 5.6,3.8 \
  --start 6060,1370.4,2841.3@sheetwalk --take sheetwalk@6060,1370.4,2841.3 --shows "Watch an example" --credit "sheetwalk: musicowololo-source, CC BY-NC 4.0"
```

It loads 25 MB for 700,000 pieces, and the whole folder is 94 MB. `--near` is the size of the close-ups in mm, larger here because the scan is coarser. `--credit` is a line next to the buttons of the other unrollings, `--shows` the words above the examples. On a page for work an example sets a real mark: it stays, and `Z` takes it back.

If the JSON of a page (`const A = {...}` in `index.html`) has the key `example_fibre`, the address of a fibre that VC3D has exported, relative to the page, then the box for fibres has a button "Take in an example fibre". It takes this file in as if somebody had dropped it. The page of PHerc0332 has one.

The export takes a few minutes, most of it for reading the scan. For 1.4 million pieces of sheet the page loads 45 MB at the beginning, and later only what somebody looks at: a plane of the scan (about 2 MB), or the small pictures of a sheet that is laid flat (2 to 5 MB, `ct/p*.jpg`, a file for every winding and four layers of windows). The browser needs about 1 GB of memory. Two or three million pieces are the limit (2.2 million: 79 MB at the beginning, 2 GB of memory, and up to 3 when a mark moves a large part of the scroll); for a larger scroll, use a slab (`python3 src/tl_cut.py`).

`SC=32` rounds the weights to 1/32, which makes the files a third of the size and changes few numbers. The page of the slab loads 13 MB for 400,000 pieces, and about 1.8 MB of pictures for every plane that somebody looks at.
`examples.json` holds rows of points from two of the patches that people have verified for the team (PHercParis4, CC BY-NC 4.0); `relative_windings.json` is the team's own file ([from its spiral data set](https://dl.ash2txt.org/datasets/spiral_datasets/PHercParis4/)). `--example FILE:NAME` puts a button on the page that sets this point collection automatically; with `NAME@3` the page first lays the sheet of point 3 flat, so that you can see it change. The sheets around the examples can be laid flat in the page (`--flat 4`: four on either side; about 6 MB of small pictures, which are only loaded when somebody asks for them). If other unrollings have been looked up in the run (`turnlinks.py witness out/small sheetwalk=FOLDER voluta=FOLDER --um 2.4 --look`), the page can also lay a sheet flat as each of them has it (about 1 MB more for three of them), and `--take NAME@Z,Y,X` adds a button that takes over the sheet at this place from one of them. `--fine PLANE` gives a plane pictures at twice the resolution. `--about` is a sentence for the head of the page.

| File | Content |
|---|---|
| `live_wasm.cpp` | the few functions that the page calls; everything else is `src/tl_tension.h`, the same solver as in `turnlinks.py live` |
| `live.wasm` | made from it, without threads or other libraries |
| `in_page.js` | loads the problem, and answers what `src/tl_live.py` answers on a computer of your own. The page itself is `src/live.html` in both cases |
| `surface.js` | the sheet that is laid flat as a surface for VC3D, the same steps as in `src/tl_segment.py` |
| `for_work.js` | keeps the marks in the browser, saves them as a file, takes files in, follows a file that was dropped on the page (Chrome, Edge) or that lies at an address (`?marks=https://...`, or on your own computer with `python3 src/serve_marks.py FILE`), and opens the form that sends them |
| `for_vc3d.js` | with `?vc3d` at its address the page solves for VC3D: it asks `src/tl_vc3d.py --page` for work, takes in the fibres that are saved there, and sends the corrected sheet back as a surface. This also works while nobody is looking at the page |
| `renew.py` | puts the code and the solver of this folder into pages that were made before: `python3 web/renew.py PAGE/index.html ...`. Their data stay as they are |
| `test_node.mjs` | a short test of the solver: `node web/test_node.mjs FOLDER` |
| `test_page.mjs` | a test of these scripts, without a browser: `node web/test_page.mjs FOLDER Z Y X OUT`, with a place on a sheet. `tests/test_run.py` runs it on an artificial scroll |

To make `live.wasm` again, with [Zig](https://ziglang.org) (`pip install ziglang`) as the compiler:

```
cd web && python3 -m ziglang c++ -target wasm32-wasi -O3 -g0 -s -std=gnu++20 -fno-exceptions -Istub -mexec-model=reactor -o live.wasm live_wasm.cpp
```
