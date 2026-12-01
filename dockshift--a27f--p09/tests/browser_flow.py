"""Run the public UI, including route import/export, undo and campaign persistence."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEYS = dict(R='ArrowRight',L='ArrowLeft',U='ArrowUp',D='ArrowDown')
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def keyboard(page,seq):
    for d in seq:page.keyboard.press(KEYS[d])

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    cases=json.loads((ROOT/'evidence/campaign.json').read_text())
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        print('Real Chromium',browser.version)
        context=browser.new_context(viewport={'width':1320,'height':820},reduced_motion='reduce')
        page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url); page.locator('#stage').get_by_text('First light').wait_for()
        keyboard(page,'RRU')
        assert page.locator('#gateCount').inner_text()=='1/1'
        page.locator('#hint').click();assert 'No route' in page.locator('#status').inner_text()
        page.keyboard.press('z');assert page.locator('#gateCount').inner_text()=='0/1'
        page.reload();assert page.locator('#moves').inner_text()=='02'
        page.locator('#restart').click();assert page.locator('#pushes').inner_text()=='00'
        keyboard(page,'RR');page.locator('#hint').click();assert 'right' in page.locator('#status').inner_text()
        keyboard(page,'R')
        assert page.locator('#gateCount').inner_text()=='1/1'
        page.locator('#replay').click()
        page.get_by_role('button',name='Next gate').click()
        assert page.locator('#frameNo').inner_text()=='3 / 3' and 'Gate sealed' in page.locator('#eventLine').inner_text()
        page.get_by_role('button',name='← Back').click()
        assert page.locator('#frameNo').inner_text()=='2 / 3'
        with page.expect_download() as capture:page.get_by_role('button',name='Download JSON').click()
        cert=json.loads(Path(capture.value.path()).read_text())
        assert cert==dict(format='dockshift-1',shift=1,route='RRR')
        page.locator('#tape').fill('{"format":"dockshift-1","shift":1,"route":"RRRLL"}')
        page.get_by_role('button',name='Load certificate').click();assert 'Invalid' in page.locator('#routeResult').inner_text()
        page.locator('#tape').fill((ROOT/'examples/last-departure.json').read_text())
        page.get_by_role('button',name='Load certificate').click();assert 'Clearance verified' in page.locator('#routeResult').inner_text()
        page.get_by_role('button',name='Play',exact=True).click()
        page.wait_for_function("document.querySelector('#frame').value!=='0'")
        page.get_by_role('button',name='Pause',exact=True).click()
        page.screenshot(path=str(ROOT/'evidence/replay.png'));page.keyboard.press('Escape')
        print('Undo reopened gate; impossible route identified; reload restored unfinished shift; restart reset counters; hint remained actionable.')
        print('Editable certificate rejected post-win moves, imported another shift, downloaded verified JSON, stepped, paused, jumped to a closure.')
        for row in cases:
            if row['shift']!=1:
                page.locator('#next').click()
                assert page.locator('#stage').inner_text()==row['name']
                keyboard(page,row['route'])
            assert int(page.locator('#pushes').inner_text())==row['pushes']
            assert int(page.locator('#moves').inner_text())==row['steps']
            print(row['shift'],row['name'],page.locator('#status').inner_text())
        page.screenshot(path=str(ROOT/'evidence/completion.png'))
        page.locator('#next').click()
        assert page.locator('#dlgTitle').inner_text()=='All shifts cleared';assert not page.locator('.log-row:disabled').count()
        page.reload();assert page.locator('#stage').inner_text()=='Last departure'
        assert page.locator('#next').is_visible()
        page.locator('#book').click();page.locator('.log-row').first.click()
        assert page.locator('#stage').inner_text()=='First light' and page.locator('#moves').inner_text()=='00'
        assert not errors,errors
        touch=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        touch.goto(url);touch.locator('[data-dir="R"]').tap()
        assert touch.locator('#pushes').inner_text()=='01'
        touch.locator('#undo').tap();assert touch.locator('#pushes').inner_text()=='00'
        assert not touch.locator('#progress').is_visible()
        assert touch.locator('#book').bounding_box()['height']>=44
        touch.locator('#book').tap();row=touch.locator('.log-row').first
        assert row.bounding_box()['height']>=44
        row.tap()
        touch.locator('#hint').tap();assert 'right' in touch.locator('#status').inner_text()
        assert touch.evaluate('document.documentElement.scrollWidth===innerWidth')
        print('390px touch: move/undo, hint, log tap selection, 44px+ log targets, progress strip hidden, no overflow.')
        touch.set_viewport_size({'width':320,'height':620});assert touch.evaluate('document.documentElement.scrollWidth===innerWidth')
        print('320px touch: no horizontal overflow.')
        browser.close()
    server.shutdown()
if __name__=='__main__':main()
