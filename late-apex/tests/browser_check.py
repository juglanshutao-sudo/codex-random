"""Run with Python Playwright and Chromium. All checks use a temporary browser profile."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
SAVE_KEY = "late-apex:v1"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def local_site():
    handler = partial(QuietHandler, directory=str(PROJECT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def open_page(context, url, errors):
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("requestfailed", lambda req: errors.append(f"{req.url}: {req.failure}"))
    page.on("response", lambda res: errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)
    page.goto(url)
    expect(page.locator("#lap-time")).not_to_have_text("—")
    page.evaluate("document.fonts.ready")
    return page


def lap_seconds(clock):
    minutes, seconds = clock.split(":")
    return int(minutes) * 60 + float(seconds)


def rail_endpoints(page):
    # Transform the rendered rail into viewport coordinates, including mobile scaling.
    return page.locator(".am-rails path").first.evaluate("""rail => {
      const transform = rail.getScreenCTM();
      return [0, rail.getTotalLength()].map(length => {
        const point = rail.getPointAtLength(length).matrixTransform(transform);
        return { x: point.x, y: point.y };
      });
    }""")


def drag_gate(page, touchscreen=False):
    gate = page.locator(".apex-gate").first
    gate.scroll_into_view_if_needed()
    box = gate.bounding_box()
    start = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
    end = rail_endpoints(page)[1]
    assert box["width"] > 0 and box["height"] > 0
    before = page.locator("#lap-time").inner_text()
    value = gate.get_attribute("aria-valuenow")
    if touchscreen:
        cdp = page.context.new_cdp_session(page)
        for kind, points in [("touchStart", [start]), ("touchMove", [end]), ("touchEnd", [])]:
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
        cdp.detach()
    else:
        page.mouse.move(**start)
        page.mouse.down()
        page.mouse.move(**end, steps=6)
        page.mouse.up()
    expect(gate).not_to_have_attribute("aria-valuenow", value)
    expect(page.locator("#lap-time")).not_to_have_text(before)


def desktop_flow(browser, url, errors, race_image):
    with browser.new_context(viewport={"width": 1440, "height": 1000}, reduced_motion="no-preference") as context:
        page = open_page(context, url, errors)
        q = page.locator
        expect(q(".apex-gate")).to_have_count(6)
        expect(q("#reference option[value=best]")).to_be_disabled()
        expect(q("#best-time")).to_have_text("—")
        assert page.evaluate("Array.from(document.images).every(img => img.complete && img.naturalWidth > 0)")
        assert page.evaluate("Array.from(document.fonts).filter(f=>f.status==='loaded').length") >= 2

        q("#open-guide").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.keyboard.press("Escape")
        expect(q("#guide")).to_be_hidden()
        expect(q("#open-guide")).to_be_focused()

        base_path = q(".am-line").get_attribute("d")
        base_profile = q("#profile polyline").last.get_attribute("points")
        drag_gate(page)
        assert q(".am-line").get_attribute("d") != base_path
        assert q("#profile polyline").last.get_attribute("points") != base_profile

        second = q(".apex-gate").nth(1)
        second.focus()
        expect(q("#gate-number")).to_have_text("02")
        before_keys = q("#lap-time").inner_text()
        second.press("Home")
        expect(q("#offset")).to_have_value("-100")
        expect(q("#minus")).to_be_disabled()
        second.press("ArrowRight")
        expect(q("#offset")).to_have_value("-95")
        expect(q("#lap-time")).not_to_have_text(before_keys)
        q("#next-gate").click()
        expect(q("#gate-number")).to_have_text("03")
        before_slider = q("#lap-time").inner_text()
        q("#offset").press("End")
        expect(q("#offset")).to_have_value("100")
        expect(q("#plus")).to_be_disabled()
        q("#offset").press("ArrowLeft")
        expect(q("#offset")).to_have_value("99")
        expect(q("#lap-time")).not_to_have_text(before_slider)

        lap = q("#lap-time").inner_text()
        center = q("#reference-time").inner_text()
        assert lap != center
        q("#run").click()
        expect(q("body")).to_have_attribute("data-phase", "running")
        expect(q("#offset")).to_be_disabled()
        expect(q(".am-car")).to_have_attribute("visibility", "visible")
        expect(q(".am-ghost")).to_have_attribute("visibility", "visible")
        pose = q(".am-car").get_attribute("transform")
        expect(q(".am-car")).not_to_have_attribute("transform", pose)
        q("#run").click()
        expect(q("body")).to_have_attribute("data-phase", "paused")
        frozen = (q("#race-time").inner_text(), q(".am-car").get_attribute("transform"))
        page.wait_for_timeout(240)
        assert frozen == (q("#race-time").inner_text(), q(".am-car").get_attribute("transform"))
        q("#run").click()
        expect(q("body")).to_have_attribute("data-phase", "running")
        if race_image:
            race_image.parent.mkdir(parents=True, exist_ok=True)
            page.wait_for_function("""target => {
              const [m,s] = document.querySelector('#race-time').textContent.split(':').map(Number);
              return m * 60 + s >= target;
            }""", arg=lap_seconds(lap) * 0.45)
            page.screenshot(path=str(race_image), full_page=True)
        expect(q("body")).to_have_attribute("data-phase", "finished", timeout=35000)
        expect(q("#race-time")).to_have_text(lap)
        expect(q("#best-time")).to_have_text(lap)
        expect(q("#reference option[value=best]")).to_be_enabled()

        # Choose the completed best and compare against the same line, then edit without replacing the ghost.
        q("#reference").select_option("best")
        expect(q("#reference-time")).to_have_text(lap)
        expect(q("#lap-delta")).to_have_attribute("data-trend", "even")
        ghost_path = q(".am-ref").get_attribute("d")
        q("#minus").click()
        expect(q("#lap-time")).not_to_have_text(lap)
        expect(q("#reference-time")).to_have_text(lap)
        assert q(".am-ref").get_attribute("d") == ghost_path
        first_draft = q("#lap-time").inner_text()
        q("#run").click()
        q("#secondary").click()
        expect(q("body")).to_have_attribute("data-phase", "editing")
        expect(q("#race-time")).to_have_text("0:00.000")
        expect(q("#best-time")).to_have_text(lap)
        expect(q("#offset")).to_be_enabled()

        # Switch, edit another track, then reload and check both independent drafts and their ghost choices.
        scenery = q("#circuit-map > g[aria-hidden=true]").first
        initial_scenery = scenery.inner_html()
        first_id = q("#track").input_value()
        second_id = q("#track option").nth(1).get_attribute("value")
        q("#track").select_option(second_id)
        assert scenery.inner_html() != initial_scenery
        expect(q("#best-time")).to_have_text("—")
        expect(q("#gate-number")).to_have_text("01")
        q("#offset").press("Home")
        other_lap = q("#lap-time").inner_text()
        page.reload()
        expect(q("#track")).to_have_value(second_id)
        expect(q("#offset")).to_have_value("-100")
        expect(q("#lap-time")).to_have_text(other_lap)
        q("#track").select_option(first_id)
        assert scenery.inner_html() == initial_scenery
        expect(q("#gate-number")).to_have_text("03")
        expect(q("#offset")).to_have_value("94")
        expect(q("#reference")).to_have_value("best")
        expect(q("#reference-time")).to_have_text(lap)
        expect(q("#best-time")).to_have_text(lap)
        expect(q("#lap-time")).to_have_text(first_draft)
        q("#reference").select_option("center")
        expect(q("#reference-time")).to_have_text(center)
        q("#secondary").click()
        expect(q("#offset")).to_have_value("-35")
        expect(q("#best-time")).to_have_text(lap)
        reset_lap = q("#lap-time").inner_text()
        q("#run").click()
        q("#jump").click()
        expect(q("body")).to_have_attribute("data-phase", "finished")
        fastest = min((lap, reset_lap), key=lap_seconds)
        expect(q("#best-time")).to_have_text(fastest)
        expect(q("#run")).to_be_focused()
        print(f"Desktop: three input methods, timing, pause/resume/finish, compare, cancel, reset, "
              f"skip and persistence. Lap {lap}, center {center}.")


def mobile_and_recovery(browser, url, errors):
    with browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True,
                             is_mobile=True, device_scale_factor=1, reduced_motion="reduce") as context:
        page = open_page(context, url, errors)
        q = page.locator
        for width in [320, 390]:
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"overflow at {width}px"
            assert abs(q(".circuit").bounding_box()["width"] - q("main").bounding_box()["width"]) < 1
            assert page.evaluate("document.querySelector('#circuit-map').getBoundingClientRect().width > 240")
        drag_gate(page, touchscreen=True)
        nudge = q("#plus") if q("#plus").is_enabled() else q("#minus")
        nudge.tap()
        lap = q("#lap-time").inner_text()
        q("#run").tap()
        expect(q("body")).to_have_attribute("data-phase", "finished")
        expect(q("#race-time")).to_have_text(lap)
        expect(q("#best-time")).to_have_text(lap)
        page.emulate_media(reduced_motion="no-preference")
        q("#map-return").tap()
        expect(q("#offset")).to_be_focused()
        q("#run").tap()
        expect(q("#map-transport")).to_be_in_viewport()
        expect(q("#map-transport")).to_be_focused()
        q("#map-transport").tap()
        expect(q("body")).to_have_attribute("data-phase", "paused")
        q("#map-transport").tap()
        expect(q("body")).to_have_attribute("data-phase", "running")
        q("#map-return").tap()
        expect(q("body")).to_have_attribute("data-phase", "editing")
        expect(q("#offset")).to_be_focused()
        expect(q("#offset")).to_be_in_viewport()
        page.evaluate("key => localStorage.setItem(key, '{broken')", SAVE_KEY)
        page.reload()
        expect(q("#status")).to_contain_text("存档")
        expect(q("#best-time")).to_have_text("—")
        q("#plus").tap()
        page.reload()
        expect(q("#offset")).to_have_value("-25")
        expect(q("#status")).to_have_text("")
        print("Mobile: 320/390 px widths, touch drag, map playback controls, reduced-motion finish, damaged-save recovery.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="Override the browser executable.")
    parser.add_argument("--race-image", type=Path, help="Save a desktop mid-race PNG.")
    args = parser.parse_args()
    errors = []
    with local_site() as url, sync_playwright() as playwright:
        executable = args.chromium or shutil.which("chromium") or shutil.which("google-chrome")
        with playwright.chromium.launch(executable_path=executable) as browser:
            print(f"Chromium {browser.version}")
            desktop_flow(browser, url, errors, args.race_image)
            mobile_and_recovery(browser, url, errors)
    assert not errors, "\n".join(errors)
    print("No page exceptions, console errors, failed requests, or missing assets.")


if __name__ == "__main__":
    main()
