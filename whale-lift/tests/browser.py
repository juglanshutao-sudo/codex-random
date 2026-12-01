"""Exercise the built standalone page offline. Pass --evidence to refresh the saved examples."""

import argparse
import json
import os
import shutil
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import monotonic
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

PROJECT = Path(__file__).resolve().parents[1]
DRAFT_KEY = "whale-lift:draft:v1"


class StandalonePage(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/index.html":
            self.send_error(404)
            return
        body = (PROJECT / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def open_page(browser, url, width, height, errors, requests, mobile=False, block_storage=False):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        is_mobile=mobile,
        has_touch=mobile,
        device_scale_factor=1,
        locale="zh-CN",
        accept_downloads=True,
    )
    if block_storage:
        context.add_init_script("""Object.defineProperty(window, 'localStorage', {
            get() { throw new DOMException('Storage access is disabled', 'SecurityError'); }
        });""")
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request.url))
    page.goto(url)
    context.set_offline(True)
    expect(page.get_by_role("heading", name="鲸跃机 Whale Lift")).to_be_visible()
    expect(page.locator("#chart [role=slider]")).to_have_count(8)
    expect(page.locator("#stage svg")).to_be_visible()
    expect(page.locator("#fit-title")).not_to_be_empty()
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width
    return context, page


def reopen_offline(page):
    # Chromium needs to request the HTML navigation, then the app runs disconnected.
    page.context.set_offline(False)
    page.reload()
    page.context.set_offline(True)


def check_engraving(page):
    stage = page.locator("#stage")
    initial = stage.inner_html()
    expect(page.get_by_role("button", name="长涌")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#angle-value")).to_have_text("135°")
    reopen_offline(page)
    expect(page.get_by_role("button", name="长涌")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#angle-value")).to_have_text("135°")
    assert stage.inner_html() == initial, "Engraving markup changed at the same preset and angle."


def check_unavailable_storage(browser, url, errors, requests):
    context, page = open_page(browser, url, 950, 800, errors, requests, block_storage=True)
    expect(page.locator("#storage-status")).to_contain_text("本机存储不可用")
    original = knot_values(page)
    page.locator("#raise").click()
    assert knot_values(page)[3] == original[3] + 1
    expect(page.locator("#storage-status")).to_contain_text("本机存储不可用")
    page.get_by_role("button", name="急跃").click()
    with page.expect_download() as downloading:
        page.locator("#export").click()
    check_sheet(ElementTree.parse(downloading.value.path()).getroot(), knot_values(page))
    context.close()


def knot_values(page):
    return page.locator("#chart [role=slider]").evaluate_all(
        "(handles) => handles.map(handle => Number(handle.getAttribute('aria-valuenow')))"
    )


def check_presets_and_edits(page, acute_screenshot):
    handles = page.locator("#chart [role=slider]")
    initial = knot_values(page)
    page.get_by_role("button", name="双浪").click()
    double = knot_values(page)
    page.get_by_role("button", name="急跃").click()
    acute = knot_values(page)
    expect(page.locator("#angle-value")).to_have_text("135°")
    expect(page.locator("#target-value")).to_have_text("20.0")
    expect(page.locator("#lift-value")).to_have_text("12.1")
    if acute_screenshot:
        page.mouse.move(4, 4)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=acute_screenshot, full_page=True)
    assert len({tuple(initial), tuple(double), tuple(acute)}) == 3
    page.get_by_role("button", name="长涌").click()
    assert knot_values(page) == initial

    handle = handles.nth(1)
    box = handle.bounding_box()
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x, y - 34 if initial[1] < 10 else y + 34, steps=8)
    page.mouse.up()
    assert knot_values(page)[1] != initial[1]
    page.get_by_role("button", name="撤销").click()
    assert knot_values(page) == initial, "A single undo should restore the entire drag."

    handle.focus()
    page.keyboard.press("ArrowRight")
    expect(handles.nth(2)).to_be_focused()
    key = "ArrowUp" if initial[2] < 20 else "ArrowDown"
    page.keyboard.press(key)
    expected = initial[2] + (1 if key == "ArrowUp" else -1)
    expect(handles.nth(2)).to_have_attribute("aria-valuenow", str(expected))
    page.keyboard.press("ArrowLeft")
    expect(handle).to_be_focused()
    page.get_by_role("button", name="撤销").click()
    assert knot_values(page) == initial

    edited = handles.nth(3)
    edited.focus()
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowRight")
    expect(handles.nth(4)).to_be_focused()
    page.keyboard.press("Control+z")
    expect(edited).to_be_focused()
    expect(edited).to_have_attribute("tabindex", "0")
    assert knot_values(page) == initial
    page.keyboard.press("ArrowUp")
    after_undo = initial.copy()
    after_undo[3] += 1
    assert knot_values(page) == after_undo
    return acute


