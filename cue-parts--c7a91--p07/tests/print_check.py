"""Optional release check. Needs Playwright, Chromium, and Poppler pdftotext."""
import argparse
import json
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

p = argparse.ArgumentParser()
p.add_argument("html", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--chromium", default="/usr/bin/chromium")
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)
result = {}
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=a.chromium, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1180, "height": 900})
    page.set_content(a.html.read_text(encoding="utf-8"))
    page.screenshot(path=a.out/"desktop.png")
    page.get_by_role("link", name="Repeated cue details").click()
    assert page.locator(":target").get_attribute("id") == "note-s1p6"
    page.get_by_role("link", name="Section 01 · Speech 6 · q06").click()
    assert page.locator(":target").get_attribute("id") == "s1p6"
    page.evaluate("window.print = () => { window.printCalled = true }")
    page.get_by_role("button", name="Print / Save PDF").click()
    assert page.evaluate("window.printCalled === true")
    for width in (390, 320):
        page.set_viewport_size({"width":width, "height":844})
        page.evaluate("window.scrollTo(0,0)")
        assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
        if width == 390:
            page.screenshot(path=a.out/"mobile.png")
    page.emulate_media(media="print")
    assert page.get_by_role("button").is_hidden()
    page.pdf(path=a.out/"part.pdf", prefer_css_page_size=True)
    result["chromium"] = browser.version
    browser.close()
text = subprocess.check_output(["pdftotext", "-layout", str(a.out/"part.pdf"), "-"], text=True)
pages = [page for page in text.split("\f") if page.strip()]
assert len(pages) == 3
for n, value in enumerate(("q06", "r03", "b01")):
    assert value in pages[n].lower()
for value in ("The tide is writing", "Give us one more minute.", "Repeated cues", "hold the light.", "Inès"):
    assert value in text
assert "Print / Save PDF" not in text
result.update(pages=len(pages), mobile_widths=[390,320], repeated_cue_roundtrip=True, print_button=True,
              check="All three sections and the ambiguity appendix survived Chromium print.")
print(json.dumps(result, ensure_ascii=False, indent=2))
