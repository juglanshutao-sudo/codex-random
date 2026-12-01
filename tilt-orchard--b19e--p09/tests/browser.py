"""End-to-end playthrough and reproducible screenshots. Run from any directory."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import threading
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

@contextmanager
def serving():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try: yield f'http://127.0.0.1:{server.server_port}/'
    finally:
        server.shutdown();server.server_close();thread.join()

paths=['LU','RULD','DRUDR','RLULUR','RURDRURD','LURDRULDR','URDRULDRDLU','LULULDLDRUDRU']
keys={'U':'ArrowUp','R':'ArrowRight','D':'ArrowDown','L':'ArrowLeft'}
def shot(page,name):
    page.wait_for_timeout(330)
    page.screenshot(path=ROOT/'evidence'/name,animations='disabled')
def check_layout(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert page.locator('#board').bounding_box()['width']>200

def swipe(page,context,dx,dy):
    rect=page.locator('#board').bounding_box()
    x,y=rect['x']+rect['width']/2,rect['y']+rect['height']/2
    session=context.new_cdp_session(page)
    for action,points in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+dx,'y':y+dy}]),('touchEnd',[])]:
        session.send('Input.dispatchTouchEvent',{'type':action,'touchPoints':points})
    session.detach()

if __name__=='__main__':
    with serving() as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        desktop=browser.new_context(viewport={'width':1366,'height':900})
        page=desktop.new_page();errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(url);expect(page.locator('#plot-title')).to_have_text('Windfall Lane')
        check_layout(page);shot(page,'desktop-v3.png')
        page.get_by_role('button',name='Field guide').click()
        expect(page.get_by_role('dialog')).to_contain_text('blocked tilt costs nothing')
        page.keyboard.press('ArrowLeft');page.keyboard.press('Escape')
        expect(page.locator('#left')).to_have_text('4')
        page.keyboard.press('h');expect(page.locator('#feedback')).to_contain_text('Try tilting left')
        page.keyboard.press('a');page.keyboard.press('a')
        expect(page.locator('#feedback')).to_contain_text('Blocked tilt')
        expect(page.locator('#left')).to_have_text('3')
        page.reload();expect(page.locator('#left')).to_have_text('3')
        page.keyboard.press('z');expect(page.locator('#left')).to_have_text('4')
        for c in 'RLRL':page.keyboard.press(keys[c])
        expect(page.locator('#feedback')).to_contain_text('Out of tilts')
        page.get_by_role('button',name='Undo last tilt').click()
        page.keyboard.press('r');expect(page.locator('#left')).to_have_text('4')
        for i,path in enumerate(paths):
            for c in path:page.keyboard.press(keys[c])
            expect(page.locator('#feedback')).to_contain_text('Season complete' if i==7 else 'Plot harvested')
            page.get_by_role('button',name='Replay harvest').click()
            expect(page.locator('#feedback')).to_contain_text('0 / '+str(len(path)))
            for c in path:page.get_by_role('button',name='Next tilt').click()
            expect(page.locator('#count')).to_have_text(('2 / 2' if i<3 else '3 / 3'))
            page.keyboard.press('ArrowLeft')
            expect(page.locator('#feedback')).to_contain_text(str(len(path)-1)+' / '+str(len(path)))
            page.keyboard.press('Escape')
            if i<7:page.get_by_role('button',name='Next plot').click()
        page.reload();expect(page.locator('#feedback')).to_contain_text('Season complete')
        shot(page,'harvest-v3.png')
        page.get_by_role('button',name='Open plot atlas').click()
        expect(page.get_by_role('dialog')).to_contain_text('8 of 8 harvested')
        page.get_by_role('button',name='Plum Crossing',exact=False).click()
        page.get_by_role('button',name='Restart',exact=False).click()
        expect(page.locator('#left')).to_have_text('8')
        page.get_by_role('button',name='Plot atlas',exact=True).click();expect(page.get_by_role('dialog')).to_contain_text('Best 6')
        print('Desktop: eight harvests and replays, atlas, undo/restart, blocked tilt, loss, hints and reload verified.')
        mobile=browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
        page=mobile.new_page();page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(url);check_layout(page);shot(page,'mobile-v3.png')
        swipe(page,mobile,-90,0);expect(page.locator('#left')).to_have_text('3')
        page.get_by_role('button',name='Tilt up',exact=True).tap();expect(page.locator('#feedback')).to_contain_text('Plot harvested')
        page.reload();expect(page.locator('#feedback')).to_contain_text('Plot harvested')
        page.get_by_role('button',name='Next plot').tap()
        page.set_viewport_size({'width':320,'height':640});check_layout(page)
        page.get_by_role('button',name='Plot atlas',exact=True).tap()
        expect(page.get_by_role('dialog')).to_contain_text('1 of 8 harvested')
        print('Mobile: 390×844 touch swipe and button harvest, reload and 320×640 atlas verified; reduced-motion on.')
        assert not errors,errors
        print('Chromium '+browser.version+' · zero uncaught page errors.')
        browser.close()
