"""Reproduce the reviewer's first encounter on a touch viewport."""
from browser import Quiet,ROOT
from http.server import ThreadingHTTPServer
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright
import shutil

def run():
    with ThreadingHTTPServer(('127.0.0.1',7409),partial(Quiet,directory=ROOT)) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        p=b.new_page(viewport=dict(width=375,height=812),is_mobile=True,has_touch=True)
        p.goto('http://127.0.0.1:7409')
        def pin(): return p.locator('#board [data-pin]').get_attribute('data-pin')
        assert pin()=='B3' and 'C4' in p.locator('#scanNote').inner_text()
        # Keep the original pre-V3 capture intact across future regression runs.
        if not (ROOT/'evidence/v2-first-sweep.png').exists():
            p.screenshot(path=ROOT/'evidence/v2-first-sweep.png',full_page=True)
        p.locator('#K').tap()
        assert pin()=='C3' and '够用' in p.locator('#scanNote').inner_text()
        p.locator('#scan').select_option('-')
        assert 'C4' in p.locator('#scanNote').inner_text()
        assert p.locator('#step').inner_text()=='00 步'
        p.locator('#scan').select_option('')
        assert p.locator('#scanNote').is_hidden()
        p.locator('#ccw').tap()
        assert 'C4' in p.locator('#status').inner_text() and p.locator('#step').inner_text()=='00 步'
        p.locator('#cw').tap()
        assert p.locator('#step').inner_text()=='01 步' and pin()=='C3'
        p.locator('#undo').tap()
        assert p.locator('#step').inner_text()=='00 步'
        assert p.evaluate('document.documentElement.scrollWidth')==375
        print('Chromium',b.version,'375 × 812. First-view pin B3 / T+ blocked C4. Switch pin C3 / K+ clear / K- blocked C4. Zero committed steps, preview can be closed. Blocked actual rotation, legal actual rotation and undo verified.')
        b.close();server.shutdown()
if __name__=='__main__':run()
