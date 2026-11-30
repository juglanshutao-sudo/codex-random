"""Run the bundled Moth Census survey in Chromium. Use --evidence DIR to keep outputs."""
import argparse
import csv
import io
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


INDEX = Path(__file__).resolve().parents[1] / "index.html"


@contextmanager
def local_document():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/index.html":
                self.send_error(404)
                return
            content = INDEX.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            worker.join()


def start_browser_page(browser, url, errors, width=1440, height=960):
    context = browser.new_context(viewport={"width": width, "height": height},
                                  locale="zh-CN", reduced_motion="reduce")
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))

    def restrict_request(route):
        if route.request.url == url and route.request.resource_type == "document":
            route.continue_()
        else:
            errors.append(f"Unexpected request: {route.request.url}")
            route.abort()

    context.route("http://**/*", restrict_request)
    context.route("https://**/*", restrict_request)
    page.goto(url)
    expect(page.locator("#archive button[data-ref]")).to_have_count(6)
    page.evaluate("document.fonts.ready")
    return context, page


def screenshot(page, evidence, name):
    if evidence is not None:
        page.screenshot(path=evidence / name, full_page=True, animations="disabled")


def survey_seed(page):
    value = page.locator("#seed-label").inner_text().strip()
    assert re.fullmatch(r"\d+", value), value
    return int(value)


def archive_ref(page, ref):
    return page.locator(f"#archive button[data-ref='{ref}']")


def assign(page, ref):
    if ref is None:
        page.locator("#new").click()
    else:
        archive_ref(page, ref).click()
        page.locator("#assign").click()


def survey_again(page, seed):
    page.locator("#new-survey").click()
    expect(page.locator("dialog[open] #seed")).to_be_visible()
    page.locator("#seed").fill(str(seed))
    page.locator("#start-survey").click()
    assert survey_seed(page) == seed
    expect(page.locator("#report")).to_be_hidden()


def walk_turns(page, decisions):
    for turn, decision in enumerate(decisions, start=1):
        expect(page.locator("#current-id")).to_have_text(f"B{turn:02}")
        expect(page.locator("#progress")).to_contain_text(str(turn))
        assign(page, decision)
        page.locator("#next").click()
    expect(page.locator("#report")).to_be_visible()
    expect(page.locator("#report tbody tr")).to_have_count(5)


def actual_csv(page, folder, filename):
    with page.expect_download() as event:
        page.locator("#csv").click()
    download = event.value
    assert download.suggested_filename.lower().endswith(".csv"), download.suggested_filename
    destination = folder / filename
    download.save_as(destination)
    raw = destination.read_bytes()
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    assert rows and rows[0], "download was empty"
    return rows


def initial_controls(page, evidence):
    screenshot(page, evidence, "desktop.png")
    page.locator("#help").focus()
    page.keyboard.press("Enter")
    expect(page.locator("dialog[open]")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("dialog[open]")).to_have_count(0)
    expect(page.locator("#help")).to_be_focused()
    refs = page.locator("#archive button[data-ref]").evaluate_all(
        "buttons => buttons.map(button => button.dataset.ref)")
    assert len(set(refs)) == 6
    archive_ref(page, refs[0]).focus()
    page.keyboard.press("Space")
    expect(page.locator("#reference-label")).to_have_text(refs[0])
    expect(page.locator("#reference svg")).to_be_visible()
    alignment = page.locator("#align")
    normal = page.locator("#current").inner_html()
    initial = alignment.is_checked()
    alignment.set_checked(not initial)
    angle = page.evaluate("seed => MothEngine.generate(seed).second[0].angle", survey_seed(page))
    if angle:
        assert page.locator("#current").inner_html() != normal, "alignment left a tilted plate unchanged"
    alignment.set_checked(initial)
    assert page.locator("#current").inner_html() == normal
    page.locator("#assign").press("Enter")
    expect(page.locator("#decision")).to_contain_text(refs[0])
    page.locator("#next").click()
    expect(archive_ref(page, refs[0])).to_be_disabled()
    expect(page.locator("#progress")).to_contain_text("2")
    page.reload()
    expect(page.locator("#progress")).to_contain_text("2")
    expect(archive_ref(page, refs[0])).to_be_disabled()
    page.locator("#prev").click()
    expect(archive_ref(page, refs[0])).to_be_enabled()
    archive_ref(page, refs[1]).click()
    expect(page.locator("#next")).to_be_disabled()
    page.locator("#assign").click()
    page.locator("#next").click()
    expect(archive_ref(page, refs[1])).to_be_disabled()
    expect(archive_ref(page, refs[0])).to_be_enabled()
    page.locator("#prev").click()
    return refs


