"""Run the shipped interface through a temporary HTTP server, using Chromium and Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import os
import shutil
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
KEY = "fourfold-gift-v1"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def sample(name):
    return json.loads((ROOT / "fixtures" / f"{name}.json").read_text())


def load_file(page, path):
    page.locator("#menu").click()
    page.locator("#import").set_input_files(path)
    expect(page.locator("#accept")).to_be_visible()
    page.locator("#accept").click()
    expect(page.locator("#dialog")).not_to_be_visible()


def move(page, command):
    if "give" in command:
        page.locator(f'[data-piece="{command["give"]}"]').click()
        page.locator("#confirm").click()
    else:
        cell = command["place"]
        pos = 4 * "ABCD".index(cell[0]) + int(cell[1]) - 1
        page.locator(f'[data-cell="{pos}"]').click()


def saved(page):
    return page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", KEY)


def start_duo(page):
    page.locator("#menu").click()
    page.locator("#duo").click()
    if page.locator("#accept").count():
        page.locator("#accept").click()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p, TemporaryDirectory() as tmp:
        binary = os.getenv("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = p.chromium.launch(executable_path=binary, args=["--no-sandbox"])
        print("Chromium", browser.version)
        context = browser.new_context(viewport={"width":1280, "height":900}, device_scale_factor=1)
        page = context.new_page()
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.goto(url)
        page.locator("#rules").click()
        expect(page.locator("#dialog")).to_contain_text("长对角线")
        page.keyboard.press("Escape")
        page.locator('[data-piece="3"]').focus()
        page.keyboard.press("Enter")
        expect(page.locator("#details")).to_contain_text("朱红")
        page.locator("#confirm").click()
        expect(page.locator("#headline")).to_have_text("落下收到的棋子。")
        page.locator(".cell.can").first.click()
        expect(page.locator("#headline")).to_have_text("挑一枚，赠给对手。")
        print("PASS keyboard selection + human/CPU gift, place, gift")
        start_duo(page)
        demo=sample("four-gifts")["moves"][:12]
        for command in demo: move(page,command)
        assert saved(page)["moves"]==demo
        page.locator('[data-piece="9"]').click()
        page.screenshot(path=EVIDENCE/"desktop.png", animations="disabled")
        db=saved(page)
        page.close()
        page=context.new_page()
        page.goto(url)
        expect(page.locator("#filled")).to_contain_text("06")
        assert saved(page)==db
        page.locator("#menu").click()
        with page.expect_download() as download:
            page.locator("#export").click()
        saved_file=Path(tmp)/"exported.json"
        download.value.save_as(saved_file)
        assert json.loads(saved_file.read_text())==db
        page.keyboard.press("Escape")
        page.locator("#replay").click()
        page.locator("#back").click()
        assert "11 / 12" in page.locator("#prompt").inner_text()
        page.locator("#forward").click()
        page.locator("#replay").click()
        print("PASS close/reopen, downloaded JSON, replay backward/forward")
        page.locator("#menu").click()
        bad=Path(tmp)/"broken.json"
        bad.write_text('{"format":"fourfold-gift/1","mode":"duo","moves":[{"give":0},{"place":"A1"},{"give":0}]}')
        page.locator("#import").set_input_files(bad)
        expect(page.locator("#error")).to_contain_text("第 3 手")
        assert saved(page)==db
        page.keyboard.press("Escape")
        for name, headline in [("gold-line","玩家一获胜。"),("red-line","玩家二获胜。"),("full-draw","满盘和棋。")]:
            start_duo(page)
            for command in sample(name)["moves"]: move(page,command)
            expect(page.locator("#headline")).to_have_text(headline)
            if name.endswith("line"): assert page.locator(".cell.win").count()==4
        print("PASS UI completes both player wins, winning evidence, full 32-action draw, illegal import recovery")
        load_file(page,saved_file)
        assert saved(page)==db
        page.locator("#menu").click()
        page.locator("#puzzle").click()
        page.locator("#accept").click()
        assert saved(page)==sample("four-gifts")
        page.locator("#strategy").click()
        expect(page.locator("#dialog")).to_contain_text("直胜")
        expect(page.locator('[data-variant="13"]')).to_contain_text("必胜")
        page.locator('[data-variant="13"]').click()
        expect(page.locator("#variant-13")).to_contain_text("你获胜")
        page.screenshot(path=EVIDENCE/"endgame.png", animations="disabled")
        page.keyboard.press("Escape")
        move(page,{"give":13})
        expect(page.locator("#headline")).to_have_text("落下收到的棋子。")
        move(page,{"place":"D4"})
        expect(page.locator("#headline")).to_have_text("你赢了。")
        load_file(page,ROOT/"fixtures"/"four-gifts.json")
        move(page,{"give":15})
        expect(page.locator("#headline")).to_have_text("落下收到的棋子。")
        move(page,{"place":"C3"})
        move(page,{"give":3})
        expect(page.locator("#headline")).to_have_text("你输了。")
        print("PASS exact advice shows winning continuation; human beats CPU with #13, loses with #15 after a delayed reply")
        page.locator("#replay").click()
        page.locator("#back").click()
        page.locator("#back").click()
        page.locator("#branch").click()
        page.locator("#accept").click()
        expect(page.locator("#headline")).to_have_text("挑一枚，赠给对手。")
        assert len(saved(page)["moves"])==28
        phone=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
        mobile=phone.new_page()
        mobile.goto(url);start_duo(mobile)
        for command in demo: move(mobile,command)
        mobile.locator('[data-piece="9"]').tap()
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        mobile.evaluate("scrollTo(0,0)")
        mobile.screenshot(path=EVIDENCE/"mobile.png",animations="disabled",full_page=True)
        mobile.locator("#confirm").tap()
        mobile.locator(".cell.can").first.tap()
        expect(mobile.locator("#filled")).to_contain_text("07")
        assert not errors, errors
        print("PASS actual exported file import, example loading, phone touch, 390px width")
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
