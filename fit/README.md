# The team's spiral fit of PHerc. 332 with windings from TurnLinks

With these programs we put the corrected windings of PHerc. 332 into the spiral fitter of the Vesuvius Challenge team ([villa](https://github.com/ScrollPrize/villa), `spiral-fitting`). The question, the six sets of inputs ("arms") and how they are compared: [docs/FIT.md](../docs/FIT.md). The scores: [docs/RESULTS.md](../docs/RESULTS.md#in-the-teams-own-spiral-fit). This page says how to do it again, first for arm T, which has the numbers of TurnLinks, then for [the others](#the-other-arms). It is made for this scroll and this recipe. For another scroll begin with [`turnlinks.py fit-inputs`](../docs/INTERFACE.md#inputs-for-the-spiral-fit). To test a fit of your own against ours you need only [the verdict](#5-the-verdict).

**You need** Ubuntu 24.04 with an NVIDIA card, its driver, and `sudo`. We had two RTX 5090 (32 GB each), 32 cores and 192 GB of memory. One arm with both seeds takes 125 GB of disk, and about 7 hours on one card or 4 on two, an hour of it for the preparation. Every fit that runs needs up to 60 GB of memory. A slow or busy processor makes the card wait: on 24 cores of an older one (Threadripper PRO 3995WX) that had other work as well, a seed took 6.7 hours instead of 3. (The team fits on a card of 12 GB with 61 GB of memory, in 5.5 hours per seed. With the added rays and patches we have not tried that.)

## 1. The machine

All commands are for the folder of TurnLinks (`git clone https://github.com/marttibot/turnlinks && cd turnlinks`).

```
export FIT=$HOME/fit       # a new folder: an absolute path without spaces. Keep it set for the other programs
bash fit/setup.sh          # 12 to 30 minutes, 40 GB
```

This fetches the fitter (villa 0bddf2757) with its Python, and from the team's data set the settings of its fit FR20, the store with all inputs (21 GB), the frozen scorer and the public normals. It leaves alone any folder that it has not made. If a step hangs, stop it with Ctrl + C and start it again: it continues from there. (For us, the download of PyTorch once crawled for a quarter of an hour. After a restart it took 24 seconds.)

The team starts its fits with a script of its own, `run_main.sh`. It is not in this repository, because it is theirs. It is fetched to your machine and changed there by [make_runner.py](make_runner.py), so that it can run other inputs by the same recipe. Every change is listed in that file.

A test before you go on: score the team's published fit again. This takes 1 to 3 minutes on the processor and must say `leaves compared: 4139` and `differences: 0`.

```
bash $FIT/run_arm.sh score --data $FIT/data --src $FIT/src --villa $FIT/villa --out $FIT/check
```

## 2. The inputs

```
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
S=https://github.com/NikhilGogu/scrollturns/releases/download/v0.1.0
W=https://github.com/marttibot/turnlinks-data/raw/b86b176f48eb7d3b860b9a7f72ee937116455874
for f in $S/pherc332_inputs.zip $S/pherc332_surfaces.zip $W/PHerc0332_benchmark_windings.zip; do curl -LO $f; unzip -q ${f##*/}; done
python3 fit/arms.py pherc332_inputs pherc332_surfaces/surfaces PHerc0332_benchmark/windings made
```

The first two files come from [scrollturns](https://github.com/NikhilGogu/scrollturns): the rays, patches and points that its author gave to the fitter, and its surfaces. The third one holds these surfaces after TurnLinks has corrected them with the team's 244 training fibres, as they were when we made arm T. (`src/eval/remake_0332.py` makes such windings from the solved scroll, [how](../docs/RESULTS.md#the-teams-benchmark-for-every-unrolling).)

`arms.py` counts the rays, patches and points of scrollturns again with the corrected windings. It takes 4 minutes with 32 cores, 9 with 8, and up to 13 GB of memory. `made/report.json` says what has changed. For arm T it is 315 of 9,759 numbers, and 2,488 patches are cut in two.

## 3. A store for the arm

```
PY=$FIT/villa/spiral-fitting/.venv/bin/python; mkdir -p $FIT/stores
cp $FIT/data/wc21/m1121seam22_wc21.vcobj $FIT/stores/T.vcobj
$PY fit/ingest.py $FIT/stores/T.vcobj --surfaces made/after/patches --numbers made/after/numbers.json winding-numbers
python3 fit/settings.py T fit/settings/T.json $FIT/data/fr20/inputs $FIT/arms/T
$PY fit/link.py $FIT/stores/T.vcobj $FIT/arms/T/overrides_Va_T_s1_10k.json
```

`ingest.py` puts the new patches and numbers in (3 minutes). The last word is the tag by which the settings find the numbers. If you bring numbers of your own: every collection needs `"winding_is_absolute": true` next to its points. In its `metadata`, where VC3D has it, the store does not see it, and the fit would treat the numbers as relative. `ingest.py` checks that.

`link.py` finds on which patch every point lies, and which fibres lie on the new patches (25 minutes). The fit drops a number without a patch. It can make these links itself, but then it makes all of them again, including those of the 181,462 fibres that were already there, and that takes hours. So our settings tell it not to.

## 4. The fit

```
for s in 1 2; do bash fit/go.sh T $s 0 $FIT/stores/T.vcobj made/after/winding_inference; done
```

This is for one card, number 0: the second seed waits in its tmux window until the first has ended, and then starts on its own. With two cards put `$((s - 1))` in place of the `0`, and both run side by side. Each gets a fresh copy of the store (23 GB). A fit takes about 3 hours on an RTX 5090: 2 for the 25,000 steps, and three times 15 to 20 minutes to read the store. The third time it reads the patches that the team holds back as well, for the score, and needs about 25 GB on the card.

`go.sh` ends at once, but that does not tell you whether the fit is all right. `$FIT/logs/T_s1.log` does. It gets a line when one of the three stages begins or ends; how far a stage has got is in its own log, in `$FIT/runs/T_s1/logs/`. At the end comes a line like this one of the team's FR20, `TSCORE Vb_FR20_s1_25k f025 0.5999 f05 0.8803 held_patches 0.7494 (597 eval patches, missing 0) held_off 0.1801 train_off 0.0718`, and then `run_main T done`. If it ends in any other way, the fit has failed, and its last lines say why or name the log that does. Then move `$FIT/runs/T_s1` out of the way and start this seed again.

`f025` and `f05`: points of the 51 lines within a quarter and within half a winding. `held_patches`: area of the held-back patches that lies on one winding. `held_off`: points on a wrong winding, the mean of the 22 held-back fibres (lower is better). Every line, patch and fibre is in `scores_trim.json`, in the folder `$FIT/runs/T_s1/D/out/*_Hx_Vb_T_s1_25k`. The jumps along the held-back fibres are not. `$PY fit/jumps.py $FIT/runs/T_s1` counts them.

## 5. The verdict

`fit/scores/` holds what the team's scorer says about our fits: `T_s1.json` is the `scores_trim.json` of arm T, seed 1. NTW is the team's current recipe. The team gives its scores in a table, but has published no score files for it. Ours come from a repetition that ends up as the table says (59.8 and 60.0 % of the lines within a quarter winding; the team has 59.9 and 59.8). So anybody can now test a fit against the current recipe:

```
python3 fit/promote.py T --against NTW                                                 # arm T, both seeds, as we have scored it
python3 fit/promote.py $FIT/runs/T_s?/D/out/*_Hx_Vb_*/scores_trim.json --against NTW   # the two fits of part 4
python3 fit/promote.py my_s1.json my_s2.json --against NTW                             # any others
python3 fit/promote.py my_s1.json --against fit/scores/NTW_s1.json                     # one seed alone
```

This runs the team's own `eval/promote.py`, the program with which it decides whether a new fit may replace an old one. It is fetched from the team's data set, with the 190 MB that it reads; [promote.py](promote.py) says what is changed in it (folders). It needs `pip install -r requirements.txt` and no graphics card, and takes a minute the first time. First comes the first measure of [docs/FIT.md](../docs/FIT.md), with its range if any one fibre is left out. The last line is the verdict: `PROMOTE` for T against NTW, `INCONCLUSIVE` for D, `NOT PROMOTED` for N.

## The other arms

Put the name of the arm in place of T everywhere, even where it uses the settings of T: `settings.py N fit/settings/T.json ...`, `go.sh N ...`. NTW needs `settings.py` too, but no store of its own: `go.sh NTW 1 0 $FIT/data/wc21/m1121seam22_wc21.vcobj`.

| Arm | `--surfaces` | `--numbers` | Settings | Rays, for `go.sh` |
|---|---|---|---|---|
| NTW | no `ingest.py`, no `link.py` | | `NTW.json` | leave them out |
| D | `pherc332_inputs/verified_patches` | leave it out | `D.json` | `pherc332_inputs/winding_inference` |
| N | as D | `made/before/numbers.json` | `T.json` | as D |
| S | `made/after/patches` | `made/after/numbers_sure.json`, from `python3 fit/sure.py PHerc0332_benchmark/windings made` | `T.json` | `made/after/winding_inference` |
| U, approximately | `later/made/after/patches` | `later/made/after/numbers.json` | `T.json` | `later/made/after/winding_inference` |

The numbers of N are scrollturns' own (its `abs_winding.json`) at the 9,759 points of T, less 10 at every one: a constant from the training fibres, which brings them into the team's count. The windings of U are not published. Later ones of the same day (commit `ccce047b`) come close: 9,801 of U's 9,833 points are there again, 11 of them with a different number; 32 are missing, 36 are new.

```
mkdir later && (cd later && curl -LO https://github.com/marttibot/turnlinks-data/raw/ccce047b801c480e0051b09db70ca7d29ed46550/PHerc0332_benchmark_windings.zip && unzip -q *.zip)
python3 fit/arms.py pherc332_inputs pherc332_surfaces/surfaces later/PHerc0332_benchmark/windings later/made
```

## What we have tried, and what not

- The programs of our runs of 29 December 2026 were less tidy than these. With these we have set up the fitter from scratch, scored FR20 again without a difference, and made the inputs and the store of arm T once more: all 59,812 files, all 203,075 patches and point collections in the store and all 173,030 links are the same. In the evening we ran the whole of it once more by this page, from a fresh clone and on another machine, for arm T, seed 1. The verdict is the same, `PROMOTE`, and so are the lines (69.84 and 92.72 %; first run 69.83 and 92.72). The held patches have 76.6 instead of 77.0 %, the held fibres 13.9 instead of 13.3 %. That is not another fit: at the points of these fibres the two lie 0.005 windings apart (median; two seeds: 0.025). But 17 of the 3,522 points lie almost exactly half a winding off, and they have changed sides. The seed fixes the random draws, not the last digits.
- `setup.sh` makes one folder outside `$FIT`, `/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21`, for the normals (1 GB). That is where they were on the team's workstation. The store knows them by this name, and under a different one the base fit (NTW) would treat all links as outdated and make them again, for hours.
- Both of our machines were rented containers in which we were root. `sudo` as an ordinary user has not been tried. Nor has another scroll, a card other than the RTX 5090 and the RTX PRO 6000 Max-Q, another system, or one fit on several cards.

**Whose is what.** The fitter, `run_main.sh`, the store, the settings and the scorer are the team's. The surfaces, rays, patches and points that TurnLinks corrects are those of scrollturns by NikhilGogu (CC BY-NC 4.0, like the scan). Please credit both. The programs in this folder are under the MIT licence.
