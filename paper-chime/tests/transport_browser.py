"""Loop regression in a real browser. Requires Playwright and its Chromium browser."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HTML = Path(__file__).resolve().parents[1] / "index.html"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    context = browser.new_context(offline=True)
    page = context.new_page()
    page.route("https://paper-chime.test/", lambda route: route.fulfill(
        status=200, content_type="text/html", body=HTML.read_bytes()
    ))
    page.goto("https://paper-chime.test/")
    page.get_by_role("button", name="自由作曲", exact=True).click()
    page.locator("#tempo").fill("180")
    page.get_by_role("button", name="定位到第4小节").click()
    page.get_by_role("button", name="循环播放").click()
    page.get_by_role("button", name="播放纸带").click()
    page.wait_for_function("document.querySelector('#elapsed').textContent === '0:00'")
    page.wait_for_function("document.querySelector('#elapsed').textContent === '0:01'")
    page.get_by_role("button", name="循环播放").click()
    page.wait_for_timeout(250)
    assert page.locator("#play").get_attribute("aria-label") == "暂停播放", (
        "Disabling the loop on pass two must play out the current pass."
    )
    page.get_by_role("button", name="播放纸带").wait_for(timeout=6500)
    assert page.locator("#elapsed").text_content() == page.locator("#duration").text_content()
    browser.close()
    print("PASS: disabling loop in pass two plays to the end of that pass.")
