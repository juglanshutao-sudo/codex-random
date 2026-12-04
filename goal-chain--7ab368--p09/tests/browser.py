"""Endline offline operation checks. Use --capture only to refresh screenshots."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

from navigation_tabs import run as verify_navigation

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run(capture=False):
    http = ThreadingHTTPServer(("127.0.0.1", 0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=http.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{http.server_port}/"
    results = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            for width,height in [(1280,840),(390,844)]:
                ctx = browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,has_touch=width<500)
                page = ctx.new_page()
                errors = []
                page.on("pageerror",lambda exc:errors.append(str(exc)))
                page.goto(url);page.locator("#grid button").first.wait_for()
                cell=lambda c:page.locator(f'[data-cell="{c}"]')
                click=lambda c:cell(c).click()
                status=lambda:page.locator("#status").inner_text()
                assert "可跳落点" in cell("F2").get_attribute("aria-label")
                click("D3");assert "桥子" in status()
                click("B6");assert "攻势结束" in status();page.click("#undo")
                click("F2");assert "空格" in cell("E3").get_attribute("aria-label")
                page.reload();assert "球" in cell("F2").get_attribute("aria-label")
                click("F5")
                assert page.locator("#log .logline").count()==3
                if capture:page.screenshot(path=ROOT/"evidence"/f"v3-{'mobile' if width<500 else 'desktop'}.png",full_page=True)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                click("I5");assert "进球" in status()
                page.click("#replay");page.click("#compare")
                assert "最少 3 跳" in page.locator("#dlgbody").inner_text()
                if capture:page.screenshot(path=ROOT/"evidence"/f"v3-branches-{'mobile' if width<500 else 'desktop'}.png")
                page.click("#branch-B6");assert "攻势结束" in status()
                page.click("#returnRoute");assert "00 / 03" in page.locator("#turn").inner_text()
                page.click("#compare");page.click("#branch-F2");assert "01 / 03" in page.locator("#turn").inner_text()
                page.keyboard.press("Enter");page.keyboard.press("Enter");assert "进球" in status()
                with page.expect_download() as branch_download:page.click("#save")
                assert len(json.loads(branch_download.value.path().read_text())["actions"])==3
                page.click("#returnRoute");page.click("#exit")
                page.click("#advance");assert "回撤借道" in page.locator("#title").inner_text()
                page.click("#duel");click("F4")
                page.click("#placeMode");click("G4");assert "桥子" in cell("G4").get_attribute("aria-label")
                page.click("#undo");click("B3");click("G4");page.click("#stop");click("H4");click("I4")
                assert "橙方进球" in status()
                with page.expect_download() as download:page.click("#save")
                exported=json.loads(download.value.path().read_text())
                assert exported==json.loads((ROOT/"examples/derby.json").read_text())
                page.click("#replay");assert "00 / 06" in page.locator("#turn").inner_text()
                assert page.evaluate("document.activeElement.id")== "next"
                for frame in range(1,7):
                    page.keyboard.press("Enter")
                    assert f"{frame:02d} / 06" in page.locator("#turn").inner_text()
                assert page.evaluate("document.activeElement.id")== "exit"
                assert "橙方进球" in status();page.click("#prev");assert "球" in cell("G4").get_attribute("aria-label")
                page.click("#exit")
                page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"endline/1","id":"duel","actions":[{"type":"jump","to":0}]}'})
                page.wait_for_function("document.querySelector('#status').textContent.includes('导入失败')")
                assert "球" in cell("I4").get_attribute("aria-label")
                page.locator("#file").set_input_files(str(ROOT/"examples/derby.json"))
                page.locator("#next").wait_for();page.click("#next")
                assert "桥子" in cell("F4").get_attribute("aria-label")
                page.click("#exit");page.click("#tactics")
                if width<500:
                    page.click("#changeChapter")
                    assert page.evaluate("document.activeElement.id")=="chapterSelect"
                page.select_option("#chapterSelect","switchback");page.click("#restart");page.click("#resetConfirm")
                cell("D4").focus();page.keyboard.press("ArrowRight");page.keyboard.press("ArrowRight")
                page.keyboard.press("ArrowUp");page.keyboard.press("ArrowUp");page.keyboard.press("Enter")
                assert "球" in cell("F2").get_attribute("aria-label")
                assert not errors,errors
                results.append({"viewport":[width,height],"firstGoal":"I5","derbyGoal":"I4","exportMatches":True,"reloadedAt":"F2","badImportPreserved":True,"keyboardLanding":"F2","frameEnterCount":6,"branchesChecked":["B6:miss","F2:east"],"pageErrors":errors})
                ctx.close()
            verify_navigation(browser, url, log=lambda *args: None)
            browser.close()
    finally:
        http.shutdown()
    return results

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--capture",action="store_true")
    print(json.dumps(run(parser.parse_args().capture),indent=2))
