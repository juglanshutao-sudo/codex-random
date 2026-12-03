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
EVIDENCE = ROOT / "evidence"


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
        capture(desktop, "desktop-start")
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
        capture(desktop, "desktop-box")
        play(desktop,4,0)
        assert desktop.locator("#status").inner_text() == "朱红获胜"
        assert "本局剔除" in desktop.locator("#analysis").inner_text()
        capture(desktop, "desktop-result")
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
        results["desktop"] = {"viewport":[1280,900],"passed":["keyboard game","resume mid-game","theoretical comparison","persisted loss penalty","replay and history","same-seed rematch changes move"]}
        phone = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, device_scale_factor=1)
        phone.on("pageerror", lambda error: errors.append(str(error)))
        phone.goto(url)
        phone.locator("#status").wait_for()
        play(phone,7,4,touch=True)
        phone.locator("#oracleTab").tap()
        phone.evaluate("window.scrollTo(0,0)")
        assert phone.evaluate("document.documentElement.scrollWidth === window.innerWidth")
        capture(phone,"phone-box",full=True)
        play(phone,4,0,touch=True)
        assert phone.locator("#status").inner_text() == "朱红获胜"
        phone.locator("#review").tap()
        phone.locator("#prev").tap()
        assert "第 2 手" in phone.locator("#hint").inner_text()
        phone.locator("#rules").tap()
        assert phone.locator("dialog").is_visible()
        phone.locator("#closeModal").tap()
        results["mobile"]={"viewport":[390,844],"passed":["touch loss and feedback","touch replay","responsive width","rules dialog"]}
        assert not errors, errors
        results["browser"]=browser.version
        results["page_errors"]=errors
        browser.close()
    (EVIDENCE/"browser.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
