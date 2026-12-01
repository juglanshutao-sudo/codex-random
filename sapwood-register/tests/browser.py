"""Test the standalone workbench in Chromium. Requires Python Playwright."""

import argparse
import json
import math
import os
import re
import shutil
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import correlation
from tempfile import TemporaryDirectory
from threading import Thread
from xml.etree import ElementTree as ET

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
SAVE_KEY = "ring-register.notebook.v1"
SVG = "{http://www.w3.org/2000/svg}"


@contextmanager
def local_entry(entry):
    """Serve only the deliverable. No assets, module files, or application API."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            data = entry.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


@contextmanager
def test_page(browser, url, **options):
    with browser.new_context(offline=True, **options) as context:
        page = context.new_page()
        issues = []
        page.on("pageerror", lambda e: issues.append(str(e)))
        page.on("console", lambda m: issues.append(f"{m.text} ({m.location})") if m.type == "error" else None)
        context.on("request", lambda r: issues.append(r.url)
                   if r.url.startswith(("http:", "https:")) and r.url != url else None)
        yield page
        assert not issues, issues


def open_page(page, url, *, reload=False):
    page.context.set_offline(not url.startswith("http:"))
    if reload:
        page.reload()
    else:
        page.goto(url)
    page.context.set_offline(True)
    expect(page.locator("#plot svg[data-tree-plot]")).to_be_visible()
    page.wait_for_function("""() => {
        const canvas = document.querySelector('#wood');
        if (!canvas || !canvas.width || !canvas.height) return false;
        const thumb = document.createElement('canvas');
        thumb.width = 60; thumb.height = 32;
        const ctx = thumb.getContext('2d');
        ctx.drawImage(canvas, 0, 0, 60, 32);
        const colors = new Set(new Uint32Array(ctx.getImageData(0, 0, 60, 32).data.buffer));
        return colors.size > 100;
    }""", timeout=30_000)


def numbers(text):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text.replace("−", "-"))]


def saved(page):
    return json.loads(page.evaluate("(key) => localStorage.getItem(key)", SAVE_KEY))


def read_record(page, sample):
    return next(r for r in saved(page)["records"] if r["id"] == sample["id"])


def set_year(page, year):
    """Use the native range's keys, preserving the same input events as a user."""
    slider = page.locator("#startYear")
    current = int(slider.input_value())
    direction = "ArrowRight" if year > current else "ArrowLeft"
    for _ in range(abs(year - current)):
        slider.press(direction)
    expect(slider).to_have_value(str(year))


def check_measurements(page, sample, start, ring):
    expect(page.locator("#startYear")).to_have_value(str(start))
    expect(page.locator("#startValue")).to_contain_text(str(start))
    expect(page.locator("#plot svg[data-tree-plot]")).to_have_attribute("data-ring-index", str(ring))
    assert numbers(page.locator("#ringIndex").inner_text())[0] == ring + 1
    assert numbers(page.locator("#ringWidth").inner_text())[0] == sample["years"][ring]
    assert numbers(page.locator("#ringYear").inner_text())[0] == start + ring
    span = numbers(page.locator("#spanYears").inner_text())
    assert start in span and start + len(sample["years"]) - 1 in span, span

    offset = start - sample["firstYear"]
    specimen = sample["years"]
    reference = sample["reference"][offset:offset + len(specimen)]
    changes_a = [math.log(b / a) for a, b in zip(specimen, specimen[1:])]
    changes_b = [math.log(b / a) for a, b in zip(reference, reference[1:])]
    agree = sum((a > 0) - (a < 0) == (b > 0) - (b < 0) for a, b in zip(changes_a, changes_b))
    r = correlation(changes_a, changes_b)
    actual = numbers(page.locator("#correlation").inner_text())[0]
    assert abs(actual - r) <= 0.00501, (actual, r)
    rate = numbers(page.locator("#agreement").inner_text())[0]
    assert abs(rate - 100 * agree / len(changes_a)) <= 0.501, (rate, agree)


