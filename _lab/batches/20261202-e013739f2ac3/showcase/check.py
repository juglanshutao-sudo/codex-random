"""Exercise the local exhibition and its offline fallback with Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from threading import Thread
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PAGE = HERE.parent / "showcase.html"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/{PAGE.relative_to(ROOT).as_posix()}"
        try:
            with sync_playwright() as pw:
                chromium = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
                desktop = chromium.new_page(viewport={"width": 1280, "height": 900})
                desktop.goto(url)
                assert desktop.locator(".piece:visible").count() == 16
                links = desktop.locator(".piece .action").evaluate_all("anchors => anchors.map(a => a.href)")
                assert len(set(links)) == 16
                for link in links:
                    with urlopen(link) as response:
                        assert response.status == 200 and len(response.read()) > 0
                assert desktop.locator("img").evaluate("image => image.complete && image.naturalWidth===1240")
                if "--capture" in sys.argv:
                    desktop.screenshot(path=HERE / "desktop.png")
                desktop.get_by_role("button", name="工程与科研").click()
                assert desktop.locator(".piece:visible").count() == 4
                desktop.get_by_role("searchbox").fill("置换")
                assert desktop.locator(".piece:visible").count() == 1
                assert desktop.locator(".piece:visible h3").inner_text() == "整簇换签"
                desktop.get_by_role("searchbox").fill("没有这个标题")
                assert desktop.locator(".piece:visible").count() == 0
                desktop.get_by_role("button", name="清除筛选").click()
                assert desktop.locator(".piece:visible").count() == 16
                desktop.locator("#p09 .action").click()
                desktop.locator("#map .gridkey").first.click()
                assert "01" in desktop.locator("#lognum").inner_text()
                desktop.go_back()
                desktop.locator("#p12 .action").click()
                assert "失物" in desktop.title()
                mobile = chromium.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
                mobile.goto(url)
                assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
                if "--capture" in sys.argv:
                    mobile.screenshot(path=HERE / "mobile.png")
                mobile.get_by_role("link", name="浏览作品").tap()
                mobile.get_by_role("button", name="基础系统").tap()
                assert mobile.locator(".piece:visible").count() == 4
                mobile.get_by_role("searchbox").fill("双向")
                assert mobile.locator(".piece:visible h3").inner_text() == "翻径森林"
                small = chromium.new_page(viewport={"width": 320, "height": 640}, java_script_enabled=False)
                small.goto(url)
                assert small.locator(".piece:visible").count() == 16
                assert not small.locator("#query").is_visible()
                print("16 distinct artifacts returned HTTP 200, desktop and touch filtering, empty/reset, game move and story entry passed; 320 px without JavaScript retained all 16 entries.")
                chromium.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
