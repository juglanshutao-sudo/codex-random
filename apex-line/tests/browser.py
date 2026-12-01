"""Exercise the energy strategy editor in a real Chromium browser."""
import argparse
import json
import os
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


KEY = "apex-line.energy.v1"
MODES = ["保电", "均衡", "强推"]


def seconds(text):
    match = re.search(r"(\d+):(\d{2}\.\d{3})", text)
    assert match, f"Missing lap time in {text!r}"
    return int(match[1]) * 60 + float(match[2])


def number(text):
    match = re.search(r"[+−-]?[\d.]+", text)
    assert match, text
    return float(match[0].replace("−", "-"))


def open_page(context, url, errors):
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator('#track [data-gate="0"]')).to_be_visible()
    page.evaluate("document.fonts.ready")
    return page


def saved(page):
    return page.evaluate("key => JSON.parse(localStorage.getItem(key))", KEY)


def check_strategy(page, levels, zone):
    q = page.locator
    run = page.evaluate("""([levels, i]) => {
      const m = ApexModel, r = m.solve(levels);
      return {lap:r.lap, base:m.solve(m.baseLevels).lap, finish:r.finishCharge,
              valid:r.valid, floor:m.reserve, sector:r.zones[i]};
    }""", [levels, zone])
    assert abs(seconds(q("#lap").inner_text()) - run["lap"]) <= 0.00051
    assert abs(seconds(q("#baseline").inner_text()) - run["base"]) <= 0.00051
    delta = run["lap"] - run["base"]
    assert abs(number(q("#delta").inner_text()) - delta) <= 0.00051
    pace = "与基准持平" if abs(delta) < 0.0005 else "快于基准" if delta < 0 else "慢于基准"
    expect(q("#delta-label")).to_have_text(pace)
    assert abs(number(q("#finish-charge").inner_text()) - run["finish"]) <= 0.051
    assert number(q("#reserve").inner_text()) == run["floor"]
    expect(q("#eligibility")).to_contain_text("余量达标" if run["valid"] else "余量不足")
    expect(q(f"#mode-{levels[zone]}")).to_have_attribute("aria-pressed", "true")
    for field, key in [("#sector-use", "used"), ("#sector-regen", "recovered")]:
        assert abs(number(q(field).inner_text()) - run["sector"][key]) <= 0.051
    for index, level in enumerate(levels):
        line = q(f'[data-zone-line="{index}"]')
        expect(line).to_have_attribute("data-level", str(level))
    return run


def select_zone(page, zone, touch=False):
    tag = page.locator(f'[data-gate="{zone}"] .apex-tag')
    tag.tap() if touch else tag.click()
    expect(page.locator("#gate-number")).to_contain_text(f"S{zone + 1:02d}")


def deploy_all(page, level):
    for zone in range(8):
        select_zone(page, zone)
        button = page.locator(f"#mode-{level}")
        if button.get_attribute("aria-pressed") != "true":
            button.click()


def capture(page, directory, filename):
    if directory:
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=directory / filename, full_page=True, animations="disabled")


def verify_card(page, levels, run):
    with page.expect_download() as event:
        page.locator("#export").click()
    download = event.value
    assert not download.failure() and download.suggested_filename.endswith(".svg")
    root = ET.parse(download.path()).getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert root.tag == "{http://www.w3.org/2000/svg}svg" and root.get("viewBox")
    text = "".join(root.itertext())
    assert "NaN" not in ET.tostring(root, encoding="unicode")
    for time in [run["lap"], run["base"]]:
        assert f"{time:.3f}" in text
    assert f'{run["finish"]:.1f}' in text and str(round(run["floor"])) in text
    fields = [element.text for element in root.findall(".//s:text", ns)]
    assert ("达标" if run["valid"] else "未达标") in fields
    sectors = page.evaluate("levels => ApexModel.solve(levels).zones", levels)
    for i, level in enumerate(levels):
        row = root.find(f'.//s:g[@data-zone="S{i+1:02d}"]', ns)
        assert row is not None and row.get("data-level") == str(level)
        values = [element.text for element in row.findall("s:text", ns)]
        assert values[2:] == [MODES[level], f'{sectors[i]["used"]:.1f}',
                              f'{sectors[i]["recovered"]:.1f}', f'{sectors[i]["time"]:.3f}']


def check_seek(page, levels):
    chart = page.locator("#chart")
    width = chart.bounding_box()["width"]
    chart.click(position={"x": 32 + (width - 36) * 0.57, "y": 28})
    expect(page.locator("#mode")).to_contain_text("回放暂停")
    elapsed = seconds(page.locator("#elapsed").inner_text())
    assert 0 < elapsed < seconds(page.locator("#lap").inner_text())
    expect(chart.locator("[data-cursor]")).to_have_attribute("visibility", "visible")
    for car, values in [("draft", levels), ("baseline", page.evaluate("ApexModel.baseLevels"))]:
        prediction = page.evaluate("""([levels, time]) => {
          const p = ApexModel.atTime(ApexModel.solve(levels), time);
          return [p.x, p.y];
        }""", [values, elapsed])
        marker = page.locator(f'[data-car="{car}"]')
        expect(marker).to_be_visible()
        position = marker.evaluate("g => { const p = g.transform.baseVal[0].matrix; return [p.e,p.f]; }")
        assert all(abs(a-b) < 0.08 for a, b in zip(position, prediction))


