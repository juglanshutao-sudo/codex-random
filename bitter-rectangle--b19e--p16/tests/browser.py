"""Launch the shipped game, play all six bars, check proofs, replay, persistence and touch."""
import json
import os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path(os.environ.get('BITTER_EVIDENCE',ROOT / 'evidence'))
EVIDENCE.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def click_hint(page):
    page.locator('#hint').click()
    expect(page.locator('#hint-box')).to_be_visible()
    here = page.locator('.suggest')
    assert here.count() == 1
    return here

def inspect_layout(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('#grid').bounding_box()['width'] > 190

def main():
    http = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=http.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{http.server_port}/'
    try:
        with TemporaryDirectory() as temp,sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            print('Chromium',browser.version)
            page=browser.new_page(viewport={'width':1366,'height':890});errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url)
            expect(page.locator('#batch-title')).to_have_text('First Batch')
            page.evaluate('document.fonts.ready');inspect_layout(page)
            page.screenshot(path=EVIDENCE/'desktop-v3.png')
            page.locator('#rules').click();expect(page.get_by_role('dialog')).to_be_visible();page.keyboard.press('Escape')
            # Preview correctly lights the 2x2 southeast rectangle at D2.
            page.locator('[data-r="1"][data-c="3"]').hover();assert page.locator('.preview').count()==4
            page.locator('.piece.poison').click();page.locator('#cancel').click();expect(page.locator('#safe-count')).to_have_text('14')
            page.locator('[data-r="0"][data-c="1"]').focus();page.keyboard.press('ArrowDown')
            assert page.evaluate('document.activeElement.dataset.r')=='1'
            for index in range(6):
                moves=0
                while page.locator('#turn-title').inner_text()!='You won.':
                    expect(page.locator('#turn-title')).to_have_text('Your bite.')
                    cell=click_hint(page)
                    if index==0 and moves==0:
                        assert cell.get_attribute('aria-label').startswith('D3,')
                        page.locator('summary').click()
                        with page.expect_download() as dl:page.locator('#certificate').click()
                        proof=Path(temp)/'proof.json';dl.value.save_as(proof)
                        cert=json.loads(proof.read_text());assert cert['root']=='555' and cert['nodes']['555']['win']
                        print('Browser certificate',len(cert['nodes']),'strategy DAG nodes')
                    cell.click();moves+=1
                    expect(page.locator('#turn-title')).not_to_have_text('Their bite.')
                    if moves==1 and index==0:
                        page.reload();expect(page.locator('#bite-count')).to_have_text('2')
                print('Won',page.locator('#batch-title').inner_text(),page.locator('#bite-count').inner_text(),'safe bites')
                page.locator('#replay').click();expect(page.locator('#turn-title')).to_have_text('Opening bar')
                page.locator('#restart').click();expect(page.locator('#turn-title')).to_have_text('Bite 01')
                page.locator('#hint').click();expect(page.locator('#turn-title')).to_have_text('Opening bar');page.locator('#replay').click()
                if index==0:
                    page.evaluate('scrollTo(0,0)');page.screenshot(path=EVIDENCE/'won-v3.png')
                if index<5:page.locator('#hint').click()
            page.reload();page.locator('#campaign').click()
            assert page.locator('.level-option b').all_inner_texts()==['✓']*6
            page.keyboard.press('Escape')
            page.locator('#free').click();page.locator('#cols').select_option('1');page.locator('#rows').select_option('1')
            expect(page.locator('#start-free')).to_be_disabled()
            page.locator('#cols').select_option('8');page.locator('#rows').select_option('6');page.locator('#start-free').click()
            expect(page.locator('#safe-count')).to_have_text('47');click_hint(page)
            page.locator('.piece.poison').click();page.locator('#poison').click();expect(page.locator('#turn-title')).to_have_text('Chocolatier wins.')
            page.locator('#replay').click();page.locator('#restart').click();expect(page.locator('#safe-count')).to_have_text('0')
            mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce').new_page()
            mobile.goto(url);mobile.evaluate('document.fonts.ready');inspect_layout(mobile)
            mobile.screenshot(path=EVIDENCE/'mobile-v3.png')
            # Mirror Cut's certified B2 leaves two arms. Explore two different replies,
            # return to the opening, then take the very same bite on the live board.
            mobile.locator('#campaign').tap();mobile.locator('[data-level="2"]').tap()
            click_hint(mobile);mobile.locator('summary').tap();mobile.locator('#explore').tap()
            mobile.get_by_role('button',name='B2',exact=True).tap()
            expect(mobile.locator('.pattern')).to_contain_text('Mirror arms')
            assert len(mobile.locator('.proof-edge').all())==6
            mobile.screenshot(path=EVIDENCE/'mirror-branches-v3.png')
            mobile.get_by_role('button',name='D1',exact=True).tap()
            expect(mobile.locator('.proof-edge')).to_have_text('A4')
            mobile.locator('#proof-back').tap();mobile.get_by_role('button',name='A2',exact=True).tap()
            expect(mobile.locator('.proof-edge')).to_have_text('B1')
            mobile.locator('.proof-edge').tap();expect(mobile.locator('.proof-status')).to_have_text('Only poison remains')
            mobile.locator('#close').tap();expect(mobile.locator('#bite-count')).to_have_text('0')
            mobile.locator('.suggest').tap();expect(mobile.locator('#bite-count')).to_have_text('2')
            mobile.locator('#replay').tap();mobile.locator('#restart').tap()
            expect(mobile.locator('#turn-note')).to_have_text('You took B2.')
            mobile.locator('#replay').tap()
            mobile.locator('#campaign').tap();mobile.locator('[data-level="0"]').tap()
            print('PASS: mobile proof tree, 6 opponent branches, D1→A4 and A2→B1 mirrors, terminal node, reversible exploration, live B2 and replay.')
            mobile.locator('[data-r="2"][data-c="3"]').tap()
            expect(mobile.locator('#bite-count')).to_have_text('2');mobile.locator('#restart').tap();mobile.locator('#confirm').tap()
            expect(mobile.locator('#bite-count')).to_have_text('0')
            mobile.set_viewport_size({'width':320,'height':650});inspect_layout(mobile)
            assert not errors,errors
            print('PASS: preview, keyboard focus, poison choice, six victories, proof download, save reload, replay, custom upper bound, touch, 320/390/1366 layout')
            browser.close()
    finally:
        http.shutdown();http.server_close()
if __name__=='__main__':main()
