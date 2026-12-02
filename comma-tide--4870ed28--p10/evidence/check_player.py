"""Exercise the offline player in Chromium over a loopback HTTP server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT))) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser = p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width":390,"height":844})
    errors = []
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/",wait_until="domcontentloaded")
    page.set_default_timeout(7000)
    page.wait_for_selector("#jumps button")
    page.screenshot(path=str(ROOT/"evidence/player-mobile.png"),full_page=True)
    page.set_viewport_size({"width":1280,"height":900})
    page.screenshot(path=str(ROOT/"evidence/player-desktop.png"),full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    print("mobile and desktop rendered",flush=True)
    page.locator("#jumps button").nth(1).click()
    page.wait_for_function("!current.paused && current.currentTime>21",timeout=8000)
    print("second landing",page.locator("#cue").inner_text(),page.locator("#offset").inner_text())
    for name in ("drift","mooring","weft","comma-tide"):
        page.locator(f'[data-track="{name}"]').click()
        page.wait_for_function("!current.paused && current.currentTime>21",timeout=8000)
        print(name,round(page.evaluate("current.currentTime"),2),"s")
    page.locator("#play").click()
    assert page.evaluate("current.paused")
    assert page.evaluate("document.documentElement.scrollWidth <= 390")
    print("390px viewport: no overflow; pause works; page errors",errors)
    assert not errors
    browser.close()
