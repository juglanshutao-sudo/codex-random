"""Regression for local same-origin tabs. Usage: python browser-storage.py <project dir>."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sys
import threading

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


root = Path(sys.argv[1]).resolve()
key = "lantern-press.play.v1"
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as pw:
        launch = {"args": ["--disable-dev-shm-usage", "--no-sandbox"]}
        if os.environ.get("CHROMIUM"):
            launch["executable_path"] = os.environ["CHROMIUM"]
        browser = pw.chromium.launch(**launch)
        context = browser.new_context()
        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url) else route.abort())

        def new():
            p = context.new_page()
            p.goto(url)
            p.locator("#hint").wait_for()
            return p

        def state(p):
            return p.evaluate("(k) => JSON.parse(localStorage.getItem(k))", key)

        a, b = new(), new()
        old_cell = a.locator(".cell").nth(1)
        old_cell.focus()
        old_cell.press("Space")
        assert old_cell.get_attribute("data-v") == "1"
        b.keyboard.press("2")
        c = new()
        assert c.locator(".cell").nth(1).get_attribute("data-v") == "1", "stale tool selection erased newer paint"
        assert state(c)["tool"] == 2 and len(state(c)["records"][0]["history"]) == 1
        c.keyboard.press("Control+z")
        c.reload()
        assert c.locator(".cell").nth(1).get_attribute("data-v") == "-1"

        a.reload()
        b.reload()
        art = a.evaluate("LanternBook[0].rows.join('')")
        for ink in (1, 2):
            a.locator(f'[data-tool="{ink}"]').click()
            for i, x in enumerate(art):
                cell = a.locator(".cell").nth(i)
                if x == str(ink) and cell.get_attribute("data-v") != x:
                    cell.click()
        assert a.locator("#album-count").inner_text() == "1/4"
        a.locator('dialog [data-go="1"]').click()
        exact = state(a)["records"][0]
        assert exact["collected"] and len(exact["history"]) == 17
        b.locator('[data-tool="0"]').click()
        c.reload()
        assert c.locator("#album-count").inner_text() == "1/4"
        assert state(c)["active"] == 1 and state(c)["records"][0] == exact
        c.locator("#album").click()
        c.locator('[data-go="0"]').click()
        c.locator('[data-action="replay"]').click()
        c.locator('[data-action="reset"]').click()
        c.reload()
        assert state(c)["records"][0]["collected"]
        assert state(c)["records"][0]["board"].count(-1) == 23
        assert state(c)["records"][0]["history"] == []
        print("PASS real Chromium: stale keyboard and pointer preference changes preserve newer board, undo, album and next plate; intentional reprint retains collection")
        browser.close()
finally:
    server.shutdown()
