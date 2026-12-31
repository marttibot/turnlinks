#!/usr/bin/env python3
"""The corrected sheet in VC3D itself, seconds after a fibre has been saved there.  Part of TurnLinks, MIT licence.

usage: python3 turnlinks.py live RUN --vc3d                      TurnLinks and VC3D on one computer (Linux, Mac)
       python3 src/tl_vc3d.py --page                             a page in the browser does the solving (there is one for each of
                                                                 the volumes under PAGES): nothing to compile, also for Windows
       python3 src/tl_vc3d.py [--live http://127.0.0.1:8770]     VC3D on Windows and TurnLinks in WSL: this with the Python of
                                                                 Windows, beside `turnlinks.py live RUN --no-browser` in WSL
       python3 src/tl_vc3d.py --check                            does VC3D answer, and what has it open?
       python3 src/tl_vc3d.py --undo                             takes out of the open project what a killed session has left there

VC3D takes commands from other programs of the same user on the same computer if it was started with --agent-bridge (its "agent
bridge": volume-cartographer/apps/VC3D/agent_bridge/SPEC.md in the team's villa; nothing in VC3D has to be changed). This
program stands between it and a live session of TurnLinks (tl_live.py):

- A fibre or a link is saved in VC3D. The session takes it in, and all winding numbers of the scroll follow. Then the sheet through
  the place where most has changed is made as a surface, as the numbers are now (tl_segment.py), and VC3D shows it: laid flat
  with the papyrus on it, and as a line in every slice.
- The focus point is moved in VC3D (Ctrl + click on a sheet in a slice): the sheet through this place is shown.

The tab in which fibres are traced draws no surfaces. With --dots the sheet is drawn there as points, across the new fibre at the
points that were set last. --next 50 puts the 50 most doubtful places of the scroll into VC3D's list of points: there a fibre helps
most.

The stores of the annotators are only read. What we show goes into a store of its own, turnlinks.vcobj beside the project. While the
program runs, VC3D lists the surfaces of this store, and with --dots or --next its points, instead of the annotator's, and what he makes
meanwhile goes there, too; a sheet of ours that he changes is his from then on. At the end (Ctrl-C) his own lists are back, and what is
not ours moves to his store, but not while a fibre is open (see Desk). If VC3D is closed first, its project file is put right, and we
go on when it is open again. While a surface is being edited nothing is touched.

If the session does not watch VC3D's store itself (--watch), its fibres are read here (tl_store.py) and handed over. So the two need
not see the same files. Nothing else is needed but Python 3.9 or newer.
"""

import argparse
import array
import base64
import contextlib
import glob
import hashlib
import http.client
import http.server
import io
import json
import os
import pathlib
import re
import select
import shutil
import socket
import socketserver
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import webbrowser
import zipfile
import zlib

