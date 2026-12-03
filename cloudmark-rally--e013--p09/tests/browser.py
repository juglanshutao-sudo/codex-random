"""Exercise the public HTTP entry. Requires Playwright and a host Chromium binary."""
import json,shutil,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
evidence=ROOT/'evidence'
row=json.loads((evidence/'v0-courses.json').read_text())[8]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1)
    page=ctx.new_page(); errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url);page.wait_for_selector('#map .gridkey')
    assert page.locator('#alt').inner_text().replace(' ','').startswith('700')
    page.screenshot(path=evidence/'desktop-start.png',full_page=True)
    for i,move in enumerate(row['route']):
        if move==6:page.locator('#circle').click()
        elif i==0:page.keyboard.press(['q','e','d','c','z','a'][move])
        else:page.locator('[data-action="'+str(move)+'"]').click()
        if i==3:page.screenshot(path=evidence/'desktop-flight.png',full_page=True)
    assert page.locator('#status').inner_text()=='完赛'
    page.screenshot(path=evidence/'desktop-finish.png',full_page=True)
    page.locator('#replay').click()
    assert '回放 0' in page.locator('#status').inner_text()
    page.locator('#circle').click();page.locator('#reset').click();page.locator('#replay').click()
    page.reload();assert page.locator('#status').inner_text()=='完赛'
    page.locator('#reset').click();page.locator('#confirm').click()
    for _ in range(7):page.locator('#circle').click()
    assert page.locator('#status').inner_text()=='迫降'
    page.screenshot(path=evidence/'desktop-landing.png',full_page=True)
    page.locator('#reset').click();page.locator('#confirm').click()
    page.keyboard.press('e')
    for _ in range(27):page.locator('#circle').click()
    assert page.locator('#status').inner_text()=='日落封场'
    page.locator('#courses').click();page.locator('#seed').fill('96');page.locator('#courseform button').click()
    assert '096' in page.locator('#number').inner_text()
    page.locator('#help').click();assert page.locator('#dialog').is_visible();page.keyboard.press('Escape')
    ctx.close()
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mp=mobile.new_page();mp.goto(url)
    mp.locator('[data-action="1"]').tap()
    mp.locator('#forecast').tap();assert mp.locator('#forecast').get_attribute('aria-pressed')=='false'
    mp.locator('#forecast').tap();mp.locator('#circle').tap()
    assert mp.locator('#turn').inner_text().startswith('02')
    assert mp.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
    mp.screenshot(path=evidence/'mobile-flight.png',full_page=True)
    assert not errors,errors
    print('Chromium',browser.version,'passed desktop keyboard + pointer win, replay stepping, persistence, forced landing, sunset, course switch, help; mobile touch glide, forecast, orbit and width check.')
    print('Captured',', '.join(p.name for p in sorted(evidence.glob('*.png'))))
    browser.close()
server.shutdown();server.server_close()
