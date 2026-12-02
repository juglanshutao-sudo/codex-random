"""Optional visual acceptance. python tests/browser_check.py OUTPUT_DIRECTORY."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True, parents=True)
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:"+str(server.server_port)+"/index.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 850}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    assert page.locator(".line").count() == 9
    page.locator(".line").nth(5).click()
    assert page.locator("#trace mark").is_visible()
    page.screenshot(path=OUT/"desktop.png", full_page=True)
    page.get_by_role("button", name="Compare", exact=True).click()
    assert page.locator(".line").count() == 18
    page.pdf(path=OUT/"nightfall.pdf", prefer_css_page_size=True, print_background=True)
    with page.expect_download() as downloading:
        page.get_by_role("button",name="Save text").click()
    path=downloading.value.path()
    assert Path(path).read_text() == (ROOT/"examples/nightfall.txt").read_text()
    page.locator("#name").fill("MARINA")
    page.get_by_role("button",name="Set the poem").click()
    assert page.locator(".line").count() == 12
    page.locator("#name").fill("ZX")
    page.get_by_role("button",name="Set the poem").click()
    assert "No path to Z at line 1" in page.locator("#pages").inner_text()
    page.locator("#name").fill("A4")
    page.get_by_role("button",name="Set the poem").click()
    assert "A–Z" in page.locator("#notice").inner_text()
    page.set_viewport_size({"width":390,"height":844})
    page.goto(url)
    page.screenshot(path=OUT/"mobile.png", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator(".line").first.click()
    assert page.locator("#trace mark").is_visible()
    assert not errors,errors
    print(json.dumps({"browser":browser.version,"desktop":[1280,850],"mobile":[390,844],
        "compared_lines":18,"second_spine_lines":12,"download_matches_cli":True,
        "narrow_document_overflow":False,"page_errors":errors}))
    browser.close()
