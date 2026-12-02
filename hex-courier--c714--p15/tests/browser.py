"""Exercise the rendered game, including reopening downloaded evidence on a fresh tab."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.screenshot(path=root / "evidence/desktop.png", full_page=True)
    page.get_by_role("button", name="Wait one turn").click()
    assert page.locator("#turn").inner_text() == "1"
    page.get_by_role("button", name="Undo", exact=True).click()
    invalid = page.locator("[data-addr='C7']")
    invalid.click()
    assert page.locator("#turn").inner_text() == "0"
    assert "unavailable" in page.locator("#status").inner_text()
    page.locator("[data-action='E']").focus()
    page.keyboard.press("Enter")
    page.reload()
    assert page.locator("#turn").inner_text() == "1"
    for action in ["NE","E","E","E","E","SE"]:
        page.locator(f"[data-action='{action}']").click()
    assert "Shortest route certified" in page.locator("#status").inner_text()
    with page.expect_download() as dl:
        page.locator("#export").click()
    dl.value.save_as(root / "demo/saltmere.json")
    page.locator("#next").click()
    assert page.locator("h1").inner_text() == "Sill Crossing"
    page.locator("#file").set_input_files(root / "demo/saltmere.json")
    page.wait_for_function("document.querySelector('h1').textContent==='Saltmere Sound'")
    assert page.locator("#best").inner_text() == "7"
    page.screenshot(path=root / "evidence/certified.png", full_page=True)
    mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mobile.goto(url)
    mobile.screenshot(path=root / "evidence/mobile.png", full_page=True)
    assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
    mobile.locator("[data-action='E']").tap()
    assert mobile.locator("#turn").inner_text() == "1"
    mobile.locator("#rules").tap()
    assert mobile.locator("dialog").is_visible()
    assert not errors, errors
    print("Chromium",browser.version,"desktop 1280x900, mobile 390x844. Route completed, persisted, exported and reopened. Illegal click, keyboard, touch, undo and help verified.")
    browser.close()
