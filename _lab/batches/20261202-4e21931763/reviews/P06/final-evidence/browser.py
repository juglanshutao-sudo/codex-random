"""Check the frozen handoff HTML at narrow width."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve()
with sync_playwright() as pl:
    b=pl.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--no-zygote","--single-process","--disable-gpu","--disable-dev-shm-usage","--disable-crashpad-for-testing","--disable-background-networking"])
    page=b.new_page(viewport={"width":390,"height":844})
    page.set_content((p/"demo/closed-amendments.html").read_text())
    assert page.evaluate("document.documentElement.scrollWidth")==390 and page.locator("section").count()==4
    assert page.locator("article").count()==8
    third=page.locator("section").nth(2)
    third.scroll_into_view_if_needed()
    assert "Take · From dresser 01" in third.inner_text() or "TAKE · FROM DRESSER 01" in third.inner_text()
    print("Seated at 390px; four crew notices, eight amendments; dresser 03 can find the released slicker duty.")
    b.close()
