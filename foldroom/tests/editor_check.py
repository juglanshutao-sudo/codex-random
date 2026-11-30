"""Exercise the assembled file:// editor with Playwright and system Chromium."""

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
EDIT_TITLE = "偏航的月亮"
EDIT_BODY = "河岸边的一盏灯。\nThe moon came back."

# Downsample the artwork before hashing to check visible differences at preview scale.
PAINT_HASH = """() => {
    const page = document.querySelector('#stage-page');
    const sample = document.createElement('canvas');
    sample.width = 120;
    sample.height = Math.round(sample.width * page.height / page.width);
    const ctx = sample.getContext('2d');
    ctx.drawImage(page, 0, 0, sample.width, sample.height);
    const pixels = ctx.getImageData(0, 0, sample.width, sample.height).data;
    let hash = 2166136261;
    for (const channel of pixels) hash = Math.imul(hash ^ channel, 16777619);
    return hash >>> 0;
}"""


def check_repaint(page, operation):
    before = page.evaluate(PAINT_HASH)
    operation()
    page.wait_for_function(f"previous => ({PAINT_HASH})() !== previous", arg=before)


def download_book(page: Page, folder: Path, filename: str):
    with page.expect_download() as waiting:
        page.locator("#download").click()
    download = waiting.value
    assert download.suggested_filename.lower().endswith(".json"), download.suggested_filename
    destination = folder / filename
    download.save_as(destination)
    return json.loads(destination.read_text(encoding="utf-8"))


def choose_theme(page: Page, value: str):
    radio = page.locator(f'input[name="theme"][value="{value}"]')
    radio.locator("xpath=ancestor::label").click()
    expect(radio).to_be_checked()


def no_overflow(page: Page):
    width, content = page.evaluate(
        "[document.documentElement.clientWidth, document.documentElement.scrollWidth]"
    )
    assert content <= width, f"Content spans {content}px in a {width}px viewport"
    return width


def check_cover_clearance(page: Page, width: int):
    gaps = page.evaluate("""() => {
        const stage = document.querySelector('#stage').getBoundingClientRect();
        const cover = document.querySelector('#stage-page').getBoundingClientRect();
        return {
            left: cover.left - stage.left, top: cover.top - stage.top,
            right: stage.right - cover.right, bottom: stage.bottom - cover.bottom
        };
    }""")
    assert min(gaps.values()) >= 4, f"At {width}px the rotated cover needs 4px clearance: {gaps}"


def check_stale_draft(primary: Page, folder: Path):
    primary.locator("#strip button").first.click()
    # Both editors start at the same saved version before either changes the cover.
    stale = primary.context.new_page()
    stale.goto(primary.url)
    expect(stale.locator("#title")).to_have_value(primary.locator("#title").input_value())
    primary.locator("#title").fill("首个标签里的新封面")
    committed = download_book(primary, folder, "first-tab.json")

    stale.locator("#next").click()
    primary.reload()
    after_navigation = download_book(primary, folder, "after-stale-navigation.json")

    local_body = "保留在另一个标签里的新句子。"
    stale.locator("#body").fill(local_body)
    separate = download_book(stale, folder, "second-tab.json")
    primary.reload()
    after_edit = download_book(primary, folder, "after-stale-edit.json")
    stale.close()

    assert after_navigation == committed, "Browsing in a stale tab overwrote the first tab's saved book"
    assert after_edit == committed, "Editing in a stale tab overwrote the first tab's saved book"
    assert separate["pages"][1]["body"] == local_body, "The second tab could not back up its own edit"


