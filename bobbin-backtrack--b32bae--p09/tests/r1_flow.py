"""Enter the independent R1 trace via Chromium, reopen three exports and print the reverse cards."""
import argparse
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import tempfile
from threading import Thread

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/r1-three-windows.json"
ORACLE = ROOT / "evidence/r1/oracle.json"
RAW = ROOT / "evidence/r1/observations.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def store(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(app):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SilentHandler, directory=str(app))) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/"
        finally:
            http.shutdown()
            thread.join()


def import_case(page, path):
    page.locator("#file").set_input_files(path)
    page.wait_for_function("document.querySelector('#file').value === '' && "
                           "document.querySelector('#status').textContent.startsWith('已导入题目')")
    assert page.locator("#caseName").inner_text() == read(path)["title"]


def export_case(page, path):
    with page.expect_download() as downloaded:
        page.locator("#download").click()
    downloaded.value.save_as(path)
    return read(path)


def record(page, choice, value):
    page.locator("#manual").click()
    page.locator("#which").select_option(str(choice))
    page.locator("#value").select_option(value)
    page.locator("#commitCheck").click()


def available(page, enabled):
    page.locator("#setup").click()
    page.locator("#visibility").click()
    if enabled:
        page.locator("#newStep").select_option("4")
        page.locator("#newMode").select_option("direction")
        page.locator("#newSlot").select_option("1")
        page.locator("#addCheck").click()
    else:
        page.locator('[data-drop="2"]').click()
    page.locator("#apply").click()


def checkpoint(page, records, label, expected):
    candidates = page.locator("[data-history]").evaluate_all(
        "(buttons) => buttons.map(b => Number(b.dataset.history))")
    assert candidates == expected, (label, candidates, expected)
    records.append({"stage": label, "candidate_ids": candidates,
                    "advice": page.locator("#advice").inner_text(),
                    "visible_record_rows": page.locator("#evidence").inner_text(),
                    "tail_choices": page.locator("#ends select").evaluate_all("(els) => els.map(x => x.value)")})


def select_history(page, number):
    button = page.locator(f'[data-history="{number}"]')
    if button.get_attribute("aria-pressed") != "true":
        button.click()
    assert button.get_attribute("aria-pressed") == "true"


def check_cards(page, omission, truth):
    select_history(page, omission)
    rows = page.locator(".cards li").evaluate_all("""els => els.map(row => ({
      stepLabel: row.querySelector('b').textContent,
      instruction: [...row.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim(),
      restored: row.querySelector('small').textContent
    }))""")
    expected = truth["histories"][str(omission)]["reverse"]
    assert len(expected) == len(rows), (omission, len(rows))
    for row, wanted in zip(rows, expected):
        step = int(re.search(r'全谱\s*(\d+)', row["stepLabel"])[1])
        order = "".join(re.findall(r'[A-H]', row["restored"]))
        strokes = re.findall(r'(左压右|右压左)，把第\s*(\d+)\s*位的\s*([A-H])\s*越过\s*([A-H])\s*回到第\s*(\d+)\s*位',
                             row["instruction"])
        assert step == wanted["step"] and order == "".join(wanted["after_undo"]), (row, wanted)
        actual = []
        for direction, start, over, under, end in strokes:
            origin, destination = int(start), int(end)
            assert direction == ("左压右" if origin < destination else "右压左"), row
            actual.append({"over":over, "under":under, "from":origin, "to":destination})
        assert actual == [{k:s[k] for k in ("over","under","from","to")} for s in wanted["crossings"]], (row,wanted)
        before = list(order)
        for event in reversed(actual):
            start, end = event["from"] - 1, event["to"] - 1
            assert [before[end], before[start]] == [event["over"], event["under"]], (row,event)
            before[start], before[end] = before[end], before[start]
        assert "".join(before) == wanted["before_undo"], (row, wanted["before_undo"])
        row["order_before_reconstructed"] = "".join(before)
        row["step"] = step
        row["order"] = order
        row["reverse_crossings"] = actual
    return rows


def tight(s):
    return re.sub(r'\s+', '', s)


def check_provenance(rows, label, observed):
    skipped = next(row for row in rows if row["step"] == 4)
    expected_lanes = "左对：已观察无交叉；右对：未知" if observed else "左对：未知；右对：未知"
    assert "按此候选略过" in skipped["instruction"] and expected_lanes in skipped["instruction"], skipped
    expected_basis = "仅此历史相容" if observed else "仍有 2 条历史相容"
    assert expected_basis in label, label
    return {"basis":label, "skipped_instruction":skipped["instruction"]}


