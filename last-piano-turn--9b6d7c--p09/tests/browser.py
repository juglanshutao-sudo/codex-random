"""UI-only acceptance. Replays are computed independently; all actions click real controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from enumerate import ROOT,enumerate_all,graph,paths,load
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import json,shutil

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def check():
    cases=enumerate_all()
    with ThreadingHTTPServer(('127.0.0.1',7409),partial(Quiet,directory=ROOT)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        run_ui(cases)
        server.shutdown()

def run_ui(cases):
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=b.new_page(viewport={'width':1280,'height':860},device_scale_factor=1)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        url='http://127.0.0.1:7409/'
        page.goto(url)
        assert '圆点' in page.locator('#status').inner_text()
        page.screenshot(path=ROOT/'evidence/desktop.png',full_page=True)
        page.locator('#moveR').click()
        assert '01' in page.locator('#step').inner_text()
        page.keyboard.press('z')
        assert '00' in page.locator('#step').inner_text()
        mobile=b.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True)
        mobile.goto(url)
        mobile.locator('#moveR').tap()
        mobile.locator('#undo').tap()
        assert mobile.evaluate('document.documentElement.scrollWidth')==375
        mobile.screenshot(path=ROOT/'evidence/mobile.png',full_page=True)
        mobile.close()
        # Show the swept diagonal blocker while the destination itself is free.
        page.locator('#cw').click()
        assert '扫角' in page.locator('#status').inner_text()
        page.screenshot(path=ROOT/'evidence/corner.png',full_page=True)
        l0=load()[0]
        s0=tuple(map(tuple,l0['start']))
        backwards=tuple(map(tuple,l0['goal'][::-1]))
        reverse_path=paths(graph(l0['rows']),s0)[backwards]
        def click_action(a):
            if len(a)==1: page.locator('#move'+a).click()
            else:
                page.locator('#'+a[0]).click()
                page.locator('#cw' if a[1]=='+' else '#ccw').click()
        for a in reverse_path:click_action(a)
        assert '朝向相反' in page.locator('#status').inner_text() and not page.locator('#next').is_visible()
        for _ in reverse_path:page.locator('#undo').click()
        for i,l in enumerate(cases):
            for a in l['moves']:
                click_action(a)
            assert page.locator('#next').is_visible(),(i,page.locator('#status').inner_text())
            if i==2:
                page.screenshot(path=ROOT/'evidence/backstage.png',full_page=True)
                with page.expect_download() as out:page.locator('#save').click()
                out.value.save_as(ROOT/'demo/three-acts.json')
                page.reload()
                assert page.locator('#next').is_visible()
            page.locator('#next').click()
            if i==3:
                with page.expect_download() as out:page.locator('#save').click()
                out.value.save_as(ROOT/'demo/act-five-start.json')
        assert page.locator('#ending').is_visible()
        page.screenshot(path=ROOT/'evidence/ending.png',full_page=True)
        with page.expect_download() as out:page.locator('#save').click()
        out.value.save_as(ROOT/'demo/curtain-call.json')
        page.locator('#again').click()
        page.locator('#file').set_input_files(ROOT/'demo/three-acts.json')
        page.wait_for_function("document.querySelector('#filemsg').textContent.includes('恢复')")
        assert page.locator('#title').inner_text()=='幕布的背面'
        bad=Path(tmp)/'bad.json'
        bad.write_text(json.dumps({'format':'last-piano-turn/1','acts':[['L','L']],'ended':False}))
        page.locator('#file').set_input_files(bad)
        page.wait_for_function("document.querySelector('#filemsg').textContent.includes('失败')")
        assert page.locator('#title').inner_text()=='幕布的背面'
        page.locator('#file').set_input_files(ROOT/'demo/curtain-call.json')
        page.wait_for_selector('#ending')
        assert not errors,errors
        print('Browser',b.version,'local HTTP, desktop 1280×860 and touch 375×812.')
        print('Five chapters solved through controls:',[x['shortest'] for x in cases])
        print('First hint, corner blocked, undo, touch, downloads, reload, invalid import transaction, valid imports and ending verified.')
        b.close()
if __name__=='__main__':check()
