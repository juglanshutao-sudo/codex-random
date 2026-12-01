#!/usr/bin/env python3
"""Check the built survey with Playwright, disconnecting Chromium after the HTML loads."""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import shutil
from threading import Thread
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

from playwright.sync_api import expect, sync_playwright


APP = Path(__file__).resolve().parents[1] / "index.html"
RATE = 48000
WALLS = ("north", "east", "south", "west")
# Surveyor's original measurements, independent of the site's JavaScript model.
CASES = {
    "folio": ("档案阅览室", (3.5, 5.4, 7.4, 2.2)),
    "gallery": ("长廊展厅", (3.05, 2.4, 5.0, 5.6)),
    "depot": ("旧仓库", (5.15, 3.7, 2.9, 7.5)),
}
# Record the real Web Audio scheduling calls and all nonzero packet onsets.
PROBE = """
(() => {
  const proto = AudioBufferSourceNode.prototype;
  const start = proto.start, stop = proto.stop;
  window.audioAudit = { starts: [], stops: 0 };
  proto.start = function (...args) {
    const buf = this.buffer;
    const pcm = buf.getChannelData(0);
    const bits = new Uint32Array(pcm.buffer, pcm.byteOffset, pcm.length);
    let hash = 2166136261, peak = 0, energy = 0, prior = -512;
    const onsets = [];
    for (let i = 0; i < pcm.length; i++) {
      hash = Math.imul(hash ^ bits[i], 16777619);
      peak = Math.max(peak, Math.abs(pcm[i]));
      energy += pcm[i] * pcm[i];
      if (pcm[i] !== 0) {
        if (i - prior > 5) onsets.push(i);
        prior = i;
      }
    }
    const result = start.apply(this, args);
    audioAudit.starts.push({when:args[0], rate:buf.sampleRate, speed:this.playbackRate.value,
      channels:buf.numberOfChannels, duration:buf.duration, onsets, peak, energy, hash:hash >>> 0});
    return result;
  };
  proto.stop = function (...args) {
    const result = stop.apply(this, args);
    audioAudit.stops++;
    return result;
  };
})();
"""


@contextmanager
def launch_url(app, use_file):
    if use_file:
        yield app.as_uri()
        return
    html = app.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def open_page(browser, url, issues, mobile=False):
    viewport = {"width": 390, "height": 844} if mobile else {"width": 1440, "height": 1000}
    context = browser.new_context(viewport=viewport, device_scale_factor=1, has_touch=mobile,
                                  is_mobile=mobile, accept_downloads=True)
    context.add_init_script(PROBE)

    def guard(route):
        request = route.request
        if (urlparse(request.url).scheme in {"http", "https"}
                and (request.url != url or request.resource_type != "document")):
            issues.append(f"unexpected request: {request.url}")
            route.abort()
        else:
            route.continue_()

    context.route("**/*", guard)
    page = context.new_page()
    page.set_default_timeout(4000)
    page.on("pageerror", lambda err: issues.append(f"page error: {err}"))
    page.on("console", lambda msg: issues.append(msg.text) if msg.type == "error" else None)
    page.on("websocket", lambda sock: issues.append(f"websocket: {sock.url}"))
    page.goto(url, wait_until="load")
    context.set_offline(True)
    assert page.evaluate("navigator.onLine === false")
    expect(page.locator("#trace")).to_be_visible()
    return context, page


def capture(page, evidence, name):
    if evidence:
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        page.screenshot(path=evidence / name, full_page=True, animations="disabled")


def assert_count(page, recorded, compatible):
    expect(page.locator("#record-count")).to_contain_text(re.compile(rf"{recorded}\s*/\s*3"))
    expect(page.locator("#compatible")).to_contain_text(re.compile(rf"\b{compatible}\b"))


def hidden_solution(page):
    expect(page.locator("#solution")).to_be_hidden()
    expect(page.locator("#blueprint svg")).to_have_count(0)
    expect(page.locator("#save")).to_be_disabled()


def choose(page, assignment):
    for wall, index in zip(WALLS, assignment, strict=True):
        page.locator(f"[data-wall='{wall}']").select_option(str(index))


