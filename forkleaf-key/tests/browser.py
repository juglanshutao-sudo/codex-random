"""Browser acceptance tests. Run with Playwright for Python and Chromium.

Use --evidence DIR to keep desktop/mobile screenshots and the downloaded key.
Set CHROMIUM_PATH to choose a specific Chromium executable.
"""
import argparse
import functools
import os
from pathlib import Path
import shutil
import tempfile
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
IDS = {"fern", "poppy", "ginkgo", "clover", "grass", "cosmos", "acorn", "sprig"}
CARDS = "#cabinet button[data-id]"
LIVE = CARDS + ":not(.eliminated)"
PROBES = "#probes button[data-trait]"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def serve(directory):
    handler = functools.partial(QuietHandler, directory=str(directory))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def open_browser_page(browser, url, width, height, errors, asset_path="/index.html"):
    context = browser.new_context(viewport={"width": width, "height": height},
                                  is_mobile=width <= 400, has_touch=width <= 400,
                                  service_workers="block", accept_downloads=True)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))

    def standalone(route):
        address = urlsplit(route.request.url)
        if address.scheme in {"http", "https"} and (
                address.netloc != urlsplit(url).netloc or address.path != asset_path):
            errors.append(f"Additional resource requested: {route.request.url}")
            route.abort()
        else:
            route.continue_()

    context.route("**/*", standalone)
    response = page.goto(url)
    assert response and response.ok, f"Page unavailable: {url}"
    page.evaluate("document.fonts.ready")
    return context, page


def screenshot(page, evidence, name):
    if evidence:
        page.screenshot(path=evidence / name, animations="disabled")


def live_ids(page):
    return set(page.locator(LIVE).evaluate_all("(cards) => cards.map(c => c.dataset.id)"))


def cabinet_order(page):
    ids = page.locator(CARDS).evaluate_all("(cards) => cards.map(c => c.dataset.id)")
    assert len(ids) == 8 and set(ids) == IDS, ids
    return ids


def read_matrix(page, ids):
    page.locator("#open-matrix").click()
    dialog = page.locator("#matrix-dialog")
    expect(dialog).to_be_visible()
    values = dialog.locator('input[type="checkbox"]').evaluate_all("""cells => cells.map(c =>
        [Number(c.dataset.row), Number(c.dataset.trait), c.checked])""")
    page.locator("#cancel-matrix").click()
    expect(dialog).to_be_hidden()
    matrix = {key: {} for key in ids}
    for row, trait, value in values:
        assert trait not in matrix[ids[row]]
        matrix[ids[row]][trait] = value
    traits = set(matrix[ids[0]])
    assert traits and all(set(row) == traits for row in matrix.values()), matrix
    return matrix


def expected_branch(matrix, ids, target, trait):
    return {key for key in ids if matrix[key][trait] == matrix[target][trait]}


def finish_round(page, matrix, target=None, recommend=False, adversary=False, opening=()):
    def branches(ids):
        result = {}
        for trait in matrix[next(iter(ids))]:
            yes = frozenset(key for key in ids if matrix[key][trait])
            if 0 < len(yes) < len(ids):
                result[trait] = (yes, ids - yes)
        return result

    @functools.cache
    def minimum_depth(ids):
        splits = branches(ids)
        return min((1 + max(map(minimum_depth, pair)) for pair in splits.values()), default=0)

    active = live_ids(page)
    opening_traits = iter(opening)
    while len(active) > 1:
        before = page.locator("#trace").inner_text()
        names = page.locator(PROBES).evaluate_all("""buttons => Object.fromEntries(
            buttons.map(b => [b.dataset.trait, b.querySelector('.probe-name').textContent]))""")
        # Predict both branches from the visible matrix, independently of app state.
        splits = branches(frozenset(active))
        assert splits, f"Unresolved default specimens: {active}"
        trait = next(opening_traits, None)
        use_recommendation = recommend and trait is None
        if use_recommendation:
            best_depth = minimum_depth(frozenset(active))
            page.locator("#recommend").click()
        else:
            if trait is None:
                trait = min(splits, key=lambda t: (max(map(len, splits[t])), t))
            probe = page.locator(f'{PROBES}[data-trait="{trait}"]')
            if not probe.is_visible():
                page.locator("#more-probes summary").click()
            probe.click()
        remaining = live_ids(page)
        entry = page.locator("#trace li").last
        question = entry.locator("strong").inner_text()
        asked, = [int(key) for key, label in names.items() if question.endswith(label)]
        assert remaining and remaining in splits[asked]
        reported = entry.locator("span").inner_text().split()[0]
        assert reported == ("有" if matrix[next(iter(remaining))][asked] else "无")
        if use_recommendation:
            assert 1 + max(map(minimum_depth, splits[asked])) == best_depth, (
                f"Suboptimal recommendation: {active} -> {remaining}")
        else:
            assert asked == trait
        if target:
            assert remaining == expected_branch(matrix, active, target, trait)
        if adversary:
            yes, no = splits[asked]
            # Starting with "no" resolves an exact depth/count tie in favour of 0.
            hardest = max((no, yes), key=lambda part: (minimum_depth(part), len(part)))
            assert remaining == hardest, f"Curator chose {remaining}; expected {hardest}"
        assert remaining < active
        if target:
            assert target in remaining
        assert page.locator("#trace").inner_text() != before, "Observation missing from history"
        active = remaining
    expect(page.locator("#result")).to_be_visible()
    only = next(iter(active))
    name = page.locator(f'{CARDS}[data-id="{only}"] .plate-label b').inner_text()
    expect(page.locator("#result")).to_contain_text(name)
    return only


