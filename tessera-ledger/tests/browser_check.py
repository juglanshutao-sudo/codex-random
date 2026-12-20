"""Exercise the distributed index.html in Chromium using Playwright and PyMuPDF.

Run python tests/browser_check.py from the project directory. Use --loopback when
the browser restricts file URLs. Set CHROMIUM_PATH to select a Chromium binary.
The server, if enabled, serves only the isolated copy of index.html.
"""

import argparse
import csv
import io
import os
import re
import shutil
import struct
import tempfile
import zlib
from collections import Counter, defaultdict
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree

import fitz
from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
CODES = "ABCDEFGHIJ"
MISSING = "×"
SYMBOLS = frozenset(CODES + MISSING)
SVG = "{http://www.w3.org/2000/svg}"
MODES = ("mosaic", "chart", "changes")


@contextmanager
def entry_point(directory, loopback):
    standalone = directory / "index.html"
    shutil.copyfile(PROJECT / "index.html", standalone)
    if not loopback:
        yield standalone.as_uri()
        return

    class IndexHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            content = standalone.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), IndexHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            worker.join()


def rgb_png(width, height, sample):
    """Encode an RGB fixture without resizing or interpolation."""
    def chunk(kind, data):
        crc = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    scanlines = bytearray()
    for y in range(height):
        scanlines.append(0)
        for x in range(width):
            scanlines.extend(sample(x, y))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b""))


def png_fixture():
    return rgb_png(12, 8, lambda x, y: (239, 178, 71) if y <= x < y + 3 else (26, 49, 46))


def check_checkerboard(page):
    page.locator("#grid-size").select_option("24")
    # These are exact palette colors, so each input pixel must keep its code.
    light, dark = (242, 235, 213), (81, 68, 61)
    def ink(x, y):
        return dark if (x + y) % 2 else light

    pattern = rgb_png(24, 24, ink)
    page.locator("#source-file").set_input_files(
        {"name": "checkerboard.png", "mimeType": "image/png", "buffer": pattern}
    )
    expect(page.locator("#pattern-name")).to_have_text("checkerboard")
    expected = ["I" if (x + y) % 2 else "A" for y in range(24) for x in range(24)]
    actual = read_chart(chart_view(page))
    assert actual == expected, ("checkerboard colors", Counter(actual), Counter(expected))
    assert stats(page) == (576, 0, 0, [288, 0, 0, 0, 0, 0, 0, 0, 288, 0])
    print("PASS exact 24×24 checkerboard with 288 porcelain and 288 chestnut tiles")

    # Every destination cell contains exactly 1,800 A and 1,800 I pixels.
    # Averaging their linear-light RGB values yields the nearest palette color D.
    pattern = rgb_png(1440, 1440, ink)
    page.locator("#source-file").set_input_files(
        {"name": "fine-checkerboard.png", "mimeType": "image/png", "buffer": pattern}
    )
    expect(page.locator("#pattern-name")).to_have_text("fine-checkerboard")
    actual = read_chart(chart_view(page))
    assert actual == ["D"] * 576, ("linear-light checkerboard mean", Counter(actual))
    assert stats(page) == (576, 0, 0, [0, 0, 0, 576, 0, 0, 0, 0, 0, 0])
    print("PASS linear-light downsampling of a 1440×1440 checkerboard to 576 sage tiles")


def check_mobile_filename(page):
    name = "W" * 32
    page.locator("#source-file").set_input_files(
        {"name": name + ".png", "mimeType": "image/png", "buffer": png_fixture()}
    )
    expect(page.locator("#pattern-name")).to_have_text(name)
    button = page.locator("#mode-chart")
    button.scroll_into_view_if_needed()
    metrics = button.evaluate("""b => {
        const box = b.getBoundingClientRect();
        const x = box.left + box.width / 2, y = box.top + box.height / 2;
        const title = document.querySelector('#pattern-name').getBoundingClientRect();
        return {
            width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth,
            reachable: b.contains(document.elementFromPoint(x, y)),
            covered: title.left < box.right && title.right > box.left
                  && title.top < box.bottom && title.bottom > box.top
        };
    }""")
    assert metrics["width"] == 390 and metrics["scroll"] <= 391, metrics
    assert metrics["reachable"] and not metrics["covered"], metrics
    button.click()
    expect(button).to_have_attribute("aria-pressed", "true")
    assert len(read_chart(page.locator("#artboard svg").first)) == stats(page)[0]
    print("PASS 390px mobile chart with a 32-character unbroken source name")


