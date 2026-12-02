"""Reproduce the demo render with playwright and a local Chromium installation."""
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as browser_api:
    browser = browser_api.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1100, "height": 930}, device_scale_factor=1)
    page.set_content((root / "demo/sides.html").read_text(encoding="utf-8"))
    page.screenshot(path=root / "evidence/desktop.png")
    page.pdf(path=root / "demo/sides.pdf", prefer_css_page_size=True, print_background=True)
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=root / "evidence/phone.png")
    assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
    assert page.locator(".role").count() == 4
    assert page.locator(".pair").count() == 1
    browser.close()
print("Rendered local HTML. 4 target blocks. 1 simultaneous pair. No 390px overflow.")
