"""Exercise the real offline page with Chromium and reproduce both PNGs."""
import json
import os
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = "board-cancel.tournament.v1"


def scenario(browser, width, url):
    page = browser.new_page(viewport={"width": width, "height": 940 if width > 800 else 860})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    action = lambda name: page.locator(f'[data-action="{name}"]:visible')
    def pick(t, value):
        page.locator(f'[data-action="pick"][data-team="{t}"][data-value="{value}"]').click()
    def finish():
        action("review").click()
        action("commit").click()
    def load(data):
        action("manage").click()
        page.locator("#import-file").set_input_files({
            "name": "import.json", "mimeType": "application/json",
            "buffer": json.dumps(data).encode()
        })
        action("restore").click()
    assert action("review").is_disabled()
    action("manage").click()
    action("settings").click()
    page.select_option("[name=first]", "B")
    page.get_by_text("保存设置", exact=True).click()
    assert page.locator("#opening").inner_text()=="B 队开投"
    for v in ("hole", "hole", "board", "zero"):
        pick("A",v)
    for _ in range(4):
        pick("B","board")
    action("review").click()
    assert "各抵消 4 分" in page.locator("#modal-body").inner_text()
    action("commit").click()
    for t in "AB":
        for _ in range(4):
            pick(t,"board")
    finish()
    assert page.locator("#total-a").inner_text()=="3"
    assert page.locator("#opening").inner_text()=="A 队开投"
    pick("A","zero")
    action("record").last.click()
    action("edit").click()
    page.locator('.slot[data-team="A"][data-i="0"]').click()
    page.locator('[data-action=replace][data-value=zero]').click()
    finish()
    assert page.locator("#total-a").inner_text()=="0"
    assert page.locator("#opening").inner_text()=="B 队开投"
    page.reload()
    assert page.locator('.slot.filled').count()==1
    action("manage").click()
    with page.expect_download() as got:
        action("export").click()
    exported=json.loads(Path(got.value.path()).read_text())
    assert exported["game"]["rounds"][0]["edits"]==1
    page.locator("#import-file").set_input_files({
        "name":"broken.json","mimeType":"application/json","buffer":b'{"names":[]}'
    })
    page.get_by_text("无法导入备份",exact=True).wait_for()
    action("close").click()
    assert page.locator(".record").count()==2

    data=json.loads((ROOT/"demo/match.json").read_text())
    load(data)
    page.reload()
    pick("A","zero")
    pick("B","zero")
    assert page.locator("#total-a").inner_text()=="12"
    assert page.locator("#total-b").inner_text()=="6"
    page.locator("#editor-heading").focus()
    page.evaluate("window.scrollTo(0,0)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(ROOT/"demo/screens"/("desktop.png" if width>800 else "phone.png")), full_page=True)
    assert page.locator('.pick').first.bounding_box()["height"]>=44

    data["game"]["rounds"] = [
        {"A":["hole"]*4,"B":["zero"]*4},
        {"A":["hole","hole","board","board"],"B":["zero"]*4},
        {"A":["hole","hole","board","zero"],"B":["board"]*4}]
    data["draft"]={"A":[],"B":[]}
    load(data)
    assert "已完赛" in page.locator("#match-status").inner_text()
    assert page.locator("#total-a").inner_text()=="23"
    action("record").nth(1).click()
    action("edit").click()
    page.locator('.slot[data-team="A"][data-i="2"]').click()
    page.locator('[data-action=replace][data-value=hole]').click()
    finish()
    assert page.locator("#total-a").inner_text()=="22"
    assert "暂停" in action("record").first.inner_text()
    action("record").nth(1).click()
    action("edit").click()
    page.locator('.slot[data-team="A"][data-i="2"]').click()
    page.locator('[data-action=replace][data-value=zero]').click()
    finish()
    assert page.locator("#total-a").inner_text()=="22"
    assert "暂停" not in action("record").first.inner_text()
    action("record").first.click()
    action("edit").click()
    page.locator('.slot[data-team="A"][data-i="0"]').click()
    page.locator('[data-action=replace][data-value=zero]').click()
    finish()
    assert page.locator("#total-a").inner_text()=="19"
    assert "进行中" in page.locator("#match-status").inner_text()
    assert page.locator("#phase").inner_text()=="FRAME 04"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.matches(':focus-visible')")
    assert not errors, errors
    print(f"Chromium {width}px: eight-bag entry, review, tie, correction, draft reload, JSON round trip, malformed import, early finish, held frame, reactivation, reopening, focus, width and screenshot passed.")
    page.close()


if __name__=="__main__":
    class Static(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Static, directory=ROOT)) as server, sync_playwright() as p:
        Thread(target=server.serve_forever, daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/index.html"
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or shutil.which("chromium"),args=["--no-sandbox"])
        print("Chromium",browser.version)
        for width in [1280,390]:
            scenario(browser,width,url)
        browser.close()
        server.shutdown()
