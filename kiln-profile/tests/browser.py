"""Run the standalone instrument in offline Chromium. Add --evidence DIR for WebP previews and an A4 sheet."""

import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from xml.etree import ElementTree as ET

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
BELLY = '#nodes g.hotspot[data-index="3"]'
SVG = "http://www.w3.org/2000/svg"


@contextmanager
def entry_address(entry, use_file):
    if use_file:
        yield entry.as_uri()
        return

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = partial(QuietHandler, directory=str(entry.parent))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/{entry.name}"
        finally:
            server.shutdown()
            thread.join()


def number(locator):
    match = re.search(r"-?[\d,]+(?:\.\d+)?", locator.inner_text())
    assert match, f"Expected a numeric reading in {locator.inner_text()!r}"
    return float(match.group().replace(",", ""))


def ring_center(page, index):
    ring = page.locator(f'#nodes g.hotspot[data-index="{index}"] .ring')
    ring.scroll_into_view_if_needed()
    box = ring.bounding_box()
    assert box, f"Missing handle at index {index}"
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def canvas_digest(page):
    # Both redraw and screenshot are asynchronous. Sample after the scheduled paint.
    return page.locator("#vessel").evaluate("""async canvas => {
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        const {data} = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
        const hash = await crypto.subtle.digest('SHA-256', data);
        return Array.from(new Uint8Array(hash)).join(',');
    }""")


def save_preview(page, directory, name):
    if directory:
        from PIL import Image

        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate("document.fonts.ready")
        with Image.open(BytesIO(page.screenshot(animations="disabled"))) as image:
            image.convert("RGB").save(directory / name, quality=88, method=6)


def export_profile(page, destination):
    with page.expect_download() as event:
        page.locator("#download").click()
    download = event.value
    assert download.suggested_filename.lower().endswith(".svg")
    download.save_as(destination)
    root = ET.parse(destination).getroot()
    assert root.tag == f"{{{SVG}}}svg"
    assert (root.get("width"), root.get("height"), root.get("viewBox")) == (
        "210mm", "297mm", "0 0 210 297",
    ), "Export must print at actual size on A4"
    outer = root.find(".//*[@id='outer-contour']")
    inner = root.find(".//*[@id='inner-contour']")
    assert outer is not None and inner is not None
    assert outer.get("d") != inner.get("d") and all(
        contour.get("d", "").count("L") > 14 for contour in (outer, inner)
    ), "Expected distinct, sampled inner and outer paths"
    bar = root.find(".//*[@id='calibration-bar']")
    assert bar is not None and float(bar.get("x2")) - float(bar.get("x1")) == 50
    water = root.find(".//*[@id='waterline']")
    if water is not None:
        assert float(water.get("x1")) < 0 < float(water.get("x2"))
        assert water.get("y1") == water.get("y2")
    return outer.get("d"), float(water.get("y1")) if water is not None else None


