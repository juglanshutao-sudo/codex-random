"""Run the standalone HTML in Chromium. Requires Playwright for Python and Pillow.

python tests/browser.py [--evidence DIR] [--chromium /path/to/chromium]

Evidence files are desktop.png, mobile.png (full-page screenshots of the opening
sample), sample-result.png (the sample's actual PNG export at 70% width), and protected-arch.png.
"""

import argparse
import io
import os
import re
import shutil
import tempfile
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
READY_TIMEOUT = 90_000


@contextmanager
def standalone_server():
    document = (ROOT / "index.html").read_bytes()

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
            self.send_header("Content-Length", str(len(document)))
            self.end_headers()
            self.wfile.write(document)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def ready(page):
    expect(page.locator("#stage")).to_have_attribute("data-ready", "true", timeout=READY_TIMEOUT)


def select_view(page, name):
    page.locator(f'button[data-view="{name}"]').click()


def dimensions(page):
    return tuple(page.locator("#surface").evaluate("c => [c.width, c.height]"))


def wait_dimensions(page, size):
    page.wait_for_function(
        """([w, h]) => {
            const c = document.getElementById('surface');
            return c.width === w && c.height === h;
        }""", arg=list(size), timeout=READY_TIMEOUT
    )


def canvas_image(page):
    canvas = page.locator("#surface")
    data = canvas.evaluate("c => Array.from(c.getContext('2d').getImageData(0, 0, c.width, c.height).data)")
    return Image.frombytes("RGBA", dimensions(page), bytes(data))


def set_width(page, percent):
    slider = page.locator("#width")
    slider.focus()
    slider.press("End")
    for _ in range(100 - percent):
        slider.press("ArrowLeft")
    expect(slider).to_have_value(str(percent))
    expect(page.locator("#width-value")).to_contain_text(str(percent))


def upload(page, image, filename):
    data = io.BytesIO()
    image.save(data, format="PNG")
    page.locator("#file").set_input_files({"name": filename, "mimeType": "image/png", "buffer": data.getvalue()})


def export(page, dest):
    with page.expect_download() as event:
        page.locator("#export").click()
    assert event.value.suggested_filename.lower().endswith(".png")
    event.value.save_as(dest)
    with Image.open(dest) as image:
        assert image.format == "PNG"
        return image.convert("RGBA")


def same_pixels(actual, expected, message):
    assert actual.size == expected.size and actual.tobytes() == expected.tobytes(), message


