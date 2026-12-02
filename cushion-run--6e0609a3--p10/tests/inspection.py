"""Use public controls to examine a contact and resume a round."""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'evidence/v3'
OUT.mkdir(exist_ok=True)
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:3610'
STATE = "localStorage.getItem('cushion-run.edition-1')"

def load(page,level,shots):
    page.locator('#file').set_input_files({
        'name':'exam.json','mimeType':'application/json',
        'buffer':json.dumps({'format':'cushion-run/1','level':level,'shots':shots}).encode()
    })
    expect(page.locator('#inspect')).to_be_visible()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for mobile in [False,True]:
        context=browser.new_context(viewport={'width':390 if mobile else 1280,'height':844 if mobile else 900},
                                    has_touch=mobile,is_mobile=mobile,device_scale_factor=1,reduced_motion='reduce')
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(URL)
        page.locator('summary').click()
        load(page,1,[{'angle':36,'power':65}])
        stored=page.evaluate(STATE)
        def press(id):
            control=page.locator('#'+id)
            if mobile:control.tap()
            else:control.click()
        press('inspect-log')
        expect(page.locator('#trace-prev')).to_be_disabled()
        press('trace-next')
        expect(page.locator('#trace-event')).to_have_text('命中 1 号靶')
        press('trace-next')
        expect(page.locator('#trace-event')).to_have_text('碰上库')
        expect(page.locator('#trace-counts')).to_have_text('本杆碰库 1 次　已命中 1 / 2 靶')
        assert abs(page.locator('#contact-pin g').evaluate('g=>g.transform.baseVal.getItem(0).matrix.f')-11)<1e-5
        assert page.locator('#leave-inspect').bounding_box()['y'] >= 0
        page.screenshot(path=OUT/('inspection-mobile.png' if mobile else 'inspection-desktop.png'))
        page.locator('#trace-range').press('End')
        expect(page.locator('#trace-next')).to_be_disabled()
        expect(page.locator('#trace-event')).to_have_text('清台成功')
        press('trace-prev');expect(page.locator('#trace-event')).to_have_text('命中 2 号靶')
        page.locator('#trace-range').press('Home')
        if mobile:press('leave-inspect')
        else:page.keyboard.press('Escape')
        expect(page.locator('#result-title')).to_contain_text('清台成功')
        assert page.evaluate(STATE)==stored
        with page.expect_download() as download:
            press('export')
        exported=Path(download.value.path()).read_bytes()
        assert json.loads(exported)=={'format':'cushion-run/1','level':1,'shots':[{'angle':36,'power':65}]}
        press('reset')
        page.locator('#file').set_input_files({'name':'reimport.json','mimeType':'application/json','buffer':exported})
        expect(page.locator('#result-title')).to_contain_text('清台成功')
        load(page,2,[{'angle':0,'power':22}])
        expect(page.locator('#remaining')).to_have_text('2')
        press('inspect')
        page.locator('#trace-range').press('End')
        expect(page.locator('#trace-event')).to_have_text('白球停稳')
        press('leave-inspect')
        expect(page.locator('#shoot')).to_be_enabled()
        press('shoot')
        expect(page.locator('#remaining')).to_have_text('1')
        assert not errors,errors
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        context.close()
    browser.close()
    print('桌面与手机实测逐点、首末跳转、退回原局、存档一致、下载及重导、未完成局续杆。')
