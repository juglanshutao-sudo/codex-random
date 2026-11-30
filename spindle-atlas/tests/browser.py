"""Exercise a single standalone HTML file with offline Chromium.

Run with python tests/browser.py [path/to/index.html]. Requires Python Playwright
and chromium on PATH, or the CHROMIUM environment variable set to its executable.
If enterprise policy denies file:// navigation, the script serves that one file
on loopback, blocks every other resource and takes the loaded page offline.
"""

import argparse
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
from threading import Thread
import xml.etree.ElementTree as ET

from playwright.sync_api import Error, Page, Route, expect, sync_playwright


@contextmanager
def serve_single_html(html: Path):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            content = html.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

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


def readout(page: Page, cell: int, pose: int) -> None:
    expect(page.locator("#current-cell")).to_have_text(f"{cell + 1:02}")
    expect(page.locator("#current-pose")).to_have_text(f"{pose + 1:02}")


def select_cell(page: Page, index: int) -> None:
    page.locator(f'button[data-cell="{index}"]').click()


def exercise_disc(page: Page) -> None:
    disc = page.get_by_role("slider", name="转动盘面选择画格")
    disc.press("End")
    readout(page, 11, 11)
    disc.press("ArrowRight")
    readout(page, 0, 0)
    disc.press("ArrowLeft")
    readout(page, 11, 11)
    disc.press("Home")
    readout(page, 0, 0)
    disc.press("Space")
    expect(page.locator("#play")).to_have_attribute("aria-pressed", "true")
    disc.press("Enter")
    expect(page.locator("#play")).to_have_attribute("aria-pressed", "false")
    disc.press("Home")
    disc.scroll_into_view_if_needed()
    box = disc.bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    radius = min(box["width"], box["height"]) * 0.36
    page.mouse.move(cx + radius, cy)
    page.mouse.down()
    page.mouse.move(cx, cy - radius, steps=12)
    page.mouse.up()
    readout(page, 3, 3)
    expect(disc).to_have_attribute("aria-valuenow", "4")
    disc.press("Home")


def exercise_visibility(page: Page) -> None:
    # Keep an observer alive in the same origin. The navigating page can lose
    # its DevTools console connection before its final lifecycle events arrive.
    with page.expect_popup() as popup:
        page.evaluate("() => { window.visibilityObserver = window.open('about:blank'); }")
    observer = popup.value
    page.bring_to_front()
    assert page.evaluate("document.visibilityState") == "visible"
    page.locator("#play").click()
    expect(page.locator("#play")).to_have_attribute("aria-pressed", "true")
    page.evaluate("""() => document.addEventListener("visibilitychange", () => {
        if (document.hidden) window.visibilityObserver.transportAtHide =
            document.querySelector("#play").getAttribute("aria-pressed");
    })""")
    page.goto("about:blank")
    observer.wait_for_function("typeof window.transportAtHide === 'string'", timeout=5000)
    assert observer.evaluate("window.transportAtHide") == "false"
    observer.close()


def inspect_export(page: Page, directory: Path, poses: list[int]) -> None:
    with page.expect_download() as download_event:
        page.locator("#export").click()
    download = download_event.value
    assert download.suggested_filename.lower().endswith(".svg"), download.suggested_filename
    output = directory / "download.svg"
    download.save_as(output)
    svg = ET.parse(output).getroot()
    svg_ns = "{http://www.w3.org/2000/svg}"
    assert svg.tag == f"{svg_ns}svg"
    assert (svg.get("width"), svg.get("height")) == ("210mm", "297mm")

    cells = svg.findall(f".//{svg_ns}g[@data-cell][@data-pose]")
    assert len(cells) == 12, f"Expected 12 printed figures, found {len(cells)}"
    by_cell = {int(cell.get("data-cell")): cell for cell in cells}
    assert set(by_cell) == set(range(12))
    figure_tags = {f"{svg_ns}{tag}" for tag in ("path", "polygon", "ellipse", "use")}
    for index, expected_pose in enumerate(poses):
        cell = by_cell[index]
        assert int(cell.get("data-pose")) == expected_pose, f"Wrong printed pose in cell {index + 1}"
        assert any(node.tag in figure_tags for node in cell.iter()), f"Empty figure {index + 1}"

    ids = {node.get("id") for node in svg.iter() if "id" in node.attrib}
    for node in svg.iter():
        for key, value in node.attrib.items():
            if key == "href" or key.endswith("}href"):
                assert value.startswith("data:") or (value.startswith("#") and value[1:] in ids), value


