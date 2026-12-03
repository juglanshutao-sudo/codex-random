"""Render the paper edition. Requires Playwright and installed Chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1100,"height":1180},device_scale_factor=1)
    page.set_content((ROOT/"editions/letters.html").read_text(encoding="utf-8"))
    page.evaluate("document.fonts.ready")
    assert page.locator(".sheet").count()==9
    page.locator(".sheet").first.screenshot(path=ROOT/"evidence/paper-desktop.png")
    page.pdf(path=ROOT/"editions/letters.pdf",prefer_css_page_size=True,print_background=True)
    page.set_viewport_size({"width":390,"height":844})
    page.locator(".sheet").first.screenshot(path=ROOT/"evidence/paper-mobile.png")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    summary=page.locator("summary").first
    summary.focus()
    page.keyboard.press("Enter")
    assert page.locator("details").first.get_attribute("open") is not None
    assert page.locator(".inside").first.is_visible()
    print("9 sheets; mobile 390px fits; keyboard opened first reply.")
    browser.close()