def download(page, button, suffix, directory):
    with page.expect_download() as event:
        page.locator(button).click()
    result = event.value
    assert result.suggested_filename.lower().endswith(suffix), result.suggested_filename
    target = directory / ("output" + suffix)
    result.save_as(target)
    return target.read_bytes()


def stats(page):
    fields = ["#stats-total", "#stats-missing", "#stats-changed"]
    fields.extend(f"#stock-body [data-used='{i}']" for i in range(10))
    values = page.evaluate(
        "fields => fields.map(selector => document.querySelector(selector).textContent.trim())",
        fields,
    )
    assert all(re.fullmatch(r"[0-9]+", value) for value in values), values
    total, missing, changed, *used = map(int, values)
    assert total > 0 and sum(used) + missing == total, (total, missing, used)
    assert changed <= sum(used), (total, missing, changed)
    return total, missing, changed, used


def read_chart(locator):
    chart = ElementTree.fromstring(locator.evaluate("el => el.outerHTML"))
    return chart_codes(chart)


def chart_codes(chart):
    assert chart.tag == SVG + "svg", chart.tag
    return [element.text.strip() for element in chart.iter(SVG + "text")
            if element.text and element.text.strip() in SYMBOLS]


def assert_chart(cells, total, missing, used):
    assert len(cells) == total, (len(cells), total)
    counts = Counter(cells)
    assert [counts[code] for code in CODES] == used, counts
    assert counts[MISSING] == missing, counts


def check_csv(data, used, missing, caps):
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    assert rows[0] == ["代码", "色名", "HEX", "实际用量", "库存上限", "余量", "配砖单号"], rows[0]
    assert len(rows) == 12 and all(len(row) == 7 for row in rows), rows
    references = {row[-1] for row in rows[1:]}
    assert len(references) == 1 and re.fullmatch(r"TL1-[0-9A-F]{8}-[0-9A-F]{8}", references.pop())
    rows = [row[:6] for row in rows]
    for i, (code, name, hex_color, count, cap, remaining) in enumerate(rows[1:11]):
        assert code == CODES[i] and name and re.fullmatch(r"#[0-9a-fA-F]{6}", hex_color)
        assert int(count) == used[i], (code, count, used[i])
        if caps[i] is None:
            assert cap == remaining == "不限", (cap, remaining)
        else:
            assert int(cap) == caps[i] and int(remaining) == caps[i] - used[i]
    assert rows[-1] == [MISSING, "缺砖", "", str(missing), "", ""], rows[-1]
    return [row[1] for row in rows[1:11]]


def check_pdf(data, cells, columns, names, used):
    with fitz.open(stream=data, filetype="pdf") as doc:
        assert len(doc) == 1, f"Printed {len(doc)} pages"
        sheet = doc[0]
        sides = sorted((sheet.rect.width, sheet.rect.height))
        assert all(abs(side - mm * 72 / 25.4) < 1.2 for side, mm in zip(sides, [210, 297])), sides
        text = "".join(sheet.get_text().split())
        assert all(name in text for name in names), (names, text[-500:])
        words = sheet.get_text("words")
        for name, count in zip(names, used):
            matches = sheet.search_for(name)
            assert len(matches) == 1, name
            row = matches[0]
            numbers = [word[4] for word in words if word[0] >= row.x1 - 1
                       and row.y0 <= (word[1] + word[3]) / 2 <= row.y1
                       and word[4].isdigit()]
            assert numbers and int(numbers[0]) == count, (name, count, numbers)

        # Independent PDF evidence for the chart: group glyphs by their printed
        # baseline and check the actual left-to-right code sequence in each row.
        lines = defaultdict(list)
        for block in sheet.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    for char in span["chars"]:
                        if char["c"] in SYMBOLS:
                            x, y = char["origin"]
                            lines[round(y, 1)].append((x, char["c"]))
        runs = []
        for _, glyphs in sorted(lines.items()):
            glyphs.sort()
            if len(glyphs) < columns:
                continue
            # A side-by-side ledger can add glyphs to the same baseline.
            # Only evenly spaced chart columns constitute a printed chart row.
            for offset in range(len(glyphs) - columns + 1):
                group = glyphs[offset:offset + columns]
                pitch = (group[-1][0] - group[0][0]) / (columns - 1)
                if pitch > 1 and all(abs(x - group[0][0] - i * pitch) < .22 * pitch
                                     for i, (x, _) in enumerate(group)):
                    runs.append("".join(c for _, c in group))
        expected = ["".join(cells[i:i + columns]) for i in range(0, len(cells), columns)]
        assert runs == expected, ("PDF chart differs from screen", expected[:2], runs[:2])


