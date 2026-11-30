"""Play and edit an offline Forkbook edition in an isolated Chromium session."""

import argparse
import json
import os
from pathlib import Path
import re
from shutil import which
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"
ORDER = [5, 4, 3, 2, 6, 7, 8, 1]
COVER = "湖边的清晨"
BODY = "第一行\n第二行\n第三行\n第四行 第五行"
SELF_LABEL = "重看这一页"


def check_mobile_opening(page):
    desktop = page.viewport_size
    results = []
    for width, height in ((375, 667), (320, 667), (320, 568)):
        page.set_viewport_size({"width": width, "height": height})
        page.reload()
        page.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
        expect(page.locator("[data-reader-path]")).to_have_text("01")
        first = page.locator("#reader [data-reader-choice]").first
        expect(first).to_be_visible()
        bounds = first.bounding_box()
        assert bounds is not None
        assert 0 <= bounds["x"] and bounds["x"] + bounds["width"] <= width, (width, bounds)
        bottom = bounds["y"] + bounds["height"]
        assert 0 <= bounds["y"] and bottom <= height, (height, bounds)
        results.append(f"{width}×{height} at y={bottom:.0f}")
    page.set_viewport_size(desktop)
    page.reload()
    return ", ".join(results)


def check_story(page):
    reader = page.locator("#reader")
    back = reader.locator("[data-reader-back]")
    restart = reader.locator("[data-reader-restart]")
    trail = reader.locator("[data-reader-path]")
    expect(reader).to_be_visible()
    expect(page.locator("#singleBtn")).to_have_attribute("aria-pressed", "false")
    expect(page.locator("#inspector")).to_be_hidden()
    expect(back).to_be_disabled()
    expect(trail).to_have_text("01")
    for discovered, route in enumerate(((1, 2, 4, 6), (1, 2, 5, 7), (1, 3, 5, 8)), start=1):
        for target in route[1:]:
            reader.locator(f'[data-reader-choice][data-to="{target}"]').click()
            expect(reader.locator(".reader-folio")).to_have_text(f"P. {target:02}")
            expect(page.locator("#pageFace .folio__title")).to_have_text(reader.locator("h2").inner_text())
        expect(trail).to_have_text(" › ".join(f"{n:02}" for n in route))
        expect(reader.locator("[data-reader-ending]")).to_have_attribute("data-reader-ending", str(route[-1]))
        expect(reader.locator("[data-reader-choice]")).to_have_count(0)
        expect(reader.locator(".reader-progress")).to_contain_text(f"{discovered} / 3")
        back.click()
        expect(trail).to_have_text(" › ".join(f"{n:02}" for n in route[:-1]))
        expect(reader.locator("[data-reader-ending]")).to_have_count(0)
        restart.click()
        expect(trail).to_have_text("01")
        expect(back).to_be_disabled()


def check_editor(page):
    page.locator("#singleBtn").click()
    thumbs = page.locator("#thumbs button")
    expect(thumbs).to_have_count(8)
    expect(page.locator("#prev")).to_be_disabled()
    expect(page.locator("#next")).to_be_enabled()
    page.locator("#titleInput").fill(COVER)
    page.locator("#bodyInput").fill(BODY.replace(" ", "\n"))
    expect(page.locator("#bodyInput")).to_have_value(BODY)
    assert page.locator("#pageFace .folio__body").text_content() == BODY
    expect(page.locator("#pageFace .folio__title")).to_have_text(COVER)
    expect(thumbs.first.locator(".thumb-title")).to_have_text(COVER)
    expect(page.locator("#message")).to_contain_text("四行")

    art = page.locator("#pageFace .folio__art svg")
    previous_art = art.inner_html()
    page.locator('#artChoices [data-value="swallow"]').click()
    assert art.inner_html() != previous_art
    assert art.inner_html() == page.locator('#artChoices [aria-pressed="true"] svg').inner_html()
    color = page.locator("#pageFace .folio").evaluate("node => getComputedStyle(node).backgroundColor")
    page.locator('#toneChoices [data-value="rose"]').click()
    assert page.locator("#pageFace .folio").evaluate("node => getComputedStyle(node).backgroundColor") != color

    page.locator("#next").click()
    expect(thumbs.nth(1)).to_have_attribute("aria-current", "page")
    page.locator("#prev").click()
    expect(thumbs.first).to_have_attribute("aria-current", "page")
    thumbs.last.click()
    expect(page.locator("#next")).to_be_disabled()
    expect(page.locator("#prev")).to_be_enabled()
    thumbs.last.press("Home")
    expect(thumbs.first).to_be_focused()
    expect(page.locator("#prev")).to_be_disabled()

    page.locator("#sheetBtn").click()
    cells = page.locator("#sheetHolder button")
    expect(cells).to_have_count(8)
    assert cells.locator(".folio__number").all_text_contents() == [f"{n:02} / 08" for n in ORDER]
    for i, cell in enumerate(cells.all()):
        expected = "matrix(-1, 0, 0, -1, 0, 0)" if i < 4 else "none"
        assert cell.locator(".folio").evaluate("node => getComputedStyle(node).transform") == expected
    cells.first.click()
    expect(page.locator("#pageView")).to_be_visible()
    expect(page.locator("#titleInput")).to_be_focused()
    expect(thumbs.nth(4)).to_have_attribute("aria-current", "page")
    page.locator("#titleInput").fill("湖边的芦苇")
    page.reload()
    expect(page.locator("#reader")).to_be_visible()
    page.locator("#singleBtn").click()
    expect(page.locator("#titleInput")).to_have_value(COVER)
    expect(page.locator("#bodyInput")).to_have_value(BODY)
    expect(page.locator('#artChoices [aria-pressed="true"]')).to_have_attribute("data-value", "swallow")
    expect(page.locator('#toneChoices [aria-pressed="true"]')).to_have_attribute("data-value", "rose")
    expect(thumbs.nth(4).locator(".thumb-title")).to_have_text("湖边的芦苇")


