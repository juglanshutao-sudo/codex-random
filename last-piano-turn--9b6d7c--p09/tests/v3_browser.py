"""Inspect a recorded detour without changing the live game or export."""
from browser import Quiet,ROOT
from http.server import ThreadingHTTPServer
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from pathlib import Path
import json,shutil

def run():
    with ThreadingHTTPServer(('127.0.0.1',7409),partial(Quiet,directory=ROOT)) as server,sync_playwright() as pw,TemporaryDirectory() as temp:
        Thread(target=server.serve_forever,daemon=True).start()
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        p=b.new_page(viewport=dict(width=1280,height=860))
        p.goto('http://127.0.0.1:7409')
        assert not p.locator('#studyCost').is_visible()
        for a in ['U','D','R','R','R','D']:
            p.locator('#move'+a).click()
        p.locator('#K').click();p.locator('#cw').click();p.locator('#next').click()
        def download(page,path):
            with page.expect_download() as f:page.locator('#save').click()
            f.value.save_as(path)
        demo=ROOT/'demo/study-detour.json'
        download(p,demo)
        assert json.loads(demo.read_text())['acts']==[['U','D','R','R','R','D','K+'],[]]
        def inspect(page):
            page.locator('#study summary').click()
            page.wait_for_function("document.querySelector('#studyCost').textContent.includes('步')")
            assert '9 步' in page.locator('#studyCost').inner_text()
            page.locator('#studyAct').select_option('0')
            assert '已落位' in page.locator('#studyCost').inner_text()
            assert page.locator('#choices button').count()==0
            page.locator('#studyCursor').focus()
            page.keyboard.press('Home')
            assert '5 步' in page.locator('#studyCost').inner_text()
            assert '上移' in page.locator('#studyActual').inner_text()
            assert '多走 2 步' in page.locator('[data-action="U"]').inner_text()
            assert '最短路线' in page.locator('[data-action="R"]').inner_text()
            page.locator('[data-action="T+"]').click()
            assert 'C4' in page.locator('#studyNote').inner_text() and '无法执行' in page.locator('#studyNote').inner_text()
            page.locator('[data-action="U"]').click()
            assert '6 步' in page.locator('#studyNote').inner_text()
            assert page.locator('#title').inner_text()=='借光读谱' and page.locator('#step').inner_text()=='00 步'
        inspect(p)
        p.locator('#study').screenshot(path=ROOT/'evidence/v3-study.png')
        p.locator('#studyNext').click()
        assert '6 步' in p.locator('#studyCost').inner_text()
        p.locator('#studyLive').click()
        assert '9 步' in p.locator('#studyCost').inner_text()
        out=Path(temp)/'roundtrip.json';download(p,out)
        assert out.read_bytes()==demo.read_bytes()
        mobile=b.new_page(viewport=dict(width=375,height=812),is_mobile=True,has_touch=True)
        mobile.goto('http://127.0.0.1:7409')
        mobile.locator('#file').set_input_files(demo)
        mobile.wait_for_function("document.querySelector('#filemsg').textContent.includes('恢复')")
        inspect(mobile)
        mobile.locator('[data-action="R"]').tap()
        assert '4 步' in mobile.locator('#studyNote').inner_text()
        assert mobile.evaluate('document.documentElement.scrollWidth')==375
        mobile.locator('#study').screenshot(path=ROOT/'evidence/v3-study-mobile.png')
        print('Chromium',b.version,'1280×860 and 375×812: seven-step first act and second-act start exported. At act I, step 0: original U adds 2; R stays shortest; T+ blocked at C4. Simulated remaining 6 versus 4. Live act II unchanged at step 0. Export bytes identical after study. Download reopened and studied on mobile.')
        b.close();server.shutdown()
if __name__=='__main__':run()
