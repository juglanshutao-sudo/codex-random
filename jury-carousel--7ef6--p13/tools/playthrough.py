"""Exercise real browser controls and capture actual desktop / narrow play."""
import argparse, json, os, shutil, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def run(capture=False):
    probe=json.loads((ROOT/'evidence/v0.json').read_text())
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    errors=[]; results=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            for mobile,(w,h) in enumerate([(1360,960),(390,844)]):
                ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=bool(mobile),reduced_motion='reduce')
                p=ctx.new_page();p.on('pageerror',lambda e: errors.append(str(e)));p.goto(url)
                p.locator('.seat').first.wait_for()
                if mobile:
                    box=p.locator('#commit').bounding_box()
                    assert box['y']+box['height']<=h,box
                assert all(j in p.locator('.chips').inner_text() for j in ('Ada','Basil','Cleo','Dario','Etta'))
                if capture:p.screenshot(path=ROOT/'evidence'/('mobile.png' if mobile else 'desktop.png'),full_page=bool(mobile))
                initial=p.url
                if capture and mobile:p.screenshot(path=ROOT/'evidence/v3-phone.png')
                p.locator('#ahead').click()
                assert '1 of 11' in p.locator('.branch-paths').inner_text()
                p.locator('#branch').select_option('4')
                assert '0 of 1' in p.locator('.branch-paths').inner_text()
                assert '3 yes · Stage' in p.locator('.branches').inner_text()
                if capture:p.screenshot(path=ROOT/'evidence'/('phone-read-ahead.png' if mobile else 'desktop-read-ahead.png'))
                p.keyboard.press('Escape')
                assert p.url==initial and not p.locator('#undo').count()
                p.locator('#ahead').click();p.locator('#branch').select_option('4');p.locator('#adopt').click()
                assert '3 yes' in p.locator('#tally').inner_text() and p.url==initial
                p.locator('#undo').click()
                p.locator('#cw').click();p.locator('#level').select_option('2')
                p.locator('#level').select_option('0')
                assert p.locator('#undo').is_visible() and 'spend 1' in p.locator('#commit').inner_text()
                p.locator('#undo').click()
                # Every cast member has an independently named keyboard-operable button.
                p.get_by_role('button',name='How to play').focus();p.keyboard.press('Enter')
                assert p.locator('dialog').is_visible();p.keyboard.press('Escape')
                for i,g in enumerate(('NYY','YYN','NYN')):
                    p.locator('#level').select_option(str(i))
                    moves=probe[i]['results'][g]['witness']; tallies=[]
                    for a,m in enumerate(moves):
                        if m>=0:
                            p.locator(f'[data-slot="{m}"]').click();p.locator('#cw').focus();p.keyboard.press('Enter')
                            if a==1 and i==0:
                                projected=p.locator('#tally').inner_text();p.locator('#undo').click();p.locator('#cw').click()
                                assert p.locator('#tally').inner_text()==projected
                                if capture:
                                    if mobile:p.locator('#ticket').scroll_into_view_if_needed()
                                    p.screenshot(path=ROOT/'evidence'/('mobile-exchange.png' if mobile else 'desktop-exchange.png'))
                        if a==2:
                            p.locator('#ahead').click()
                            assert p.locator('.branches tbody tr').count()==1
                            p.keyboard.press('Escape')
                        tally=p.locator('#tally').inner_text();p.locator('#explain').click()
                        reasons=p.locator('.vrow').all_inner_texts();assert len(reasons)==5
                        p.keyboard.press('Escape');p.locator('#commit').click()
                        assert p.locator('#tally').inner_text()==tally
                        p.locator('#explain').click();assert p.locator('.vrow').all_inner_texts()==reasons;p.keyboard.press('Escape')
                        tallies.append(tally)
                        if a==1:
                            saved=p.url;p.reload();assert p.url==saved and p.locator('#tally').inner_text()==tally
                        p.locator('#advance').click()
                    assert p.get_by_role('heading',name='A standing ovation').is_visible()
                    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
                    p.locator('#runlog').click();assert p.locator('.vrow').count()==15;p.keyboard.press('Escape')
                    results.append(dict(viewport=[w,h],programme=i+1,tallies=tallies,code=p.url.split('#')[1]))
                p.locator('#replay').click();p.locator('#code').fill('JC1.1.11');p.locator('#loadcode').click()
                assert 'No exchanges remain' in p.locator('#replaymsg').inner_text()
                p.locator('#code').fill('JC1.1.000');p.locator('#loadcode').click();p.locator('#advance').click()
                assert p.get_by_role('heading',name='A divided house').is_visible()
                ctx.close()
            browser.close()
    finally:server.shutdown();server.server_close()
    assert not errors,errors
    print(json.dumps({'browser':'Chromium','runs':results,'pageErrors':errors},indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--capture',action='store_true');run(ap.parse_args().capture)
