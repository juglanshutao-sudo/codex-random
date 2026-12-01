"""Optional visual verification; python -m pip install playwright, plus Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox","--disable-dev-shm-usage"])
    for name, width, height in [("desktop",1280,820),("small",390,844)]:
        page = browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        page.set_content((here/"defects"/"review.html").read_text(encoding="utf-8"))
        page.get_by_text("L5",exact=True).click()
        assert page.get_by_text("Alternative best alignments",exact=False).first.is_visible()
        page.get_by_role("link",name="Inspect delivery 2").click()
        page.locator("#d2 summary").click()
        assert page.get_by_text("Unknown FILEID lost",exact=True).is_visible()
        page.locator("#d2 summary").press("Enter")
        assert not page.locator("#d2").get_attribute("open")
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.screenshot(path=str(here/(name+".png")),animations="disabled")
        print(name,width,height,"keyboard disclosure, candidate link, dangling FILEID, width: pass")
        page.close()
    browser.close()