def check_workbench(page, directory, evidence):
    belly = page.locator(BELLY)
    radius = page.locator("#radius-value")
    capacity = page.locator("#capacity")
    water = page.locator("#water")
    result = page.locator("#water-result")
    section = page.locator("#view-section")
    expect(page.locator("#nodes g.hotspot")).to_have_count(7)
    expect(water).to_have_value("500")
    initial_radius, initial_capacity = number(radius), number(capacity)
    default_reading = result.inner_text()
    default_path, default_level = export_profile(page, (evidence or directory) / "profile.svg")
    assert default_level is not None
    save_preview(page, evidence, "desktop.webp")

    x, y = ring_center(page, 3)
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 34, y, steps=8)
    page.mouse.up()
    edited_radius = number(radius)
    assert edited_radius > initial_radius, "Dragging right should expand the belly"
    edited_capacity = number(capacity)
    assert edited_capacity > initial_capacity, "Capacity should increase with the belly radius"
    expect(water).to_have_value("500")
    expect(result).not_to_have_text(default_reading)
    edited_path, edited_level = export_profile(page, directory / "edited.svg")
    assert edited_path != default_path and 0 < edited_level < default_level, (
        f"500 mL should sit lower after expansion, got {default_level} → {edited_level} mm"
    )
    print(f"500 mL in the jar: belly {initial_radius:g} → {edited_radius:g} mm, "
          f"capacity {initial_capacity:,.1f} → {edited_capacity:,.1f} mL, "
          f"water surface above the outside base {default_level:.1f} → {edited_level:.1f} mm.")
    # Compare the same shape and glaze across views so geometry changes cannot mask a broken toggle.
    exterior = canvas_digest(page)
    section.click()
    expect(section).to_have_attribute("aria-pressed", "true")
    assert canvas_digest(page) != exterior, "Section mode must redraw the vessel"
    save_preview(page, evidence, "section.webp")

    belly.press("ArrowLeft")
    assert number(radius) == edited_radius - 1
    belly.press("ArrowRight")
    assert number(radius) == edited_radius
    page.locator("#more").press("Enter")
    assert number(radius) == edited_radius + 1
    page.locator("#less").press("Space")
    assert number(radius) == edited_radius
    page.locator("#reset").click()
    assert number(capacity) == initial_capacity and number(radius) == initial_radius
    expect(result).to_have_text(default_reading)

    samples = page.locator("#samples button")
    expect(samples).to_have_count(3)
    names = set()
    for sample in samples.all():
        sample.click()
        expect(sample).to_have_attribute("aria-pressed", "true")
        expect(water).to_have_value("500")
        names.add(page.locator("#sample-name").inner_text())
    assert len(names) == 3
    page.reload()
    expect(samples.last).to_have_attribute("aria-pressed", "true")
    expect(water).to_have_value("500")
    page.locator("#view-outer").click()
    glaze_name = page.locator("#glaze-name").inner_text()
    original_glaze_view = canvas_digest(page)
    glaze = page.locator('#glazes button[aria-pressed="false"]').first
    glaze.click()
    expect(page.locator("#glaze-name")).not_to_have_text(glaze_name)
    assert canvas_digest(page) != original_glaze_view, "Glaze selection must change the rendering"

    water.fill("5000")
    water.press("Enter")
    expect(result).to_contain_text("溢出")
    _, full_level = export_profile(page, directory / "full.svg")
    assert full_level == number(page.locator("#height")), "Overflow should reach the rim"
    water.fill("0")
    water.press("Tab")
    _, empty_level = export_profile(page, directory / "empty.svg")
    assert empty_level is None, "Empty vessels should have no waterline"
    expect(result).not_to_contain_text("溢出")
    page.locator('[data-water="250"]').click()
    page.reload()
    expect(water).to_have_value("250")


def check_layout(page, evidence):
    guide = page.get_by_role("dialog", name="使用手册")
    launch = page.get_by_role("button", name="使用手册", exact=True)
    point = page.locator("#point")
    for width in (1366, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 870})
        page.reload()
        expect(page.locator("#nodes g.hotspot")).to_have_count(7)
        actual_width = page.evaluate("document.documentElement.scrollWidth")
        assert actual_width <= width, f"At {width}px the page overflows to {actual_width}px"
        if width == 768:
            # An unusually wide bottle lip used to sit under the view buttons at this width.
            page.locator("#samples button").nth(1).click()
            point.select_option("6")
            page.locator("#radius").press("End")
            point.select_option("4")
            page.mouse.click(*ring_center(page, 6))
            expect(point).to_have_value("6")
            expect(page.locator("#radius")).to_have_value("83")
            page.locator("#reset").click()
        if width == 390:
            page.locator("#samples button").nth(1).click()
            page.locator("#view-outer").click()
            save_preview(page, evidence, "mobile.webp")
        launch.click()
        expect(guide).to_be_visible()
        if width >= 768:
            page.locator("#close-guide").click()
        else:
            page.keyboard.press("Escape")
        expect(guide).to_be_hidden()
        if width == 390:
            sample = page.locator("#samples button").last
            sample.click()
            expect(sample).to_have_attribute("aria-pressed", "true")
            # The bowl foot and foot ring have overlapping hit areas. Its exact center must win.
            page.mouse.click(*ring_center(page, 0))
            expect(point).to_have_value("0")


