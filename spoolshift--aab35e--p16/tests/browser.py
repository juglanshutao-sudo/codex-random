"""Run from any directory with Python Playwright and a Chromium installation."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def command(page, text):
    page.locator("#cmd").fill(text)
    page.locator("#cmd").press("Enter")
    assert not page.locator("#message").inner_text().startswith("!"), text


def check_layout(browser, url, width, output):
    page = browser.new_page(viewport={"width": width, "height": 850})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.select_option("#scene", "hold")
    for cmd in ["auto fifo", "rewind 14 fifo", "wait", "finish fifo", "compare"]:
        command(page, cmd)
    assert page.locator("#tools [data-auto]:visible").count() == 0
    assert page.locator(".reader").count() == 6
    assert "分歧 #14" in page.locator("#cut").inner_text()
    for job, old, new, delta in [("J3", "23", "24", "+1"), ("J5", "26", "18", "-8"), ("J6", "18", "19", "+1")]:
        card = page.locator('[data-request="' + job + '"]')
        assert card.locator("tbody tr").nth(1).locator("td").all_text_contents() == [old, new]
        assert "完成差 " + delta + " 拍" in card.locator(".delta").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    columns = page.locator(".reader").first.locator("tbody tr").first.locator("td")
    left, right = columns.nth(0).bounding_box(), columns.nth(1).bounding_box()
    assert left["x"] + left["width"] <= right["x"] + 1
    assert abs(left["y"] - right["y"]) < 1
    if output:
        output.mkdir(parents=True, exist_ok=True)
        page.locator("#comparison").screenshot(path=output / f"comparison-{width}.png")
    assert not errors, errors
    page.close()
    print(f"PASS {width}px: six reader cards, aligned original/revision, no horizontal overflow")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--chromium", default="/usr/bin/chromium")
    args.add_argument("--screens", type=Path)
    options = args.parse_args()
    handler = partial(QuietFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=options.chromium)
            url = f"http://127.0.0.1:{server.server_port}/"
            for width in [320, 390, 1280]:
                check_layout(browser, url, width, options.screens)
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
