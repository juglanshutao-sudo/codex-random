"""从项目根运行；用系统 Chromium + Playwright 复核文件导入和导出。"""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import io
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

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
        page.screenshot(path=OUT/(label+".png"), animations="disabled")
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
        assert not errors,errors
        records.append(dict(viewport=[width,height],scenario_mm=.08,flagged=8,export_rows=57,unsupported_line=3,keyboard_reload=True,errors=errors))
        page.close()
    browser.close()
    server.shutdown()
print(json.dumps(records,ensure_ascii=False,indent=2))