def answer(case):
    distances = CASES[case][1]
    return [sorted(distances).index(d) for d in distances]


def expected_onsets(case, station):
    north, east, south, west = CASES[case][1]
    if station == "east":
        east -= 1
        west += 1
    if station == "north":
        north -= 1
        south += 1
    return sorted(round(2 * d / 343 * RATE) for d in (north, east, south, west))


def listen(page, station, stop_early=False):
    count = page.evaluate("audioAudit.starts.length")
    initial_stops = page.evaluate("audioAudit.stops")
    idle = page.locator("#listen-label").inner_text()
    page.locator("#listen").click()
    page.wait_for_function("n => audioAudit.starts.length >= n + 3", arg=count)
    batch = page.evaluate("n => audioAudit.starts.slice(n)", count)
    assert len(batch) == 3
    expected = expected_onsets("folio", station)
    for recording in batch:
        assert recording["onsets"] == expected, (station, expected, recording)
        assert (recording["channels"], recording["rate"], recording["speed"]) == (1, RATE, 0.25)
        assert 0 < recording["peak"] <= 1 and math.isfinite(recording["energy"])
        assert recording["energy"] > 0 and recording["hash"] == batch[0]["hash"]
    for current, following in zip(batch, batch[1:]):
        assert abs(following["when"] - current["when"] - current["duration"] * 4 - 0.18) < 0.001
    if stop_early:
        page.locator("#listen").click()
        assert page.evaluate("audioAudit.stops") >= initial_stops + 3
    expect(page.locator("#listen-label")).to_have_text(idle)
    return batch[0]["hash"]


def check_case_dimensions(page, case):
    north, east, south, west = CASES[case][1]
    text = page.locator("#dimensions").inner_text()
    values = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]
    assert len(values) >= 2 and abs(values[0] - east - west) <= 0.01, (case, text)
    assert abs(values[1] - north - south) <= 0.01, (case, text)


def export_plan(page, case, destination=None, action="#save"):
    expect(page.locator("#solution")).to_be_visible()
    expect(page.locator("#blueprint svg")).to_have_count(1)
    expect(page.locator("#save")).to_be_enabled()
    check_case_dimensions(page, case)
    with page.expect_download() as pending:
        page.locator(action).click()
    download = pending.value
    assert download.suggested_filename.lower().endswith(".svg")
    svg = download.path().read_bytes()
    root = ET.fromstring(svg)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    dimensions = root.attrib["viewBox"].split()
    assert len(dimensions) == 4 and all(float(v) > 0 for v in dimensions[2:])
    assert CASES[case][0] in "".join(root.itertext())
    same = page.evaluate("""source => {
        const file = new DOMParser().parseFromString(source, 'image/svg+xml').documentElement;
        return file.isEqualNode(document.querySelector('#blueprint svg'));
    }""", svg.decode("utf-8"))
    assert same, "downloaded SVG differs from the solved on-screen blueprint"
    if destination:
        destination.write_bytes(svg)


def reject(page, expected_words):
    page.locator("#check").click()
    feedback = page.locator("#survey-feedback")
    expect(feedback).to_contain_text(re.compile(expected_words))
    hidden_solution(page)
    return feedback.inner_text()


def solve(page, case, tap=False):
    choose(page, answer(case))
    check = page.locator("#check")
    if tap:
        check.tap()
    else:
        check.click()
    expect(page.locator("#solution")).to_be_visible()
    expect(page.locator("#save")).to_be_enabled()
    check_case_dimensions(page, case)


