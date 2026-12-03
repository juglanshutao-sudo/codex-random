"""Exercise the offline entry point, compare physical DOM ink and capture both stations.
Run from any directory: python scripts/screen.py --out evidence/screens
"""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "evidence" / "screens")
    parser.add_argument("--local-route", action="store_true", help="Supply local files through Playwright routing for browsers that block file URLs.")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    errors = []
    report = []
    with sync_playwright() as play:
        chrome = os.environ.get("CHROME_BIN")
        browser = play.chromium.launch(executable_path=chrome or None, args=["--no-sandbox"])
        for label, size in [("desktop", (1440, 980)), ("mobile", (390, 844))]:
            context = browser.new_context(viewport={"width": size[0], "height": size[1]},
                                          reduced_motion="reduce", has_touch=label == "mobile")
            context.set_offline(True)
            if args.local_route:
                def local_file(route):
                    path = (ROOT / unquote(urlparse(route.request.url).path.lstrip("/"))).resolve()
                    if ROOT in path.parents and path.is_file():
                        route.fulfill(path=path)
                    else:
                        route.abort()
                context.route("http://127.0.0.1/**", local_file)
            page = context.new_page()
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto("http://127.0.0.1/index.html" if args.local_route else (ROOT / "index.html").as_uri())
            for edition, count, solution in [("quay", 6, (-4, 4)), ("lantern", 7, (-8, 8))]:
                page.select_option("#edition", edition)
                ink = None
                for phase in (0, 1):
                    if phase:
                        page.click("#shift")
                    assert page.locator("#picture").get_attribute("data-phase") == str(phase)
                    assert page.locator("#total").inner_text() == ""
                    page.click("#count")
                    assert page.locator("#total").inner_text() == f"{count-phase} 位撑伞者"
                    actual = page.locator("#picture [data-source]").evaluate_all("""marks => marks.map(m => [
                      m.dataset.mark, m.tagName, m.getAttribute('fill'), m.getAttribute('stroke'),
                      m.getAttribute('points').split(' ').map(p => {let [x,y]=p.split(',').map(Number);
                      return [Math.round((x-64*Number(m.dataset.slot))*100)/100,y]})
                    ]).sort((a,b)=>a[0].localeCompare(b[0]))""")
                    if ink is None:
                        ink = actual
                    else:
                        assert actual == ink, "a material mark changed"
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.evaluate("scrollTo(0, 0)")
                    page.screenshot(path=str(args.out / f"{label}-{edition}-{phase}.png"), full_page=True)
                    report.append(dict(view=label, edition=edition, phase=phase, material_marks=len(ink)))
                page.click("#trace")
                assert page.locator("#tracePanel").is_visible()
                page.select_option("#origin", "1")
                assert "归入 A 位" in page.locator("#provenance").inner_text()
                page.locator("#tracePanel summary").click()
                assert page.locator("#ledger tr").count() > 1
                page.locator("#tracePanel summary").click()
                page.select_option("#pin", "UB.C.5")
                assert page.locator("#projection [data-pin='UB.C.5']").count() == 2
                assert page.locator("#picture [data-pin='UB.C.5']").count() == 1
                assert [x.get_attribute("data-dest") for x in page.locator("#projection figure").all()] == ["1", "0"]
                page.select_option("#traceView", "slot")
                assert page.locator("#origin").input_value() == "0"
                assert "来自 B 位" in page.locator("#provenance").inner_text()
                page.click("#shift")
                assert page.locator("#origin").input_value() == "1"
                assert page.locator("#pin").input_value() == "UB.C.5"
                page.click("#shift")
                page.select_option("#origin", str(count-1))
                assert page.locator("#pin").is_disabled()
                assert "没有人物笔画" in page.locator("#routeNote").inner_text()
                page.select_option("#traceView", "source")
                page.select_option("#origin", "1")
                lower_id = page.locator("#pin option[value^='LB.']").first.get_attribute("value")
                page.select_option("#pin", lower_id)
                assert [x.get_attribute("data-dest") for x in page.locator("#projection figure").all()] == ["1", "1"]
                assert "位移 0 mm" in page.locator("#routeNote").inner_text()
                page.select_option("#pin", "UB.C.5")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#tracePanel").screenshot(path=str(args.out / f"{label}-{edition}-trace.png"))
                page.click("#solve")
                assert page.locator("#puzzlePanel").is_visible()
                page.click("#check")
                assert "请先" in page.locator("#judgment").inner_text()
                for left in (-8, -4):
                    for right in (4, 8):
                        page.select_option("#left", str(left))
                        page.select_option("#right", str(right))
                        page.click("#check")
                        msg = page.locator("#judgment").inner_text()
                        if (left, right) == solution:
                            assert "两站均接通" in msg
                        else:
                            assert "断开" in msg
                page.click("#solve")
                page.focus("#shift")
                page.keyboard.press("Enter")
                assert page.locator("#picture").get_attribute("data-phase") == "0"
                links=page.locator("#files a").evaluate_all("links=>links.map(a=>a.getAttribute('href'))")
                assert all((ROOT / rel).is_file() for rel in links)
            context.close()
        browser.close()
    assert not errors, errors
    (args.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Passed offline desktop and mobile, two editions × two stops, traces, inverse trials and replay.")


if __name__ == "__main__":
    main()
