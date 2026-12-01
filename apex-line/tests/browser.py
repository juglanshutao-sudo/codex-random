"""Exercise the static site in Chromium. See README for environment setup."""
import argparse
import json
import os
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


DRAFT = [7, 2, 5, -5, -3, 4, -4, 2]
KEY = "apex-line.draft.v1"


def lap_seconds(text):
    match = re.search(r"(\d+):(\d{2}\.\d{3})", text)
    assert match, f"Missing lap time in {text!r}"
    return 60 * int(match[1]) + float(match[2])


def open_page(context, url, errors):
    page = context.new_page()
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    expect(page.locator("[data-gate='1'] .apex-handle")).to_be_visible()
    page.evaluate("document.fonts.ready")
    return page


def check_laps(page, offsets):
    expected = page.evaluate(
        "(offsets) => [ApexModel.solve(offsets).lap, ApexModel.solve().lap]", offsets
    )
    for field, seconds in zip(("#lap", "#baseline"), expected):
        actual = lap_seconds(page.locator(field).inner_text())
        assert abs(actual - seconds) <= 0.000501, (field, actual, seconds)
    delta = float(page.locator("#delta").inner_text().replace("−", "-").split()[0])
    assert abs(delta - (expected[0] - expected[1])) <= 0.000501
    return expected[0]


def saved_state(page):
    return page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", KEY)


def screenshot(page, directory, name):
    if directory:
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=directory / name, animations="disabled", full_page=True)


def verify_export(page, offsets):
    with page.expect_download() as pending:
        page.locator("#export").click()
    download = pending.value
    assert not download.failure()
    assert download.suggested_filename.endswith(".svg")
    root = ET.parse(download.path()).getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert root.tag == "{http://www.w3.org/2000/svg}svg" and root.get("viewBox")
    assert root.find(".//s:path[@data-line='current']", ns) is not None
    assert root.find(".//s:path[@data-line='baseline']", ns) is not None
    assert "NaN" not in ET.tostring(root, encoding="unicode")
    text = "".join(root.itertext())
    for field in ("#lap", "#baseline"):
        assert f"{lap_seconds(page.locator(field).inner_text()):.3f}" in text
    fields = [node.text for node in root.findall(".//s:text", ns)]
    triplets = list(zip(fields, fields[1:], fields[2:]))
    names = page.evaluate("ApexModel.gates.map(g => g.name)")
    for index, (name, value) in enumerate(zip(names, offsets)):
        sign = "+" if value > 0 else "−" if value < 0 else ""
        assert (f"T{index+1:02d}", name, f"{sign}{abs(value)} m") in triplets


def seek_selected_corner(page, offsets, selected):
    # Click the plotted station for the selected gate, then check the lap clock.
    chart = page.locator("#chart")
    distance_ratio, seconds = page.evaluate("""([offsets, selected]) => {
      const m = ApexModel, idx = m.gates[selected].index;
      return [m.center[idx].station / m.trackLength, m.solve(offsets).times[idx]];
    }""", [offsets, selected])
    width = chart.bounding_box()["width"]
    chart.click(position={"x": 32 + distance_ratio*(width - 36), "y": 25})
    expect(page.locator("#mode")).to_contain_text("回放暂停")
    actual = lap_seconds(page.locator("#elapsed").inner_text())
    assert abs(actual - seconds) < 0.2, (actual, seconds)
    assert page.locator("#chart [data-cursor]").get_attribute("visibility") == "visible"
    for car, values in (("draft", offsets), ("baseline", [0] * len(offsets))):
        target = page.evaluate("""([values, time]) => {
          const p = ApexModel.atTime(ApexModel.solve(values), time);
          return [p.x, p.y];
        }""", [values, actual])
        marker = page.locator(f"[data-car='{car}']")
        expect(marker).to_be_visible()
        position = marker.evaluate("g => { const p = g.transform.baseVal[0].matrix; return [p.e, p.f]; }")
        assert all(abs(a-b) < 0.08 for a, b in zip(position, target)), (position, target)


