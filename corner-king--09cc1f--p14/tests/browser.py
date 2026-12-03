"""Run from any directory: python3 tests/browser.py (requires Python Playwright and Chromium)."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import json
import os
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
out = Path(os.environ["CORNER_KING_OUTPUT"]) if os.environ.get("CORNER_KING_OUTPUT") else None
if out:
    out.mkdir(exist_ok=True, parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
def cell(page, name):
    return page.locator(f'[data-cell="{name}"]')
def play(page, a, b):
    cell(page, a).click()
    assert "legal" in cell(page, b).get_attribute("class").split()
    cell(page, b).click()
def setup(page, start, mode):
    page.locator("#setupbtn").click()
    page.select_option("#start", start)
    page.select_option("#opponent", mode)
    page.locator("#config .primary").click()
def verify(page, selector, expected):
    page.locator(selector).filter(has_text=expected).wait_for(timeout=8000)
def shot(page, name):
    if out:
        page.screenshot(path=out / f"{name}.png", animations="disabled")
def width_ok(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator("#board button").count() == 121
def reset_top(page):
    page.evaluate("scrollTo(0,0)")
try:
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        binary = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = pw.chromium.launch(executable_path=binary, args=["--no-sandbox"])
        print("Chromium", browser.version)
        ctx = browser.new_context(viewport={"width": 1360, "height": 900}, reduced_motion="reduce", accept_downloads=True)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(url)
        page.locator('[data-cell="F6"] .K').wait_for()
        page.evaluate("document.fonts.ready")
        width_ok(page)
        shot(page, "desktop-opening")
        cell(page,"D11").focus()
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowDown")
        assert page.locator(":focus").get_attribute("data-cell") == "D10"
        page.keyboard.press("Enter")
        verify(page, "#log", "D11 → D10")
        play(page, "F8", "D8")
        page.reload()
        verify(page, "#position", "2 / 2")
        page.locator("#back").click()
        verify(page, "#position", "1 / 2")
        page.locator("#forward").click()
        page.locator("#rulesbtn").click()
        verify(page, "#rulebook", "无合法步则负")
        page.keyboard.press("Escape")
        print("PASS standard two-player keyboard opening, two plies, reload, replay and rulebook")
        page.set_viewport_size({"width": 1280, "height": 720})
        width_ok(page)
        assert page.locator(".boardcase").bounding_box()["y"] + page.locator(".boardcase").bounding_box()["height"] < 720
        setup(page, "opening", "soloD")
        verify(page, "#position", "1 / 1")
        verify(page, "#turnsub", "你行棋")
        page.set_viewport_size({"width": 1360, "height": 900})
        print("PASS 720px desktop shows all corners, worker plays a legal standard opening")
        setup(page, "ring", "soloA")
        play(page, "F10", "F8")
        verify(page, "#status", "攻方胜利")
        assert page.locator(".sq.ring").count() == 8
        shot(page, "desktop-ring")
        with page.expect_download() as event:
            page.locator("#savebtn").click()
        target = Path(tmp) / "game.json"
        event.value.save_as(target)
        data = json.loads(target.read_text())
        assert data["start"] == "ring" and data["moves"] == [["F10","F8"]]
        if out:
            (out / "ring-game.json").write_text(json.dumps(data, indent=2) + "\n")
        page.locator("#switchbtn").click()
        page.locator("#confirmAction").click()
        verify(page, "#modeTag", "执守")
        verify(page, "#status", "攻方胜利")
        verify(page, "#log", "F10 → F8")
        page.locator("#file").set_input_files(target)
        verify(page, "#notice", "逐手校验")
        verify(page, "#modeTag", "执攻")
        bad = Path(tmp) / "bad.json"
        bad.write_text(json.dumps(dict(data, moves=[["A11","C3"]])))
        page.locator("#file").set_input_files(bad)
        verify(page, "#notice", "载入失败")
        verify(page, "#status", "攻方胜利")
        print("PASS ring of eight, human attack win and human defence loss against worker, actual export, import and corrupt replay rejection")
        setup(page, "fork", "duo")
        play(page,"D3","D6")
        assert page.locator(".sq.capture").count() == 2
        verify(page, "#cue", "支点")
        page.locator("#drawbtn").click()
        page.locator("#confirmAction").click()
        verify(page, "#status", "双方和局")
        page.reload()
        verify(page, "#status", "双方和局")
        print("PASS dual capture evidence, agreement, persistence")
        phone = browser.new_context(viewport={"width":390,"height":844}, device_scale_factor=1, is_mobile=True, has_touch=True, reduced_motion="reduce")
        m = phone.new_page()
        m.on("pageerror", lambda err: errors.append(str(err)))
        m.goto(url)
        setup(m, "escape", "soloD")
        cell(m, "D11").tap()
        width_ok(m)
        reset_top(m)
        shot(m, "mobile-choice")
        cell(m,"A11").tap()
        verify(m, "#status", "守方胜利")
        assert m.locator(".sq.trail").count() == 4
        reset_top(m)
        shot(m, "mobile-escape")
        m.locator("#back").tap()
        verify(m,"#position","0 / 1")
        m.locator("#forward").tap()
        verify(m, "#status", "守方胜利")
        m.set_viewport_size({"width":320,"height":640})
        width_ok(m)
        setup(m, "edge", "duo")
        play(m, "D6","B6")
        verify(m, "#status", "守方行棋")
        assert not m.locator(".sq.ring").count()
        assert not errors, errors
        print("PASS mobile touch escape win, highlighted route, two-way replay, 320px layout, edge exception; zero page errors")
        browser.close()
finally:
    server.shutdown()
    server.server_close()
