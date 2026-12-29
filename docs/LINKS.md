# Links to look at again

In VC3D the team's annotators link two traced fibres where they meet, and say whether both lie on one winding or on two neighbouring ones. The spiral fit uses these links, and so do we. In the stores of five scrolls (copies of 27 December 2026, Scroll 1 of 18 December) there are 2,736 of them. Of these, 31 fail a simple test and may be worth a second look.

**The test** needs no winding number. A fibre along the scroll lies on the back of its sheet, one round the scroll on the front. So where a link says "one winding", the fibre along the scroll has to run outside the other one; at a link between neighbours it has to run inside, on the back of the sheet before. Nearly everywhere it does, mostly by 30 to 180 µm. At 18 links it runs on the other side, by 30 µm or more. And at 13 links the two fibres do not come close to each other at all: perhaps one of them was changed after the link had been made. (At 105 links no sheet was detected that could tell which way is out, and 231 join two fibres that run the same way. For these we checked only the distance.)

![The scan at four of these links](figures/odd_links.jpg)
*Four of them. Left: the scan across the scroll. Right: along it. Outward is to the right in both. Yellow: the fibre along the scroll. Blue: the one that goes round. All four links say "one winding", but the yellow fibre runs inside the blue one. In PHerc. 139 you can see why: the blue fibre passes here twice. The yellow one lies on the back of its first pass, and the link has been made at the second, on the other side of the gap. White line: 0.5 mm. Each of the 18 links of this kind has such a picture in its table below.*

Not all of them have to be wrong. Where a sheet is folded back, inside and outside swap places. We have only looked at the scan, and changed nothing in anybody's files.

