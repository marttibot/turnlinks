# The team's spiral fit of PHerc. 332 with windings from TurnLinks

With these programs we put the corrected windings of PHerc. 332 into the spiral fitter of the Vesuvius Challenge team ([villa](https://github.com/ScrollPrize/villa), `spiral-fitting`). The question, the six sets of inputs ("arms") and how they are compared: [docs/FIT.md](../docs/FIT.md). The scores: [docs/RESULTS.md](../docs/RESULTS.md#in-the-teams-own-spiral-fit). This page says how to do it again. It is made for this scroll and this recipe. For another scroll begin with [`turnlinks.py fit-inputs`](../docs/INTERFACE.md#inputs-for-the-spiral-fit).

**You need** Ubuntu 24.04 with an NVIDIA card, its driver, and `sudo`. We had two RTX 5090 (32 GB each), 32 cores and 192 GB of memory. For two fits side by side 200 GB of disk are enough. (The team fits on a card of 12 GB with 61 GB of memory, in 5.5 hours per seed. With the added rays and patches we have not tried that.)

## 1. The machine

```
export FIT=~/fit           # everything goes into this folder; keep it set for the other programs
bash fit/setup.sh          # 12 to 20 minutes on a quick line, 40 GB
```

This fetches the fitter (villa 0bddf2757) with its Python, and from the team's data set the settings of its fit FR20, the store with all inputs (21 GB), the frozen scorer and the public normals.

The team starts its fits with a script of its own, `run_main.sh`. It is not in this repository, because it is theirs. It is fetched to your machine and changed there by [make_runner.py](make_runner.py), so that it can run other inputs by the same recipe. Every change stands in that file.

A test before you go on: score the team's published fit again. This takes 3 minutes on the processor and must say `leaves compared: 4139` and `differences: 0`.

```
bash $FIT/run_arm.sh score --data $FIT/data --src $FIT/src --villa $FIT/villa --out $FIT/check
```

## 2. The inputs

In the folder of TurnLinks:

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

`ingest.py` puts the new patches and numbers in (3 minutes). The last word is the tag by which the settings find the numbers. If you bring numbers of your own: every collection needs `"winding_is_absolute": true` beside its points. In its `metadata`, where VC3D has it, the store does not see it, and the fit would take the numbers for relative ones. `ingest.py` checks that.

`link.py` finds on which patch every point lies, and which fibres lie on the new patches (25 minutes). The fit drops a number without a patch. It can make these links itself, but then it makes all of them again, those of the 181,462 fibres that were there as well, and that takes hours. So our settings tell it not to.

For another arm put its name in place of T, and take what this table says:

| Arm | `--surfaces` | `--numbers` | Settings | Rays, for `go.sh` |
|---|---|---|---|---|
| NTW | no `ingest.py`, no `link.py` | | `NTW.json` | |
| D | `pherc332_inputs/verified_patches` | | `D.json` | `pherc332_inputs/winding_inference` |
| N | as D | `made/before/numbers.json` | `T.json` | as D |
| T | `made/after/patches` | `made/after/numbers.json` | `T.json` | `made/after/winding_inference` |
| S | as T | `made/after/numbers_sure.json`: first `python3 fit/sure.py PHerc0332_benchmark/windings made` | `T.json` | as T |
| U | as T, made from later windings (below) | | `T.json` | as T |

## 4. The fit

```
for s in 1 2; do cp $FIT/stores/T.vcobj $FIT/stores/T_s$s.vcobj; bash fit/go.sh T $s $((s - 1)) $FIT/stores/T_s$s.vcobj made/after/winding_inference; done
```

This starts seed 1 on the first card and seed 2 on the second, each in a tmux window and with a copy of the store (23 GB). The 25,000 steps take 6,300 s on an RTX 5090. Then the model is loaded once more with the patches that the team holds back, and scored. That takes 20 minutes and about 25 GB on the card, so no second fit has room beside it there. (With one card start the second seed when the first has its score.)

At the end `$FIT/logs/T_s1.log` has a line like this one of the team's FR20: `TSCORE Vb_FR20_s1_25k f025 0.5999 f05 0.8803 held_patches 0.7494 (597 eval patches, missing 0) held_off 0.1801 train_off 0.0718`. `f025` and `f05`: points of the 51 lines within a quarter and within half a winding. `held_patches`: area of the held-back patches that lies on one winding. `held_off`: points on a wrong winding, the mean of the 22 held-back fibres (lower is better). Every line, patch and fibre is in `scores_trim.json`, in the folder `$FIT/runs/T_s1/D/out/*_Hx_Vb_T_s1_25k`. If a fit stops, delete its folder in `$FIT/runs` and start it again.

## 5. The verdict

`fit/scores/` holds what the team's scorer says of our fits: `T_s1.json` is the `scores_trim.json` of arm T, seed 1, with every line, patch and fibre. NTW is the team's present recipe. The team gives its scores in a table, but has published no score files of it. Ours come from a repetition that ends as the table says (59.8 and 60.0 % of the lines within a quarter winding; the team has 59.9 and 59.8). So anybody can now test a fit against the present recipe:

```
python3 fit/promote.py T --against NTW                         # one of ours, both seeds
python3 fit/promote.py my_s1.json my_s2.json --against NTW     # one of yours
```

This asks the team's own `eval/promote.py`, the program by which it decides whether a new fit may take the place of an old one. It is fetched from the team's data set, with the 190 MB that it reads; [promote.py](promote.py) says what is changed in it (folders). For this you need none of the steps above but `pip install -r requirements.txt`, and no graphics card. It takes a minute the first time. The last line is the verdict: `PROMOTE` for T against NTW, `INCONCLUSIVE` for D, `NOT PROMOTED` for N.

## A folder of the team's workstation

`setup.sh` makes the folder `/media/djosey/nvme4/spiral_0332/store_m1121/cache_wc21` on your machine. This is the only thing outside of `$FIT` beside the packages, and it has to be there. The store says with which surface normals its links were made, by the name of the folder in which they lay on the team's workstation. The base fit (NTW) compares this name with that of its own normals. If they differ, it holds all links for old and makes them again, for hours. So the normals lie under the same name here (1 GB, and later 2 GB that `link.py` keeps beside them).

## What we have tried, and what not

- The programs of our runs of 29 December 2026 were less tidy than these. With these ones we have set up the fitter anew, scored FR20 again without a difference, and made the inputs and the store of arm T once more: all 59,812 files, all 203,075 patches and point collections in the store and all 173,030 links are the same. We have started a fit with them, but not run one to the end.
- Arm U was made from windings of noon that day, which are not published. The newest ones come close: put `main` in place of the long number in the address above. Then 11 of 9,801 numbers differ from those of U.
- Both of our machines were rented containers in which we were root. `sudo` as an ordinary user is not tried.
- Not tried: another scroll, other cards than the RTX 5090 and the RTX PRO 6000 Max-Q, other systems, one fit on several cards.

**Whose is what.** The fitter, `run_main.sh`, the store, the settings and the scorer are the team's. The surfaces, rays, patches and points that TurnLinks corrects are those of scrollturns by NikhilGogu (CC BY-NC 4.0, like the scan). Please name both. The programs in this folder are under the MIT licence.
