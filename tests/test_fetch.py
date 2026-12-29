#!/usr/bin/env python3
"""tl_pack.py fetch: a download goes on where it was, after a connection that crawls or breaks off.  Part of TurnLinks, MIT licence."""

import http.server
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/src")
import tl_pack

DATA = os.urandom(3_000_000)
asked = []


class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        """/crawl: the first connection hardly moves. /break: the first two end in the middle. /whole: does not know Range. /gone: 404"""
        way = self.path.split("/")[1]
        begin = int(self.headers.get("Range", "bytes=0-")[6:-1]) if way != "whole" else 0
        asked.append((way, begin))
        many = sum(w == way for w, _ in asked)
        self.send_response(404 if way == "gone" else 206 if begin else 200)
        self.send_header("Content-Length", str(len(DATA) - begin))
        self.end_headers()
        if way == "gone":
            return
        try:
            if many <= 2 and way in ("break", "whole"):
                self.wfile.write(DATA[begin : begin + 700_000])
            elif many == 1 and way == "crawl":
                for i in range(200):
                    self.wfile.write(DATA[i * 1000 : (i + 1) * 1000])
                    time.sleep(0.02)
            else:
                self.wfile.write(DATA[begin:])
        except OSError:
            pass


failed, tl_pack.SLOW = 0, (0.5, 1e6)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
threading.Thread(target=server.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory() as folder:
    for way, begins in (("crawl", 2), ("break", 3), ("whole", 3)):
        with open(tl_pack.fetch(f"http://127.0.0.1:{server.server_port}/{way}/file.zip", folder), "rb") as f:
            ok = f.read() == DATA
        at = [b for w, b in asked if w == way]
        ok = ok and len(at) == begins and (way == "whole" or 0 < at[1] < len(DATA))
        print(f"{'ok  ' if ok else 'FAIL'}  {way}: the whole file, asked for from byte {', '.join(map(str, at))}")
        failed += not ok
    try:
        tl_pack.fetch(f"http://127.0.0.1:{server.server_port}/gone/file.zip", folder)
        print("FAIL  a file that is not there")
        failed += 1
    except SystemExit as e:
        print(f"ok    a file that is not there: {str(e)[-20:]}")
print("fetch:", "FAILED" if failed else "ok")
sys.exit(bool(failed))
