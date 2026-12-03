"""Browser acceptance. Set CHROMIUM to use another local Chromium binary."""
import csv
import functools
import http.server
import json
import os
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run():
    handler=functools.partial(Quiet,directory=str(ROOT))
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server, tempfile.TemporaryDirectory() as scratch:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/index.html"
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--disable-dev-shm-usage"])
            for mobile in (False,True):
                width,height=(390,844) if mobile else (1280,800)
                ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=mobile,has_touch=mobile,reduced_motion="reduce")
                p=ctx.new_page()
                errors=[]
                p.on("pageerror",lambda error:errors.append(str(error)))
                p.goto(url);p.evaluate("document.fonts.ready")
                assert p.locator("#kgf").inner_text()=="108.75"
                assert p.locator("#delta").inner_text()=="+33.75"
                assert p.locator("#rows tr").count()==16
                assert p.evaluate("document.documentElement.scrollWidth")<=width
                snap="v3-mobile.png" if mobile else "v3-desktop.png"
                p.screenshot(path=EVIDENCE/snap)
                if mobile:
                    assert p.locator("#raw").bounding_box()["y"]<height-45
                    p.locator("#mapMode").tap()
                    p.locator('[data-pos="7"]').tap()
                    assert "07" in p.locator("#selected").inner_text()
                    assert p.evaluate("document.activeElement.id")=="raw"
                    p.locator("#advance").check()
                    p.locator("#raw").fill("17");p.locator("#raw").press("Enter")
                    assert "08" in p.locator("#selected").inner_text()
                    assert p.evaluate("document.activeElement.id")=="raw"
                    p.locator("#advance").uncheck()
                else:
                    p.locator("#next").focus();p.keyboard.press("Enter")
                    assert "05" in p.locator("#selected").inner_text()
                if mobile:p.locator("#mapMode").tap()
                p.locator("#after").select_option("0")
                p.locator("#wheelLens").select_option("target")
                assert p.locator('[data-pos="4"]').get_attribute("data-band")=="outside"
                assert p.locator('[data-pos="1"]').get_attribute("data-band")=="unset"
                assert "低于参考带" in p.locator('[data-pos="4"]').get_attribute("aria-label")
                p.locator("#wheelLens").select_option("side")
                assert p.locator('[data-pos="4"]').get_attribute("data-band")=="outside"
                if mobile:
                    p.locator("#toast").wait_for(state="hidden")
                    p.locator(".dial").screenshot(path=EVIDENCE/"v3-wheel.png")
                    p.locator("#enterMode").tap()
                p.locator("#after").select_option("1")
                p.locator("#add").click();p.locator("#nameField").fill("回弹检查");p.locator("#confirm").click()
                assert "本轮缺读" in p.locator("#compareNote").inner_text()
                p.locator("#paste").click();p.locator("#csvText").fill("pos,raw\n1,17\n2,24.5\n4,24\n4,26\n6,42")
                p.locator("#confirm").click()
                rows=p.locator("#rows tr")
                assert "本轮重号" in rows.nth(3).inner_text() and "本轮超量程" in rows.nth(5).inner_text()
                rows.nth(3).get_by_role("button").click();p.locator("#raw").fill("24")
                p.locator("#reading button").click();assert p.locator("#kgf").inner_text()=="110"
                p.reload();assert "04" in p.locator("#selected").inner_text() and p.locator("#kgf").inner_text()=="110"
                p.locator("#config").click();p.locator("#rightTarget").fill("100");p.locator("#confirm").click()
                with p.expect_download() as data:p.locator("#export").click()
                dest=Path(scratch)/"readings.csv";data.value.save_as(dest)
                report=list(csv.DictReader(dest.open(encoding="utf-8-sig")))
                assert len(report)==16 and report[3]["偏离目标%"]=="10" and report[3]["变化kgf"]=="1.25"
                with p.expect_download() as work:p.locator("#save").click()
                dest=Path(scratch)/"saved.json";work.value.save_as(dest)
                saved=json.loads(dest.read_text());assert len(saved["passes"])==3
                p.locator("#new").click();p.locator("#wn").fill("备用轮");p.locator("#confirm").click()
                assert p.locator("#rows tr").count()==32
                p.locator("#file").set_input_files(str(dest));p.wait_for_function("document.querySelector('#rows').children.length===16")
                assert p.locator("#after option:checked").inner_text()=="回弹检查"
                p.locator("#file").set_input_files(str(ROOT / "examples/partial-pair.json"))
                p.wait_for_function("document.querySelector('#rows').children.length===8")
                pair_text=p.locator("#paired").inner_text()
                assert "2/4 根" in pair_text and "无共同有效孔位" in pair_text
                with p.expect_download() as partial:p.locator("#save").click()
                partial_path=Path(scratch)/"pair.json";partial.value.save_as(partial_path)
                p.locator("#file").set_input_files(str(ROOT / "examples/training.json"))
                p.wait_for_function("document.querySelector('#rows').children.length===16")
                p.locator("#file").set_input_files(str(partial_path))
                p.wait_for_function("document.querySelector('#rows').children.length===8")
                assert p.locator("#paired").inner_text()==pair_text
                with p.expect_download() as partial_csv:p.locator("#export").click()
                csv_path=Path(scratch)/"partial.csv";partial_csv.value.save_as(csv_path)
                paired_report=list(csv.DictReader(csv_path.open(encoding="utf-8-sig")))
                assert paired_report[0]["配对有效根数"]=="2" and paired_report[0]["本侧总根数"]=="4" and paired_report[0]["配对平均变化kgf"]=="0"
                assert paired_report[1]["配对平均变化kgf"]=="" and paired_report[1]["配对排除原因"]=="无共同有效孔位"
                p.locator("#before").select_option("1");p.locator("#after").select_option("0")
                p.locator("#rows tr").nth(4).get_by_role("button").click()
                with p.expect_download() as reversed_job:p.locator("#save").click()
                reversed_path=Path(scratch)/"reversed.json";reversed_job.value.save_as(reversed_path)
                p.locator("#file").set_input_files(str(ROOT / "examples/training.json"))
                p.wait_for_function("document.querySelector('#rows').children.length===16")
                p.locator("#file").set_input_files(str(reversed_path))
                p.wait_for_function("document.querySelector('#rows').children.length===8")
                assert p.locator("#before").input_value()=="1" and p.locator("#after").input_value()=="0" and "05" in p.locator("#selected").inner_text()
                if not mobile:
                    p.locator("#toast").wait_for(state="hidden")
                    p.locator(".summary").screenshot(path=EVIDENCE/"v3-paired.png")
                assert not errors,errors
                print(f"{width}x{height}: sample → new round → CSV → resolve duplicate → persist → targets → export → new wheel → reopen → incomplete-pair file roundtrip → paired CSV → saved reversed view+position: PASS; page errors={errors}; {snap}")
                ctx.close()
            browser.close()
        server.shutdown()
if __name__=="__main__": run()
