"""Play the game through the public controls on two screen sizes. Requires Playwright and Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "v3"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def play(page, pos, dest, touch=False):
    for n in [pos, dest]:
        cell = page.locator(f'[data-pos="{n}"]')
        (cell.tap if touch else cell.click)()


def capture(page, name, full=False):
    page.evaluate("document.fonts.ready")
    page.screenshot(path=EVIDENCE / f"{name}.png", full_page=full, animations="disabled")


def run():
    results = {}
    errors = []
    with serve() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--no-sandbox", "--disable-dev-shm-usage"])
        desktop = browser.new_page(viewport={"width":1280,"height":900}, reduced_motion="reduce")
        desktop.on("pageerror", lambda error: errors.append(str(error)))
        desktop.goto(url)
        desktop.locator("#status").wait_for()
        assert desktop.locator("#status").inner_text() == "轮到你落子"
        desktop.locator("#audit").click()
        assert "初始棋盒" in desktop.locator("#dialogBody").inner_text()
        desktop.keyboard.press("Escape")
        desktop.locator("#oracleTab").click()
        assert "理论负，6 手" in desktop.locator("#analysis").inner_text()
        desktop.locator("#beadTab").click()
        desktop.locator('[data-pos="7"]').focus()
        desktop.keyboard.press("Enter")
        desktop.locator('[data-pos="4"]').focus()
        desktop.keyboard.press("Space")
        assert "C3→C2" in desktop.locator("#hint").inner_text()
        desktop.reload()
        assert "C3→C2" in desktop.locator("#hint").inner_text()
        desktop.locator("#oracleTab").click()
        assert "本手抽中 · 必负" in desktop.locator("#analysis").inner_text()

        play(desktop,4,0)
        assert desktop.locator("#status").inner_text() == "朱红获胜"
        assert "本局剔除" in desktop.locator("#analysis").inner_text()
        assert "抽前 4 / 4" in desktop.locator("#analysis").inner_text()
        assert "本局学后剩 3 / 4" in desktop.locator("#analysis").inner_text()
        capture(desktop, "desktop-result")
        desktop.locator("#audit").click()
        assert desktop.locator(".odds b").all_text_contents() == ["1 / 8", "1 / 6"]
        assert "已剔" in desktop.locator(".audit-table").inner_text()
        capture(desktop, "desktop-audit")
        desktop.locator("[data-opening='0']").click()
        assert desktop.locator(".odds b").all_text_contents() == ["2 / 9", "2 / 9"]
        desktop.locator("#auditTo").select_option("0")
        desktop.keyboard.press("Escape")
        desktop.reload()
        desktop.locator("#audit").click()
        assert desktop.locator("#auditTo").input_value() == "0"
        assert desktop.locator("[data-opening='0']").get_attribute("aria-pressed") == "true"
        desktop.keyboard.press("Escape")
        desktop.locator("#review").click()
        desktop.locator("#prev").click()
        assert "第 2 手" in desktop.locator("#hint").inner_text()
        desktop.locator("#scrub").focus()
        desktop.keyboard.press("Home")
        assert "开局" in desktop.locator("#hint").inner_text()
        desktop.locator("#leave").click()
        desktop.locator("#newRound").click()
        desktop.locator("#seedBtn").click()
        desktop.locator("#seedInput").fill("1962")
        desktop.locator("#seedForm button").click()
        play(desktop,7,4)
        assert "C3→C2" not in desktop.locator("#hint").inner_text()
        assert "此前剔除" in desktop.locator("#analysis").inner_text()
        desktop.reload()
        desktop.locator("#archive").click()
        desktop.locator("[data-history='0']").click()
        assert "朱红胜" in desktop.locator("#hint").inner_text()
        desktop.locator("#oracleTab").click()
        assert "本局剔除 · 必负" in desktop.locator("#analysis").inner_text()
        desktop.locator("#leave").click()
        results["desktop"] = {"viewport":[1280,900],"passed":["keyboard game","resume mid-game","theoretical comparison","persisted loss penalty","replay and history","same-seed rematch changes move","post-lesson snapshot balance","exact checkpoint comparison","persisted comparison and opening"]}
        phone = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, device_scale_factor=1)
        phone.on("pageerror", lambda error: errors.append(str(error)))
        phone.goto(url)
        phone.locator("#status").wait_for()
        play(phone,7,4,touch=True)
        phone.locator("#oracleTab").tap()
        phone.evaluate("window.scrollTo(0,0)")
        assert phone.evaluate("document.documentElement.scrollWidth === window.innerWidth")

        play(phone,4,0,touch=True)
        assert phone.locator("#status").inner_text() == "朱红获胜"
        phone.set_viewport_size({"width":320, "height":730})
        phone.locator("#inspect").tap()
        assert "本局学后剩 3 / 4" in phone.locator(".summaryline").inner_text()
        assert "C3" in phone.locator(".origin").inner_text() and "C2" in phone.locator(".dest").inner_text()
        phone.locator("[data-route='1']").tap()
        assert "A3" in phone.locator(".origin").inner_text() and "B2" in phone.locator(".dest").inner_text()
        assert phone.locator(".mini-board").bounding_box()["y"] > 0
        last=phone.locator("[data-route='3']").bounding_box()
        assert last["y"]+last["height"]<730
        assert phone.evaluate("document.documentElement.scrollWidth === window.innerWidth")
        capture(phone,"phone-route")
        phone.locator("#closeModal").tap()
        phone.locator("#audit").tap()
        assert phone.locator(".odds b").all_text_contents()==["1 / 8","1 / 6"]
        assert phone.locator(".audit-table tbody tr:last-child").bounding_box()["y"]+phone.locator(".audit-table tbody tr:last-child").bounding_box()["height"] < phone.locator("dialog").bounding_box()["y"]+phone.locator("dialog").bounding_box()["height"]
        capture(phone,"phone-audit")
        phone.locator("#auditFrom").select_option("1")
        assert phone.locator(".odds b").all_text_contents()==["1 / 6","1 / 6"]
        phone.locator("#closeModal").tap()
        phone.locator("#review").tap()
        phone.locator("#prev").tap()
        assert "第 2 手" in phone.locator("#hint").inner_text()
        phone.locator("#rules").tap()
        assert phone.locator("dialog").is_visible()
        phone.locator("#closeModal").tap()
        results["mobile"]={"viewports":[[390,844],[320,730]],"passed":["touch loss and feedback","touch replay","responsive width","rules dialog","mobile route inspection without scrolling","touch checkpoint comparison"]}
        assert not errors, errors
        results["browser"]=browser.version
        results["page_errors"]=errors
        browser.close()
    (EVIDENCE/"browser.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
