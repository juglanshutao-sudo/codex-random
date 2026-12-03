"""Run from project root. Requires Playwright Python and a local Chromium binary."""
import csv
import functools
import io
import json
import os
from pathlib import Path
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def main():
    http = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=http.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{http.server_port}/"
    report = {}
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--disable-dev-shm-usage"])
        for device,width,height in [("desktop",1280,850),("mobile",390,844)]:
            ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=device=="mobile",has_touch=device=="mobile",reduced_motion="reduce",accept_downloads=True)
            page=ctx.new_page()
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.on("requestfailed", lambda req:errors.append(req.url))
            page.goto(url);page.evaluate("document.fonts.ready")
            expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("5.5")
            assert page.evaluate("document.documentElement.scrollWidth")<=width
            page.screenshot(path=OUT/f"v1-{device}.png")
            if device=="desktop":
                servings=page.get_by_role("textbox",name="鲜切双果计划份数");servings.fill("40")
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("9")
                servings.fill("0");expect(page.locator("#export")).to_be_disabled()
                expect(page.get_by_role("alert").first).to_contain_text("整数")
                servings.fill("20");page.locator('[data-step="WM-01"]').select_option('5')
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("10")
                page.locator('[data-step="WM-01"]').select_option('0.5')
                page.locator('#record').focus();page.keyboard.press('Enter')
                page.locator('#yield').fill('0.70');page.locator('#source').fill('教学称量表 T-07')
                page.get_by_role("button",name="保存出成记录").click()
                options=page.locator('[data-match="fruit.0"] option').evaluate_all("(opts)=>opts.map(o=>({v:o.value,t:o.text}))")
                local=next(o['v'] for o in options if 'T-07' in o['t'])
                page.locator('[data-match="fruit.0"]').select_option(local)
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("5")
                page.reload();expect(page.locator('[data-match="fruit.0"]')).to_have_value(local)
                with page.expect_download() as dl:page.locator('#export').click()
                output=Path(dl.value.path()).read_text(encoding='utf-8-sig')
                parsed=list(csv.reader(io.StringIO(output)))
                assert any('教学称量表 T-07' in row and '20/7' in row for row in parsed)
                with page.expect_download() as dl:page.locator('#backup').click()
                backup=Path(dl.value.path()).read_bytes();assert json.loads(backup)['choices']['fruit.0']==local
                page.locator('#file').set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{}'})
                expect(page.locator('#message')).to_contain_text("当前方案保留")
                page.locator('#file').set_input_files(str(ROOT/"examples/lunch.json"))
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("5.5")
                page.locator('#file').set_input_files({"name":"saved.json","mimeType":"application/json","buffer":backup})
                expect(page.locator('[data-match="fruit.0"]')).to_have_value(local)
                page.close();page=ctx.new_page();page.goto(url)
                expect(page.locator('[data-match="fruit.0"]')).to_have_value(local)
                report[device]={'viewport':[width,height],'export_rows':len(parsed),'restored_factor_source':'教学称量表 T-07','tested':['portion validation','pack size','custom yield','reload','reopen','CSV parse','JSON import and invalid rollback','keyboard dialog']}
            else:
                page.get_by_role("link",name="调整菜单 ↓").tap()
                page.locator('[data-dish="fruit"]').tap()
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("2.5")
                page.locator('[data-dish="melon"]').tap();page.locator('[data-dish="egg"]').tap()
                expect(page.locator("#export")).to_be_disabled()
                page.locator('[data-dish="bean"]').tap()
                expect(page.locator('[data-sku="BN-10"] .amount')).to_contain_text("1")
                report[device]={'viewport':[width,height],'tested':['touch menu jump','deselect','empty order','can purchase','no horizontal overflow']}
            ctx.close()
        browser.close()
    http.shutdown()
    assert not errors,errors
    report['page_errors_or_failed_requests']=errors
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