def print_card(page, out, name, wanted_rows, observed):
    page.locator("#print").click()
    page.pdf(path=out/(name+".pdf"), format="A4", prefer_css_page_size=True, print_background=True)
    pages, all_steps = [], []
    with fitz.open(out/(name+".pdf")) as doc:
        for number, sheet in enumerate(doc, 1):
            text = sheet.get_text()
            expected_basis = "仅此历史相容" if observed else "仍有2条历史相容"
            assert expected_basis in tight(text), (name, number, text)
            matches = list(re.finditer(r'步\s*(\d+)\s+([CT])(?=\s)', text))
            assert matches and "反向动作卡" in text, (number, text)
            segments = []
            for i, hit in enumerate(matches):
                step = int(hit[1])
                all_steps.append(step)
                segment = text[hit.start():matches[i+1].start() if i+1 < len(matches) else None]
                row = next(r for r in wanted_rows if r["step"] == step)
                assert row["order"] in tight(segment), (number,step,segment,row)
                if step == 4:
                    assert tight(row["instruction"]) in tight(segment), (name, number, segment, row)
                    assert ("交叉/方向1=无交叉" in tight(segment)) == observed, segment
                for s in row["reverse_crossings"]:
                    direction = "左压右" if s["from"] < s["to"] else "右压左"
                    token = f"{direction}：{s['over']}从位{s['from']}越{s['under']}至位{s['to']}"
                    assert token in tight(segment), (number,step,token,segment)
                segments.append({"step":step, "printed":segment.strip()})
            first_step = segments[0]["step"]
            last_step = segments[-1]["step"]
            first_order = next(r["order_before_reconstructed"] for r in wanted_rows if r["step"] == first_step)
            last_order = next(r["order"] for r in wanted_rows if r["step"] == last_step)
            header = f"本页从步{first_step}的线序{first_order}回看至步{last_step-1}的线序{last_order}"
            assert header in tight(text), (number, header, text[:230])
            pages.append({"page":number, "page_points":list(sheet.rect), "rows":segments,
                          "heading_excerpt":text.split("段末线序")[0][:180]})
            if number == 1:
                sheet.get_pixmap(matrix=fitz.Matrix(1.1,1.1), alpha=False).save(out/(name+"-page1.png"))
    assert all_steps == [row["step"] for row in wanted_rows], (name, all_steps)
    return pages


def fingerprint(obj):
    return {(o["step"],o["mode"],o["slot"]):o["value"] for o in obj["observations"]}


