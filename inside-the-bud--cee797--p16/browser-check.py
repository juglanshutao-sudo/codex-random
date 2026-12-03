import json, os, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    page.screenshot(path=str(ROOT/'evidence/v3-desktop.png'),full_page=True)
    assert page.locator('#mode').inner_text()=='残局 / 分水岭'
    page.locator('[data-c="0"][data-i="1"]').click()
    page.locator('[data-c="0"][data-i="2"]').click()
    page.locator('#partition input').check()
    page.locator('#commit').click()
    assert page.locator('#cursor').inner_text()=='3 / 3'
    assert page.evaluate('book.moves.at(-1).mask')==1
    page.reload()
    assert page.locator('#cursor').inner_text()=='3 / 3'
    page.locator('#prev').click()
    assert page.locator('#cursor').inner_text()=='2 / 3'
    page.locator('#next').click()
    page.locator('#library').click()
    page.locator('[data-p=last]').click()
    page.locator('#faceNav select').select_option('3')
    page.locator('[data-c="0"][data-i="0"]').focus()
    page.keyboard.press('Enter')
    page.locator('[data-c="0"][data-i="1"]').focus()
    page.keyboard.press('Space')
    page.locator('#commit').click()
    assert page.locator('#turn').inner_text()=='乙方获胜'
    page.locator('#exchange').click()
    record=page.locator('#notation').input_value()
    (ROOT/'demos/last-win.json').write_text(json.dumps(json.loads(record),indent=2)+'\n')
    page.locator('#notation').fill('{"format":"bad"}')
    page.locator('#load').click()
    assert '错误' in page.locator('#err').inner_text()
    page.locator('#notation').fill(record)
    page.locator('#load').click()
    assert page.locator('#turn').inner_text()=='乙方获胜'
    page.locator('#new').click()
    page.locator('#n').select_option('1')
    page.locator('#start').click()
    for count in range(2):
        page.locator('#paper [data-c]').first.click()
        page.locator('#paper [data-c]').first.click()
        page.locator('#commit').click()
    assert page.locator('#turn').inner_text()=='乙方获胜'
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(url)
    mobile.screenshot(path=str(ROOT/'evidence/v3-mobile.png'),full_page=True)
    mobile.locator('[data-c="0"][data-i="1"]').tap()
    mobile.locator('[data-c="0"][data-i="2"]').tap()
    mobile.locator('#partition input').check()
    mobile.screenshot(path=str(ROOT/'evidence/v3-mobile-preview.png'),full_page=True)
    mobile.locator('#commit').tap()
    assert mobile.locator('#cursor').inner_text()=='3 / 3'
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not errors,errors
    print(json.dumps({'chromium':browser.version,'desktop':[1360,900],'mobile':[390,844],'flow':['partition','reload','seek','last-puzzle','keyboard-finish','invalid-import','valid-import','one-seed-match','mobile-tap'],'errors':errors},indent=2))
    browser.close()