def check_viewport(page, width):
    dims = page.evaluate("""() => [document.documentElement.clientWidth,
        Math.max(document.body.scrollWidth, document.documentElement.scrollWidth)]""")
    assert dims[0] == width and dims[1] <= width + 1, (width, dims)


def check_dialog(page, opener, selector, width, height):
    page.locator(opener).click()
    dialog = page.locator(selector)
    expect(dialog).to_be_visible()
    box = dialog.bounding_box()
    assert box["x"] >= -1 and box["y"] >= -1 and box["width"] <= width + 1, box
    assert box["y"] + box["height"] <= height + 1, box
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()


def check_matrix_edit(page, ids, initial):
    page.locator("#open-matrix").click()
    grid = page.locator('#matrix-dialog input[type="checkbox"]')
    cell = grid.first
    cell.set_checked(not cell.is_checked())
    page.locator("#cancel-matrix").click()
    assert read_matrix(page, ids) == initial, "Cancel applied unsaved changes"
    page.locator("#open-matrix").click()
    for checked in grid.all():
        if checked.is_checked():
            checked.uncheck()
    page.locator("#apply-matrix").click()
    expect(page.locator("#matrix-dialog")).to_be_hidden()
    expect(page.locator("#result")).to_be_visible()
    assert live_ids(page) == IDS, "Indistinguishable specimens were eliminated"
    assert not any(any(row.values()) for row in read_matrix(page, ids).values())
    page.locator("#open-tree").click()
    expect(page.locator("#tree-dialog .atlas-leaf li")).to_have_count(len(ids))
    expect(page.locator("#tree-dialog .atlas-step")).to_have_count(0)
    with page.expect_download() as event:
        page.locator("#export-key").click()
    with tempfile.TemporaryDirectory() as folder:
        exported = Path(folder) / "changed.html"
        event.value.save_as(exported)
        counts = page.evaluate("""html => {
            const doc = new DOMParser().parseFromString(html, 'text/html');
            return [doc.querySelectorAll('.atlas-step').length,
                    doc.querySelectorAll('.atlas-leaf li').length,
                    [...doc.querySelectorAll('tbody td')].map(cell => cell.textContent)];
        }""", exported.read_text(encoding="utf-8"))
    assert counts == [0, len(ids), ["0"] * sum(len(row) for row in initial.values())]
    page.keyboard.press("Escape")
    page.locator("#open-matrix").click()
    page.locator("#restore-matrix").click()
    page.locator("#apply-matrix").click()
    assert read_matrix(page, ids) == initial, "Restore failed to recover the default matrix"
    finish_round(page, initial, recommend=True)


def check_tree(page, browser, evidence, work, errors, matrix):
    page.locator("#open-tree").click()
    tree = page.locator("#tree-dialog")
    expect(tree).to_be_visible()
    screenshot(page, evidence, "tree.png")
    with page.expect_download() as download:
        page.locator("#export-key").click()
    assert download.value.suggested_filename.lower().endswith((".htm", ".html"))
    path = work / "sample-key.html"
    download.value.save_as(path)
    if evidence:
        shutil.copyfile(path, evidence / path.name)
    with serve(work) as origin:
        ctx, exported = open_browser_page(browser, origin + "/sample-key.html", 1024, 768,
                                          errors, asset_path="/sample-key.html")
        ctx.set_offline(True)
        content = exported.locator("body").inner_text()
        assert content.strip(), "Downloaded key is empty"
        assert exported.locator("script").count() == 0, "The standalone key should be static"
        verify_export(tree, exported, matrix)
        if evidence:
            exported.pdf(path=evidence / "sample-key.pdf", format="A4", print_background=False,
                         display_header_footer=False)
        ctx.close()
    page.keyboard.press("Escape")
    expect(tree).to_be_hidden()


def verify_export(tree, exported, matrix):
    # Identical branch text confirms the reader sees the same questions and answers.
    live_steps = tree.locator(".atlas-step")
    steps = exported.locator(".atlas-step")
    assert steps.count() == live_steps.count() == 7
    assert steps.all_text_contents() == live_steps.all_text_contents()
    table = exported.locator("table")
    traits = table.locator("thead th").all_text_contents()[1:]
    rows = table.locator("tbody tr").all()
    assert len(rows) == len(matrix)
    for row, original in zip(rows, matrix.values()):
        name = row.locator("th").inner_text()
        values = [int(value) for value in row.locator("td").all_text_contents()]
        assert values == [int(original[i]) for i in range(len(traits))]
        answers = dict(zip(traits, values))
        step = steps.first
        visited = set()
        while True:
            question = step.locator("h3").evaluate(
                "heading => Array.from(heading.childNodes).filter(n => n.nodeType === 3)"
                ".map(n => n.textContent).join('').trim()")
            assert question not in visited, f"Cycle in the exported key at {question}"
            visited.add(question)
            answer = "有" if answers[question] else "无"
            option = step.locator(".atlas-option").filter(
                has=exported.get_by_text(answer, exact=True))
            jump = option.locator("a")
            if not jump.count():
                assert option.locator("li").all_text_contents() == [name]
                break
            fragment = jump.get_attribute("href")
            assert fragment.startswith("#")
            jump.click()
            step = exported.locator(fragment)
            expect(step).to_be_visible()


