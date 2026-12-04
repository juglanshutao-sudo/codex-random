"""Narrow, independent user-facing controls on exact candidate distributions."""
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

import fitz
from playwright.sync_api import expect, sync_playwright

REF = re.compile(r"TL1-[0-9A-F]{8}-[0-9A-F]{8}")


def load(path):
    spec = importlib.util.spec_from_file_location("fixture_helper", path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def record(out, payload):
    (out / "checkpoints.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def context(browser, url):
    ctx = browser.new_context(viewport={"width": 1360, "height": 940}, accept_downloads=True,
                              service_workers="block")
    blocked, errors = [], []
    def only_local(route):
        request = route.request.url
        if request.startswith(url) or request.startswith(("data:", "blob:", "about:")):
            route.continue_()
        else:
            blocked.append(request)
            route.abort()
    ctx.route("**/*", only_local)
    page = ctx.new_page()
    page.on("pageerror", lambda err: errors.append(str(err)))
    return page, blocked, errors


def tessera(project, out):
    case = load(project / "tests/browser_check.py")
    observations = []
    with tempfile.TemporaryDirectory() as raw, case.entry_point(Path(raw), True) as url, sync_playwright() as driver:
        with driver.chromium.launch(executable_path=shutil.which("chromium")) as browser:
            page, blocked, errors = context(browser, url)
            page.goto(url, wait_until="load")
            page.locator("#grid-size").select_option("24")
            page.locator("#source-file").set_input_files({
                "name": "same-design.png", "mimeType": "image/png",
                "buffer":case.rgb_png(24, 24, lambda *_: (242, 235, 213))
            })
            expect(page.locator("#pattern-name")).to_have_text("same-design")
            for cap in [576, 600, 576]:
                case.set_cap(page, 0, cap)
                assert case.stats(page) == (576, 0, 0, [576] + [0] * 9)
                assert case.read_chart(case.chart_view(page)) == ["A"] * 576
                names, blobs = {}, {}
                for kind, selector in [("csv", "#csv"), ("svg", "#svg-download")]:
                    with page.expect_download() as got:
                        page.locator(selector).click()
                    names[kind] = got.value.suggested_filename
                    saved = out / f"{len(observations) + 1}-renamed.{kind}"
                    got.value.save_as(saved)
                    blobs[kind] = saved.read_bytes()
                rows = list(csv.reader(blobs["csv"].decode("utf-8-sig").splitlines()))
                assert rows[1][0] == "A" and rows[1][3:6] == ["576", str(cap), str(cap - 576)], rows[1]
                ids = {row[-1] for row in rows[1:]}
                assert len(ids) == 1
                ref = ids.pop()
                assert REF.fullmatch(ref)
                svg = ET.fromstring(blobs["svg"])
                assert ref in (svg.findtext("{http://www.w3.org/2000/svg}title") or "")
                assert case.chart_codes(svg) == ["A"] * 576
                assert all(ref in n for n in names.values())
                if observations:
                    assert ref != observations[-1]["reference"], (ref, observations)
                observations.append({"A_limit":cap, "reference":ref, "original_download_names":names,
                    "decoded_cells":576, "file_sha256": {k:hashlib.sha256(v).hexdigest() for k,v in blobs.items()}})
                record(out, observations)
            assert observations[0]["reference"] == observations[2]["reference"]
            assert observations[0]["file_sha256"] == observations[2]["file_sha256"]
            assert not blocked and not errors, (blocked, errors)
            page.screenshot(path=out/"same-grid-different-cap.png")


def bobbin(project, out):
    case = load(project / "tests/r1_flow.py")
    plan = json.loads((project / "evidence/r1/baseline/bridge-plan.json").read_text())
    observations = []
    with case.serve(project) as url, sync_playwright() as driver:
        with driver.chromium.launch(executable_path=shutil.which("chromium")) as browser:
            for confirmed, history, expected in [(1, 2, [5, 4, 3, 2]), (5, 0, [])]:
                page, blocked, errors = context(browser, url)
                page.goto(url, wait_until="load")
                fixture = out / f"confirmed-{confirmed}.json"
                fixture.write_text(json.dumps({**plan, "confirmed":confirmed}, ensure_ascii=False))
                case.import_case(page, fixture)
                case.select_history(page, history)
                assert page.locator(".cards li").count() == len(expected)
                page.evaluate("document.fonts.ready")
                path = out / f"confirmed-{confirmed}.pdf"
                page.pdf(path=path, format="A4", print_background=True, prefer_css_page_size=True)
                with fitz.open(path) as doc:
                    assert len(doc) == 1
                    sheet = doc[0]
                    text = " ".join(sheet.get_text().split())
                    assert abs(sheet.rect.width*25.4/72 - 210) < .2 and abs(sheet.rect.height*25.4/72 - 297) < .2
                    rows = [int(n) for n in re.findall(r"(?<!第 )步 (\d+) [CT]\b", text)]
                    assert rows == expected, (confirmed, rows, text)
                    if expected:
                        assert re.search(r"回看至步\s*1\s*的线序\s*A\s*C\s*B\s*D\s*E\s*F", text), text
                    else:
                        assert "全谱已确认，无待拆动作" in text, text
                    observations.append({"confirmed": confirmed, "history": history, "real_pdf_rows": rows,
                                         "pdf_text": text})
                assert not blocked and not errors, (blocked, errors)
                record(out, observations)
                page.screenshot(path=out/f"confirmed-{confirmed}.png")
                page.context.close()


if __name__ == "__main__":
    {"tessera":tessera, "bobbin":bobbin}[sys.argv[1]](Path(sys.argv[2]), Path(sys.argv[3]))
