"""Run Chromium end-to-end checks. Pass --evidence to update the two screenshots."""

import argparse
import base64
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import Error, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STORAGE_KEY = "polar-room.v1"
FIELD_THUMB = """() => {
  const thumb = document.createElement('canvas');
  thumb.width = 96;
  thumb.height = 58;
  thumb.getContext('2d').drawImage(document.querySelector('#field'), 0, 0, 96, 58);
  return thumb.toDataURL();
}"""


@contextmanager
def serve():
    class StaticFile(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(StaticFile, directory=ROOT)) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def open_page(context, url, errors, standalone=None):
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.set_default_timeout(10000)
    try:
        page.goto(url)
    except Error as error:
        if standalone is None or "ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
            raise
        # Managed Chromium may block file: navigation. Deliver only the original
        # file bytes; the context remains offline for every other request.
        url = "https://offline.invalid/index.html"
        page.route(url, lambda route: route.fulfill(path=standalone, content_type="text/html;charset=utf-8"))
        page.goto(url)
        print("Chromium policy blocks file: URLs; loaded the isolated HTML bytes offline")
    expect(page.locator("#analyzer")).to_be_enabled()
    page.evaluate("document.fonts.ready")
    page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    return page


def save_evidence(page, path):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "horizontal overflow"
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=path, full_page=True, animations="disabled")


def expect_field_change(page, action):
    before = page.evaluate(FIELD_THUMB)
    action()
    page.wait_for_function(f"previous => ({FIELD_THUMB})() !== previous", arg=before)


def range_key(page, selector):
    slider = page.locator(selector)
    before = slider.input_value()
    if selector == "#axis":
        key = "ArrowLeft" if before == slider.get_attribute("max") else "ArrowRight"
    else:
        key = "End" if before == slider.get_attribute("min") else "Home"
    expect_field_change(page, lambda: slider.press(key))
    assert slider.input_value() != before, selector


def move_group(page, touch=False):
    canvas = page.locator("#field")
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    x = box["x"] + box["width"] * 414 / 800
    y = box["y"] + box["height"] * 142 / 480
    target_x, target_y = x + box["width"] * 0.065, y + box["height"] * 0.04

    if touch:
        page.touchscreen.tap(x, y)
        session = page.context.new_cdp_session(page)

        def drag():
            for kind, points in [
                ("touchStart", [{"x": x, "y": y}]),
                ("touchMove", [{"x": target_x, "y": target_y}]),
                ("touchEnd", []),
            ]:
                session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
    else:
        page.mouse.click(x, y)

        def drag():
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(target_x, target_y, steps=6)
            page.mouse.up()

    expect_field_change(page, drag)
    moved = page.evaluate("""key => {
      const saved = JSON.parse(localStorage.getItem(key));
      const scene = saved.scenes[saved.active];
      return scene.edits[scene.selected];
    }""", STORAGE_KEY)
    assert moved["dx"] > 0 and moved["dy"] > 0, moved
    if touch:
        session.detach()


def check_export(page):
    with page.expect_download() as downloading:
        page.locator("#export").click()
    download = downloading.value
    assert download.suggested_filename.lower().endswith(".png")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "export.png"
        download.save_as(path)
        data = path.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    size, colors, mean_error = page.evaluate("""async encoded => {
      const blob = await (await fetch('data:image/png;base64,' + encoded)).blob();
      const image = await createImageBitmap(blob);
      const canvas = document.createElement('canvas');
      canvas.width = 80;
      canvas.height = 48;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(image, 0, 0, 80, 48);
      const pixels = ctx.getImageData(0, 0, 80, 48).data;
      ctx.drawImage(document.getElementById('field'), 0, 0, 80, 48);
      const preview = ctx.getImageData(0, 0, 80, 48).data;
      let difference = 0;
      for (let i = 0; i < pixels.length; i += 4) {
        for (let c = 0; c < 3; c++) difference += Math.abs(pixels[i+c] - preview[i+c]);
      }
      return [[image.width, image.height], new Set(new Uint32Array(pixels.buffer)).size,
              difference / (80 * 48 * 3)];
    }""", base64.b64encode(data).decode())
    assert size == [2400, 1440] and colors > 30, (size, colors)
    assert mean_error < 10, f"export differs from edited preview: {mean_error:.2f} / 255"
    print(f"PNG export decoded at {size[0]} × {size[1]} with {colors} sampled colors")


