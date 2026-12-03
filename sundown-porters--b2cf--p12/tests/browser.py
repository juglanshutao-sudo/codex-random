"""Run against a local HTTP server. Pass --evidence DIR to retain actual captures."""
import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:8712')
parser.add_argument('--evidence',type=Path)
args=parser.parse_args()
evidence=args.evidence
if evidence:
    evidence.mkdir(parents=True,exist_ok=True)
routes=json.loads((ROOT/'evidence/solutions.json').read_text())
keys={'U':'ArrowUp','R':'ArrowRight','D':'ArrowDown','L':'ArrowLeft','W':'Space'}
receipt=[]
errors=[]
def shot(page,name):
    if evidence: page.screenshot(path=evidence/(name+'.png'),animations='disabled')
def check(page,sel,fragment):
    assert fragment in page.locator(sel).inner_text(), (sel,fragment,page.locator(sel).inner_text())
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for mobile in [False,True]:
        size={'width':390,'height':844} if mobile else {'width':1360,'height':850}
        context=browser.new_context(viewport=size,has_touch=mobile,is_mobile=mobile,locale='zh-CN')
        page=context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(args.url)
        page.wait_for_function("document.querySelector('#yardName').textContent === '门廊初照'")
        page.evaluate("document.fonts.ready")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        shot(page,'mobile' if mobile else 'desktop')
        if mobile:
            page.locator('[data-act=R]').tap()
            check(page,'#beat','01')
            page.reload()
            check(page,'#beat','01')
            page.locator('#undo').tap()
            check(page,'#beat','00')
            page.locator('#rulesBtn').tap()
            assert page.locator('dialog#rules').is_visible()
            page.locator('#rules .close').tap()
            page.locator('#yards').select_option('3')
            page.locator('[data-act=W]').tap()
            page.locator('[data-act=D]').tap()
            shot(page,'mobile-transfer')
            receipt.append({'viewport':size,'actions':['tap move','reload','undo','open handbook','select court 4','wait','enter exposure overlap'],'overflow':False})
        else:
            page.keyboard.press('ArrowUp')
            check(page,'#message','曝光')
            check(page,'#message','本拍曝光')
            page.locator('#message button').click()
            check(page,'#beat','00')
            for a in 'RRD': page.keyboard.press(keys[a])
            check(page,'#message','下拍曝光')
            shot(page,'exposure')
            page.reload()
            check(page,'#message','下拍曝光')
            page.locator('#message button').click()
            check(page,'#beat','02')
            page.locator('#restart').click()
            page.locator('#hint').click()
            check(page,'#message','右')
            page.locator('[data-view=next]').click()
            assert page.locator('[data-view=next]').get_attribute('aria-pressed')=='true'
            page.locator('[data-view=both]').click()
            page.keyboard.press('ArrowRight')
            check(page,'#beat','01')
            page.reload()
            check(page,'#beat','01')
            page.locator('#restart').click()
            check(page,'#beat','00')
            for i,route in enumerate(routes):
                page.locator('#yards').select_option(str(i))
                page.locator('#scene').focus()
                for a in route['path']:
                    page.keyboard.press(keys[a])
                check(page,'#message','已送达')
                check(page,'#count',f'{i+1:02d} / 06')
            page.reload()
            check(page,'#message','已送达')
            page.locator('#logBtn').click()
            check(page,'#frameText','送达')
            page.locator('#back').click()
            check(page,'#frame','20 / 21')
            page.locator('#forth').click()
            with page.expect_download() as event:
                page.locator('#download').click()
            with TemporaryDirectory() as tmp:
                f=Path(tmp)/'route.json';event.value.save_as(f)
                data=json.loads(f.read_text());assert data['actions']==routes[-1]['path'] and data['ending']=='won'
                if evidence:(evidence/'final-dispatch.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
            shot(page,'replay')
            receipt.append({'viewport':size,'actions':['current- and next-phase exposure','reload failed position','undo','hint','shadow layer swap','reload','restart','keyboard solve all 6','reload completion','replay backward & forward','download and verify action sheet'],'wins':6,'overflow':False})
        context.close()
    browser.close()
assert not errors,errors
result=json.dumps({'browser':'Chromium / Playwright','runs':receipt,'pageErrors':errors},indent=2,ensure_ascii=False)
if evidence:(evidence/'browser.json').write_text(result+'\n')
print(result)