def fixture():
    # Only the middle of the three-column trough has zero horizontal red gradient.
    # Its movement is at most one column per row, so the row minima form one seam.
    image = Image.new("RGBA", (30, 18))
    seam = [8 + y // 3 for y in range(image.height)]
    for y, center in enumerate(seam):
        for x in range(image.width):
            red = 8 * max(abs(x - center) - 1, 0)
            image.putpixel((x, y), (red, y * 4, x, 255))
    carved = Image.new("RGBA", (image.width - 1, image.height))
    for y, cut in enumerate(seam):
        for x in range(carved.width):
            carved.putpixel((x, y), image.getpixel((x + (x >= cut), y)))
    return image, carved, seam


def assert_ordered_rows(actual, source):
    for y in range(source.height):
        columns = []
        for x in range(actual.width):
            color = actual.getpixel((x, y))
            source_x = color[2]  # The fixture encodes the exact original column in blue.
            assert source_x < source.width and color == source.getpixel((source_x, y)), (x, y, color)
            columns.append(source_x)
        assert columns == sorted(set(columns)), f"duplicated or out-of-order pixel in row {y}"


def draw_stroke(page, source, seam):
    surface = page.locator("#surface")
    surface.scroll_into_view_if_needed()
    box = surface.bounding_box()
    assert box and box["width"] > 0 and box["height"] > 0
    for i, y in enumerate(range(5, 12)):
        x = box["x"] + (seam[y] + 0.5) * box["width"] / source.width
        cy = box["y"] + (y + 0.5) * box["height"] / source.height
        page.mouse.move(x, cy)
        if i == 0:
            page.mouse.down()
    page.mouse.up()
    expect(page.locator("#undo")).to_be_enabled()
    ready(page)


def pixel_journey(page, directory):
    source, carved, seam = fixture()
    select_view(page, "paths")
    upload(page, source, "bending-trough.png")
    wait_dimensions(page, source.size)
    ready(page)
    expect(page.locator("#source-caption")).to_contain_text("bending-trough")

    select_view(page, "result")
    set_width(page, 100)
    wait_dimensions(page, source.size)
    same_pixels(canvas_image(page), source, "100% result must match every source pixel")
    set_width(page, 97)
    wait_dimensions(page, carved.size)
    same_pixels(canvas_image(page), carved, "29-pixel result must remove the unique bending seam")

    set_width(page, 70)
    wait_dimensions(page, (21, 18))
    expect(page.locator("#pixel-size")).to_contain_text(re.compile(r"21\s*×\s*18"))
    result = canvas_image(page)
    assert_ordered_rows(result, source)
    select_view(page, "paths")
    wait_dimensions(page, source.size)
    paths = canvas_image(page)
    for y in range(source.height):
        kept = {result.getpixel((x, y))[2] for x in range(result.width)}
        marked = {x for x in range(source.width) if paths.getpixel((x, y)) != source.getpixel((x, y))}
        assert marked == set(range(source.width)) - kept, f"misaligned path overlay in row {y}"
    same_pixels(export(page, directory / "fixture-paths.png"), result, "paths export must contain carved pixels")
    select_view(page, "crop")
    wait_dimensions(page, result.size)
    crop = canvas_image(page)
    offset = crop.getpixel((0, 0))[2]
    assert offset in {4, 5}, "crop must be centered"
    same_pixels(crop, source.crop((offset, 0, offset + 21, 18)), "straight crop has incorrect pixels")
    assert crop.tobytes() != result.tobytes(), "fixture must distinguish center cropping from carving"
    same_pixels(export(page, directory / "fixture-crop.png"), result, "crop view export must contain carved pixels")

    set_width(page, 97)
    select_view(page, "paths")
    wait_dimensions(page, source.size)
    page.locator("#brush").click()
    page.locator("#brush-size").press("Home")
    draw_stroke(page, source, seam)
    select_view(page, "result")
    wait_dimensions(page, carved.size)
    protected = canvas_image(page)
    assert_ordered_rows(protected, source)
    assert protected.tobytes() != carved.tobytes(), "protection must reroute the unique seam"
    page.locator("#brush").click()
    page.locator("#undo").click()
    ready(page)
    select_view(page, "result")
    wait_dimensions(page, carved.size)
    same_pixels(canvas_image(page), carved, "undo must restore the original carve")
    page.locator("#brush").click()
    draw_stroke(page, source, seam)
    page.locator("#surface").press("Space")
    ready(page)
    page.locator("#clear").click()
    ready(page)
    expect(page.locator("#undo")).to_be_disabled()
    select_view(page, "result")
    wait_dimensions(page, carved.size)
    same_pixels(canvas_image(page), carved, "clear must erase all protection")


def import_journey(page):
    select_view(page, "paths")
    previous_status = page.locator("#status").inner_text()
    page.locator("#file").set_input_files({"name": "damaged.png", "mimeType": "image/png", "buffer": b"not a PNG"})
    expect(page.locator("#status")).not_to_have_text(previous_status)
    expect(page.locator("#status")).to_have_text(re.compile(r"无法|失败|无效|invalid|could not|unable", re.I))
    ready(page)
    expect(page.locator("#source-caption")).to_contain_text("bending-trough")

    for name, original, processing in [
        ("panorama.png", (1280, 120), (640, 60)),
        ("portrait.png", (40, 960), (20, 480)),
    ]:
        upload(page, Image.new("RGB", original, (36, 65, 99)), name)
        wait_dimensions(page, processing)
        ready(page)

    alpha = Image.new("RGBA", (7, 4), (13, 100, 220, 0))
    alpha.putpixel((5, 2), (77, 99, 122, 255))
    upload(page, alpha, "transparent.png")
    wait_dimensions(page, alpha.size)
    ready(page)
    select_view(page, "result")
    set_width(page, 100)
    wait_dimensions(page, alpha.size)
    flattened = Image.alpha_composite(Image.new("RGBA", alpha.size, "white"), alpha)
    same_pixels(canvas_image(page), flattened, "transparent input must be composited on opaque white")


def status_race(page):
    # Start a fresh, full-size job, then issue a newer import error.
    page.locator("button.sample").nth(2).click()
    expect(page.locator("#source-caption")).to_have_text("梦莲湖")
    expect(page.locator("#stage")).to_have_attribute("data-ready", "false")
    page.locator("#file").set_input_files({"name": "bad.png", "mimeType": "image/png", "buffer": b"broken"})
    expect(page.locator("#status")).to_contain_text("无法读取")
    ready(page)
    expect(page.locator("#status")).to_contain_text("无法读取")


def arch_evidence(page, destination):
    set_width(page, 70)
    page.locator("#brush").click()
    box = page.locator("#surface").bounding_box()
    points = [(0.485, 0.61), (0.485, 0.39), (0.525, 0.20), (0.58, 0.145),
              (0.675, 0.16), (0.72, 0.34), (0.79, 0.49), (0.84, 0.66)]
    for i, (x, y) in enumerate(points):
        page.mouse.move(box["x"] + x * box["width"], box["y"] + y * box["height"], steps=3)
        if i == 0:
            page.mouse.down()
    page.mouse.up()
    ready(page)
    page.locator("#brush").click()
    expect(page.locator("#brush")).to_have_attribute("aria-pressed", "false")
    page.screenshot(path=destination / "protected-arch.png", full_page=True)


def open_page(browser, origin, errors, **options):
    context = browser.new_context(accept_downloads=True, **options)
    context.set_default_timeout(10_000)

    def route(request):
        url = urlsplit(request.request.url)
        if url.scheme in {"http", "https"} and request.request.url not in {
            origin + "/index.html", origin + "/favicon.ico"
        }:
            errors.append("unexpected resource request " + request.request.url)
            request.abort()
        else:
            request.continue_()

    context.route("**/*", route)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin + "/index.html")
    ready(page)
    return page