def check_crank(page):
    phase = page.locator("#phase")
    phase.focus()
    page.keyboard.press("Home")
    expect(phase).to_have_value("0")
    expect(page.locator("#angle-value")).to_have_text("0°")
    pose = page.locator("#stage").inner_html()
    for _ in range(3):
        page.keyboard.press("ArrowRight")
    expect(page.locator("#angle-value")).to_have_text("3°")
    assert page.locator("#stage").inner_html() != pose

    run = page.locator("#run")
    run.click()
    expect(run).to_have_attribute("aria-pressed", "true")
    page.wait_for_function("Number(document.querySelector('#phase').value) > 10")
    run.click()
    expect(run).to_have_attribute("aria-pressed", "false")
    paused = phase.input_value()
    page.wait_for_timeout(120)
    expect(phase).to_have_value(paused)

    page.locator("#chart [role=slider]").nth(2).focus()
    expect(phase).to_have_value("90")
    expect(run).to_have_text("试转一圈")
    started = monotonic()
    run.click()
    expect(run).to_have_text("暂停")
    page.wait_for_function("Number(document.querySelector('#phase').value) >= 250", timeout=4500)
    page.wait_for_function("Number(document.querySelector('#phase').value) < 40", timeout=3500)
    page.wait_for_function("document.querySelector('#run').getAttribute('aria-pressed') === 'false'", timeout=3500)
    elapsed = monotonic() - started
    assert 5.9 <= elapsed < 7.5, f"Expected one six-second cycle, measured {elapsed:.2f}s"
    expect(run).to_have_text("试转一圈")
    expect(phase).to_have_value("90")
    assert page.evaluate("(key) => JSON.parse(localStorage.getItem(key)).angle", DRAFT_KEY) == 90
    print(f"Full trial stopped at its exact starting angle of 90° after {elapsed:.2f}s.")


def check_storage(page):
    handles = page.locator("#chart [role=slider]")
    handles.nth(4).focus()
    step = "#lower" if knot_values(page)[4] else "#raise"
    page.locator(step).click()
    saved_knots = knot_values(page)
    saved_angle = int(page.locator("#phase").input_value())
    expected = {"version": 1, "knots": saved_knots, "selected": 4, "angle": saved_angle}
    page.wait_for_function(
        """([key, expected]) => {
            const saved = JSON.parse(localStorage.getItem(key));
            return saved && Object.entries(expected).every(
                ([name, value]) => JSON.stringify(saved[name]) === JSON.stringify(value));
        }""",
        arg=[DRAFT_KEY, expected],
    )
    reopen_offline(page)
    assert knot_values(page) == saved_knots
    expect(page.locator("#phase")).to_have_value(str(saved_angle))
    expect(handles.nth(4)).to_have_attribute("tabindex", "0")
    expect(page.locator("#run")).to_have_attribute("aria-pressed", "false")


def check_malformed_drafts(page, initial, initial_angle):
    bad_draft = {"version": 1, "knots": [0] * 7 + [99], "angle": 0, "selected": 0}
    for raw in ("{", json.dumps(bad_draft)):
        page.evaluate("([key, raw]) => localStorage.setItem(key, raw)", [DRAFT_KEY, raw])
        reopen_offline(page)
        assert knot_values(page) == initial
        expect(page.locator("#phase")).to_have_value(initial_angle)
        expect(page.locator("#run")).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#storage-status")).to_contain_text("草稿无法读取")


