"""Check the standalone index.html with Python Playwright and headless Chromium.

Run python3 tests/browser_check.py from the project after building index.html.
Install Chromium locally or run python3 -m playwright install chromium.
Use --localhost when managed Chromium blocks navigation to file:// URLs.
"""

import argparse
import contextlib
import http.server
import shutil
import tempfile
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CURVES = "#sheet path[data-curve-index]"
SVG = "{http://www.w3.org/2000/svg}"


@contextlib.contextmanager
def entry_url(entry, localhost):
    if not localhost:
        yield entry.as_uri()
        return

    class SingleFile(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            elif self.path == "/index.html":
                body = entry.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404)

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), SingleFile) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def art(page):
    return page.locator(CURVES).evaluate_all(
        "paths => paths.map(p => [p.getAttribute('d'), p.getAttribute('stroke')])"
    )


def open_edition(context, url, problems):
    page = context.new_page()

    def check_request(request):
        if request.url != url and not request.url.startswith(("data:", "blob:")):
            problems.append(f"Unexpected resource request: {request.url}")

    page.on("request", check_request)
    page.on("pageerror", lambda error: problems.append(f"Browser exception: {error}"))
    page.on("websocket", lambda socket: problems.append(f"WebSocket: {socket.url}"))
    def check_console(msg):
        if msg.type == "error":
            problems.append(f"{msg.text} ({msg.location.get('url', '')})")

    page.on("console", check_console)
    context.set_offline(url.startswith("file:"))
    page.goto(url)
    context.set_offline(True)
    expect(page.locator(CURVES).first).to_be_visible()
    return page


def reload_edition(page):
    page.context.set_offline(page.url.startswith("file:"))
    page.reload()
    page.context.set_offline(True)


def reselect_pristine_edition(page):
    tabs = page.locator(".layer-tab")
    tabs.nth(1).click()
    expect(tabs.nth(1)).to_have_attribute("aria-pressed", "true")
    page.locator(".edition.selected").click()
    expect(tabs.first).to_have_attribute("aria-pressed", "true")
    reload_edition(page)
    expect(tabs.first).to_have_attribute("aria-pressed", "true")
    print("Verified reselecting an unchanged preset persists its first active layer.")


def edit_and_scrub(page):
    page.locator(".layer-tab").first.click()
    before = art(page)
    rolling = page.locator("#rolling")
    initial = int(rolling.input_value())
    step_key = "ArrowLeft" if initial == int(rolling.get_attribute("max")) else "ArrowRight"
    rolling.press(step_key)
    after = art(page)
    assert int(rolling.input_value()) != initial, "The rolling-gear tooth count did not change"
    assert before[0][0] != after[0][0] and before[1:] == after[1:], "Ratio edit leaked across layers"
    page.locator("#undo").click()
    expect(rolling).to_have_value(str(initial))
    assert art(page) == before, "Undo did not restore the original plate"
    page.locator("#redo").click()
    assert art(page) == after, "Redo did not restore the ratio edit"

    guide_switch = page.locator("label[for=guides]")
    guide_switch.click()
    expect(page.locator("#guides")).to_be_checked()
    pen = page.locator("#sheet [data-guide-part=pen]")
    expect(pen).to_be_visible()
    progress = page.locator("#progress")
    progress.press("Home")
    expect(progress).to_have_value("0")
    position = [pen.get_attribute(attr) for attr in ("cx", "cy")]
    progress.press("PageUp")
    assert 0 < int(progress.input_value()) < 1000, "The playback slider did not scrub"
    assert [pen.get_attribute(attr) for attr in ("cx", "cy")] != position, "The live pen did not move"
    distance = page.evaluate("""() => {
        const path = document.querySelector('#sheet [data-curve-index="0"]');
        const pen = document.querySelector('#sheet [data-guide-part=pen]');
        const tip = path.getPointAtLength(path.getTotalLength());
        const ink = tip.matrixTransform(path.getScreenCTM());
        const gear = new DOMPoint(pen.cx.baseVal.value, pen.cy.baseVal.value)
            .matrixTransform(pen.getScreenCTM());
        return Math.hypot(ink.x - gear.x, ink.y - gear.y);
    }""")
    assert distance < 2, f"The revealed path ends {distance}px from the live pen"
    guide_switch.click()
    expect(pen).to_be_hidden()

    progress.press("End")
    expect(progress).to_have_value("1000")
    page.locator("#play").click()
    page.wait_for_function("Number(document.querySelector('#progress').value) > 0 && "
                           "Number(document.querySelector('#progress').value) < 1000")
    page.locator("#play").click()
    paused = progress.input_value()
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    expect(progress).to_have_value(paused)
    print("Verified independent ratio edits, undo/redo, guide tracking, scrubbing and replay.")


