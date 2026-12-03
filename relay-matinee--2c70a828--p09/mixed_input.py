"""Stress a touch-focused pad followed by immediate hardware Space on mobile Chromium."""
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run():
    handler = partial(Quiet, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        page.on("dialog", lambda dialog: dialog.accept())
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        recorded = page.locator(".track.record .used")
        for i in range(32):
            page.locator("#stage").select_option(str(i % 4 + 1))
            page.locator("#up").tap()
            page.keyboard.press("Space")
            assert recorded.all_text_contents() == ["↑", "·"], i
            page.wait_for_timeout(120)
            assert recorded.all_text_contents() == ["↑", "·"], i
            if i < 31:
                page.locator("#reset").tap()
        print("32/32 tight tap-Up then Space pairs recorded exactly UW, immediately and 120 ms later.")
        page.locator("#up").focus()
        page.keyboard.press("Enter")
        page.keyboard.down("Space")
        page.keyboard.down("Space")
        page.keyboard.up("Space")
        page.locator("#wait").tap()
        page.keyboard.press("ArrowDown")
        assert recorded.all_text_contents() == ["↑", "·", "↑", "·", "·", "↓"]
        page.locator("#primary").focus()
        page.keyboard.press("Space")
        assert page.locator("#mode").inner_text() == "第二班 · 现场"
        with page.expect_download() as event:
            page.locator("#export").click()
        data = json.loads(Path(event.value.path()).read_text())
        expected = dict(version=1, stage=4, phase="live", record="UWUWWD", live="")
        assert data == expected, data
        (ROOT/"evidence/v4/mixed-export.json").write_text(json.dumps(data, indent=2)+"\n")
        page.reload()
        assert recorded.all_text_contents() == ["↑", "·", "↑", "·", "·", "↓"]
        print("Native Enter moves once. Held Space waits once. Touch wait and ArrowDown each act once.")
        print("Native Space sealed the reel on the handoff button; downloaded JSON and reload matched UWUWWD.")
        print("Chromium", browser.version)
        browser.close()


if __name__ == "__main__":
    run()
