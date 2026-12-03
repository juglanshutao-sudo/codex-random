"""Exercise the production interface through actual Chromium mouse, keyboard and touch input."""
import argparse
import functools
import json
import os
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SAVED = 'chamber-arrows.table.v1'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def check(output):
    fixture = json.loads((ROOT/'examples/compact-game.json').read_text())
    cert = json.loads((ROOT/'examples/certificates.json').read_text())
    http = ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=http.serve_forever,daemon=True).start()
    url = 'http://127.0.0.1:'+str(http.server_port)+'/'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN') or shutil.which('chromium'),args=['--disable-dev-shm-usage'])
        desktop = browser.new_context(viewport={'width':1280,'height':960},device_scale_factor=1)
        page = desktop.new_page()
        errors = []
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(url)
        piece = lambda i: page.locator('[data-i="'+str(i)+'"]')
        history = lambda: page.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',SAVED)
        def select_table(id):
            page.select_option('#tableChoice',id)
            if page.locator('#yes').is_visible(): page.click('#yes')
        def play(m):
            for i in m: piece(i).click()
        page.locator('#board button').first.wait_for()
        assert page.locator('#board button').count() == 36
        piece(0).click()
        assert '请先选择' in page.inner_text('#instruction')
        for i,m in enumerate(fixture['history']):
            play(m)
            assert history()['cursor']==i+1
            if i==5:
                # A real pending arrow, with its legal sites shown.
                a,b,_=fixture['history'][6]
                piece(a).click(); piece(b).click()
                assert page.evaluate("document.querySelector('#board').getBoundingClientRect().right < document.querySelector('.board-frame').getBoundingClientRect().right")
                assert page.evaluate("[...document.querySelectorAll('.wall')].every(w=>w.getBoundingClientRect().bottom <= w.parentElement.getBoundingClientRect().bottom)")
                page.screenshot(path=str(output/'desktop.png'),full_page=True)
                page.click('#cancel')
        assert '获胜' in page.inner_text('#turn')
        print('Chromium',browser.version, 'mouse standard compact opening to terminal:',len(fixture['history']),page.inner_text('#turn'))
        page.click('#undo'); assert history()['cursor']==len(fixture['history'])-1
        page.reload(); assert page.locator('#redo').is_enabled()
        page.click('#redo')
        with page.expect_download() as dl: page.click('#exporter')
        payload=json.loads(Path(dl.value.path()).read_text())
        assert payload == fixture
        page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":0}'})
        page.wait_for_function("document.querySelector('#saveStatus').textContent.includes('失败')")
        assert history() == fixture
        page.click('#restart');page.click('#yes')
        page.locator('#file').set_input_files(str(ROOT/'examples/compact-game.json'))
        page.wait_for_function("document.querySelector('#turn').textContent.includes('获胜')")
        assert history() == fixture
        select_table('keyhole')
        page.click('#certificate')
        assert '3 手' in page.inner_text('#dialogBody')
        page.click('#loadLine')
        for _ in cert['keyhole']['line']: page.click('#redo')
        assert '白方获胜' in page.inner_text('#turn')
        select_table('divide')
        page.select_option('#opponent','bot')
        play(cert['divide']['line'][0])
        page.wait_for_function("document.querySelector('#logCount').textContent.startsWith('2 / 2')")
        print('Browser verified export / valid and invalid import / undo+reload / certificate line / bot reply')
        # Confirm a real rebranch removes the old continuation.
        page.select_option('#opponent','local')
        page.click('#undo');page.click('#undo')
        alt=next(x['move'] for x in cert['divide']['alternatives'] if x['move']!=cert['divide']['line'][0])
        play(alt);assert history()['history']==[alt]
        page.click('#certificate')
        assert '黑方可强制获胜' in page.inner_text('#dialogBody') or '白方可强制获胜' in page.inner_text('#dialogBody')
        page.click('#closeDialog')
        select_table('classic')
        assert page.locator('#board button').count()==100
        piece(93).focus();page.keyboard.press('Enter');page.keyboard.press('ArrowUp');page.keyboard.press('Space')
        page.keyboard.press('ArrowDown');page.keyboard.press('Enter')
        assert history()['history']==[[93,83,93]]
        print('Classic keyboard move d1–d2/d1; full 10x10 controls and vacated-origin arrow verified')
        # Play a full standard game against the local opponent with a distinct white policy.
        page.select_option('#opponent','bot')
        page.wait_for_function("document.querySelector('#logCount').textContent.startsWith('2 / 2')")
        for _ in range(46):
            if '获胜' in page.inner_text('#turn'):
                break
            snap=history()
            js="import {position} from './storage.mjs';import {moves,mobile} from './engine.mjs';const s=JSON.parse(process.argv[1]);const {board,side}=position(s);const m=moves(board,side); console.log(JSON.stringify(m[Math.floor(m.length/2)]));"
            move=json.loads(subprocess.check_output(['node','--input-type=module','-e',js,json.dumps(snap)],cwd=ROOT,text=True))
            play(move)
            page.wait_for_function("document.querySelector('#turn').textContent.includes('获胜') || document.querySelector('#turn').textContent.includes('白方走棋')")
        assert '获胜' in page.inner_text('#turn')
        print('Standard 10×10 opening to terminal:',history()['cursor'],'plies,',page.inner_text('#turn'))
        phone=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
        small=phone.new_page();small.goto(url)
        for m in fixture['history'][:4]:
            for i in m: small.locator('[data-i="'+str(i)+'"]').tap()
        small.click('#map')
        assert small.evaluate('document.documentElement.scrollWidth<=innerWidth')
        small.evaluate('window.scrollTo(0,0)')
        small.screenshot(path=str(output/'mobile.png'),full_page=True)
        assert small.evaluate("[...document.querySelectorAll('.wall')].every(w=> w.getBoundingClientRect().bottom <= w.parentElement.getBoundingClientRect().bottom)")
        print('390×844 touch: four plies, chamber overlay, walls fit cells, no horizontal overflow.')
        assert not errors, errors
        print('No uncaught client errors.')
        browser.close()
    http.shutdown()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'evidence')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    check(args.output)
