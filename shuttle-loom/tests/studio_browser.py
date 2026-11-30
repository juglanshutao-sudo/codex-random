"""Run with Python Playwright and Chromium: python tests/studio_browser.py."""
import configparser
import functools
import os
from pathlib import Path
import shutil
import tempfile
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
ARCHIVED = "烟霞试样"
FIRST_COLOR = "#0b6655"
BACKUP_COLOR = "#753ba3"


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def source_url():
    handler = functools.partial(QuietFiles, directory=str(PROJECT.parent))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/{PROJECT.name}/index.html"
        finally:
            server.shutdown()
            thread.join()


def canvas_sample(page, selector):
    """Compare painted pixels after scheduled rendering, regardless of backing resolution."""
    return page.locator(selector).evaluate("""async canvas => {
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        const thumb = document.createElement('canvas');
        thumb.width = thumb.height = 80;
        thumb.getContext('2d').drawImage(canvas, 0, 0, 80, 80);
        return thumb.toDataURL();
    }""")


def check_inspection_room(page):
    room = page.locator("#inspection-view")
    expect(room).to_be_visible()
    case = room.locator("#in-case")
    options = case.locator("option")
    assert options.count() >= 2
    first = "red-seam"
    expect(case).to_have_value(first)
    second = options.nth(1).get_attribute("value")
    progress = room.locator("#in-progress")
    initial = progress.inner_text()
    room.locator("#in-hint").click()
    expect(room.locator("#in-hint-copy")).to_be_visible()
    room.locator("#in-diff").click()
    matrix = room.locator("#in-matrix")
    expect(matrix).to_be_visible()
    matrix.press("ArrowRight")
    room.locator("#in-locate").click()
    expect(room.locator("#in-pos")).to_have_value("1")
    room.locator("#in-kind").select_option("tieup")
    matrix.press("ArrowDown")
    room.locator("#in-locate").click()
    expect(room.locator("#in-pos")).to_have_value("1")
    expect(room.locator("#in-shaft")).to_have_value("3")
    room.locator("#in-diff").click()

    # Use the same controls as the player for one incorrect and one correct repair.
    result = room.locator("#in-result")
    room.locator("#in-kind").select_option("threading")
    room.locator("#in-pos").select_option("1")
    room.locator("#in-value").select_option("0")
    room.locator("#in-submit").click()
    expect(result).to_have_attribute("data-state", "wrong")
    expect(progress).to_have_text(initial)
    room.locator("#in-value").select_option("1")
    room.locator("#in-submit").click()
    expect(result).to_have_attribute("data-state", "solved")
    expect(room.locator("#in-diff-count")).to_contain_text("偏差 0 /")
    completed = progress.inner_text()
    assert completed != initial

    page.reload()
    expect(case).to_have_value(first)
    expect(result).to_have_attribute("data-state", "solved")
    expect(progress).to_have_text(completed)
    case.select_option(second)
    expect(result).to_have_attribute("data-state", "idle")
    expect(progress).to_have_text(completed)
    case.select_option(first)
    expect(result).to_have_attribute("data-state", "solved")


def check_presets_and_playback(page):
    presets = page.locator("#presets button")
    expect(presets).to_have_count(4)
    expect(page.locator("#yarn-colors input")).to_have_count(8)
    paintings = set()
    for button in presets.all():
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#sample-title")).to_have_text(button.inner_text())
        paintings.add(canvas_sample(page, "#cloth"))
    assert len(paintings) == 4, "Distinct presets must paint distinct swatches"
    presets.first.click()
    front = canvas_sample(page, "#cloth")
    page.locator('[data-face="back"]').click()
    back = canvas_sample(page, "#cloth")
    assert back != front
    page.locator('[data-zoom="4"]').click()
    assert canvas_sample(page, "#cloth") != back
    page.locator("#play").click()
    current = page.locator('[data-pb="pick"]')
    first = current.inner_text()
    page.get_by_role("button", name="下一梭").click()
    assert current.inner_text() != first
    page.get_by_role("button", name="重来").click()
    expect(current).to_have_text(first)
    page.keyboard.press("Escape")


def edit_weave(page):
    color = page.get_by_label("经纱 A", exact=True)
    original_color = color.input_value()
    before = canvas_sample(page, "#cloth")
    color.fill(FIRST_COLOR)
    assert canvas_sample(page, "#cloth") != before

    yarn = page.locator("#yarn-dialog")
    page.locator("#edit-yarns").click()
    slot = yarn.locator('[data-slot="0"]')
    old_slot = slot.get_attribute("aria-label")
    yarn.get_by_label("纱色 D", exact=True).check()
    slot.click()
    new_slot = slot.get_attribute("aria-label")
    assert old_slot != new_slot
    yarn.get_by_role("button", name="应用纱序").click()
    page.locator("#edit-yarns").click()
    expect(slot).to_have_attribute("aria-label", new_slot)
    page.keyboard.press("Escape")

    draft = page.locator("#draft-dialog")
    before_structure = canvas_sample(page, "#structure")
    for apply in (False, True):
        page.locator("#edit-draft").click()
        draft.get_by_role("tab", name="绑综").click()
        tie = draft.get_by_role("button", name="踏板 1，综框 1", exact=True)
        expect(tie).to_have_attribute("aria-pressed", "true")
        tie.click()
        expect(tie).to_have_attribute("aria-pressed", "false")
        draft.get_by_role("button", name="应用织造图" if apply else "取消", exact=True).click()
        changed = canvas_sample(page, "#structure") != before_structure
        assert changed == apply, "Applying and cancelling the draft must have distinct effects"
    return original_color


