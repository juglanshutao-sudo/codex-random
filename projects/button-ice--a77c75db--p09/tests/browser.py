"""Run interactive Chromium acceptance on desktop and mobile. Starts a local server."""
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def ready(page):
    page.wait_for_function("""() => {const b=document.querySelector('#action');
        return !b.disabled && document.querySelector('#ctlTitle').innerText !== '电脑投壶'}""")


def play(page):
    page.get_by_label("快速滑行").check()
    ready(page)
    page.locator("#power").focus()
    page.keyboard.press("ArrowRight")
    assert "43" in page.locator("#powerVal").inner_text()
    page.locator("#ice").click(position={"x": 120, "y": 85})
    page.get_by_role("button", name="右旋").click()
    page.locator("#action").click()
    ready(page)
    page.reload()
    ready(page)
    assert "第 3 / 6 投" in page.locator("#turnPill").inner_text()
    page.get_by_label("快速滑行").check()
    while page.locator("#ctlTitle").inner_text() != "比赛结束":
        page.locator("#action").click()
        ready(page)
    return page.locator("#scoreSheet").inner_text()


def main():
    handler = functools.partial(Quiet, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw, TemporaryDirectory() as tmp:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
                                         args=["--no-sandbox"])
            desktop = browser.new_context(viewport={"width": 1360, "height": 850}, device_scale_factor=1)
            page = desktop.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            url = f"http://127.0.0.1:{server.server_port}/"
            page.goto(url)
            page.locator("#ice").wait_for()
            page.evaluate("document.fonts.ready")
            page.screenshot(path=OUT/"desktop.png", full_page=True)
            page.get_by_role("button", name="比赛规则").click()
            assert page.locator("#rules").is_visible()
            page.keyboard.press("Escape")
            summary = play(page)
            page.screenshot(path=OUT/"final.png", full_page=True)
            with page.expect_download() as download:
                page.get_by_role("button", name="导出", exact=True).click()
            archive = Path(tmp)/"archive.json"
            download.value.save_as(archive)
            saved = json.loads(archive.read_text())
            assert len(saved["shots"]) == 12
            page.get_by_role("button", name="回看比赛").click()
            page.get_by_role("button", name="下一投").focus()
            page.keyboard.press("Enter")
            page.wait_for_function("() => document.querySelector('#summary b').textContent==='1'")
            assert page.evaluate("document.activeElement.id") == "next"
            page.keyboard.press("Enter")
            page.wait_for_function("() => document.querySelector('#summary b').textContent==='2'")
            page.get_by_role("button", name="连续回放").click()
            page.wait_for_function("() => document.querySelector('#summary b').textContent==='12'")
            assert page.locator("#scoreSheet").inner_text() == summary
            page.get_by_role("button", name="返回比赛").click()
            page.get_by_role("button", name="新比赛").click()
            page.get_by_role("button", name="重新开赛").click()
            assert page.locator("#endNo").inner_text() == "01 / 02"
            page.locator("#file").set_input_files(archive)
            page.wait_for_function("() => document.querySelector('#ctlTitle').textContent==='比赛结束'")
            assert page.locator("#scoreSheet").inner_text() == summary
            mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,
                                         has_touch=True,device_scale_factor=1)
            m = mobile.new_page()
            m.on("pageerror", lambda e: errors.append(str(e)))
            m.goto(url)
            m.get_by_role("button", name="放大营圈").tap()
            m.get_by_role("button", name="显示全场").tap()
            m.get_by_role("button", name="左旋").tap()
            m.get_by_label("快速滑行").check()
            m.locator("#action").tap()
            ready(m)
            assert m.evaluate("document.documentElement.scrollWidth <= innerWidth")
            m.screenshot(path=OUT/"mobile.png", full_page=True)
            # Complete and replay a match through touch controls on the narrow viewport.
            while m.locator("#ctlTitle").inner_text() != "比赛结束":
                m.locator("#action").tap()
                ready(m)
            assert m.locator(".linemark").is_hidden()
            mobile_score = m.locator("#scoreSheet").inner_text()
            m.get_by_role("button", name="回看比赛").tap()
            m.get_by_role("button", name="连续回放").tap()
            m.wait_for_function("() => document.querySelector('#summary b').textContent==='12'")
            assert m.locator("#scoreSheet").inner_text() == mobile_score
            assert errors == [], errors
            report = dict(browser=browser.version, desktop="1360x850", mobile="390x844",
                          shots=len(saved["shots"]), summary=summary, mobile_replay=mobile_score, errors=errors,
                          checks=["rules", "keyboard angle/power and pointer aim", "refresh on turn 3",
                                  "two ends", "consecutive keyboard replay steps", "full replay", "export, restart and import",
                                  "mobile touch, house zoom and no horizontal overflow"])
            print(json.dumps(report, ensure_ascii=False, indent=2))
            browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
