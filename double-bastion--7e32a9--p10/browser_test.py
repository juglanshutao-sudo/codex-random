"""Run from this directory with Playwright installed and Chromium on PATH."""
from datetime import datetime, timedelta
import functools
import http.server
import json
from pathlib import Path
import shutil
import threading

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def match(page, dimensions, name, base):
    page.set_viewport_size(dimensions)
    page.goto(base)
    page.locator("#opponent").select_option("local")
    page.locator("#new").click()
    assert page.locator(".hex").count() == 25
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    for plate, anchor in [[0, 1], [20, 21], [2, 3], [22, 23], [4, 9]]:
        page.locator(f'[data-index="{plate}"]').click()
        page.locator(f'[data-index="{anchor}"]').click()
        if plate == 0:
            expect(page.locator("#state")).to_have_text("Pair ready")
            page.screenshot(path=ROOT / f"evidence/{name}-ready.png", full_page=True)
        page.locator("#commit").click()
    expect(page.locator("#state")).to_have_text("Brass wins")
    assert page.locator('[data-path="true"]').count() >= 5
    page.screenshot(path=ROOT / f"evidence/{name}.png", full_page=True)
    with page.expect_download() as outgoing:
        page.locator("#save").click()
    record = Path(outgoing.value.path()).read_bytes()
    assert json.loads(record)["outcome"]["winner"] == 0
    page.locator("#back").click()
    expect(page.locator("#state")).to_have_text("After turn 4")
    page.locator("#live").click()
    page.locator("#undo").click()
    expect(page.locator("#frame")).to_have_text("4 / 4")
    page.locator("#load").set_input_files({"name": "match.json", "mimeType": "application/json", "buffer": record})
    expect(page.locator("#state")).to_have_text("Brass wins")
    page.locator("#load").set_input_files({"name": "bad.json", "mimeType": "application/json", "buffer": b'{"version":1,"turns":[]}'})
    expect(page.locator("#error")).to_contain_text("Could not open")
    expect(page.locator("#state")).to_have_text("Brass wins")
    page.locator("#opponent").select_option("cpu")
    page.locator("#new").click()
    page.locator('[data-index="0"]').click()
    page.locator('[data-index="1"]').click()
    page.locator("#commit").click()
    expect(page.locator("#frame")).to_have_text("2 / 2")
    page.locator("#undo").click()
    expect(page.locator("#frame")).to_have_text("0 / 0")
    page.clock.install()
    page.clock.pause_at(datetime.now() + timedelta(seconds=1))
    page.locator("#size").select_option("7")
    page.locator("#new").click()
    page.locator('[data-index="0"]').click()
    page.locator('[data-index="1"]').click()
    page.locator("#commit").click()
    page.locator("#back").click()
    expect(page.locator("#frame")).to_have_text("0 / 1")
    page.clock.run_for(100)
    expect(page.locator("#frame")).to_have_text("0 / 2")
    expect(page.locator("#state")).to_have_text("After turn 0")
    page.locator("#live").click()
    expect(page.locator("#frame")).to_have_text("2 / 2")
    print(f"{name} {dimensions}: win, path, download, replay, undo, valid/invalid import, CPU response, pair undo and CPU replay retention passed")


with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=ROOT)) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        print(f"Chromium {browser.version}")
        for name, width, height in [("desktop", 1440, 1000), ("mobile", 390, 844)]:
            page = browser.new_page(accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            match(page, {"width": width, "height": height}, name, base)
            assert not errors, errors
            page.close()
