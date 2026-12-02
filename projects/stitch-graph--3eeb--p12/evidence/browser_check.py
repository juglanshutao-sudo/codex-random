"""Local file flow, screenshots; requires Playwright and Chromium."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('prefix',default='v1',nargs='?')
args=parser.parse_args()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root/'examples/shorebird-job')))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for w,h,device in [(1230,860,'desktop'),(390,844,'mobile')]:
        page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.evaluate('document.fonts.ready')
        page.wait_for_selector('canvas')
        old=page.locator('#position').inner_text()
        if args.prefix=='v3':
            page.locator('summary').click()
            page.locator('[data-seek]').nth(6).click()
            assert '第 7 区' in page.locator('#position').inner_text()
            page.locator('summary').click()
            page.locator('#progress').focus()
            page.keyboard.press('End')
            with page.expect_download() as download:
                page.locator('a[href="pattern.dst"]').click()
            assert Path(download.value.path()).read_bytes()==(root/'examples/shorebird-job/pattern.dst').read_bytes()
        page.locator('#prev').click()
        assert old!=page.locator('#position').inner_text()
        page.locator('#jumps').check()
        page.locator('#repeats').check()
        page.locator('#progress').focus()
        page.keyboard.press('Home')
        assert page.locator('#prev').is_disabled()
        page.keyboard.press('End')
        assert page.locator('#next').is_disabled()
        if args.prefix!='v1':
            page.locator('header').click()
            page.evaluate('scrollTo(0,0)')
            page.screenshot(path=str(root/f'evidence/{args.prefix}-{device}-paths.png'),full_page=True)
        page.locator('#jumps').uncheck()
        page.locator('#repeats').uncheck()
        page.locator('header').click()
        page.evaluate('scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors,errors
        page.screenshot(path=str(root/f'evidence/{args.prefix}-{device}.png'),full_page=True)
        print(device,w,h,old,'keyboard and toggles OK')
        page.close()
    browser.close()

server.shutdown()
