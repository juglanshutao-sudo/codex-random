"""Run desktop and touch-viewport campaigns against a locally installed Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for w,h,label in [(1280,900,'desktop'),(390,844,'mobile')]:
        ctx=browser.new_context(viewport={'width':w,'height':h},has_touch=(w<500),accept_downloads=True)
        page=ctx.new_page();errors=[];page.on('pageerror',lambda exc:errors.append(str(exc)));page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.locator('#guide').click();assert 'public' in page.locator('#modalBody').inner_text();page.keyboard.press('Escape')
        page.locator('[data-order="3"]').click()
        page.locator('#route').select_option('0')
        page.locator('#compare').click()
        expect(page.locator('.forecastTable')).to_contain_text('Lead change')
        assert page.locator('.forecastTable .totals td').all_inner_texts()==['+9','+12']
        assert 'improves the projected lead by 3' in page.locator('#modalBody').inner_text()
        page.screenshot(path=str(ROOT/'evidence'/f'{label}-forecast.png'))
        page.locator('[data-service="branch"]').click()
        assert page.locator('#send').evaluate('e=>e===document.activeElement')
        assert page.locator('#score0').inner_text()=='0' and 'hold 01' in page.locator('#quote').inner_text()
        assert page.get_by_role('radio',name='Branch & hold').is_checked()
        page.screenshot(path=str(ROOT/'evidence'/f'{label}.png'),full_page=True)
        page.locator('#send').click();assert page.locator('#ledger li').count()==2
        before=page.locator('#ledger').inner_text();page.reload();assert before==page.locator('#ledger').inner_text()
        page.locator('#undo').click();assert 'first dispatch' in page.locator('#ledger').inner_text()
        page.locator('#pass').click();page.locator('#review').click();page.locator('#scrub').fill('2');assert '2/2' in page.locator('#frame').inner_text();page.keyboard.press('Escape')
        page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"bad":true}'});expect(page.locator('#announcement')).to_contain_text('Could not open')
        page.locator('#new').click();page.locator('#seed').fill('GUI-RUN');page.locator('#begin').click()
        steps=0
        while steps<50:
            if page.locator('#ending').is_visible():
                next_office=page.get_by_role('button',name='Open next office');
                if next_office.count():next_office.click();continue
                break
            if page.locator('#send').is_enabled():page.locator('#send').click()
            else:page.locator('#pass').click()
            steps+=1
        assert steps<50 and 'Tour total' in page.locator('#ending').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        with page.expect_download() as pending:page.locator('#export').click()
        payload=json.loads(Path(pending.value.path()).read_text());assert len(payload['legs'])==3
        page.locator('#import').set_input_files(ROOT/'evidence/sample-edition.json');expect(page.locator('#announcement')).to_contain_text('Edition opened')
        page.locator('#review').click();page.locator('#leg').select_option('2');page.locator('#scrub').fill('4');assert '4/' in page.locator('#frame').inner_text();page.screenshot(path=str(ROOT/'evidence'/f'{label}-replay.png'),full_page=False)
        assert not errors;print(label,w,h,'campaign human turns',steps,'replay reopened, imported, exported, browser exceptions',errors)
        ctx.close()
    browser.close()

server.shutdown()
