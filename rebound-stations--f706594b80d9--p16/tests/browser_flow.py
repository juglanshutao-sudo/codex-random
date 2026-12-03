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
        for filename, tag in (("junction","ARRIVAL"),("blocked","BLOCKADE"),("threefold","DRAW")):
            line=json.loads((ROOT/f"examples/{filename}.json").read_text())
            page.locator("#line").select_option(filename)
            expect(page.locator("#lineName")).to_have_text(line["title"])
            page.locator("#branch").click()
            for turn,path in enumerate(line["moves"],1):
                for station in path:
                    page.locator(f'[data-station="{station}"][role="button"]').click()
                page.locator("#send").click()
                expect(page.locator("#cursor")).to_have_text(f"第 {turn} / {turn} 手")
            expect(page.locator("#statusTag")).to_contain_text(tag)
            expect(page.locator("#map path")).to_have_count(len(line["moves"][-1])-1)
            live=tuple(page.locator("#"+field).inner_text() for field in ("turn","statusTag","itinerary"))
            assert ("已翻面" if filename=="junction" else "本手没有接力翻面") in live[-1]
            shot(page,"terminal-"+filename)
            page.locator("#prev").click()
            expect(page.locator("#cursor")).to_have_text(f"第 {turn-1} / {turn} 手")
            page.locator("#next").click()
            expect(page.locator("#cursor")).to_have_text(f"第 {turn} / {turn} 手")
            expect(page.locator("#map path")).to_have_count(len(line["moves"][-1])-1)
            assert live==tuple(page.locator("#"+field).inner_text() for field in ("turn","statusTag","itinerary"))
        print("Live vs replay: all three terminal types have identical routes, arrow counts, flip details and outcome labels")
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
        page.set_viewport_size({"width":1250,"height":1000})
        page.locator("#classBtn").click()
        expect(page.locator("#lineName")).to_have_text("同站异途")
        expect(page.locator("#judgment")).to_be_empty()
        for station in ("A1","A2"):
            page.locator(f'[data-station="{station}"][role="button"]').click()
        page.locator("#send").click()
        expect(page.locator("#judgment")).to_contain_text("南方可强制 6 手胜")
        expect(page.locator("#itinerary")).to_contain_text("本手没有接力翻面")
        page.locator("#tryAgain").click()
        for station in ("A1","B1","B2","A2"):
            page.locator(f'[data-station="{station}"][role="button"]').click()
        page.locator("#send").click()
        expect(page.locator("#judgment")).to_contain_text("答对了 · 北方可强制 5 手胜")
        expect(page.locator("#judgment")).to_contain_text("B1 2→3")
        shot(page,"classroom-win")
        for i in range(2,6):
            page.locator("#studyNext").click()
            expect(page.locator("#studyCursor")).to_have_text(f"{i} / 5 手")
        expect(page.locator("#turn")).to_have_text("北方抵达南终点")
        page.locator("#studyPrev").click()
        page.locator("#branch").click()
        expect(page.locator("#lesson")).not_to_be_visible()
        expect(page.locator("#cursor")).to_have_text("第 4 / 4 手")
        for lesson_id,terminal in (("hold","三次重复 · 和棋"),("delay","北方抵达南终点")):
            page.locator("#line").select_option("lesson-"+lesson_id)
            expect(page.locator("#judgment")).to_be_empty()
            page.locator("#answer").click()
            expect(page.locator("#judgment")).to_contain_text("最优示范")
            if lesson_id=="hold":
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                shot(page,"classroom-mobile")
            while page.locator("#studyNext").is_enabled():
                page.locator("#studyNext").click()
                page.wait_for_function("!document.querySelector('#line').disabled")
            expect(page.locator("#turn")).to_have_text(terminal)
        print("Classroom: wrong 6-ply loss, correct 5-ply win, ordered optimal replay, exit to free play, 3-fold draw and 6-ply resistance; desktop and mobile checked")
        assert not errors,errors
        print("Chromium",browser.version)
        print("OK keyboard route, two human turns via map/list, computer reply, 2-hand relay replay, export/import, branch, 4-hand draw, blockade, invalid input, mobile width and rules dialog")
        browser.close()
finally:
    server.terminate();server.wait()
