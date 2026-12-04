"""Independent six-bobbin paper-card check. Usage: python replay.py SOURCE OUT"""
import json
import re
import shutil
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

source = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
fixture = Path(__file__).resolve().parent.parent / "baseline/bridge-plan.json"

# Hand transpositions from the six-bobbin fixture, in undo order 5,4,3,2.
orders = {2: ["ACEBFD", "ACBEDF", "ACBDEF", "ACBDEF"],
          3: ["ACBDEF", "ACDBFE", "ACDBFE", "ACBDEF"]}
raw = {}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def compact(value):
    return "".join(value.split())


with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=source)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 940})
    page.goto(f"http://127.0.0.1:{server.server_port}/")

    def load():
        page.locator("#file").set_input_files(fixture)
        page.wait_for_function("document.querySelector('#caseName').textContent.includes('返桥五步') "
                               "&& !document.querySelector('#candidates [aria-pressed=true]')")

    def scope(confirmed, checks=()):
        page.locator("#setup").click()
        page.locator("#visibility").click()
        page.locator("#confirmed").select_option(str(confirmed))
        for step, mode, slot in checks:
            page.locator("#newStep").select_option(str(step))
            page.locator("#newMode").select_option(mode)
            page.locator("#newSlot").select_option(str(slot))
            page.locator("#addCheck").click()
        page.locator("#apply").click()

    def record(index):
        page.locator("#manual").click()
        page.locator("#which").select_option(str(index))
        page.locator("#value").select_option("无交叉")
        page.locator("#commitCheck").click()

    def snapshot(label, skip, candidates, statuses):
        choice = page.locator(f'[data-history="{skip}"]')
        if choice.get_attribute("aria-pressed") != "true":
            choice.click()
        choices = page.locator("#candidates [data-history]").evaluate_all(
            "(xs) => xs.map(x => Number(x.dataset.history))")
        assert choices == candidates, (label, choices)
        hint = page.locator("#undoBody .hint").inner_text()
        rows = page.locator("#undoBody .cards li").all_inner_texts()
        observed = page.locator("#evidence").inner_text()
        if label == "T-left":
            page.locator("#undo").screenshot(path=out / "left-only.png")

        # Exercise the visible print control, then get the physical page via Chromium.
        page.locator("#print").click()
        data = page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        if label == "T-left":
            (out / "left-only.pdf").write_bytes(data)
        with fitz.open(stream=data, filetype="pdf") as doc:
            assert len(doc) == 1, (label, len(doc))
            text = doc[0].get_text()
            dimensions = list(doc[0].rect)
        paper_rows = page.locator("#printBook tbody tr").all_inner_texts()
        physical = compact(text)
        basis = "按已录观测，仅此历史相容" if len(choices) == 1 else f"仍有{len(choices)}条历史相容"
        assert basis in compact(hint) and basis in physical, (label, hint, text)
        table = re.split(r"步\s+(\d+)\s+[CT]\s", text)
        if skip:
            expected_steps = [5, 4, 3, 2]
            assert len(rows) == len(paper_rows) == 4
            assert "回看至步1的线序ACBDEF" in physical
            assert list(map(int, table[1::2])) == expected_steps
            expect_orders = orders[skip]
            for row, paper_row, pdf_row, n, expected in zip(
                    rows, paper_rows, table[2::2], expected_steps, expect_orders):
                assert compact(pdf_row).endswith(expected)
                assert f"（全谱{n}）" in compact(row)
                assert compact(row).endswith(expected)
                assert compact(paper_row).startswith(f"步{n}")
                assert compact(paper_row).endswith(expected)
            target = 5 - skip
            for lane_status in statuses:
                assert lane_status in rows[target] and lane_status in paper_rows[target] and lane_status in physical
        else:
            assert "全谱已确认，无待拆动作。" in hint and "全谱已确认，无待拆动作。" in physical
            assert not rows and not paper_rows and len(table) == 1 and "回看至步0" not in physical
        raw[label] = dict(candidates=choices, observations=observed, hint=hint, screen=rows,
                          print_dom=paper_rows, page_rect_pt=dimensions, physical_page_1=text)
        print(label, choices, f"screen={len(rows)}, print={len(paper_rows)}, pages=1")

    load()
    scope(1)
    unresolved = [0, 2, 3, 4, 5]
    snapshot("T-hidden", 2, unresolved, ["左对：未知", "右对：未知"])
    scope(1, [(2, "direction", 1)])
    record(0)
    snapshot("T-left", 2, [2], ["左对：已观察无交叉", "右对：未知"])
    scope(1, [(2, "topColor", 2)])
    record(1)
    snapshot("T-both", 2, [2], ["左对：已观察无交叉", "右对：已观察无交叉"])
    page.locator("#evidence .evidence-row").filter(has_text="左对").get_by_role("button").click()
    snapshot("T-right", 2, [2], ["左对：未知", "右对：已观察无交叉"])
    page.locator("#evidence .evidence-row").filter(has_text="右对").get_by_role("button").click()
    snapshot("C-hidden", 3, unresolved, ["中间：未知"])
    scope(1, [(3, "topId", 1)])
    record(2)
    snapshot("C-observed", 3, [3], ["中间：已观察无交叉"])
    load()
    scope(5)
    snapshot("fully-confirmed", 0, [0], [])
    (out / "raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n")
    browser.close()
