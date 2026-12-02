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
    capture(desktop,'desktop-final-win.png')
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
    plot(desktop,2)
    desktop.locator('#restart').click()
    desktop.locator('#hint').click()
    check(desktop,'#dialogTitle','一步提示')
    check(desktop,'#dialogBody','B 井 · 西北')
    check(desktop,'#dialogBody','松动 1 块页岩')
    desktop.keyboard.press('Escape')
    assert desktop.locator('#well-0').get_attribute('aria-pressed')=='true'
    desktop.locator('#hint').click()
    desktop.locator('#applyTip').click()
    check(desktop,'#shots','2 / 2')
    check(desktop,'#message','B 井向西北')
    assert desktop.locator('[data-end="0,0"]').count()==1
    capture(desktop,'desktop-final-preview.png')
    choose(desktop,0,0); fire(desktop)
    desktop.locator('#hint').click()
    check(desktop,'#dialogBody','撤销 1 次释放')
    desktop.keyboard.press('Escape')
    choose(desktop,1,4);fire(desktop)
    check(desktop,'#preserves','受损')
    desktop.locator('#hint').click()
    check(desktop,'#dialogBody','撤销 2 次释放')
    desktop.locator('#rewindTip').click()
    check(desktop,'#shots','2 / 2')
    for _ in range(2):
        desktop.locator('#hint').click();desktop.locator('#applyTip').click();fire(desktop)
    check(desktop,'#message','已复苏')
    assert desktop.locator('#hint').is_disabled()
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
                            device_scale_factor=1,reduced_motion='reduce')
    mobile.on('pageerror',lambda e:errors.append(str(e)))
    visit(mobile)
    plot(mobile,2)
    mobile.locator('#well-1').tap();mobile.locator('#dir-4').tap();mobile.locator('#fire').tap()
    check(mobile,'#message','页岩已松动')
    mobile.reload()
    assert mobile.locator('#well-1').get_attribute('aria-pressed')=='true', 'committed B was lost on reload'
    assert mobile.locator('#dir-4').get_attribute('aria-pressed')=='true'
    plot(mobile,1);plot(mobile,2)
    assert mobile.locator('#well-1').get_attribute('aria-pressed')=='true'
    mobile.locator('#well-0').tap();mobile.locator('#dir-0').tap()
    mobile.reload()
    check(mobile,'#message','虚线预判')
    check(mobile,'#previous','B 井 · 西北')
    plot(mobile,0);plot(mobile,2)
    assert mobile.locator('#dir-0').get_attribute('aria-pressed')=='true'
    check(mobile,'#message','虚线预判')
    assert mobile.locator('[data-mapwell="0"][aria-pressed="true"] .well-tag text').bounding_box()['height']>=12
    assert mobile.locator('[data-end="3,0"]').count()==1
    mobile.locator('#replay').tap();mobile.wait_for_timeout(1750)
    check(mobile,'#message','虚线预判')
    check(mobile,'#previous','B 井 · 西北')
    capture(mobile,'mobile-final-preview.png')
    mobile.locator('#fire').tap()
    check(mobile,'#message','已复苏')
    mobile.locator('#undo').tap()
    mobile.locator('#undo').tap();check(mobile,'#buds','0 / 2')
    mobile.set_viewport_size({'width':320,'height':650})
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.evaluate('localStorage.setItem("fault-garden-session-v1", "{bad")')
    mobile.reload();check(mobile,'#title','初醒之谷')
    mobile.evaluate("""localStorage.setItem('fault-garden-session-v1', JSON.stringify({v:1,index:2,paths:[[],[],[[1,4]]],best:[]}))""")
    mobile.reload()
    assert mobile.locator('#well-1').get_attribute('aria-pressed')=='true'
    assert mobile.locator('[data-mapwell="1"]').get_attribute('aria-pressed')=='true'
    check(mobile,'#message','实线轨迹')
    check(mobile,'#message','B 井向西北')
    plot(mobile,1);plot(mobile,2)
    check(mobile,'#message','B 井向西北')
    mobile.locator('#replay').tap()
    mobile.wait_for_timeout(1700)
    check(mobile,'#message','B 井向西北')
    mobile.locator('#fire').tap()
    check(mobile,'#preserves','受损')
    assert not errors, errors
    print('Chromium',browser.version)
    print('PASS: five wins through controls; preserve damage and undo; save/reload; replay, stop, restart, level history; SVG well; keyboard dialog; touch shale opening and undo; reduced motion; 320px overflow; corrupt save; no page errors.')
    print('PASS V2: old committed B/NW restored, atlas + replay + actual cast agree; pending A/E preview and prior release survive reload and atlas. Mobile map marks endpoints.')
    print('PASS V3: dismissed hint preserves pending choice; apply previews exactly one move for free; one- and two-step rewind explanations match actual state; rewind and two suggested releases win; no hint after victory. Mobile well glyph height >=12 CSS px, on-board endpoint matches cast.')
    browser.close()