def check_print(page, cells, columns, names, used):
    page.evaluate("() => { window.print = () => { window.__printInvoked = true } }")
    page.locator("#print").click()
    page.wait_for_function("window.__printInvoked === true")
    page.emulate_media(media="print")
    try:
        printed_chart = page.locator("#printout svg").first
        expect(printed_chart).to_be_visible()
        assert read_chart(printed_chart) == cells
        doc = page.pdf(print_background=True, prefer_css_page_size=True)
        check_pdf(doc, cells, columns, names, used)
    finally:
        page.emulate_media(media="screen")


def set_cap(page, index, value):
    cap = page.locator(f"#stock-body input[data-cap='{index}']")
    cap.fill(str(value))
    cap.press("Tab")


def chart_view(page):
    page.locator("#mode-chart").click()
    return page.locator("#artboard svg").first


def check_workflow(page, directory):
    art = page.locator("#artboard svg").first
    expect(art).to_be_visible()
    grid = page.locator("#grid-size")
    assert grid.locator("option").evaluate_all("options => options.map(o => o.value)") == ["24", "36", "48", "60"]
    assert page.locator("#stock-body input[data-cap]").count() == 10
    assert page.locator("#stock-body button[data-pick]").count() == 10
    assert all(page.locator(f"#stock-body input[data-cap='{i}']").input_value() == "" for i in range(10))
    totals = []
    for resolution in (60, 48, 36, 24):
        grid.select_option(str(resolution))
        chart = chart_view(page)
        page.wait_for_function(
            "n => Number(document.querySelector('#artboard svg').viewBox.baseVal.width) === n * 10",
            arg=resolution,
        )
        total, missing, changed, used = stats(page)
        assert total % resolution == 0 and missing == changed == 0
        assert total == resolution * round(resolution * 340 / 500), (resolution, total)
        assert_chart(read_chart(chart), total, missing, used)
        totals.append(total)
    assert totals == sorted(set(totals), reverse=True), totals

    samples = {}
    for sample in ("luna", "hawk", "polyphemus"):
        old = stats(page)[3]
        page.locator(f"#sample-list button[data-sample='{sample}']").click()
        if samples:
            page.wait_for_function(
                "old => [...document.querySelectorAll('#stock-body [data-used]')].some((v,i) => Number(v.textContent) !== old[i])",
                arg=old,
            )
        samples[sample] = read_chart(chart_view(page))
    assert len({tuple(cells) for cells in samples.values()}) == 3

    previous = stats(page)[3]
    with page.expect_file_chooser() as event:
        page.locator("#upload").click()
    event.value.set_files({"name": "stripes.png", "mimeType": "image/png", "buffer": png_fixture()})
    page.wait_for_function(
        "old => [...document.querySelectorAll('#stock-body [data-used]')].some((v,i) => Number(v.textContent) !== old[i])",
        arg=previous,
    )
    uploaded = read_chart(chart_view(page))
    assert len(uploaded) == 24 * 16 and all(uploaded != image for image in samples.values())
    feedback = page.locator("#feedback")
    old_message = feedback.text_content()
    page.locator("#source-file").set_input_files(
        {"name": "damaged.png", "mimeType": "image/png", "buffer": b"broken image bytes"}
    )
    expect(feedback).not_to_have_text(old_message)
    assert feedback.text_content().strip()
    assert read_chart(art) == uploaded
    print("PASS four resolutions, three distinct samples, PNG import and damaged-file recovery")

    total, missing, changed, baseline = stats(page)
    assert missing == changed == 0
    assert_chart(uploaded, total, missing, baseline)
    most = max(range(10), key=baseline.__getitem__)
    pick = page.locator(f"#stock-body button[data-pick='{most}']")
    pick.click()
    expect(pick).to_have_attribute("aria-pressed", "true")
    assert read_chart(art) == uploaded
    pick.click()
    expect(pick).to_have_attribute("aria-pressed", "false")
    set_cap(page, most, 0)
    expect(page.locator(f"#stock-body [data-used='{most}']")).to_have_text("0")
    _, missing, changed, used = stats(page)
    assert missing == 0 and changed >= baseline[most], (missing, changed, baseline[most])
    page.locator("#mode-changes").click()
    expect(art).to_be_visible()
    changes = art.evaluate("el => el.outerHTML")
    page.locator("#mode-mosaic").click()
    assert art.evaluate("el => el.outerHTML") != changes
    chart = chart_view(page)
    cells = read_chart(chart)
    assert_chart(cells, total, missing, used)
    assert sum(first != current for first, current in zip(uploaded, cells)) == changed
    caps = [0 if i == most else None for i in range(10)]
    names = check_csv(download(page, "#csv", ".csv", directory), used, missing, caps)
    vector = ElementTree.fromstring(download(page, "#svg-download", ".svg", directory))
    assert chart_codes(vector) == cells
    check_print(page, cells, 24, names, used)
    print("PASS stock substitution, display modes, actual CSV and SVG downloads, one A4 PDF with chart and ledger")

    for i in range(10):
        set_cap(page, i, 0)
    expect(page.locator("#stats-missing")).to_have_text(str(total))
    _, missing, changed, used = stats(page)
    assert missing == total and used == [0] * 10
    assert_chart(read_chart(chart_view(page)), total, missing, used)
    check_csv(download(page, "#csv", ".csv", directory), used, missing, [0] * 10)
    page.locator("#refill").click()
    expect(page.locator("#stats-missing")).to_have_text("0")
    assert stats(page) == (total, 0, 0, baseline)
    assert all(page.locator(f"#stock-body input[data-cap='{i}']").input_value() == "" for i in range(10))
    assert read_chart(chart_view(page)) == uploaded
    print("PASS empty stock, exported shortages and exact refill")


