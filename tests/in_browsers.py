#!/usr/bin/env python3
"""The page that solves, in other browsers than Chrome: Firefox, WebKit, and Safari itself on a Mac.  Part of TurnLinks, MIT licence.

    python3 tests/in_browsers.py BROWSER [--page NAME] [--fibre FILE] [--pieces N] [--public ADDRESS] [--shot FILE.png]

BROWSER: chromium, firefox or webkit (from Playwright), chrome (the one that is installed), or safari (on a Mac, after "sudo safaridriver --enable").
The page is served as tl_vc3d.py --page serves it, and gets the questions that it gets for VC3D: what it holds, a fibre, and the sheet on which this
fibre lies. Checked is after how many pieces of sheet have got another number (--pieces), and that there is a sheet. --public: a page on the web, in
which somebody presses "Take in an example fibre" instead. The last line is a line of JSON with what came out, to compare the browsers."""

import argparse
import hashlib
import base64
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]
import tl_vc3d


class Browser:
    """One tab in a browser that nobody sees"""

    def __init__(self, name):
        self.name, self.errors = name, []
        if name == "safari":
            from selenium import webdriver

            self.driver = webdriver.Safari()
            self.driver.set_window_size(1280, 900)
            self.version = self.driver.capabilities.get("browserVersion")
        else:
            from playwright.sync_api import sync_playwright

            self.play = sync_playwright().start()
            kind = self.play.chromium if name == "chrome" else getattr(self.play, name)
            self.browser = kind.launch(channel="chrome") if name == "chrome" else kind.launch()
            self.version, self.tab = self.browser.version, self.browser.new_page(viewport=dict(width=1280, height=900))
            self.tab.on("pageerror", lambda e: self.errors.append(str(e)[:300]))
            self.tab.on("console", lambda m: m.type == "error" and self.errors.append("console: " + m.text[:300]))

    def open(self, address):
        self.driver.get(address) if self.name == "safari" else self.tab.goto(address, wait_until="commit")

    def ask(self, words):
        return self.driver.execute_script("return " + words) if self.name == "safari" else self.tab.evaluate(words)

    def press(self, what):
        self.driver.find_element("css selector", what).click() if self.name == "safari" else self.tab.click(what)

    def wait(self, seconds):
        time.sleep(seconds) if self.name == "safari" else self.tab.wait_for_timeout(1000 * seconds)

    def shot(self, file):
        self.driver.save_screenshot(file) if self.name == "safari" else self.tab.screenshot(path=file)

    def close(self):
        if self.name == "safari":
            self.driver.quit()
        else:
            self.browser.close()
            self.play.stop()


LINES = "[document.querySelector('#time').textContent, document.querySelector('#what').textContent.slice(0, 200), document.querySelector('#hint').textContent.slice(0, 300)]"


def public(a):
    """The page on the web, as somebody uses it who has no VC3D"""
    tab, begun, last, ready = Browser(a.browser), time.time(), None, None
    tab.open(a.public)
    while time.time() < begun + a.most:
        try:
            now = tab.ask(LINES)
        except Exception as e:  # not there yet
            now = [str(e)[:100], "", ""]
        if now != last:
            print(round(time.time() - begun, 1), now, flush=True)
        last = now
        if ready is None and now[0] == "Ready":
            ready = time.time() - begun
            tab.press("#try")
        elif ready is not None and "is in" in now[2]:
            break
        tab.wait(0.25)
    took = time.time() - begun
    tab.wait(2)
    if a.shot:
        tab.shot(a.shot)
    print("errors:", tab.errors, flush=True)
    tab.close()
    good = ready is not None and "is in" in last[2]
    print(json.dumps(dict(browser=a.browser, version=tab.version, good=good, ready=ready and round(ready, 1), fibre=round(took - (ready or 0), 1), errors=len(tab.errors))))
    return good


def solver(a):
    """The page as the solver for VC3D"""
    done, told, begun = threading.Event(), {}, time.time()

    def opened(address):
        def stay():
            try:
                tab = Browser(a.browser)
                told.update(version=tab.version)
                tab.open(address)
                while not done.is_set():
                    tab.wait(0.3)
                if a.shot:
                    tab.shot(a.shot)
                told.update(errors=tab.errors)
                tab.close()
            except Exception as e:
                told.update(trouble=str(e)[:500])
                print("the browser:", e, flush=True)
        threading.Thread(target=stay).start()

    tl_vc3d.webbrowser.open = opened
    page = tl_vc3d.Page(tl_vc3d.PAGES[a.page][1] if a.page in tl_vc3d.PAGES else a.page)
    ready = time.time() - begun
    with open(a.fibre, encoding="utf-8") as f:
        fibre = json.load(f)
    begun = time.time()
    r = page.ask("fibres", dict(fibres=[fibre], there=[fibre.get("uuid")]), seconds=900)
    solved, begun = time.time() - begun, time.time()
    last = r["last"] or {}
    s = page.ask("sheet", dict(point=last["at"], wide=60, high=12, cuts=last.get("cuts", ()), fibre=last["name"], points=last.get("points", ())), seconds=900)
    drawn = time.time() - begun
    done.set()
    while "errors" not in told and "trouble" not in told and time.time() < begun + 60:
        time.sleep(0.1)
    good = bool(s and s["area_cm2"] > 1) and (a.pieces is None or r["changed"] == a.pieces)
    print("errors:", told.get("errors"), flush=True)
    print(json.dumps(dict(browser=a.browser, version=told.get("version"), good=good, ready=round(ready, 1), solved=round(solved, 1), drawn=round(drawn, 1), changed=r["changed"], winding=s and s["winding_shown"], cm2=s and round(s["area_cm2"], 2),
        files={k: hashlib.sha256(base64.b64decode(v)).hexdigest()[:12] for k, v in sorted(s["files"].items())} if s else None, errors=len(told.get("errors") or []))))
    return good


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("browser")
    ap.add_argument("--page", default="pherc0358")
    ap.add_argument("--fibre", default=os.path.join(HERE, "..", "examples", "prize_fibres", "06_PHerc0358.json"))
    ap.add_argument("--pieces", type=int)
    ap.add_argument("--public")
    ap.add_argument("--most", type=float, default=240, help="seconds")
    ap.add_argument("--shot")
    a = ap.parse_args()
    sys.stdout.flush()
    os._exit(0 if (public if a.public else solver)(a) else 1)


if __name__ == "__main__":
    main()
