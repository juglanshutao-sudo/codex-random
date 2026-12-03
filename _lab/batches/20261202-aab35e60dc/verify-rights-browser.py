import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

out = Path("evidence/screens")
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ["CHROME_BIN"], args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1280,"height":880})
    page.goto("http://127.0.0.1:8115/report.html")
    page.wait_for_selector("#results summary")
    page.locator("#country").select_option("CA")
    page.locator("#results summary").first.click()
    expect(page.locator("#results details[open]")).to_have_count(1)
    page.screenshot(path=out / "desktop.png")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=out / "mobile.png")
    page.locator("#query").fill("absent-record-unique")
    expect(page.locator("#results details")).to_have_count(0)
    page.locator("#query").fill("")
    assert page.locator("#results details").count() > 0
    print("Country filter, evidence opening, empty search, clearing search passed. Widths:", page.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
    browser.close()
