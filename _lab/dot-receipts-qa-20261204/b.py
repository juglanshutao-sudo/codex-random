#!/usr/bin/env python3
"""Independent scoped Chromium tests; run against a clean complete repo checkout."""
from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
from threading import Thread
from urllib.parse import quote
from playwright.sync_api import expect, sync_playwright

PROJECTS = {
    "terrace": "terrace-herd--ef739a--p10",
    "isotope": "isotope-urn--5abd1a--p10",
    "tidal": "tidal-cache--891262b57f--p12",
}
TRACK = """(() => {
    const nativeSet = Storage.prototype.setItem;
    window.__dotWrites=[];
    Storage.prototype.setItem = function(k,v) {
        if(this === window.localStorage) window.__dotWrites.push([String(k),String(v)]);
        return nativeSet.call(this,k,v);
    };
})()"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def stored(page, key):
    return page.evaluate("(key) => localStorage.getItem(key)", key)


def writes(page):
    return page.evaluate("() => window.__dotWrites.length")


def terrace(page, url, project):
    key = "terrace-herd-v1"
    page.goto(url)
    page.locator("#newgame").click()
    page.locator("#scenario").select_option("branch")
    page.locator("#begin").click()
    expect(page.locator("#stage-name")).to_contain_text("岔口")
    initial = stored(page, key)
    assert json.loads(initial)["scenario"] == "branch"
    before_writes = writes(page)

    def board():
        return page.evaluate("""() => ({
          title: document.querySelector('#board-state').textContent,
          who: document.querySelector('#who').textContent,
          taken: document.querySelector('#taken').textContent,
          labels: [...document.querySelectorAll('#points button')].map(x=>x.getAttribute('aria-label'))
        })""")

    before_board = board()
    assert "第 0 手" in before_board["title"]
    page.locator("#guide-open").click()
    first = page.locator("#guide-first")
    options = first.locator("option")
    assert options.count() == 5
    root = first.input_value()
    assert options.nth(int(root)).inner_text().startswith("C2 → C3")
    summary = page.locator("#guide-summary")
    expect(summary).to_contain_text("共有 10 种应手")
    for index in range(5):
        first.select_option(index=index)
        expect(summary).to_contain_text("共有 10 种应手" if str(index) == root else "能避开下一手")
    first.select_option(root)

    reply = page.locator("#guide-reply")
    assert reply.locator("option").count() == 10
    continuations = 0
    for index in range(10):
        reply.select_option(index=index)
        finishes = page.locator("#guide-finish option").count()
        assert finishes > 0
        continuations += finishes
        expect(page.locator("#guide-count")).to_have_text("第 2 / 3 手")
    assert continuations == 13
    page.locator("#guide-next").click()
    expect(page.locator("#taken")).to_have_text("5 / 5")
    expect(page.locator("#who")).to_have_text("山虎胜")
    page.locator("#guide-exit").click()
    expect(page.locator("#guide-open")).to_be_focused()
    assert board() == before_board and stored(page, key) == initial
    assert writes(page) == before_writes
    page.reload()
    expect(page.locator("#stage-name")).to_contain_text("岔口")
    assert board() == before_board and stored(page, key) == initial and writes(page) == 0
    return {"first": "C2→C3", "roots": 5, "defenses": 10, "winningContinuations": 13,
            "liveBoardRestored": True, "unchangedSaveAndZeroStudyWrites": True}


def isotope(page, url, project):
    key = "field-archive.urn.v1"
    page.goto(url)
    page.locator("#scan").click()
    expect(page.locator("#readout")).to_have_text("#01 · Amber detected")
    original = stored(page, key)
    assert json.loads(original)["seed"] == "PELAGIC-07" and writes(page) == 1
    page.locator("#runmenu").click()
    with page.expect_file_chooser() as chooser:
        page.locator("#import").click()
    chooser.value.set_files(project / "demo" / "campaign.json")
    bar = page.locator("#replaybar")
    expect(bar).to_contain_text("0 / 36")
    for step in range(1, 37):
        page.locator("#step").click()
        expect(bar).to_contain_text(f"· {step} / 36")
    expect(page.locator("#step")).to_be_disabled()
    expect(page.locator("#scan")).to_be_disabled()
    expect(page.locator("#file")).to_be_disabled()
    expect(page.locator("#after")).to_contain_text("0 points")
    scores = page.evaluate("""() => Urn.read(view).results.map(r => [r.right,r.points])""")
    assert scores == [[True, 121], [True, 105], [False, 0]]
    page.locator("#back").click()
    expect(bar).to_contain_text("35 / 36")
    page.locator("#exit").click()
    expect(bar).to_be_hidden()
    expect(page.locator("#readout")).to_have_text("#01 · Amber detected")
    expect(page.locator("#seedfoot")).to_contain_text("PELAGIC-07")

    bad = json.loads((project / "demo" / "campaign.json").read_text())
    bad["version"] = 99
    page.locator("#runmenu").click()
    with page.expect_file_chooser() as chooser:
        page.locator("#import").click()
    chooser.value.set_files({"name": "invalid-version.json", "mimeType": "application/json",
                             "buffer": json.dumps(bad).encode()})
    expect(page.locator("#error")).to_contain_text("Unsupported")
    expect(bar).to_be_hidden()
    with page.expect_download() as download:
        page.locator("#export").click()
    assert download.value.suggested_filename == "urn-PELAGIC-07.json"
    assert json.loads(download.value.path().read_text()) == json.loads(original)
    assert stored(page, key) == original and writes(page) == 1
    page.reload()
    expect(page.locator("#readout")).to_have_text("#01 · Amber detected")
    assert stored(page, key) == original and writes(page) == 0
    return {"steps": 36, "correct": 2, "score": 226, "invalidVersionRejected": True,
            "saveAndExportPreserved": True, "additionalWrites": 0}


def tidal(page, url, project):
    key = "tidal-cache-p12-v1"
    page.goto(url)
    expect(page.locator("#mapno")).to_contain_text("000024")
    expect(page.locator("#debrief")).to_be_hidden()
    assert page.locator("#cells button").count() == 36
    assert page.locator("#cells .target, #cells .route").count() == 0
    assert "target" not in json.loads(stored(page, key))

    def visible():
        return page.evaluate("""() => ['#chart','#selection','#log','#count','#forecast'].map(
          s => document.querySelector(s).outerHTML)""")

    # Diagnostic only: compare pixels' markup inputs for two hidden answers at
    # the same public board, before evidence. Restore untouched production case.
    initial_public = visible()
    page.evaluate("""() => {
      window.__dotOldChart = chart;
      chart = {...chart, target:chart.candidates.find(i=>i!==chart.target)};
      render();
    }""")
    assert visible() == initial_public
    page.evaluate("""() => {chart=window.__dotOldChart; delete window.__dotOldChart; render();}""")
    assert visible() == initial_public

    def locate_and_dig():
        page.locator("#cells [data-tile='17']").click()
        page.locator("#dig").click()
        expect(page.locator("#dialogBody")).to_contain_text("F3")
        page.locator("#confirmDig").click()

    locate_and_dig()
    expect(page.locator("#debrief")).to_contain_text("命中但证据不足")
    expect(page.locator("#debrief")).not_to_contain_text("定位成功")

    page.locator("#cases").click()
    page.locator("#chooselevel").select_option("0")
    page.locator("#seed").fill("24")
    page.locator("#start").click()
    page.locator("#ask").click()
    expect(page.locator("#log")).to_contain_text(re.compile(r"5[–—-]6"))
    page.locator("#tides [data-tide='1']").click()
    page.locator("#ask").click()
    expect(page.locator("#log")).to_contain_text(re.compile(r"9[–—-]10"))
    expect(page.locator("#count")).to_have_text("1 处待定")
    assert page.locator("#cells .target, #cells .route").count() == 0
    locate_and_dig()
    expect(page.locator("#debrief")).to_contain_text("定位成功")
    expect(page.locator("#cells .target")).to_have_attribute("data-tile", "17")
    concluded = json.loads(stored(page, key))
    assert concluded["queries"] == [0, 1] and concluded["dug"] == 17
    page.locator("#debrief [data-replay='0']").click()
    expect(page.locator("#reviewRoute")).to_contain_text("F3")
    assert page.locator("#cells .route").count() > 1
    replayed = json.loads(stored(page, key))
    for name in ("queries", "dug", "marks", "selected", "seed", "level"):
        assert replayed[name] == concluded[name], name
    page.reload()
    expect(page.locator("#debrief")).to_contain_text("定位成功")
    assert json.loads(stored(page, key)) == replayed

    page.locator("#cases").click()
    page.locator("#chooselevel").select_option("0")
    page.locator("#seed").fill("24")
    page.locator("#start").click()
    page.locator("#tides [data-tide='2']").click()
    page.locator("#ask").click()
    page.locator("#strategy").click()
    stats = page.locator(".strategyNumbers strong").all_inner_texts()
    assert stats[1:] == ["1", "2"], stats
    expect(page.locator("#strategyStatus")).to_contain_text("剩余签数已无法保证")
    return {"target": "F3", "readings": ["5–6", "9–10"], "remainingVsWorstHigh": [1, 2],
            "noPrematureWin": True, "initialRenderedTargetInvariant": True,
            "replayPreservedCompletedEvidence": True}


def main():
    parser = ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--scope", choices=[*PROJECTS, "all"], default="all")
    args = parser.parse_args()
    active = PROJECTS if args.scope == "all" else {args.scope: PROJECTS[args.scope]}
    results = {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=args.root.resolve()))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            executable = os.environ.get("CHROMIUM")
            browser = p.chromium.launch(**({"executable_path": executable} if executable else {}))
            for name, project_name in active.items():
                path = args.root / project_name
                assert (path / "index.html").is_file(), path
                context = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
                context.add_init_script(TRACK)
                page = context.new_page()
                errors = []
                failures = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("response", lambda response: failures.append([response.status,response.url]) if response.status >=400 and not response.url.endswith("/favicon.ico") else None)
                page.set_default_timeout(7000)
                url = f"http://127.0.0.1:{server.server_port}/{quote(project_name)}/index.html"
                results[name] = globals()[name](page, url, path)
                assert not errors and not failures, (name, errors, failures)
                context.close()
            results["chromium"] = browser.version
            browser.close()
        print(json.dumps(results, ensure_ascii=False, sort_keys=True))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