def mobile_journey(browser, origin, errors, evidence):
    page = open_page(browser, origin, errors, viewport={"width": 390, "height": 844}, is_mobile=True,
                     has_touch=True, device_scale_factor=1)
    if evidence:
        page.screenshot(path=evidence / "mobile.png", full_page=True)
    size = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    assert size[0] <= size[1] == 390, f"mobile document overflow: {size}"
    slider = page.locator("#width")
    for _ in range(12):
        page.keyboard.press("Tab")
        if slider.evaluate("el => el === document.activeElement"):
            break
    expect(slider).to_be_in_viewport()
    expect(slider).to_be_focused()
    slider.press("Home")
    expect(slider).to_have_value("55")
    select_view(page, "result")
    page.locator("#help").click()
    expect(page.locator("#guide")).to_be_visible()
    page.locator("#close-help").click()
    expect(page.locator("#guide")).to_be_hidden()
    with page.expect_file_chooser() as chooser:
        page.locator("#import-mobile").click()
    assert chooser.value.element.get_attribute("id") == "file"
    page.context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM") or shutil.which("chromium"))
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, standalone_server() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--disable-background-networking"])
        errors = []
        page = open_page(browser, origin, errors, viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        if args.evidence:
            page.screenshot(path=args.evidence / "desktop.png", full_page=True)
            select_view(page, "paths")
            w, h = dimensions(page)
            set_width(page, 70)
            exported = export(page, args.evidence / "sample-result.png")
            assert exported.size == (int(w * 0.70 + 0.5), h)
            with Image.open(args.evidence / "sample-result.png") as credited:
                assert "Daniel Schwen" in str(credited.text)
                assert "Golden Gate Bridge by night" in str(credited.text)
                assert "creativecommons.org/licenses/by-sa/3.0/" in str(credited.text)
        samples = page.locator("button.sample")
        assert samples.count() >= 2, "expected multiple sample choices"
        caption = page.locator("#source-caption").inner_text()
        samples.nth(1).click()
        expect(page.locator("#source-caption")).not_to_have_text(caption)
        ready(page)
        if args.evidence:
            arch_evidence(page, args.evidence)
        pixel_journey(page, Path(temp))
        import_journey(page)
        status_race(page)
        page.context.close()
        mobile_journey(browser, origin, errors, args.evidence)
        browser.close()
        assert not errors, errors
    print("Browser checks passed for desktop, mobile, import, preview, protection, undo and PNG export.")


if __name__ == "__main__":
    main()
