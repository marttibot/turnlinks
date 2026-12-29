# Five minutes with a solved scroll

PHerc0332 comes solved, so there is nothing to compute. There are two ways to it, and everything below is the same in both:

- **In the browser**, nothing to install: <https://marttibot.github.io/turnlinks-data/pherc0332/>. The page loads 45 MB, then the solver runs in it. (A computer, not a phone: it takes about 1 GB of memory.)
- **On your own computer**: install TurnLinks and unpack the scroll as in the [quick start](../README.md#try-it), then `python3 turnlinks.py live PHerc0332`, and open <http://127.0.0.1:8770/#3516,1103,758>. Here you can also zoom in to the full resolution of the scan, work together with VC3D, and make all closed windings at the end.

## 1. A place where something is wrong

The page begins at one.

![A sheet with holes](figures/walk_1.jpg)

- **Above** you see one plane of the scan, and on it every piece of sheet that was detected, in the colour of its winding. The numbers count the windings from the core.
- **White dots** say: here two pieces look like one sheet and have two numbers. In the ring there are many. **Red dots** say the opposite: here two sheets lie on each other and have one number.
- **Below** lies the sheet with the white edge, laid flat, 12 cm of it. It is put together from the pieces that have this number. It has holes, so some of its pieces must have another number. The wheel zooms into it, and a click goes to that place in the plane above.
- **At the bottom** stands how much of this sheet is there: 83 % here, 89 % as sheetwalk has numbered it, 84 % as scrollturns has it.

**N** goes to the next such place, the worst first. To see any other sheet, put the mouse on it and press **U**, or press "lay a sheet flat" and then click on it. The slider "Plane" goes up and down the scroll. If there is no papyrus at the same place of another plane, the page says so, and "Show this plane" shows all of it. The address of the page names the place that is laid flat (`#plane,x,y`), so you can send it to somebody. **Space** hides the colours as long as you hold it. The button "All keys" lists the others.

What is one sheet, and what are two? This decides about every mark, and the scan says it, not the colours:

![One sheet and two sheets that touch](figures/walk_sheet.jpg)<br>
*Two sheets at 2.4 µm. Each is a grey band, here 0.06 mm thick, with dark air on both sides. Within a band there are often two layers, because the fibres of one run along the sheet and those of the other across it: that is still one sheet. Where two bands lie on each other, follow both to a place where air comes between them.*

## 2. Look at it as others have it, and take it over

Press **2**. The strip now shows the same sheet as sheetwalk has it, and the big hole is closed. The plane above has the colours and numbers of sheetwalk as well. The frame in the middle, 20 x 10 mm, is what would be taken over, and it has a yellow edge above; drag the strip to choose another part. The page tries this at once, and says over the strip what **T** would do: how many pieces of sheet would move, how much of our sheet would be there, and how many dots would come or go. Press **T**.

![The same sheet as sheetwalk has it](figures/walk_2.jpg)<br>
*Key 2: the sheet as sheetwalk has it, and the frame.*

![The sheet after the frame was taken over](figures/walk_3.jpg)<br>
*Key T: the frame has been taken over, and all numbers have followed. Yellow points: the mark.*

One or two seconds later 15,804 pieces of sheet have another number, about 17 cm². The page says so, whether your mark is kept, and how many dots have come or gone; new dots have a ring. What has changed lights up for a moment above, and in the strip what has come to this sheet. Hold **B** to see the plane and the strip as they were before. Our own sheet has closed as well, and not only in the frame. Is it right? The fibres run on. The team has numbered 24,452 points in this scroll. At 150 of them the number has changed; 15 more are right than before, and 19 more are right or one off. **Z** takes back what you did last, and **Shift + Z** does it again.

Not every such take is right, and a whole sheet alone proves little. If more than 100 white dots come, the sheet has been closed here and torn elsewhere, and the take is wrong more often than right; otherwise it was right in four of five cases ([how often](RESULTS.md#taking-a-sheet-over-from-another-unrolling)).

Here is a wrong one. Write `#1716,496,984` at the end of the address, and press **2**, then **T**:

![A take that is wrong](figures/walk_wrong.jpg)<br>
*This sheet is more whole now, 91 instead of 85 %. But the search took ten seconds, because so much else had to move, and 1,000 white dots have come. At this place 140 of 321 points of the team had the right number before, and 59 have it now. **N** goes to the places where the mark has torn other sheets, the worst first.*

## 3. Or say it yourself

- **Q**, then click on several places of one sheet, and **Enter**: these lie on one sheet.
- **E**, then click on one sheet after the other from the core outward, and **Enter**: this is how many there are. Yellow is your count, red the number that the sheet has now.

Two clicks are enough for a mark. It weighs as much as a hundred links between pieces, and still it is no order: if other marks or the scan all around say something else, the page tells you that it is not kept, and at which step. If you work in VC3D, set the points there and start the program with `--watch my_points.json --um 2.4`: whenever VC3D saves the file, the new marks are taken in. With `--watch project.vcobj`, the object store of VC3D (or `--watch ssh://YOU@HOST:PORT`, if you share one on a server), every fibre that you trace there is a mark, too, because it stays on one sheet, and so is every link that you set between two fibres. To look at a place in both windows, press **C** with the mouse on it and paste it into the field *Focus* of VC3D. And what you copy there, the page finds with **Ctrl + V**.

## 4. When a whole winding is lost

A mark puts a sheet right, and what hangs on it. But a program can also lose a whole winding: then every sheet outside of that place looks fine and is wrong by one. Press **P**. The page has compared the counts of the three unrollings, and shows the rings in which another one has a winding more or fewer all the way round the core, eight in PHerc0332. Those that count more come first, because a program loses a winding more easily than it finds one twice. The first one is this:

![The question, and what the answer moves](figures/walk_6.jpg)<br>
*Left: scrollturns counts 5 windings from the inner to the outer yellow point, TurnLinks 4. Right: after **O**. White is what has moved: everything outside.*

Where the line between the two points is red, scrollturns has a winding more. So look there: is there one sheet, or are there two? **1** shows the plane with our numbers, **3** with those of scrollturns, and **Space** the scan alone, here in its full resolution. **R** shows the same question at three other sides of the core. If the other count is right everywhere, press **O**. It holds all the way round then, over all the height where the two count differently, and everything outside moves along: 350,000 pieces of sheet. This is a longer search, about five seconds in the page. Before it the page lays that one of the two sheets flat whose number will change, here the outer one. It was winding 48 and is 49 then, and **B** shows it as it was. In this case the team's numbered points agree with scrollturns: 96.4 % of them are right or one off now, and 91.9 % were before. In the other seven cases they do not: **X** says no, and **P** goes on if you cannot tell. The sheets outside stay the same, they only have other numbers, so the strip does not tell whether an answer was right: the count at several sides does. **Z** takes it back in a tenth of a second. ([All eight](RESULTS.md#a-count-that-holds-all-the-way-round).)

O also works for a count of your own, instead of Enter.

## 5. Take the sheet with you

Press **S**. After a second or two the sheet is a surface for VC3D, a tifxyz folder 12 cm wide and 24 mm high: in the browser as a zip file in your downloads, on your own computer in `PHerc0332/live/surfaces/`. The page says which winding it is, by its own number and by the one in the files. This reads the scan along it, which takes a minute or two:

```
python3 src/unroll_volume.py PHerc0332/live/surfaces PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/2 fibres --um 9.6 --px 0.03 --depth=-5:35 --mean
```

![The papyrus along this surface](figures/walk_4.jpg)<br>
*The picture that comes out, with more contrast. PHerc0332 has suffered much, and its sheets are torn at many places. The edge at the bottom is the end of the scroll.*

## 6. Hand it on

**In the browser** your marks stay in the page until you come back. "Save marks" makes a file of them, and "Load marks" takes in the files of others. The box near the top is for a fibre that you have exported from VC3D: choose the file there, or drop it anywhere onto the page. The page goes to the place, and shows the sheet before and after. "Take in an example fibre" shows this without VC3D: an AI traced this one in VC3D, at a place of PHerc0332 where the numbers slip. 1,902 pieces of sheet get another number, and **Z** takes it back.

In Chrome and Edge the page follows a file that was dropped. So it can stay open beside VC3D: whenever you export into the same file again, what is new comes in by itself. It can also follow a file at an address: write `?marks=ADDRESS` at the end of the address of the page. For a file on your own computer `python3 src/serve_marks.py FILE` prints the address to open. Edge and Chrome then ask whether the page may "Access other apps and services on this device": allow it. Only this computer can read the file.

"Send marks" opens a form on GitHub with the marks in it; nothing is sent before you press the button there. **On your own computer** they are in `PHerc0332/live/marks.json`. It is the same kind of file, a few kilobytes, point collections of VC3D. So somebody can set marks in the browser and send them to you:

```
python3 turnlinks.py live PHerc0332 --marks their_marks.json
```

And this gathers all marks that people have sent through the form, shows what each of them would change, and takes them in:

```
python3 turnlinks.py collect marttibot/turnlinks-data sent.json --scroll PHerc0332
python3 turnlinks.py live PHerc0332 --try sent.json
python3 turnlinks.py live PHerc0332 --marks sent.json
```

You can all work at the same time and put your marks together. **Finish** writes the numbers and makes all closed windings again (PHerc0332: 17 minutes on two cores). Ctrl-C ends without this, and the marks stay.

## 7. With the writing on it: a part of Scroll 1

A second page holds [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/), 1.8 million pieces of sheet, with the team's ink prediction and six other unrollings: sheetwalk, VOLUTA, turncount, scrollturns, the team's fit of September 2026 and its segments of July. (66 MB, and 2 GB of memory.) It begins at a sheet of which 54 % are there. The team's segments of July have 82 % of it: press **7**, then **T**.

![The sheet before and after](figures/walk_7.jpg)<br>
*10 cm of the sheet. After four seconds 192,599 pieces of sheet have another number, about 212 cm², and there are 1,169 white dots fewer. Ours has 72 % of the sheet now, and two lines of writing run on. 1,118 patches that people have verified for the team lie where numbers changed: 90.8 % of their area was on one winding before, 92.8 % after.*

![The sheet of Scroll 1 after a part of it was taken over](figures/walk_5.jpg)<br>
*The whole window after that.*

**P** goes on to more places like this, which the program has found by itself. It does not know whether they are right. We asked the verified patches: after eleven of the eighteen takes that it suggests here they agree better, after five worse, and after two as before. (On another part of the scroll, where the sheets are crushed, it was seven of eleven.) So look at the fibres, at the letters and at what the page says about **T** before you press it. **X** says no to a suggestion. What an earlier mark has settled, or what would tear a sheet by now, is passed over. After them come questions about the count, as in section 4.

[More about all this](USAGE.md#setting-it-right-with-marks). The whole of Scroll 1 works in the same way on your own computer, only bigger: it comes [solved](DATA.md#solved-scrolls), too, takes 4.5 GB of memory, and is ready after about three minutes. (To keep it small it comes without the points of its sheets. So a sheet that you save lies about 16 µm beside the place where it would lie with them.)
