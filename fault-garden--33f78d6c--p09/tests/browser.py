"""Exercise actual controls in Chromium. Run with Python Playwright and CHROMIUM_BIN."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server = ThreadingHTTPServer(('127.0.0.1', int(os.environ.get('TEST_PORT','31709'))), partial(Handler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
URI = f'http://127.0.0.1:{server.server_port}/' 
BIN = os.environ.get('CHROMIUM_BIN', '/usr/bin/chromium')
def check(page, loc, text):
    assert text in page.locator(loc).inner_text(), (loc, page.locator(loc).inner_text(), text)
def plot(page, n):
    page.locator('#atlas').click()
    page.locator(f'[data-level="{n}"]').click()
def choose(page, w, d):
    page.locator(f'#well-{w}').click()
    page.locator(f'#dir-{d}').click()
def fire(page):
    page.locator('#fire').click()
def capture(page, name):
    page.wait_for_timeout(700)
    page.screenshot(path=ROOT/'evidence'/name, animations='disabled')
def visit(page):
    page.goto(URI)
    page.evaluate('document.fonts.ready')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=BIN, args=['--no-sandbox','--disable-dev-shm-usage'])
    desktop=browser.new_page(viewport={'width':1440,'height':900}, device_scale_factor=1)
    errors=[]
    desktop.on('pageerror',lambda e:errors.append(str(e)))
    visit(desktop)
    check(desktop,'#title','初醒之谷')
    choose(desktop,0,1)
    fire(desktop)
    check(desktop,'#preserves','受损')
    desktop.locator('#undo').click()
    check(desktop,'#buds','0 / 2')
    choose(desktop,0,0); fire(desktop)
    check(desktop,'#message','已复苏'); check(desktop,'#buds','2 / 2')
    capture(desktop,'desktop-v1.png')
    fire(desktop);check(desktop,'#title','弯月河床')
    choose(desktop,0,0);fire(desktop)
    desktop.reload();check(desktop,'#buds','2 / 3')
    desktop.locator('#replay').click()
    check(desktop,'#message','回放第 0 / 1')
    desktop.wait_for_timeout(620);check(desktop,'#message','回放第 1 / 1')
    desktop.locator('#replay').click()
    choose(desktop,0,5);fire(desktop);check(desktop,'#message','已复苏')
    routes=[[(1,4),(0,0)],[(0,0),(0,0),(1,5)],[(0,0),(0,0),(1,4),(2,1)]]
    for i,steps in enumerate(routes,2):
        plot(desktop,i)
        for w,d in steps:choose(desktop,w,d);fire(desktop)
        check(desktop,'#message','已复苏')
    fire(desktop)
    assert desktop.locator('.level-link:has-text("已复苏")').count()==5
    desktop.keyboard.press('Escape')
    desktop.locator('#restart').click()
    desktop.locator('[data-mapwell="1"]').click()
    assert desktop.locator('#well-1').get_attribute('aria-pressed')=='true'
    desktop.locator('#guide').focus();desktop.keyboard.press('Enter');assert desktop.locator('dialog').is_visible()
    desktop.keyboard.press('Escape')
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
                            device_scale_factor=1,reduced_motion='reduce')
    mobile.on('pageerror',lambda e:errors.append(str(e)))
    visit(mobile)
    plot(mobile,2)
    mobile.locator('#well-1').tap();mobile.locator('#dir-4').tap();mobile.locator('#fire').tap()
    check(mobile,'#message','页岩已松动')
    capture(mobile,'mobile-v1.png')
    mobile.locator('#undo').tap();check(mobile,'#buds','0 / 2')
    mobile.set_viewport_size({'width':320,'height':650})
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.evaluate('localStorage.setItem("fault-garden-session-v1", "{bad")')
    mobile.reload();check(mobile,'#title','初醒之谷')
    assert not errors, errors
    print('Chromium',browser.version)
    print('PASS: five wins through controls; preserve damage and undo; save/reload; replay, stop, restart, level history; SVG well; keyboard dialog; touch shale opening and undo; reduced motion; 320px overflow; corrupt save; no page errors.')
    browser.close()