def check_replay(page):
    q = page.locator
    q("#scrub").press("Home")
    q("#play").click()
    expect(q("#play")).to_contain_text("暂停回放")
    first, last = page.evaluate("""async () => {
      const read = now => [now, document.querySelector('#elapsed').textContent];
      const next = () => new Promise(resolve => requestAnimationFrame(now => resolve(read(now))));
      const first = await next();
      await new Promise(resolve => setTimeout(resolve, 550));
      return [first, await next()];
    }""")
    speedup = (seconds(last[1]) - seconds(first[1])) * 1000 / (last[0] - first[0])
    assert 3.7 < speedup < 4.3, speedup
    q("#play").click()
    paused = q("#scrub").input_value()
    page.wait_for_timeout(230)
    expect(q("#scrub")).to_have_value(paused)
    q("#scrub").press("End")
    q("#scrub").press("ArrowLeft")
    q("#play").click()
    expect(q("#play")).to_contain_text("重新回放", timeout=15000)
    expect(q("#scrub")).to_have_value("1000")
    q("#play").click()
    expect(q("#play")).to_contain_text("暂停回放")
    assert int(q("#scrub").input_value()) < 100
    return speedup


def desktop(browser, url, captures, errors):
    with browser.new_context(viewport={"width": 1440, "height": 1000}) as context:
        page = open_page(context, url, errors)
        q = page.locator
        initial = page.evaluate("ApexModel.initial")
        expect(q("#gate-name")).to_contain_text("望海弯")
        expect(q("#undo")).to_be_disabled()
        check_strategy(page, initial, 3)
        # Select a zone by keyboard and change a real deployment setting.
        gate = q('[data-gate="0"]')
        gate.focus()
        gate.press("Enter")
        expect(gate).to_be_focused()
        q("#mode-2").click()
        edited = initial.copy()
        edited[0] = 2
        check_strategy(page, edited, 0)
        assert saved(page) == {"v": 1, "levels": edited, "selected": 0}
        q("#reset").click()
        check_strategy(page, initial, 3)
        q("#undo").click()
        check_strategy(page, edited, 0)
        page.close()
        page = open_page(context, url, errors)
        q = page.locator
        check_strategy(page, edited, 0)
        q("#next").click()
        expect(q("#gate-number")).to_contain_text("S02")
        q("#prev").click()
        expect(q("#gate-number")).to_contain_text("S01")
        q("#guide").click()
        expect(q("#help")).to_be_visible()
        page.keyboard.press("Escape")
        expect(q("#help")).to_be_hidden()

        deploy_all(page, 2)
        full = [2] * 8
        invalid = check_strategy(page, full, 7)
        assert not invalid["valid"]
        verify_card(page, full, invalid)
        q("#search-best").click()
        expect(q("#best-result")).to_contain_text("6,561")
        expect(q("#best-result")).to_contain_text("418")
        optimum = page.evaluate("""() => {
          const r = ApexModel.best();
          return {levels:r.levels, lap:r.lap, feasible:r.feasible, examined:r.examined};
        }""")
        assert optimum["examined"] == 3**8 and optimum["feasible"] == 418
        q("#apply-best").click()
        chosen = saved(page)
        assert chosen["levels"] == optimum["levels"]
        result = check_strategy(page, chosen["levels"], chosen["selected"])
        assert result["valid"] and abs(result["lap"] - optimum["lap"]) < 1e-9
        verify_card(page, chosen["levels"], result)
        select_zone(page, 3)
        check_seek(page, chosen["levels"])
        capture(page, captures, "desktop.png")
        rate = check_replay(page)
        q("#undo").click()
        check_strategy(page, full, 7)
        print(f"Desktop: {optimum['examined']} strategies, {optimum['feasible']} eligible; optimum "
              f"{result['lap']:.3f} s / {result['finish']:.1f} kJ. Replay {rate:.2f}×.")


def mobile(browser, url, captures, errors):
    with browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                             is_mobile=True, has_touch=True, reduced_motion="reduce") as context:
        page = open_page(context, url, errors)
        q = page.locator
        assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # A single boosted first sector beats the reference but misses the reserve.
        select_zone(page, 0, touch=True)
        q("#mode-2").tap()
        levels = page.evaluate("ApexModel.initial")
        levels[0] = 2
        run = check_strategy(page, levels, 0)
        assert not run["valid"]
        q("#guide").tap()
        expect(q("#help")).to_be_visible()
        q("#close-help").tap()
        expect(q("#help")).to_be_hidden()
        capture(page, captures, "mobile.png")
        print(f"Touch edit: {run['lap']:.3f} s / {run['finish']:.1f} kJ, below reserve.")


def recover_storage(browser, url, errors):
    with browser.new_context() as context:
        page = open_page(context, url, errors)
        initial = page.evaluate("ApexModel.initial")
        for broken in ["{broken", json.dumps({"v": 1, "selected": 99, "levels": [2]})]:
            page.evaluate("([key, val]) => localStorage.setItem(key, val)", [KEY, broken])
            page.reload()
            check_strategy(page, initial, 3)
            assert saved(page)["levels"] == initial
        page.evaluate("""key => { localStorage.removeItem(key);
          localStorage.setItem('apex-line.draft.v1', JSON.stringify({v:1, offsets:Array(8).fill(11), selected:0}));
        }""", KEY)
        page.reload()
        check_strategy(page, initial, 3)
    with browser.new_context() as context:
        context.add_init_script("""Object.defineProperty(window, 'localStorage', {get() {
          throw new DOMException('Storage unavailable', 'SecurityError');
        }});""")
        page = open_page(context, url, errors)
        page.locator("#mode-0").click()
        edited = page.evaluate("ApexModel.initial")
        edited[3] = 0
        check_strategy(page, edited, 3)
        expect(page.locator("#storage")).to_contain_text("本机存储不可用")
        print("Corrupt, out-of-schema, previous format and blocked storage handled.")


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
