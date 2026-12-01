"""Optional developer verification. python -m pip install playwright, install Chromium."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from shutil import which
from playwright.sync_api import sync_playwright
import json
import argparse
import subprocess
from tempfile import TemporaryDirectory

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
            if shots: page.screenshot(path=ROOT/'evidence/v3-desktop.png',full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert page.locator('body').evaluate('(b)=>b.scrollWidth')==390
            if shots: page.screenshot(path=ROOT/'evidence/v3-mobile.png',full_page=True)
            page.set_viewport_size({'width':1280,'height':900})
            def newgame(seed):
                page.click('#restart');page.fill('#newseed',str(seed))
                page.click('#newform button[type=submit]')
            page.click('#pin')
            page.select_option('#plot0','millet')
            assert page.locator('.delta').all_text_contents()==['+4','-4','0']
            page.reload()
            assert 'Rye / Millet / Beans' in page.locator('.pin-note').inner_text()
            assert page.locator('.delta').all_text_contents()==['+4','-4','0']
            if shots: page.screenshot(path=ROOT/'evidence/v3-compare.png',full_page=True)
            page.click('#unpin')
            assert page.locator('.delta').count()==0
            print('Compared pinned and live harvest plans for three weather outcomes; pin and draft survived reload.')
            newgame(3)
            fixture=json.loads((ROOT/'demo.json').read_text())
            for turn,move in enumerate(fixture['moves']):
                for i,pick in enumerate(move['picks']):page.select_option('#plot'+str(i),pick)
                page.click('#sow')
                page.locator('#ship').fill(str(move['shipped']))
                if turn==0:
                    page.reload()
                    assert page.locator('#ship').input_value()==str(move['shipped'])
                    if shots: page.screenshot(path=ROOT/'evidence/v3-allocation.png',full_page=True)
                page.click('#closeSeason')
            assert page.locator('.ending').inner_text()=='Charter fulfilled'
            page.reload()
            page.locator('#ledger summary').click()
            assert page.locator('.entry').count()==6
            assert '64' in page.locator('.split').inner_text()
            with page.expect_download() as download:
                page.click('#export')
            with TemporaryDirectory(prefix='loam-replay-') as tempdir:
                exported=Path(tempdir)/'replay.json'
                download.value.save_as(exported)
                assert json.loads(exported.read_text())==fixture
                result=subprocess.run(['node','replay.mjs',str(exported)],cwd=ROOT,capture_output=True,text=True,check=True)
                assert 'Phase: won · delivered: 64 · stock: 5' in result.stdout
            print('Downloaded the played charter and reproduced the UI ending with the standalone CLI.')
            print('Seed 3: six seasons closed, delivered 64, kept 5. Allocation and finished ledger survived reload.')
            newgame(3)
            for _ in range(2):
                for i in range(3):page.select_option('#plot'+str(i),'fallow')
                page.click('#sow')
                if page.locator('#closeSeason').count():page.locator('#ship').fill('0');page.click('#closeSeason')
            assert page.locator('.ending').inner_text()=='Ration shortfall'
            print('Same seed: all-fallow plan failed on season 2.')
            page.click('#guide');assert page.locator('dialog').is_visible();page.keyboard.press('Escape')
            def restore(raw):
                page.evaluate("(raw)=>localStorage.setItem('loam-lottery/v1',raw)",raw)
                page.reload()
            first=fixture['moves'][0]
            invalid=[['bean'],'bean','bean']
            for data in [
                {'seed':3,'moves':[first],'draft':invalid},
                {'seed':3,'moves':[first,{'picks':invalid,'shipped':0}],'draft':invalid},
            ]:
                restore(json.dumps(data))
                assert '02 / 06' in page.locator('.stage').inner_text()
                assert page.locator('#notice').inner_text()
                assert [page.locator('#plot'+str(i)).input_value() for i in range(3)]==['rye','millet','bean']
                assert '12' in page.locator('.split').inner_text()
                page.reload()
                assert not page.locator('#notice').inner_text()
            restore('{')
            assert 'unavailable' in page.locator('#notice').inner_text()
            assert page.locator('#plot0').is_visible()
            page.reload()
            assert not page.locator('#notice').inner_text()
            print('Malformed JSON recovered; invalid move suffix and malformed draft preserved the first valid season.')
            assert not errors,errors
            print('Guide, keyboard dismissal, new charter and 390px no-overflow checks passed.')
            chromium.close()
    finally:
        srv.shutdown();srv.server_close()
if __name__=='__main__': main()