def open_monitored_page(context, address, errors, unexpected_requests):
    def isolate(route):
        url = route.request.url
        if url == address or url.startswith(("blob:", "data:")):
            route.continue_()
        else:
            unexpected_requests.append(url)
            route.abort()

    context.route("**/*", isolate)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    return page


def check_touch(browser, address, errors, unexpected_requests):
    context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, offline=address.startswith("file:"))
    page = open_monitored_page(context, address, errors, unexpected_requests)
    page.goto(address)
    radius = page.locator("#radius")
    expect(radius).to_have_value("65")
    page.evaluate("""() => {
        window.touchEvents = [];
        for (const type of ['pointerdown', 'pointerup', 'pointercancel'])
            document.addEventListener(type, e => {
                if (e.isTrusted && e.pointerType === 'touch') touchEvents.push(e.type);
            }, true);
    }""")
    x, y = ring_center(page, 3)
    cdp = context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 0}]})
    # Multiple physical moves cross the browser's pan threshold and then overshoot the radius limit.
    for distance in range(12, 145, 12):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                 "touchPoints": [{"x": x - distance, "y": y, "id": 0}]})
        if distance >= 132:
            expect(radius).to_have_value("14")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    assert page.evaluate("touchEvents") == ["pointerdown", "pointerup"], "The browser cancelled the handle drag"
    expect(radius).to_have_value("14")
    expect(page.locator("#less")).to_be_disabled()

    page.locator('#samples [data-id="wan"]').tap()
    page.touchscreen.tap(*ring_center(page, 0))
    expect(page.locator("#point")).to_have_value("0")
    expect(radius).to_have_value("28")
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("chromium-browser"))
    parser.add_argument("--evidence", type=Path, help="Save three screenshots and the default profile SVG")
    parser.add_argument("--file", action="store_true",
                        help="Run interactions over file:// on Chromium installations allowing local files")
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        directory = Path(temp)
        # Only the built file is available, independently of the source tree.
        entry = directory / "index.html"
        shutil.copyfile(PROJECT / "index.html", entry)
        browser = pw.chromium.launch(executable_path=args.chromium)
        try:
            errors = []
            unexpected_requests = []
            with entry_address(entry, args.file) as address:
                context = browser.new_context(viewport={"width": 1366, "height": 900}, offline=args.file,
                                              device_scale_factor=1, reduced_motion="reduce", accept_downloads=True)
                page = open_monitored_page(context, address, errors, unexpected_requests)
                page.goto(address)
                check_workbench(page, directory, args.evidence)
                check_layout(page, args.evidence)
                context.close()
                check_touch(browser, address, errors, unexpected_requests)
            # Managed Chromium can block file:// by policy. As an independent isolation check,
            # start the same HTML bytes in an empty origin with networking disabled.
            offline = browser.new_context(offline=True)
            page = open_monitored_page(offline, None, errors, unexpected_requests)
            page.set_content(entry.read_text(encoding="utf-8"))
            expect(page.locator("#nodes g.hotspot")).to_have_count(7)
            page.locator('[data-water="250"]').click()
            expect(page.locator("#water")).to_have_value("250")
            expect(page.locator("#watermark")).to_be_visible()
            _, offline_level = export_profile(page, directory / "offline.svg")
            assert offline_level is not None and offline_level > 0
            offline.close()
            assert not unexpected_requests, f"The single file requested other resources: {unexpected_requests}"
            assert not errors, f"Browser errors: {errors}"
        finally:
            browser.close()
    transport = "file://" if args.file else "loopback HTTP"
    print(f"Passed {transport} mouse, touch and keyboard interactions, SVG downloads, layout and isolated offline HTML.")


if __name__ == "__main__":
    main()