HOME = os.path.join(os.path.expanduser("~"), ".vc3d")
RECORDS, BEFORE = os.path.join(HOME, "agent_bridge"), os.path.join(HOME, "turnlinks.json")  # every VC3D with a bridge leaves a note in the
# first; the second keeps what a session has changed in a project, so that the next one can put it back if that one is killed
PROTOCOL = 2
WINDOWS = os.name == "nt"
TAG = "turnlinks-live"  # of our surfaces
DOTS, NEXT = ("TurnLinks: the sheet across the fibre", [0.0, 1.0, 0.45]), ("TurnLinks: trace here next", [1.0, 0.35, 0.2])  # our points: name, colour
FAR = 0.02  # mm: the focus has been moved, if only to the next sheet
ASIDE = 0.1  # mm, about the way from one sheet to the next: a surface that runs further from the place that was clicked is not on that sheet there
SITE, SLABS = "https://marttibot.github.io/", "https://raw.githubusercontent.com/marttibot/turnlinks-data/main/slabs/"
MORE = SLABS + "parts.json"  # further parts, so many that a whole scroll is covered: {volume: [[name, first plane, last plane, address], ...]}
KEPT = os.path.join(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "turnlinks")  # those that come as one zip file stay here
AWAY, SHUT = 45, 12  # seconds: the page in the browser has gone; it has not come back after its connection was closed
PATIENCE = 2, 5, 10, 20  # seconds, one after the other: GitHub says "too many requests" (429) if a network has asked it very often, and answers again soon
PAGES = {  # that can solve: the volume that has to be open in VC3D, where the page is, and the planes of the scan if a scroll has several parts. The
    # parts of whole scrolls come from the list on the web (MORE), and go before those here: these are for want of it, or for --page NAME
    "pherc0332": ("20251211183505", SITE + "turnlinks-data/pherc0332"),
    "pherc0332_best": ("20251211183505", SLABS + "pherc0332_best"),
    "scroll1_slab": ("20260411134726", SITE + "turnlinks-data/scroll1_slab"),
    "pherc0139_best": ("20260102150214", SLABS + "pherc0139_best"),
    "pherc0139_z28992": ("20260102150214", SLABS + "pherc0139_z28992"),
    "pherc0139_z21888": ("20260102150214", SLABS + "pherc0139_z21888"),
    "pherc0139_z14784": ("20260102150214", SLABS + "pherc0139_z14784"),
    "pherc1451_best": ("20260319101107", SLABS + "pherc1451_best"),
    "phercmanb_best": ("20260323091048", SLABS + "phercmanb_best"),
    "pherc0125": ("20250821151825", SLABS + "pherc0125"),
    "pherc0191": ("20250821151635", SLABS + "pherc0191"),
    "pherc0211": ("20250821151803", SLABS + "pherc0211"),
    "pherc0257": ("20250821151750", SLABS + "pherc0257"),
    "pherc0268": ("20251110183117", SLABS + "pherc0268"),
    "pherc0358": ("20250821151737", SLABS + "pherc0358"),
    "pherc0800": ("20250521135224", SLABS + "pherc0800"),
    "pherc0813": ("20250821151723", SLABS + "pherc0813"),
    "pherc0826": ("20250821151701", SLABS + "pherc0826"),
    "pherc1203": ("20250820131727", SLABS + "pherc1203"),
    "pherc1218": ("20250521120456", SLABS + "pherc1218"),
    "pherc1447": ("20250521151220", SITE + "turnlinks/pherc1447"),
    "pherc1545": ("20250821151648", SLABS + "pherc1545"),
}
OTHERS = {  # further volumes of these scrolls -> the one in which our pages count, and the matrix (3 rows of 4 numbers) that leads from that one to
    # the further one, for places x y z in voxels. From the registrations of the open data; for the reconstructions of 23 December 2026 from HARMOS
    # (https://github.com/AndreasHad04/vctomo-align, MIT licence; we have measured them again, and the two differ by 0.6 voxels at most); for the finer
    # scan of PHerc. 1203 from scroll-relink (https://github.com/milosontheGIT/scroll-relink, MIT licence); and where the open data has none, from the
    # two scans themselves (src/eval/find_matrix.py). Two scrolls have bent between their scans, and no single matrix fits: they have two, and
    # between them the plane of our scan from which on the second one leads
    "20261202110721": ("20250821151825", "0.999956025 0.000009997 0 0.123 -0.000005832 0.999911807 0.000001234 0.377 -0.000031915 0.00004464 1.002766466 -1.909"),  # PHerc. 125
    "20261223220532": ("20250821151825", "0.999793713 0.000011102 0.00002402 0.858 -0.000011102 0.999816187 0.000002075 1.263 -0.000024091 -0.000002081 1.002752047 -1.594"),  # PHerc. 125
    "20250728140407": ("20260102150214", "-0.256932576 -0.009821996 0.002777975 6680.131 0.009807284 -0.256944329 -0.001402262 6691.562 0.002829475 -0.001295203 0.25711642 622.367"),  # PHerc. 139
    "20250820105138": ("20260102150214", "-1.003140503 -0.0353652 0.009045971 26579.813 0.038591345 -1.001430306 -0.006993071 26628.846 0.008422159 -0.009200896 1.002958283 -9485.599"),  # PHerc. 139
    "20250822062710": ("20260102150214", "-1.002050793 -0.036497285 0.009431793 26436.804 0.036644444 -1.002032413 -0.00730529 26512.972 0.009394476 -0.006918729 1.001839343 -32296.867"),  # PHerc. 139; from the scans themselves: 19 um nearer than the published one
    "20251107132835": ("20260102150214", "-0.256932576 -0.009821996 0.002777975 6680.131 0.009807284 -0.256944329 -0.001402262 6691.562 0.002829475 -0.001295203 0.25711642 622.367"),  # PHerc. 139
    "20251107135911": ("20260102150214", "-0.256932576 -0.009821996 0.002777975 6680.131 0.009807284 -0.256944329 -0.001402262 6691.562 0.002829475 -0.001295203 0.25711642 622.367"),  # PHerc. 139
    "20260319133050": ("20260102150214", "-1.002050793 -0.036497285 0.009431793 26436.804 0.036644444 -1.002032413 -0.00730529 26512.972 0.009394476 -0.006918729 1.001839343 -32296.867"),  # PHerc. 139; from the scans themselves: 19 um nearer than the published one
    "20260319133554": ("20260102150214", "-1.003140503 -0.0353652 0.009045971 26579.813 0.038591345 -1.001430306 -0.006993071 26628.846 0.008422159 -0.009200896 1.002958283 -9485.599"),  # PHerc. 139
    "20260413113053": ("20260102150214", "2.127192961 0.002103345 0.000873356 -12239.462 -0.002633982 2.127135155 -0.003496042 -9812.424 -0.001127386 0.003801402 2.127368258 -24301.155"),  # PHerc. 139
    "20260930100252": ("20260102150214", "1 0 0 0 0 1 0 0 0 0 1 0"),  # PHerc. 139
    "20261223220525": ("20260102150214", "-0.25697138 -0.009824515 0.002787349 6681.442 0.00980865 -0.256955427 -0.001406398 6693.533 0.002846128 -0.001302376 0.257799902 621.786"),  # PHerc. 139
    "20261223220531": ("20250821151635", "1.000003502 -0.000007153 0.00001724 0.144 0.000007152 0.999932202 0.000006624 0.607 -0.000017286 -0.000006642 1.002694894 -0.319"),  # PHerc. 191
    "20261223201402": ("20250821151803", "1.000049321 0.000092477 0.000007486 -0.257 0.000080623 0.999959147 0.000008597 0.219 -0.000045988 -0.000018439 1.002857064 -1.751"),  # PHerc. 211
    "20261223202814": ("20250821151750", "0.999832202 0.000011769 0.000006733 0.556 -0.000011769 0.99983101 -0.000015308 0.979 -0.000006753 0.000015353 1.002781266 -1.786"),  # PHerc. 257
    "20261223214137": ("20251110183117", "0.99997114 0.000009238 0.000024267 0.087 -0.000009237 0.999948779 -0.000046124 0.979 -0.000024347 0.000046276 1.003260125 -44.022"),  # PHerc. 268
    "20231027191953": ("20251211183505", "-0.375517416 -0.636087636 -0.000457208 12417.051 -0.635626594 0.375905798 0.028108571 6673.736 -0.022923408 0.014759741 -0.738413075 24945.092"),  # PHerc. 332
    "20231117143551": ("20251211183505", "-0.156195995 -0.263887077 -0.000038942 5085.418 -0.263633322 0.155952778 0.011618343 2514.186 -0.00986729 0.005922691 -0.305139912 10375.546"),  # PHerc. 332
    "20231201141544": ("20251211183505", "-0.375387873 -0.636104713 -0.000558836 12419.265 -0.635873354 0.375925836 0.028217526 6673.771 -0.023125443 0.014728472 -0.738361225 24938.043"),  # PHerc. 332
    "20261223203033": ("20250821151737", "0.999900411 0.000016597 0.000020488 0.213 -0.000016597 0.999939696 -0.000028801 0.6 -0.000020546 0.000028881 1.002705336 -36.819"),  # PHerc. 358
    "20261230164357": ("20250521135224", "0.999941001 0.00001609 -0.000002409 -0.296 -0.000019032 0.999920154 -0.000028194 0.598 -0.000021268 0.000056832 1.003312056 -78.211"),  # PHerc. 800; from the scans themselves
    "20261223203449": ("20250821151723", "0.999983145 0.000010493 -0.000003656 1.098 -0.000010493 0.999970313 0.000002666 1.097 0.000003666 -0.000002673 1.00269661 -2.409"),  # PHerc. 813
    "20250804134230": ("20260309142202", "-0.25646627 -0.017132398 0.003102689 6198.669 0.017156653 -0.256463025 -0.002822518 6172.868 0.003332328 -0.002661766 0.257041552 202.987"),  # PHerc. 814
    "20260521123630": ("20260309142202", "2.12773263 0.009022654 -0.000757157 -15448.276 -0.007915229 2.126881838 0.003226283 -14440.677 0.000961988 -0.003807929 2.127345706 -8284.496"),  # PHerc. 814
    "20261223201937": ("20260309142202", "-0.256575686 -0.017154276 0.003104626 6201.764 0.017156346 -0.256579171 -0.002831048 6176.482 0.003337467 -0.002677843 0.257711257 153.009"),  # PHerc. 814
    "20260319130212": ("20250820131727", "3.896688376 -0.001471013 -0.001443138 95.801 0.001650114 3.896684688 0.005365572 -136.708 0.000978594 -0.004550011 3.896203611 -30916.523"),  # PHerc. 1203
    "20261223201356": ("20250820131727", "1.000083073 0.000007809 -0.000001799 0.287 -0.000007809 1.000014907 -0.000014252 0.771 0.000001803 0.00001429 1.002647733 -2.16"),  # PHerc. 1203
    "20261223210333": ("20250521120456", "0.999893965 0.000019458 0.000003018 0.323 -0.000019459 0.999912528 -0.00000838 0.566 -0.000003029 0.000008408 1.003335105 -74.606"),  # PHerc. 1218
    "20261223155235": ("20250521151220", "0.999961848 0.000013303 0.000000703 0.075 -0.000013304 0.999989416 -0.000001772 0.144 -0.000000705 0.000001778 1.00336294 -78.46"),  # PHerc. 1447
    "20261223111419": ("20250521151220", "-1.061663887 -0.01127208 0.002917262 8964.429 0.011252 -1.061903712 -0.005772998 9191.747 0.002930367 -0.005429274 1.062324376 -1120.349  10036  -1.061894107 -0.012139288 0.001897656 8977.689 0.012165198 -1.061745075 -0.000401797 9133.139 0.001806192 -0.00028562 1.062375174 -1135.347"),  # PHerc. 1447, the new scan of December 2026; from the scans themselves
    "20250521151225": ("20260319101107", "-0.278545687 -0.007381597 0.00275083 5816.701 0.00740486 -0.278644554 0.00168147 5402.97 0.002674493 0.00176087 0.278458635 213.669  34810  -0.278708863 -0.00759979 0.000611183 5897.815 0.007602155 -0.278680304 -0.002505115 5542.896 0.000754623 -0.002531246 0.278612725 277.604"),  # PHerc. 1451; from the scans themselves
    "20261230165643": ("20260319101107", "-0.278540929 -0.007390617 0.002747462 5817.375 0.00741392 -0.278627515 0.001682736 5403.164 0.002672969 0.001798024 0.27938476 156.86  34810  -0.278702471 -0.007565857 0.00060689 5898.221 0.007603731 -0.278620133 -0.002511675 5543.025 0.000718823 -0.002489702 0.279526571 221.483"),  # PHerc. 1451, the same scan as the one above, reconstructed anew; from the scans themselves
    "20230205180739": ("20260411134726", "-0.238410718 -0.193624005 0.002133875 11024.044 -0.193695823 0.238500107 -0.003964264 2861.834 -0.000839074 0.004538179 0.306574366 -9057.071"),  # Scroll 1
    "20260310170716": ("20260411134726", "0.052756712 -0.000047521 0.000007197 269.711 0.000026126 0.052746071 -0.00000467 269.344 -0.000006158 0.000022993 0.052705163 68.292"),  # Scroll 1
    "20260310173927": ("20260411134726", "0.052776002 -0.000038109 -0.000001587 269.564 0.00003157 0.052774426 0.000000402 268.402 0.00000531 0.000002908 0.052711298 68.017"),  # Scroll 1; from the scans themselves
    "20260323153942": ("20260411134726", "0.99896481 -0.013772759 0.000456153 -9142.041 0.012412039 0.999683102 0.000743619 -9802.955 0.000236159 -0.001624615 0.999936665 -42114.321"),  # Scroll 1
    "20260608103018": ("20260411134726", "2.123717915 -0.027526081 -0.00090494 -12151.331 0.027154761 2.123689476 0.004867566 -11960.407 0.000469651 -0.005287501 2.124245821 -59629.885"),  # Scroll 1
}
NOT_YET = {  # volumes whose places nobody has led to one of these yet: the scroll, and the volume to open instead
    "20230206171837": ("Scroll 1", "20260411134726"),
}
DIGITS, MANY = 2, 40  # of the positions that are handed over, in voxels of the scan; fibres at a time


def scan_of(volume):
    """The volume in which our pages count, for one of VC3D: the same, its copy that loads faster (-fast-...), or another one of this scroll. And
    the matrix that leads there from ours, or none if a place is the same in both"""
    one = str(volume or "")[:14]
    ours, m = OTHERS.get(one, (one, ""))
    m = [float(v) for v in m.split()]
    return ours, (m[:12] + [0, 0, 1] + m[12:] if len(m) > 12 else m) or None


def frame_of(state, ours=None):
    """To which volume VC3D binds what is new, and in whose voxels it gives every place; the volume in which our page counts (ours, or any that has
    one), and the matrix that leads there from ours. Up to 583a11a (29 December 2026) this is the volume that is shown. After that it is the finest one
    of the project, whatever is shown, and one that no registration links to it is shown as if its voxels were those of that one"""
    shown = (state.get("volume") or {}).get("id")
    base = (state.get("umbilicus") or {}).get("volume") or shown
    for one in (base, shown):
        its, m = scan_of(one)
        if its == ours if ours else any(its == q[0] for q in PAGES.values()):
            return base, its, m
    return base, *scan_of(base)


def holds(m, p):
    """The matrix that leads the place x y z. If there are two, four numbers a b c d stand between them: the second one leads where ax + by + cz >= d"""
    return m if len(m) == 12 or m[12] * p[0] + m[13] * p[1] + m[14] * p[2] < m[15] else m[16:]


def through(m, p):
    """A place x y z, led through a matrix, or through that one of two that holds there"""
    m = m and holds(m, p)
    return [m[i] * p[0] + m[i + 1] * p[1] + m[i + 2] * p[2] + m[i + 3] for i in (0, 4, 8)] if m else list(p)


