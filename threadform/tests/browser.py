"""Test the built index.html via file://. Requires Python Playwright, Pillow and Chromium.

Run python tests/browser.py [--captures DIR] [--chromium PATH] from the project.
When Chromium's enterprise policy blocks local navigation, load the lone file
from loopback HTTP, then take Chromium offline and replay that document on reload.
"""

import argparse
import csv
import io
import math
import shutil
import tempfile
import threading
import xml.etree.ElementTree as ET
from contextlib import ExitStack, contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import Error, expect, sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
NS = {"s": "http://www.w3.org/2000/svg"}


@contextmanager
def standalone_server(directory):
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=directory)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def ready(page):
    expect(page.locator("#view-photo")).to_be_enabled(timeout=60_000)


def value(page, name):
    return int(page.locator(f"#{name}").inner_text())


def capture(page, directory, name, full=False):
    if directory:
        page.screenshot(path=directory / f"{name}.png", full_page=full, animations="disabled")


def check_width(page, width):
    actual = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    assert actual == [width, width], f"Unexpected document or viewport width {actual}"


def choose(page, field, selection):
    if field in ("pins", "budget"):
        details = page.locator("#param-details")
        if not details.evaluate("el => el.open"):
            details.locator("summary").click()
    page.locator(f'[data-{field}="{selection}"]').click()


def download(page, fmt, expected_steps=None):
    page.locator("#export").click()
    with page.expect_download() as event:
        page.locator(f"#download-{fmt}").click()
    file = event.value
    steps = value(page, "current") if expected_steps is None else expected_steps
    assert file.suggested_filename.endswith(f'-{steps}段.{fmt}'), file.suggested_filename
    assert file.failure() is None
    expect(page.locator("#export-dialog")).to_be_hidden()
    return file.path().read_bytes()


def csv_rows(content):
    return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))


def rows_for(page):
    return csv_rows(download(page, "csv"))


def segments(rows):
    return [(int(row["from_pin"]), int(row["to_pin"])) for row in rows]


def validate_exports(page, count, rows=None, drawing=None):
    """Check both physical exports independently using the 200 mm circle specified in the UI."""
    step = value(page, "current")
    if rows is None:
        rows = rows_for(page)
    if drawing is None:
        drawing = ET.fromstring(download(page, "svg"))
    lines = drawing.findall('.//s:g[@id="thread"]/s:line', NS)
    pins = drawing.findall('.//s:g[@id="pins"]/s:circle', NS)
    assert drawing.tag == f'{{{NS["s"]}}}svg' and len(lines) == len(rows) == step
    assert len(pins) == count
    _, _, width, height = map(float, drawing.attrib["viewBox"].split())
    for key, extent in (("width", width), ("height", height)):
        printed = drawing.attrib[key]
        assert printed.endswith("mm") and float(printed[:-2]) == extent
    title = page.locator("#art-title").inner_text()
    assert title in drawing.findtext("s:title", namespaces=NS)

    def coords(pin):
        angle = math.tau * (pin - 1) / count
        return 100 * math.sin(angle), -100 * math.cos(angle)

    for n, pin in enumerate(pins, 1):
        assert pin.attrib["id"] == f"pin-{n:03}"
        expected = coords(n)
        assert math.dist(expected, [float(pin.attrib[k]) for k in ("cx", "cy")]) < 0.00001

    previous, millimetres = 1, 0.0
    for n, (row, line) in enumerate(zip(rows, lines), 1):
        start, end = int(row["from_pin"]), int(row["to_pin"])
        assert int(row["step"]) == n and row["source"] == title
        assert start == previous and 1 <= end <= count and start != end
        a, b = coords(start), coords(end)
        vertices = [float(line.attrib[k]) for k in ("x1", "y1", "x2", "y2")]
        assert math.dist((*a, *b), vertices) < 0.00001
        chord = math.dist(a, b)
        millimetres += chord
        assert abs(float(row["chord_mm"]) - chord) <= 0.00501
        assert abs(float(row["cumulative_cm"]) - millimetres / 10) <= 0.00501
        previous = end
    assert abs(float(page.locator("#length").inner_text()) - millimetres / 1000) <= 0.00501
    assert value(page, "from") == int(rows[-1]["from_pin"]) and value(page, "to") == previous
    return segments(rows)


