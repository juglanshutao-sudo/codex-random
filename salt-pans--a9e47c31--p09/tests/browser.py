"""Play a full winning and losing campaign against a real local static server."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass

def click_shift(page,act):
    index={'harvest':2,'pump1':1,'pump0':0}.get(act)
    if index is not None:
        page.locator(f'.pin[data-i="{index}"]').click()
    page.locator(f'[data-act="{act}"]').first.click()

def run(tag):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        print('Chromium',browser.version)
        ctx=browser.new_context(viewport={'width':1365,'height':900},reduced_motion='reduce')
        page=ctx.new_page()
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url);page.locator('.pin').first.wait_for()
        page.screenshot(path=ROOT/'evidence'/f'{tag}-desktop.png',full_page=True)
        page.keyboard.press('Tab');assert page.locator('.skip').evaluate("e=>e===document.activeElement")
        page.keyboard.press('Tab');page.keyboard.press('Enter');assert page.locator('dialog').is_visible()
        page.keyboard.press('Escape');assert page.locator('#guide').evaluate("e=>e===document.activeElement")
        page.locator('.pin[data-i="2"]').focus();page.keyboard.press('Enter')
        assert page.get_by_role('button',name='Rake 2 kg into store').is_visible()
        actions=['harvest','pump1','pump1','ship0','harvest','pump0','ship1','pump1','harvest','harvest','harvest','ship2']
        for index,act in enumerate(actions,1):
            click_shift(page,act)
            if index==4:
                page.reload()
                assert page.locator('#weather').inner_text().upper().find('DAY 05')>=0
                page.locator('#log').click()
                assert page.locator('.loglist li').count()==4
                page.keyboard.press('Escape')
        assert page.get_by_text('A full ledger',exact=True).is_visible()
        assert '150 coins earned' in page.locator('#work').inner_text()
        page.screenshot(path=ROOT/'evidence'/f'{tag}-win.png',full_page=True)
        page.locator('#log').click()
        replay_url=page.locator('#watchLink').input_value()
        page.locator('dialog').get_by_role('button',name='Watch shifts').click()
        assert 'Opening conditions' in page.locator('#replaybar').inner_text()
        page.get_by_role('button',name='Next replay step').click()
        assert 'Raked 2 kg' in page.locator('#replaybar').inner_text()
        page.locator('.pin[data-i="1"]').click()
        assert page.locator('[data-act="pump1"]').count()==0
        page.get_by_role('button',name='Return to play').click()
        assert page.get_by_text('A full ledger',exact=True).is_visible()
        demo=browser.new_context(viewport={'width':1100,'height':820})
        viewer=demo.new_page();viewer.goto(replay_url)
        assert viewer.get_by_role('button',name='Next replay step').is_visible()
        for _ in range(12): viewer.get_by_role('button',name='Next replay step').click()
        assert viewer.get_by_text('A full ledger',exact=True).is_visible()
        viewer.get_by_role('button',name='Previous replay step').click()
        assert '11 / 12' in viewer.locator('#replaybar').inner_text()
        demo.close()
        print('Read-only board replay, shared sequence in a fresh browser context, all 12 steps, back/return, and win restore: PASS')
        page.get_by_role('button',name='Replay this seed').click()
        for _ in range(12):click_shift(page,'rest')
        assert page.get_by_text('The ships depart',exact=True).is_visible()
        page.locator('#season').click();page.locator('#seed').fill('reed-8')
        page.locator('#startSeed').click();assert 'REED-8' in page.url
        page.locator('#season').click();assert 'seed=REED-8' in page.locator('#share').input_value()
        print('Desktop keyboard dialogs/focus, map, pump, harvest, shipments, 12 shifts, winning and losing states, replay, seed link, reload persistence: PASS')
        mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
        mp=mobile.new_page();mp.goto(url);mp.locator('.pin').first.wait_for()
        mp.screenshot(path=ROOT/'evidence'/f'{tag}-mobile.png',full_page=True)
        for w in (320,390,650,768):
            mp.set_viewport_size({'width':w,'height':844})
            assert mp.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        mp.set_viewport_size({'width':390,'height':844})
        mp.locator('.pin[data-i="2"]').tap();mp.locator('[data-act="harvest"]').tap()
        assert '2 kg' in mp.locator('#store').inner_text()
        mp.locator('[data-act="ship0"]').first.tap();assert 'Shipped' in mp.locator('.order').first.inner_text()
        mp.locator('.pin[data-i="1"]').tap()
        mp.locator('[data-dose="5"]').tap()
        assert 'Move 5 L' in mp.locator('#work').inner_text()
        mp.locator('[data-act="pump1s"]').focus();mp.keyboard.press('Enter')
        assert mp.locator('[data-act="pump1s"]').evaluate("e=>e===document.activeElement")
        print('5 L pump control, quantity preview, and keyboard focus after committing the shift: PASS')
        assert not errors,errors
        print('Responsive widths 320/390/650/768, mobile touch select + rake + ship, no page errors: PASS')
        browser.close()
    server.shutdown();server.server_close()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--tag',default='final');args=parser.parse_args();run(args.tag)
