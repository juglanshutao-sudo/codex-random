"""Optional integration check, using system Chromium and Playwright."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as play:
    browser=play.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":320,"height":720})
    # Serve the exact bytes in memory; no external web request is necessary.
    page.route("http://localhost/reader",lambda route: route.fulfill(content_type="text/html; charset=utf-8",body=(ROOT/"book/accessible.html").read_bytes()))
    page.goto("http://localhost/reader")
    # Use only keyboard activation to exercise the initial skip link, entrance,
    # a description disclosure, a paired object and a middle-to-cover return.
    page.keyboard.press("Tab")
    assert page.locator(":focus").inner_text()=="跳至选读入口"
    page.keyboard.press("Enter")
    assert page.url.endswith("#paths")
    for name,fragment in (("从清晨封面读起","D"),("对读夜间值班员的同件物证","N3")):
        page.get_by_role("link",name=name,exact=True).first.focus()
        page.keyboard.press("Enter")
        assert page.url.endswith("#"+fragment),page.url
    summary=page.locator("#N3 summary");summary.focus()
    page.keyboard.press("Space");assert page.locator("#N3 details").get_attribute("open") is not None
    page.get_by_role("link",name="看中央合页").first.focus()
    page.keyboard.press("Enter");assert page.url.endswith("#join")
    page.get_by_role("link",name="回到清晨清洁员的封面").focus()
    page.keyboard.press("Enter");assert page.url.endswith("#D")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.screenshot(path=str(ROOT/"evidence/accessible-narrow.png"))
    rec={"engine":browser.version,"viewport_css_px":[320,720],"horizontal_overflow":False,
         "keyboard_actions":["skip to entrances","enter cleaner cover","compare window hole to night account",
                             "open image description","jump to central spread","return to cleaner cover"],
         "limits":"Keyboard interaction in headless Chromium, no assistive-screen-reader user test."}
    (ROOT/"evidence/V2-browser.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2)+"\n")
    browser.close()
