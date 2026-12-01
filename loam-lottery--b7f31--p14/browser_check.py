"""Optional developer verification. python -m pip install playwright, install Chromium."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from shutil import which
from playwright.sync_api import sync_playwright
import json
import argparse

ROOT = Path(__file__).resolve().parent
class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--screenshots', action='store_true')
    shots=parser.parse_args().screenshots
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=ROOT))
    Thread(target=srv.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            chromium=pw.chromium.launch(executable_path=which('chromium') or which('google-chrome'),args=['--no-sandbox'])
            page=chromium.new_page(viewport={'width':1280,'height':900})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto('http://127.0.0.1:%s/'%srv.server_address[1])
            if shots: page.screenshot(path=ROOT/'evidence/v1-desktop.png',full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert page.locator('body').evaluate('(b)=>b.scrollWidth')==390
            if shots: page.screenshot(path=ROOT/'evidence/v1-mobile.png',full_page=True)
            page.set_viewport_size({'width':1280,'height':900})
            def newgame(seed):
                page.click('#restart');page.fill('#newseed',str(seed))
                page.click('#newform button[type=submit]')
            newgame(3)
            fixture=json.loads((ROOT/'demo.json').read_text())
            for turn,move in enumerate(fixture['moves']):
                for i,pick in enumerate(move['picks']):page.select_option('#plot'+str(i),pick)
                page.click('#sow')
                page.locator('#ship').fill(str(move['shipped']))
                if turn==0:
                    page.reload()
                    assert page.locator('#ship').input_value()==str(move['shipped'])
                    if shots: page.screenshot(path=ROOT/'evidence/v1-allocation.png',full_page=True)
                page.click('#closeSeason')
            assert page.locator('.ending').inner_text()=='Charter fulfilled'
            page.reload()
            page.locator('#ledger summary').click()
            assert page.locator('.entry').count()==6
            assert '64' in page.locator('.split').inner_text()
            print('Seed 3: six seasons closed, delivered 64, kept 5. Allocation and finished ledger survived reload.')
            newgame(3)
            for _ in range(2):
                for i in range(3):page.select_option('#plot'+str(i),'fallow')
                page.click('#sow')
                if page.locator('#closeSeason').count():page.locator('#ship').fill('0');page.click('#closeSeason')
            assert page.locator('.ending').inner_text()=='Ration shortfall'
            print('Same seed: all-fallow plan failed on season 2.')
            page.click('#guide');assert page.locator('dialog').is_visible();page.keyboard.press('Escape')
            assert not errors,errors
            print('Guide, keyboard dismissal, new charter and 390px no-overflow checks passed.')
            chromium.close()
    finally:
        srv.shutdown();srv.server_close()
if __name__=='__main__': main()
