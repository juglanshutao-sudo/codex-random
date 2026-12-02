"""Optional browser evidence: Python Playwright and system chromium."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"), args=["--no-sandbox"])
    for name, w, h in [("desktop",1280,900),("narrow",390,844)]:
        page = browser.new_page(viewport={"width":w,"height":h},reduced_motion="reduce")
        page.set_content((root/"evidence/replay.html").read_text(encoding="utf-8"))
        page.get_by_role("button",name="Next clean").click()
        assert "Reset Z1" in page.locator("#result").inner_text()
        page.get_by_role("button",name="Previous").focus()
        page.keyboard.press("Enter")
        assert "12 / 16" in page.locator("#step").inner_text()
        page.get_by_role("button",name="Next step").click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=root/f"evidence/{name}.png",full_page=True)
        page.close()
    browser.close()
