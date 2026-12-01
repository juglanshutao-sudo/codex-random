"""Exercise the real UI. Usage: python tests/browser.py [directory-for-screens-and-log]"""
import functools
import http.server
import json
import os
import pathlib
import sys
import tempfile
import threading
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
from multitab import test_tabs, test_legacy

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix='amber-ui-'))
OUT.mkdir(parents=True, exist_ok=True)
proofs = json.loads((ROOT / 'evidence/solutions.json').read_text())
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
keys = dict(U='ArrowUp', R='ArrowRight', D='ArrowDown', L='ArrowLeft')
trace = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    trace.append(test_tabs(browser,url))
    trace.append(test_legacy(browser,url))
    page = browser.new_page(viewport={'width':1280,'height':860}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(url)
    page.get_by_role('button',name='Field guide').click()
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    page.keyboard.press('ArrowLeft')
    assert page.locator('#steps').inner_text() == '14'
    page.keyboard.press('ArrowUp')
    page.reload()
    assert page.locator('#steps').inner_text() == '13'
    page.get_by_role('button',name='Undo',exact=False).click()
    assert page.locator('#steps').inner_text() == '14'
    for i,proof in enumerate(proofs):
        for j,d in enumerate(proof['route']):
            page.keyboard.press(keys[d])
            if i==0 and j==2:
                page.locator('#hint').click()
                assert page.locator('#hintText').inner_text()=='Move right. Shortest route: 3 more steps.'
                assert page.locator('#steps').inner_text()=='11'
                page.screenshot(path=OUT/'desktop.png', full_page=True)
        assert page.locator('#resultTitle').inner_text()=='Chamber secured.'
        assert page.locator('#record').inner_text()==f"Best {proof['shortest']} steps"
        trace.append({'chamber':proof['chamber'], 'keys':proof['route'],'screen_result':page.locator('#resultDesc').inner_text()})
        if i<4: page.locator('#follow').click()
    page.locator('#follow').click()
    assert page.locator('dialog .row').count()==5
    assert 'Best' in page.locator('dialog .row').nth(4).inner_text()
    page.locator('dialog .row').first.click()
    page.locator('#restart').click()
    assert page.locator('#steps').inner_text()=='14'
    for d in 'URRRRULL': page.keyboard.press(keys[d])
    page.keyboard.press('h')
    assert page.locator('#rewind').inner_text()=='Rewind 1 step'
    page.locator('#rewind').click()
    assert page.locator('#steps').inner_text()=='7'
    page.keyboard.press('h')
    assert 'Move down' in page.locator('#hintText').inner_text()
    for d in 'LL': page.keyboard.press(keys[d])
    assert page.locator('#resultTitle').inner_text()=='Recovery required.'
    trace.append({'failure':page.locator('#status').inner_text()})
    page.locator('#hint').click()
    assert page.locator('#rewind').inner_text()=='Rewind 2 steps'
    page.screenshot(path=OUT/'recovery.png',full_page=True)
    page.locator('#rewind').click()
    assert not page.locator('#result').is_visible() and page.locator('#steps').inner_text()=='7'
    page.reload()
    assert page.locator('#steps').inner_text()=='7'
    trace.append({'midrun_hint':'3 remaining','active_dead_end_rewind':1,'loss_rewind':2,'survived_refresh':True})
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.on('pageerror',lambda err:errors.append(str(err)))
    mobile.goto(url)
    mobile.get_by_role('button',name='Move up').tap()
    assert mobile.locator('#steps').inner_text()=='13'
    box=mobile.locator('#board').bounding_box()
    mobile.touchscreen.tap(box['x']+box['width']*2.5/9,box['y']+box['height']*3.5/7)
    assert mobile.locator('#steps').inner_text()=='12'
    assert mobile.evaluate('document.documentElement.scrollWidth === innerWidth')
    mobile.screenshot(path=OUT/'mobile.png',full_page=True)
    trace.append({'desktop':'1280x860','mobile':'390x844','browser':browser.version,'touch_steps':2,'page_errors':errors})
    mobile.set_viewport_size({'width':320,'height':700})
    mobile.locator('#hint').tap()
    assert mobile.evaluate('document.documentElement.scrollWidth === innerWidth')
    assert 'Move right.' in mobile.locator('#hintText').inner_text()
    assert not errors
    browser.close()
server.shutdown()
(OUT/'browser.json').write_text(json.dumps(trace,indent=2)+'\n')
print(json.dumps(trace,indent=2))
