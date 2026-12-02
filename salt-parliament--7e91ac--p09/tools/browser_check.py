"""Run the actual browser flow. Set CHROMIUM=/path/to/chrome when needed."""
import json
import os
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
fixture=json.loads((root/'evidence/spring.json').read_text())
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for name,width,height in [('desktop',1360,900),('mobile',390,844)]:
            page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
            errors=[]
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto(url)
            page.locator('#sign').wait_for()
            page.evaluate('document.fonts.ready')
            page.screenshot(path=str(root/f'evidence/{name}.png'),full_page=True)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            for turn,action in enumerate(fixture['actions']):
                for key in ('tax','buy','ration','pledge'):
                    if key=='pledge' and turn==5: continue
                    i=['free','quay','ward'].index(action[key]) if key=='pledge' else action[key]
                    page.locator(f'[data-key="{key}"][data-i="{i}"]').click()
                if turn==0:
                    nearby=page.locator('#pledge-preview')
                    assert '下季按薄税征收' in nearby.inner_text()
                    nearby.locator('summary').click()
                    assert nearby.locator('tbody tr').count()==5
                if turn==1:
                    assert '商会约兑现' in page.locator('#budget').inner_text()
                page.locator('#sign').click()
                if turn==1:
                    page.reload()
                    assert '3 / 6' in page.locator('#session').inner_text()
            assert page.locator('h1').inner_text()=='双印春约'
            page.screenshot(path=str(root/f'evidence/{name}-spring.png'),full_page=True)
            page.locator('#book').click()
            exported=page.locator('#data').input_value()
            assert json.loads(exported)==fixture
            page.locator('#new').click()
            assert '1 / 6' in page.locator('#session').inner_text()
            page.locator('#book').click()
            missing=json.loads(exported)
            del missing['seed']
            page.locator('#data').fill(json.dumps(missing))
            page.locator('#load').click()
            assert '须含整数港历种子' in page.locator('#feedback').inner_text()
            explicit_zero={'version':1,'seed':0,'actions':[],'result':[0,10,5,6,6,0,None]}
            page.locator('#data').fill(json.dumps(explicit_zero))
            page.locator('#load').click()
            assert '000000' in page.locator('#seed-label').inner_text()
            page.locator('#book').click()
            tampered=json.loads(exported)
            tampered['result'][1]+=1
            page.locator('#data').fill(json.dumps(tampered))
            page.locator('#load').click()
            assert '不一致' in page.locator('#feedback').inner_text()
            page.locator('#data').fill(exported)
            page.locator('#load').click()
            assert page.locator('h1').inner_text()=='双印春约'
            page.locator('#sign').click()
            assert '1 / 6' in page.locator('#session').inner_text()
            page.locator('#history').click()
            assert '尚未签署' in page.locator('#modal').inner_text()
            page.keyboard.press('Escape')
            assert not page.locator('#dialog').is_visible()
            # Port year zero: honoring the current promise exposes a real winter risk.
            page.locator('#book').click()
            page.locator('#seed').fill('0')
            page.locator('#new').click()
            for turn in range(2):
                for key,i in [('tax',0),('buy',0),('ration',2),('pledge',1)]:
                    page.locator(f'[data-key="{key}"][data-i="{i}"]').click()
                if turn==0: page.locator('#sign').click()
            panel=page.locator('#pledge-preview')
            assert '4 / 5' in panel.inner_text()
            panel.locator('summary').click()
            assert '无法兼顾' in panel.locator('tbody tr').last.inner_text()
            assert '商会约兑现' in page.locator('#budget').inner_text()
            page.screenshot(path=str(root/f'evidence/{name}-pledge.png'),full_page=True)
            page.locator('[data-key="tax"][data-i="1"]').click()
            assert '5 / 5' in panel.inner_text()
            assert '商会约失约' in page.locator('#budget').inner_text()
            assert not errors,errors
            print(name,width,height,'6 acts, four of five markets viable; change draft reaches five at cost of broken oath, local promise rules, current pledge settlement, missing seed rejected, zero accepted, auto-resume, export, altered record rejected, import, restart, Escape, errors=0')
            page.close()
        browser.close()
finally:
    server.shutdown()
