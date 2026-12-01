"""Play Oddmark in Chromium. Read only the scale, bank and public case record."""

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import Error, expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
OUTCOMES = {"left": -1, "level": 0, "right": 1}
READINGS = {-1: "左盘下沉", 0: "两盘等重", 1: "右盘下沉"}
PLACES = {"left": -1, "shelf": 0, "right": 1}


class SinglePageHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/index.html":
            self.send_error(404)
            return
        html = (PROJECT / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def log_message(self, format, *args):
        pass


@contextmanager
def serve_page():
    with ThreadingHTTPServer(("127.0.0.1", 0), SinglePageHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


def numeric(locator):
    match = re.search(r"\d+", locator.inner_text())
    assert match, f"Missing number in {locator.inner_text()!r}"
    return int(match.group())


def read_layout(page):
    buttons = page.locator("#bank button[data-seal]")
    # Read the same placement state exposed by the bank buttons.
    places = buttons.evaluate_all("""buttons => buttons.map(b =>
        [Number(b.dataset.seal), b.dataset.place, b.querySelector('.seal-place').textContent]
    )""")
    assert sorted(p[0] for p in places) == list(range(1, 13))
    layout = [0] * 12
    for seal, place, label in places:
        layout[seal - 1] = PLACES[place]
        assert {"left": "左盘", "right": "右盘", "shelf": "在架"}[place] in label
    assert numeric(page.locator("#pan-left")) == layout.count(-1)
    assert numeric(page.locator("#pan-right")) == layout.count(1)
    return tuple(layout)


def candidates(history):
    """Try both possible masses for each die against every recorded observation."""
    possible = []
    for seal in range(1, 13):
        for sign in (-1, 1):
            masses = [100] * 12
            masses[seal - 1] += sign
            for layout, outcome in history:
                left = sum(m for m, place in zip(masses, layout) if place == -1)
                right = sum(m for m, place in zip(masses, layout) if place == 1)
                if (right > left) - (right < left) != outcome:
                    break
            else:
                possible.append((seal, sign))
    return possible


def check_candidates(page, history):
    possible = candidates(history)
    assert numeric(page.locator("#remaining-count")) == len(possible)
    hypotheses = set()
    for line in page.locator("#hyp-list > *").all_text_contents():
        assert "重" in line or "轻" in line, f"Missing candidate sign in {line}"
        sign = 1 if "重" in line else -1
        hypotheses.update((int(seal), sign) for seal in re.findall(r"\d+", line))
    assert hypotheses == set(possible), "Visible signed candidates differ from the physical predictions"
    return possible


def pan_ids(layout, side):
    return [i for i, place in enumerate(layout, 1) if place == side]


def weigh(page, history):
    layout = read_layout(page)
    assert layout.count(-1) == layout.count(1) > 0, "Unequal or empty layout"
    expect(page.locator("#weigh")).to_be_enabled()
    page.locator("#weigh").click()
    observation = page.locator("#scale-status").get_attribute("data-outcome")
    assert observation in OUTCOMES
    history.append((layout, OUTCOMES[observation]))
    entries = page.locator("#history li")
    expect(entries).to_have_count(len(history))
    assert numeric(page.locator("#attempts")) == len(history)
    for turn, (recorded, outcome) in enumerate(history, 1):
        entry = entries.nth(turn - 1)
        assert READINGS[outcome] in entry.locator(".history-head").inner_text()
        left, right = entry.locator(".history-detail").inner_text().split("/")
        assert list(map(int, re.findall(r"\d+", left))) == pan_ids(recorded, -1)
        assert list(map(int, re.findall(r"\d+", right))) == pan_ids(recorded, 1)
    possible = check_candidates(page, history)
    assert possible, "Scale observations contradict each other"
    return possible


def check_fresh(page, case):
    expect(page.locator("#case-label")).to_contain_text(f"{case:02d}")
    expect(page.locator("#case-result")).to_have_attribute("data-result", "open")
    expect(page.locator("#scale-status")).to_have_attribute("data-outcome", "ready")
    expect(page.locator("#bank button[data-seal]")).to_have_count(12)
    assert read_layout(page) == (0,) * 12
    assert len(check_candidates(page, [])) == 24 and numeric(page.locator("#attempts")) == 0
    expect(page.locator("#weigh")).to_be_disabled()
    expect(page.locator("#download-log")).to_be_disabled()


def guide_and_manual(page, temporary):
    page.locator("#guide-open").click()
    dialog = page.locator("#guide-dialog")
    expect(dialog).to_be_visible()
    assert dialog.inner_text().strip()
    page.locator("#guide-close").click()
    expect(dialog).to_be_hidden()
    page.locator("#guide-open").click()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    details = page.locator("details:has(#hyp-list)")
    if details.get_attribute("open") is None:
        details.locator("summary").click()
    expect(page.locator("#hyp-list")).to_be_visible()
    check_candidates(page, [])
    details.locator("summary").click()
    expect(page.locator("#hyp-list")).to_be_hidden()

    first = page.locator('#bank button[data-seal="1"]')
    second = page.locator('#bank button[data-seal="2"]')
    first.press("Enter")
    second.click()
    assert read_layout(page) == (-1, -1) + (0,) * 10
    expect(page.locator("#weigh")).to_be_disabled()
    assert page.locator("#layout-note").inner_text().strip()

    page.locator('#tool-list [data-tool="1"]').press("Space")
    third = page.locator('#bank button[data-seal="3"]')
    third.click()
    assert read_layout(page)[:3] == (-1, -1, 1)
    expect(page.locator("#weigh")).to_be_disabled()
    page.locator('#tool-list [data-tool="0"]').click()
    third.click()
    page.locator('#tool-list [data-tool="1"]').press("Space")
    second.press("Enter")
    expect(page.locator("#weigh")).to_be_enabled()
    page.locator('#tool-list [data-tool="0"]').click()
    second.click()
    assert read_layout(page) == (-1, 0) + (0,) * 10
    expect(page.locator("#weigh")).to_be_disabled()
    page.locator('#tool-list [data-tool="1"]').click()
    second.click()
    history = []
    possible = weigh(page, history)
    assert len(possible) == 20 and history[0][1] == 0, "Seals 1 and 2 should match in case 01"
    partial_record = download_record(page, temporary, 1)
    public_options = {
        (int(seal), 1 if sign == "重" else -1)
        for seal, sign in re.findall(r"^(\d+) 偏([轻重])$", partial_record, re.MULTILINE)
    }
    assert public_options == set(possible)
    assert "异重印为" not in partial_record, "Unfinished record revealed the answer"
    expect(page.locator("#weigh")).to_be_disabled()
    page.locator("#clear-layout").click()
    assert read_layout(page) == (0,) * 12
    expect(page.locator("#scale-status")).to_have_attribute("data-outcome", "ready")
    expect(page.locator("#history li")).to_have_count(1)
    check_candidates(page, history)
    first.click()
    page.locator('#tool-list [data-tool="-1"]').click()
    second.click()
    assert read_layout(page) == (1, -1) + (0,) * 10
    expect(page.locator("#weigh")).to_be_disabled()
    verdict(page, (1, 1), False)
    print("PASS guide, keyboard placement, validation, mirrored comparison, clear and early verdict")


def solve(page, evidence=None):
    history = []
    for turn in range(3):
        page.locator("#suggest").click()
        expect(page.locator("#scale-status")).to_have_attribute("data-outcome", "ready")
        possible = weigh(page, history)
        if turn == 0 and evidence:
            page.evaluate("window.scrollTo(0, 0)")
            page.screenshot(path=evidence / "desktop.png", full_page=True)
    expect(page.locator("#weigh")).to_be_disabled()
    assert len(possible) == 1, f"Three suggestions left {possible}"
    return possible[0], history


def verdict(page, guess, won):
    seal, sign = guess
    page.locator("#guess-seal").select_option(str(seal))
    page.locator("#guess-sign").select_option(str(sign))
    page.locator("#submit-guess").click()
    expect(page.locator("#case-result")).to_have_attribute("data-result", "won" if won else "lost")
    expect(page.locator("#new-case")).to_be_visible()
    expect(page.locator("#retry-case")).to_be_visible()
    expect(page.locator("#weigh")).to_be_disabled()


def download_record(page, folder, case):
    with page.expect_download() as event:
        page.locator("#download-log").click()
    download = event.value
    assert download.failure() is None, download.failure()
    assert download.suggested_filename == f"oddmark-case-{case:02d}.txt"
    path = folder / download.suggested_filename
    download.save_as(path)
    return path.read_text(encoding="utf-8-sig")


def solve_and_replay(page, evidence, temporary):
    answer, history = solve(page, evidence)
    assert answer == (7, -1), f"First public case record implied {answer}"
    verdict(page, answer, True)
    if evidence:
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=evidence / "solved.png", full_page=True)
    record = download_record(page, evidence or temporary, 1)
    assert "07" in record and "偏轻" in record and "鉴定正确" in record
    normalized = [" ".join(line.split()) for line in record.splitlines()]
    for turn, (layout, outcome) in enumerate(history, 1):
        start = normalized.index(f"第 {turn} 称")
        assert normalized[start + 1].split()[1:] == [f"{n:02d}" for n in pan_ids(layout, -1)]
        assert normalized[start + 2].split()[1:] == [f"{n:02d}" for n in pan_ids(layout, 1)]
        assert normalized[start + 3].endswith(READINGS[outcome])
        assert str(len(candidates(history[:turn]))) in normalized[start + 4].split()

    page.locator("#retry-case").click()
    check_fresh(page, 1)
    repeated_answer, repeated_history = solve(page)
    assert repeated_answer == answer and repeated_history == history
    verdict(page, (answer[0], -answer[1]), False)
    expect(page.locator("#case-result")).to_contain_text("轻")
    page.locator("#new-case").click()
    check_fresh(page, 2)
    new_answer, new_history = solve(page)
    for turn in range(3):
        if new_history[:turn] == history[:turn]:
            assert new_history[turn][0] == history[turn][0], "Identical evidence gave different suggestions"
    verdict(page, new_answer, True)
    print("PASS three public observations uniquely identify case 01, correct/incorrect verdicts, retry, new case, UTF-8 log")


def phone(browser, url, route_local, errors, evidence):
    with browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                             has_touch=True, service_workers="block", reduced_motion="reduce") as context:
        context.route("**/*", route_local)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        page.locator('#bank button[data-seal="4"]').tap()
        page.locator('#tool-list [data-tool="1"]').tap()
        page.locator('#bank button[data-seal="8"]').tap()
        layout = read_layout(page)
        assert layout[3] == -1 and layout[7] == 1
        page.locator("#weigh").tap()
        expect(page.locator("#scale-status")).to_have_attribute("data-outcome", "level")
        check_candidates(page, [(layout, 0)])
        page.reload()
        page.locator("#suggest").tap()
        page.locator("#weigh").tap()
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (
                f"Horizontal overflow at {width}px"
            )
            if width == 390 and evidence:
                page.evaluate("window.scrollTo(0, 0)")
                page.screenshot(path=evidence / "mobile.png", full_page=True)
        print("PASS real touch placement and weighing, 390px/320px layouts")


