"""Exercise both the HTTP navigation and the standalone file without network requests."""
import argparse
import json
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright, expect

p=argparse.ArgumentParser()
p.add_argument('url')
p.add_argument('out',type=Path)
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
    for mobile in (False,True):
        viewport={'width':390 if mobile else 1320,'height':844 if mobile else 980}
        page=browser.new_page(viewport=viewport,has_touch=mobile,is_mobile=mobile)
        errors=[]
        page.on('pageerror',lambda err: errors.append(str(err)))
        if mobile:
            remote=[]
            page.on('request',lambda req: remote.append(req.url) if req.url.startswith(('http:','https:')) else None)
            page.context.set_offline(True)
            page.set_content((root/'static/order-study.html').read_text(encoding='utf-8'))
        else:
            page.goto(args.url)
            page.get_by_role('link',name='比较穿边次序').click()
        expect(page.locator('#time')).to_have_text('2')
        for speed,times in [(1,['2','1/2','1']),(2,['1','1/4','1/2'])]:
            page.locator(f'[data-speed="{speed}"]').click()
            for i,(word,t) in enumerate(zip(['R → U','R、U 同时','U → R'],times)):
                page.locator(f'[data-point="{i}"]').click()
                expect(page.locator('#time')).to_have_text(t)
                expect(page.locator('#study-rows tr.active')).to_contain_text(word)
                expect(page.locator('#proof')).to_contain_text('亏格 2')
                if i==1:
                    assert page.locator('#next').is_disabled()
                    expect(page.locator('#why')).to_contain_text('NE')
                else:
                    assert page.locator('.arrival').count()==1
                    page.locator('#next').click()
                    expect(page.locator('#step-count')).to_contain_text('2 /')
        page.locator('[data-speed="1"]').click()
        page.locator('[data-point="0"]').click()
        with page.expect_download() as down:
            page.locator('#study-save').click()
        cert=json.loads(down.value.path().read_text())
        assert cert['time']=='2' and cert['word']==['R','U']
        page.locator('header a[href="#log"]').click()
        page.locator('#rows tr:nth-child(2) button').click()
        box=page.locator('#tiles').bounding_box()
        step=page.locator('#step-count').bounding_box()
        assert box['y']>=0 and step['y']+step['height']<=viewport['height'],(box,step)
        page.locator('[data-point="2"]').click()
        page.evaluate('window.scrollTo({top:0,behavior:"instant"})')
        page.screenshot(path=args.out/('study-mobile.png' if mobile else 'study-desktop.png'),
                        full_page=mobile)
        assert not errors
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        if mobile: assert not remote,remote
        print('PASS', 'offline HTML bytes, touch 390×844 (0 network requests)' if mobile else 'HTTP desktop 1320×980',
              'six states, crossing words, topology, replay in view, download')
        page.close()
    print('Chromium',browser.version)
    browser.close()
