#!/usr/bin/env python3
"""Hands one file with fibres or marks to the page in the browser, which then follows it: whatever is saved into the file comes in
by itself.  Part of TurnLinks, MIT licence.

usage: python3 src/serve_marks.py FILE [--port 8765] [--page ADDRESS]

FILE is what VC3D writes with Fibers, Export, a single traced fibre, or a file of point collections. It need not exist yet. The
program prints the address of our page with ?marks=... in it. Open it in the browser on this computer; it stays open beside VC3D,
and exporting into the same file again is enough. Only programs on this computer can read it: the program listens nowhere else
(127.0.0.1), and tells the browser that just our pages and pages on this computer may ask for it. Ctrl + C ends it.
"""

import argparse
import os
import re
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SITE = "https://marttibot.github.io"
PAGES = (("PHerc0332", SITE + "/turnlinks-data/pherc0332/"), ("Scroll 1, 18 mm", SITE + "/turnlinks-data/scroll1_slab/"))
HERE = re.compile(r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?")


def allowed(origin, page=None):
    """May a page from there read the file?"""
    own = page and "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(page))
    return bool(origin) and (origin in (SITE, own) or bool(HERE.fullmatch(origin)))


class Marks(BaseHTTPRequestHandler):
    """One file, read anew for every question"""

    def answer(self, status, body=b"", kind="text/plain; charset=utf-8"):
        origin = self.headers.get("Origin")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Vary", "Origin")
        if allowed(origin, self.server.page):
            self.send_header("Access-Control-Allow-Origin", origin)
            if self.command == "OPTIONS":
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD")
                self.send_header("Access-Control-Allow-Headers", "Cache-Control, Pragma")
                self.send_header("Access-Control-Max-Age", "600")
                if self.headers.get("Access-Control-Request-Private-Network") == "true":  # older browsers ask for this before a page from the web may reach this computer; newer ones ask the person
                    self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):  # some other name that somebody has made to lead here
            return self.answer(403, b"only as 127.0.0.1 or localhost\n")
        if urllib.parse.unquote(self.path.partition("?")[0]) != "/" + os.path.basename(self.server.file):
            return self.answer(404, b"only one file is served here\n")
        try:
            with open(self.server.file, "rb") as f:
                return self.answer(200, f.read(), "application/json")
        except OSError:
            return self.answer(404, b"the file is not there yet\n")

    do_HEAD = do_GET

    def do_OPTIONS(self):
        self.answer(204)

    def log_message(self, *_):
        """The page asks once a second: nothing is said about it"""


def serve(file, port=8765, page=None):
    server = ThreadingHTTPServer(("127.0.0.1", port), Marks)
    server.file, server.page = os.path.abspath(file), page
    return server


def address(server, page):
    """The address of a page that follows the file"""
    marks = f"http://127.0.0.1:{server.server_address[1]}/{urllib.parse.quote(os.path.basename(server.file))}"
    start, mark, place = page.partition("#")
    return f"{start}{'&' if '?' in start else '?'}marks={urllib.parse.quote(marks, safe=':/')}{mark}{place}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--page", help="another page of web/export_live.py --whole that is to follow the file")
    a = ap.parse_args()
    if os.path.isdir(a.file):
        sys.exit(f"{a.file} is a folder. In VC3D, Fibers, Export writes all fibres into one file")
    try:
        server = serve(a.file, a.port, a.page)
    except OSError as e:
        sys.exit(f"port {a.port}: {e.strerror}. Another one: --port {a.port + 1}")
    there = "" if os.path.exists(a.file) else ", as soon as it is there"
    print(f"{a.file} is handed to the browser on this computer{there}. Open one of these pages and leave it open:\n")
    for name, page in [("Your page", a.page)] if a.page else PAGES:
        print(f"  {name}:\n  {address(server, page)}\n")
    print("Chrome and Edge ask once whether the page may reach your computer: allow it. Ctrl + C ends this program.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