def run(evidence):
    assert (PROJECT / "index.html").is_file(), "Build index.html before running the browser checks"
    if evidence:
        evidence.mkdir(parents=True, exist_ok=True)
    executable = (os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
                  or shutil.which("chromium") or shutil.which("chromium-browser")
                  or shutil.which("google-chrome"))
    with serve_page() as url, sync_playwright() as p, TemporaryDirectory() as temporary:
        with p.chromium.launch(executable_path=executable) as browser:
            context = browser.new_context(viewport={"width": 1440, "height": 960},
                                          service_workers="block", reduced_motion="reduce")
            denied, errors = [], []
            file_url = (PROJECT / "index.html").as_uri()

            def route_local(route):
                request_url = route.request.url
                if request_url in {url, file_url} or request_url.startswith(("data:", "blob:")):
                    route.continue_()
                else:
                    denied.append(request_url)
                    route.abort()

            context.route("**/*", route_local)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(5000)
            page.goto(url)
            check_fresh(page, 1)
            guide_and_manual(page, Path(temporary))
            page.reload()
            solve_and_replay(page, evidence, Path(temporary))
            phone(browser, url, route_local, errors, evidence)
            try:
                page.goto(file_url, wait_until="load")
            except Error as error:
                if "net::ERR_BLOCKED_BY_ADMINISTRATOR" not in str(error):
                    raise
                print("SKIP file launch: Chromium policy blocks file: navigation")
            else:
                check_fresh(page, 1)
                print("PASS direct file launch")
            assert not errors, f"JavaScript errors: {errors}"
            assert not denied, f"Unexpected resource requests: {denied}"
            print("PASS only index.html served; no external page requests or JavaScript errors")
            context.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, help="Save desktop, mobile, solved screenshots and the actual case 01 log")
    run(parser.parse_args().evidence)
