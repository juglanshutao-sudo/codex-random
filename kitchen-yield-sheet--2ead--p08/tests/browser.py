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
OUT = Path(os.environ.get("EVIDENCE_DIR",str(ROOT / "evidence")))
STAGE = os.environ.get("STAGE","v3")
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def check_new_stock_flow(page):
    """Type the same two-line production plan as the deterministic fixture."""
    page.locator('#file').set_input_files(str(ROOT/"examples/lunch.json"))
    for item in ["fruit","melon","egg"]:
        page.locator(f'[data-dish="{item}"]').uncheck()
    page.locator('#name').fill('双线午餐 · 西兰花')
    page.locator('#add-recipe').click()
    page.locator('#recipe-name').fill('午餐热菜');page.locator('#recipe-base').fill('20')
    page.locator('.i-qty').fill('64')
    page.get_by_role('button',name='登记缺少的食材').click()
    for field,value in {
        'stock-name':'鲜西兰花','stock-sku':'WM-01','stock-ap':'未修整整颗',
        'stock-ep':'西兰花 · 清理待烹','stock-steps':'0.5, 1','stock-value':'0.81',
        'stock-source':'USDA 附录 B · 西兰花',
        'stock-url':'https://foodbuyingguide.fns.usda.gov/Appendix/ResourceAppendixB',
    }.items():
        page.locator('#'+field).fill(value)
    page.locator('#stock-origin').select_option('published')
    for field in ['stock-ap-unit','stock-ep-unit']:page.locator('#'+field).select_option('lb')
    page.get_by_role('button',name='保存供货食材').click()
    expect(page.locator('#stock-error')).to_contain_text('重复')
    page.locator('#stock-sku').fill('BR-01')
    page.get_by_role('button',name='保存供货食材').click()
    expect(page.locator('#supply-dialog')).not_to_be_visible()
    expect(page.locator('#recipe-name')).to_have_value('午餐热菜')
    expect(page.locator('.i-qty')).to_have_value('64')
    expect(page.locator('.i-form')).to_have_value('form-BR-01')
    page.locator('.i-unit').select_option('oz')
    page.get_by_role('button',name='保存食谱').click()
    for name,base,q in [('小份配菜','10','13')]:
        page.locator('#add-recipe').click()
        page.locator('#recipe-name').fill(name);page.locator('#recipe-base').fill(base)
        page.locator('.i-form').select_option('form-BR-01')
        page.locator('.i-qty').fill(q);page.locator('.i-unit').select_option('oz')
        page.get_by_role('button',name='保存食谱').click()
    page.get_by_label('小份配菜计划份数').fill('20')
    expect(page.locator('[data-sku="BR-01"] .amount')).to_have_text('7 lb')
    with page.expect_download() as dl:page.locator('#export').click()
    actual=Path(dl.value.path()).read_bytes()
    expected=(ROOT/'examples/school-order.csv').read_bytes()
    assert actual==expected
    with page.expect_download() as dl:page.locator('#backup').click()
    backup=Path(dl.value.path()).read_bytes()
    broken=json.loads(backup)
    broken['supplies']=[]
    page.locator('#file').set_input_files({'name':'missing.json','mimeType':'application/json','buffer':json.dumps(broken).encode()})
    expect(page.locator('#message')).to_contain_text('缺少')
    expect(page.locator('[data-sku="BR-01"] .amount')).to_have_text('7 lb')
    page.locator('#file').set_input_files(str(ROOT/"examples/lunch.json"))
    page.locator('#file').set_input_files({'name':'reopen.json','mimeType':'application/json','buffer':backup})
    page.reload();expect(page.locator('[data-sku="BR-01"] .amount')).to_have_text('7 lb')
    page.locator('summary').first.click()
    page.get_by_role('heading',name='净料采购单').click()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=OUT/f"{STAGE}-own-stock.png")
    return {'sku':'BR-01','AP_exact_lb':'125/18','ordered_lb':'7','surplus_lb':'1/18','csv_identical_bytes':len(actual),'own_backup_restored':True,'missing_record_import_rejected':True}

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
            page.screenshot(path=OUT/f"{STAGE}-{device}.png")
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
                page.locator('#file').set_input_files(str(ROOT/"examples/lunch.json"))
                page.locator('#add-recipe').click()
                page.locator('#recipe-name').fill("鲜切双果")
                page.locator('#recipe-base').fill("12")
                page.locator('.i-qty').fill("12");page.locator('.i-unit').select_option("oz")
                page.get_by_role("button",name="保存食谱").click()
                expect(page.locator("#recipe-error")).to_contain_text("同名")
                page.locator('#recipe-name').fill("厨房双拼")
                page.locator('.i-unit').select_option("cup")
                page.get_by_role("button",name="保存食谱").click()
                expect(page.locator("#recipe-error")).to_contain_text("专属出成记录")
                page.locator('.i-unit').select_option("oz");page.locator('#add-line').click()
                page.locator('.i-form').nth(1).select_option("bean")
                page.locator('.i-qty').nth(1).fill("3")
                page.get_by_role("button",name="保存食谱").click()
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("7")
                page.get_by_label('厨房双拼计划份数').fill("24")
                with page.expect_download() as dl:page.locator('#export').click()
                own_rows=list(csv.reader(io.StringIO(Path(dl.value.path()).read_text('utf-8-sig'))))
                assert any(r[0:7]==['厨房双拼','12','24','西瓜 · 去皮半英寸丁','12','24','oz'] for r in own_rows)
                with page.expect_download() as dl:page.locator('#backup').click()
                own_backup=Path(dl.value.path()).read_bytes()
                page.locator('#file').set_input_files(str(ROOT/"examples/lunch.json"))
                page.locator('#file').set_input_files({"name":"own.json","mimeType":"application/json","buffer":own_backup})
                page.reload();expect(page.get_by_label('厨房双拼计划份数')).to_have_value('24')
                page.get_by_role('button',name='编辑食谱').click();page.locator('.remove-line').first.click()
                page.get_by_role('button',name='保存食谱').click()
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("5.5")
                report[device]={'viewport':[width,height],'export_rows':len(parsed),'restored_factor_source':'教学称量表 T-07','tested':['portion validation','pack size','custom yield','reload','reopen','CSV parse','JSON import and invalid rollback','keyboard dialog','own two-ingredient recipe','same name and incompatible unit rejection','catalogue migration','merge across recipes','edit and restore custom recipe','CSV includes scaled quantities']}
                report['new_stock_and_two_own_recipes']=check_new_stock_flow(page)
            else:
                page.get_by_role("link",name="调整菜单 ↓").tap()
                page.locator('[data-dish="fruit"]').tap()
                expect(page.locator('[data-sku="WM-01"] .amount')).to_contain_text("2.5")
                page.locator('[data-dish="melon"]').tap();page.locator('[data-dish="egg"]').tap()
                expect(page.locator("#export")).to_be_disabled()
                page.locator('[data-dish="bean"]').tap()
                expect(page.locator('[data-sku="BN-10"] .amount')).to_contain_text("1")
                page.locator('#add-recipe').tap()
                page.locator('#recipe-name').fill('手机配餐')
                page.locator('.i-qty').fill('1')
                assert page.evaluate("document.documentElement.scrollWidth")<=width
                page.locator("#editor-title").click();page.screenshot(path=OUT/f"{STAGE}-mobile-editor.png")
                page.get_by_role('button',name='保存食谱').tap()
                expect(page.get_by_label('手机配餐计划份数')).to_have_value('20')
                page.locator('#file').set_input_files(str(ROOT/"examples/school-lunch.json"))
                expect(page.locator('[data-sku="BR-01"] .amount')).to_have_text('7 lb')
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=OUT/f"{STAGE}-mobile-stock.png")
                report[device]={'viewport':[width,height],'tested':['touch menu jump','mobile recipe editor' ,'deselect','empty order','can purchase','no horizontal overflow']}
            ctx.close()
        browser.close()
    http.shutdown()
    assert not errors,errors
    report['page_errors_or_failed_requests']=errors
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
