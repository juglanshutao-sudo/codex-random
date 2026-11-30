"""Run with python tests/journey.py [--evidence-dir /tmp/atlas-journey]."""

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import struct
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]


@contextmanager
def serve_entry():
    # Only serve the deliverable. Missing inline assets cannot silently resolve
    # from source files lying next to the built page.
    entry = (PROJECT / "index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if self.path != "/index.html":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(entry)))
            self.end_headers()
            self.wfile.write(entry)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            worker.join()


def assert_fits(page):
    size = page.evaluate("""() => ({
        viewport: document.documentElement.clientWidth,
        content: Math.max(document.body.scrollWidth, document.documentElement.scrollWidth)
    })""")
    assert size["viewport"] == page.viewport_size["width"], f"Incorrect viewport: {size}"
    assert size["content"] <= size["viewport"] + 1, f"Horizontal overflow: {size}"


def map_sample(layer):
    return layer.evaluate("""canvas => {
        const sample = document.createElement('canvas');
        sample.width = 160;
        sample.height = 112;
        sample.getContext('2d').drawImage(canvas, 0, 0, sample.width, sample.height);
        return sample.toDataURL();
    }""")


def check_plates(page):
    plates = page.locator("#plate-list button")
    name, route = page.locator("#plate-name"), page.locator("#route-name")
    depth, readout = page.locator("#depth"), page.locator("#depth-value")
    hit = page.locator("#map-hit")
    expect(plates).to_have_count(3)
    names = set()
    for index in range(3):
        plates.nth(index).click()
        expect(name).to_have_text(re.compile(r"\S"))
        title = name.inner_text().strip()
        assert title not in names, f"Plate switch left title at {title!r}"
        names.add(title)
        expect(depth).to_have_value("0")
        default_readout = readout.inner_text()
        expect(route).to_have_text(re.compile(r"\S"))
        original = route.inner_text().strip()
        expect(hit).to_have_attribute("data-source", re.compile(r"^\d+$"))
        source = hit.get_attribute("data-source")
        page.locator("#example").click()
        expect(depth).not_to_have_value("0")
        expect(readout).not_to_have_text(default_readout)
        expect(hit).to_have_attribute("data-source", source)
        expect(route).not_to_have_text(original)
        expect(page.locator("#old-legend")).to_be_visible()
        diverted = route.inner_text().strip()
        assert diverted, f"Missing diverted outlet on {title}"
        page.locator("#reset-depth").click()
        expect(depth).to_have_value("0")
        expect(readout).to_have_text(default_readout)
        expect(route).to_have_text(original)
        expect(page.locator("#old-legend")).to_be_hidden()
        print(f"{title}: {original} → {diverted} → {original}")
    plates.first.click()


def check_controls(page):
    hit, depth = page.locator("#map-hit"), page.locator("#depth")
    source = hit.get_attribute("data-source")
    depth.press("ArrowRight")
    expect(depth).not_to_have_value("0")
    page.locator("#reset-depth").click()
    hit.press("ArrowRight")
    expect(hit).not_to_have_attribute("data-source", source)
    moved = hit.get_attribute("data-source")
    hit.press("Enter")
    expect(hit).to_have_attribute("data-source", moved)
    box = hit.bounding_box()
    hit.click(position={"x": box["width"] * 0.25, "y": box["height"] * 0.75})
    expect(hit).not_to_have_attribute("data-source", moved)
    clicked = hit.get_attribute("data-source")
    page.locator("#rain").click()
    expect(hit).to_have_attribute("data-source", clicked)
    page.locator("#example").click()
    expect(depth).not_to_have_value("0")
    expect(hit).to_have_attribute("data-source", clicked)
    page.locator("#reset-depth").click()
    expect(hit).to_have_attribute("data-source", clicked)
    page.locator("#reset-source").click()
    expect(hit).to_have_attribute("data-source", source)
    for selector in ("#contours", "#basins"):
        toggle = page.locator(selector)
        expect(toggle).to_have_attribute("aria-pressed", re.compile("^(true|false)$"))
        initial = toggle.get_attribute("aria-pressed")
        relief = page.locator("#relief")
        original_map = map_sample(relief)
        toggle.click()
        expect(toggle).to_have_attribute("aria-pressed", str(initial == "false").lower())
        assert map_sample(relief) != original_map, f"{selector} did not redraw the map"
        toggle.click()
        expect(toggle).to_have_attribute("aria-pressed", initial)
        assert map_sample(relief) == original_map, f"{selector} did not restore the map"
    page.locator("#guide").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.locator("#guide-close").click()
    expect(page.get_by_role("dialog")).to_be_hidden()


def check_export(page, evidence):
    with page.expect_download() as pending:
        page.locator("#export").click()
    download = pending.value
    assert download.failure() is None, f"Download failed: {download.failure()}"
    assert download.suggested_filename.lower().endswith(".png"), download.suggested_filename
    with download.path().open("rb") as stream:
        header = stream.read(24)
    assert header[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", header
    dimensions = struct.unpack(">II", header[16:24])
    assert dimensions == (1800, 1440), f"Unexpected PNG dimensions: {dimensions}"
    if evidence:
        download.save_as(evidence / "export.png")
    print(f"PNG: {dimensions[0]} × {dimensions[1]}")


def run(browser, url, evidence):
    issues = []
    origin = urlsplit(url).netloc

    def local_only(route):
        target = urlsplit(route.request.url)
        if target.scheme in ("blob", "data") or (
            target.scheme == "http" and target.netloc == origin
        ):
            route.continue_()
        else:
            issues.append(f"External request: {route.request.url}")
            route.abort()

    for mobile in (False, True):
        width, height = (390, 844) if mobile else (1440, 1000)
        label = "mobile" if mobile else "desktop"
        with browser.new_context(viewport={"width": width, "height": height},
                                 is_mobile=mobile, has_touch=mobile,
                                 service_workers="block") as context:
            context.route("**/*", local_only)
            page = context.new_page()
            page.set_default_timeout(6000)
            page.on("pageerror", lambda error: issues.append(f"JS: {error}"))
            page.on("websocket", lambda socket: issues.append(f"External WebSocket: {socket.url}")
                    if urlsplit(socket.url).netloc != origin else None)
            page.on("console", lambda msg: issues.append(f"Console: {msg.text}")
                    if msg.type == "error" else None)
            page.goto(url, wait_until="networkidle")
            expect(page.locator("#plate-list button")).to_have_count(3)
            assert_fits(page)
            if evidence and not mobile:
                page.screenshot(path=evidence / "desktop.png", full_page=True)
            if mobile:
                page.locator("#plate-list button").last.tap()
                page.locator("#example").tap()
                expect(page.locator("#depth")).not_to_have_value("0")
                assert_fits(page)
                if evidence:
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=evidence / "mobile.png", full_page=True)
            else:
                check_plates(page)
                check_controls(page)
                page.locator("#example").click()
                page.locator("#basins").click()
                expect(page.locator("#change-note")).to_contain_text("已改流")
                if evidence:
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=evidence / "capture.png", full_page=True)
                check_export(page, evidence)
            print(f"{label}: {width} × {height}, no horizontal overflow")
    assert not issues, "\n".join(issues)
    print("No external requests or JavaScript errors.")


def main():
    parser = argparse.ArgumentParser(description="Exercise the standalone Divide Atlas.")
    parser.add_argument("--evidence-dir", type=Path, help="Save page screenshots and exported PNG.")
    parser.add_argument("--chromium", type=Path, help="Use a specific installed Chromium executable.")
    args = parser.parse_args()
    if args.evidence_dir:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)
    executable = args.chromium or shutil.which("chromium") or shutil.which("chromium-browser")
    with serve_entry() as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=executable)
        try:
            run(browser, url, args.evidence_dir)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
