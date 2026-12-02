"""Run from any cwd. Optional: CHROMIUM points to a local Chromium binary."""
import json
import os
import shutil
from pathlib import Path
from threading import Thread
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = root / "evidence"
routes = json.loads((out / "v0-routes.json").read_text())
prefix = os.environ.get("EVIDENCE_PREFIX", "current")
class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0),partial(QuietFiles,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as p:
    chromium = os.environ.get("CHROMIUM") or shutil.which("chromium")
    browser = p.chromium.launch(executable_path=chromium, args=["--no-sandbox", "--disable-dev-shm-usage"])
    for viewport in [(1240,830),(390,844)]:
        mobile = viewport[0]<600
        page=browser.new_page(viewport={"width":viewport[0],"height":viewport[1]},has_touch=mobile)
        errors=[]
        page.on("pageerror",lambda exc:errors.append(str(exc)))
        page.goto(url)
        page.evaluate("document.fonts.ready")
        page.locator("#actions button").nth(3).click()
        page.screenshot(path=out/f"{prefix}-{'mobile' if mobile else 'desktop'}.png",full_page=True)
        assert page.locator("#actions button").nth(3).get_attribute("aria-pressed")=="true"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_text("飞行规则",exact=True).click()
        assert page.locator("#rules").is_visible()
        page.locator("#rulesBtn").click()
        for i,row in enumerate(routes):
            page.locator("#atlas button").nth(i).click()
            for turn,action in enumerate(row["witness"]):
                page.locator("#actions button").nth(action).click()
                page.locator("#advance").press("Enter")
                if i==0 and turn==1:
                    before=page.locator("#tally").inner_text(),page.locator("#stock").inner_text()
                    page.reload()
                    assert before==(page.locator("#tally").inner_text(),page.locator("#stock").inner_text())
                    page.locator("#undo").click()
                    page.locator("#actions button").nth(action).click()
                    page.locator("#advance").click()
            assert page.locator("#outcome").inner_text()=="本关归巢成功"
            assert page.locator("#tally").inner_text().startswith(str(row["best"]))
        with page.expect_download() as d:
            page.locator("#export").click()
        content=Path(d.value.path()).read_text()
        assert "归巢 9 / 目标 8" in content
        page.locator("#next").click()
        for _ in routes[2]["winds"]: page.locator("#advance").click()
        assert page.locator("#outcome").inner_text()=="未达归巢目标"
        assert not errors,errors
        print(viewport,"three perfect finishes, loss, keyboard, undo, reload, log download, width and error checks passed")
        page.close()
    browser.close()

server.shutdown()
