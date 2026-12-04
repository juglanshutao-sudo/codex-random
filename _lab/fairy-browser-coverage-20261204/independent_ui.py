"""Independent extra UI checks; this script requires actual Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import struct
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as server:
        t = Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            t.join()


def watch(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    failures = []
    page.on("response", lambda r: failures.append((r.status, r.url)) if r.status >= 400 else None)
    return errors, failures


def darkroom(browser, url, out):
    context = browser.new_context(viewport={"width": 1250, "height": 920}, accept_downloads=True)
    page = context.new_page()
    errors, failures = watch(page)
    page.goto(url)
    page.wait_for_function("document.querySelector('#print-canvas').width > 300 && !document.querySelector('#photo-name').textContent.includes('读取')")
    expect(page.locator("#album-count")).to_have_text("0")
    page.locator('button[data-mode="strip"]').click()
    expect(page.locator('button[data-mode="strip"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#strip-values button")).to_have_count(5)
    page.locator("#strip-values button").last.click()
    page.locator('button[data-mode="print"]').click()
    page.locator('[data-tone="warm"]').click()
    page.locator("#save-print").click()
    expect(page.locator("#album-count")).to_have_text("1")
    with page.expect_download() as dl:
        page.locator("#download-print").click()
    dl.value.save_as(out / "independent-print.png")
    png = (out / "independent-print.png").read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n"), png[:8]
    width, height = struct.unpack(">II", png[16:24])
    assert width > 300 and height > 300, (width, height)
    page.reload()
    expect(page.locator("#album-count")).to_have_text("1")
    page.locator("#open-album").click()
    expect(page.locator("#album-list .album-card")).to_have_count(1)
    page.locator("#album-list .album-card").click()
    expect(page.locator("#print-dialog")).to_be_visible()
    expect(page.locator("#detail-meta")).to_contain_text("暖调")
    page.screenshot(path=out / "independent-album.png")
    assert not errors and not failures, (errors, failures)
    print(json.dumps({"png": [width, height], "prints_restored": 1, "tone": "warm"}))
    context.close()


def cutback(browser, url, out):
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    errors, failures = watch(page)
    page.goto(url)
    expect(page.locator("#case-title")).to_have_text("末班渡口")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#enlarge").tap()
    dialog = page.locator("dialog#modal")
    expect(dialog).to_be_visible()
    page.locator("#dismiss").tap()
    expect(dialog).to_be_hidden()
    page.locator("#library").tap()
    expect(page.locator("[data-case]")).to_have_count(3)
    page.screenshot(path=out / "independent-cutback-mobile.png")
    assert not errors and not failures, (errors, failures)
    print(json.dumps({"viewport": [390, 844], "open_and_close_enlarged_frame": True, "reels": 3}))
    context.close()


if __name__ == "__main__":
    fn, root, out = sys.argv[1:]
    with serve(root) as url, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"], args=["--no-sandbox"])
        print("Chromium", browser.version)
        {"darkroom": darkroom, "cutback": cutback}[fn](browser, url, Path(out))
        browser.close()
