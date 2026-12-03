"""Operate the semantic frame picker at a touch-sized viewport without scrolling."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import argparse,shutil
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def check(f, image=None):
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        f(page)
        if image:page.screenshot(path=image)
        browser.close()
        server.shutdown()

def verify(page):
    for c in range(3):
        page.locator(f'[data-c="{c}"]').tap()
        page.locator('#jump').select_option('11')
        page.locator('#jump').select_option('2')
        assert page.locator('#counter').inner_text()=='FRAME 03 / 12'
        assert page.locator('#jump option:checked').inner_text()==('03 · '+page.locator('#beat').text_content())
        assert len({s.split(' · ')[1] for s in page.locator('#jump option').all_text_contents()})==12
        y=page.locator('#mirror-dummy, .mirror-scene').first.bounding_box()
        picker=page.locator('#jump').bounding_box()
        assert 0<=y['y']<picker['y']<844-picker['height'] and page.evaluate('scrollY')==0
        print('Plate',c+1,'12 → 03; mirror top to picker top',round(picker['y']-y['y']),'px; 12 named choices.')
    page.locator('#jump').focus()
    page.keyboard.press('End')
    assert '12 / 12' in page.locator('#counter').inner_text()
    page.keyboard.press('Home')
    assert '01 / 12' in page.locator('#counter').inner_text()
    page.locator('#jump').select_option('7')
    print('Keyboard End/Home and touch-sized arrival checks passed.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--image');args=parser.parse_args()
    check(verify,args.image)