def check_branch_editor(page):
    thumbs = page.locator("#thumbs button")
    branch = page.locator("#branchBox")
    route_map = page.locator("#routeMap")
    expect(route_map.get_by_role("button")).to_have_count(8)
    expect(route_map.locator(".fork-map-edge")).to_have_count(10)
    ending = branch.locator('[data-branch-state="endings"]')
    trapped = branch.locator('[data-branch-state="trapped"]')
    unreachable = branch.locator('[data-branch-state="unreachable"]')
    expect(ending).to_contain_text("第 6、7、8 页")
    expect(trapped).to_have_count(0)
    expect(unreachable).to_have_count(0)

    # Turn one ending into a reachable closed loop.
    thumbs.nth(5).click()
    branch.locator("[data-branch-add]").click()
    branch.locator('[data-branch-target="0"]').select_option("6")
    expect(trapped).to_contain_text("第 6 页")
    expect(ending).to_contain_text("第 7、8 页")
    loop_name = branch.locator('[data-branch-label="0"]')
    loop_name.fill("原地等等")
    loop_name.press("Enter")

    # Disconnect page 3 by routing the second cover choice back to the cover.
    thumbs.first.click()
    branch.locator('[data-branch-target="1"]').select_option("1")
    label = branch.locator('[data-branch-label="1"]')
    label.fill(SELF_LABEL)
    label.press("Tab")
    expect(unreachable).to_contain_text("第 3 页")
    page.locator("#readBtn").click()
    page.locator("#reader").get_by_role("button", name=re.compile(SELF_LABEL)).click()
    expect(page.locator("[data-reader-path]")).to_have_text("01 › 01")
    page.locator("[data-reader-back]").click()
    page.locator("#singleBtn").click()

    # Remove both exits on page 5. Its former ending on page 8 is now isolated.
    thumbs.nth(4).click()
    branch.locator('[data-branch-remove="0"]').click()
    branch.locator('[data-branch-remove="0"]').click()
    expect(branch.locator("[data-branch-label]")).to_have_count(0)
    expect(branch.locator(".branch-ending")).to_be_visible()
    expect(unreachable).to_contain_text("第 3、8 页")
    expect(trapped).to_contain_text("第 6 页")
    expect(ending).to_contain_text("第 5、7 页")
    expect(branch.locator("[data-branch-summary]")).to_contain_text("6/8")
    expect(route_map.locator(".fork-map-edge")).to_have_count(9)
    expect(route_map.get_by_role("button", name=re.compile(r"^第 6 页.*无法到达结局"))).to_have_count(1)
    expect(route_map.get_by_role("button", name=re.compile(r"^第 8 页.*从封面无法到达"))).to_have_count(1)
    route_map.get_by_role("button", name=re.compile(r"^第 1 页")).click()
    expect(page.locator("#titleInput")).to_have_value(COVER)
    expect(branch.locator('[data-branch-label="0"]')).to_be_focused()
    expect(route_map.locator(".fork-map-detail")).to_contain_text(SELF_LABEL)


def export_book(page, dest):
    with page.expect_download() as download:
        page.locator("#exportBtn").click()
    assert download.value.suggested_filename.endswith(".json")
    download.value.save_as(dest)
    return json.loads(dest.read_text(encoding="utf-8"))


def open_book(page, file):
    with page.expect_file_chooser() as chooser:
        page.locator("#loadBtn").click()
    chooser.value.set_files(file)


