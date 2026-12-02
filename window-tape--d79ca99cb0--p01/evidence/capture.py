"""Run from any directory. Requires Playwright and system Chromium."""
from pathlib import Path
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1440,"height":1000}, device_scale_factor=1)
    errors=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.evaluate("document.fonts.ready")
    assert page.locator("#terms").inner_text()=="416"
    page.screenshot(path=root/"evidence"/"desktop.png", full_page=True)
    page.locator("#next").focus()
    page.keyboard.press("Enter")
    assert "2 /" in page.locator("#step-count").inner_text()
    page.select_option("#profile","spikes")
    assert page.locator("#terms").inner_text()=="312"
    page.select_option("#shift","8")
    assert page.locator("#terms").inner_text()=="478"
    page.locator('[data-policy=even]').click()
    assert page.locator("#terms").inner_text()=="354"
    page.locator('[data-policy=optimal]').click()
    page.screenshot(path=root/"evidence"/"shift.png",full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.select_option("#profile","cluster")
    page.select_option("#shift","0")
    page.select_option("#w","2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=root/"evidence"/"mobile.png",full_page=True)
    assert not errors, errors
    print("Chromium",browser.version, "1440×1000 / 390×844; keyboard, drift, policy switch and mobile window change passed")
    browser.close()