def check_layout(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Horizontal overflow"
    for selector in ("#wood", "#plot", "#samples button", "#back", "#next", "#startYear", "#ringPrev",
                     "#ringNext", "#submit", "#help", "#export"):
        for target in page.locator(selector).all():
            target.scroll_into_view_if_needed()
            assert target.evaluate("""element => {
                const b = element.getBoundingClientRect();
                return b.width > 0 && b.height > 0 && b.left >= -1 && b.right <= innerWidth + 1;
            }"""), f"Clipped or invisible element: {selector}"
    page.evaluate("scrollTo(0, 0)")


def plot_point(page, sample, ring):
    svg = page.locator("#plot svg[data-tree-plot]")
    svg.scroll_into_view_if_needed()
    fraction = ring / (len(sample["years"]) - 1)
    return svg.evaluate("""(el, fraction) => {
        const left = Number(el.dataset.left), right = Number(el.dataset.right);
        const {width, height} = el.viewBox.baseVal;
        if (!(right > left && left >= 0 && right <= width)) throw Error('Invalid plot bounds');
        const point = new DOMPoint(left + fraction * (right - left), height / 2).matrixTransform(el.getScreenCTM());
        return [point.x, point.y];
    }""", fraction)


def export_report(page, directory, sample, start, ring, status):
    with page.expect_download() as event:
        page.locator("#export").click()
    download = event.value
    assert download.suggested_filename.lower().endswith(".svg"), download.suggested_filename
    destination = directory / f'{sample["id"]}-{status}-{start}.svg'
    download.save_as(destination)
    svg = ET.parse(destination).getroot()
    assert svg.tag == SVG + "svg" and "data-tree-report" in svg.attrib
    assert svg.get("data-status") == status and int(svg.get("data-start")) == start, svg.attrib
    assert int(svg.get("data-ring-index")) == ring
    rows = svg.findall(f".//{SVG}g[@data-year]")
    assert len(rows) == len(sample["years"]), len(rows)
    for i, row in enumerate(rows):
        year = start + i
        widths = sample["years"][i], sample["reference"][year - sample["firstYear"]]
        assert int(row.get("data-year")) == year
        assert int(row.get("data-ring-index")) == i
        assert tuple(float(row.get(key)) for key in ("data-sample-mm", "data-reference-mm")) == widths
        visible = " ".join(row.itertext())
        assert str(year) in visible and all(f"{w:.2f}" in visible for w in widths), visible
    text = " ".join(svg.itertext())
    assert sample["name"] in text
    status_labels = {"confirmed": "已确认定年", "mismatch": "已核验 · 年代不符", "unconfirmed": "候选年代 · 待核验"}
    assert status_labels[status] in text
    if status != "confirmed":
        assert status_labels["confirmed"] not in text and "data-answer" not in svg.attrib
    return len(rows)


def desktop(page, url, directory):
    open_page(page, url)
    samples = page.evaluate("TreeLab.samples")
    a, b, c = samples
    check_layout(page)
    page.locator("#help").click()
    expect(page.locator("#helpDialog")).to_be_visible()
    page.locator("#closeHelp").click()
    expect(page.locator("#helpDialog")).to_be_hidden()
    start, ring = a["initial"], a["marks"][0]
    check_measurements(page, a, start, ring)
    export_report(page, directory, a, start, ring, "unconfirmed")

    def wood_fingerprint():
        return page.locator("#wood").evaluate("""async canvas => {
            const ctx = canvas.getContext('2d');
            const raw = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
            return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', raw))).join(',');
        }""")

    first_wood = wood_fingerprint()
    page.locator("#ringNext").click()
    check_measurements(page, a, start, ring + 1)
    assert wood_fingerprint() != first_wood, "The wood marker should follow the selected ring"
    page.locator("#ringPrev").click()
    check_measurements(page, a, start, ring)
    assert wood_fingerprint() == first_wood
    # The coordinates are measured from the north-slope specimen's 960×600
    # cross-section. Click the background, pith and eighth ring, then verify
    # each against the measurements shown on screen.
    canvas = page.locator("#wood")
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    for px, py, found in ((4, 4, ring), (601, 337, 0), (397, 277, 7)):
        page.mouse.click(box["x"] + px * box["width"] / 960, box["y"] + py * box["height"] / 600)
        check_measurements(page, a, start, found)
    ring = len(a["years"]) - 3
    page.mouse.click(*plot_point(page, a, ring))
    check_measurements(page, a, start, ring)
    page.locator("#plot").press("ArrowLeft")
    ring -= 1
    check_measurements(page, a, start, ring)

    before = page.locator("#feedback").inner_text()
    page.locator("#submit").click()
    feedback = page.locator("#feedback").inner_text()
    assert feedback != before and len(feedback.strip()) >= 8 and str(a["answer"]) not in feedback, feedback
    assert read_record(page, a)["trials"] == [start]
    assert numbers(page.locator("#progress").inner_text())[0] == 0
    export_report(page, directory, a, start, ring, "mismatch")
    # Move the selected date window by three whole reference years, then
    # revisit the failed date via its trial bookmark.
    overview = page.locator("#overview")
    overview.scroll_into_view_if_needed()
    box = overview.bounding_box()
    year_step = box["width"] / len(a["reference"])
    x = box["x"] + (start - a["firstYear"] + 3) * year_step
    y = box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 3 * year_step, y, steps=4)
    page.mouse.up()
    check_measurements(page, a, start + 3, ring)
    page.locator("#trialList button", has_text=str(start)).click()
    check_measurements(page, a, start, ring)
    page.locator("#next").click()
    check_measurements(page, a, start + 1, ring)
    page.locator("#back").click()
    check_measurements(page, a, start, ring)
    set_year(page, a["answer"])
    check_measurements(page, a, a["answer"], ring)
    assert numbers(page.locator("#progress").inner_text())[0] == 0
    page.locator("#submit").click()
    assert read_record(page, a)["trials"] == [a["initial"], a["answer"]]
    assert numbers(page.locator("#attempts").inner_text())[0] == 2
    assert numbers(page.locator("#progress").inner_text())[0] == 1
    total = export_report(page, directory, a, a["answer"], ring, "confirmed")
    print("Verified wrong registration, tentative/mismatched reports, keyboard inspection and first match.")

    def select(sample):
        page.locator(f'#samples button[data-sample="{sample["id"]}"]').click()
        assert saved(page)["selected"] == sample["id"]

    select(b)
    page.locator("#ringNext").click()
    b_ring = b["marks"][0] + 1
    set_year(page, b["initial"] + 2)
    open_page(page, url, reload=True)
    assert saved(page)["selected"] == b["id"]
    check_measurements(page, b, b["initial"] + 2, b_ring)
    select(a)
    check_measurements(page, a, a["answer"], ring)
    assert read_record(page, a)["trials"] == [a["initial"], a["answer"]]
    # Moving a solved specimen to an unsubmitted date must export the displayed hypothesis.
    set_year(page, a["answer"] + 1)
    export_report(page, directory, a, a["answer"] + 1, ring, "unconfirmed")
    set_year(page, a["answer"])
    for sample, selected_ring in ((b, b_ring), (c, c["marks"][0])):
        select(sample)
        set_year(page, sample["answer"])
        check_measurements(page, sample, sample["answer"], selected_ring)
        page.locator("#submit").click()
        total += export_report(page, directory, sample, sample["answer"], selected_ring, "confirmed")
    assert numbers(page.locator("#progress").inner_text())[0] == len(samples)
    print(f"Verified all {len(samples)} registrations, {total} report rows, and cross-specimen reload.")