def check_adversary(page, matrix):
    recommend = {"recommend": True, "adversary": True}
    finish_round(page, matrix, **recommend)
    expect(page.locator("#trace li")).to_have_count(3)
    expect(page.locator("#result")).to_contain_text("基准")
    page.locator("#new-round").click()
    assert live_ids(page) == IDS
    expect(page.locator("#adversary-mode")).to_have_attribute("aria-pressed", "true")
    finish_round(page, matrix, opening=(7,), **recommend)
    entries = page.locator("#trace li")
    expect(entries).to_have_count(4)
    expect(entries.first).to_contain_text("果实有壳斗")
    assert entries.first.locator("span").inner_text().split()[0] == "无"
    expect(page.locator("#result")).to_contain_text("基准")

    # For these two opening questions, equal depths lead to different branch sizes.
    page.locator("#new-round").click()
    finish_round(page, matrix, opening=(3, 0), **recommend)
    assert page.locator("#trace li").nth(1).locator("span").inner_text().split()[0] == "有"
    page.locator("#fixed-mode").click()
    expect(page.locator("#fixed-mode")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#adversary-mode")).to_have_attribute("aria-pressed", "false")
    assert live_ids(page) == IDS
    finish_round(page, matrix, recommend=True)


def desktop(browser, url, evidence, work, errors):
    ctx, page = open_browser_page(browser, url, 1440, 960, errors)
    ids = cabinet_order(page)
    matrix = read_matrix(page, ids)
    check_viewport(page, 1440)
    expect(page.locator("#adversary-mode")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#fixed-mode")).to_have_attribute("aria-pressed", "false")
    screenshot(page, evidence, "desktop.png")
    check_dialog(page, f'{CARDS}[data-id="fern"]', "#specimen-dialog", 1440, 960)
    before = page.locator("#trace").inner_text()
    page.locator("#recommend").click()
    assert 0 < len(live_ids(page)) < 8
    screenshot(page, evidence, "in-progress.png")
    page.locator("#undo").click()
    assert live_ids(page) == IDS
    assert page.locator("#trace").inner_text() == before
    check_tree(page, browser, evidence, work, errors, matrix)
    check_adversary(page, matrix)
    for specimen in ids:
        page.goto(url + "?specimen=" + specimen)
        expect(page.locator("#fixed-mode")).to_have_attribute("aria-pressed", "true")
        assert live_ids(page) == IDS
        assert finish_round(page, matrix, target=specimen) == specimen
    page.locator("#new-round").click()
    assert live_ids(page) == IDS
    assert finish_round(page, matrix, recommend=True) != ids[-1], "New round repeated its specimen"
    check_matrix_edit(page, ids, matrix)
    ctx.close()


def responsive(browser, url, width, height, evidence, errors):
    ctx, page = open_browser_page(browser, url, width, height, errors)
    ctx.set_offline(True)
    cabinet_order(page)
    check_viewport(page, width)
    if width == 390:
        screenshot(page, evidence, "mobile.png")
    check_dialog(page, "#open-tree", "#tree-dialog", width, height)
    check_dialog(page, "#open-matrix", "#matrix-dialog", width, height)
    check_dialog(page, f'{CARDS}[data-id="fern"]', "#specimen-dialog", width, height)
    page.locator("#recommend").click()
    assert 0 < len(live_ids(page)) < 8
    check_viewport(page, width)
    if width == 390:
        while page.locator("#recommend").is_visible():
            page.locator("#recommend").click()
        page.evaluate("scrollTo(0,0)")
        page.locator("#jump-probes").click()
        expect(page.locator("#result")).to_be_in_viewport()
    ctx.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    errors = []
    with serve(ROOT) as root, tempfile.TemporaryDirectory(prefix="forkleaf-browser-") as tmp:
        url = root + "/index.html"
        with sync_playwright() as playwright:
            chromium = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
            with playwright.chromium.launch(executable_path=chromium) as browser:
                desktop(browser, url, args.evidence, Path(tmp), errors)
                responsive(browser, url, 735, 900, args.evidence, errors)
                responsive(browser, url, 390, 844, args.evidence, errors)
    assert not errors, "\n".join(errors)
    print("PASS: adversarial three/four-question paths, eight fixed specimens, undo, new round, "
          "matrix edits, exported key and desktop/tablet/mobile dialogs.")


if __name__ == "__main__":
    main()
