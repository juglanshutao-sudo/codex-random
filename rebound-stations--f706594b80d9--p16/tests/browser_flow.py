"""Real browser evidence. Requires Playwright and a local Chromium executable."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--evidence",type=Path,help="optional directory for screenshots")
args=parser.parse_args()
if args.evidence:args.evidence.mkdir(parents=True,exist_ok=True)
def shot(page,name):
    if args.evidence:page.screenshot(path=args.evidence/(name+".png"),full_page=True)
server=subprocess.Popen([sys.executable,"-B","play.py","--port","0"],cwd=ROOT,
                        stdout=subprocess.PIPE,text=True)
try:
    url=re.search(r"http://[^ ]+",server.stdout.readline()).group()
    with sync_playwright() as driver:
        binary=os.getenv("CHROMIUM") or shutil.which("chromium")
        browser=driver.chromium.launch(executable_path=binary)
        page=browser.new_page(viewport={"width":1250,"height":940},device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(url)
        expect(page.locator("#scale")).to_contain_text("5 × 5")
        shot(page,"desktop-opening")
        # A keyboard-only selection and submission through the SVG map.
        tile=page.locator('[data-station="E5"]')
        tile.focus();page.keyboard.press("Enter")
        expect(page.locator("#itinerary")).to_contain_text("E5")
        page.keyboard.press("Enter")
        expect(page.locator("#send")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#cursor")).to_have_text("第 1 / 1 手")
        expect(page.locator("#turn")).to_have_text("北方发车")
        page.locator("#cpu").click()
        expect(page.locator("#cursor")).to_have_text("第 2 / 2 手")
        expect(page.locator("#turn")).to_have_text("南方发车")
        page.locator("#local").click()
        page.locator("#line").select_option("junction")
        expect(page.locator("#lineName")).to_have_text("双岔支线")
        page.locator("#next").click()
        expect(page.locator("#cursor")).to_have_text("第 1 / 2 手")
        shot(page,"desktop-relay")
        page.locator("#next").click()
        expect(page.locator("#turn")).to_have_text("北方抵达南终点")
        with page.expect_download() as capture:page.locator("#download").click()
        data=json.loads(Path(capture.value.path()).read_text())
        assert data==json.loads((ROOT/"examples/junction.json").read_text())
        page.locator("#prev").click()
        page.locator("#branch").click()
        expect(page.locator("#cursor")).to_have_text("第 1 / 1 手")
        expect(page.locator("#send")).to_be_disabled()
        for name,terminal in (("threefold","三次重复 · 和棋"),("blocked","南方封锁获胜")):
            page.locator("#file").set_input_files(ROOT/f"examples/{name}.json")
            turns=len(json.loads((ROOT/f"examples/{name}.json").read_text())["moves"])
            expect(page.locator("#cursor")).to_have_text(f"第 0 / {turns} 手")
            for i in range(turns):
                page.locator("#next").click()
                expect(page.locator("#cursor")).to_have_text(f"第 {i+1} / {turns} 手")
            expect(page.locator("#turn")).to_have_text(terminal)
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
        expect(page.locator("#error")).to_contain_text("操作未完成")
        expect(page.locator("#turn")).to_have_text("南方封锁获胜")
        page.set_viewport_size({"width":390,"height":844})
        page.locator("#line").select_option("opening")
        expect(page.locator("#turn")).to_have_text("南方发车")
        page.locator('[data-station="C5"]').click()
        expect(page.locator("#itinerary")).to_contain_text("C5")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        shot(page,"mobile-route")
        page.locator("#routes").select_option(index=1)
        page.locator("#send").click()
        expect(page.locator("#turn")).to_have_text("北方发车")
        page.locator("#rulesBtn").click()
        expect(page.locator("#rules")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#rules")).not_to_be_visible()
        assert not errors,errors
        print("Chromium",browser.version)
        print("OK keyboard route, two human turns via map/list, computer reply, 2-hand relay replay, export/import, branch, 4-hand draw, blockade, invalid input, mobile width and rules dialog")
        browser.close()
finally:
    server.terminate();server.wait()