def inverse(m):
    """The matrix that leads back, or both, and the same plane between them"""
    if not m:
        return None
    if len(m) > 12:
        below, (a, b, c, d) = inverse(m[:12]), m[12:16]
        x, y, z, w = (a * below[k] + b * below[k + 4] + c * below[k + 8] for k in range(4))
        return [*below, x, y, z, d - w, *inverse(m[16:])]
    a, b, c, p, d, e, f, q, g, h, i, r = m
    n = [e * i - f * h, c * h - b * i, b * f - c * e, f * g - d * i, a * i - c * g, c * d - a * f, d * h - e * g, b * g - a * h, a * e - b * d]
    size = a * n[0] + b * n[3] + c * n[6]
    rows = [[v / size for v in n[k : k + 3]] for k in (0, 3, 6)]
    return [v for x, y, z in rows for v in (x, y, z, -x * p - y * q - z * r)]


def brought(some, ours, frame=(None, None)):
    """Leads all places of the fibres that were traced in another volume of the same scroll to ours. some: the fibres by their uuids, or by the names by which
    links call them. frame: to what VC3D binds new things now, and the matrix that leads there"""
    back = {}
    for one, f in some.items():
        of = f.get("coordinates") or {}
        volume = of.get("volume_uuid")
        its, m = (ours, frame[1]) if volume and volume == frame[0] else scan_of(volume)
        if volume and volume != ours and its == ours:
            back[one] = inverse(m), float(of.get("scale_factor") or 1)
            f["coordinates"] = dict(of, volume_uuid=ours, scale_factor=1)
            f.pop("voxel_size_um", None)
    for one, f in some.items():
        places = [(one, q) for q in (*(f["line_points"] if f.get("line_points") is not None else ()), *(c["position"] if isinstance(c, dict) else c for c in (f["control_points"] if f.get("control_points") is not None else ())))]
        for q in (*(f.get("branches") or ()), *(f.get("adjacent_branches") or ())):  # and where it is linked to another one, on both of them
            other = q.get("target_uuid") if q.get("target_uuid") in some else q.get("branch_file")
            places += [(who, q[k]) for who, k in ((one, "control_point_position"), (other, "branch_control_point_position")) if q.get(k)]
        for who, q in places:
            if who in back:
                m, per = back[who]
                q[:] = [round(v, DIGITS) for v in through(m, [v / per for v in q])]


class Trouble(Exception):
    """VC3D answers with an error, or not at all"""


class Nobody(Trouble):
    """No VC3D is running, or none with a bridge"""


class Gone(Trouble):
    """The page in the browser does not ask for work any more"""


class Closed(OSError):
    """VC3D has been closed, or has crashed"""


class Bridge:
    """A VC3D that is running: one question a line, one answer a line (JSON-RPC 2.0), over a socket or, on Windows, a named pipe"""

    def __init__(self, place=None):
        """place: name or path of the socket. Without it the VC3D that was started last"""
        self.line, self.rest, self.count, tried = None, b"", 0, []
        there = [place] if place else self.running()
        for one in there:
            try:
                self.line = self.open(one)
                self.about = self.ask("ping")
                break
            except (OSError, Trouble) as e:
                tried.append(f"{one}: {e}")
                self.line = None
        if self.line is None:
            raise Nobody("no VC3D answers" + (f" ({'; '.join(tried)})" if tried else "") + ". It has to be started with --agent-bridge")
        if self.about.get("protocolVersion", PROTOCOL) != PROTOCOL:
            raise Trouble(f"this VC3D speaks version {self.about['protocolVersion']} of its bridge, and this program version {PROTOCOL}")
        self.others = sum(self.lives(q) for q in there if q != one)

    @classmethod
    def lives(cls, place):
        try:
            cls.open(place).close()
            return True
        except OSError:
            return False

    @staticmethod
    def running():
        """The places of the bridges that have left a note, the newest first"""
        notes = []
        for file in glob.glob(os.path.join(RECORDS, "*.json")):
            try:
                with open(file, encoding="utf-8") as f:
                    q = json.load(f)
                notes.append((float(q.get("startedAt") or 0), str(q["path"])))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return [path for _, path in sorted(notes, reverse=True)]

    @staticmethod
    def open(place):
        if WINDOWS:
            return open(place if place.startswith("\\\\") else "\\\\.\\pipe\\" + place, "r+b", buffering=0)
        line = socket.socket(socket.AF_UNIX)
        line.settimeout(300)
        line.connect(place if os.path.isabs(place) else os.path.join(tempfile.gettempdir(), place))
        return line

    def ask(self, method, **what):
        """One command and its answer"""
        self.count += 1
        data = json.dumps(dict(jsonrpc="2.0", id=self.count, method=method, params=what)).encode() + b"\n"
        while True:
            try:
                while data and WINDOWS:
                    data = data[self.line.write(data) :]
                if data:
                    self.line.sendall(data)
                    data = b""
                while b"\n" not in self.rest:
                    new = self.line.read(65536) if WINDOWS else self.line.recv(65536)
                    if not new:
                        raise Closed("it has been closed")
                    self.rest += new
            except TimeoutError:
                raise Trouble(f"{method}: no answer in five minutes") from None
            except OSError as e:
                raise Closed(f"it has been closed ({e})") from None
            text, self.rest = self.rest.split(b"\n", 1)
            answer = json.loads(text) if text.strip() else {}
            if answer.get("id") != self.count:  # a message to everybody, for example how far an import is
                continue
            if "error" in answer:
                e = answer["error"] or {}
                more = (e.get("data") or {}).get("detail")
                raise Trouble(f"{method}: {e.get('message')}" + (f" ({more})" if more else ""))
            return answer.get("result")

    def wait(self, job, seconds=300):
        """The result of something that takes its time"""
        end = time.time() + seconds
        while time.time() < end:
            q = self.ask("job.status", jobId=job)
            if q["state"] != "running":
                if q["state"] != "succeeded":
                    raise Trouble(f"{q.get('label')}: {q.get('message') or q['state']}")
                return q.get("result") or {}
            time.sleep(0.03)
        raise Trouble("an import takes more than five minutes")


class Session:
    """The live session of TurnLinks, asked by HTTP"""

    def __init__(self, address):
        self.address = address.rstrip("/")
        try:
            self.about = self.ask("about")
        except (OSError, ValueError) as e:
            raise Trouble(f"no live session at {self.address} ({e}). It is started with: python3 turnlinks.py live RUN --watch STORE") from None

    def ask(self, what, sent=None):
        more = {} if sent is None else {"X-TurnLinks": "live", "Content-Type": "application/json"}
        r = urllib.request.Request(f"{self.address}/{what}", None if sent is None else json.dumps(sent).encode(), more)
        with urllib.request.urlopen(r, timeout=300) as f:
            return json.loads(f.read())


class Server(http.server.ThreadingHTTPServer):
    def server_bind(self):
        """Without asking for the full name of this computer, as Python does here: on a Mac the answer can take half a minute"""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, request, address):
        """A page that is closed while something is on its way is no error"""
        if not isinstance(sys.exc_info()[1], OSError):
            super().handle_error(request, address)


def why(e):
    """What has gone wrong on the web, and what helps where Python knows no certificates: the one of python.org on a Mac, at first"""
    more = '. This Python knows no certificates yet: open "Install Certificates.command" in its folder under Applications once, or start with /usr/bin/python3'
    return f"{e}{more if sys.platform == 'darwin' and 'CERTIFICATE_VERIFY_FAILED' in str(e) else ''}"


@contextlib.contextmanager
def passing(folder):
    """A folder in this one that goes away afterwards. On Windows a virus scanner may still look into a file of it, and then that stays"""
    new = tempfile.mkdtemp(dir=folder)
    try:
        yield new
    finally:
        shutil.rmtree(new, ignore_errors=True)


def at_hand(source):
    """The folder or address of a page. One that is a zip file, on the web or on this computer, is unpacked first, and stays under KEPT. What
    stands behind a # says which version it is"""
    web, version = "://" in source, ""
    if web:
        source, _, version = source.partition("#")
    elif not os.path.exists(source):
        raise Trouble(f"there is no {source}")
    if not source.lower().endswith(".zip"):
        return source.rstrip("/")
    if not web:
        version = f"{os.path.getsize(source)}_{int(os.path.getmtime(source))}"
    name = os.path.basename(source)[:-4]
    folder = os.path.join(KEPT, name + f"_{version}" * bool(version))
    if os.path.exists(os.path.join(folder, "index.html")):
        return folder
    try:
        os.makedirs(KEPT, exist_ok=True)
        with passing(KEPT) as new:
            file = fetched(source, name, os.path.join(new, "zip")) if web else source
            with zipfile.ZipFile(file) as z:
                z.extractall(os.path.join(new, "page"))
            found = [root for root, _, files in os.walk(os.path.join(new, "page")) if "index.html" in files]
            if not found:
                raise Trouble(f"{source} holds no page")
            for wait in (0.5, 1, 2, 4, None):
                try:
                    shutil.rmtree(folder, ignore_errors=True)
                    os.replace(found[0], folder)
                    break
                except PermissionError:
                    if wait is None:
                        raise
                    time.sleep(wait)
    except (OSError, EOFError, zipfile.BadZipFile, zlib.error) as e:
        raise Trouble(f"{name} cannot be unpacked to {folder}: {e}") from None
    print(f"it stays in {folder}", flush=True)
    return folder