def mobile(browser, url, errors, evidence):
    for width, height in [(390, 844), (320, 700)]:
        context, page = start_browser_page(browser, url, errors, width, height)
        expect(page.locator("#seed-label")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.locator("#archive button[data-ref]").last.click()
        for selector in ["#current", "#reference"]:
            box = page.locator(selector).bounding_box()
            assert box and box["width"] >= 125 and box["height"] >= 80, (width, selector, box)
        if width == 390:
            screenshot(page, evidence, "mobile.png")
        page.locator("#assign").click()
        page.locator("#next").click()
        expect(page.locator("#progress")).to_contain_text("2")
        page.locator("#help").click()
        dialog = page.locator("dialog[open]")
        expect(dialog).to_be_visible()
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        page.keyboard.press("Escape")
        for _ in range(4):
            assign(page, None)
            page.locator("#next").click()
        expect(page.locator("#report")).to_be_visible()
        expect(page.locator("#seed-label")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, "report")
        context.close()


def same_moths(page, seed):
    survey = page.evaluate("seed => MothEngine.generate(seed)", seed)
    def phenotype(observation):
        return tuple(observation["specimen"][key] for key in ("lobes", "band", "spots", "tail"))

    first = {phenotype(obs): obs["id"] for obs in survey["first"]}
    assert len(first) == 6, "first-night moths must be distinguishable"
    truth = [first.get(phenotype(obs), "new") for obs in survey["second"]]
    return survey, truth


def expected_report(page, survey, truth, decisions):
    engine = page.evaluate("([survey, answers]) => MothEngine.evaluate(survey, answers)",
                           [survey, decisions])
    matches = sum(answer != "new" for answer in decisions)
    estimate = (len(survey["first"]) + 1) * (len(survey["second"]) + 1) / (matches + 1) - 1
    assert engine["matches"] == matches
    assert engine["correct"] == sum(a == b for a, b in zip(truth, decisions))
    assert [row["truth"] for row in engine["rows"]] == truth
    return engine, estimate


def verify_csv(rows, survey, truth, decisions, engine, estimate):
    assert rows[0] == ["seed", "observation", "recorded", "truth", "correct", "first_count",
                       "second_count", "recorded_matches", "estimate", "true_population"], rows[0]
    assert len(rows) == 6
    for obs, expected, answer, row in zip(survey["second"], truth, decisions, rows[1:]):
        assert len(row) == len(rows[0]), row
        assert row[:4] == [str(survey["seed"]), obs["id"], answer, expected], row
        assert row[4] == ("正确" if answer == expected else "错误"), row
        assert list(map(int, row[5:8])) == [6, 5, engine["matches"]], row
        assert float(row[8]) == engine["estimate"] and abs(float(row[8]) - estimate) < 0.051, row
        assert int(row[9]) == survey["population"], row


def check_report(page, survey, truth, decisions, folder, filename):
    engine, estimate = expected_report(page, survey, truth, decisions)
    table = page.locator("#result-rows tr")
    expect(table).to_have_count(5)
    def label(value):
        return "初见" if value == "new" else "重访 " + value

    for index, (answer, actual) in enumerate(zip(decisions, truth)):
        cells = table.nth(index).locator("th, td")
        expect(cells).to_have_text([f"B{index + 1:02}", label(answer), label(actual),
                                    "正确" if answer == actual else "错误"])
    expected_stats = [f"{engine['correct']} / 5", f"{engine['estimate']} 只",
                      f"{survey['population']} 只"]
    expect(page.locator(".report-stats strong")).to_have_text(expected_stats)
    expect(page.locator(".equation")).to_contain_text(str(engine["estimate"]))
    overlap = engine["matches"]
    sensitivity = page.locator(".sensitivity li")
    alternative_counts = range(max(0, overlap - 1), min(5, overlap + 1) + 1)
    for entry, count in zip(sensitivity.all(), alternative_counts, strict=True):
        hypothetical = 42 / (count + 1) - 1
        observed = float(entry.locator("strong").inner_text().split()[0])
        assert abs(observed - hypothetical) < 0.051, (count, observed, hypothetical)
    verify_csv(actual_csv(page, folder, filename), survey, truth, decisions, engine, estimate)


def run_surveys(page, evidence, temp):
    seed = survey_seed(page)
    survey, truth = same_moths(page, seed)
    assert 0 < truth.count("new") < 5, "default survey needs recaptures and new individuals"
    original_plate = page.locator("#current").inner_html()
    refs = initial_controls(page, evidence)
    assert refs == [obs["id"] for obs in survey["first"]]

    page.locator("#new-survey").click()
    seed_input = page.locator("#seed")
    seed_input.fill("4294967296")
    page.locator("#start-survey").click()
    expect(seed_input).to_be_visible()
    expect(page.locator("#seed-error")).not_to_be_empty()
    page.keyboard.press("Escape")
    assert survey_seed(page) == seed
    survey_again(page, seed)
    assert page.locator("#current").inner_html() == original_plate

    # A new observation falsely assigned to an unused individual exercises both
    # the per-observation audit and the change to the recapture denominator.
    mixed = truth.copy()
    mixed[truth.index("new")] = next(ref for ref in refs if ref not in truth)
    walk_turns(page, [None if a == "new" else a for a in mixed])
    check_report(page, survey, truth, mixed, evidence or temp, "sample-survey.csv")
    expect(page.locator(".report-model")).to_contain_text("估计从 13 只降到 9.5 只")
    screenshot(page, evidence, "report.png")
    report_before_reload = page.locator("#result-rows").inner_text()
    page.reload()
    expect(page.locator("#report")).to_be_visible()
    assert page.locator("#result-rows").inner_text() == report_before_reload

    survey_again(page, seed)
    walk_turns(page, [None if a == "new" else a for a in truth])
    check_report(page, survey, truth, truth, temp, "perfect.csv")
    page.locator("#review").click()
    expect(page.locator("#current-id")).to_have_text("B05")
    page.locator("#next").click()
    expect(page.locator("#report")).to_be_visible()

    survey_again(page, 0)
    zero_survey, zero_truth = same_moths(page, 0)
    walk_turns(page, [None] * 5)
    check_report(page, zero_survey, zero_truth, ["new"] * 5, temp, "no-matches.csv")
    expect(page.locator(".zero-note")).to_contain_text("无法确定种群上限")
    for boundary, count in [(2, 0), (1604, 5)]:
        survey_again(page, boundary)
        extreme, identities = same_moths(page, boundary)
        assert sum(ref != "new" for ref in identities) == count
        walk_turns(page, [None if ref == "new" else ref for ref in identities])
        check_report(page, extreme, identities, identities, temp, f"overlap-{count}.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, help="save desktop/mobile/report screenshots and sample CSV")
    args = parser.parse_args()
    if not INDEX.is_file():
        parser.error("build index.html first")
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    errors = []
    with tempfile.TemporaryDirectory() as folder, local_document() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN") or shutil.which("chromium"))
        context, page = start_browser_page(browser, url, errors)
        run_surveys(page, args.evidence, Path(folder))
        context.close()
        mobile(browser, url, errors, args.evidence)
        browser.close()
    assert not errors, errors
    print("PASS: survey controls, keyboard, saved progress, replay, scoring, three CSV runs and mobile.")


if __name__ == "__main__":
    main()