The places are x, y, z in voxels of the scan. As points for VC3D: [places/links_*.json](https://github.com/marttibot/turnlinks-data/tree/main/places), with `vc_object_ingest --db project.vcobj --author YOU --point-collections links_PHerc0139.json`.

## PHerc. 139

14 of 938 links. Scan 20260102150214.

| two fibres | place | what is odd |
|---|---|---|
| `kb_20260826T170537848_000002`<br>`kb_20260826T224509522_000006` | 12847, 15089, 32731 | the two fibres come no closer than 3.2 mm to each other there |
| `kb_20260902T165541139_000075`<br>`kb_20260902T180716176_000076` | 15342, 13492, 31142 | the two fibres come no closer than 2.2 mm to each other there |
| `dj_20260929T161104773_000033`<br>`kb_20260922T045108411_000175` | 12278, 5976, 39761 | the two fibres come no closer than 0.8 mm to each other there |
| `lt_20261007T080226698_000330`<br>`lt_20261007T081438166_000331` | 17220, 10901, 65772 | the two fibres come no closer than 0.5 mm to each other there |
| `lt_20260924T060158780_000175`<br>`lt_20261008T080426555_000351` | 20738, 9401, 11649 | the two fibres come no closer than 0.4 mm to each other there |
| `lt_20261005T054517903_000282`<br>`lt_20261005T060459515_000283` | 16671, 20107, 51010 | the two fibres come no closer than 0.3 mm to each other there |
| `lt_20260930T091204867_000233`<br>`lt_20260930T091359519_000234` | 17512, 17479, 5921 | the two fibres come no closer than 0.3 mm to each other there |
| `kb_20260901T210241008_000056`<br>`lt_20260827T095333448_000009` | 15193, 11352, 34490 | it says one winding, but the fibre along the scroll runs 248 µm inside of the other one<br><img src="figures/links/PHerc0139_8.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20260829T031451220_000052`<br>`lt_20260829T051512328_000023` | 14221, 12389, 65644 | it says one winding, but the fibre along the scroll runs 94 µm inside of the other one<br><img src="figures/links/PHerc0139_9.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261119T045422074_000415`<br>`kb_20261119T052501147_000417` | 6149, 12480, 54003 | it says one winding, but the fibre along the scroll runs 79 µm inside of the other one<br><img src="figures/links/PHerc0139_10.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `dj_20260929T182713976_000037`<br>`kb_20260929T230359055_000240` | 7129, 17990, 35405 | it says one winding, but the fibre along the scroll runs 51 µm inside of the other one<br><img src="figures/links/PHerc0139_11.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `dj_20260929T134200594_000029`<br>`kb_20260929T230359055_000240` | 7521, 18706, 31300 | it says one winding, but the fibre along the scroll runs 49 µm inside of the other one<br><img src="figures/links/PHerc0139_12.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `dj_20260915T165116001_000017`<br>`lt_20260829T051512328_000023` | 14187, 12752, 66458 | it says one winding, but the fibre along the scroll runs 36 µm inside of the other one<br><img src="figures/links/PHerc0139_13.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `lt_20260901T081258097_000040`<br>`lt_20260901T092630762_000041` | 16874, 14194, 63384 | it says one winding, but the fibre along the scroll runs 34 µm inside of the other one<br><img src="figures/links/PHerc0139_14.jpg" width="420" alt="The scan at this link, across and along the scroll"> |

## PHerc. 332

2 of 245 links. Scan 20251211183505.

| two fibres | place | what is odd |
|---|---|---|
| `dj_20261026T145103619_000059`<br>`lt_20261014T070715152_000035` | 13547, 7487, 23062 | it says one winding, but the fibre along the scroll runs 85 µm inside of the other one<br><img src="figures/links/PHerc0332_1.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `dj_20261108T215358186_000095`<br>`dj_20261109T015201856_000097` | 8011, 7348, 30824 | it says one winding, but the fibre along the scroll runs 57 µm inside of the other one<br><img src="figures/links/PHerc0332_2.jpg" width="420" alt="The scan at this link, across and along the scroll"> |

## PHerc. 1451

5 of 763 links. Scan 20260319101107.

| two fibres | place | what is odd |
|---|---|---|
| `kb_20261102T191920261_000513`<br>`lt_20261021T090727606_000016` | 9898, 11135, 25643 | the two fibres come no closer than 8.4 mm to each other there |
| `kb_20261022T152735659_000260`<br>`kb_20261022T160536163_000265` | 6962, 13019, 37686 | the two fibres come no closer than 2.9 mm to each other there |
| `dj_20260921T154612177_000041`<br>`kb_20261022T155227576_000264` | 9724, 5006, 35171 | it says one winding, but the fibre along the scroll runs 77 µm inside of the other one<br><img src="figures/links/PHerc1451_3.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261022T042741125_000259`<br>`kb_20261022T154937239_000263` | 9094, 5020, 35254 | it says one winding, but the fibre along the scroll runs 66 µm inside of the other one<br><img src="figures/links/PHerc1451_4.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261013T041237188_000060`<br>`kb_20261013T160330487_000061` | 10288, 13126, 58239 | it says one winding, but the fibre along the scroll runs 34 µm inside of the other one<br><img src="figures/links/PHerc1451_5.jpg" width="420" alt="The scan at this link, across and along the scroll"> |

## PHerc. MANB

7 of 381 links. Scan 20260323091048.

| two fibres | place | what is odd |
|---|---|---|
| `lt_20261203T094302879_000101`<br>`lt_20261203T095402410_000102` | 5429, 11084, 10401 | the two fibres come no closer than 0.4 mm to each other there |
| `lt_20261130T083322177_000042`<br>`lt_20261130T083906641_000043` | 10377, 13185, 35747 | the two fibres come no closer than 0.4 mm to each other there |
| `lt_20261126T101732867_000001`<br>`lt_20261127T074300643_000015` | 13893, 13812, 62318 | it says two neighbouring windings, but the fibre along the scroll runs 161 µm outside of the other one<br><img src="figures/links/PHercMANB_3.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261130T231050057_000015`<br>`lt_20261208T103941111_000151` | 13941, 14945, 21498 | it says one winding, but the fibre along the scroll runs 131 µm inside of the other one<br><img src="figures/links/PHercMANB_4.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261130T230105377_000014`<br>`kb_20261130T231050057_000015` | 12436, 13595, 23347 | it says one winding, but the fibre along the scroll runs 94 µm inside of the other one<br><img src="figures/links/PHercMANB_5.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261209T010920393_000247`<br>`kb_20261209T011529115_000248` | 6415, 10912, 40321 | it says one winding, but the fibre along the scroll runs 83 µm inside of the other one<br><img src="figures/links/PHercMANB_6.jpg" width="420" alt="The scan at this link, across and along the scroll"> |
| `kb_20261203T030634905_000112`<br>`kb_20261203T032015194_000113` | 9031, 10630, 49985 | it says one winding, but the fibre along the scroll runs 50 µm inside of the other one<br><img src="figures/links/PHercMANB_7.jpg" width="420" alt="The scan at this link, across and along the scroll"> |

## Scroll 1

3 of 409 links. Scan 20260411134726.

| two fibres | place | what is odd |
|---|---|---|
| `sean_20261201T135640003_000004`<br>`sean_20261201T141214862_000006` | 16591, 23858, 61324 | the two fibres come no closer than 1.7 mm to each other there |
| `dj_20261215T112218972_000041`<br>`anon_20260822T014902473_000143` | 19860, 14077, 50077 | the two fibres come no closer than 0.6 mm to each other there |
| `anon_20260827T123010576_000266`<br>`anon_20260915T160503054_000651` | 21931, 13873, 47529 | it says one winding, but the fibre along the scroll runs 43 µm inside of the other one<br><img src="figures/links/PHercParis4_3.jpg" width="420" alt="The scan at this link, across and along the scroll"> |

## The same for your own store

```
python3 turnlinks.py live OUT --links STORE links.json
```

OUT is a run of this scroll ([a solved one](DATA.md#solved-scrolls) will do), STORE the object store of VC3D: a file (`project.vcobj`), or the address of one that a server keeps. A session that follows the store (`live OUT --watch STORE`) reports such a link on its own, seconds after it has been made. The program is [tl_links.py](../src/tl_links.py).
