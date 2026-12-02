"""Offline end-to-end rehearsal and export check. Requires Playwright and Chromium."""
import json
import os
import tempfile
import shutil
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"
OUT.mkdir(exist_ok=True)
with sync_playwright() as driver, tempfile.TemporaryDirectory() as temp:
    for name in ["index.html", "studio.css", "score.js", "stage.js", "studio.js"]:
        shutil.copy(ROOT/name,Path(temp)/name)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=temp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}/"
    browser = driver.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1400, "height":960}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(base+"index.html")
    # A restored unsaved edit must survive a cancelled replacement after refresh.
    guard = browser.new_page()
    guard.goto(base + "index.html")
    dialogs = []
    accept_replacement = False
    def handle_replacement(dialog):
        dialogs.append(dialog.message)
        dialog.accept() if accept_replacement else dialog.dismiss()
    guard.on("dialog", handle_replacement)
    for action in ("study", "open"):
        guard.locator("#title").fill("Unsaved rehearsal")
        guard.locator("#title").press("Tab")
        guard.reload()
        assert guard.locator("#title").input_value() == "Unsaved rehearsal"
        for allow in (False, True):
            accept_replacement = allow
            count = len(dialogs)
            if action == "study":
                guard.locator("#study").select_option("broken")
                expected = "Broken circuit"
            else:
                guard.locator("#file").set_input_files(ROOT / "examples" / "close-pass.json")
                guard.wait_for_function("document.querySelector('#file').value === ''")
                expected = "Passing places"
            assert len(dialogs) == count + 1, f"missing restored-draft {action} confirmation"
            guard.reload()
            assert guard.locator("#title").input_value() == (expected if allow else "Unsaved rehearsal")
    guard.close()
    print("Restored unsaved score survives cancelled study and import; accepted replacements persist: PASS")
    assert page.locator(".clip").count()==6
    page.screenshot(path=OUT/"desktop.png", full_page=True)
    page.locator("#play").click()
    page.wait_for_timeout(850)
    assert not page.locator("#count").inner_text().startswith("03")
    page.locator("#play").click()
    page.locator("#entry").fill("2")
    page.locator("#entry").press("Tab")
    assert page.get_by_role("button",name="b1 · Side step · count 4",exact=True).count()==1
    page.locator("#newcue").click()
    page.locator("#performer").select_option("D")
    page.locator("#entry").fill("1")
    page.locator("#entry").press("Tab")
    page.locator("#place").click()
    page.locator("#stage").click(position={"x":page.locator("#stage").bounding_box()["width"]*.5,"y":page.locator("#stage").bounding_box()["height"]*.5})
    assert 49<=int(page.locator("#x").input_value())<=51
    with page.expect_download() as event:
        page.locator("#save").click()
    saved=Path(temp)/"score.json"
    event.value.save_as(saved)
    raw=json.loads(saved.read_text())
    assert len(raw["cues"])==7 and raw["cues"][0]["count"]==2
    page.reload()
    assert page.locator(".clip").count()==7
    page.locator("#file").set_input_files(saved)
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Opened')")
    # The latest relay finishes at the closing boundary.
    assert page.locator("#play").is_enabled()
    page.locator("#exports summary").click()
    with page.expect_download() as event:
        page.locator("#sheet").click()
    sheet=Path(temp)/"sheet.html"
    event.value.save_as(sheet)
    shutil.copy(sheet,OUT/"authored-sheet.html")
    inspect=browser.new_page()
    inspect.goto(base+"sheet.html")
    assert inspect.locator("tbody tr").count()>=7 and "Cast cue list" in inspect.locator("body").inner_text()
    page.locator("#exports summary").click()
    with page.expect_download() as event:
        page.locator("#loop").click()
    motion=Path(temp)/"loop.svg"
    event.value.save_as(motion)
    inspect.goto(base+"loop.svg")
    assert inspect.locator("parsererror").count()==0
    inspect.eval_on_selector("svg","s=>{s.pauseAnimations();s.setCurrentTime(0)}")
    first=inspect.screenshot()
    inspect.eval_on_selector("svg","s=>s.setCurrentTime(2)")
    assert first!=inspect.screenshot()
    page.locator("#study").select_option("broken")
    assert page.locator("#play").is_disabled() and "Cycle:" in page.locator("#problems").inner_text()
    bad=Path(temp)/"bad.json"; bad.write_text('{"broken":true}')
    page.locator("#file").set_input_files(bad)
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Open failed')")
    assert page.locator("#title").input_value()=="Broken circuit"
    page.locator("#file").set_input_files(ROOT/"examples"/"close-pass.json")
    page.wait_for_function("document.querySelector('#title').value==='Passing places'")
    page.locator("#spacing button").first.click()
    assert page.locator("#top").get_attribute("aria-pressed")=="true"
    page.screenshot(path=OUT/"floor.png",full_page=True)
    print("Continuous close pass located between count ticks and inspected on floor: PASS")
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True, has_touch=True,device_scale_factor=1)
    mobile.goto(base+"index.html")
    assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
    mobile.screenshot(path=OUT/"mobile.png",full_page=True)
    mobile.locator("#top").tap()
    mobile.locator("#grid button[data-id=a1]").tap()
    assert mobile.locator("#move").is_visible()
    mobile.locator("#move").select_option("reach")
    assert mobile.locator("#move").input_value()=="reach"
    print("Desktop rehearsal, transitive retiming, authored cue, floor placement, draft reload, JSON reopen, HTML sheet, animated SVG frame difference, cycle and malformed input recovery: PASS")
    print("390 px touch score edit, floor view, no page overflow: PASS")
    assert not errors, errors
    browser.close()
    server.shutdown()
