"""Check V1 import and live V2 synchronization in two copies of the game."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def site():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=Path(__file__).resolve().parents[1])) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()


with site() as url, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    ctx = browser.new_context()
    a, b = ctx.new_page(), ctx.new_page()
    a.goto(url)
    a.evaluate("localStorage.setItem('copyists-crossing-cfd2505b6a-solved-v1', JSON.stringify(['seal','deleted','seal']))")
    a.reload()
    b.goto(url)
    assert a.locator("#progress").inner_text() == "已结案 1 / 4"
    b.locator("#case").select_option("2")
    a.locator("#cp").select_option("A")
    a.locator("#dp").select_option("C")
    a.locator("#leaf").select_option("1")
    a.locator("#donor").select_option("B")
    a.locator("#submit").click()
    b.wait_for_function("document.getElementById('progress').textContent === '已结案 2 / 4'")
    assert b.locator("#case").input_value() == "2"
    print(json.dumps({"legacy_with_duplicate_and_unknown": "1/4", "live_after_submission": "2/4", "other_tab_still_reading": b.locator("#title").inner_text()}, ensure_ascii=False))
    browser.close()
