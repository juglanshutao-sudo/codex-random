"""Exercise the served app using a local browser and save evidence to --out."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=which("chromium") or None)
            desk = browser.new_page(viewport={"width": 1360, "height": 900}, accept_downloads=True)
            errors = []
            desk.on("pageerror", lambda err: errors.append(str(err)))
            desk.goto(url)
            desk.locator("#proof svg").first.wait_for()
            desk.screenshot(path=out/"desktop.png")
            paths = desk.locator("#proof [data-field] path")
            original = paths.evaluate_all("(items) => items.map(e => e.getAttribute('d'))")
            desk.locator("#proof").focus()
            for _ in range(7):
                desk.keyboard.press("]")
            assert desk.locator("#generation").inner_text() == "0007"
            desk.locator("#strike").click()
            desk.locator("#proof").focus()
            desk.keyboard.press("ArrowRight")
            desk.keyboard.press("Enter")
            assert "Toggled cell" in desk.locator("#status").inner_text()
            assert "(57, 36)" in desk.locator("#ledger").inner_text()
            desk.screenshot(path=out/"intervened.png",full_page=True)
            desk.get_by_role("button", name="Kelp bed").click()
            desk.locator("#edit-rule").click()
            desk.locator("#rule-grid button").nth(1).click()
            desk.locator("#rule-grid button").nth(3).click()
            desk.screenshot(path=out/"rule-editor.png")
            desk.locator("#apply-rule").click()
            assert desk.locator("#rule").input_value() == "Custom"
            for ext, name in [("json","save"),("svg","export")]:
                with desk.expect_download() as item:
                    desk.locator("#"+name).click()
                item.value.save_as(out/("worked-plate."+ext))
            edition = json.loads((out/"worked-plate.json").read_text())
            metadata = ET.parse(out/"worked-plate.svg").find("{http://www.w3.org/2000/svg}metadata")
            assert json.loads(metadata.text) == edition
            assert edition["generation"] == 7 and len(edition["strikes"]) == 1
            desk.locator("#comparison summary").click()
            expect(desk.locator("#diff-count")).to_contain_text("+1 / −0")
            for _ in range(5):
                desk.locator("#compare-next").click()
            assert "6 different · +4 / −2" in desk.locator("#diff-count").inner_text()
            desk.screenshot(path=out/"compare-generation12.png",full_page=True)
            desk.locator("#before-strike").click()
            assert "0006 · 0 different" in desk.locator("#diff-count").inner_text()
            desk.locator("#compare-next").click()
            expect(desk.locator("#diff-count")).to_contain_text("+1 / −0")
            desk.locator("#comparison summary").click()
            desk.locator("#direction").select_option("-1")
            desk.locator("#play").click()
            desk.wait_for_function("document.querySelector('#generation').textContent === '0000'")
            assert paths.evaluate_all("(items) => items.map(e => e.getAttribute('d'))") == original
            assert desk.locator("#play-status").inner_text() == "Press idle"
            desk.get_by_role("button", name="Moon pool").click()
            desk.locator("#seed").fill("335")
            desk.locator("#set-seed").click()
            desk.locator("#rule").select_option("Undertow")
            assert desk.locator("#plate-code").inner_text() == "BT / 03"
            desk.locator("#direction").select_option("1")
            desk.locator("#play").click()
            desk.wait_for_function("document.querySelector('#generation').textContent !== '0000'")
            desk.locator("#play").click()
            assert desk.locator("#play-status").inner_text() == "Press idle"
            desk.reload()
            desk.locator("#file").set_input_files(out/"worked-plate.json")
            desk.wait_for_function("document.querySelector('#generation').textContent === '0007'")
            desk.locator("#file").set_input_files({"name":"error.json","mimeType":"application/json","buffer":b'{"format":"block-tide/unknown"}'})
            desk.wait_for_function("document.querySelector('#status').textContent.includes('Could not open')")
            assert desk.locator("#generation").inner_text() == "0007"
            desk.locator("#inspect").click()
            field = desk.locator("#proof [data-field]").bounding_box()
            desk.mouse.click(field["x"]+2, field["y"]+2)
            assert "offset B" in desk.locator("#probe").inner_text()
            assert "Inspected cell" in desk.locator("#status").inner_text()
            desk.goto(url+"docs/directions.html")
            desk.locator("#sheet .thumb").last.wait_for()
            desk.locator("body > main").screenshot(path=out/"directions.png")
            desk.goto(url+"examples/proofs.html")
            desk.locator("#prints figure").nth(2).wait_for()
            desk.locator("main").screenshot(path=out/"proof-series.png")
            # Inspect actual exported XML as a standalone vector image in Chromium.
            desk.route("**/test-export.svg", lambda route: route.fulfill(path=out/"worked-plate.svg", content_type="image/svg+xml"))
            desk.goto(url+"test-export.svg")
            assert desk.locator("svg title").text_content() == "Shoal interference — Block Tide"
            desk.locator("svg").first.screenshot(path=out/"export-preview.png")
            phone = browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=1,
                                     is_mobile=True, has_touch=True, reduced_motion="reduce")
            phone.goto(url)
            phone.locator("#proof svg").first.wait_for()
            phone.screenshot(path=out/"phone.png", full_page=True)
            assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
            phone.locator("#next").tap()
            assert phone.locator("#generation").inner_text() == "0001"
            phone.locator("#strike").tap()
            phone.locator("#cell-x").fill("111")
            phone.locator("#cell-y").fill("71")
            phone.locator("#target-action").tap()
            assert "(111, 71)" in phone.locator("#ledger").inner_text()
            phone.screenshot(path=out/"phone-strike.png")
            phone.locator("#comparison summary").tap()
            expect(phone.locator("#diff-count")).to_contain_text("1 different")
            phone.locator("#compare-next").tap()
            phone.locator("#comparison").screenshot(path=out/"phone-compare.png")
            phone.locator("#compare-back").tap()
            phone.locator("#comparison summary").tap()
            phone.locator("#back").tap()
            assert "0 recorded strikes" in phone.locator("#ledger").inner_text()
            phone.locator("#next").tap()
            assert "(111, 71)" in phone.locator("#ledger").inner_text()
            phone.get_by_role("button", name="Split estuary").tap()
            assert phone.locator("#plate-code").inner_text() == "BT / 02"
            phone.locator("#undo-new").tap()
            assert phone.locator("#plate-code").inner_text() == "BT / 01"
            assert phone.locator("#generation").inner_text() == "0001"
            phone.locator("#guide").tap()
            assert phone.locator("#guide-box").is_visible()
            phone.get_by_role("button", name="Close field guide").tap()
            assert not errors, errors
            print("Chromium",browser.version,"· desktop 1360×900 · touch viewport 390×844")
            print("Keyboard steps/strike, swapped rule, ink, both playback directions, pause, seed, SVG/JSON downloads, reopen and bad-file recovery passed.")
            print("SVG metadata equals downloaded JSON. Returned mother bitmap matches the original. No page errors or phone overflow.")
            browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
