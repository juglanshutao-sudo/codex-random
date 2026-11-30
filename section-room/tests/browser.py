"""Run with python tests/browser.py after python build.py. Requires Playwright and Chromium."""

import base64
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import struct
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def local_server():
    handler = partial(QuietHandler, directory=str(PROJECT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def sinogram_rows(page):
    # Exclude the angle pointer and axis labels. Wait for the scheduled canvas paint.
    return page.locator("#sinogram").evaluate("""async canvas => {
        await new Promise(resolve => requestAnimationFrame(resolve));
        const x = Math.floor(canvas.width * 0.35);
        const width = Math.floor(canvas.width * 0.35);
        const {data} = canvas.getContext('2d').getImageData(x, 0, width, canvas.height);
        return Array.from({length: canvas.height}, (_, y) => {
            let intensity = 0;
            for (let i = y * width * 4; i < (y + 1) * width * 4; i += 4) {
                intensity += data[i] + data[i + 1] + data[i + 2];
            }
            return intensity;
        });
    }""")


def export_png(page, directory, view):
    with page.expect_download() as event:
        page.locator("#save").click()
    download = event.value
    assert download.suggested_filename.endswith(".png"), download.suggested_filename
    target = Path(directory) / f"{view}.png"
    download.save_as(target)
    data = target.read_bytes()
    assert data[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", f"Invalid {view} PNG header"
    assert struct.unpack(">II", data[16:24]) == (960, 900), f"Invalid {view} PNG dimensions"
    return base64.b64encode(data).decode("ascii")


def compare_plates(page, recon, model):
    # Compare the slice itself. Labels outside this region differ between modes.
    differences = page.evaluate("""async encoded => {
        async function pixels(data) {
            const image = new Image();
            image.src = 'data:image/png;base64,' + data;
            await image.decode();
            const canvas = document.createElement('canvas');
            canvas.width = canvas.height = 300;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(image, 330, 280, 300, 300, 0, 0, 300, 300);
            return ctx.getImageData(0, 0, 300, 300).data;
        }
        const [a, b] = await Promise.all(encoded.map(pixels));
        let count = 0;
        for (let i = 0; i < a.length; i += 4) {
            if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2]) count++;
        }
        return count;
    }""", [recon, model])
    assert differences > 100, f"Exported slice interiors differ at only {differences} pixels"


def check_acquisition(page, directory):
    count = page.locator("#count")
    angle = page.locator("#angle")
    capture = page.locator("#capture")
    scan = page.locator("#scan")
    expect(count).to_have_text("45")
    page.locator("#reset").click()
    expect(count).to_have_text("0")
    expect(page.locator("#empty")).to_be_visible()
    expect(page.locator("#save")).to_be_disabled()

    angle.press("Home")
    expect(page.locator("#angle-value")).to_have_text("0°")
    empty = sinogram_rows(page)
    capture.press("Enter")
    expect(count).to_have_text("1")
    expect(capture).to_be_disabled()
    first = sinogram_rows(page)
    angle.press("ArrowRight")
    expect(page.locator("#angle-value")).to_have_text("2°")
    expect(capture).to_be_enabled()
    expect(count).to_have_text("1")
    capture.press("Space")
    expect(count).to_have_text("2")
    second = sinogram_rows(page)
    zero_rows = {i for i, (a, b) in enumerate(zip(empty, first)) if a != b}
    two_rows = {i for i, (a, b) in enumerate(zip(first, second)) if a != b}
    assert zero_rows and two_rows and zero_rows.isdisjoint(two_rows), (
        f"Expected distinct visible rows for 0° and 2°, got {zero_rows} and {two_rows}"
    )
    angle.press("Home")
    expect(capture).to_be_disabled()
    expect(count).to_have_text("2")

    specimens = page.locator("#specimens button")
    expect(specimens).to_have_count(3)
    specimens.nth(1).click()
    expect(specimens.nth(1)).to_have_attribute("aria-pressed", "true")
    expect(count).to_have_text("45")
    specimens.first.click()
    expect(specimens.first).to_have_attribute("aria-pressed", "true")
    expect(count).to_have_text("2")
    angle.press("Home")
    expect(capture).to_be_disabled()
    angle.press("ArrowRight")
    expect(capture).to_be_disabled()

    scan.click()
    page.wait_for_function("Number(document.querySelector('#count').textContent) >= 5")
    scan.click()
    paused = count.inner_text()
    assert 5 <= int(paused) < 90, f"Unexpected pause count {paused}"
    # Span several acquisition intervals to verify the timer actually stopped.
    page.wait_for_timeout(500)
    expect(count).to_have_text(paused)
    scan.click()
    expect(count).to_have_text("90", timeout=45_000)
    expect(scan).to_be_disabled()
    expect(capture).to_be_disabled()

    expect(page.locator("#recon-view")).to_have_attribute("aria-pressed", "true")
    recon = export_png(page, directory, "reconstruction")
    page.locator("#model-view").click()
    expect(page.locator("#model-view")).to_have_attribute("aria-pressed", "true")
    model = export_png(page, directory, "model")
    compare_plates(page, recon, model)
    page.locator("#recon-view").click()
    expect(count).to_have_text("90")


def check_layout(page):
    for width in (1440, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        guide = page.locator("#guide")
        page.locator("#guide-open").click()
        expect(guide).to_be_visible()
        page.keyboard.press("Escape")
        expect(guide).to_be_hidden()
        expect(page.locator("#guide-open")).to_be_focused()
        doc_width = page.evaluate("document.documentElement.scrollWidth")
        assert doc_width <= width, f"Viewport {width}px overflows to {doc_width}px"


def main():
    with local_server() as origin, tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN") or shutil.which("chromium"))
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            external = []
            errors = []

            def restrict_network(route):
                url = urlsplit(route.request.url)
                if url.scheme in ("data", "blob") or (url.scheme, url.netloc) == ("http", urlsplit(origin).netloc):
                    route.continue_()
                else:
                    external.append(route.request.url)
                    route.abort()

            context.route("**/*", restrict_network)
            page = context.new_page()
            page.on("pageerror", lambda err: errors.append(str(err)))
            response = page.goto(origin + "/index.html")
            assert response and response.ok, "Could not load generated index.html"
            check_acquisition(page, directory)
            check_layout(page)
            assert not errors, f"Uncaught page errors: {errors}"
            assert not external, f"External requests: {external}"
        finally:
            browser.close()
    print("Browser smoke tests passed (acquisition, specimen sessions, sinogram, exports, guide, layout, network).")


if __name__ == "__main__":
    main()