def mobile(page, url):
    open_page(page, url)
    check_layout(page)
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    assert page.locator("#plot svg").evaluate("svg => svg.viewBox.baseVal.width <= 400")
    sample = page.evaluate("TreeLab.samples[0]")
    ring = len(sample["years"]) - 2
    x, y = plot_point(page, sample, ring)
    cdp = page.context.new_cdp_session(page)
    def touch(kind, position=None):
        points = [{"x": position[0], "y": position[1], "id": 1}] if position else []
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

    touch("touchStart", (x, y))
    touch("touchEnd")
    check_measurements(page, sample, sample["initial"], ring)

    overview = page.locator("#overview")

    def right_edge():
        overview.evaluate("el => el.scrollIntoView({block:'center',behavior:'instant'})")
        box = overview.bounding_box()
        return box["x"] + box["width"] * .95, box["y"] + box["height"] / 2

    x, y = right_edge()
    before_scroll = page.evaluate("scrollY")
    touch("touchStart", (x, y))
    for offset in (12, 32, 64, 96):
        touch("touchMove", (x, y - offset))
        page.evaluate("new Promise(resolve => requestAnimationFrame(resolve))")
    touch("touchEnd")
    page.wait_for_function("previous => scrollY > previous + 10", arg=before_scroll)
    check_measurements(page, sample, sample["initial"], ring)
    # A touchscreen can fling the page after release. Wait for the viewport to
    # settle before locating and tapping the same part of the overview.
    page.evaluate("""() => new Promise(resolve => {
        let previous = scrollY, still = 0;
        function frame() {
            still = scrollY === previous ? still + 1 : 0;
            previous = scrollY;
            if (still === 5) resolve(); else requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
    })""")
    touch("touchStart", right_edge())
    touch("touchEnd")
    last = sample["firstYear"] + len(sample["reference"]) - len(sample["years"])
    check_measurements(page, sample, last, ring)
    page.set_viewport_size({"width": 320, "height": 740})
    check_layout(page)
    print("Verified touch ring selection, vertical overview scroll, date tap, 390/320px layouts and reduced motion.")


