"""Capture post-review evidence and check integer text in a real browser."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"), args=["--no-sandbox"])
    for name, w, h in [("desktop", 1280, 900), ("narrow", 390, 844)]:
        page = browser.new_page(viewport={"width":w, "height":h}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        for version, artifact in [("v2", "exact-number"), ("v3", "replay")]:
            folder = root / "evidence" / version
            page.set_content((folder / (artifact + ".html")).read_text(encoding="utf-8"))
            if version == "v2":
                page.get_by_role("button", name="Next step").click()
                assert "9007199254740993" in page.locator("#cmd").inner_text()
                page.get_by_role("button", name="Next step").click()
                txt = page.locator("#result").inner_text()
                assert "9007199254740993" in txt and "雪 <desk>" in txt
            else:
                page.get_by_role("button",name="Next clean").click()
                assert "H [1:3 → 3:0]" in page.locator("#result").inner_text()
                page.get_by_role("button",name="Previous").focus()
                page.keyboard.press("Enter")
                assert "12 / 16" in page.locator("#step").inner_text()
                page.get_by_role("button",name="Next step").click()
            assert not errors and page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=folder / (name + ".png"), full_page=True)
            print(f"PASS {version} {w}px {page.locator('#step').inner_text()}: {page.locator('#result').inner_text()}")
            # Each self-contained replay is opened as a new document.
            page.close()
            page = browser.new_page(viewport={"width":w,"height":h}, reduced_motion="reduce")
            page.on("pageerror", lambda err: errors.append(str(err)))
        page.close()
    browser.close()
