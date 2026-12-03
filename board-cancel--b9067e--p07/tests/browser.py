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

    # Independent review counterexample. Read the preview and reopened decision.
    action("record").last.click()
    action("edit").click()
    assert action("review").is_disabled()
    page.locator('.slot[data-team="A"][data-i="0"]').click()
    page.locator('[data-action=replace][data-value=zero]').click()
    page.reload()
    action("review").click()
    modal = page.locator("#modal-body")
    assert "洞内 → 无分" in modal.inner_text()
    assert all("开投 A 队 → B 队" in modal.locator(".impact").nth(i).inner_text() for i in (1,2))
    assert "9 ∶ 6" in modal.inner_text()
    page.screenshot(path=str(ROOT/"demo/screens"/f"v2-preview-{width}.png"))
    action("commit").click()
    action("manage").click()
    with page.expect_download() as got:
        action("export").click()
    amended=json.loads(Path(got.value.path()).read_text())
    assert amended["game"]["audit"][0]["before"]["A"][0]=="hole"
    assert amended["game"]["audit"][0]["after"]["A"][0]=="zero"
    action("close").click()
    load(amended)
    page.reload()
    action("record").last.click()
    modal.locator("summary").first.click()
    assert all("开投 A 队 → B 队" in modal.locator(".impact").nth(i).inner_text() for i in (1,2))
    action("close").click()
    print(f"{width}px V2: two downstream openers, exact old/new bag and match score in preview and restored receipt; JSON export confirmed.")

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
    # Chronological court record in stable team identifiers, including parked play.
    action("manage").click()
    action("timeline").click()
    summaries=modal.locator(".revision-list > details > summary")
    assert summaries.count()==3
    assert "第 1 笔 · 第 2 回合" in summaries.nth(0).inner_text()
    assert "第 2 笔 · 第 2 回合" in summaries.nth(1).inner_text()
    summaries.nth(1).click()
    assert "暂停 → 终局" in modal.inner_text()
    page.screenshot(path=str(ROOT/"demo/screens"/f"v3-reinstated-{width}.png"))
    with page.expect_download() as got:
        action("report").click()
    report=Path(got.value.path()).read_text()
    assert "终局 → 暂停" in report and "暂停 → 终局" in report
    assert "第 2 笔 · 改判第 2 回合" in report and "原始封存袋位" in report
    assert "当前赛况　19 ∶ 0" in report
    if width==1280:
        (ROOT/"demo/decisions.txt").write_text(report)
    action("close").click()
    if width==1280:
        action("manage").click()
        with page.expect_download() as got:
            action("export").click()
        got.value.save_as(ROOT/"demo/decisions.json")
        action("close").click()

    # The old V1 format stored only an edit count. Receipt #1 must start at
    # the available evidence, while an uncommitted edit survives page reload.
    legacy=json.loads((ROOT/"demo/match.json").read_text())
    legacy["game"]["rounds"][0]["A"][0]="zero"
    legacy["game"]["rounds"][0]["edits"]=1
    load(legacy)
    action("record").last.click()
    assert "旧版记录有 1 次改判" in modal.inner_text()
    action("edit").click()
    page.locator('.slot[data-team="A"][data-i="0"]').click()
    page.locator('[data-action=replace][data-value=board]').click()
    page.reload()
    assert "改判第 1 回合" in page.locator("#editor-heading").inner_text()
    action("review").click()
    assert "无分 → 板上" in modal.inner_text()
    action("commit").click()
    page.reload()
    action("manage").click()
    action("timeline").click()
    assert "另有 1 次改判缺少过程" in modal.inner_text()
    with page.expect_download() as got:
        action("report").click()
    report=Path(got.value.path()).read_text()
    assert "最早可还原袋位　A [无分、洞内、板上、无分]" in report
    assert "现判袋位　A [板上、洞内、板上、无分]" in report
    assert "尚有未封存草稿" in report
    action("close").click()
    print(f"{width}px V3: chronological second amendment, final/parked/restored history, downloadable text, legacy edit provenance and resumed edit draft passed.")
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