def compare_repair(issued, corrected_rows, drawing, count, locked, closed):
    revised = segments(corrected_rows)
    assert len(issued) == len(revised)
    chord_lines = drawing.findall('.//s:g[@id="thread"]/s:line', NS)
    info = drawing.find('.//s:metadata[@id="repair"]', NS)
    assert int(info.attrib["data-locked-steps"]) == locked and len(chord_lines) == len(issued)
    assert set(map(int, info.attrib["data-closed-pins"].split())) == closed
    svg_ids = {el.attrib["id"] for el in drawing.iter() if "id" in el.attrib}
    assert {n for n in svg_ids if n.startswith("closed-")} == {f"closed-{pin:03}" for pin in closed}
    changed_destinations = set()
    for step, (old, new, row, line) in enumerate(zip(issued, revised, corrected_rows, chord_lines), 1):
        assert (int(row["original_from_pin"]), int(row["original_to_pin"])) == old
        assert int(row["locked_steps"]) == locked and set(map(int, row["closed_pins"].split())) == closed
        if step <= locked:
            assert old == new
            revision = "locked"
        else:
            assert new[1] not in closed
            if old[1] in closed:
                changed_destinations.add(new[1])
            else:
                assert old[1] == new[1]
            gap = abs(new[1] - new[0])
            assert min(gap, count - gap) >= math.ceil(count / 24)
            revision = "rerouted" if old != new else "retained"
        assert row["revision"] == line.attrib["data-revision"] == revision, (step, revision, row)
    assert {n for n in svg_ids if n.startswith("replacement-")} == {
        f"replacement-{pin:03}" for pin in changed_destinations
    }


def repair_journey(page, issued, captures):
    count = int(page.locator('[data-pins][aria-pressed="true"]').get_attribute("data-pins"))
    total = len(issued)
    lock = page.locator("#lock-step")
    center = page.locator("#closed-center")
    locked, midpoint = int(lock.input_value()), int(center.input_value())
    closed = {(midpoint - 1 + offset) % count + 1 for offset in range(-2, 3)}
    changed = [i for i, (_, end) in enumerate(issued, 1) if i > locked and end in closed]
    assert 0 < locked < total and len(changed) >= 2
    page.locator("#repair-go").click()
    expect(page.locator("#repair-actions")).to_be_visible()
    expect(page.locator("#repair-summary")).to_contain_text(str(len(changed)))
    expect(page.locator("#repair-summary")).to_contain_text(f"第 {changed[0]} 段")
    assert value(page, "current") == changed[0] and value(page, "total") == total
    expect(lock).to_be_disabled()
    expect(center).to_be_disabled()
    page.locator("#repair-next").click()
    assert value(page, "current") == changed[1]
    page.locator("#repair-prev").click()
    assert value(page, "current") == changed[0]
    capture(page, captures, "repaired", full=True)

    # At a comparison step, both repair downloads must contain the complete work order.
    exported = download(page, "csv", total)
    corrected_rows = csv_rows(exported)
    drawing = ET.fromstring(download(page, "svg", total))
    compare_repair(issued, corrected_rows, drawing, count, locked, closed)
    print(f"Verified {total} steps with the first {locked} locked, {len(changed)} changed "
          f"destinations and closed pins {sorted(closed)}.")
    page.reload()
    ready(page)
    expect(page.locator("#repair-actions")).to_be_visible()
    assert int(lock.input_value()) == locked and int(center.input_value()) == midpoint
    assert value(page, "current") == changed[0]
    assert download(page, "csv", total) == exported
    page.locator("#scrub").press("End")
    validate_exports(page, count, rows=corrected_rows, drawing=drawing)
    page.locator("#repair-undo").click()
    expect(page.locator("#repair-actions")).to_be_hidden()
    page.locator("#scrub").press("End")
    assert segments(rows_for(page)) == issued

    # Leave one unworked segment and choose an unrelated closure, crossing 001 when possible.
    lock.fill(str(total - 1))
    other = 1 if issued[-1][1] not in (count - 1, count, 1, 2, 3) else count // 2
    center.fill(str(other))
    preview = [(other - 1 + offset) % count + 1 for offset in range(-2, 3)]
    assert list(map(int, page.locator("#closed-range").inner_text().split(" · "))) == preview
    page.locator("#repair-go").click()
    expect(page.locator("#repair-summary")).to_contain_text("照原谱继续")
    page.locator("#scrub").press("End")
    assert segments(rows_for(page)) == issued
    if page.locator("#repair-undo").is_visible():
        expect(page.locator("#repair-prev")).to_be_disabled()
        expect(page.locator("#repair-next")).to_be_disabled()
        page.locator("#repair-undo").click()
    expect(lock).to_be_enabled()