def check_downloads(page, tmp):
    for fmt in ("wif", "png"):
        page.locator("#export-button").click()
        with page.expect_download() as entry:
            page.locator("#export-" + fmt).click()
        download = entry.value
        assert download.suggested_filename == f"{ARCHIVED}.{fmt}"
        download.save_as(tmp / f"swatch.{fmt}")

    draft = configparser.ConfigParser(interpolation=None)
    draft.read(tmp / "swatch.wif", encoding="utf-8-sig")
    assert draft["WIF"]["Version"] == "1.1"
    assert draft["TEXT"]["Title"] == ARCHIVED
    assert draft["TIEUP"]["1"] == "2"  # Shaft 1 was released in the editor.
    assert "11,102,85" in draft["COLOR TABLE"].values()
    assert len(draft["WARP COLORS"]) == int(draft["WARP"]["Threads"])

    # Use Chromium's image decoder rather than trusting the PNG header.
    file_input = page.evaluate_handle("""() => {
        const input = document.createElement('input');
        input.type = 'file';
        return input;
    }""").as_element()
    file_input.set_input_files(tmp / "swatch.png")
    dimensions = file_input.evaluate("""async el => {
        const image = await createImageBitmap(el.files[0]);
        const size = [image.width, image.height];
        image.close();
        return size;
    }""")
    file_input.dispose()
    assert dimensions == [1600, 1600]


def save_and_restore(page, original_color, tmp):
    color = page.get_by_label("经纱 A", exact=True)
    page.locator("#save-button").click()
    page.get_by_label("样布名称").fill(ARCHIVED)
    page.get_by_role("button", name="保存样布").click()
    page.reload()
    expect(page.locator("#sample-title")).to_have_text(ARCHIVED)
    expect(color).to_have_value(FIRST_COLOR)
    check_downloads(page, tmp)

    color.fill(BACKUP_COLOR)
    page.locator("#nav-library").click()
    entries = page.locator("#library article")
    expect(entries).to_have_count(1)
    entries.first.get_by_role("button", name="调入织造台").click()
    page.locator("#cancel-load").click()
    page.locator("#nav-studio").click()
    expect(color).to_have_value(BACKUP_COLOR)

    page.locator("#nav-library").click()
    entries.first.get_by_role("button", name="调入织造台").click()
    page.get_by_role("button", name="先存旧稿，再调入").click()
    expect(color).to_have_value(FIRST_COLOR)
    page.locator("#nav-library").click()
    expect(entries).to_have_count(2)
    entries.first.get_by_role("button", name="调入织造台").click()
    expect(color).to_have_value(BACKUP_COLOR)

    page.locator("#reset-work").click()
    page.locator("#cancel-reset").click()
    expect(color).to_have_value(BACKUP_COLOR)
    page.locator("#reset-work").click()
    page.locator("#confirm-reset").click()
    expect(color).to_have_value(original_color)
    page.locator("#nav-library").click()
    expect(entries).to_have_count(2)
    entries.first.get_by_role("button", name="移除").click()
    page.locator("#cancel-delete").click()
    expect(entries).to_have_count(2)
    entries.first.get_by_role("button", name="移除").click()
    page.locator("#confirm-delete").click()
    page.reload()
    page.locator("#nav-library").click()
    expect(entries).to_have_count(1)
    entries.first.get_by_role("button", name="调入织造台").click()
    expect(color).to_have_value(FIRST_COLOR)


def check_narrow_layout(page):
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for trigger in ("edit-draft", "edit-yarns", "play", "guide", "export-button"):
        page.locator("#" + trigger).click()
        modal = page.locator("dialog[open]")
        expect(modal).to_be_visible()
        assert modal.evaluate("""e => {
            const r = e.getBoundingClientRect();
            return r.left >= 0 && r.right <= innerWidth && e.scrollWidth <= e.clientWidth + 1;
        }"""), trigger + " dialog overflows mobile viewport"
        page.keyboard.press("Escape")
    page.locator("#nav-inspection").click()
    expect(page.locator("#in-case")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def exercise(browser, url, tmp, standalone=None):
    context = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    errors = []
    requests = []
    try:
        if standalone:
            context.set_offline(True)
            # Deliver only the document, including reloads. No network, sibling
            # assets or dev server can satisfy a missing dependency.
            context.route("**/*", lambda route: route.fulfill(
                path=standalone, content_type="text/html; charset=utf-8"
            ) if route.request.url == url else route.abort())
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        if standalone:
            page.on("request", lambda request: requests.append(request.url))
        page.goto(url)
        check_inspection_room(page)
        page.locator("#nav-studio").click()
        expect(page.get_by_role("heading", name="织造台", exact=True)).to_be_visible()
        check_presets_and_playback(page)
        original = edit_weave(page)
        save_and_restore(page, original, tmp)
        check_narrow_layout(page)
        assert not errors, errors
        if standalone:
            external = [item for item in requests if item != url and not item.startswith(("data:", "blob:"))]
            assert not external, f"Standalone loaded extra resources: {external}"
    finally:
        context.close()


def main():
    with sync_playwright() as playwright, tempfile.TemporaryDirectory() as folder:
        chromium = playwright.chromium
        executable = os.environ.get("CHROMIUM_PATH")
        if not executable and not Path(chromium.executable_path).is_file():
            executable = shutil.which("chromium") or shutil.which("google-chrome")
        browser = chromium.launch(executable_path=executable)
        try:
            tmp = Path(folder)
            with source_url() as url:
                exercise(browser, url, tmp)
                print("PASS  project source over HTTP", flush=True)
            standalone = PROJECT / "shuttle-loom.html"
            if standalone.is_file():
                exercise(browser, "http://127.0.0.1/shuttle-loom.html", tmp, standalone=standalone)
                print("PASS  standalone HTML with network offline", flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
