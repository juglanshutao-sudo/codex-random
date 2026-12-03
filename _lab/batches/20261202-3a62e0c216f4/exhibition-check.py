"""Operate the batch exhibition and capture its actual desktop/mobile layouts."""
import argparse
from pathlib import Path
from urllib.parse import unquote, urlparse
import shutil

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
URL = "https://catalog.test/" + HERE.relative_to(ROOT).as_posix() + "/index.html"


def test(browser, viewport, output=None):
    page = browser.new_page(viewport=viewport)
    def serve(route):
        candidate = (ROOT / unquote(urlparse(route.request.url).path).lstrip("/")).resolve()
        if candidate.is_relative_to(ROOT) and candidate.is_file():
            return route.fulfill(path=candidate)
        return route.fulfill(status=404, body="No such resource")
    page.route("https://catalog.test/**", serve)
    page.goto(URL)
    page.evaluate("document.fonts.ready")
    expect(page.locator(".entry:visible")).to_have_count(16)
    assert page.locator(".feature img").evaluate("img => img.complete && img.naturalWidth > 0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if output:
        page.screenshot(path=str(output))
    page.select_option("#category", "F")
    expect(page.locator(".entry:visible")).to_have_count(4)
    page.fill("#query", "时隙")
    expect(page.locator(".entry:visible")).to_have_count(1)
    expect(page.locator(".entry:visible h3")).to_have_text("时隙与假峰")
    page.select_option("#category", "C")
    expect(page.locator("#no-match")).to_be_visible()
    page.fill("#query", "")
    page.select_option("#category", "")
    expect(page.locator(".entry:visible")).to_have_count(16)
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    if args.captures:
        args.captures.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"),
                                    args=["--no-sandbox"], headless=True)
        for label, width, height in [("desktop", 1280, 900), ("mobile", 390, 844)]:
            capture = args.captures / (label + ".png") if args.captures else None
            test(browser, {"width": width, "height": height}, capture)
        print(browser.version, "passed desktop, mobile, combined filters, empty state, reset and image-load checks")
        browser.close()