def desktop(page, evidence):
    cards = page.locator("button[data-scene]")
    expect(cards).to_have_count(3)
    assert len(set(cards.all_inner_texts())) == 3
    thumbs = cards.locator("canvas")
    expect(thumbs).to_have_count(3)
    colors = thumbs.evaluate_all("""canvases => canvases.map(c => {
      const {data} = c.getContext('2d').getImageData(0, 0, c.width, c.height);
      return new Set(new Uint32Array(data.buffer)).size;
    })""")
    assert min(colors) > 20, "specimen thumbnails should contain rendered artwork"
    assert page.locator("#ticks > *").count() > 2
    save_evidence(page, evidence / "desktop.png" if evidence else None)
    initial_image = page.evaluate(FIELD_THUMB)
    initial_angle = page.locator("#analyzer").input_value()
    expand = page.locator("#expand-view")
    original_field = page.locator("#field").bounding_box()
    expand.click()
    expect(expand).to_have_attribute("aria-expanded", "true")
    assert page.locator("#field").bounding_box()["width"] > original_field["width"]
    page.keyboard.press("Escape")
    expect(expand).to_have_attribute("aria-expanded", "false")
    dial = page.locator("#dial")
    bounds = dial.bounding_box()
    expect_field_change(page, lambda: dial.click(position={
        "x": bounds["width"] * 0.8, "y": bounds["height"] * 0.35
    }))
    dial_angle = page.locator("#analyzer").input_value()
    assert dial_angle != initial_angle
    expect(page.locator("#angle-value")).to_have_text(dial_angle + "°")
    page.locator("#undo").click()
    expect(page.locator("#analyzer")).to_have_value(initial_angle)
    # Control labels update synchronously, painting is scheduled on the next frame.
    page.wait_for_function(f"initial => ({FIELD_THUMB})() === initial", arg=initial_image)
    scene_images = {initial_image}
    for index in (1, 2, 0):
        expect_field_change(page, cards.nth(index).click)
        scene_images.add(page.evaluate(FIELD_THUMB))
    assert len(scene_images) == 3, "each specimen should render a distinct image"

    move_group(page)
    expect_field_change(page, lambda: page.locator("#field").press("ArrowRight"))
    expect_field_change(page, lambda: page.locator("#undo").click())

    groups = page.locator("#group option")
    group_count = groups.count()
    assert group_count >= 2
    marker = page.locator("#film-handle")
    expect(marker).to_be_visible()
    position = marker.evaluate("el => [el.style.left, el.style.top].join(',')")
    page.locator("#group").select_option(index=1)
    page.wait_for_function("""old => {
        const el = document.getElementById('film-handle');
        return !el.hidden && [el.style.left, el.style.top].join(',') !== old;
    }""", arg=position)
    original_axis = page.locator("#axis").input_value()
    range_key(page, "#axis")
    range_key(page, "#gain")
    page.locator("#undo").click()
    page.locator("#undo").click()
    expect(page.locator("#axis")).to_have_value(original_axis)
    expect(page.locator("#remove-strip")).to_be_disabled()
    page.locator("#add-strip").click()
    expect(groups).to_have_count(group_count + 1)
    page.locator("#remove-strip").click()
    expect(groups).to_have_count(group_count)
    page.locator("#undo").click()
    expect(groups).to_have_count(group_count + 1)

    range_key(page, "#analyzer")
    saved_angle = page.locator("#analyzer").input_value()
    page.wait_for_function("key => Boolean(localStorage.getItem(key))", arg=STORAGE_KEY)
    page.reload()
    expect(page.locator("#analyzer")).to_have_value(saved_angle)
    expect(groups).to_have_count(group_count + 1)
    expect(page.locator("#store-state")).to_contain_text("已保存至本机")
    check_export(page)
    page.locator("#reset").click()
    expect(groups).to_have_count(group_count)
    expect(page.locator("#analyzer")).to_have_value(initial_angle)
    page.locator("#undo").click()
    expect(groups).to_have_count(group_count + 1)
    page.locator("#reset").click()
    page.locator("#help").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(page.locator("#help")).to_be_focused()

    page.evaluate("key => localStorage.setItem(key, '{broken')", STORAGE_KEY)
    page.reload()
    expect(page.locator("#store-state")).to_contain_text("已恢复")
    expect(cards).to_have_count(3)
    expect(page.locator("#analyzer")).to_have_value(initial_angle)
    expect(groups).to_have_count(group_count)
    expect_field_change(page, cards.nth(1).click)
    print("Desktop edits, specimen switching, undo, restore, dialog and corrupt data passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", action="store_true")
    options = parser.parse_args()
    evidence = ROOT / "evidence" if options.evidence else None
    executable = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
    errors = []
    with serve() as url, sync_playwright() as pw:
        with pw.chromium.launch(executable_path=executable) as browser:
            with browser.new_context(viewport={"width": 1440, "height": 950}) as context:
                desktop(open_page(context, url, errors), evidence)
            with browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                     is_mobile=True, has_touch=True) as context:
                page = open_page(context, url, errors)
                save_evidence(page, evidence / "mobile.png" if evidence else None)
                cards = page.locator("button[data-scene]")
                for i in (2, 0):
                    cards.nth(i).scroll_into_view_if_needed()
                    expect_field_change(page, cards.nth(i).tap)
                move_group(page, touch=True)
                print("Mobile viewport and genuine touch drag passed")
            for width, height in ((320, 568), (1024, 768)):
                with browser.new_context(viewport={"width": width, "height": height}) as context:
                    page = open_page(context, url, errors)
                    save_evidence(page, None)
                    clipped = page.locator("button, select, input").evaluate_all("""els =>
                      els.filter(el => el.checkVisibility() && el.getClientRects().length)
                         .filter(el => { const r = el.getBoundingClientRect();
                           return r.left < -0.5 || r.right > innerWidth + 0.5; })
                         .map(el => el.id || el.innerText)""")
                    assert not clipped, (width, clipped)
                    print(f"{width} × {height} layout fits with all controls inside viewport width")
            with TemporaryDirectory() as folder, browser.new_context(offline=True) as context:
                context.add_init_script("""Object.defineProperty(window, 'localStorage', {
                    get() { throw new DOMException('Access denied', 'SecurityError'); }
                });""")
                single_file = Path(folder) / "index.html"
                shutil.copyfile(ROOT / "index.html", single_file)
                page = open_page(context, single_file.as_uri(), errors, standalone=single_file)
                range_key(page, "#analyzer")
                expect(page.locator("#store-state")).to_contain_text("存储不可用")
                print("Offline file opens and remains editable with storage denied")
    assert not errors, errors


if __name__ == "__main__":
    main()
