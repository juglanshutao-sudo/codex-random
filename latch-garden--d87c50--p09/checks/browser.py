"""Exercise the shipped game through Chromium's real keyboard and touchscreen APIs."""
import argparse
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from solve import ROOT, load_chambers, stats

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

KEYS={'U':'ArrowUp','D':'ArrowDown','L':'ArrowLeft','R':'ArrowRight'}

def check_desktop(browser,url,out,routes):
    ctx=browser.new_context(viewport={'width':1440,'height':900},reduced_motion='reduce');page=ctx.new_page();errors=[];failed=[]
    page.on('pageerror',lambda e:errors.append(str(e)));page.on('requestfailed',lambda r:failed.append(r.url));page.goto(url);page.wait_for_selector('#board');page.evaluate('document.fonts.ready');page.screenshot(path=out/'desktop.png')
    assert page.locator('#steps').inner_text()=='00'
    page.get_by_role('button',name='Field guide').click();assert page.get_by_role('dialog').is_visible();page.keyboard.press('ArrowLeft');page.keyboard.press('Escape');assert page.locator('#steps').inner_text()=='00'
    page.keyboard.press('w');assert page.locator('#steps').inner_text()=='00';assert 'edge' in page.locator('#notice').inner_text().lower()
    for d in routes[0][:4]:page.keyboard.press(KEYS[d])
    assert 'flipped' in page.locator('#notice').inner_text();before=page.locator('#accessible-state').inner_text();page.reload();assert page.locator('#accessible-state').inner_text()==before
    page.keyboard.press('z');assert page.locator('#steps').inner_text()=='03';page.keyboard.press('r');assert page.locator('#steps').inner_text()=='00'
    for i,route in enumerate(routes):
        for d in route:page.keyboard.press(KEYS[d])
        assert page.get_by_role('dialog').is_visible();assert page.locator('.clear-count').inner_text().count(str(len(route)))==2
        if i==0:
            page.keyboard.press('Escape');page.get_by_role('button',name='Clear result').click();page.get_by_role('button',name='Play again').click();assert page.locator('#steps').inner_text()=='00'
            for d in route:page.keyboard.press(KEYS[d])
        if i<len(routes)-1:page.get_by_role('button',name='Next chamber').click()
        else:page.screenshot(path=out/'all-bloom.png');page.locator('#forward').click()
    assert len(page.locator('.index-row:not(:disabled)').all())==len(routes);page.locator('.index-row').nth(3).click();assert page.locator('#steps').inner_text()=='00'
    for d in routes[3][:6]:page.keyboard.press(KEYS[d])
    page.screenshot(path=out/'desktop-briar.png');page.reload();assert '6 of 6' in page.locator('#progress').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth');assert not errors and not failed,(errors,failed)
    ctx.close();return {'cleared_using_keyboard':6,'result_reopened':True,'replayed_first':True,'save_reload_and_undo':True,'runtime_errors':errors,'failed_requests':failed}

def check_mobile(browser,url,out,route):
    ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.wait_for_selector('#board');page.screenshot(path=out/'mobile-start.png',scale='css');
    # Direct tap on an actual adjacent stone followed by a touch on the directional pad.
    bounds=page.locator('#board').bounding_box();left=bounds['x']+(53+2*31+15)*bounds['width']/384;top=bounds['y']+(68+4*22+10)*bounds['height']/236
    page.touchscreen.tap(left,top);assert page.locator('#steps').inner_text()=='01'
    for d in route[1:4]:page.locator(f'[data-dir="{d}"]').tap()
    assert 'flipped' in page.locator('#notice').inner_text();page.screenshot(path=out/'mobile.png',scale='css');step_count=page.locator('#steps').inner_text();page.reload();assert page.locator('#steps').inner_text()==step_count
    page.get_by_role('button',name='Undo').tap();page.locator(f'[data-dir="{route[3]}"]').tap()
    for d in route[4:]:page.locator(f'[data-dir="{d}"]').tap()
    assert page.locator('#dialog-title').inner_text()=='In bloom.';page.get_by_role('button',name='Next chamber').tap();assert 'Divided' in page.locator('#title').inner_text();assert page.evaluate('document.documentElement.scrollWidth===innerWidth');assert not errors,errors
    ctx.close();return {'viewport':'390×844','touch_clear':True,'tap_stone':True,'touch_undo_reload':True,'overflow':False,'runtime_errors':errors}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=ROOT/'evidence');args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    routes=[stats(c['rows'])['route'] for c in load_chambers()]
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT.parent)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            report={'browser':browser.version,'desktop':check_desktop(browser,url,out,routes),'mobile':check_mobile(browser,url,out,routes[0])};browser.close()
        server.shutdown()
    (out/'browser.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