def fetched(source, name, file):
    """A file from the web, with a line that says how much of it is here"""
    for wait in (*PATIENCE, None):
        try:
            with urllib.request.urlopen(source, timeout=30) as r, open(file, "wb") as f:
                whole, had, told = int(r.headers.get("Content-Length") or 0), 0, 0
                while part := r.read(1 << 20):
                    f.write(part)
                    had += len(part)
                    if had == whole or time.time() > told + 2:
                        told = time.time()
                        print(f"\r{name} comes from the web, once: {had / 1e6:.0f}" + f" of {whole / 1e6:.0f}" * bool(whole) + " MB", end="", flush=True)
            print(flush=True)
            if had < whole:
                raise OSError(f"it broke off after {had / 1e6:.0f} MB")
            return file
        except (OSError, http.client.HTTPException) as e:
            if wait is None or getattr(e, "code", 429) not in (429, 500, 502, 503, 504):
                raise Trouble(f"{source} does not come: {why(e)}") from None
            time.sleep(wait)


class Page:
    """A page of TurnLinks in a browser on this computer (web/), which solves instead of a live session: nothing to compile, and no WSL on
    Windows. It asks us for work and sends its answers (web/for_vc3d.js), so follow() talks to it as to a Session. Its files come from a
    folder, or we pass them on from the web"""

    def __init__(self, source, port=8772, browser=True):
        self.where, self.source, self.browser = source, at_hand(source), browser
        self.turn, self.work, self.out, self.answers = threading.Condition(), [], set(), {}
        self.count = self.asks = 0
        self.seen, self.which, self.met, self.fresh, self.news = 0.0, None, None, False, dict(turn=0, came=0)
        self.old, self.shut, self.lost = set(), None, {}  # pages in whose place another one has come; since when nobody waits for work any more, and
        # since when the page has gone that had begun with a piece of work
        self.homes = set()  # the addresses under which the page was fetched here. A tab that is left from an earlier start asks at the same port, too
        for port in range(port, port + 20):
            try:
                server = Server(("127.0.0.1", port), self.answerer())
                break
            except OSError:  # taken
                continue
        else:
            raise Trouble("no port is free for the page")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.address = f"http://127.0.0.1:{port}/?vc3d={uuid.uuid4().hex[:6]}"  # another one for every start
        print(f"open {self.address} in a browser and leave the page open: it does the solving" + " (up to 71 MB come from the web, once)" * ("://" in self.source), flush=True)
        if browser:
            webbrowser.open(self.address)
        self.meet()

    def meet(self):
        """What the page holds. It is asked again each time that it has been loaded again: then self.which is another one than self.met"""
        about, told = None, False
        while about is None:
            try:
                about = self.ask("about", seconds=900, away=900)
            except Gone as e:  # it was closed just when it began
                told = told or not print(f"  {e}", flush=True)
                time.sleep(1)
        self.about = dict(about, watch=None, again=True)
        self.met = self.which
        if "z0" in self.about:
            low, high = (round((self.about[k] + e) * self.about["unit"] / self.about["um"]) - e for k, e in (("z0", 0), ("z1", 1)))
            scan = re.search(r"\d{14}", str(self.about.get("volume")))  # another one may be open in VC3D, whose planes are counted differently
            print(f"the page is ready: {self.about['scroll']}, planes {low:,} to {high:,}{f' of scan {scan[0]}' * bool(scan)}, {self.about['pieces']:,} pieces of sheet", flush=True)

    def turn_to(self, source):
        """The same address shows another part of the scroll. The page loads itself again; if it is too old to know how, a new one opens"""
        there = at_hand(source)
        was, self.where, self.source = self.which, source, there
        try:
            self.ask("reload")
        except Trouble:
            if self.browser:
                webbrowser.open(self.address)
        begun, told = time.time(), False
        while self.which == was:
            if not told and time.time() > begun + 20:
                told = not print(f"  the page has not come back yet. If it is closed, open it again: {self.address}", flush=True)
            if time.time() > begun + 900:
                raise Gone(f"the page does not load itself again. This goes on as soon as it is open: {self.address}")
            time.sleep(0.2)
        self.meet()

    def answerer(page):
        class Answer(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            given = None  # the piece of work that went out on this connection last

            def log_message(self, *_):
                pass

            def finish(self):  # the connection is closed
                page.left(self.given)
                super().finish()

            def send(self, data, code=200, **more):
                data = data if isinstance(data, bytes) else json.dumps(data).encode()
                self.send_response(code)
                for k, v in dict({"Content-Type": "application/json", "Cache-Control": "no-store", "Content-Length": len(data)}, **more).items():
                    self.send_header(k, str(v))
                self.end_headers()
                self.wfile.write(data)

            def waits(self):  # the browser has not closed the connection
                try:
                    return not select.select([self.connection], [], [], 0)[0] or bool(self.connection.recv(1, socket.MSG_PEEK))
                except (OSError, ValueError):
                    return False

            def ours(self):  # no other page may talk to this one
                return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost") and self.headers.get("X-TurnLinks") == "live"

            def do_GET(self):
                path, _, query = self.path.partition("?")
                if path == "/vc3d/next":
                    if not self.ours():
                        return self.send({}, 403)
                    one = page.next(query, self.waits, home=self.headers.get("Referer", "").partition("?")[2])
                    self.given = one.get("id")
                    try:
                        return self.send(one)
                    except OSError:  # closed at this very moment: the next one gets it
                        page.back(one, query)
                        raise
                name = path.strip("/") or "index.html"
                if name == "index.html":
                    page.homes.add(query)
                if not re.fullmatch(r"[\w-][\w./-]*", name) or ".." in name:
                    return self.send({}, 404)
                try:
                    code, more, source = page.file(name, {k: self.headers[k] for k in ("If-None-Match", "Range") if self.headers.get(k)})
                except OSError as e:
                    code = getattr(e, "code", 502 if "://" in page.source else 404)
                    if name != "index.html":
                        return self.send({}, code)
                    print(f"the page does not come from {page.source}: {why(e)}", flush=True)
                    return self.send(f"The page does not come from {page.source}: {why(e)}. Load it again.".encode(), code, **{"Content-Type": "text/plain; charset=utf-8"})
                with source:  # in parts: the page shows how much has come, and if nothing more comes, it asks again from there (unpack() in web/in_page.js)
                    self.send_response(code)
                    for k, v in dict({"Cache-Control": "no-cache", "Connection": "close"}, **more).items():
                        self.send_header(k, str(v))
                    self.end_headers()
                    while part := source.read1(1 << 16):
                        self.wfile.write(part)

            def do_POST(self):
                if self.path != "/vc3d/answer" or not self.ours():
                    return self.send({}, 403)
                r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                with page.turn:
                    page.seen, page.shut = time.time(), None
                    if r["id"] in page.out and r.get("page", page.which) == page.which:  # and not from a tab of an earlier session
                        page.out.remove(r["id"])
                        page.answers[r["id"]] = r
                        page.turn.notify_all()
                self.send({})

        return Answer

    def file(self, name, asked):
        """One of the page's files: the code of the answer, what the browser has to know of it, and where to read it. asked: whether the
        browser wants only the rest of it, or only a newer one"""
        kind = {"html": "text/html; charset=utf-8", "wasm": "application/wasm", "json": "application/json", "jpg": "image/jpeg"}.get(name.rsplit(".")[-1], "application/octet-stream")
        if "://" not in self.source:
            name = os.path.join(self.source, name)
            return 200, {"Content-Type": kind, "Content-Length": os.path.getsize(name)}, open(name, "rb")
        for wait in (*PATIENCE, None):
            try:
                r = urllib.request.urlopen(urllib.request.Request(f"{self.source}/{name}", headers=asked), timeout=20)
                break
            except urllib.error.HTTPError as e:
                if e.code == 304:
                    return 304, {}, io.BytesIO()
                if e.code != 429 or wait is None:
                    raise
                time.sleep(wait)
        return r.status, dict({"Content-Type": kind}, **{k: r.headers[k] for k in ("Content-Length", "Content-Range", "ETag") if r.headers.get(k)}), r

    def next(self, which, waits=lambda: True, seconds=25, home=""):
        """Something for the page to do, as soon as there is something. which: says which page asks, it may have been loaded again. waits:
        whether it still waits for an answer. home: what stands behind the ? in its address, where the browser says it"""
        with self.turn:
            end = time.time() + seconds
            if home and home not in self.homes:  # left open from an earlier start of this program, perhaps with another scroll
                self.old.add(which)
            while which in self.old and time.time() < end and waits():  # an older tab, perhaps in another browser, that has not heard of the new one.
                self.turn.wait(1)  # It gets no work any more: it may show another part
            if which in self.old:
                return {}
            self.asks += 1
            me, self.seen, self.shut = self.asks, time.time(), None
            if which != self.which:  # its marks are gone, and what the old one was working on, too
                self.old.add(self.which)
                self.which, self.fresh = which, True
                self.answers.update({k: dict(again=True) for k in self.out})
                self.out.clear()
            self.turn.notify_all()  # an older question ends: its page has gone
            while me == self.asks and waits():
                if self.work:
                    one = self.work.pop(0)
                    self.out.add(one["id"])
                    return one
                if time.time() > end:
                    return {}
                self.turn.wait(1)
            if me == self.asks:
                self.shut = time.time()
            return {}

    def back(self, one, which):
        """The page was closed when it was to get this"""
        with self.turn:
            if one and one["id"] in self.out:
                self.out.remove(one["id"])
                self.work.insert(0, one)
            if which == self.which:
                self.shut = time.time()
            self.turn.notify_all()

    def left(self, one):
        """A connection is closed on which this piece of work went out. If there is no answer yet, the page has most likely gone. But a browser may also close
        one that nobody has used for a minute, so this is not sure"""
        with self.turn:
            if one in self.out:
                self.lost[one] = time.time()

    def here(self):
        """Whether the page is open, as far as one can know"""
        now = time.time()
        return any(now < self.lost.get(one, now) + AWAY for one in self.out) or now < (self.seen + AWAY if self.shut is None else self.shut + SHUT)

    def ask(self, what, sent=None, seconds=300, away=AWAY):
        """As a Session is asked. away: a page that is busy with nothing asks at least so often"""
        gone = Gone(f"the page is closed, or asleep. This goes on as soon as it is open again: {self.address}")
        if what == "news":
            if not self.here():  # a page asks for work every 25 seconds
                raise gone
            return self.news
        with self.turn:
            self.count += 1
            me, begun = self.count, time.time()
            self.work.append(dict(id=me, what=what, sent=sent or {}))
            self.turn.notify_all()
            while me not in self.answers and (now := time.time()) < begun + seconds:
                if now > (self.lost.get(me, now) + AWAY if me in self.out else max(self.seen, begun) + away if self.shut is None else self.shut + SHUT):
                    break
                self.turn.wait(0.2)  # short, so that Ctrl-C comes through on Windows
            self.lost.pop(me, None)
            if me not in self.answers:
                self.work, self.out = [w for w in self.work if w["id"] != me], self.out - {me}
                raise gone
            r = self.answers.pop(me)
        if "again" in r:
            raise Gone("the page has been loaded again")
        if "error" in r:
            raise Trouble(f"the page: {r['error']}")
        r = r["answer"]
        if what == "fibres" and (r["came"] or r["went"]):
            self.news = dict(r, turn=self.news["turn"] + 1)
        return r


class Desk:
    """The project that VC3D has open, with a store of our own in it. Places are z y x in voxels of the run.

    Nothing is ever written to the stores of the annotators, not even points: VC3D (583a11a) cannot save a fibre any more that is open
    while something else is written to its store. So our store is the one for surfaces while we run, and with points for those, too"""

    def __init__(self, bridge, about, folder=None, project=None, points=False):
        """about: what the live session says about itself. folder: for the store; without it the one of the project. project: only this
        one. points: we shall show some"""
        self.bridge, self.volume, self.unit, self.folder, self.project = bridge, about.get("volume"), about["unit"], folder, project
        self.again, self.um, self.matrix = about.get("again"), about.get("um"), None  # a page takes other volumes of the same scroll, too
        self.path = self.store = self.was = self.same = self.focus = self.places = self.begun = self.open = None
        self.kinds, self.made = ["surface", "point_collection"] if points else ["surface"], []  # made: our sheets

    def look(self):
        """What VC3D has open now. Answers why our sheets cannot be shown there, or nothing"""
        self.state = self.bridge.ask("state.get")
        project, size = (self.state.get("project") or {}).get("path"), (self.state.get("volume") or {}).get("voxelSize")
        if not project or not size:
            return "a project and a volume have to be open"
        if self.project not in (None, project):
            return f"another project is open. This session belongs to {os.path.basename(self.project)}"
        was, shown = self.open, self.state["volume"]["id"]
        self.open, ours, self.matrix = frame_of(self.state, self.volume) if self.volume or self.again else (shown, shown, None)
        if not self.again and self.matrix:  # a live session leaves its surfaces in the voxels of its own volume, and VC3D leads them over by itself
            self.open, ours = self.volume, ours if self.open != shown else shown
        self.um = self.um or size
        if self.volume and ours != self.volume:
            self.matrix = None
            return f"the volume of this run is {self.volume}, please choose it there. {shown} is open"
        if was != self.open:
            self.same = None  # VC3D draws a surface only in the volume to which it belongs
        if self.store and any(self.state["routes"].get(k) != self.store for k in self.kinds):
            return "another store than ours has been chosen for surfaces or points, so nothing is shown"
        if self.state.get("segmentationEditingEnabled"):
            return "a surface is being edited, so nothing is touched now"
        if not self.begun:
            self.begun, self.project = True, project
            if self.note():  # a session has been killed
                self.begin()
        return ""

    def unplaced(self):
        """What to do if VC3D does not know where the volume lies that is shown. From the end of December 2026 on it then draws what belongs to the
        others as if there were no difference"""
        shown = str((self.state.get("volume") or {}).get("id"))[:14]
        (ours, m), (its, there) = scan_of(shown), scan_of(self.open)
        if not self.again or not shown.startswith("20261223") or not m or len(m) > 12 or its != ours or shown == str(self.open)[:14]:
            return ""
        start, *ends = (through(there, through(inverse(m), p)) for p in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
        rows = " / ".join(" ".join(f"{v:.7f}" for v in (*(e[k] - start[k] for e in ends), start[k])) for k in range(3))
        return f"if VC3D marks the volume {shown} with !, it does not know where it lies, and sheets are drawn up to 0.5 mm beside the papyrus. View, Transforms, Register Transform: source volume {shown}, matrix {rows}"

    def moved(self):
        """The focus point, if somebody has moved it since it was asked for the last time"""
        p = (self.state.get("focusPoi") or {}).get("position")
        now, was = p and [(v + 0.5) * self.um / self.unit - 0.5 for v in reversed(through(inverse(self.matrix), [p[k] for k in "xyz"]))], self.focus
        if not now or was and sum((a - b) ** 2 for a, b in zip(now, was)) ** 0.5 * self.unit / 1000 < FAR:
            return None
        self.focus = now
        return was and now

    def note(self, **new):
        """What a later session has to know if this one is killed: what VC3D showed before (see begin), and our sheets. Without new: as it was
        left"""
        kept = {}
        if os.path.exists(BEFORE):
            with open(BEFORE, encoding="utf-8") as f:
                kept = json.load(f)
        if new:
            kept[self.project] = dict(kept.get(self.project, {}), **new)
            self.keep(kept)
        return kept.get(self.project, {})

    def forget(self):
        """This session is ended in order"""
        if self.note():
            with open(BEFORE, encoding="utf-8") as f:
                kept = json.load(f)
            del kept[self.project]
            self.keep(kept)

    @staticmethod
    def keep(what):
        os.makedirs(HOME, exist_ok=True)
        with open(BEFORE, "w", encoding="utf-8") as f:
            json.dump(what, f)

    def begin(self):
        """Our store is in the project, and VC3D lists what is in it"""
        state, folder = self.state, self.folder or os.path.dirname(self.project)
        self.path = os.path.join(folder if os.access(folder, os.W_OK) else tempfile.gettempdir(), "turnlinks.vcobj")
        whole = lambda p: os.path.normcase(os.path.realpath(p))
        known = {s["id"]: s.get("available", True) for s in state["stores"] if s.get("path") and whole(s["path"]) == whole(self.path)}
        there = [one for one, is_there in known.items() if is_there]
        for one in known.keys() - there:  # somebody has deleted the file
            self.bridge.ask("stores.detach", storeId=one)
        store = there[0] if there else self.bridge.ask("stores.attach" if os.path.exists(self.path) else "stores.create", path=self.path)["storeId"]
        left, routes = self.note(), state["routes"]  # left: by a session that was killed
        self.was = dict(surface=routes.get("surface"), point_collection=routes.get("point_collection"))
        for kind, one in self.was.items():
            if one in known:  # then what was there before it, or the store of the fibres
                self.was[kind] = left.get("was", {}).get(kind, routes.get("fiber"))
                self.kinds = [*self.kinds, *({kind} - set(self.kinds))]
        lit = self.bridge.ask("viewer.get_render_settings").get("highlightedSurfaceIds") or []
        self.was.update({k: left["was"].get(k) for k in ("open", "lit")} if "was" in left else dict(open=(state.get("activeSurface") or {}).get("id"), lit=lit))
        self.made = left.get("made", [])
        self.note(was=self.was)
        for kind in self.kinds:
            self.route(kind, store)
        self.store = store
        self.listed()
        self.sweep()

    def route(self, kind, store, seconds=20):
        """The store whose surfaces or points VC3D lists, and to which new ones go. It refuses for a moment while it traces a fibre"""
        end = time.time() + seconds
        while True:
            try:
                return self.bridge.ask("stores.route", kind=kind, storeId=store)
            except Trouble:
                if time.time() > end:
                    raise
            time.sleep(0.3)

    def things(self):
        """What is in our store: our sheets, our collections of points, and the others: uuid -> kind, tags. As this is the store for new
        things meanwhile, whatever the annotator makes comes here, too. A sheet of ours that somebody has changed is no longer ours"""
        there = {}
        with contextlib.closing(sqlite3.connect(pathlib.Path(os.path.abspath(self.path)).as_uri() + "?mode=ro", uri=True, timeout=20)) as d:
            ask = "SELECT o.uuid, o.kind, o.name, o.version, t.tag FROM objects o LEFT JOIN object_tags t ON t.object_id = o.id WHERE o.state = 0"
            for one, kind, name, version, tag in d.execute(ask):
                there.setdefault((str(uuid.UUID(bytes=bytes(one))), kind, name, version), []).append(tag)
        sheets, points, others = [], [], {}
        for (one, kind, name, version), tags in there.items():
            if kind == "surface" and one in self.made and version == 1:
                sheets.append(one)
            elif kind == "point_collection" and name in (DOTS[0], NEXT[0]):
                points.append(name)
            else:
                others[one] = kind, [t for t in tags if t and t != TAG]
        return sheets, points, others

    def sweep(self, but=None):
        """Our sheets go, except one, and with none left our points, too"""
        sheets, points, _ = self.things()
        for one in sheets:
            if one != but:
                self.bridge.ask("segments.delete", segmentId=one, confirm=True)
        for name in points if not but and "point_collection" in self.kinds else ():
            self.clear(name)

    def clear(self, name, seconds=10):
        """One of our collections of points goes. When VC3D has just been opened, it knows them a moment later than the file does"""
        end = time.time() + seconds
        while name not in [c["name"] for c in self.bridge.ask("points.list")["collections"]] and time.time() < end:
            time.sleep(0.2)
        self.bridge.ask("points.clear_collection", collection=name)

    def listed(self, one=None, seconds=20):
        """The surfaces that VC3D lists, as soon as it has read them all, and this one is among them"""
        end = time.time() + seconds
        while True:
            q = self.bridge.ask("segments.list")
            if not q["loading"] and one in (None, *(s["id"] for s in q["segments"])):
                return q["segments"]
            if time.time() > end:
                raise Trouble("the new surface does not come into the list of surfaces")
            time.sleep(0.03)

    def show(self, name, files, at, flat=True, note=""):
        """Takes a surface in, shows it, and takes the one before it out. at: a place on it. flat: open it in the flat view, too. note: goes
        behind its name"""
        if not self.store:
            self.begin()
        meta = json.loads(base64.b64decode(files["meta.json"]))
        if self.same == (meta["uuid"], note):  # tl_segment.py gives the same surface the same one
            return self.centre(at, flat)
        same, new = (meta["uuid"], note), str(uuid.uuid4())
        meta.update(name=name + note, uuid=new)  # a store does not take a surface again that it has had
        if (meta.get("coordinates") or {}).get("volume_uuid"):
            meta["coordinates"]["volume_uuid"] = self.open
        files = self.led(files, meta) if self.again else files
        self.made.append(new)
        self.note(made=self.made)
        files = dict(files, **{"meta.json": base64.b64encode(json.dumps(meta).encode()).decode()})
        with tempfile.TemporaryDirectory() as folder:
            for file, data in files.items():
                with open(os.path.join(folder, file), "wb") as f:
                    f.write(base64.b64decode(data))
            r = self.bridge.wait(self.bridge.ask("objects.import", kind="surface", path=folder, store=self.store, tags=[TAG])["jobId"])
        if r["uuids"] != [new]:
            raise Trouble("; ".join(r["problems"]) or "the surface was not taken")
        self.listed(new)
        self.bridge.ask("viewer.set_render_settings", highlightedSurfaceIds=[*self.was["lit"], new])
        if flat:
            self.bridge.ask("segments.activate", segmentId=new)
        self.sweep(but=new)
        self.same = same
        self.centre(at, flat)

    def led(self, files, meta):
        """A surface, led to the volume in whose voxels VC3D counts. The page writes its files without compression, all values from the ninth byte on"""
        if not self.matrix:
            return files
        raw = {k: bytearray(base64.b64decode(files[k + ".tif"])) for k in "xyz"}
        end = int.from_bytes(raw["z"][4:8], "little") // 4 * 4
        old = [array.array("f", bytes(raw[k][8:end])) for k in "xyz"]
        new = [through(self.matrix, p) if p[2] > 0 else p for p in zip(*old)]
        for k, values in zip("xyz", zip(*new)):
            raw[k][8:end] = array.array("f", values).tobytes()
        a, b, c, _, d, e, f, _, g, h, i, _ = self.matrix[:12]
        size = abs(a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)) ** (1 / 3)  # of a voxel of ours, in voxels there
        there = [q for q, p in zip(new, zip(*old)) if p[2] > 0]
        meta["scale"] = [v / size for v in meta["scale"]]
        meta.update({k: meta[k] * by for k, by in (("voxel_size_um", 1 / size), ("area_vx2", size**2)) if isinstance(meta.get(k), (int, float))})
        if there:
            meta["bbox"] = [[f(v) for v in zip(*there)] for f in (min, max)]
        return dict(files, **{k + ".tif": base64.b64encode(raw[k]).decode() for k in "xyz"})

    def centre(self, at, flat):
        """The flat view looks at a place. The slices stay where they are"""
        if flat:
            self.bridge.ask("viewer.center_on_point", viewer="segmentation", point=dict(zip("xyz", self.scan(at))))

    def scan(self, place, open_=True):
        """A place z y x in voxels of the run as x y z in those in which VC3D counts, or of the volume in which the page counts"""
        p = [(v + 0.5) * self.unit / self.um - 0.5 for v in reversed(place)]
        return [round(v, 2) for v in (through(self.matrix, p) if open_ else p)]

    def points(self, kind, points):
        """Shows points x y z, in the voxels in which VC3D counts, in place of those of the same kind before"""
        if not self.store:
            self.begin()
        if kind[0] in self.things()[1]:
            self.clear(kind[0])
        if points:
            self.bridge.ask("points.commit", collection=kind[0], points=[dict(zip("xyz", p)) for p in points])
            self.bridge.ask("points.set_collection_color", collection=kind[0], color=kind[1])

    def move(self, one, kind, tags):
        """Something that is not ours goes to the store in which it would be without us"""
        with tempfile.TemporaryDirectory() as folder:
            place = os.path.join(folder, "surface" if kind == "surface" else "points.json")
            self.bridge.wait(self.bridge.ask("objects.export", uuid=one, store=self.store, path=place)["jobId"])
            r = self.bridge.wait(self.bridge.ask("objects.import", kind=kind, path=place, store=self.was[kind], tags=tags)["jobId"])
        if one not in r["uuids"] + r["existing"]:
            raise Trouble("; ".join(r["problems"]) or "the store did not take it")

    def end(self):
        """VC3D shows again what it showed before, and our sheets and points are gone. Our store stays in the project, empty: VC3D (583a11a)
        crashes if a store is detached whose surfaces it has shown. Answers what is left to do, in words"""
        if not self.project:
            return ""
        self.look()
        name, later = os.path.basename(self.project), "The next session with this project does it, or tl_vc3d.py --undo"
        if (self.state.get("project") or {}).get("path") != self.project:
            return f"{name} is not open now, so our sheets are still in it. {later}"
        if not self.store:
            self.forget()
            return ""
        if self.state.get("segmentationEditingEnabled"):
            return f"a surface is being edited, so your list of surfaces is not put back. {later}"
        now, back, said = (self.state.get("activeSurface") or {}).get("id"), {}, ""
        for kind in self.kinds:  # what somebody has chosen meanwhile stays chosen
            one = self.state["routes"].get(kind)
            back[kind] = self.was[kind] if one == self.store else one
            if one != self.store:
                self.route(kind, self.store)
        self.listed()
        others = {one: q for one, q in self.things()[2].items() if self.was.get(q[0])}
        if others and any(v["surfName"].startswith("line_annotation") for v in self.state.get("viewers", ())):
            said = f"what was made meanwhile stays in turnlinks.vcobj ({len(others)}): VC3D could not save the fibre that is open if we moved it now. Later: tl_vc3d.py --undo"
        elif others:
            for one, (kind, tags) in others.items():
                self.move(one, kind, tags)
                self.bridge.ask("segments.delete", segmentId=one, confirm=True) if kind == "surface" else None
            said = f"what was made meanwhile is in the project's own store now: {len(others)}"
        self.sweep()
        if back["surface"] == self.was["surface"]:
            self.bridge.ask("viewer.set_render_settings", highlightedSurfaceIds=self.was["lit"] or [])
        for kind, one in back.items():
            self.route(kind, one)
        self.forget()
        now = now if now in others else self.was["open"]
        if now and back["surface"] == self.was["surface"] is not None:
            with contextlib.suppress(Trouble):  # somebody has deleted it meanwhile
                self.listed(now, 5)
                self.bridge.ask("segments.activate", segmentId=now)
        return said

    def undo(self):
        """VC3D has been closed before us, and its project file says that our store is the one for surfaces: it gets back what it had. Answers
        what is left to do, in words"""
        if not self.store:
            return ""
        time.sleep(2)  # VC3D may still be writing
        try:
            with open(self.project, encoding="utf-8") as f:
                project = json.load(f)
            chosen = project.get("selections") or {}
            wrong = [k for k in self.kinds if chosen.get(k) == self.store]
            for kind in wrong:
                chosen[kind] = self.was[kind]
                if not self.was[kind]:
                    del chosen[kind]
            if wrong:
                new = self.project + ".new"
                with open(new, "w", encoding="utf-8") as f:
                    json.dump(project, f, indent=2, ensure_ascii=False)
                shutil.copymode(self.project, new)
                os.replace(new, self.project)
        except (OSError, ValueError) as e:
            return f"the project still shows the surfaces of our store ({e}). The next session puts it right, or tl_vc3d.py --undo"
        return ""


def fibres_from(bridge):
    """The store in which VC3D keeps the fibres of the open project, a file or the address of a server. And if it is one that others share,
    the name with which VC3D begins the names of this annotator's fibres"""
    state = bridge.ask("state.get")
    one = next((s for s in state["stores"] if s["id"] == (state.get("routes") or {}).get("fiber")), None)
    if one is None:
        raise Trouble("VC3D has no project open, or none that keeps fibres")
    me = re.sub(rb"[^A-Za-z0-9_-]", b"_", str(state.get("author") or "").strip().encode()).decode() if state.get("authorConfigured") else "anon"
    return one.get("path") or one["endpoint"], me if one.get("hosted") else None


def mine(name, me):
    """Whether this annotator has made a fibre, or one of two that are linked. Their names are like NAME_20261229T153408369_000072"""
    who = re.findall(r"(\S+)_\d{8}T\d+_\d+", name)
    return not me or not who or me in who


class Hand:
    """Hands the fibres of VC3D over to a session that does not read the store itself. me: see fibres_from"""

    def __init__(self, live, store, me=None):
        try:
            import tl_store
        except ImportError:
            raise Trouble("to read VC3D's fibres this needs tl_store.py beside it") from None
        self.tool, self.live, self.store, self.me, self.stamp, self.known, self.frame = tl_store, live, store, me, None, {}, (None, None)
        tl_store.check(store)

    def over(self):
        """What is new or changed since the last time. Answers the last of his own among it, but not when all of them are new here"""
        if getattr(self.live, "fresh", False):  # the page has been loaded again
            self.stamp, self.known, self.live.fresh = None, {}, False
        now, all_ = self.tool.stamp(self.store), self.stamp is None
        if now == self.stamp:
            return None
        try:
            some = {f["uuid"]: self.tool.plain(f, DIGITS) for f in self.tool.fibres(self.store)}
        except (ValueError, KeyError, sqlite3.Error):  # it is being written: next time
            return None
        ours = self.live.about.get("volume")
        if self.live.about.get("again"):
            brought(some, ours, self.frame)
        signs = {k: hashlib.sha256(json.dumps(f, sort_keys=True).encode()).hexdigest() for k, f in some.items()}
        new = [k for k in some if self.known.get(k) != signs[k]]
        own = [k for k in new if mine(str(some[k].get("filename")), self.me)]
        kinds = [k for k in new if k not in own], own  # his own come last, so that the news are about them
        parts = [kind[i : i + MANY] for kind in kinds for i in range(0, len(kind), MANY)] or [[]] * (some.keys() != self.known.keys())  # some have gone
        for i, part in enumerate(parts):
            if len(new) > MANY:
                print(f"  {sum(map(len, parts[:i])):,} of {len(new):,} fibres of the project are in", flush=True)
            self.live.ask("fibres", dict(fibres=[some[k] for k in part], there=list(some)))
        self.stamp, self.known = now, signs
        return some[own[-1]] if own and not all_ else None


def within(z, about):
    """Whether a height (in voxels of the run) lies in what the page has solved. Its lowest and highest plane belong to it as a whole"""
    return "z0" not in about or about["z0"] - 0.5 <= z <= about["z1"] + 0.5


def elsewhere(one, about):
    """The middle of a fibre (z y x in voxels of the run) if all points that somebody has set lie above or below what the page has solved, else
    nothing. Beyond these points VC3D goes on by itself for some millimetres; the page does not count that either"""
    one = one or {}
    of = one.get("coordinates") or {}
    points = [q["position"] if isinstance(q, dict) else q for q in one.get("control_points") or one.get("line_points") or ()]
    if not points or "z0" not in about or (of.get("volume_uuid") or about.get("volume")) != (about.get("volume") or of.get("volume_uuid")):
        return None  # or it was traced in another scan
    per = (one.get("voxel_size_um") or about["um"] / float(of.get("scale_factor") or 1)) / about["unit"]
    if any(within((q[2] + 0.5) * per - 0.5, about) for q in points):
        return None
    return [(v + 0.5) * per - 0.5 for v in reversed(points[len(points) // 2])]


def more_parts():
    """Puts the parts of the list on the web under PAGES, once. Without the web those have to do that are written there"""
    global MORE
    if MORE:
        try:
            with urllib.request.urlopen(MORE, timeout=15) as r:
                for volume, parts in json.load(r).items():
                    PAGES.update({name: (volume, where, low, high) for name, low, high, where in parts})
            MORE = None
        except (OSError, http.client.HTTPException, ValueError) as e:
            if getattr(e, "code", 0) == 404:
                MORE = None
            else:  # it is asked for again the next time
                print(f"the list with all parts of the whole scrolls does not come: {why(e)}", flush=True)


def part_at(volume, z=None):
    """The name of the page for a volume. Of a scroll in several parts: the one that goes furthest around the plane z of the scan, without z
    around the middle. And the names of all"""
    own = {key: planes for key, (its, _, *planes) in PAGES.items() if its == scan_of(volume)[0]}
    parts = {key: planes for key, planes in own.items() if planes}
    if not parts:
        return next(iter(own), None), list(own)
    if z is None:
        z = (min(low for low, _ in parts.values()) + max(high for _, high in parts.values())) / 2
    return max(parts, key=lambda key: min(z - parts[key][0], parts[key][1] - z)), list(own)


def once_there(place=None):
    """The VC3D that is running with a bridge. If there is none, says how to start one, and waits for it"""
    told = False
    while True:
        try:
            return Bridge(place)
        except Nobody:
            if not told:
                how = '& "C:\\...\\VC3D.exe" --agent-bridge     (in PowerShell)' if WINDOWS else "open -a VC3D --args --agent-bridge" if sys.platform == "darwin" else "./VC3D-...-linux-x86_64.AppImage VC3D --agent-bridge"
                print(f"No VC3D with a bridge is running yet. Start it like this, and this goes on by itself (if it is open without --agent-bridge, close it first):\n  {how}", flush=True)
            told = True
            time.sleep(1)


def page_for(name, bridge):
    """The address of a page (or its folder): the one with this name, or the one for the volume that is open in VC3D, at its focus point if
    the scroll has several parts. Waits for such a volume"""
    if name not in PAGES and not os.path.exists(name or " "):
        more_parts()
    if name:
        return PAGES[name][1] if name in PAGES else name
    told = ""
    while True:
        state = bridge.ask("state.get")
        volume, focus = (state.get("volume") or {}).get("id"), (state.get("focusPoi") or {}).get("position")
        _, ours, m = frame_of(state)
        focus = focus and dict(zip("xyz", through(inverse(m), [focus[k] for k in "xyz"])))
        best, own = part_at(ours, focus and focus["z"])
        if best:
            parts = sorted(PAGES[key][2:] for key in own if PAGES[key][2:])
            if len(PAGES[best]) > 2 and len(parts) > 1:
                low, high = PAGES[best][2:]
                print(f"this scroll is ready in {len(parts)} parts, planes {parts[0][0]:,} to {max(q[1] for q in parts):,} of scan {PAGES[best][0]}. This one is planes {low:,} to {high:,}" + ", at the focus point" * bool(focus and low <= focus["z"] <= high) + ". Click or trace in another one, and it is loaded", flush=True)
            return PAGES[best][1]
        if volume != told and volume in NOT_YET:
            scroll, better = NOT_YET[volume]
            print(f"VC3D has the volume {volume} of {scroll} open, and TurnLinks cannot find its places in that one yet. Open {better} instead, and this goes on by itself", flush=True)
        elif volume != told:
            has = f"VC3D has the volume {volume} open, and there is no page for it" if volume else "No volume is open in VC3D"
            print(f"{has}. As soon as you open one of these, this goes on:", *known(), sep="\n", flush=True)
        told = volume
        time.sleep(1)


def known():
    """A line for every volume that has a page: the scroll, and in how many parts, or the names of its pages"""
    out = []
    for volume in dict.fromkeys(its for its, *_ in PAGES.values()):
        own = {key: planes for key, (its, _, *planes) in PAGES.items() if its == volume}
        parts = [planes for planes in own.values() if planes]
        whole = f", {len(parts)} parts, planes {min(q[0] for q in parts):,} to {max(q[1] for q in parts):,}" if parts else ""
        out.append(f"  {volume}  {', '.join(key for key, planes in own.items() if not planes) or next(iter(own)).rsplit('_z', 1)[0]}{whole}")
    return out


def left_it(some):
    """What to say of a fibre that has left the sheet which is shown, and what goes behind the name of that surface; else nothing. some:
    the points that somebody has set on it, as far as the surface shows their side of the core (leaves() in tl_live.py)"""
    off = [q for q in some if q["off"] and q["mm"] > ASIDE]
    if not off:
        return "", ""
    one = max(off, key=lambda q: q["mm"])
    place = f"({', '.join(map(str, one['at']))})"
    where = f"{one['mm']:.1f} mm beside this sheet, "
    where += "where no sheet was detected: perhaps the trace has crossed layers there" if one["winding"] is None else f"on winding {one['winding']} by the numbers: the trace has crossed layers there, or the numbers are wrong"
    if len(off) == 1:
        return f". Point {one['point']} of the fibre {place} lies {where}", f", point {one['point']} lies {one['mm']:.1f} mm beside"
    return f". {len(off)} of {len(some)} points of the fibre do not lie on this sheet. The furthest is point {one['point']} {place}: {where}", f", {len(off)} points lie up to {one['mm']:.1f} mm beside"


def follow(address, place=None, wide=60.0, high=12.0, flat=True, folder=None, dots=False, next_=0, seconds=0.4):
    """Shows in VC3D the sheet of whatever comes in, and the one at its focus point, until the session ends. dots: the sheet as points
    across a new fibre, too. next_: so many of the most doubtful places as points"""
    live, bridge = address if isinstance(address, Page) else Session(address), Bridge(place)
    points = bool(dots or next_)
    desk, turn, told, again, left = Desk(bridge, live.about, folder, points=points), live.ask("news")["turn"], None, 0, ""
    hints = set()
    focus = away = project = beyond = came_in = None  # beyond: the middle of a fibre in another part of the scroll, and its name
    store, me = fibres_from(bridge)
    hand = Hand(live, store, me) if live.about.get("watch") in (None, "vc3d") else None
    say = lambda text: print("  VC3D: " + text, flush=True)
    with contextlib.suppress(Trouble, OSError):  # where the focus point is now: every click from here on counts
        desk.look(), desk.moved()
    more = f". It was started last; {bridge.others} more with a bridge are open (--bridge)" if bridge.others else ""
    say(f"version {bridge.about['version']} answers{more}. Save a fibre or a link there, or press Ctrl and click on a sheet in a slice")
    try:
        while True:
            time.sleep(seconds)
            try:
                if isinstance(live, Page) and live.met != live.which:  # the page has been loaded again, perhaps with another part than before
                    live.meet()
                whole = hand and (hand.stamp is None or getattr(live, "fresh", False))  # all fibres of the project come in at once
                if hand and desk:
                    hand.frame = desk.open, desk.matrix
                one = hand.over() if hand else None
                if middle := elsewhere(one, live.about):  # the page has nothing to say of it
                    beyond = middle, str(one.get("filename")).removesuffix(".json")
                news = live.ask("news")
                came_in = news["turn"] if whole else came_in
            except Trouble as e:
                if str(e) != told:
                    say(str(e))
                told, away = str(e), away or isinstance(e, Gone)
                continue
            except OSError:
                return  # the session has ended
            if away:
                away = say("the page is there again")
            if not desk:
                if time.time() > again:
                    again = time.time() + 2
                    with contextlib.suppress(Trouble, OSError):
                        desk, told = Desk(Bridge(), live.about, folder, project, points), None
                        say("it is open again")
                continue
            try:
                trouble = desk.look()
                if trouble and trouble != told:
                    say(trouble)
                if (hint := desk.unplaced()) and hint not in hints:
                    hints.add(say(hint) or hint)
                told, new = trouble, news["turn"] != turn
                if trouble or news.get("left"):
                    continue
                turn = news["turn"]
                places = live.ask("doubts") if next_ and not desk.places else None  # they are found in the first seconds
                if places is not None:
                    desk.points(NEXT, [desk.scan(q[:3]) for q in places[:next_]])
                    desk.places = True
                    say(f"{len(places[:next_])} places where a fibre helps most are in the list of points, the first one first: {NEXT[0]}")
                focus, last, what = desk.moved() or focus, news.get("last") if new and news.get("came") else None, ""
                if last and not mine(last["name"], me):  # his view does not jump when somebody else saves something
                    say(f"{last['name'].removesuffix('.json')}, by another annotator: {news['changed']:,} pieces of sheet have another number")
                    last = None
                if last and (focus or beyond) and news["turn"] == came_in:  # what was there before does not come before a click
                    last = None
                if last:  # and what has been clicked meanwhile the next time
                    at, name = news.get("at") or last["at"], last["name"].removesuffix(".json")
                    what = f" after {name}: {news['changed']:,} pieces of sheet have another number"
                    if news["turn"] == came_in:
                        what = f" at {name}. All fibres together: {news['changed']:,} pieces of sheet have another number here"
                elif beyond:
                    (at, name), beyond = beyond, None
                    what = f" at {name}"
                elif focus:
                    (at, name), focus = (focus, "focus"), None
                else:
                    continue
                t, best, outside = time.time(), None, not within(at[0], live.about)
                if outside:  # perhaps another part of the scroll has it. The page itself would look for a sheet a little further up or down
                    more_parts()
                    z = desk.scan(at, open_=False)[2]
                    best = next((part_at(q[0], z)[0] for q in PAGES.values() if q[0] in str(live.about.get("volume"))), None)
                    if not (best and PAGES[best][2:] and PAGES[best][2] <= z <= PAGES[best][3] and PAGES[best][1] != getattr(live, "where", None)):
                        best = None
                try:
                    if best and isinstance(live, Page):
                        say("this place lies in another part, planes {:,} to {:,}. It is loaded now, and the fibres come in again".format(*PAGES[best][2:]))
                        live.turn_to(PAGES[best][1])
                        hand.over()
                        news, desk.places = live.ask("news"), None
                        came_in = news["turn"]
                        if str((news.get("last") or {}).get("name")).removesuffix(".json") != name:
                            turn = news["turn"]  # none of them is news: what counts is this place
                            focus, beyond = (at, beyond) if name == "focus" else (focus, (at, name))
                        continue
                    sheet = live.ask("sheet", dict(point=at, wide=wide, high=high, cuts=last.get("cuts", ()) if dots and last else (), fibre=last["name"] if last else None, points=last.get("points", ()) if last else ()))
                except Gone:  # this place is shown as soon as the page is there again
                    focus, beyond = (focus or at, beyond) if name == "focus" else (focus, beyond or (at, name))
                    raise
                except OSError as e:
                    say(f"the session has not made the sheet: {e}")
                    continue
                made = time.time() - t
                if not sheet:
                    why = "this place is above or below what has been solved" if outside else "no sheet, or too little of one, at this place"
                    if best:
                        why += f" here. Another part has it: --page {best}"
                    say(why + "; the one before stays" * bool(desk.same))
                    continue
                far = sheet.get("aside") or 0  # where a number lies on two sheets, the surface can follow only one. A page from before 30 December 2026 does not say how far
                apart = sheet.get("apart") or 0  # so far away it would run without this place, with most of the pieces
                for q in sheet.get("leaves") or ():
                    q["at"] = [round(v) for v in through(desk.matrix, q["at"])]
                more, note = left_it(sheet.get("leaves") or ())  # now is the best moment to look at a trace again
                if not more and far > ASIDE:
                    note = f", {far:.1f} mm beside"
                    more = f". It misses this place by {far:.1f} mm, because the numbers do not fit together here: look for a fold, or a wrong winding number"
                elif not more and apart > ASIDE:
                    more = f". Most pieces of sheet with this number lie {apart:.1f} mm beside this place: a fold, or a wrong winding number"
                desk.show(f"winding {sheet['winding_shown']} {name}", sheet.pop("files"), at, flat, note)
                say(f"winding {sheet['winding_shown']}, {sheet['area_cm2']:.0f} cm2 of it{what} (surface {made:.1f} s, VC3D {time.time() - t - made:.1f} s){more}")
                if dots and last:
                    desk.points(DOTS, [[round(v, 2) for v in through(desk.matrix, p)] for p in sheet["across"]])
            except Closed as e:
                say(f"{e}. When it is open again, this goes on")
                left, project, desk = desk.undo(), desk.project, None
            except Trouble as e:
                if str(e) != told:
                    say(str(e))
                told, away = str(e), away or isinstance(e, Gone)
    finally:
        try:
            left = desk.end() if desk else left
        except Closed:
            left = desk.undo()
        except (Trouble, OSError, sqlite3.Error) as e:
            left = f"not everything could be put back: {e}"
        if left:
            say(left)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", default="http://127.0.0.1:8770", help="address of the live session (default: %(default)s)")
    ap.add_argument("--page", nargs="?", const="", metavar="WHERE", help=f"solve in the browser instead of a live session, with the page for the volume that is open in VC3D. WHERE: the name of a page ({', '.join(PAGES)}), or the folder, the zip file or the address of another one made with web/export_live.py --whole")
    ap.add_argument("--bridge", help="name or path of VC3D's socket (default: the VC3D that was started last)")
    ap.add_argument("--wide", type=float, default=60, help="mm of the sheet to either side of the place (default: 60)")
    ap.add_argument("--high", type=float, default=12, help="mm above and below it (default: 12)")
    ap.add_argument("--lines", action="store_true", help="draw the sheets in the slices only, and leave the flat view as it is")
    ap.add_argument("--dots", action="store_true", help="show the sheet also as points across the new fibre, in the tab where fibres are traced")
    ap.add_argument("--next", type=int, default=0, metavar="N", help="put the N most doubtful places into VC3D's list of points: there a fibre helps most")
    ap.add_argument("--folder", help="for the store turnlinks.vcobj (default: beside the project)")
    ap.add_argument("--check", action="store_true", help="say whether VC3D answers, and what it has open")
    ap.add_argument("--undo", action="store_true", help="take out of the open project what a session that was killed has left there")
    a = ap.parse_args()
    try:
        if a.check:
            bridge = Bridge(a.bridge)
            state = bridge.ask("state.get")
            print(f"VC3D {bridge.about['version']} answers (process {bridge.about['pid']})")
            print("project:", (state.get("project") or {}).get("path"))
            print("volume: ", (state.get("volume") or {}).get("id"))
            if state.get("project"):
                store, me = fibres_from(bridge)
                print("fibres: ", store + f" (shared: sheets are shown for the fibres of {me})" * bool(me))
            return
        if a.undo:
            desk = Desk(Bridge(a.bridge), dict(unit=1.0), a.folder, points=True)
            why = desk.look()
            if not why and not desk.store:
                desk.begin()
            print(why or desk.end() or "the project is as it was before. Only our store is still in its list of stores, empty")
            return
        bridge = once_there(a.bridge)
        page = a.live if a.page is None else Page(page_for(a.page, bridge))
        bridge.line.close()  # follow() opens one of its own
        follow(page, a.bridge, a.wide, a.high, not a.lines, a.folder, a.dots, a.next)
    except Trouble as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
