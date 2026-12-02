"""Operate the standalone game via visible controls. Pass --capture to regenerate checked-in PNGs."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--capture', action='store_true')
args = parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
uri = f'http://127.0.0.1:{server.server_port}/index.html'
def capture(page,name):
    if args.capture:
        page.screenshot(path=ROOT/'evidence'/f'{name}.png',animations='disabled')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name,w,h in [('desktop',1365,920),('mobile',390,844),('compact',320,740)]:
        context = browser.new_context(viewport={'width':w,'height':h},has_touch=name!='desktop',reduced_motion='reduce')
        page=context.new_page()
        errors=[]
        requests=[]
        page.on('request',lambda request: requests.append(request.url))
        page.on('pageerror',lambda exc: errors.append(str(exc)))
        page.goto(uri)
        assert page.locator('#target').inner_text()=='8'
        assert page.locator('#action').is_disabled()
        page.locator('#rules').click()
        assert 'three rounds' in page.locator('dialog').inner_text()
        page.keyboard.press('Escape')
        click = (lambda loc:loc.click()) if name=='desktop' else (lambda loc:loc.tap())
        click(page.locator('[data-n="3"]'))
        assert 'Need 5 more' in page.locator('#selection-note').inner_text()
        page.reload()
        assert page.locator('[data-n="3"]').get_attribute('aria-pressed')=='true'
        click(page.locator('[data-n="5"]'))
        assert page.locator('#action').is_enabled()
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        if name in ('desktop','mobile'): capture(page,name)
        click(page.locator('#advice'))
        assert page.locator('.advice-list li').count()==6
        if name=='desktop': capture(page,'compare')
        page.keyboard.press('Escape')
        click(page.locator('#action'))
        assert page.locator('[data-n="3"]').is_disabled() and page.locator('[data-n="5"]').is_disabled()
        click(page.locator('#action'))
        assert page.locator('#target').inner_text()=='9'
        click(page.locator('#history'))
        assert 'Closed 3 + 5' in page.locator('dialog').inner_text()
        page.keyboard.press('Escape')
        click(page.locator('#new'))
        page.locator('#new-seed').fill('HARBOR-09')
        click(page.get_by_role('button',name='Start campaign'))
        assert page.locator('#target').inner_text()=='8'
        guard=0
        while page.locator('#action').inner_text()!='View result':
            guard+=1
            assert guard<70
            if page.locator('#action').inner_text()=='Close shutters':
                click(page.locator('#advice'))
                click(page.locator('#dialog-body .primary'))
            click(page.locator('#action'))
        assert page.locator('#score').inner_text()=='35'
        page.reload()
        assert page.locator('#score').inner_text()=='35'
        click(page.locator('#action'))
        assert '35 points across three rounds' in page.locator('dialog').inner_text()
        click(page.locator('#dialog-body').get_by_role('button',name='Review turns'))
        click(page.locator('dialog').get_by_role('button',name='Round 1'))
        assert 'Banked 9 points' in page.locator('dialog').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        if name=='desktop':
            page.keyboard.press('Escape')
            click(page.locator('#new'))
            page.locator('#new-seed').fill('table-6')
            click(page.get_by_role('button',name='Start campaign'))
            page.keyboard.press('2')
            assert page.locator('#action').is_enabled()
            page.locator('#action').focus()
            page.keyboard.press('Enter')
            one_die=False
            for _ in range(20):
                action=page.locator('#action').inner_text()
                if action.startswith('Next round'): break
                if action=='Roll die': one_die=True
                if action=='Close shutters':
                    click(page.locator('#advice')); click(page.locator('#dialog-body .primary'))
                click(page.locator('#action'))
            assert one_die and page.locator('#instruction').inner_text()=='You shut the box!'
            assert page.locator('#score').inner_text()=='00'
            print('Alternate seed table-6: keyboard closure, one-die endgame and zero-point shut round verified.')
        assert all(url.startswith(uri.removesuffix('index.html')) for url in requests)
        assert not errors,errors
        print(f'{name} {w}×{h}: selection, reload, advice, blocked round, new seed, three rounds, 35 points, result and history verified.')
        context.close()
    browser.close()
server.shutdown()