def layers_and_presets(page):
    tabs = page.locator(".layer-tab")
    assert 1 <= tabs.count() <= 4
    for count in range(tabs.count() + 1, 5):
        page.locator("#add-layer").click()
        expect(tabs).to_have_count(count)
    page.locator("#add-layer").evaluate("button => button.click()")
    expect(tabs).to_have_count(4)
    for count in (3, 2, 1):
        page.locator("#remove-layer").click()
        expect(tabs).to_have_count(count)
    page.locator("#remove-layer").evaluate("button => button.click()")
    expect(tabs).to_have_count(1)
    expect(page.locator(CURVES)).to_have_count(1)

    initial_name = page.locator("#plate-name").inner_text()
    page.locator("#editions .edition").nth(1).click()
    expect(page.locator("#plate-name")).not_to_have_text(initial_name)
    tabs.first.click()
    before = art(page)
    page.locator("#inks .ink:not(.selected)").first.click()
    after = art(page)
    assert before[0][0] == after[0][0] and before[0][1] != after[0][1], "Ink did not change"
    assert before[1:] == after[1:], "Recoloring changed another layer"
    name = page.locator("#plate-name").inner_text()
    reload_edition(page)
    expect(page.locator("#plate-name")).to_have_text(name)
    assert art(page) == after, "Reload did not restore the edited plate"
    print("Verified layer limits, preset selection, individual inks and local draft restoration.")


def export_partial_plate(page, directory):
    expected = art(page)
    page.locator("label[for=guides]").click()
    page.locator("#progress").press("Home")
    page.locator("#progress").press("PageUp")
    assert 0 < int(page.locator("#progress").input_value()) < 1000
    expect(page.locator("#sheet [data-guide-part=pen]")).to_be_visible()
    partial = art(page)
    active = page.locator(".layer-tab").evaluate_all("tabs => tabs.findIndex(b => b.matches('.selected'))")
    assert active >= 0 and partial[active][0] != expected[active][0], "Playback did not shorten the path"
    assert all(partial[i] == expected[i] for i in range(len(expected)) if i != active), "Playback altered another layer"
    with page.expect_download() as pending:
        page.locator("#export").click()
    download = pending.value
    assert download.suggested_filename.lower().endswith(".svg")
    output = directory / "download.svg"
    download.save_as(output)
    root = ET.parse(output).getroot()
    assert root.tag == SVG + "svg" and root.get("viewBox") == "0 0 600 600"
    paths = [p for p in root.iter(SVG + "path") if "data-curve-index" in p.attrib]
    assert [[p.get("d"), p.get("stroke")] for p in paths] == expected, "SVG differs from edited plate"
    assert all(p.get("d").strip().upper().endswith("Z") for p in paths), "SVG has an open curve"
    for element in root.iter():
        assert "data-guide-part" not in element.attrib, "SVG includes mechanism guides"
        assert element.tag not in {SVG + "image", SVG + "script"}, "SVG includes a raster or script"
    for path in paths:
        assert "stroke-dash" not in ET.tostring(path, encoding="unicode"), "SVG includes playback masks"
    print(f"Verified a full {len(paths)}-layer vector download during partial playback.")


def narrow_touch(page):
    assert page.evaluate("navigator.maxTouchPoints") > 0
    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 760})
        actual = page.evaluate("document.documentElement.scrollWidth")
        assert actual <= width, f"At {width}px the document expands to {actual}px"
    initial = page.locator("#plate-name").inner_text()
    page.locator(".edition").nth(1).tap()
    expect(page.locator("#plate-name")).not_to_have_text(initial)
    page.locator("#help").tap()
    expect(page.locator("#manual")).to_be_visible()
    page.locator("#close-manual").tap()
    expect(page.locator("#manual")).to_be_hidden()
    print("Verified narrow layouts and touch operation of presets and the manual.")


def storage_failure(browser, url, directory, problems):
    context = browser.new_context()
    context.add_init_script("""Storage.prototype.setItem = function() {
        throw new DOMException('Storage is full', 'QuotaExceededError');
    };""")
    page = open_edition(context, url, problems)
    note = page.locator(".save-note")
    expect(note).to_be_visible()
    expect(note).to_have_text("浏览器未能保存草稿，请导出印样")
    before = art(page)
    page.locator("#inks .ink:not(.selected)").first.click()
    assert art(page)[0][1] != before[0][1], "Quota failure prevented editing"
    export_partial_plate(page, directory)
    context.close()
    print("Verified a full local store is disclosed and vector export remains available.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--localhost", action="store_true", help="serve the isolated HTML over loopback")
    args = parser.parse_args()
    problems = []
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        directory = Path(folder)
        entry = directory / "index.html"
        shutil.copyfile(ROOT / "index.html", entry)
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
        with entry_url(entry, args.localhost) as url:
            print(f"Chromium {browser.version} / {'loopback HTTP' if args.localhost else 'file://'}")
            desktop = browser.new_context(viewport={"width": 1280, "height": 900})
            page = open_edition(desktop, url, problems)
            reselect_pristine_edition(page)
            edit_and_scrub(page)
            layers_and_presets(page)
            export_partial_plate(page, directory)
            desktop.close()
            mobile = browser.new_context(is_mobile=True, has_touch=True,
                                         viewport={"width": 390, "height": 760})
            narrow_touch(open_edition(mobile, url, problems))
            mobile.close()
            storage_failure(browser, url, directory, problems)
        browser.close()
    assert not problems, "\n".join(problems)
    print("Verified the isolated HTML offline without console errors or external requests.")


if __name__ == "__main__":
    main()
