"""Exercise the local workbench and reopen the downloaded report. Serve only the project directory on loopback."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT)) as http, sync_playwright() as pw, TemporaryDirectory() as tmp:
    Thread(target=http.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1365,"height":920}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{http.server_port}/index.html")
    page.wait_for_selector("#plot svg")
    page.screenshot(path=OUT / "desktop.png", full_page=True)
    assert len(page.locator(".passing").all()) == 7
    assert page.locator(".passing").nth(3).inner_text() == "60.13"
    print("Reference: 7 sieve rows rendered; D50 =",page.locator("button.chosen span").inner_text(),"mm")
    page.get_by_label("载入参考样表").select_option("2")
    assert "1–2" == page.locator("button.chosen span").inner_text()
    page.get_by_role("button",name="D10 < 0.5 mm").click()
    assert "小于最小筛孔" in page.locator("#trace").inner_text()
    page.get_by_label("查询分位").fill("35")
    assert page.locator(".chosen span").inner_text() == "0.7071"
    page.get_by_label("底盘净质量 g").fill("21")
    assert "超差" in page.locator("#audit b").inner_text()
    assert page.locator(".chosen span").inner_text() == "暂缓"
    page.get_by_label("底盘净质量 g").fill("20")
    page.get_by_role("button",name="添加筛层").click()
    assert page.locator("#save").is_disabled() and not page.locator("#plot svg").count()
    page.get_by_label("第 5 层孔径 mm").fill("0.25")
    page.get_by_label("第 5 层留存 g").fill("0")
    assert page.locator("#save").is_enabled()
    page.get_by_role("button",name="删除第 5 层").click()
    page.locator("#name").fill("核查 sample")
    with page.expect_download() as dl:
        page.get_by_role("button",name="导出报告").click()
    path = Path(tmp) / "download.sieve.json"
    dl.value.save_as(path)
    saved = json.loads(path.read_text())
    assert saved["input"]["name"] == "核查 sample" and saved["result"]["status"] == "within_tolerance"
    assert abs(next(q["mm"] for q in saved["result"]["percentiles"] if q["percent"]==35) - 0.5**0.5) < 1e-10
    page.reload()
    page.locator("#file").set_input_files(path)
    page.wait_for_selector("#notice:has-text('已导入')")
    assert page.locator("#name").input_value() == "核查 sample" and page.locator(".chosen span").inner_text() == "0.7071"
    print("Plateau and censoring, QA withholding, add/delete, invalidation, JSON download and reload: verified")
    page.set_viewport_size({"width":390,"height":844})
    page.get_by_label("载入参考样表").select_option("1")
    page.wait_for_timeout(100)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator(".chosen span").inner_text() == "< 0.075"
    page.screenshot(path=OUT / "mobile.png", full_page=True)
    assert not errors, errors
    print("390px mobile: no page overflow; median censored below 0.075 mm; page exceptions:",len(errors))
    browser.close()
