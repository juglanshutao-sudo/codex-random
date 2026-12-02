"""Real UI smoke run. Starts an ephemeral loopback server and uses installed Chromium."""
import json
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(os.environ.get("EVIDENCE_DIR", ROOT / "evidence"))
OUTPUT.mkdir(exist_ok=True, parents=True)
solutions = json.loads((ROOT / "evidence/oracle.json").read_text())


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass


def totals(page):
    return [page.locator(s).inner_text().strip() for s in ("#time", "#score", "#served")]


def play(page, action):
    page.locator('[data-act="' + action + '"]').click()


def restart(page):
    page.locator("#restart").click()
    page.locator("#confirm").click()


def select(page, index):
    page.locator("#shifts").click()
    page.locator(f'[data-shift="{index}"]').click()


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
report = {}
try:
    with sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN") or shutil.which("chromium"),
                                         args=["--no-sandbox"])
        report["browser"] = browser.version
        base = f"http://127.0.0.1:{server.server_port}/"
        page = browser.new_page(viewport={"width": 1320, "height": 900}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base)
        page.locator("[data-act=board-a]").wait_for()
        page.screenshot(path=OUTPUT / "desktop.png", full_page=True)
        assert page.locator("[data-act=down]").is_disabled()
        page.locator("#help").click()
        assert page.get_by_role("dialog").is_visible()
        page.keyboard.press("Escape")
        page.keyboard.press("1")
        page.keyboard.press("ArrowUp")
        assert "2F" in page.locator("#carinfo").inner_text()
        play(page, "board-b")
        before = totals(page)
        page.reload()
        page.locator("#time", has_text="03").wait_for()
        assert before == totals(page) and "2/2" in page.locator("#carinfo").inner_text()
        select(page, 1)
        select(page, 0)
        assert before == totals(page)
        # Adding one idle minute spends the tailor's entire single-minute ride budget.
        assert "裁缝将延误" in page.locator("[data-act=wait]").inner_text()
        assert "裁缝准时下车" in page.locator("[data-act=up]").inner_text()
        report["predecision_warning"] = page.locator("[data-act=wait]").inner_text()
        play(page, "wait")
        play(page, "up")
        assert page.locator("#score").inner_text() == "140"
        for act in ["board-c", "down", "down"]:
            play(page, act)
        assert page.locator("#grade").inner_text() == "全员送达"
        report["late_route"] = totals(page)
        page.locator("#history").click()
        cursor = page.locator("#cursor")
        cursor.fill("3")
        assert "胶片员、裁缝" in page.locator("#snapshot").inner_text()
        page.locator("#branch").click()
        assert page.locator("#time").inner_text().startswith("03")
        for act in ["up","wait","board-c","down","down"]:
            play(page, act)
        assert page.locator("#grade").inner_text() == "全员准点"
        report["branched_from_minute_3"] = totals(page)
        page.locator("#history").click()
        page.locator("#switch-record").click()
        assert page.locator("#log li").count() == 8
        page.locator("#close").click()
        report["campaign"] = []
        for idx, solution in enumerate(solutions):
            if idx == 0:
                restart(page)
                page.locator("#history").click()
                page.locator("#switch-record").click()
                assert page.locator("#log li").count() == 8
                page.locator("#close").click()
            else:
                page.locator("#next").click()
            for act in solution["path"]:
                play(page, act)
            assert int(page.locator("#score").inner_text()) == solution["score"]
            assert page.locator("#grade").inner_text() == "全员准点"
            report["campaign"].append({"shift": idx+1, "result": totals(page)})
        page.screenshot(path=OUTPUT / "finale.png", full_page=True)
        page.locator("#next").click()
        assert page.locator(".book-row").count() == 3
        page.locator('[data-shift="0"]').click()
        restart(page)
        while page.locator("[data-act=wait]").is_enabled():
            play(page,"wait")
        assert page.locator("#grade").inner_text() == "错过末班"
        report["all_wait"] = totals(page)
        page.locator("#shifts").click()
        assert "最高 300 分" in page.locator('[data-shift="0"]').inner_text()
        page.locator("#close").click()
        page.evaluate("localStorage.setItem('begonia-theatre.dispatch.v1','{broken')")
        page.reload()
        assert "存档不可用" in page.locator("#notice").inner_text() and page.locator("[data-act=board-a]").is_enabled()
        mobile = browser.new_page(viewport={"width": 390,"height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
        mobile.goto(base)
        mobile.locator("[data-act=board-a]").tap()
        mobile.locator("[data-act=up]").tap()
        assert mobile.locator("[data-act=board-b]").is_enabled()
        mobile.screenshot(path=OUTPUT / "mobile.png", full_page=True)
        assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth")
        mobile.set_viewport_size({"width":320,"height":640})
        assert mobile.evaluate("document.documentElement.scrollWidth === innerWidth")
        report["phone"]={"tested_widths":[390,320],"touch_actions":["board-a","up"],"horizontal_overflow":False}
        assert not errors, errors
        report["page_errors"] = errors
        browser.close()
finally:
    server.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=2))
