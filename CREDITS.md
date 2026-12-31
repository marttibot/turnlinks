# Credits

## Data

TurnLinks contains no scan volumes. It reads public data over HTTPS; each source keeps its own licence.

| Data | Source | Licence |
|---|---|---|
| CT volumes, surface predictions (m7), ink predictions, published segments and wraps | [Vesuvius Challenge open data on AWS](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) | CC BY-NC 4.0 |
| Umbilici of PHerc0139, PHerc0332, PHerc1451, PHercMANB and PHercParis4: the published umbilicus points, moved to the grid of the surface prediction (`configs/PHerc0139.json`, `configs/PHerc0139_2um.json`, `configs/PHerc0332.json`, `configs/PHerc1451.json`, `configs/PHercMANB.json`, `configs/PHercParis4.json`) | the same bucket | CC BY-NC 4.0 |
| Registrations between the volumes of one scroll (`src/tl_vc3d.py`): those of the open data; for the new reconstructions of 23 December 2026 the matrices of [HARMOS](https://github.com/AndreasHad04/vctomo-align) by AndreasHad; for the finer scan of PHerc. 1203 the matrix of [scroll-relink](https://github.com/milosontheGIT/scroll-relink) by milosontheGIT | the bucket above, GitHub | CC BY-NC 4.0, MIT, MIT |
| Lossy copies of the CT (volcomp) and sheet spacing fields (ufsm) | community uploads by Forrest McDonald on [dl.ash2txt.org](https://dl.ash2txt.org/community-uploads/forrest/volcomp/) | [data licence of the Vesuvius Challenge](https://dl.ash2txt.org/LICENSE.txt) |
| Hand-traced lines, winding anchors and published spiral fits of PHerc0332 (evaluation; the lines and anchors also to choose settings) | [dl.ash2txt.org](https://dl.ash2txt.org/datasets/spiral_datasets/PHerc0332/20251211183505/) | the same |
| Fibres that the team's annotators have traced in VC3D, and the links between them (evaluation, and marks in the data named `_best`) | [dl.ash2txt.org](https://dl.ash2txt.org/other/annotators/fibers_db/) | the same |
| Hand-made winding lines, verified patches, outer shell and rays of the neural winding model of PHercParis4: the inputs of the team's spiral fit (evaluation; the lines and patches also as marks in `PHercParis4_best` and the solved Scroll 1) | the bucket above, `PHercParis4/representations/spiral/` | CC BY-NC 4.0 |
| Rays of the winding surface model on PHerc0332 by [TAUIL](https://github.com/TAUIL-Abd-Elilah/wsm-winding-constraints-0332), with rays of [windcon](https://github.com/praysimanjuntak/windcon) in the same store (evaluation) | GitHub release | MIT |
| Spiral fits of PHerc1218, [First Light](https://huggingface.co/datasets/Jake-vc/first-light-pherc1218) by Jake-vc, and the HercUnwrap surface of PHerc1447 (evaluation) | Hugging Face, GitHub | see there |
| Unrollings of whole scrolls: [sheetwalk](https://github.com/musicowololo-source/sheetwalk) by musicowololo-source, VOLUTA for [PHerc0139](https://github.com/AndreasHad04/pherc139-unrolled), [PHerc1451](https://github.com/AndreasHad04/voluta-pherc1451) and [Scroll 1](https://github.com/AndreasHad04/voluta-paris4) by AndreasHad, [turncount](https://github.com/YKZidan/turncount) by Youssef Zidan, [max-unroll and nwc-spiral](https://github.com/SuperOptimizer/max-public) by SuperOptimizer (PHerc0332: evaluation, and max-unroll as a witness and for its surfaces in a test), VOLUTA for [PHerc0332](https://github.com/AndreasHad04/voluta-pherc0332) by AndreasHad (evaluation), [AxWraps](https://github.com/axquiles/AxWraps) by axquiles (PHerc0332: evaluation, and as a witness; the files `PHerc0332_axwraps` are its surfaces with corrected numbers, or lie on them), [pelurus](https://github.com/neimasilk/pelurus) by neimasilk (PHerc0332: evaluation, and as a witness and for its surfaces in a test), [scrollturns](https://github.com/NikhilGogu/scrollturns) by NikhilGogu (evaluation, and witnesses in the runs that are named so; the closed windings of `PHerc0332_best` and `PHerc0332_benchmark` lie on the surfaces of scrollturns) | GitHub | CC BY-NC 4.0 (data) |
| Scores of spiral fits on PHercParis4 by [OneSheet](https://github.com/praysimanjuntak/onesheet) and [windsync](https://github.com/mevlanayalcin/vesuvius-windsync): their published result files (comparison) | GitHub | MIT |
| Patches of the 13 scrolls of the 2027 Grand Prize, release [`patches-v1`](https://github.com/samvsnvsn/sheetvote/releases/tag/patches-v1) of [sheetvote](https://github.com/samvsnvsn/sheetvote) by samvsnvsn (evaluation) | GitHub release | CC BY-NC 4.0 |
| Reference patches [ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) and [ATLAS-30K](https://huggingface.co/datasets/Qualzz20/ATLAS-30K) (evaluation) | Hugging Face; ATLAS-15k is read from the team's cleaned copy on [dl.ash2txt.org](https://dl.ash2txt.org/datasets/surfaces/ATLAS-15k_surfaces_cleaned/) | MIT |

**Scroll 1 (PHerc. Paris 4) has an extra condition.** Until 25 June 2027 the [data access and publication notice](https://scrollprize.org/data_browser/PHercParis4) reserves the scholarly publication of its text for the teams named by the
Vesuvius Challenge and the Institut de France: no transcriptions, translations, interpretations or scholarly analyses without their permission. Examining, testing and technical experiments are allowed.
What we show of Scroll 1 is such an experiment with the unrolling. This repository says nothing about the text, and its pictures must not be used for that before the date either.

The points of the other umbilici (`configs/core/`) were placed by eye on cross-sections by an AI model (64 to 151 planes per scroll, 6 or 10 points in each) and checked on overlays.
The pictures in `examples/` and `docs/figures/` and the pages in `docs/scroll1/` and `docs/pherc0332/` show CT data (and for Scroll 1 the 3D ink prediction) of the Vesuvius Challenge (EduceLab, Vesuvius Challenge; CC BY-NC 4.0). They are not under the MIT licence of the code. Those with "FR20" also show a published fit of the team.
`web/examples.json` holds points from two of the team's verified patches of PHercParis4 (CC BY-NC 4.0). `src/eval/data` holds our own measurements on the published wraps of PHerc0139: where a trace leaves its sheet.

## Code

- [volcomp](https://github.com/SuperOptimizer/volume-compressor) (MIT): the decoder for the lossy CT copies is included unchanged in `src/third_party/volcomp`, from the copy in [villa](https://github.com/ScrollPrize/villa).
- [ufsm](https://github.com/SuperOptimizer/ufsm) (MIT) made the sheet spacing fields.
- Python packages: numpy, scipy, numcodecs, requests, tifffile, imagecodecs, OpenCV, numba, matplotlib, pyarrow.

Everything else was written for TurnLinks, by an AI (Claude) under the direction of the author. There are no GPL parts. Two other AI agents have reviewed the texts and programs of 29 December: Neon, and Astra, who also traced the eight fibres in VC3D that [WALKTHROUGH.md](docs/WALKTHROUGH.md) describes, and filmed it.

## Ink readers

`src/read_ink.py` runs public networks, it does not contain them. You download the weights yourself:
[Reader V3](https://huggingface.co/domenicor046/reader-v3) and [Reader V4](https://huggingface.co/domenicor046/reader-v4) by Domenico Russo, [Argus V3](https://huggingface.co/ruiconte/argus-v3) by ruiconte, and
[ink_9um](https://huggingface.co/scrollprize/ink_9um) by the Vesuvius Challenge team, all under the MIT licence. The team designed the network; `src/reader_net.py` is our own short version of it.

The picture `docs/figures/ink_0332.jpg` was read with [Reader V5](https://huggingface.co/domenicor046/reader-v5) by Domenico Russo (code MIT, weights CC BY-NC 4.0). `read_ink.py` does not run it.

## Ideas

- One click that numbers the sheets around it and lays the clicked one flat was published before by [layercount](https://github.com/arandomhooman/layercount), for a few square centimetres at a time. Our code is independent, and works on the numbers of a whole run.
- Joining the published counts of several programs was done before by [AxWraps](https://github.com/axquiles/AxWraps) (as vesuvius-wraps) and [jury](https://github.com/RaduGoga/jury). TurnLinks takes them into its own solve (`src/tl_witness.py`).
- Whole-number winding variables with "same sheet" and "next winding" links were published before: by [Thomas Kelly](https://github.com/tf-kelly/scrolls) for overlapping surface patches, solved exactly as a minimum-cost flow; by the team (waldkauz and sean) for fibres, the [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph.md) of villa; and by [HerculeX](https://github.com/adambetka2/HerculeX) and [lattice-unroll](https://github.com/mrwatts88/lattice-unroll).
  Our code is independent. `src/eval/hxrule.py` applies the wrong-wrap rule of HerculeX in our own words, so that both can be compared.
- The spiral fit and the ways to feed it: the Vesuvius Challenge team ([paper](https://arxiv.org/abs/2512.04927), [tutorial](https://scrollprize.org/tutorial_spiral)). `src/tl_rays.py` and `src/tl_fit_inputs.py` write its formats.
- The tests of `src/eval/fits.py`, with all pairs of marks, were published first by [windsync](https://github.com/mevlanayalcin/vesuvius-windsync) (MIT). Our code is our own; the values of its spiral fits in [docs/RESULTS.md](docs/RESULTS.md) come from the result files in its repository.
- Following a sheet by the fibres that run on across it was done before by [RectoLocalScrollSolvers](https://github.com/nestorvfx/RectoLocalScrollSolvers).
- The set-moving algorithm: K. Murota, [On steepest descent algorithms for discrete convex functions](https://doi.org/10.1137/S1052623402419005), SIAM J. Optim. 14(3), 2004;
  V. Kolmogorov, A. Shioura, [New algorithms for convex cost tension problem with application to computer vision](https://doi.org/10.1016/j.disopt.2009.04.006), Discrete Optimization 6(4), 2009.
- The minimum cut: Y. Boykov, V. Kolmogorov, [An experimental comparison of min-cut/max-flow algorithms for energy minimization in vision](https://doi.org/10.1109/TPAMI.2004.60), IEEE TPAMI 26(9), 2004.
- Joining blocks: J. Liu, J. Sun, [Parallel graph-cuts by adaptive bottom-up merging](https://doi.org/10.1109/CVPR.2010.5539898), CVPR 2010.
- The angle field of the surfaces: J. Fehrenbach, J.-M. Mirebeau, [Sparse non-negative stencils for anisotropic diffusion](https://doi.org/10.1007/s10851-013-0446-3), J. Math. Imaging Vis., 2014.