def check_desktop(page, evidence):
    case = page.locator("#case")
    assert case.input_value() == "folio"
    assert_count(page, 2, 2)
    hidden_solution(page)
    hint = page.locator("#hint-body")
    expect(hint).to_be_hidden()
    capture(page, evidence, "desktop.png")
    page.locator("#about").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_be_hidden()
    page.locator("#hint").click()
    expect(hint).to_be_visible()
    page.locator("#hint").click()
    expect(hint).to_be_hidden()

    trace = page.locator("#trace")
    old_trace = trace.evaluate("el => el.toDataURL()")
    initial_peak = page.locator("#peak-readout").inner_text()
    page.locator("[data-peak='2']").click()
    expect(page.locator("#peak-readout")).not_to_have_text(initial_peak)
    sample = expected_onsets("folio", "origin")[2]
    readout = page.locator("#peak-readout")
    expect(readout).to_contain_text("P3")
    expect(readout).to_contain_text(f"{sample * 1000 / RATE:.2f} ms")
    expect(readout).to_contain_text(f"{sample * 343 / (2 * RATE):.2f} m")
    assert trace.evaluate("el => el.toDataURL()") != old_trace
    east_hash = listen(page, "east", stop_early=True)
    choose(page, answer("folio"))
    missing = reject(page, "北|测站|补录|观测")

    north_button = page.locator("[data-station='north']")
    north_button.click()
    assert_count(page, 3, 1)
    north_hash = listen(page, "north")
    assert north_hash != east_hash
    for station in ("east", "north"):
        page.locator(f"[data-station='{station}']").click()
        assert_count(page, 3, 1)
    # Show a recorded comparison and a selected peak without revealing a solution.
    choose(page, ["", "", "", ""])
    capture(page, evidence, "comparison.png")
    incomplete = reject(page, "选择|分配|填|指定|完整|未选峰|四面")
    choose(page, [0, 0, 2, 3])
    duplicate = reject(page, "重复|同一|各|一次|唯一")
    choose(page, [3, 2, 1, 0])
    inconsistent = reject(page, "不|冲突|矛盾|偏移|抵触|相反")
    assert len({incomplete, missing, duplicate, inconsistent}) == 4
    assert_count(page, 3, 1)
    solve(page, "folio")
    if evidence:
        page.locator("#solution").screenshot(path=evidence / "solved.png", animations="disabled")
    export_plan(page, "folio", evidence / "recovered.svg" if evidence else None)

    for other in ("gallery", "depot"):
        case.select_option(other)
        assert_count(page, 2, 2)
        hidden_solution(page)
        north_button.click()
        solve(page, other)
        export_plan(page, other)
    case.select_option("folio")
    assert_count(page, 3, 1)
    expect(page.locator("#solution")).to_be_visible()
    assert [page.locator(f"[data-wall='{w}']").input_value() for w in WALLS] == [
        str(index) for index in answer("folio")
    ]
    page.locator("[data-wall='north']").select_option("3")
    hidden_solution(page)
    solve(page, "folio")
    page.locator("#reset").click()
    assert_count(page, 2, 2)
    hidden_solution(page)
    for wall in WALLS:
        assert page.locator(f"[data-wall='{wall}']").input_value() == ""
    case.select_option("gallery")
    assert_count(page, 3, 1)
    expect(page.locator("#solution")).to_be_visible()
    return {"east": east_hash, "north": north_hash}


def check_mobile(page, evidence):
    assert page.evaluate("navigator.maxTouchPoints > 0 && innerWidth === 390")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    capture(page, evidence, "mobile.png")
    page.locator("[data-station='north']").tap()
    assert_count(page, 3, 1)
    page.locator("[data-peak='3']").tap()
    solve(page, "folio", tap=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    export_plan(page, "folio", action="#solution-save")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=APP)
    parser.add_argument("--file", action="store_true", help="open a file URL directly instead of loopback")
    parser.add_argument("--chromium", default=os.getenv("CHROMIUM_PATH") or shutil.which("chromium"))
    parser.add_argument("--evidence", type=Path, help="write desktop and mobile screenshots and recovered SVG")
    args = parser.parse_args()
    app = args.app.resolve()
    if not app.is_file():
        parser.error(f"Missing built app: {app}")
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    issues = []
    with launch_url(app, args.file) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        desktop, page = open_page(browser, url, issues)
        audio = check_desktop(page, args.evidence)
        desktop.close()
        phone, mobile = open_page(browser, url, issues, mobile=True)
        check_mobile(mobile, args.evidence)
        phone.close()
        version = browser.version
        browser.close()
    assert not issues, issues
    print(json.dumps({"chromium": version, "offline_after_load": True, "solved": list(CASES),
                      "mobile_touch_solution": True, "audio_hashes": audio, "errors": issues}, indent=2))


if __name__ == "__main__":
    main()
