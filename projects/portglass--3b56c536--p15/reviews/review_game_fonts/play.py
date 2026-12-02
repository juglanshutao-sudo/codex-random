from pathlib import Path
import json, re, os, shutil, threading, functools, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright, expect
out=Path(__file__).parent
models=json.loads((out/'oracle.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    print('Chromium',browser.version)
    errors=[]
    for mobile in (False,True):
        ctx=browser.new_context(viewport={'width':320 if mobile else 1160,'height':820},is_mobile=mobile,has_touch=mobile,device_scale_factor=1)
        page=ctx.new_page()
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(url)
        def act(selector):
            obj=page.locator(selector)
            if mobile: obj.tap()
            else:
                obj.focus();page.keyboard.press('Space')
        expect(page.locator('#reading')).to_have_text('Ready to probe')
        act('#help');expect(page.locator('#rules')).to_be_visible();page.keyboard.press('Escape')
        for idx in ([0,1,2,3] if not mobile else [2,3]):
            plan=models[idx]
            page.select_option('#level',str(idx))
            act('#submit')
            expect(page.locator('#feedback')).to_contain_text('every lettered socket')
            for i,m in enumerate(plan['play']):
                act('#hint')
                expect(page.locator('#advice')).to_contain_text('Try port %02d.'%(m['port']+1))
                assert ('at most %s '%m['worst']) in page.locator('#advice').inner_text()
                act('#p'+str(m['port']))
                expect(page.locator('#count')).to_have_text('%02d'%m['count'])
                if i == 0:
                    act('#p'+str(m['exit']));expect(page.locator('#pairs')).to_have_text('1 PAIR');expect(page.locator('#feedback')).to_contain_text('already in the log')
                    page.reload();expect(page.locator('#count')).to_have_text('%02d'%m['count'])
            if idx==3: expect(page.locator('#insight')).to_contain_text('Optical ambiguity')
            answer=plan['solutions'][0]
            wrong=plan['alt']
            def turn(src,dst):
                vals=['?','/',chr(92)]
                for j,(a,b) in enumerate(zip(src,dst)):
                    for _ in range((vals.index(b)-vals.index(a))%3): act('#s'+str(j))
            turn('?'*len(wrong),wrong);act('#submit');expect(page.locator('#feedback')).to_contain_text('recorded exit')
            turn(wrong,answer);act('#submit')
            expect(page.locator('#feedback')).to_contain_text('Equivalent layout' if idx==3 else 'Layout confirmed')
            page.reload();expect(page.locator('#drafthelp')).to_contain_text('Chamber solved')
            if mobile:
                measurements=page.locator('button.port').evaluate_all("(els)=>Object.fromEntries(els.map(e=>[e.id,[e.getBoundingClientRect().width,e.getBoundingClientRect().height]]))")
                min_width=min(x[0] for x in measurements.values());min_height=min(x[1] for x in measurements.values())
                assert min_width>0 and min_height>0
                assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
                print('  320px viewport min port width/height',min_width,min_height)
            if idx==3:
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=out/('mobile-live.png' if mobile else 'desktop-live.png'),full_page=True)
            act('#submit');expect(page.locator('#level')).to_have_value(str((idx+1)%4))
            print('mobile touch' if mobile else 'keyboard',idx+1,'solved / persisted / advanced',len(plan['play']),'probes',repr(answer))
        page.select_option('#level','3');act('#reset')
        page.get_by_role('button',name='Keep playing').click();expect(page.locator('#drafthelp')).to_contain_text('Chamber solved')
        act('#reset');page.get_by_role('button',name='Restart',exact=True).click()
        expect(page.locator('#count')).to_have_text('16')
        ctx.close()
    assert not errors,errors
    print('No page errors. Cancel/restart passed in both contexts.')
    browser.close()
server.shutdown()
