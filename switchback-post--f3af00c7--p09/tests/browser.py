"""Serve from an interior URL and exercise visible desktop/phone controls.
Usage: python tests/browser.py [--capture]; set CHROMIUM for a custom binary."""
import argparse
import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--capture',action='store_true');opts=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',43109),partial(Quiet,directory=str(root.parent)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'+quote(root.name)+'/'
def optimal(id):return json.loads((root/'examples'/f'{id}-optimal.json').read_text())
try:
 with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1344,'height':900},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
    page.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
    page.goto(url);page.wait_for_selector('#pad button')
    keymap='qweasdzxc'
    for i,(ax,ay) in enumerate(optimal('salt')['actions']):
        page.keyboard.press(keymap[(ay+1)*3+ax+1])
        if i==3 and opts.capture:page.screenshot(path=root/'evidence'/'desktop.png')
    assert '已投递' in page.locator('#message').inner_text()
    page.reload();assert '已投递' in page.locator('#message').inner_text()
    page.locator('#own').click();page.locator('#next').click()
    assert page.locator('#count').inner_text()=='1'
    page.locator('#return').click();page.locator('#reset').click()
    page.locator('#paper summary').click();page.locator('#points').fill('2,9\n9,9')
    page.locator('#load').click();assert '失败' in page.locator('#inputMsg').inner_text()
    page.locator('#points').fill('2,9\n1,9\n-1,9');page.locator('#load').click()
    assert '越界' in page.locator('#message').inner_text()
    with page.expect_download() as dl:page.locator('#copy').click()
    assert Path(dl.value.path()).read_text()=='2,9\n1,9\n-1,9\n'
    page.locator('#course').select_option('exchange');page.locator('#show').click()
    for _ in optimal('exchange')['actions']:page.locator('#next').click()
    assert '已投递' in page.locator('#message').inner_text()
    page.locator('#return').click();assert page.locator('#count').inner_text()=='0'
    phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce').new_page()
    phone.goto(url);phone.locator('#pad button').nth(5).tap()
    assert phone.locator('#count').inner_text()=='1'
    assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if opts.capture:phone.screenshot(path=root/'evidence'/'mobile.png')
    page.goto(url+'print.html');assert page.locator('.paper').count()==6
    if opts.capture:page.pdf(path=root/'examples'/'route-book.pdf',prefer_css_page_size=True,print_background=True)
    assert not errors,errors
    print('Browser: keyboard winning route, reload, replay, failed input, crash, download, 19-step playback, mobile touch, six print sheets. PASS')
    browser.close()
finally:server.shutdown()