def run(app, out):
    fixture, truth, raw = read(FIXTURE), read(ORACLE), read(RAW)
    required = truth["stages"]
    assert not fixture["observations"] and raw["kind"] == "独立合成观测"
    base_checks = fixture["checks"]
    direction = {"step":4,"mode":"direction","slot":1}
    initial_obs = {(9,"id",1):"B", (9,"color",3):"松绿", (6,"topId",1):"C"}
    records, cards, printed, errors = [], {}, {}, []
    roundtrips, provenance = {}, {}
    with serve(app) as url, tempfile.TemporaryDirectory() as downloads, sync_playwright() as playwright:
        launch = {"executable_path":shutil.which("chromium") or None,
                  "args":["--no-sandbox","--disable-dev-shm-usage"]}
        def new_page(browser):
            page = browser.new_page(viewport={"width":1360,"height":940}, device_scale_factor=1)
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.goto(url, wait_until="load")
            page.evaluate("document.fonts.ready")
            assert page.evaluate("localStorage.length") == 0
            return page
        browser = playwright.chromium.launch(**launch)
        version = browser.version
        page = new_page(browser)
        import_case(page,FIXTURE)
        checkpoint(page,records,"empty input",required["blank"])
        cards["blank"] = {str(i):check_cards(page,i,truth) for i in required["blank"]}
        page.locator("#tail0").select_option("id/B")
        checkpoint(page,records,"tail 1 = B",required["tail_id"])
        page.locator("#tail2").select_option("color/松绿")
        checkpoint(page,records,"tail 3 = 松绿",required["tail_color"])
        record(page,0,"C")
        checkpoint(page,records,"top at step 6 = C, steps 4 and 5 masked",required["occluded"])
        assert "无法继续区分" in page.locator("#advice").inner_text()
        masked = export_case(page,out/"occluded.json")
        assert fingerprint(masked) == initial_obs and masked["checks"] == base_checks
        page.locator("#advice").scroll_into_view_if_needed()
        page.screenshot(path=out/"occluded.png")
        available(page,True)
        checkpoint(page,records,"step 4 left opened",required["opened_unknown"])
        page.locator("#checkNext").click()
        check_map = page.locator("#checkMap").inner_text()
        highlighted = [x.strip() for x in page.locator("#checkMap .active").all_text_contents()]
        assert "全谱第 4 步 T" in check_map and highlighted == ["3","4"], (check_map, highlighted)
        assert page.locator("#value").input_value() == ""
        options = page.locator("#value option").all_text_contents()
        assert "无交叉" in options
        page.screenshot(path=out/"opened-check.png")
        page.locator("#commitCheck").click()
        checkpoint(page,records,"unknown submitted",required["opened_unknown"])
        unknown = export_case(page,out/"open-unknown.json")
        assert fingerprint(unknown) == initial_obs and unknown["checks"] == base_checks+[direction]
        record(page,2,"右压左")
        checkpoint(page,records,"counterfactual right over left",required["opened_right"])
        cards["counterfactual"] = check_cards(page,5,truth)
        record(page,2,"")
        checkpoint(page,records,"counterfactual withdrawn",required["opened_unknown"])
        available(page,False)
        checkpoint(page,records,"occluded again",required["occluded"])
        assert "无法继续区分" in page.locator("#advice").inner_text()
        available(page,True)
        page.locator("#checkNext").click()
        page.locator("#value").select_option("无交叉")
        page.locator("#commitCheck").click()
        checkpoint(page,records,"observable absence recorded",required["opened_none"])
        resolved = export_case(page,out/"resolved.json")
        assert fingerprint(resolved) == {**initial_obs, (4,"direction",1):"无交叉"}
        assert resolved["checks"] == base_checks+[direction]
        browser.close()

        browser = playwright.chromium.launch(**launch)
        page = new_page(browser)
        import_case(page,out/"occluded.json")
        checkpoint(page,records,"occluded archive in new Chromium",required["occluded"])
        assert "无法继续区分" in page.locator("#advice").inner_text()
        roundtrips["occluded"] = export_case(page,Path(downloads)/"masked.json") == masked
        assert roundtrips["occluded"]
        cards["occluded_reopened"] = {str(i):check_cards(page,i,truth) for i in required["occluded"]}
        hypothesis_rows = check_cards(page,4,truth)
        provenance["occluded"] = check_provenance(hypothesis_rows,page.locator("#undoBody .hint").inner_text(),False)
        printed["occluded"] = print_card(page,out,"occluded-hypothesis",hypothesis_rows,False)
        import_case(page,out/"open-unknown.json")
        checkpoint(page,records,"unknown archive in new Chromium",required["opened_unknown"])
        assert page.locator("#checkNext").is_visible()
        roundtrips["open_unknown"] = export_case(page,Path(downloads)/"unknown.json") == unknown
        assert roundtrips["open_unknown"]
        import_case(page,out/"resolved.json")
        checkpoint(page,records,"resolved archive in new Chromium",required["opened_none"])
        page.locator("#inspectOnly").click()
        cards["resolved_reopened"] = check_cards(page,4,truth)
        page.locator(".cards li").nth(5).scroll_into_view_if_needed()
        page.screenshot(path=out/"resolved-cards.png")
        provenance["resolved"] = check_provenance(cards["resolved_reopened"],page.locator("#undoBody .hint").inner_text(),True)
        printed["resolved"] = print_card(page,out,"resolved-reverse",cards["resolved_reopened"],True)
        second_export = export_case(page,out/"reopened.json")
        roundtrips["resolved"] = second_export == resolved
        assert roundtrips["resolved"]
        browser.close()
    assert not errors, errors
    inputs = {p.name:sha256(p.read_bytes()).hexdigest() for p in (app/"app.js", app/"engine.js",app/"index.html",app/"style.css",app/"samples.js",FIXTURE,RAW,ORACLE)}
    store(out/"flow.json",{"sha256":inputs,"source":RAW.name,"browser":"Chromium "+version,"fresh_browser_processes":2,
                           "check_locator":{"text":check_map, "highlighted_from_left":highlighted},"direction_options":options,"page_errors":errors,"chronology":records,
                           "reverse":cards,"printed":printed,"card_provenance":provenance,"archive_roundtrip_equal":roundtrips})
    print(f"Passed {len(records)} checkpoints, all initial {len(cards['blank'])} candidate cards, both printed PDFs; evidence {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=ROOT, help="Static app directory")
    parser.add_argument("--out", type=Path, help="New or empty directory for PDFs, JSON and screenshots")
    args = parser.parse_args()
    dest = args.out or Path(tempfile.mkdtemp(prefix="bobbin-r1-"))
    dest.mkdir(parents=True,exist_ok=True)
    if any(dest.iterdir()):
        parser.error("--out must be empty so an earlier run is preserved")
    run(args.app.resolve(), dest.resolve())
