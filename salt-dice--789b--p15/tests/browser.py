"""Open the native page in Chromium. Verify a voyage by clicking UI controls."""
import json
import threading
import re
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import os
import shutil
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect, Error as BrowserError

root = Path(__file__).resolve().parents[1]
dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="salt-browser-"))
dest.mkdir(parents=True, exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

try:
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(root)))
except PermissionError:
    server = None
if server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"


def open_app(page):
    try:
        if not server:
            raise PermissionError("loopback disabled")
        page.goto(url,wait_until="domcontentloaded",timeout=3500)
        page.locator("#regions button").first.wait_for(timeout=1500)
        return "HTTP"
    except Exception:
        # Some managed Chromium instances prohibit navigation to loopback.
        # In that setting only, use a fresh blank tab and load the same sources.
        html = re.sub(r'<script src="[^"]+"></script>', '', (root/'index.html').read_text())
        html = html.replace('<link rel="stylesheet" href="style.css">', '<style>'+(root/'style.css').read_text()+'</style>')
        page.set_content(html)
        for file in ("game.js","art.js","app.js"):
            page.add_script_tag(content=(root/file).read_text())
        return "in-memory"

with sync_playwright() as p:
    executable = os.environ.get("CHROMIUM")
    def launch():
        args=["--disable-crashpad-for-testing"]
        if executable:
            return p.chromium.launch(executable_path=executable,args=args)
        try:
            return p.chromium.launch(args=args)
        except BrowserError as e:
            if "Executable doesn't exist" not in str(e):
                raise
            system=shutil.which("chromium") or shutil.which("chromium-browser")
            if not system:
                raise
            return p.chromium.launch(executable_path=system,args=args)
    try:
        browser = launch()
    except BrowserError as e:
        if "Operation not permitted" not in str(e):
            raise
        print("Browser checks unavailable: operating system denied Chromium sockets.")
        sys.exit(77)
    desktop = browser.new_context(viewport={"width": 1250, "height": 850}, accept_downloads=True)
    page = desktop.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    transport=open_app(page)
    page.locator("#regions button").nth(1).click()
    page.locator("#draw").click()
    page.locator("#draw").click()
    assert page.locator("#load").inner_text().startswith("12")
    assert "3 / 10" in page.locator("#risk").inner_text()
    assert "塌陷 3/10" in page.locator("#regions button").nth(1).inner_text()
    page.screenshot(path=dest/"desktop.png")
    page.locator("#forecast summary").click()
    assert all(n in page.locator("#outlook").inner_text() for n in ("12.00","9.90","13.50"))
    page.screenshot(path=dest/"forecast.png")
    page.locator("#forecast summary").click()
    page.locator("#bank").click()
    assert page.locator("#score").inner_text() == "12"
    if transport=="HTTP":
        expected_snapshot=page.evaluate('localStorage.getItem("salt-survey/v1")')
        page.reload()
        assert page.locator("#score").inner_text() == "12"
        assert page.locator("#shift").inner_text()=="第 02 / 04 班"
        assert page.locator("#risk").inner_text().startswith("3 / 10")
        assert page.evaluate('localStorage.getItem("salt-survey/v1")')==expected_snapshot
    page.locator("#regions button").nth(2).click()
    page.locator("#sieve").click()
    assert "筛料拦下塌陷" in page.locator("#notice").inner_text()
    assert "3 / 11" in page.locator("#risk").inner_text()
    page.locator("#draw").click()
    page.locator("#draw").click()
    page.locator("#bank").click()
    page.locator("#draw").click()  # fault with empty load
    page.locator("#regions button").nth(0).click()
    page.locator("#draw").click()
    page.locator("#bank").click()
    assert page.locator("#end h2").inner_text() == "合同达成"
    assert page.locator("#score").inner_text() == "25"
    page.screenshot(path=dest/"ending.png")
    page.locator("#settings").click()
    with page.expect_download() as wait:
        page.locator("#export").click()
    wait.value.save_as(dest/"voyage.json")
    page.locator("#close").click()
    # Import on a fresh origin storage context, traverse all steps, rewind,
    # exit playback and verify the separate local voyage was not replaced.
    phone = browser.new_context(viewport={"width":390,"height":844}, is_mobile=True,
                                device_scale_factor=1, has_touch=True)
    q = phone.new_page()
    q.on("pageerror", lambda e: errors.append(str(e)))
    open_app(q)
    q.locator("#regions button").nth(1).tap()
    q.locator("#draw").tap()
    q.locator("#draw").tap()
    assert q.evaluate("document.documentElement.scrollWidth === innerWidth")
    q.screenshot(path=dest/"mobile.png")
    q.locator("#settings").tap()
    q.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"bogus"}'})
    expect(q.locator("#dlgErr")).to_contain_text("无效")
    for malformed in ({"mode":["gale"]},{}):
        q.locator("#close").tap()
        q.locator("#settings").tap()
        invalid = {"format":"salt-expedition/1","seed":"A","actions":["draw"],**malformed}
        q.locator("#file").set_input_files({"name":"bad-mode.json","mimeType":"application/json","buffer":json.dumps(invalid).encode()})
        expect(q.locator("#dlgErr")).to_contain_text("无效")
    q.locator("#file").set_input_files(str(dest/"voyage.json"))
    q.locator("#reviewNav").wait_for()
    data=json.loads((dest/"voyage.json").read_text())
    for _ in data["actions"]:
        q.locator("#next").tap()
    assert q.locator("#end h2").inner_text() == "合同达成"
    assert q.locator("#score").inner_text() == "25"
    q.locator("#prev").tap()
    assert q.locator("#end").is_hidden()
    q.locator("#exitReplay").tap()
    assert q.locator("#load").inner_text().startswith("12")
    q.locator("#settings").tap()
    q.locator("#watch").tap()
    q.locator("#next").tap()
    q.locator("#next").tap()
    q.locator("#continueReplay").tap()
    q.locator("#confirmResume").tap()
    assert q.locator("#load").inner_text().startswith("6")
    q.locator("#bank").tap()
    assert q.locator("#score").inner_text()=="6"
    if transport == "HTTP":
        # Corrupt autosaves pass through the same strict decoder as file imports.
        for badmode in ({"mode":["gale"]}, {}):
            corrupt = {"format":"salt-expedition/1","seed":"A","actions":["draw"],**badmode}
            page.evaluate('(d) => localStorage.setItem("salt-survey/v1",JSON.stringify(d))',corrupt)
            page.reload()
            assert page.locator("#score").inner_text()=="0"
            assert "未能读取" in page.locator("#storage").inner_text()
    print(json.dumps({"transport":transport,"native_storage_reload":transport=="HTTP","malformed_storage_cases":2 if transport=="HTTP" else 0,"branch_and_bank":6,"chromium":browser.version,"desktop":"1250×850","mobile":"390×844","exported_actions":len(data["actions"]),
                      "final":25,"quota":22,"shifts":4,"replay_last":25,"errors":errors},ensure_ascii=False))
    assert not errors
    if os.environ.get("SALT_REQUIRE_BROWSER")=="1":
        assert transport=="HTTP", "full acceptance needs an accessible HTTP origin for native storage"
    browser.close()
