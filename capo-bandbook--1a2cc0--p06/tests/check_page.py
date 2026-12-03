"""Optional developer check; requires Python Playwright and a Chromium executable."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import argparse
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--images", type=Path)
p.add_argument("--book", type=Path, default=ROOT/"demo/rehearsal/rehearsal.html")
args = p.parse_args()
class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SilentHandler, directory=args.book.resolve().parent))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1060, "height":820})
    page.goto(f"http://127.0.0.1:{server.server_port}/{args.book.name}")
    page.select_option("#view", "guitar")
    assert page.locator("#concert").is_hidden() and page.locator("#guitar").is_visible()
    if args.images:
        args.images.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=args.images/"desktop.png")
    page.set_viewport_size({"width":360,"height":740})
    page.select_option("#view", "concert")
    page.focus("#view")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.tagName") == "BUTTON"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if args.images:
        page.screenshot(path=args.images/"mobile.png")
    page.emulate_media(media="print")
    assert page.locator("nav").is_hidden() and page.locator("#concert").is_visible() and page.locator("#guitar").is_hidden()
    print("PASS 1060px guitar filter and 360px concert filter; no horizontal overflow")
    print("PASS keyboard focus reaches Print; print media respects selected part and hides controls")
    browser.close()
server.shutdown()
server.server_close()
