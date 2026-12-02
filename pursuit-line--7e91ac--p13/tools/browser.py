"""Play the real game and collect desktop / small-screen evidence."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root/'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=str(root)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    report={}
    record=json.loads((evidence/'club-run.json').read_text())
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for name,w,h in [('desktop',1320,900),('mobile',390,844)]:
            page=browser.new_page(viewport={'width':w,'height':h},is_mobile=name=='mobile',has_touch=name=='mobile',reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda err: errors.append(str(err)))
            page.goto(url)
            for i,a in enumerate(record['actions']):
                page.locator('[data-pace="'+a['pace']+'"]').click()
                if a['rotate']: page.locator('#rotate').check()
                if name=='mobile': page.locator('#ride').tap()
                else: page.locator('#ride').focus(); page.keyboard.press('Enter')
                if i==5:
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=evidence/(name+'.png'),full_page=name=='mobile')
            assert page.locator('#result').inner_text()=='本队获胜'
            assert page.locator('#time').inner_text()=='4:10.894'
            page.locator('#watch').click()
            page.locator('#next').click()
            assert page.locator('#scrubval').inner_text()=='1 / 16'
            page.locator('#scrub').focus();page.keyboard.press('End')
            assert page.locator('#scrubval').inner_text()=='16 / 16'
            page.locator('#back').click()
            page.reload();page.locator('#saved').click()
            page.locator('#scrub').focus();page.keyboard.press('End')
            assert page.locator('#time').inner_text()=='4:10.894'
            page.locator('#back').click();page.locator('#course').select_option('final');page.locator('#reset').click()
            for _ in range(9):
                page.locator('[data-pace="drive"]').click();page.locator('#ride').click()
            assert page.locator('#result').inner_text()=='未能完赛'
            assert page.locator('#time').inner_text()=='—'
            assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
            assert not errors,errors
            report[name]={'viewport':[w,h],'win':'4:10.894','replay_after_reload':True,'dnf_lap':9,'overflow':False,'page_errors':errors}
            page.close()
        browser.close()
    server.shutdown()
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