def check_layout(page, width):
    for mode in MODES:
        page.locator(f"#mode-{mode}").click()
        expect(page.locator("#artboard svg").first).to_be_visible()
        client, scroll = page.evaluate(
            "() => [document.documentElement.clientWidth, document.documentElement.scrollWidth]"
        )
        assert client == width and scroll <= client + 1, (mode, width, client, scroll)
    print(f"PASS {width}px viewport across all three views")


def run_browser(browser, url, directory, loopback):
    for width, height, mobile in [(1440, 960, False), (1024, 768, False), (390, 844, True)]:
        context = browser.new_context(
            viewport={"width": width, "height": height}, is_mobile=mobile, has_touch=mobile,
            offline=not loopback, accept_downloads=True, service_workers="block",
        )
        unexpected, errors = [], []

        def restrict_request(route):
            request_url = route.request.url
            if request_url == url or urlsplit(request_url).scheme in {"data", "blob", "about"}:
                route.continue_()
            else:
                unexpected.append(request_url)
                route.abort()

        try:
            context.route("**/*", restrict_request)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url, wait_until="load")
            if width == 1440:
                check_workflow(page, directory)
                check_checkerboard(page)
            if mobile:
                check_mobile_filename(page)
            check_layout(page, width)
            assert not unexpected and not errors, (unexpected, errors)
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loopback", action="store_true", help="Serve the isolated file on 127.0.0.1.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tessera-test-") as target, sync_playwright() as playwright:
        directory = Path(target)
        executable = os.getenv("CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("chromium-browser")
        with entry_point(directory, args.loopback) as url:
            browser = playwright.chromium.launch(executable_path=executable)
            try:
                run_browser(browser, url, directory, args.loopback)
            finally:
                browser.close()
    print("PASS isolated standalone HTML, no external requests or browser errors")


if __name__ == "__main__":
    main()
