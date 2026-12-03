from pathlib import Path
import json, fitz
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
here = Path(__file__).resolve().parent
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=here))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox","--disable-dev-shm-usage"])
    pg = browser.new_page()
    pg.goto(f"http://127.0.0.1:{server.server_port}/probe.html")
    pg.keyboard.press("Tab")
    pg.keyboard.press("Enter")
    pg.wait_for_url("**/probe.html#b")
    forward = pg.url.split("#")[-1]
    pg.go_back()
    back = pg.url.endswith("probe.html")
    pg.pdf(path=str(here / "probe.pdf"), prefer_css_page_size=True, tagged=True)
    browser.close()
with fitz.open(here / "probe.pdf") as doc:
    rows = [[pg.get_text().strip(), pg.get_links()] for pg in doc]
    assert len(doc) == 2 and forward == "b" and back
    assert all(lnk[0]["kind"] in (1,4) for _,lnk in rows)
    assert "红线" in rows[1][0]
    print(json.dumps({"keyboard_target":forward,"back":back,"pages":rows},default=str,ensure_ascii=False,indent=2))
