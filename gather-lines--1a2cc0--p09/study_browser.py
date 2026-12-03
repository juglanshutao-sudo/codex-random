"""Exercise tactical study from a new position and a saved game's history."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
out=Path(os.environ.get('GATHER_SHOTS',root/'evidence'));out.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for label,width,height in [('desktop',1280,920),('mobile',375,667)]:
        page=browser.new_page(viewport={'width':width,'height':height},has_touch=label=='mobile')
        errors=[];page.on('pageerror',lambda err: errors.append(str(err)))
        page.goto(f'http://127.0.0.1:{srv.server_port}/index.html')
        page.locator('#setup').select_option('defense')
        page.locator('#studyOpen').click()
        assert '28 种合法着' in page.locator('#studySummary').inner_text()
        page.locator('#candidate').select_option(label='e1-f2 · 留下胜着')
        assert page.locator('#reply option:checked').inner_text()=='a5-d5 · 胜着'
        page.locator('[data-frame="2"]').click()
        assert '朱砂胜' in page.locator('#studyCaption').inner_text()
        for sel in ['#studyClose','#candidate','#reply','[data-frame="2"]','#studyCaption']:
            box=page.locator(sel).bounding_box()
            assert box['y']>=0 and box['y']+box['height']<=height,(label,sel,box)
        page.screenshot(path=out/f'v3-{label}.png')
        page.locator('#candidate').select_option(label='d5-g8 · 挡住一手')
        assert '0 着能立即获胜' in page.locator('#verdict').inner_text()
        page.locator('[data-frame="0"]').click()
        assert '原局' in page.locator('#studyCaption').inner_text()
        page.keyboard.press('Escape')
        assert page.locator('#cursor').inner_text()=='0 / 0'
        page.locator('#file').set_input_files(str(root/'examples'/'defense.json'))
        page.wait_for_function("document.querySelector('#cursor').textContent==='2 / 2'")
        assert page.locator('#turnHeading').inner_text()=='朱砂胜'
        assert page.locator('#studyOpen').is_disabled()
        page.locator('#prev').click();page.locator('#prev').click()
        page.locator('#studyOpen').click()
        page.locator('#candidate').select_option(label='e6-f5 · 挡住一手')
        page.locator('#studyClose').click()
        assert page.locator('#cursor').inner_text()=='0 / 2'
        page.locator('#live').click()
        assert page.locator('#turnHeading').inner_text()=='朱砂胜'
        assert not errors,errors
        print(f'{width}×{height}: preview winning reply, compare defense, inspect original frame, preserve journal, replay exact two-ply game, analyze from history, restore terminal result. PASS')
        page.close()
    browser.close()
srv.shutdown()