def cross_tab(page, url):
    open_page(page, url)
    a, b = page.evaluate("TreeLab.samples.slice(0,2)")
    other = page.context.new_page()
    try:
        # Model a suspended tab whose storage notifications have not arrived.
        # Its stale in-memory notebook must preserve a match saved by the first tab.
        other.add_init_script("window.addEventListener('storage', e => e.stopImmediatePropagation(), true)")
        open_page(other, url)
        set_year(page, a["answer"])
        page.locator("#submit").click()
        assert numbers(page.locator("#progress").inner_text())[0] == 1
        expect(other.locator("#startYear")).to_have_value(str(a["initial"]))
        other.locator(f'#samples button[data-sample="{b["id"]}"]').click()
        other.locator("#next").click()
        other.locator("#submit").click()
        open_page(page, url, reload=True)
        expect(page.locator(f'#samples button[data-sample="{a["id"]}"]')).to_have_attribute("data-solved", "true")
        expect(page.locator("#progress")).to_contain_text("1 / 3")
        trial = str(b["initial"] + 1)
        page.locator(f'#samples button[data-sample="{b["id"]}"]').click()
        expect(page.locator("#trialList button", has_text=trial)).to_be_visible()
        page.locator(f'#samples button[data-sample="{a["id"]}"]').click()
        expect(page.locator("#trialList button", has_text=str(a["answer"]))).to_be_visible()
        print("Verified independent specimen edits from a stale second tab preserve both tabs' trials.")
    finally:
        other.close()


def storage_errors(page, url):
    open_page(page, url)
    page.evaluate("key => localStorage.setItem(key, '{truncated')", SAVE_KEY)
    open_page(page, url, reload=True)
    sample = page.evaluate("TreeLab.samples[0]")
    state = page.locator("#saveState").inner_text()
    assert "无法读取" in state, state
    check_measurements(page, sample, sample["initial"], sample["marks"][0])
    page.locator("#next").click()
    assert read_record(page, sample)["start"] == sample["initial"] + 1
    assert page.locator("#saveState").inner_text() != state
    page.add_init_script("""Storage.prototype.setItem = function() {
        throw new DOMException('Notebook quota exhausted', 'QuotaExceededError');
    };""")
    open_page(page, url, reload=True)
    page.locator("#next").click()
    check_measurements(page, sample, sample["initial"] + 2, sample["marks"][0])
    expect(page.locator("#saveState")).to_contain_text("受限")
    assert read_record(page, sample)["start"] == sample["initial"] + 1
    page.add_init_script("""Object.defineProperty(window, 'localStorage', {get() {
        throw new DOMException('Denied for testing', 'SecurityError');
    }});""")
    open_page(page, url, reload=True)
    limited = page.locator("#saveState").inner_text()
    assert "受限" in limited, limited
    page.locator("#next").click()
    check_measurements(page, sample, sample["initial"] + 1, sample["marks"][0])
    page.locator("#submit").click()
    assert numbers(page.locator("#attempts").inner_text())[0] == 1
    expect(page.locator("#saveState")).to_have_text(limited)
    expect(page.locator("#export")).to_be_enabled()
    print("Verified corrupt notebook recovery and manual registration with blocked storage.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", default=os.getenv("CHROMIUM") or shutil.which("chromium") or None)
    parser.add_argument("--file", action="store_true", help="Open file:// directly if permitted by your browser.")
    args = parser.parse_args()
    entry = PROJECT / "index.html"
    assert entry.is_file(), "Build index.html before running browser tests."
    source = nullcontext(entry.as_uri()) if args.file else local_entry(entry)
    with sync_playwright() as p, source as url, TemporaryDirectory() as directory:
        browser = p.chromium.launch(executable_path=args.chromium, args=[
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1",
        ])
        try:
            with test_page(browser, url, viewport={"width": 1440, "height": 900}) as page:
                desktop(page, url, Path(directory))
            with test_page(browser, url, is_mobile=True, has_touch=True, device_scale_factor=2,
                           viewport={"width": 390, "height": 844}, reduced_motion="reduce") as page:
                mobile(page, url)
            with test_page(browser, url) as page:
                storage_errors(page, url)
            with test_page(browser, url) as page:
                cross_tab(page, url)
            print(f"Browser checks passed in Chromium {browser.version}.")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