def exercise(page: Page, directory: Path) -> None:
    play = page.locator("#play")
    speed = page.locator("#rpm")
    sample = page.locator("#sample")
    expect(play).to_have_attribute("aria-pressed", "false")
    readout(page, 0, 0)
    first_moth = sample.screenshot()
    page.locator("#prev").click()
    readout(page, 11, 11)
    page.locator("#next").click()
    readout(page, 0, 0)
    exercise_disc(page)

    speed.focus()
    speed.press("Home")
    minimum = speed.input_value()
    speed.press("ArrowRight")
    assert float(speed.input_value()) > float(minimum)
    speed.press("End")
    play.click()
    expect(play).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#current-cell")).not_to_have_text("01")
    play.click()
    expect(play).to_have_attribute("aria-pressed", "false")

    for stride in (2, 11, 12, 1):
        page.locator(f'[data-stride="{stride}"]').click()
        readout(page, 0, 0)
        assert sample.screenshot() == first_moth
        for cell in range(1, 12):
            page.locator("#next").click()
            readout(page, cell, cell * stride % 12)
            if cell == 1:
                assert (sample.screenshot() == first_moth) == (stride == 12)

    select_cell(page, 0)
    page.locator("#pose-prev").click()
    readout(page, 0, 11)
    page.locator("#pose-next").click()
    readout(page, 0, 0)
    select_cell(page, 5)
    page.locator("#pose-next").click()
    readout(page, 5, 6)
    page.locator('[data-plate="hare"]').click()
    page.locator('[data-stride="12"]').click()
    first_hare = sample.screenshot()
    assert first_hare != first_moth
    select_cell(page, 3)
    page.locator("#pose-prev").click()
    readout(page, 3, 11)
    page.locator('[data-plate="jelly"]').click()
    page.locator('[data-stride="2"]').click()
    assert sample.screenshot() not in (first_moth, first_hare)
    select_cell(page, 3)
    readout(page, 3, 6)
    page.locator('[data-plate="moth"]').click()
    select_cell(page, 5)
    readout(page, 5, 6)
    edited = list(range(12))
    edited[5] = 6
    inspect_export(page, directory, edited)
    page.locator("#restore").click()
    readout(page, 0, 0)
    select_cell(page, 5)
    readout(page, 5, 5)
    page.locator('[data-plate="hare"]').click()
    select_cell(page, 3)
    readout(page, 3, 11)

    page.locator("#help").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    page.locator("#help-close").click()
    expect(dialog).to_be_hidden()
    page.locator("#help").click()
    dialog.press("Escape")
    expect(dialog).to_be_hidden()
    expect(page.locator("#help")).to_be_focused()

    page.set_viewport_size({"width": 390, "height": 844})
    select_cell(page, 11)
    page.locator("#pose-next").click()
    width, content = page.evaluate("""() => [
        document.documentElement.clientWidth,
        Math.max(document.body.scrollWidth, document.documentElement.scrollWidth)
    ]""")
    assert width == 390 and content <= width, f"390px viewport has {content}px of page content"
    exercise_visibility(page)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="?", type=Path, default=Path(__file__).resolve().parents[1] / "index.html")
    source = parser.parse_args().html.resolve(strict=True)
    executable = os.getenv("CHROMIUM") or shutil.which("chromium")
    if not executable:
        parser.exit(2, "Set CHROMIUM to the Chromium executable or put chromium on PATH.\n")

    with tempfile.TemporaryDirectory() as temporary, sync_playwright() as playwright, ExitStack() as services:
        directory = Path(temporary)
        standalone = directory / "index.html"
        shutil.copyfile(source, standalone)
        uri = standalone.as_uri()
        browser = playwright.chromium.launch(executable_path=executable)
        context = browser.new_context(offline=True, viewport={"width": 1440, "height": 920})
        errors: list[str] = []
        dependencies: list[str] = []
        context.on("weberror", lambda error: errors.append(str(error.error)))

        def restrict_resources(route: Route) -> None:
            url = route.request.url
            if url == uri or url.startswith(("blob:", "data:")):
                route.continue_()
            else:
                dependencies.append(url)
                route.abort()

        context.route("**/*", restrict_resources)
        page = context.new_page()
        try:
            page.goto(uri)
            mode = "file://, offline before navigation"
        except Error as exc:
            if "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(exc):
                raise
            uri = services.enter_context(serve_single_html(standalone))
            context.set_offline(False)
            page.goto(uri)
            context.set_offline(True)
            mode = "isolated loopback, offline after load (file:// blocked by browser policy)"
        assert page.url == uri
        exercise(page, directory)
        assert not errors, errors
        assert not dependencies, f"Standalone HTML requested additional resources: {dependencies}"
        browser.close()
    print(f"PASS [{mode}] — pointer and keyboard, playback and page hide, all 48 preset cells, "
          "specimen edits, A4 SVG download, dialog, 390px layout")


if __name__ == "__main__":
    main()