def check_step_mode(page):
    page.emulate_media(reduced_motion="reduce")
    run = page.locator("#run")
    expect(run).to_have_text("步进")
    before = int(page.locator("#phase").input_value())
    run.click()
    expect(page.locator("#phase")).to_have_value(str((before + 15) % 360))
    expect(run).to_have_attribute("aria-pressed", "false")
    page.get_by_role("button", name="操作手册").click()
    step_mode = page.get_by_role("dialog").get_by_role("checkbox")
    expect(step_mode).to_be_checked()
    step_mode.uncheck()
    page.locator("#guide-close").click()
    expect(run).to_have_text("试转一圈")
    reopen_offline(page)
    expect(run).to_have_text("试转一圈")


def check_manual_and_export(page, destination, acute):
    page.get_by_role("button", name="操作手册").click()
    guide = page.get_by_role("dialog", name="操作手册")
    expect(guide).to_be_visible()
    expect(guide).to_contain_text("50 mm")
    page.keyboard.press("Escape")
    expect(guide).to_be_hidden()

    page.get_by_role("button", name="急跃").click()
    with page.expect_download() as downloading:
        page.get_by_role("button", name="导出纸样").click()
    download = downloading.value
    assert download.suggested_filename.endswith(".svg")
    download.save_as(destination)
    root = ElementTree.parse(destination).getroot()
    check_sheet(root, acute)


def check_sheet(root, acute):
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert (root.get("width"), root.get("height")) == ("210mm", "297mm")
    assert root.find(".//*[@id='cam-outline']").get("d").rstrip().endswith("Z")
    calibration = root.find(".//*[@id='calibration']")
    assert float(calibration.get("x2")) - float(calibration.get("x1")) == 50
    targets = root.findall(".//*[@data-series='target']")
    actuals = root.findall(".//*[@data-series='actual']")
    assert [int(n.get("data-phase")) for n in targets] == list(range(0, 360, 45))
    assert [float(n.text) for n in targets] == acute
    assert len(actuals) == 8
    assert max(float(t.text) - float(a.text) for t, a in zip(targets, actuals)) > 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", action="store_true", help="save screenshot and SVG examples")
    options = parser.parse_args()
    chromium = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
    if not (PROJECT / "index.html").is_file():
        parser.error("build index.html first with npm run build")

    errors, requests = [], []
    with tempfile.TemporaryDirectory() as temporary, sync_playwright() as playwright, \
            ThreadingHTTPServer(("127.0.0.1", 0), StandalonePage) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/index.html"
        destination = PROJECT / "evidence" if options.evidence else Path(temporary)
        destination.mkdir(exist_ok=True)
        browser = playwright.chromium.launch(executable_path=chromium, headless=True)
        context, page = open_page(browser, url, 1366, 900, errors, requests)
        check_engraving(page)
        initial = knot_values(page)
        initial_angle = page.locator("#phase").input_value()
        if options.evidence:
            page.screenshot(path=destination / "desktop.png", full_page=True)
        for width in (390, 320):
            phone, small = open_page(browser, url, width, 844, errors, requests, mobile=True)
            if options.evidence and width == 390:
                small.screenshot(path=destination / "mobile.png", full_page=True)
            small.get_by_role("button", name="急跃").tap()
            assert knot_values(small) != initial
            export_mobile = small.locator("#export-mobile")
            expect(export_mobile).to_be_visible()
            with small.expect_download() as downloading:
                export_mobile.tap()
            mobile_sheet = ElementTree.parse(downloading.value.path()).getroot()
            check_sheet(mobile_sheet, knot_values(small))
            phone.close()
        acute = check_presets_and_edits(page, destination / "acute.png" if options.evidence else None)
        check_crank(page)
        check_storage(page)
        check_malformed_drafts(page, initial, initial_angle)
        check_step_mode(page)
        check_manual_and_export(page, destination / "acute.svg", acute)
        check_unavailable_storage(browser, url, errors, requests)
        version = browser.version
        context.close()
        browser.close()
        server.shutdown()
    assert not errors, errors
    assert not [request for request in requests if request.startswith(("http:", "https:")) and request != url], requests
    print(f"Chromium {version} passed standalone page checks at 1366, 390, and 320 px.")
    print("Passed presets, acute lift readings, pointer and keyboard edits, undo, playback, resume, invalid drafts, reduced motion, manual, and desktop/mobile SVG downloads.")
    print("Zero uncaught page errors. Only the standalone HTML was requested over HTTP. Interactions ran offline.")


if __name__ == "__main__":
    main()