def desktop(page: Page, folder: Path):
    strip = page.locator("#strip button")
    title, body = page.locator("#title"), page.locator("#body")
    motif = page.locator("#motif")
    expect(strip).to_have_count(8)
    expect(page.locator("#stage-page")).to_be_visible()
    expect(page.locator("#save-status")).to_be_attached()
    initial = download_book(page, folder, "initial.json")
    assert len(initial["pages"]) == 8
    page.locator("#next").click()
    expect(title).to_have_value(initial["pages"][1]["title"])
    page.locator("#previous").click()
    expect(title).to_have_value(initial["pages"][0]["title"])

    strip.nth(1).click()
    check_repaint(page, lambda: title.fill(EDIT_TITLE))
    check_repaint(page, lambda: body.fill(EDIT_BODY))
    other_motif = "moth" if motif.input_value() != "moth" else "window"
    check_repaint(page, lambda: motif.select_option(other_motif))
    checked = page.locator('input[name="theme"]:checked').input_value()
    other_theme = "citrus" if checked != "citrus" else "night"
    check_repaint(page, lambda: choose_theme(page, other_theme))

    saved = download_book(page, folder, "saved.json")
    assert saved["pages"][1] == {
        "title": EDIT_TITLE, "body": EDIT_BODY, "motif": other_motif, "theme": other_theme
    }
    page.reload()
    expect(title).to_have_value(EDIT_TITLE)
    expect(body).to_have_value(EDIT_BODY)
    expect(motif).to_have_value(other_motif)
    expect(page.locator(f'input[name="theme"][value="{other_theme}"]')).to_be_checked()

    page.locator("#sheet-tab").click()
    cells = page.locator("#sheet .cell")
    expect(cells).to_have_count(8)
    expect(cells.first).to_be_visible()
    cells.first.click()
    expect(title).to_have_value(saved["pages"][4]["title"])
    expect(page.locator("#stage-page")).to_be_visible()
    expect(cells.first).to_be_hidden()
    page.locator("#sheet-tab").click()
    page.locator("#read-tab").click()
    expect(page.locator("#stage-page")).to_be_visible()

    title.fill("待替换的临时文本")
    importer = page.locator("#import-file")
    with page.expect_file_chooser() as file_picker:
        page.locator("#import-open").click()
    file_picker.value.set_files(folder / "saved.json")
    strip.nth(4).click()
    expect(title).to_have_value(saved["pages"][4]["title"])
    assert download_book(page, folder, "imported.json") == saved

    for name, invalid in [("syntax", b"{"), ("shape", b'{"version":1,"pages":[]}')]:
        page.reload()
        expect(page.locator("#notice")).to_be_hidden()
        importer.set_input_files({"name": f"{name}.json", "mimeType": "application/json", "buffer": invalid})
        expect(page.locator("#notice.error")).to_be_visible()
        assert download_book(page, folder, f"after-{name}.json") == saved
    page.reload()
    strip.nth(1).click()
    expect(title).to_have_value(EDIT_TITLE)
    expect(body).to_have_value(EDIT_BODY)

    guide, guide_open = page.locator("#guide"), page.locator("#guide-open")
    guide_open.click()
    expect(guide).to_be_visible()
    page.keyboard.press("Escape")
    expect(guide).to_be_hidden()
    guide_open.click()
    guide.locator("[data-close]").first.click()
    expect(guide).to_be_hidden()
    page.evaluate("""() => {
        window.__printCalls = 0;
        window.print = () => { window.__printCalls += 1; };
    }""")
    page.locator("#print").click()
    page.wait_for_function("window.__printCalls === 1")


def run(index: Path, local_origin: bool):
    executable = os.environ.get("CHROMIUM_BIN") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not executable:
        raise RuntimeError("Set CHROMIUM_BIN to a system Chromium executable.")
    if not index.is_file():
        raise FileNotFoundError(index)
    requests, errors = [], []
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        standalone = Path(tmp) / "standalone" / "index.html"
        standalone.parent.mkdir()
        shutil.copyfile(index, standalone)
        entry = "http://localhost/foldroom/index.html" if local_origin else standalone.as_uri()

        def record_request(request):
            if request.url != entry and request.url.startswith(("file:", "http:", "https:")):
                requests.append(request.url)

        def observe_page(page):
            page.on("dialog", lambda dialog: dialog.accept())
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("websocket", lambda socket: requests.append(socket.url))

        browser = pw.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        for width, height in [(1440, 900), (390, 844)]:
            context = browser.new_context(
                viewport={"width": width, "height": height},
                is_mobile=width == 390,
                has_touch=width == 390,
                offline=True,
            )
            context.set_default_timeout(5000)
            context.on("page", observe_page)
            context.on("request", record_request)
            if local_origin:
                context.route(entry, lambda route: route.fulfill(path=standalone, content_type="text/html; charset=utf-8"))
            page = context.new_page()
            page.goto(entry, wait_until="load")
            page.evaluate("document.fonts.ready")
            check_cover_clearance(page, width)
            if width == 1440:
                desktop(page, Path(tmp))
                check_stale_draft(page, Path(tmp))
            else:
                strip = page.locator("#strip button")
                expect(strip).to_have_count(8)
                strip.last.click()
                expect(page.locator("#stage-page")).to_be_visible()
                assert no_overflow(page) == width
                page.locator("#sheet-tab").click()
                expect(page.locator("#sheet .cell").last).to_be_visible()
                assert no_overflow(page) == width
                page.locator("#guide-open").click()
                expect(page.locator("#guide")).to_be_visible()
                assert no_overflow(page) == width
            context.close()
        browser.close()
    assert not requests, f"External network requests: {requests}"
    assert not errors, f"Browser errors: {errors}"
    print("Transport:", "offline intercepted localhost document" if local_origin else "file://")
    print("PASS · offline desktop and 390px mobile · 4 visible edit types · JSON round trip")
    print("PASS · rotated cover clearance · two-tab draft protection and independent backup")
    print("PASS · reload, navigation, sheet, invalid imports, guide and print · 0 external requests or browser errors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, nargs="?", default=INDEX)
    parser.add_argument("--local-origin", action="store_true", help="Serve the HTML from memory on an offline localhost origin when the browser blocks file URLs.")
    args = parser.parse_args()
    run(args.index, args.local_origin)
