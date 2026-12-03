"""Measure the same settled cue on two short touch viewports; argument is evidence name."""
import json
import os
import sys
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
label = sys.argv[1] if len(sys.argv) > 1 else "current"
class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1",0), partial(Silent, directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
result = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN","/usr/bin/chromium"),args=["--no-sandbox"])
    for width,height in [(390,770),(360,640)]:
        page = browser.new_page(viewport={"width":width,"height":height},is_mobile=True,has_touch=True,reduced_motion="reduce")
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.evaluate("document.fonts.ready")
        for _ in range(4): page.locator("#next").tap()
        page.wait_for_timeout(300)
        box = {sel: page.locator(sel).bounding_box() for sel in ["#board","#gloss","#next","#note"]}
        assert "".join(page.locator(".flap").all_text_contents()) == "I KEPT"
        assert page.locator("#gloss").inner_text() == "我留了"
        gap = box["#gloss"]["y"]-box["#board"]["y"]-box["#board"]["height"]
        bottom = max(item["y"]+item["height"] for item in box.values())
        result.append({"viewport":[width,height],"frame":page.locator("#num").inner_text(),"board_to_gloss_px":round(gap,1),"board_gloss_note_next_bottom_px":round(bottom,1),"all_visible":bottom<=height,"scrollY":page.evaluate("window.scrollY")})
        page.screenshot(path=root/"evidence"/f"short-{label}-{width}.png")
        page.close()
    browser.close()
print(json.dumps(result,indent=2,ensure_ascii=False))
