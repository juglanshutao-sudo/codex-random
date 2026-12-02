"""Run from the project directory. Requires Python Playwright + system Chromium."""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
                                             args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width":1280,"height":850}, reduced_motion="reduce")
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base)
        page.locator("button[data-col='2']").click()
        page.keyboard.press("4")
        assert page.locator("#score").inner_text()=="2"
        assert page.locator("#count").inner_text()=="08"
        page.reload()
        assert page.locator("#count").inner_text()=="08"
        page.locator("h1").click()
        page.screenshot(path=OUT/"desktop.png", animations="disabled")
        page.get_by_role("button",name="复盘").click()
        page.get_by_role("button",name="上一手").click()
        assert page.locator("#stepLabel").inner_text()=="1 / 2"
        page.keyboard.press("Escape")
        with page.expect_download() as dl:
            page.locator("#exportBtn").click()
        exported=json.loads(dl.value.path().read_text())
        assert exported["moves"]==[2,3]
        page.locator("#new").click()
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":9}'})
        assert "当前牌局已保留" in page.locator("#loadError").inner_text()
        page.locator("#mode").select_option("lesson")
        page.locator("#begin").click()
        for i in [4,1,2,1,4,3,2,3]:
            page.keyboard.press(str(i))
        assert page.locator("#finishTitle").inner_text()=="通关 · 目标达成"
        assert page.locator("#score").inner_text()=="21"
        page.locator("#again").click()
        for i in [1,1,2,3,4,2,4,3]:
            page.keyboard.press(str(i))
        assert page.locator("#finishTitle").inner_text()=="结算 · 未达目标"
        assert page.locator("#score").inner_text()=="11"
        page.locator("#new").click()
        page.locator("#mode").select_option("table")
        page.locator("#seedInput").fill("0317")
        page.locator("#begin").click()
        full_deal = json.loads((ROOT/"examples"/"table-0317.json").read_text())
        for col in full_deal["moves"]:
            page.keyboard.press(str(col+1))
        assert page.locator("#score").inner_text()=="36"
        assert page.locator("#left").inner_text()=="余牌 0 / 52"
        page.locator("#new").click()
        page.locator("#file").set_input_files(ROOT/"examples"/"table-0317.json")
        page.wait_for_selector("dialog",state="hidden")
        assert page.locator("#finishTitle").inner_text()=="通关 · 目标达成"
        page.reload()
        assert page.locator("#left").inner_text()=="余牌 0 / 52"
        page.get_by_role("button",name="复盘").click()
        page.locator("#step").focus()
        page.keyboard.press("Home")
        assert page.locator("#stepLabel").inner_text()=="0 / 52"
        page.keyboard.press("End")
        assert page.locator("#stepLabel").inner_text()=="52 / 52"
        page.keyboard.press("Escape")
        phone=browser.new_context(viewport={"width":390,"height":844}, device_scale_factor=1,
                                  is_mobile=True,has_touch=True,reduced_motion="reduce")
        small=phone.new_page()
        small.on("pageerror", lambda e: errors.append(str(e)))
        small.goto(base)
        small.locator("[data-col='2']").tap()
        small.locator("[data-col='3']").tap()
        assert small.locator("#score").inner_text()=="2"
        assert small.evaluate("document.documentElement.scrollWidth<=innerWidth")
        small.screenshot(path=OUT/"mobile.png",animations="disabled",full_page=True)
        small.set_viewport_size({"width":320,"height":640})
        assert small.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert small.locator("[data-col='0']").bounding_box()["width"]>=44
        assert not errors, errors
        results={"browser":"Chromium "+browser.version,"checks":["52 keyboard plays for 36 points, replay import, completed reload and 0–52 history","8-card win 21 and loss 11 using keyboard","two plays, saved reload, export round-trip fields, invalid import kept current game","390×844 touch play; 320px overflow and minimum card width"],"desktop":"1280×850","mobile":"390×844","pageErrors":errors}
        print(json.dumps(results,ensure_ascii=False,indent=2))
        browser.close()
    server.shutdown()

if __name__=="__main__":
    run()
