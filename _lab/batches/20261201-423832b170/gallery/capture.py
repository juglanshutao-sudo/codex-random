"""Exercise compact touch and capture the catalogue in system Chromium."""
import argparse
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from build import HERE, ROOT

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--prefix',default='final')
args=parser.parse_args()
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)+'/'+str(HERE.relative_to(ROOT))+'/index.html'
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for mobile in (False,True):
        context=browser.new_context(viewport={"width":390 if mobile else 1280,"height":844 if mobile else 880},is_mobile=mobile,has_touch=mobile,reduced_motion="reduce")
        page=context.new_page();errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url);page.wait_for_function("document.querySelector('#media img')?.naturalWidth>0")
        page.evaluate('document.fonts.ready')
        page.screenshot(path=HERE/'evidence'/(args.prefix+('-mobile' if mobile else '-desktop')+'.png'))
        if mobile:
            page.locator('#toggle').tap();page.screenshot(path=HERE/'evidence'/(args.prefix+'-mobile-picker.png'))
            page.locator('#query').fill('Kayles');page.locator('.item').tap()
            assert page.locator('#slot').inner_text()=='P10'
            assert page.locator('#toggle').get_attribute('aria-expanded')=='false'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        else:
            page.locator('#query').fill('卡农');page.locator('.item').click()
            page.wait_for_function("document.querySelector('audio')?.readyState>=1")
            page.locator("audio").evaluate("a=>{a.play().catch(e=>a.dataset.error=e.message);}")
            page.wait_for_function("document.querySelector('audio')?.currentTime>0")
            page.locator("audio").evaluate("a=>a.pause()")
            page.screenshot(path=HERE/'evidence'/(args.prefix+'-audio.png'))
        assert not errors,errors
        context.close()
    browser.close();server.shutdown()
    print('Chromium 1280×880 desktop, 390×844 touch. Actual image loaded and native WAV playback advanced; compact picker search, tap and collapse passed.')
