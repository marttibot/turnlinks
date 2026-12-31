# Five minutes with a solved scroll

PHerc0332 comes solved, so there is nothing to compute. There are two ways to open it, and everything below is the same in both:

- **In the browser**, nothing to install: <https://marttibot.github.io/turnlinks-data/pherc0332/>. The page loads 45 MB, then the solver runs in it. (Use a computer, not a phone: it takes about 1 GB of memory. Chrome, Edge, Firefox and Safari will do.)
- **On your own computer**: install TurnLinks and unpack the scroll as in the [quick start](../README.md#try-it), then run `python3 turnlinks.py live PHerc0332` and open <http://127.0.0.1:8770/#3516,1103,758>. Here you can also zoom in to the full resolution of the scan, work together with VC3D, and make all closed windings at the end.

## 1. A place where something is wrong

The page opens at one.

![A sheet with holes](figures/walk_1.jpg)

- **Above** you see one plane of the scan, and on it every piece of sheet that was detected, in the colour of its winding. The numbers count the windings from the core.
- **White dots** mean: here two pieces look like one sheet but have two numbers. There are many in the ring. **Red dots** mean the opposite: here two sheets lie on top of each other but have one number.
- **Below** is the sheet with the white edge, laid flat, 12 cm of it. It is put together from the pieces that have this number. It has holes, so some of its pieces must have a different number. The wheel zooms into it, and a click goes to that place in the plane above.
- **At the bottom** you see how much of this sheet is there: 83 % here, 89 % as sheetwalk has numbered it, 84 % as scrollturns has it.

**N** goes to the next such place, the worst first. To see any other sheet, put the mouse on it and press **U**, or press "lay a sheet flat" and then click on it. The slider "Plane" moves up and down the scroll. If there is no papyrus at the same place in another plane, the page says so, and "Show this plane" shows all of it. The address of the page names the place that is laid flat (`#plane,x,y`), so you can send it to somebody. **Space** hides the colours as long as you hold it. The button "All keys" lists the other keys.

What is one sheet, and what are two? Every mark depends on this, and it is the scan that tells you, not the colours:

![One sheet and two sheets that touch](figures/walk_sheet.jpg)<br>
*Two sheets at 2.4 µm. Each is a grey band, here 0.06 mm thick, with dark air on both sides. Within a band there are often two layers, because the fibres of one run along the sheet and those of the other across it: that is still one sheet. Where two bands touch, follow both to a place where there is air between them.*

## 2. Look at it as others have it, and take it over

Press **2**. The strip now shows the same sheet as sheetwalk has it, and the big hole is closed. The plane above now has the colours and numbers of sheetwalk as well. The frame in the middle, 20 x 10 mm, is the part that would be taken over, and it has a yellow edge in the plane above; drag the strip to choose another part. The page tries this at once, and says above the strip what **T** would do: how many pieces of sheet would move, how much of our sheet would be there, and how many dots would appear or disappear. Press **T**.

![The same sheet as sheetwalk has it](figures/walk_2.jpg)<br>
*Key 2: the sheet as sheetwalk has it, and the frame.*

![The sheet after the frame was taken over](figures/walk_3.jpg)<br>
*Key T: the frame has been taken over, and all numbers have followed. Yellow points: the mark.*

One or two seconds later, 15,804 pieces of sheet have a different number, about 17 cm². The page tells you this, whether your mark is kept, and how many dots have appeared or disappeared; new dots have a ring. What has changed lights up for a moment in the plane above, and in the strip what has been added to this sheet. Hold **B** to see the plane and the strip as they were before. Our own sheet has closed as well, and not only in the frame. Is that right? The fibres run on. The team has numbered 24,452 points in this scroll. At 150 of them the number has changed; 15 more are right than before, and 19 more are right or one off. **Z** takes back what you did last, and **Shift + Z** does it again.

Not every such take is right, and a sheet without holes alone proves little. If more than 100 white dots appear, the sheet has been closed here and torn elsewhere, and the take is wrong more often than right; otherwise it was right in four of five cases ([how often](RESULTS.md#taking-a-sheet-over-from-another-unrolling)).

Here is a wrong one. Add `#1716,496,984` to the end of the address, press **2**, then **T**:

![A take that is wrong](figures/walk_wrong.jpg)<br>
*This sheet is more complete now, 91 instead of 85 %. But the search took ten seconds, because so much else had to move, and 1,000 white dots have appeared. At this place 140 of 321 points of the team had the right number before, and 59 have it now. **N** goes to the places where the mark has torn other sheets, the worst first.*

## 3. Or say it yourself

- **Q**, then click on several places on one sheet, and **Enter**: these lie on one sheet.
- **E**, then click on one sheet after the other from the core outward, and **Enter**: this is how many there are. Yellow is your count, red the number that the sheet has now.

Two clicks are enough for a mark. It weighs as much as a hundred links between pieces, but it is not an order: if other marks or the scan all around it say something else, the page tells you that the mark is not kept, and at which step. If you work in VC3D, place the points there and start the program with `--watch my_points.json --um 2.4`: whenever VC3D saves the file, the new marks are taken in. With `--watch project.vcobj`, the object store of VC3D (or `--watch ssh://YOU@HOST:PORT`, if you share one on a server), every fibre that you trace there is also a mark, because it stays on one sheet, and so is every link that you make between two fibres. To look at a place in both windows, press **C** with the mouse on it and paste it into the field *Focus* in VC3D. The other way round, copy a place there, and **Ctrl + V** on the page takes you to it.

## 4. When a whole winding is lost

A mark corrects a sheet, and whatever is attached to it. But a program can also lose a whole winding: then every sheet outside that place looks fine but is off by one. Press **P**. The page has compared the counts of the three unrollings, and shows the rings in which another one has a winding more or fewer all the way round the core, eight in PHerc0332. Those that count more come first, because a program loses a winding more easily than it counts one twice. This is the first one:

![The question, and what the answer moves](figures/walk_6.jpg)<br>
*Left: scrollturns counts 5 windings from the inner to the outer yellow point, TurnLinks 4. Right: after **O**. White is what has moved: everything outside.*

Where the line between the two points is red, scrollturns has one winding more. So look there: is there one sheet, or are there two? **1** shows the plane with our numbers, **3** with those of scrollturns, and **Space** the scan alone, here in its full resolution. **R** shows the same question on three other sides of the core. If the other count is right everywhere, press **O**. It then holds all the way round, over the whole height where the two count differently, and everything outside moves along: 350,000 pieces of sheet. This is a longer search, about five seconds in the page. Before it starts, the page lays flat the one of the two sheets whose number will change, here the outer one. It was winding 48 and becomes 49, and **B** shows it as it was. In this case the team's numbered points agree with scrollturns: 96.4 % of them are right or one off now, and 91.9 % were before. In the other seven cases they do not: **X** says no, and **P** goes on if you cannot tell. The sheets outside stay the same and only get different numbers, so the strip does not tell you whether an answer was right: the count on several sides does. **Z** takes it back in a tenth of a second. ([All eight](RESULTS.md#a-count-that-holds-all-the-way-round).)

O also works for a count of your own, instead of Enter.

## 5. Take the sheet with you

Press **S**. After a second or two the sheet is a surface for VC3D, a tifxyz folder 12 cm wide and 24 mm high: in the browser as a zip file in your downloads, on your own computer in `PHerc0332/live/surfaces/`. The page says which winding it is, by its own number and by the one in the files. This command reads the scan along it, which takes a minute or two:

```
python3 src/unroll_volume.py PHerc0332/live/surfaces PHerc0332/volumes/20251211183505-2.399um-0.2m-78keV-masked.zarr/2 fibres --um 9.6 --px 0.03 --depth=-5:35 --mean
```

![The papyrus along this surface](figures/walk_4.jpg)<br>
*The picture that comes out, with more contrast. PHerc0332 is badly damaged, and its sheets are torn in many places. The edge at the bottom is the end of the scroll.*

## 6. Hand it on

**In the browser** your marks are kept for your next visit. "Save marks" writes them to a file, and "Load marks" takes in the files of other people. The box near the top is for a fibre that you have exported from VC3D: choose the file there, or drop it anywhere onto the page. The page goes to the place, and shows the sheet before and after. "Take in an example fibre" shows this without VC3D: an AI traced this one in VC3D, at a place in PHerc0332 where the numbers slip. 1,902 pieces of sheet get a different number, and **Z** takes it back.

In Chrome and Edge the page follows a file that you have dropped on it. So it can stay open next to VC3D: whenever you export to the same file again, whatever is new is taken in automatically. It can also follow a file at an address: add `?marks=ADDRESS` to the end of the address of the page. For a file on your own computer `python3 src/serve_marks.py FILE` prints the address to open. Edge and Chrome then ask whether the page may "Access other apps and services on this device": allow it. Only this computer can read the file.

"Send marks" opens a form on GitHub with the marks in it; nothing is sent until you press the button there. **On your own computer** they are in `PHerc0332/live/marks.json`. It is the same kind of file, a few kilobytes, point collections of VC3D. So somebody can set marks in the browser and send them to you:

```
python3 turnlinks.py live PHerc0332 --marks their_marks.json
```

And this gathers all marks that people have sent through the form, shows what each of them would change, and takes them in:

```
python3 turnlinks.py collect marttibot/turnlinks-data sent.json --scroll PHerc0332
python3 turnlinks.py live PHerc0332 --try sent.json
python3 turnlinks.py live PHerc0332 --marks sent.json
```

Several people can work at the same time and put their marks together. **Finish** writes the numbers and makes all closed windings again (PHerc0332: 17 minutes on two cores). Ctrl-C ends the session without this, and the marks are kept.

## 7. With the writing on it: a part of Scroll 1

A second page holds [18 mm of Scroll 1](https://marttibot.github.io/turnlinks-data/scroll1_slab/), 1.8 million pieces of sheet, with the team's ink prediction and six other unrollings: sheetwalk, VOLUTA, turncount, scrollturns, the team's fit of September 2026 and its segments of July. (66 MB, and 2 GB of memory.) It opens at a sheet of which 54 % is there. The team's July segments have 82 % of it: press **7**, then **T**.

![The sheet before and after](figures/walk_7.jpg)<br>
*10 cm of the sheet. After four seconds, 192,599 pieces of sheet have a different number, about 212 cm², and there are 1,169 fewer white dots. TurnLinks now has 72 % of the sheet, and two lines of writing run on. Where numbers changed there are 1,118 patches that people have verified for the team: 90.8 % of their area was on one winding before, 92.8 % after.*

![The sheet of Scroll 1 after a part of it was taken over](figures/walk_5.jpg)<br>
*The whole window after that.*

**P** goes on to more places like this, which the program has found on its own. It does not know whether they are right. We checked with the verified patches: after eleven of the eighteen takes that it suggests here they agree better, after five worse, and after two as before. (On another part of the scroll, where the sheets are crushed, it was seven of eleven.) So look at the fibres, at the letters and at what the page says about **T** before you press it. **X** says no to a suggestion. Suggestions that an earlier mark has settled, or that would tear a sheet by now, are skipped. After them come questions about the count, as in section 4.

[More about all this](USAGE.md#setting-it-right-with-marks). The whole of Scroll 1 works in the same way on your own computer, only bigger: it also comes [solved](DATA.md#solved-scrolls), takes 4.5 GB of memory, and is ready after about three minutes. (To keep it small, it comes without the points of its sheets. So a sheet that you save lies about 16 µm off the place where it would lie with them.)
