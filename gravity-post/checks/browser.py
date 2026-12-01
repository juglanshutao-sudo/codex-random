"""Exercise the distributed HTML using real Chromium input and optional screenshots."""
import argparse
import csv
import io
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def adjust(page, name, value):
    """Click the track, then use arrow keys for adjustment on the native control."""
    slider = page.locator("#" + name)
    box = slider.bounding_box()
    low, high = [float(slider.get_attribute(attr)) for attr in ("min", "max")]
    x = 5.5 + (box["width"] - 11) * (value - low) / (high - low)
    slider.click(position={"x": x, "y": box["height"] / 2})
    steps = round((value - float(slider.input_value())) * 10)
    for _ in range(abs(steps)):
        slider.press("ArrowRight" if steps > 0 else "ArrowLeft")
    assert abs(float(slider.input_value()) - value) < 0.001


def save_image(page, directory, name):
    if directory:
        png = page.screenshot(full_page=True, animations="disabled")
        from PIL import Image
        Image.open(io.BytesIO(png)).convert("RGB").save(directory / (name + ".webp"), quality=93, method=6)


def run(browser, url, evidence):
    errors, external = [], []

    def watch(page):
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: external.append(req.url) if req.url.startswith(("http:", "https:"))
                and not req.url.startswith(url.rsplit("/", 1)[0] + "/") else None)

    desktop = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
    page = desktop.new_page()
    watch(page)
    page.goto(url)
    expect(page.locator("#projectedSpeed")).to_contain_text("km/s")
    page.evaluate("document.fonts.ready")
    initial_plot = page.locator("#plot").screenshot()
    page.reload()
    expect(page.locator("#projectedSpeed")).to_contain_text("km/s")
    assert page.locator("#plot").screenshot() == initial_plot, "default artwork changed on reload"
    save_image(page, evidence, "desktop")
    expect(page.locator("#timeline")).to_be_disabled()
    page.locator("#guideOpen").click()
    expect(page.locator("#guideDialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#guideOpen")).to_be_focused()
    page.locator("#logOpen").click()
    expect(page.locator("#logList")).to_contain_text("尚无飞行记录")
    page.keyboard.press("Escape")

    # Contact, first-surface playback, pause, reference change, recovery.
    adjust(page, "bSlider", 0.0)
    expect(page.locator("#feedback")).to_contain_text("表面")
    expect(page.locator("#nearMetric")).to_have_text("0")
    expect(page.locator("#projectedSpeed")).to_have_text("—")
    page.locator("#execute").click()
    page.wait_for_function("Number(document.querySelector('#timeline').value)>15")
    page.locator("#execute").click()
    expect(page.locator("#plotPhase")).to_have_text("回放暂停")
    progress = page.locator("#timeline").input_value()
    relative_plot = page.locator("#plot").screenshot()
    page.locator("#frameInertial").click()
    assert page.locator("#plot").screenshot() != relative_plot
    assert progress == page.locator("#timeline").input_value()
    page.locator("#execute").click()
    page.locator("#skipFlight").click()
    expect(page.locator("#plotPhase")).to_have_text("触及表面")
    expect(page.locator("#logCount")).to_have_text("01")
    page.locator("#resetDraft").click()
    expect(page.locator("#projectedSpeed")).to_contain_text("km/s")

    # Reach all three windows using native pointer and keyboard inputs.
    for mission, (b, v) in enumerate([(2.2, 7.1), (-2.0, 6.6), (-1.9, 6.9)]):
        if mission:
            page.locator("#missionNext").click()
        adjust(page, "bSlider", b)
        adjust(page, "vSlider", v)
        expect(page.locator("#speedRow")).to_have_attribute("data-match", "yes")
        expect(page.locator("#headingRow")).to_have_attribute("data-match", "yes")
        page.locator("#execute").click()
        if mission == 0:
            expect(page.locator("#plotPhase")).to_have_text("抵达窗口", timeout=10000)
        else:
            page.locator("#skipFlight").click()
        expect(page.locator("#plotPhase")).to_have_text("抵达窗口")
    expect(page.locator("#logCount")).to_have_text("04")
    page.reload()
    expect(page.locator("#missionTitle")).to_have_text("零度航线")
    expect(page.locator("#frameInertial")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#logCount")).to_have_text("04")
    page.locator("#logOpen").click()
    expect(page.locator(".log-restore")).to_have_count(4)
    page.get_by_role("button", name="调出02 迎星减速 · 抵达窗口", exact=False).click()
    expect(page.locator("#missionTitle")).to_have_text("迎星减速")
    expect(page.locator("#gainMetric")).to_contain_text("−")
    expect(page.locator("#plotPhase")).to_have_text("抵达窗口")
    page.locator("#timeline").focus()
    page.locator("#timeline").press("Home")
    expect(page.locator("#plotPhase")).to_have_text("回放暂停")
    page.locator("#timeline").press("End")
    expect(page.locator("#logCount")).to_have_text("04")
    page.locator("#missionTitle").click()  # leave keyboard focus review to the assertions above
    save_image(page, evidence, "braking")
    page.locator("#logOpen").click()
    with page.expect_download() as pending:
        page.locator("#csvExport").click()
    download = pending.value
    with TemporaryDirectory() as tmp:
        path = Path(tmp, "flight.csv")
        download.save_as(path)
        with path.open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
    assert len(rows) == 181 and all(r["mission_id"] == "02" for r in rows)
    for row in rows:
        assert abs(float(row["inertial_x_R"]) - float(row["relative_x_R"]) - float(row["planet_x_R"])) < 1e-10
    assert float(rows[0]["t_s"]) < 0 < float(rows[-1]["t_s"])
    desktop.close()

    mobile = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True, locale="zh-CN", reduced_motion="reduce")
    page = mobile.new_page()
    watch(page)
    page.goto(url)
    expect(page.locator("#projectedSpeed")).to_contain_text("km/s")
    page.evaluate("document.fonts.ready")
    save_image(page, evidence, "mobile")
    for width in (320, 390, 768, 820, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="偏距减一格").tap()
    expect(page.locator("#bValue")).to_have_text("+3.7")
    page.get_by_role("button", name="偏距加一格").tap()
    expect(page.locator("#bValue")).to_have_text("+3.8")
    page.locator("#execute").tap()
    expect(page.locator("#plotPhase")).to_have_text("偏离窗口")
    page.locator("#logOpen").tap()
    expect(page.locator(".log-restore")).to_have_count(1)
    page.keyboard.press("Escape")
    page.emulate_media(reduced_motion="no-preference")
    page.locator("#execute").tap()
    expect(page.locator("#plot")).to_be_in_viewport(ratio=0.95)
    page.locator("#chartPlay").tap()
    expect(page.locator("#plotPhase")).to_have_text("回放暂停")
    page.locator("#chartPlay").tap()
    expect(page.locator("#plotPhase")).to_have_text("飞越进行中")
    mobile.close()

    # Damaged storage and blocked storage still allow an actual flight.
    for init, warning in [
        ("localStorage.setItem('gravity-post.journal','{broken')", "恢复"),
        ("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})", "本次打开")
    ]:
        context = browser.new_context(reduced_motion="reduce")
        context.add_init_script(init)
        page = context.new_page()
        watch(page)
        page.goto(url)
        expect(page.locator("#storageNote")).to_contain_text(warning)
        page.locator("#execute").click()
        expect(page.locator("#logCount")).to_have_text("01")
        context.close()

    file_context = browser.new_context(offline=True, reduced_motion="reduce")
    page = file_context.new_page()
    watch(page)
    try:
        page.goto((ROOT / "index.html").as_uri())
    except BrowserError as error:
        if "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
            raise
        print("SKIP · file:// navigation blocked by managed Chromium policy; testing offline after local HTTP load")
        file_context.set_offline(False)
        page.goto(url)
        file_context.set_offline(True)
    page.locator("#execute").click()
    expect(page.locator("#logCount")).to_have_text("01")
    file_context.close()
    assert not errors, errors
    assert not external, external
    print("PASS · desktop, touch, both frames, natural playback, pause/seek, contact, three targets, "
          "journal/reload, 181-row CSV, disconnected execution, reduced motion, storage recovery, six widths")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path, help="write desktop, braking and mobile WebP images")
    parser.add_argument("--chromium", default=shutil.which("chromium"), help="optional system Chromium executable")
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    handler = partial(QuietHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as playwright:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(executable_path=args.chromium)
        try:
            run(browser, f"http://127.0.0.1:{server.server_port}/index.html", args.evidence)
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
