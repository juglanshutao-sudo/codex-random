"""Play a complete match and inspect persistence, replay, keyboard and narrow view."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--screenshots", type=Path)
args = parser.parse_args()
errors = []

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 820}, device_scale_factor=1)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    expect(page.locator(".tile")).to_have_count(4)
    page.get_by_role("button", name="How to play").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    page.locator("#reverse").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#reverse")).to_have_attribute("aria-pressed", "true")
    page.locator("#reverse").click()
    page.locator("#study").click()
    expect(page.get_by_role("dialog").locator("li")).to_have_count(4)
    page.keyboard.press("Escape")
    for turn in range(6):
        expect(page.locator("#place")).to_be_enabled()
        if turn == 1:
            page.locator("#swap").click()
        if turn == 2:
            page.reload()
            expect(page.locator("#progress")).to_contain_text("2 / 6")
            page.locator(".tile").nth(1).click()
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.screenshots / "desktop.png", full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                page.screenshot(path=args.screenshots / "mobile.png", full_page=True)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.set_viewport_size({"width": 1280, "height": 820})
        if turn == 5:
            expect(page.locator("#compare")).to_contain_text("Crossed target")
        if turn == 0:
            page.locator("#place").focus()
            page.keyboard.press("Enter")
            expect(page.locator(".tile").first).to_be_focused()
        else:
            page.locator("#place").click()
        expect(page.locator("#draft-title")).not_to_contain_text("Spindle is drafting")
    expect(page.locator("#draft-title")).to_have_text("Match complete")
    final = page.locator("#rack").inner_text()
    page.locator("#review").click()
    for i in range(12):
        page.locator("#step-next").click()
    expect(page.locator("#rack")).to_contain_text(final, use_inner_text=True)
    page.locator("#step-prev").click()
    expect(page.locator("#packet")).to_have_text("Move 11 / 12")
    page.locator("#exit-replay").click()
    with page.expect_download() as exported:
        page.locator("#save-replay").click()
    replay = json.loads(Path(exported.value.path()).read_text())
    assert len(replay["moves"]) == 12
    page.locator("#new").click()
    page.locator("#seed-input").fill("Browser's second match")
    page.locator("#start").click()
    expect(page.locator("#progress")).to_contain_text("0 / 6")
    page.locator("#new").click()
    page.locator("#import").set_input_files({"name":"match.json","mimeType":"application/json","buffer":json.dumps(replay).encode()})
    expect(page.locator("#packet")).to_have_text("Move 0 / 12")
    page.locator("#exit-replay").click()
    expect(page.locator("#rack")).to_contain_text(final, use_inner_text=True)
    page.reload()
    expect(page.locator("#rack")).to_contain_text(final, use_inner_text=True)
    assert not errors, errors
    print("PASS: offline Chromium, 12 picks, keyboard, reload, final crossed seam, replay traversal, export/import.")
    print(final)
    browser.close()
