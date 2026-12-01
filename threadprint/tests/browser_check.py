"""Exercise the built, offline studio in Chromium. See README for setup."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import math
import os
import re
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlsplit
from threading import Thread

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def local_files(folder):
    class QuietFiles(SimpleHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

    handler = partial(QuietFiles, directory=str(folder))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def input_png(blank=False):
    image = Image.new("RGB", (96, 128), "white")
    if not blank:
        draw = ImageDraw.Draw(image)
        draw.ellipse((12, 24, 82, 102), fill="black")
        draw.ellipse((32, 41, 62, 82), fill="white")
    data = BytesIO()
    image.save(data, "PNG")
    return {"name": "blank.png" if blank else "oval.png",
            "mimeType": "image/png", "buffer": data.getvalue()}


def confirm_ready(page):
    expect(page.locator("#export")).to_be_enabled(timeout=15_000)
    page.evaluate("document.fonts.ready")
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def total(page):
    return int(page.locator("#scrub").get_attribute("max"))


def current(page):
    return int(page.locator("#scrub").input_value())


def pixels(page):
    return page.locator("#board").evaluate("canvas => canvas.toDataURL()")


def capture(page, folder, name):
    if folder:
        # Preserve the appearance of fine thread while keeping repository size small.
        image = Image.open(BytesIO(page.screenshot(full_page=True, animations="disabled")))
        image.save(folder / (name + ".webp"), quality=94, method=6)


def fit_viewport(page):
    dimensions = page.evaluate("""() => ({
        viewport: innerWidth, page: document.documentElement.scrollWidth,
        board: document.querySelector('#board').getBoundingClientRect().toJSON()
    })""")
    assert dimensions["page"] <= dimensions["viewport"] + 1, dimensions
    board = dimensions["board"]
    assert board["width"] >= 240 and board["height"] >= 240, dimensions


def check_booklet(browser, url, expected_segments, pins, pdf_output=None):
    page = browser.new_page()
    page.goto(url)
    expect(page.locator("h1").first).to_contain_text("绕线定位图")
    expect(page.locator(".pin")).to_have_count(pins)
    expect(page.locator("td[data-step]")).to_have_count(expected_segments)
    ends = page.locator("td[data-step]").all_text_contents()
    labels = [int(n) for n in ends]
    assert all(1 <= n <= pins for n in labels)
    steps = page.locator("td[data-step]").evaluate_all("cells => cells.map(c => Number(c.dataset.step))")
    assert steps == list(range(1, expected_segments + 1))
    carries = [int(n) for n in page.locator(".carry").all_text_contents()]
    assert carries == ([1] + labels)[0:expected_segments:12]
    path = [1] + labels
    net = sum(0.180 * math.sin(math.pi * abs(a - b) / pins) for a, b in zip(path, path[1:]))
    expect(page.locator(".spec")).to_contain_text(f"{net:.2f} m")
    assert page.locator(".template .guide").get_attribute("r") == "90"
    page.emulate_media(media="print")
    mm = page.locator(".template").evaluate("el => el.getBoundingClientRect().width * 25.4 / 96")
    assert abs(mm - 194) < 0.1, mm
    pdf = page.pdf(prefer_css_page_size=True)
    # Chromium writes a separate, uncompressed Page dictionary for each sheet.
    printed_pages = len(re.findall(rb"/Type\s*/Page\b", pdf))
    assert printed_pages == page.locator("article.sheet").count(), printed_pages
    if pdf_output:
        pdf_output.write_bytes(pdf)
    page.close()
    return {"segments": expected_segments, "pins": pins, "net_m": round(net, 2),
            "printed_pages": printed_pages}


def download_booklet(page, browser, folder, expected_segments, pins, pdf_output=None):
    with page.expect_download() as event:
        page.locator("#export").click()
    download = event.value
    assert download.suggested_filename.endswith(".html")
    destination = folder / "threadprint-booklet.html"
    download.save_as(destination)
    with local_files(folder) as address:
        return check_booklet(browser, f"{address}/{destination.name}", expected_segments, pins, pdf_output)


def studio(browser, url, evidence, temp):
    context = browser.new_context(viewport={"width": 1440, "height": 990}, accept_downloads=True)
    page = context.new_page()
    errors, remote_requests = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def observe_request(request):
        target = urlsplit(request.url)
        if target.scheme in ("http", "https") and target.netloc != urlsplit(url).netloc:
            remote_requests.append(request.url)

    context.on("request", observe_request)
    page.goto(url)
    confirm_ready(page)
    expect(page.locator("[data-id=luna]")).to_have_attribute("aria-pressed", "true")
    initial_count = total(page)
    assert initial_count > 1
    fit_viewport(page)
    capture(page, evidence, "desktop")
    sample = None
    if evidence:
        sample = download_booklet(page, browser, temp, initial_count, 144, evidence / "luna-A4.pdf")
    thread = pixels(page)
    page.locator("#mode-source").click()
    expect(page.locator("#mode-source")).to_have_attribute("aria-pressed", "true")
    page.wait_for_function("url => document.querySelector('#board').toDataURL() !== url", arg=thread)
    page.locator("#mode-thread").click()
    expect(page.locator("#mode-thread")).to_have_attribute("aria-pressed", "true")

    page.locator("#guide").click()
    expect(page.locator("#manual")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#manual")).to_be_hidden()
    expect(page.locator("#guide")).to_be_focused()

    page.locator("[data-id=ginkgo]").click()
    confirm_ready(page)
    expect(page.locator("[data-id=ginkgo]")).to_have_attribute("aria-pressed", "true")
    page.locator("[data-pins='96']").click()
    confirm_ready(page)
    expect(page.locator("[data-pins='96']")).to_have_attribute("aria-pressed", "true")
    page.locator("#limit").focus()
    page.keyboard.press("Home")
    confirm_ready(page)
    cap = int(page.locator("#limit").input_value())
    page.wait_for_function("cap => Number(document.querySelector('#scrub').max) <= cap", arg=cap)
    assert 0 < total(page) <= cap

    scrub = page.locator("#scrub")
    scrub.focus()
    page.keyboard.press("Home")
    assert current(page) == 0
    assert scrub.evaluate("el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'")
    page.keyboard.press("ArrowRight")
    assert current(page) > 0
    start = current(page)
    page.locator("#play").click()
    page.wait_for_function("start => Number(document.querySelector('#scrub').value) > start", arg=start)
    page.locator("#play").click()
    stopped_at = current(page)
    page.wait_for_timeout(150)
    assert current(page) == stopped_at
    bounds = scrub.bounding_box()
    scrub.click(position={"x": bounds["width"] * 0.48, "y": bounds["height"] / 2})
    stopped_at = current(page)
    assert 0 < stopped_at < total(page)
    capture(page, evidence, "replay")
    saved_length = page.locator("#length").inner_text()
    page.wait_for_timeout(500)  # allow a debounced local save to finish before navigation
    page.reload()
    confirm_ready(page)
    expect(page.locator("[data-id=ginkgo]")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("[data-pins='96']")).to_have_attribute("aria-pressed", "true")
    assert current(page) == stopped_at
    assert page.locator("#length").inner_text() == saved_length
    assert int(page.locator("#limit").input_value()) == cap

    upload = page.locator("#upload")
    upload.set_input_files(input_png())
    confirm_ready(page)
    expect(page.locator("#plate-name")).to_have_text("oval")
    confirm_ready(page)
    expect(page.locator("#specimens [aria-pressed=true]")).to_have_count(0)
    imported_count = total(page)
    assert imported_count > 1
    original_length = page.locator("#length").inner_text()
    # Restore a locally imported image as well as its parameters.
    page.reload()
    confirm_ready(page)
    expect(page.locator("#plate-name")).to_have_text("oval")
    assert total(page) == imported_count and page.locator("#length").inner_text() == original_length
    scrub.focus()
    page.keyboard.press("Home")
    page.keyboard.press("ArrowRight")
    assert 0 < current(page) < imported_count
    # Exporting halfway through playback must still preserve the full pattern.
    booklet = download_booklet(page, browser, temp, imported_count, 96)

    upload.set_input_files({"name": "damaged.png", "mimeType": "image/png", "buffer": b"bad raster"})
    expect(page.locator("#status")).to_have_attribute("data-error", "true")
    expect(page.locator("#status")).to_contain_text("无法读取")
    expect(page.locator("#export")).to_be_enabled()
    assert total(page) == imported_count
    upload.set_input_files(input_png(blank=True))
    expect(page.locator("#plate-name")).to_have_text("blank")
    expect(page.locator("#status")).to_contain_text("未生成线段")
    expect(page.locator("#export")).to_be_disabled()
    assert total(page) == 0
    expect(page.locator("#play")).to_be_disabled()
    page.locator("[data-id=nautilus]").click()
    confirm_ready(page)
    assert total(page) > 0
    assert not errors, errors
    assert not remote_requests, remote_requests
    context.close()
    return {"default_segments": initial_count, "saved_replay_step": stopped_at,
            "booklet": booklet, "sample_pdf": sample}


def touch(browser, url, evidence):
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, device_scale_factor=1, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    confirm_ready(page)
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    fit_viewport(page)
    capture(page, evidence, "mobile")
    page.locator("[data-id=nautilus]").tap()
    confirm_ready(page)
    expect(page.locator("[data-id=nautilus]")).to_have_attribute("aria-pressed", "true")
    page.locator("#mode-source").tap()
    expect(page.locator("#mode-source")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#guide")).to_have_accessible_name("绕线指南")
    page.locator("#guide").tap()
    expect(page.locator("#manual")).to_be_visible()
    page.locator("#close-guide").tap()
    expect(page.locator("#manual")).to_be_hidden()
    for width in (320, 730, 768, 1024):
        page.set_viewport_size({"width": width, "height": 844})
        fit_viewport(page)
    assert not errors, errors
    context.close()


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--url", help="URL override; default serves the built index.html on loopback")
    args.add_argument("--screenshots", type=Path, help="write real UI captures into this directory")
    options = args.parse_args()
    if options.screenshots:
        options.screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        chromium = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
        browser = pw.chromium.launch(executable_path=chromium, args=["--no-sandbox"])
        with local_files(ROOT) as local:
            url = options.url or f"{local}/index.html"
            report = studio(browser, url, options.screenshots, Path(temp))
            touch(browser, url, options.screenshots)
        print(json.dumps({"chromium": browser.version, "desktop": report, "mobile": "390x844"}, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