def check_backup(page, temp):
    backup = temp / "backup.json"
    book = export_book(page, backup)
    assert len(book["pages"]) == 8
    assert book["pages"][0] == {
        "title": COVER, "body": BODY, "art": "swallow", "tone": "rose",
        "choices": [{"label": "我去问面包师", "to": 2}, {"label": SELF_LABEL, "to": 1}]
    }
    assert book["pages"][4]["title"] == "湖边的芦苇"
    assert book["pages"][4]["choices"] == []
    assert book["pages"][5]["choices"] == [{"label": "原地等等", "to": 6}]
    different = "未导入的手稿"
    page.locator("#titleInput").fill(different)
    invalid = temp / "broken.json"
    invalid.write_text("{", encoding="utf-8")
    open_book(page, invalid)
    expect(page.locator("#message")).to_contain_text("导入失败")
    dialog = page.locator("#importDialog")
    expect(dialog).to_be_hidden()
    expect(page.locator("#titleInput")).to_have_value(different)
    open_book(page, backup)
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text(COVER)
    page.locator("#cancelLoad").click()
    expect(dialog).to_be_hidden()
    expect(page.locator("#titleInput")).to_have_value(different)
    open_book(page, backup)
    page.locator("#confirmLoad").click()
    expect(dialog).to_be_hidden()
    expect(page.locator("#titleInput")).to_have_value(COVER)
    page.reload()
    expect(page.locator("#reader")).to_be_visible()
    page.locator("#singleBtn").click()
    assert export_book(page, temp / "restored.json") == book


def check_print_guide(page):
    page.evaluate("() => { window.printCalls = 0; window.print = () => window.printCalls++ }")
    page.locator("#printBtn").click()
    assert page.evaluate("window.printCalls") == 1
    expect(page.locator("#printSheet .folio")).to_have_count(8)
    page.locator("#guideBtn").click()
    guide = page.locator("#guideDialog")
    expect(guide).to_be_visible()
    assert guide.evaluate("node => node.matches(':modal')")
    assert guide.locator("li svg").count() >= 4
    page.keyboard.press("Escape")
    expect(guide).to_be_hidden()
    expect(page.locator("#guideBtn")).to_be_focused()


def check_small_screen(page):
    for width in (375, 320):
        page.set_viewport_size({"width": width, "height": 667})
        page.reload()
        expect(page.locator("#reader")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.locator('#reader [data-to="2"]').click()
        expect(page.locator("[data-reader-path]")).to_have_text("01 › 02")
        page.locator("#singleBtn").click()
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.locator("#sheetBtn").click()
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.locator("#sheetHolder button").last.click()
        page.locator("#bodyInput").fill("手机编辑")
        expect(page.locator("#pageFace .folio__body")).to_have_text("手机编辑")
        page.locator("#thumbs button").last.click()
        expect(page.locator("#next")).to_be_disabled()
        page.locator("#guideBtn").click()
        guide = page.locator("#guideDialog")
        assert guide.evaluate("node => node.scrollWidth <= node.clientWidth")
        guide.locator(".close").click()
        expect(guide).to_be_hidden()


def check_stale_tab(page, temp):
    page.reload()
    page.locator("#singleBtn").click()
    with page.context.new_page() as stale:
        stale.goto(page.url)
        stale.locator("#singleBtn").click()
        page.locator("#titleInput").fill("第一窗口的手稿")
        stale.locator("#titleInput").fill("第二窗口的手稿")
        expect(stale.locator("#saveText")).to_contain_text("另一窗口")
        assert export_book(stale, temp / "second-tab.json")["pages"][0]["title"] == "第二窗口的手稿"
        stale.reload()
        stale.locator("#singleBtn").click()
        expect(stale.locator("#titleInput")).to_have_value("第一窗口的手稿")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=INDEX)
    parser.add_argument("--localhost", action="store_true", help="Fulfill a localhost URL from disk")
    args = parser.parse_args()
    source = args.html.resolve(strict=True)
    url = "http://127.0.0.1/index.html" if args.localhost else source.as_uri()
    executable = os.getenv("CHROMIUM_PATH") or which("chromium") or which("google-chrome")
    blocked, errors = [], []

    def offline_only(route):
        if args.localhost and route.request.url == url and route.request.resource_type == "document":
            route.fulfill(path=source, content_type="text/html; charset=utf-8")
        else:
            blocked.append(route.request.url)
            route.abort()

    with sync_playwright() as driver, TemporaryDirectory() as temp:
        with driver.chromium.launch(executable_path=executable) as browser:
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            context.route(re.compile(r"^https?://"), offline_only)
            context.on("weberror", lambda error: errors.append(str(error.error)))
            context.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page = context.new_page()
            page.goto(url)
            mobile_choices = check_mobile_opening(page)
            check_story(page)
            check_editor(page)
            check_branch_editor(page)
            check_backup(page, Path(temp))
            check_print_guide(page)
            check_small_screen(page)
            check_stale_tab(page, Path(temp))
            assert not errors, errors
            assert not blocked, blocked
            print(f"Chromium {browser.version}: read all three endings, rewound and restarted, "
                  "changed route labels and targets, and verified unreachable and trapped pages. "
                  "Editing, imposition, JSON backup/restore, multi-tab conflict, print dispatch, guide and "
                  "375px/320px viewports passed without console errors or remote requests. "
                  f"First reader choice bottom: {mobile_choices}.")


if __name__ == "__main__":
    main()
