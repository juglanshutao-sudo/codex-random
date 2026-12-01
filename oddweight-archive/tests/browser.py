"""Test the standalone weighing-protocol editor in Chromium. Use --evidence DIR for screenshots."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil

from playwright.sync_api import Error, expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PLANS = ("primer", "folio", "archive")
CELLS = "#grid button[data-row][data-col][data-value]"


def number(page, selector):
    raw = page.locator(selector).inner_text()
    match = re.search(r"\d+", raw)
    assert match, f"No number in {selector}: {raw!r}"
    return int(match.group())


def screenshot(page, evidence, filename, full_page=False):
    if evidence:
        page.evaluate("document.fonts.ready")
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=evidence / filename, full_page=full_page, animations="disabled")


def choose(page, plan):
    page.locator(f"[data-plan='{plan}']").click()


def visible_grid(page):
    cells = page.locator(CELLS).evaluate_all(
        "cells => cells.map(cell => [cell.dataset.row, cell.dataset.col, cell.dataset.value])"
    )
    positions = {(int(row), int(col)): int(value) for row, col, value in cells}
    assert positions and len(cells) == len(positions)
    height = max(row for row, col in positions) + 1
    width = max(col for row, col in positions) + 1
    assert len(positions) == height * width
    grid = [[positions[row, col] for col in range(width)] for row in range(height)]
    for row in grid:
        assert set(row) <= {-1, 0, 1} and row.count(1) == row.count(-1) > 0
    return grid


def check_pans(page, grid):
    row = grid[int(page.locator("#rowSelect").input_value())]
    for pan, value in (("left", 1), ("right", -1)):
        pieces = page.locator(f"#scaleSvg [data-pan='{pan}'] [data-coin]")
        actual = sorted(pieces.evaluate_all("coins => coins.map(coin => Number(coin.dataset.coin))"))
        assert actual == [i for i, assignment in enumerate(row) if assignment == value]


def swap(page, original, touch=False):
    row = 0
    first = 0
    # Use the most distant distinct assignment to exercise touch scrolling.
    second = max(i for i, value in enumerate(original[row]) if value != original[row][first])
    for col in (first, second):
        cell = page.locator(f"{CELLS}[data-row='{row}'][data-col='{col}']")
        if touch:
            cell.tap()
        elif col == first:
            cell.click()
        else:
            cell.press("Enter")
    expected = [line[:] for line in original]
    expected[row][first], expected[row][second] = original[row][second], original[row][first]
    assert visible_grid(page) == expected, "Two distinct cells must swap in their own row"
    check_pans(page, expected)
    return expected


def dictionary(grid):
    # Reconstruct the decoder solely from the public placements.
    expected = {}
    symbols = {-1: "-", 0: "=", 1: "+"}
    for missing in [None, *range(1, len(grid) + 1)]:
        rows = tuple(i for i in range(1, len(grid) + 1) if i != missing)
        for col in range(len(grid[0])):
            for sign, direction in ((1, "heavy"), (-1, "light")):
                key = "".join(symbols[sign * grid[i - 1][col]] for i in rows)
                expected.setdefault((missing, rows, key), []).append((col + 1, direction))
    return expected


def check_unique_counts(page, grid, decoder):
    for index in range(-1, len(grid)):
        missing = None if index == -1 else index + 1
        unique = sum(len(group) == 1 for key, group in decoder.items() if key[0] == missing)
        page.locator("#missing").select_option(str(index))
        assert number(page, "#uniqueCount") == unique, f"Incorrect unique count with row {missing} missing"
    page.locator("#missing").select_option("-1")


def download(page, grid, expected):
    with page.expect_download() as pending:
        page.locator("#downloadBtn").click()
    artifact = pending.value
    assert artifact.failure() is None
    assert artifact.suggested_filename.lower().endswith(".json")
    data = json.loads(artifact.path().read_text(encoding="utf-8"))
    assert data["format"] == "oddweight-protocol-v1" and data["title"].strip()
    assert data["placements"] == grid
    actual = {}
    for entry in data["dictionary"]:
        key = entry["missing"], tuple(entry["rows"]), entry["key"]
        assert key not in actual, f"Duplicate exported dictionary entry: {key}"
        actual[key] = [(item["piece"], item["direction"]) for item in entry["candidates"]]
    assert actual == expected, "The downloaded decoder disagrees with the public placements"


def check_editing(page):
    choose(page, "primer")
    original = visible_grid(page)
    page.locator("#rowSelect").select_option("1")
    expect(page.locator("#rowSelect")).to_have_value("1")
    expect(page.locator("#scaleSvg")).to_be_visible()
    check_pans(page, original)
    swap(page, original)
    page.locator("#undoBtn").click()
    assert visible_grid(page) == original
    changed = swap(page, original)
    choose(page, "folio")
    choose(page, "primer")
    assert visible_grid(page) == changed
    page.reload()
    assert visible_grid(page) == changed, "Reload must retain the selected plan and its grid"
    page.locator("#resetBtn").click()
    expect(page.locator("#resetConfirm")).to_be_visible()
    page.keyboard.press("Escape")
    assert visible_grid(page) == changed
    page.locator("#resetBtn").click()
    page.locator("#resetConfirm").click()
    assert visible_grid(page) == original


def desktop(page, evidence):
    screenshot(page, evidence, "desktop.png")
    page.locator("#helpBtn").click()
    expect(page.locator("#helpDialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#helpDialog")).to_be_hidden()
    check_editing(page)
    for key in PLANS:
        choose(page, key)
        original = visible_grid(page)
        expect(page.locator("#statusText")).to_contain_text("待校订")
        assert number(page, "#minDistance") < 2
        check_unique_counts(page, original, dictionary(original))
        page.locator("#verifiedBtn").click()
        expect(page.locator("#loadConfirm")).to_be_visible()
        assert visible_grid(page) == original
        page.locator("#loadConfirm").click()
        expect(page.locator("#statusText")).to_contain_text("可容错")
        grid = visible_grid(page)
        assert len(grid) == len(original) and len(grid[0]) == len(original[0])
        assert all(sorted(row) == sorted(before) for row, before in zip(grid, original))
        assert number(page, "#minDistance") >= 2
        decoder = dictionary(grid)
        assert all(len(group) == 1 for group in decoder.values())
        check_unique_counts(page, grid, decoder)
        download(page, grid, decoder)
        print(f"  {key}: decoded all {2 * len(grid[0])} identities under each of {len(grid)} row losses")
        if key == "archive":
            screenshot(page, evidence, "verified.png", full_page=True)


def mobile(page, evidence):
    def verify_width():
        width, viewport = page.evaluate(
            "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
        )
        assert width <= viewport == 390, f"390px viewport, document width {width}, client width {viewport}"

    verify_width()
    screenshot(page, evidence, "mobile.png", full_page=True)
    choose(page, "archive")
    verify_width()
    scrollable = page.locator(CELLS).first.evaluate("""
        cell => {
            for (let parent = cell.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
                const overflow = getComputedStyle(parent).overflowX;
                if (['auto', 'scroll'].includes(overflow) && parent.scrollWidth > parent.clientWidth) return true;
            }
            return false;
        }
    """)
    assert scrollable, "The archive grid must scroll within its own small-screen container"
    original = visible_grid(page)
    swap(page, original, touch=True)
    verify_width()
    page.locator("#undoBtn").tap()
    assert visible_grid(page) == original


def run(browser, html, evidence, touch):
    context = browser.new_context(
        viewport={"width": 390, "height": 844} if touch else {"width": 1440, "height": 900},
        is_mobile=touch, has_touch=touch, device_scale_factor=1,
        reduced_motion="reduce", offline=True,
    )
    errors, requests = [], []
    context.on("request", lambda request: requests.append(request.url))
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("websocket", lambda socket: requests.append(socket.url))
    try:
        url = html.as_uri()
        allowed = {url}
        try:
            page.goto(url)
            print("  testing direct file:// navigation offline", flush=True)
        except Error as error:
            if "net::ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
                raise
            # Managed Chromium restricts file URLs. Supply the exact HTML bytes
            # on a local web origin without starting a server or enabling network.
            url = "http://localhost/oddweight/index.html"
            allowed.add(url)
            context.route(url, lambda route: route.fulfill(path=html, content_type="text/html; charset=utf-8"))
            page.goto(url)
            print("  file:// restricted; testing the same HTML bytes on an offline local origin", flush=True)
        expect(page.locator("#scaleSvg")).to_be_visible()
        (mobile if touch else desktop)(page, evidence)
        external = [url for url in requests if url not in allowed and not url.startswith(("data:", "blob:"))]
        assert not external, f"Standalone document requested additional resources: {external}"
        assert not errors, f"Uncaught browser errors: {errors}"
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=ROOT / "index.html")
    parser.add_argument("--evidence", type=Path, metavar="DIR")
    args = parser.parse_args()
    if not args.html.is_file():
        parser.error(f"standalone page does not exist: {args.html}")
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or shutil.which("chromium")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=executable, args=["--disable-dev-shm-usage", "--disable-background-networking"]
        )
        try:
            for touch in (False, True):
                run(browser, args.html.resolve(), args.evidence, touch)
        finally:
            browser.close()
    print("Offline desktop and touch browser checks passed.")


if __name__ == "__main__":
    main()