def keyboard_dialogs(page):
    help_button = page.locator("#help")
    # This is the first interactive item in the document's normal tab order.
    page.keyboard.press("Tab")
    expect(help_button).to_be_focused()
    help_button.press("Enter")
    expect(page.locator("#help-dialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(help_button).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#export")).to_be_focused()
    page.keyboard.press("Space")
    dialog = page.locator("#export-dialog")
    expect(dialog.locator("[data-close]")).to_be_focused()
    page.keyboard.press("Tab")
    expect(dialog.locator("#download-svg")).to_be_focused()
    page.keyboard.press("Tab")
    expect(dialog.locator("#download-csv")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(dialog.locator("#download-svg")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(page.locator("#export")).to_be_focused()


def seek_fraction(page, portion):
    slider = page.locator("#scrub")
    box = slider.bounding_box()
    slider.click(position={"x": round(box["width"] * portion), "y": round(box["height"] / 2)})
    return slider


def playback(page):
    total = value(page, "total")
    slider = seek_fraction(page, 0.38)
    step = value(page, "current")
    assert total * 0.32 < step < total * 0.44, f"38% slider click landed at {step} / {total}"
    expect(slider).to_have_value(str(step))
    page.locator("#prev").click()
    assert value(page, "current") == step - 1
    page.locator("#next").click()
    assert value(page, "current") == step
    slider.press("Home")
    assert value(page, "current") == 0 and page.locator("#length").inner_text() == "0.00"
    expect(page.locator("#prev")).to_be_disabled()
    expect(page.locator("#export")).to_be_disabled()
    slider.press("ArrowRight")
    expect(slider).to_have_value("1")
    assert value(page, "from") == 1
    slider.press("End")
    expect(page.locator("#next")).to_be_disabled()
    page.get_by_role("button", name="从头回放").click()
    page.wait_for_function(
        "t => { const s = Number(document.querySelector('#current').textContent); return 0 < s && s < t; }",
        arg=total,
    )
    page.get_by_role("button", name="暂停绕线").click()
    stopped = value(page, "current")
    page.wait_for_timeout(250)  # The stopped transport must stay still for several 75 ms ticks.
    assert value(page, "current") == stopped
    return stopped


def png(white=False):
    image = Image.new("RGB", (120, 84), "white")
    if not white:
        pen = ImageDraw.Draw(image)
        pen.ellipse((28, 5, 79, 75), fill=(14, 25, 50))
        pen.rectangle((55, 43, 96, 58), fill=(94, 156, 48))
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def upload(page, title, content):
    with page.expect_file_chooser() as event:
        page.locator("#upload").click()
    event.value.set_files({"name": title, "mimeType": "image/png", "buffer": content})


def custom_journey(page):
    title = "试绕, 半圆 & 条纹"
    upload(page, title + ".png", png())
    expect(page.locator("#art-title")).to_have_text(title)
    ready(page)
    expect(page.locator("#repair-actions")).to_be_hidden()
    expect(page.locator("#repair-go")).to_be_enabled()
    page.locator("#scrub").press("Home")
    for _ in range(12):
        page.locator("#scrub").press("ArrowRight")
    assert value(page, "current") == 12 < value(page, "total")
    photo = page.locator("#photo").get_attribute("src")
    assert photo.startswith("data:image/jpeg;base64,")
    route = validate_exports(page, 96)
    page.reload()
    ready(page)
    expect(page.locator("#art-title")).to_have_text(title)
    assert page.locator("#photo").get_attribute("src") == photo
    assert value(page, "current") == len(route) and segments(rows_for(page)) == route
    upload(page, "damaged.png", b"not an image")
    expect(page.locator("#live")).to_contain_text("无法解码")
    expect(page.locator("#art-title")).to_have_text(title)
    assert value(page, "current") == len(route) and segments(rows_for(page)) == route
    page.locator("#repair-go").click()
    expect(page.locator("#repair-actions")).to_be_visible()
    upload(page, "white.png", png(white=True))
    expect(page.locator("#art-title")).to_have_text("white")
    ready(page)
    expect(page.locator("#live")).to_contain_text("无需绕线")
    assert value(page, "current") == value(page, "total") == 0
    expect(page.locator("#repair-actions")).to_be_hidden()
    for control in ("play", "prev", "next", "scrub", "export", "repair-go"):
        expect(page.locator(f"#{control}")).to_be_disabled()
    choose(page, "sample", "pearl")
    ready(page)
    expect(page.locator("#export")).to_be_enabled()


def desktop(page, captures):
    check_width(page, 1440)
    capture(page, captures, "desktop")
    keyboard_dialogs(page)
    budget = int(page.locator('[data-budget][aria-pressed="true"]').get_attribute("data-budget"))
    assert 0 < value(page, "current") == value(page, "total") <= budget
    initial = segments(rows_for(page))
    board = page.locator("#board")
    completed = board.screenshot()
    page.locator("#view-photo").click()
    expect(page.locator("#photo")).to_be_visible()
    expect(board).to_be_hidden()
    expect(page.locator("#play")).to_be_disabled()
    assert page.locator("#photo").evaluate("el => el.complete && el.naturalWidth > 0")
    assert page.locator("#photo").get_attribute("src") == page.locator('[data-sample="pearl"] img').get_attribute("src")
    page.locator("#view-thread").click()
    expect(board).to_be_visible()
    assert board.screenshot() == completed
    repair_journey(page, initial, captures)
    choose(page, "budget", 400)
    ready(page)
    assert len(initial) > 400 and segments(rows_for(page)) == initial[:400]
    choose(page, "pins", 96)
    ready(page)
    reduced = validate_exports(page, 96)
    assert reduced != initial[:len(reduced)]
    pearl = board.screenshot()
    choose(page, "sample", "marble")
    ready(page)
    assert segments(rows_for(page))[:15] != reduced[:15] and board.screenshot() != pearl

    # Establish the correct path for the final combination, then race several
    # much larger jobs against it. A stale completion must not replace it.
    choose(page, "sample", "wave")
    ready(page)
    stable = validate_exports(page, 96)
    assert 0 < len(stable) <= 400
    for field, setting in (("pins", 192), ("budget", 1800), ("sample", "pearl"), ("sample", "marble"),
                           ("pins", 96), ("budget", 400), ("sample", "wave")):
        choose(page, field, setting)
    ready(page)
    assert segments(rows_for(page)) == stable
    stopped = playback(page)
    assert validate_exports(page, 96) == stable[:stopped]
    page.reload()
    ready(page)
    for field, selected in (("pins", 96), ("budget", 400), ("sample", "wave")):
        expect(page.locator(f'[data-{field}="{selected}"]')).to_have_attribute("aria-pressed", "true")
    assert value(page, "current") == stopped and segments(rows_for(page)) == stable[:stopped]
    custom_journey(page)


def mobile(page, captures):
    check_width(page, 390)
    capture(page, captures, "mobile", full=True)
    page.locator("#repair-go").tap()
    expect(page.locator("#repair-actions")).to_be_visible()
    first_change = value(page, "current")
    page.locator("#repair-next").tap()
    assert value(page, "current") > first_change
    check_width(page, 390)
    capture(page, captures, "mobile-repaired", full=True)
    page.locator("#view-photo").tap()
    expect(page.locator("#photo")).to_be_visible()
    page.locator('[data-sample="wave"]').tap()
    ready(page)
    expect(page.locator("#board")).to_be_visible()
    page.locator("#prev").tap()
    assert value(page, "current") == value(page, "total") - 1
    page.locator("#export").tap()
    expect(page.locator("#export-dialog")).to_be_in_viewport()
    check_width(page, 390)
    page.locator("#export-dialog [data-close]").tap()
    expect(page.locator("#export-dialog")).to_be_hidden()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="上传图片").tap()
    assert chooser.value.element.get_attribute("id") == "file"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    if args.captures:
        args.captures.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work, sync_playwright() as p, ExitStack() as stack:
        # The copy has no adjacent scripts, fonts or images, even when run inside a checkout.
        standalone = Path(shutil.copyfile(INDEX, Path(work) / "index.html"))
        url = standalone.as_uri()
        browser = p.chromium.launch(executable_path=args.chromium, args=["--disable-background-networking"])
        problems = []

        def open_page(w, h, touch=False, restricted=False):
            nonlocal url
            context = browser.new_context(offline=True, accept_downloads=True, locale="zh-CN",
                                          viewport={"width": w, "height": h}, device_scale_factor=1,
                                          is_mobile=touch, has_touch=touch)
            if restricted:
                context.add_init_script("""Object.defineProperty(window, 'localStorage', {
                    get() { throw new DOMException('Disabled for this context', 'SecurityError'); }
                });
                window.Worker = class {
                    constructor() { throw new DOMException('Workers blocked', 'SecurityError'); }
                };""")
            context.on("request", lambda req: problems.append(f"external request: {req.url[:120]}")
                       if req.url != url and not req.url.startswith(("blob:", "data:")) else None)
            page = context.new_page()
            page.on("pageerror", lambda error: problems.append(str(error)))
            if url.startswith("file:"):
                try:
                    page.goto(url)
                except Error as error:
                    if "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
                        raise
                    print("Chromium policy blocked file://. Loading the standalone HTML from loopback HTTP.")
                    url = stack.enter_context(standalone_server(work))
            if url.startswith("http:"):
                context.route("http*://**/*", lambda route: route.continue_() if route.request.url == url
                              else route.abort())
                context.set_offline(False)
                response = page.goto(url)
                assert response.ok and response.body() == standalone.read_bytes()
                document = response.body()
                context.set_offline(True)
                context.route(url, lambda route: route.fulfill(body=document, content_type="text/html; charset=utf-8"))
            ready(page)
            page.evaluate("document.fonts.ready")
            return page

        page = open_page(1440, 900)
        desktop(page, args.captures)
        page.context.close()
        phone = open_page(390, 844, touch=True)
        mobile(phone, args.captures)
        phone.context.close()
        private = open_page(900, 760, restricted=True)
        expect(private.locator("#save-state")).to_have_text("仅本次打开有效")
        private.locator("#prev").click()
        assert value(private, "current") == value(private, "total") - 1
        private.locator("#repair-go").click()
        expect(private.locator("#repair-actions")).to_be_visible()
        expect(private.locator("#save-state")).to_have_text("仅本次打开有效")
        assert len(csv_rows(download(private, "csv", value(private, "total")))) == value(private, "total")
        private.context.close()
        browser.close()
        assert not problems, problems
    print("PASS: locked prefix and unchanged legal landings, full revised CSV/SVG from a partial view, "
          "revision marks, change navigation, repair reload/undo, unaffected suffix, "
          "offline desktop and touch UI, presets and racing solves, playback, reload, "
          "uploads, empty/error states, keyboard focus, SVG/CSV geometry and blocked storage/worker fallback.")


if __name__ == "__main__":
    main()
