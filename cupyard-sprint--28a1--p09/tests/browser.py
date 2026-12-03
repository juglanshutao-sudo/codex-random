"""Use real DOM keyboard, mouse and Playwright touchscreen input. Run in project."""
import json
import os
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
out=root/'evidence'/os.environ.get('CAPTURE_SET','current');out.mkdir(parents=True,exist_ok=True); url=f'http://127.0.0.1:{server.server_port}/'
with TemporaryDirectory() as cache,sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'],env={**os.environ,'XDG_CACHE_HOME':cache})
    errors=[]
    desk=browser.new_page(viewport={'width':1350,'height':890},device_scale_factor=1)
    desk.on('pageerror',lambda e:errors.append(str(e)))
    desk.goto(url);desk.evaluate('document.fonts.ready');desk.locator('#guide').click();assert desk.locator('dialog').is_visible();desk.keyboard.press('Escape')
    desk.screenshot(path=out/'desktop-ready.png')
    def press(s):
        for k in s.split():desk.keyboard.press(k)
    # Time starts only upon release.
    desk.locator('#trigger').focus();desk.keyboard.down('Space');assert desk.locator('#matstatus').inner_text()=='就位';desk.keyboard.up('Space');assert '搭叠' in desk.locator('#matstatus').inner_text()
    # First station: empty base after 2+1 would also be legal. Leave one nested.
    press('q z 1 e z 1 q 3');assert desk.locator('#fall').is_visible()
    desk.wait_for_timeout(180);desk.screenshot(path=out/'desktop-fumble.png');press('r q 2 e 3')
    # Six-cup stack, with two hands carrying 3 and 2 cups.
    press('q c 2 e x 2 q 1 e 3 q 4 e 5 q 6')
    press('q z 1 e z 1 q 2 e 3');assert '收叠' in desk.locator('#matstatus').inner_text()
    desk.screenshot(path=out/'desktop-upstack.png')
    for seq in ['q 3 e 2 q 1 e 1','q 6 e 5 q 4 e 3 q 1 q 2 e 2','q 3 e 2 q 1 e 1']:press(seq)
    assert '待停表' in desk.locator('#matstatus').inner_text()
    desk.locator('#trigger').focus();desk.keyboard.press('Space');assert '完成' in desk.locator('#matstatus').inner_text()
    saved=desk.evaluate('JSON.parse(localStorage.getItem("cupyard.v1.363.L"))')
    assert saved and len(saved['events'])>25
    (out/'keyboard-run.json').write_text(json.dumps(saved,ensure_ascii=False,indent=2)+'\n')
    result=desk.locator('#clock').inner_text()
    desk.reload();assert desk.locator('#previous').inner_text().endswith(result)
    desk.locator('#replay').click();desk.locator('#skip').click();assert desk.locator('#fall').is_visible()
    assert '回放' in desk.locator('#clock-label').inner_text()
    desk.screenshot(path=out/'replay-fumble.png',full_page=True)
    if desk.locator('#train').count():
        assert desk.locator('#trail polyline').count()>=1
        assert '1、2 位' in desk.locator('#drillnote').inner_text()
        desk.locator('#train').click();assert '复练' in desk.locator('#clock-label').inner_text()
        assert not desk.locator('#fall').is_visible() and desk.locator('[data-hand=L] small').inner_text()=='持 1 只'
        press('q 2');assert desk.locator('#drilltitle').inner_text()=='复练完成'
        desk.locator('#again').click();assert desk.locator('#drilltitle').inner_text()=='重练这一步'
        press('q 2');desk.screenshot(path=out/'corrected-step.png',full_page=True)
        assert desk.evaluate('JSON.parse(localStorage.getItem("cupyard.v1.363.L"))')==saved
        desk.locator('#return').click();assert desk.locator('#fall').is_visible()
    desk.locator('#pause').click();desk.wait_for_function("document.querySelector('#matstatus').textContent.includes('完成')",timeout=20000)
    assert desk.locator('#clock').inner_text()==result
    desk.locator('#exit').click()
    print('Chromium',browser.version,'desktop 1350×890: keyboard 3–6–3, all six stations/splits, recover, finish',result,'persist after reload, first-fumble seek and timestamp replay pass.')
    touch=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    touch.on('pageerror',lambda e:errors.append(str(e)))
    touch.goto(url);touch.locator('#mode').select_option('practice');touch.locator('[data-lead=R]').tap();touch.locator('#trigger').tap()
    def tap(selector):touch.locator(selector).tap()
    def hand(h):tap(f'[data-hand={h}]')
    def slot(i):tap(f'[data-station="0"][data-slot="{i-1}"]')
    hand('R');tap('[data-qty="3"]');slot(2);hand('L');tap('[data-qty="2"]');slot(2)
    hand('R');slot(1);hand('L');slot(3);hand('R');slot(4);hand('L');slot(5);hand('R');slot(6)
    assert '收叠' in touch.locator('#matstatus').inner_text();touch.screenshot(path=out/'touch-pyramid.png')
    slot(6);hand('L');slot(5);hand('R');slot(4);hand('L');slot(3);hand('R');slot(1);slot(2);hand('L');slot(2)
    assert '待停表' in touch.locator('#matstatus').inner_text();tap('#trigger')
    assert '完成' in touch.locator('#matstatus').inner_text()
    touch.set_viewport_size({'width':320,'height':680})
    assert touch.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('390×844 emulated touch: complete right-lead 6-stack practice; 320px width no overflow; page errors:',errors)
    print('Rehearsal: restored exact pre-drop holding, legal alternate release, reset, preserved recorded input, returned to paused fumble; both replay and score matched.')
    # Physical off-target release through pointer capture, using the normal input path.
    desk.locator('#mode').select_option('practice');desk.locator('#trigger').click();desk.locator('[data-qty="3"]').click()
    desk.locator('[data-slot="1"]').click();pos=desk.locator('[data-slot="0"]').bounding_box()
    x,y=pos['x']+pos['width']/2,pos['y']+pos['height']/2;desk.mouse.move(x,y);desk.mouse.down();desk.mouse.move(x-100,y-100);desk.mouse.up()
    assert '偏出定位圈' in desk.locator('#feedback').inner_text();desk.locator('#fall').click();assert '持 3 只' in desk.locator('#hands').inner_text()
    print('Mouse: held 3, dragged outside landing circle, recovered, 3 restored to original hand.')
    # Confirm all six overlaid number pills remain the foremost clickable position at their centers.
    touch.set_viewport_size({'width':390,'height':844});touch.locator('#reset').tap()
    for chip in touch.locator('.station.chosen .slot .key').all():
        assert chip.evaluate('(el)=>{const r=el.getBoundingClientRect();const t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return t?.closest(".slot")===el.closest(".slot");}')
    print('390px: all six number centers resolve to their matching slot.')
    assert not errors;browser.close()
server.shutdown()
