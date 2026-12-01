"""Exercise the standalone Float Ink page with Chromium, Playwright and Pillow."""
import argparse
import base64
import json
import os
import shutil
from contextlib import ExitStack, contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from PIL import Image, ImageChops, ImageFilter, ImageStat
from playwright.sync_api import Error as BrowserError, expect, sync_playwright

PROJECT = Path(__file__).resolve().parents[1]
STORE = "float-ink.draft.v1"
DROP = (0.39, 0.55)


def ready(page, previous=None):
    page.wait_for_function("""previous => {
        const paper = document.querySelector('#paper');
        return paper && paper.dataset.ready === 'true' && paper.dataset.pending === 'false' &&
            (previous === null || paper.dataset.signature !== previous);
    }""", arg=previous, timeout=45000)
    return page.locator("#paper").get_attribute("data-signature")


def pixels(page):
    png = page.locator("#paper").evaluate("canvas => canvas.toDataURL('image/png').split(',')[1]")
    with Image.open(BytesIO(base64.b64decode(png))) as image:
        return image.convert("RGB")


def position(page, point):
    paper = page.locator("#paper")
    paper.scroll_into_view_if_needed()
    box = paper.bounding_box()
    return (box["x"] + point[0] * box["width"], box["y"] + point[1] * box["height"])


def drag(page, start, end):
    start, end = position(page, start), position(page, end)
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=7)
    page.mouse.up()


def changed(a, b, message):
    assert a.size == b.size
    assert ImageChops.difference(a, b).getbbox(), message


def identical(a, b, message):
    assert a.size == b.size and ImageChops.difference(a, b).getbbox() is None, message


def center_color(image, point):
    x, y = round(image.width * point[0]), round(image.height * point[1])
    return ImageStat.Stat(image.crop((x - 2, y - 2, x + 3, y + 3))).median


def distance(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def check_export(page, folder, preview):
    with page.expect_download(timeout=60000) as result:
        page.locator("#export").click()
    download = result.value
    assert download.suggested_filename.lower().endswith(".png")
    output = folder / "print.png"
    download.save_as(output)
    with Image.open(output) as png:
        assert (png.format, png.size) == ("PNG", (1800, 1200)), (png.format, png.size)
        copy = png.convert("RGB")
    # Compare the full composition at a common scale. Separate interior samples catch
    # exports that re-create the initial bath but omit the user's newly added pigment.
    small = (150, 100)
    reduced = [im.resize(small, Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(1))
               for im in (preview, copy)]
    mean = ImageStat.Stat(ImageChops.difference(*reduced)).mean
    assert max(mean) < 10, f"Export diverged from the preview (mean RGB error {mean})"
    assert distance(center_color(preview, DROP), center_color(copy, DROP)) < 25
    return max(mean)


def screenshot(page, folder, name, mobile=False):
    if folder:
        page.mouse.move(0, 0)
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=folder / name, animations="disabled", full_page=mobile)


def fits_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (
        "Page extends beyond the viewport", page.viewport_size)


def desktop(page, folder, evidence):
    first = ready(page)
    pristine = pixels(page)
    fits_width(page)
    screenshot(page, evidence, "desktop.png")
    expect(page.locator("#undo")).to_be_disabled()
    page.locator("#guide").click()
    expect(page.locator("#manual")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#manual")).to_be_hidden()
    page.locator("#guide").click()
    page.locator("#close-guide").click()
    expect(page.locator("#manual")).to_be_hidden()

    page.locator('#tool-options [data-tool="drop"]').click()
    base_color = center_color(pristine, DROP)
    pigments = page.locator("#pigments [data-color]")
    colors = pigments.evaluate_all("buttons => buttons.map(b => b.dataset.color)")
    hex_colors = {i: tuple(bytes.fromhex(c[1:])) for i, c in enumerate(colors)
                  if len(c) == 7 and c.startswith("#")}
    selection = max(hex_colors, key=lambda i: distance(hex_colors[i], base_color)) if hex_colors else 1
    pigments.nth(selection).click()
    slider = page.locator("#size")
    original_value = slider.input_value()
    slider.focus()
    slider.press("ArrowRight")
    assert slider.input_value() != original_value
    page.mouse.click(*position(page, DROP))
    dropped = ready(page, first)
    drop_pixels = pixels(page)
    assert distance(base_color, center_color(drop_pixels, DROP)) > 24, "Drop missed the pointer location"
    if hex_colors:
        assert distance(hex_colors[selection], center_color(drop_pixels, DROP)) < 25
    export_error = check_export(page, folder, drop_pixels)

    page.locator('#tool-options [data-tool="stylus"]').click()
    drag(page, (0.18, 0.53), (0.72, 0.64))
    pulled = ready(page, dropped)
    pull_pixels = pixels(page)
    changed(drop_pixels, pull_pixels, "Stylus did not move any pixels")

    page.locator('#tool-options [data-tool="comb"]').click()
    drag(page, (0.70, 0.20), (0.44, 0.78))
    combed = ready(page, pulled)
    comb_pixels = pixels(page)
    changed(pull_pixels, comb_pixels, "Comb did not move any pixels")
    page.locator("#undo").click()
    assert ready(page, combed) == pulled
    identical(pixels(page), pull_pixels, "Undo did not restore the preceding pixels")
    page.locator("#redo").click()
    assert ready(page, pulled) == combed
    identical(pixels(page), comb_pixels, "Redo did not restore the comb pixels")

    page.locator('#tool-options [data-tool="drop"]').click()
    paper = page.locator("#paper")
    paper.focus()
    paper.press("ArrowLeft")
    paper.press("ArrowUp")
    paper.press("Space")
    keyed = ready(page, combed)
    key_pixels = pixels(page)
    changed(comb_pixels, key_pixels, "Keyboard drop had no effect")
    page.wait_for_function("key => localStorage.getItem(key) !== null", arg=STORE)
    page.reload()
    assert ready(page) == keyed, "Reload lost the committed recipe"
    identical(pixels(page), key_pixels, "Reload changed the painted pixels")

    previous = keyed
    previous_pixels = key_pixels
    for bath in ("feather", "tide", "clear", "stone"):
        page.locator(f'#presets [data-bath="{bath}"]').click()
        previous = ready(page, previous)
        current_pixels = pixels(page)
        changed(previous_pixels, current_pixels, f"{bath} did not replace the current bath")
        previous_pixels = current_pixels
    for _ in range(4):
        page.locator("#undo").click()
        previous = ready(page, previous)
    assert previous == keyed
    identical(pixels(page), key_pixels, "Undoing a change of bath lost work")
    page.evaluate("key => localStorage.setItem(key, '{')", STORE)
    page.reload()
    assert ready(page) == first, "Corrupted draft did not recover to a new bath"
    identical(pixels(page), pristine, "Recovery failed to render the initial bath")
    print(f"Desktop: drop, stylus, comb, undo/redo, keyboard, reload, four baths, corrupt draft and guide passed. Export maximum channel mean error: {export_error:.2f}/255.")


def capped_history(page):
    # Import a valid full timeline. Bath changes keep the fixture cheap to replay.
    action = {"type": "bath", "id": "tide", "seed": 1847}
    saved = {"format": "float-ink", "version": 1, "base": {"id": "stone", "seed": 1847},
             "history": [action] * 128, "cursor": 128}
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(saved)])
    page.reload()
    signature = ready(page)
    page.mouse.click(*position(page, DROP))
    expect(page.locator("#status")).to_contain_text("128")
    assert ready(page) == signature
    clear = page.locator('#presets [data-bath="clear"]')
    page.once("dialog", lambda d: d.dismiss())
    clear.click()
    assert ready(page) == signature
    page.once("dialog", lambda d: d.accept())
    clear.click()
    assert json.loads(ready(page, signature))["id"] == "clear"
    expect(page.locator("#undo")).to_be_disabled()
    print("Full history: the 129th mark is refused; a fresh bath requires confirmation.")


