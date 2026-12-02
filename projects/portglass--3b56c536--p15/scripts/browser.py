"""Browser interaction and screenshot fixture. Requires Chromium and Playwright."""
from pathlib import Path
import os
import shutil
from threading import Thread
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
    desktop = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    page = desktop.new_page()
    crashes = []
    page.on("pageerror", lambda exc: crashes.append(str(exc)))
    page.goto(url)
    page.get_by_role("button", name="Rules").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator("#p0").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#reading")).to_have_text("Port 01 returned at 03")
    page.locator("#p2").click()
    expect(page.locator("#pairs")).to_have_text("1 PAIR")
    page.locator("#hint").click()
    expect(page.locator("#advice")).to_contain_text("Try port 02.")
    page.locator("#p1").click()
    page.locator("#s0").click()
    page.locator("#hint").click()
    page.screenshot(path=ROOT/"evidence/desktop.png",full_page=True)
    page.reload()
    expect(page.locator("#s0")).to_have_attribute("aria-label","Socket A, slash")
    expect(page.locator("#pairs")).to_have_text("2 PAIRS")
    page.locator("#p4").click()
    page.locator("#s1").click()
    page.locator("#s2").click()
    page.locator("#submit").click()
    expect(page.locator("#feedback")).to_contain_text("recorded exit")
    page.locator(".trace-btn").first.click()
    expect(page.locator("#feedback")).to_contain_text("Cells (row,column)")
    assert page.locator(".ray polyline").count()>0
    page.screenshot(path=ROOT/"evidence/hypothesis.png",full_page=True)
    page.locator("#s1").click()
    assert page.locator(".ray").count()==0
    page.locator("#submit").click()
    expect(page.locator("#feedback")).to_contain_text("Layout confirmed")
    page.locator("#submit").click()
    expect(page.locator("#name")).to_have_text("Folded passage")
    page.locator("#level").select_option("3")
    for port in (0,1,3):
        page.locator(f"#p{port}").click()
    expect(page.locator("#insight")).to_contain_text("Optical ambiguity")
    # This solution differs from the authored answer at socket C.
    for i, turns in enumerate((1,2,1,1)):
        for _ in range(turns): page.locator(f"#s{i}").click()
    page.locator("#submit").click()
    expect(page.locator("#feedback")).to_contain_text("Equivalent layout accepted")
    page.locator("#reset").click()
    page.get_by_role("button", name="Keep playing").click()
    expect(page.locator("#count")).to_have_text("05")
    page.locator("#reset").click()
    page.get_by_role("dialog").get_by_role("button", name="Restart", exact=True).click()
    expect(page.locator("#count")).to_have_text("16")
    mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone=mobile.new_page()
    phone.on("pageerror", lambda exc: crashes.append(str(exc)))
    phone.goto(url)
    phone.locator("#level").select_option("2")
    phone.locator("#p1").tap()
    phone.locator("#s0").tap()
    phone.locator("#hint").tap()
    phone.evaluate("window.scrollTo(0,0)")
    phone.screenshot(path=ROOT/"evidence/mobile.png",full_page=True)
    for w in (320,360,390,768,1280):
        phone.set_viewport_size({"width":w,"height":844})
        assert phone.evaluate("document.documentElement.scrollWidth") <= w, f"overflow at {w}"
        assert phone.locator("#help").bounding_box()["x"]+phone.locator("#help").bounding_box()["width"] <= w
    assert not crashes, crashes
    print("Desktop keyboard, native rules dialog, repeat probe, persistence, wrong/unique/equivalent guesses, progression and reset passed.")
    print("Touch probes, mirror input, mobile hint and width checks 320/360/390/768/1280 passed.")
    print("Browser", browser.version)
    browser.close()
