"""从项目根运行；用系统 Chromium + Playwright 复核文件导入和导出。"""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import io
import json
import shutil
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT))) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    records = []
    for width, height, label in [(1360, 880, "desktop"), (390, 844, "mobile")]:
        page = browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        errors = []
        page.on("pageerror",lambda err: errors.append(str(err)))
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
        assert page.locator("#count").inner_text()=="23"
        page.get_by_role("button", name="0.08 mm").click()
        assert page.locator("#count").inner_text()=="8"
        page.locator("#next").click()
        assert "J1" in page.locator("#selected").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as capture:
            page.locator("#download").click()
        data=Path(capture.value.path()).read_text(encoding="utf-8-sig")
        csv_rows=list(csv.DictReader(io.StringIO(data)))
        assert len(csv_rows)==57 and sum(bool(row["reason"]) for row in csv_rows)==8
        assert any(":" in row["web_neighbors_id:gap_mm"] for row in csv_rows)
        page.locator('#plot [data-n="1"]').click()
        assert not page.locator("#only").is_checked()
        assert page.locator('#rows tr[data-active="true"] button').inner_text() == "F001"
        page.locator("#prev").click()
        assert page.locator('#rows tr[data-active="true"] button').inner_text() == "F057"
        page.locator("#next").click()
        assert page.locator("#selected").inner_text().startswith("F001")
        page.locator("#only").check()
        assert page.locator('#rows tr[data-active="true"] button').inner_text() == "F044"
        assert "0.09848485" in page.locator("#bound").inner_text()
        assert page.locator("#limits option").count()==15
        assert "源行 66" in page.locator("#limits option").first.inner_text()
        assert "6 对薄桥" in page.locator("#fixed").inner_text()
        page.locator("#limits").select_option("43")
        page.locator("#locate").click()
        assert page.locator("#selected").inner_text()=="F043 · U2"
        assert "80" in page.locator("#detail").inner_text()
        page.get_by_role("button", name="0.12 mm").click()
        page.locator("#use-candidate").click()
        assert page.get_by_role("button", name="0.08 mm").get_attribute("aria-pressed")=="true"
        page.locator("#locate").click()
        assert page.locator('#rows [data-active="true"] button').inner_text()=="F043"
        page.locator("#web-details summary").click()
        expect(page.locator("#fixed-pairs li")).to_have_count(6)
        page.locator(".inverse").evaluate("(el) => window.scrollTo(0, Math.max(0, el.offsetTop-(innerWidth<500?24:285)))")
        page.screenshot(path=OUT/("v3-"+label+".png"), animations="disabled")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert csv_rows[28]["layer_limit_state"]=="bounded"
        assert abs(float(csv_rows[28]["release_max_mm"]) - 0.26 / 4 / 0.66) < 1e-12
        page.locator("#settings").click()
        page.locator("[name=thicknesses]").fill("0.25,0.25")
        page.get_by_role("button",name="应用并重算").click()
        assert page.locator("#paramerror").inner_text()
        page.locator("[name=thicknesses]").fill("0.25")
        page.get_by_role("button",name="应用并重算").click()
        assert page.locator("#scenarios button").count()==1
        page.locator("#file").set_input_files(ROOT/"examples/unsupported-macro.gbr")
        page.locator("#alert").wait_for()
        assert not page.locator("#results").is_visible() and "第 3 行" in page.locator("#alert").inner_text()
        page.locator("#file").set_input_files(ROOT/"examples/equivalent-inch.gbr")
        page.locator("#results").wait_for()
        assert "输入 in" in page.locator("#meta").inner_text()
        page.locator("#demo").focus();page.keyboard.press("Enter")
        assert page.locator("#filename").inner_text()=="coupon-F_Paste.gbr"
        page.locator("#file").set_input_files(ROOT/"examples/critical-window.gbr")
        page.locator("#settings").click()
        page.locator("[name=thicknesses]").fill("0.129999,0.13,0.130001")
        page.locator("[name=area]").fill("0.5")
        page.locator("[name=aspect]").fill("2")
        page.get_by_role("button",name="应用并重算").click()
        assert "0.13 mm" in page.locator("#bound").inner_text()
        assert "F003 · 源行 12 · 宽厚比" in page.locator("#limits option").inner_text()
        page.get_by_role("button",name="0.130001 mm",exact=True).click()
        assert page.locator("#count").inner_text()=="3"
        page.locator("#use-candidate").click()
        assert page.locator("#count").inner_text()=="2"
        assert "1 对薄桥" in page.locator("#fixed").inner_text()
        assert not errors,errors
        records.append(dict(viewport=[width,height],scenario_mm=.08,flagged=8,export_rows=57,unsupported_line=3,keyboard_reload=True,coupon_blockers=15,located_flash="F043",located_source_line=80,compared_limits_mm=[.13,.130001],critical_counts=[2,3],fixed_pairs=1,errors=errors))
        page.close()
    browser.close()
    server.shutdown()
print(json.dumps(records,ensure_ascii=False,indent=2))