def mobile(context, page, evidence):
    initial = ready(page)
    pristine = pixels(page)
    fits_width(page)
    screenshot(page, evidence, "mobile.png", mobile=True)
    page.locator('#tool-options [data-tool="drop"]').tap()
    page.touchscreen.tap(*position(page, DROP))
    dropped = ready(page, initial)
    drop_pixels = pixels(page)
    changed(pristine, drop_pixels, "Touch drop had no effect")
    page.locator('#tool-options [data-tool="comb"]').tap()
    session = context.new_cdp_session(page)
    start, end = position(page, (0.22, 0.25)), position(page, (0.74, 0.72))
    for finish in ("touchCancel", "touchEnd"):
        for kind, point in (("touchStart", start), ("touchMove", end), (finish, None)):
            touches = [{"x": point[0], "y": point[1]}] if point else []
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": touches})
            if kind == "touchMove":
                assert ready(page) == dropped, "A drag committed before the finger lifted"
                changed(pixels(page), drop_pixels, "A held drag did not preview its stroke")
        if finish == "touchCancel":
            assert ready(page) == dropped, "Cancellation committed a tool stroke"
            identical(pixels(page), drop_pixels, "Cancellation left a partial stroke")
        else:
            ready(page, dropped)
            changed(pixels(page), drop_pixels, "Touch comb made no change")
    fits_width(page)
    print("Mobile: touch drop, touch comb, cancelled drag and viewport width passed.")



@contextmanager
def serve_one_file(entry):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Test an HTTP URL in place of the standalone offline file")
    parser.add_argument("--evidence", type=Path, help="Save desktop and mobile screenshots here")
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as playwright, TemporaryDirectory() as temp, ExitStack() as servers:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
            args=["--disable-dev-shm-usage"])
        entry_url = args.url
        if not entry_url:
            # Copy just the one deliverable away from all source/assets to verify portability.
            standalone = Path(temp) / "index.html"
            shutil.copyfile(PROJECT / "index.html", standalone)
            entry_url = standalone.as_uri()
            probe = browser.new_page()
            try:
                probe.goto(entry_url, wait_until="commit")
            except BrowserError as error:
                if "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
                    raise
                entry_url = servers.enter_context(serve_one_file(standalone))
                print("Managed Chromium blocked file://. Served the isolated HTML from loopback; all other resources are blocked.")
            finally:
                probe.close()
        for small in (False, True):
            context = browser.new_context(
                viewport={"width": 390, "height": 844} if small else {"width": 1440, "height": 1000},
                device_scale_factor=1, reduced_motion="reduce", has_touch=small, is_mobile=small)
            page = context.new_page()
            # A relative or remote download would defeat the single-file delivery.
            def allow_document_only(route):
                if route.request.url == entry_url or route.request.url.startswith(("blob:", "data:")):
                    route.continue_()
                else:
                    errors.append(f"Unexpected external resource: {route.request.url}")
                    route.abort()
            context.route("**/*", allow_document_only)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.goto(entry_url, wait_until="load")
            if small:
                mobile(context, page, args.evidence)
            else:
                desktop(page, Path(temp), args.evidence)
                capped_history(page)
            context.close()
        browser.close()
    assert not errors, errors
    print("Chromium reported no page or console errors.")


if __name__ == "__main__":
    main()
