"""Exercise public controls in a real Chromium. Writes only into the supplied evidence folder."""
import json
import os
import shutil
import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'

def open_game(page):
    try:
        page.goto(url,wait_until='domcontentloaded',timeout=4000)
        page.wait_for_selector('[data-cell]',timeout=2000)
        return 'HTTP'
    except Exception:
        # Some managed browser builds restrict URL navigation. Keep the application
        # intact and supply its exact bytes to a blank tab for an offline playtest.
        html=re.sub(r'<script defer src="[^"]+"></script>', '', (root/'index.html').read_text())
        html=html.replace('<link rel="stylesheet" href="style.css">', '<style>'+(root/'style.css').read_text()+'</style>')
        page.set_content(html)
        for name in ('engine.js','app.js'):
            page.add_script_tag(content=(root/name).read_text())
        return 'in-memory'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),
                                args=['--disable-crashpad-for-testing'])
    ctx = browser.new_context(viewport={'width': 1280, 'height': 850}, device_scale_factor=1)
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    transport=open_game(pg)
    pg.locator('[data-pitch="2"]').click()
    pg.locator('[data-dir="-1"]').click()
    pg.locator('[data-cell="0"]').click()
    assert pg.locator('#calc').inner_text() == '3×2 + 7 + 5 = 18'
    pg.locator('#place').click()
    pg.wait_for_function("document.querySelectorAll('.entry').length===2")
    if transport=='HTTP':
        pg.reload()
        assert pg.locator('.entry').count()==2
    pg.locator('[data-cell="0"]').click()
    assert pg.locator('#place').is_disabled()
    def legal():
        for btn in pg.locator('#pitches button').all():
            btn.click()
            for direction in pg.locator('#dirs button').all():
                direction.click()
                for cell in pg.locator('.tooth:not(.o0):not(.o1)').all():
                    cell.click()
                    if pg.locator('#place').is_enabled():
                        return
        raise AssertionError('no legal move through UI')
    legal()
    pg.locator('#stageName').click()
    pg.screenshot(path=out/'desktop.png')
    for stage in range(3):
        for _ in range(5):
            pg.wait_for_function("!document.querySelector('#endControls').hidden || document.querySelector('#turnText').textContent !== '电脑正在落齿…'")
            if pg.locator('#endControls').is_visible():
                break
            legal()
            pg.locator('#place').click()
        assert pg.locator('#endControls').is_visible()
        if stage<2:
            pg.locator('#nextBtn').click()
    result=pg.locator('#standing').inner_text()
    pg.screenshot(path=out/'finish.png')
    pg.locator('#recordsBtn').click()
    with pg.expect_download() as download:
        pg.locator('#export').click()
    download.value.save_as(out/'campaign.json')
    pg.locator('#file').set_input_files(out/'campaign.json')
    pg.wait_for_selector('#fwdStep')
    steps=0
    while pg.locator('#fwdStep').is_enabled():
        pg.locator('#fwdStep').click()
        steps+=1
    final_scores=[int(pg.locator('#score'+str(i)).inner_text()) for i in range(2)]
    pg.locator('#nextBtn').click()
    assert final_scores == [int(pg.locator('#score'+str(i)).inner_text()) for i in range(2)]
    pg.locator('#recordsBtn').click()
    pg.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"format":"invalid"}'})
    pg.wait_for_function("document.querySelector('#fileMsg').textContent.includes('无法打开')")
    pg.locator('#closeModal').click()
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    screen=mobile.new_page()
    open_game(screen)
    screen.locator('#newBtn').tap()
    screen.locator('#duoMode').tap()
    for idx in [0,3]:
        screen.locator('[data-cell="'+str(idx)+'"]').tap()
        screen.locator('#place').tap()
    screen.locator('[data-cell="8"]').tap()
    screen.locator('[data-dir="-1"]').tap()
    assert screen.locator('#place').is_enabled()
    width=screen.evaluate("document.documentElement.scrollWidth")
    assert width==390
    screen.evaluate("window.scrollTo(0,0)")
    screen.screenshot(path=out/'mobile.png',full_page=True)
    assert not errors, errors
    print(json.dumps(dict(browser=browser.version,transport=transport,refreshRestoration=(transport=='HTTP'),desktop=[1280,850],mobile=[390,844],
           mobileDocumentWidth=width,exportedTurns=[len(x) for x in json.loads((out/'campaign.json').read_text())['rounds']],
           result=result,finalScores=final_scores,replaySteps=steps,uncaughtErrors=errors),
           ensure_ascii=False,indent=2))
    browser.close()