def desktop(browser, url, captures, errors):
    with browser.new_context(viewport={"width": 1440, "height": 1000}) as context:
        page = open_page(context, url, errors)
        q = page.locator
        expect(q("#gate-name")).to_contain_text("折桥弯")
        expect(q("#offset")).to_have_value("2")
        expect(q("#undo")).to_be_disabled()
        start = check_laps(page, DRAFT)

        # Project two SVG points through its actual transform, including narrow viewports.
        drag = q("[data-gate='1'] .apex-handle").evaluate("""circle => {
          const x = circle.cx.baseVal.value, y = circle.cy.baseVal.value;
          return [[x,y], [x+4,y+8]].map(([a,b]) => {
            const p = new DOMPoint(a,b).matrixTransform(circle.getScreenCTM());
            return [p.x,p.y];
          });
        }""")
        page.mouse.move(*drag[0])
        page.mouse.down()
        page.mouse.move(*drag[1], steps=8)
        page.mouse.up()
        changed = DRAFT.copy()
        changed[1] = int(q("#offset").input_value())
        assert changed[1] != DRAFT[1], "Dragging T02 must change its real offset"
        dragged_lap = check_laps(page, changed)
        assert abs(dragged_lap - start) > 0.001
        print(f"T02 drag: {DRAFT[1]} → {changed[1]} m; lap {start:.3f} → {dragged_lap:.3f} s.")
        q("#undo").click()
        expect(q("#offset")).to_have_value("2")
        check_laps(page, DRAFT)
        expect(q("#undo")).to_be_disabled()

        # T03 selection, keyboard editing, button bounds, reset and restoration.
        q("[data-gate='2'] .apex-tag").click()
        gate = q("[data-gate='2']")
        expect(gate).to_be_focused()
        gate.press("ArrowRight")
        expect(q("#offset")).to_have_value("6")
        q("#offset").press("Home")
        expect(q("#offset")).to_have_value("-11")
        expect(q("#decrease")).to_be_disabled()
        q("#offset").press("End")
        expect(q("#increase")).to_be_disabled()
        q("#decrease").click()
        q("#offset").press("ArrowLeft")
        changed = DRAFT.copy()
        changed[2] = 9
        check_laps(page, changed)
        assert saved_state(page) == {"v": 1, "offsets": changed, "selected": 2}
        q("#reset").click()
        check_laps(page, DRAFT)
        q("#undo").click()
        check_laps(page, changed)
        page.close()
        page = open_page(context, url, errors)
        q = page.locator
        expect(q("#gate-name")).to_contain_text("东发夹")
        expect(q("#offset")).to_have_value("9")
        check_laps(page, changed)
        q("#prev").click()
        expect(q("#gate-name")).to_contain_text("折桥弯")
        q("#next").click()
        expect(q("#gate-name")).to_contain_text("东发夹")
        q("#guide").click()
        expect(q("#help")).to_be_visible()
        page.keyboard.press("Escape")
        expect(q("#help")).to_be_hidden()

        q("#reset").click()
        q("#offset").press("End")
        faster = DRAFT.copy()
        faster[1] = 11
        tuned = check_laps(page, faster)
        assert tuned < lap_seconds(q("#baseline").inner_text())
        seek_selected_corner(page, faster, 1)
        screenshot(page, captures, "desktop.png")
        verify_export(page, faster)
        q("#scrub").press("Home")
        q("#play").click()
        expect(q("#play")).to_contain_text("暂停回放")
        # Compare elapsed simulation time to two real animation-frame timestamps.
        first, last = page.evaluate("""async () => {
          const read = now => [now, document.querySelector('#elapsed').textContent];
          const next = () => new Promise(resolve => requestAnimationFrame(now => resolve(read(now))));
          const first = await next();
          await new Promise(resolve => setTimeout(resolve, 550));
          return [first, await next()];
        }""")
        speedup = (lap_seconds(last[1]) - lap_seconds(first[1])) * 1000 / (last[0] - first[0])
        assert 3.7 < speedup < 4.3, speedup
        q("#play").click()
        expect(q("#play")).to_contain_text("继续回放")
        paused = q("#scrub").input_value()
        page.wait_for_timeout(250)
        expect(q("#scrub")).to_have_value(paused)
        q("#scrub").press("End")
        q("#scrub").press("ArrowLeft")
        q("#play").click()
        expect(q("#play")).to_contain_text("重新回放", timeout=15000)
        expect(q("#scrub")).to_have_value("1000")
        q("#play").click()
        expect(q("#play")).to_contain_text("暂停回放")
        assert int(q("#scrub").input_value()) < 100
        print(f"Desktop replay ({speedup:.2f}×), undo, reopen and SVG export verified.")


def mobile(browser, url, captures, errors):
    with browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                             is_mobile=True, has_touch=True, reduced_motion="reduce") as context:
        page = open_page(context, url, errors)
        q = page.locator
        assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        q("#next").tap()
        expect(q("#gate-name")).to_contain_text("东发夹")
        q("#increase").tap()
        edited = DRAFT.copy()
        edited[2] += 1
        check_laps(page, edited)
        q("#guide").tap()
        expect(q("#help")).to_be_visible()
        q("#close-help").tap()
        expect(q("#help")).to_be_hidden()
        screenshot(page, captures, "mobile.png")
        print("Mobile touch edit, guide, reduced-motion preference and viewport width verified.")


def recover_storage(browser, url, errors):
    with browser.new_context() as context:
        page = open_page(context, url, errors)
        page.evaluate("key => localStorage.setItem(key, '{broken')", KEY)
        page.reload()
        expect(page.locator("#offset")).to_have_value("2")
        check_laps(page, DRAFT)
        expect(page.locator("#status")).to_contain_text("旧草案无法读取")
        page.locator("#increase").click()
        assert saved_state(page)["offsets"][1] == 3
        page.evaluate("([key, val]) => localStorage.setItem(key, val)",
                      [KEY, json.dumps({"v": 1, "selected": 99, "offsets": []})])
        page.reload()
        expect(page.locator("#offset")).to_have_value("2")
        check_laps(page, DRAFT)
    with browser.new_context() as context:
        context.add_init_script("""Object.defineProperty(window, 'localStorage', {get() {
          throw new DOMException('Storage unavailable', 'SecurityError');
        }});""")
        page = open_page(context, url, errors)
        page.locator("#increase").click()
        edited = DRAFT.copy()
        edited[1] += 1
        check_laps(page, edited)
        expect(page.locator("#storage")).to_contain_text("本机存储不可用")
        print(f"Invalid drafts recovered; storage-blocked edit remained usable ({page.locator('#storage').inner_text()}).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:3000")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    failures = []
    with sync_playwright() as pw:
        binary = os.getenv("CHROMIUM") or shutil.which("chromium")
        with pw.chromium.launch(executable_path=binary) as chrome:
            desktop(chrome, args.url, args.screenshots, failures)
            mobile(chrome, args.url, args.screenshots, failures)
            recover_storage(chrome, args.url, failures)
    assert not failures, failures
    print("No uncaught page errors.")
