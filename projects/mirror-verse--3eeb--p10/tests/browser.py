"""Browser integration and reproducible screenshots. Set CHROMIUM if necessary."""
import argparse
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class LocalFile(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run(stage, url):
    with sync_playwright() as pc:
        browser=pc.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        report=[]
        for name,w,h in [('desktop',1280,840),('mobile',390,844),('compact',320,690)]:
            page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=name!='desktop',has_touch=name!='desktop')
            errors=[]; requests=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.on('request',lambda r: requests.append(r.url))
            page.goto(url)
            page.evaluate('document.fonts.ready')
            assert page.get_by_role('heading',name='投递簿').is_visible()
            assert page.locator('#verses > button').count()==7
            if name=='desktop':
                page.screenshot(path=ROOT/f'evidence/{stage}-desktop.png')
            page.locator('.verse').nth(1).click()
            assert '第 6 行' in page.locator('#comparison').inner_text()
            page.locator('#comparison .jump').click()
            assert page.locator('.verse[aria-pressed=true]').evaluate('(e)=>e===document.activeElement')
            assert page.locator('.verse[aria-pressed=true] .num').inner_text()=='06'
            assert '第 2 行' in page.locator('#comparison').inner_text()
            page.locator('#toc button').nth(1).click()
            page.locator('#back').click()
            page.locator('.verse').last.click()
            assert page.locator('#comparison .paired').inner_text()=='母亲教我。'
            assert page.locator('.verse').last.inner_text().endswith('我教母亲。')
            if name=='mobile':
                page.screenshot(path=ROOT/f'evidence/{stage}-mobile.png')
            page.locator('.verse').first.focus(); page.keyboard.press('End')
            assert page.locator('.verse').last.evaluate('(e)=>e===document.activeElement')
            page.locator('#spread-open').click()
            assert page.locator('#foldout').is_visible()
            fold=page.locator('#fold-columns')
            fold.locator('.fold-col').first.locator('.cell[data-id="4.1"]').click()
            assert fold.locator('.cell[aria-pressed=true]').count()==2
            status=page.locator('#fold-location').inner_text()
            assert '顺读 4 行 1 格' in status and '反读 4 行 3 格' in status
            assert fold.locator('.cell[data-id="4.3"][aria-pressed=true]').count()==0
            page.locator('#fold-notes summary').click()
            assert page.locator('#fold-annotation').is_visible()
            if name in ('desktop','mobile'):
                page.screenshot(path=ROOT/f'evidence/{stage}-fold-{name}.png')
            assert page.locator('#foldout').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
            page.locator('#fold-close').click()
            page.wait_for_function("""() => document.querySelector('.verse[aria-pressed=true] .num')?.textContent === '04'""")
            page.locator('#help').click(); assert page.locator('#guide').is_visible()
            page.keyboard.press('Escape'); assert not page.locator('#guide').is_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            assert not errors and all(r.startswith(url.rsplit('/',1)[0]+'/') for r in requests)
            report.append(dict(viewport=[w,h],steps='read, compare line, reverse, switch poem, compare subject/object, End, folded spread, distinct repeated token, colophon, guide, Escape',requests=len(requests),errors=errors))
            page.close()
        print(json.dumps({'chromium':browser.version,'results':report},indent=2,ensure_ascii=False))
        browser.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--stage',default='v1')
    parser.add_argument('--file',action='store_true',help='直接打开 file://（部分企业浏览器禁用）')
    args=parser.parse_args()
    if args.file:
        run(args.stage,(ROOT/'index.html').as_uri())
    else:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(LocalFile,directory=ROOT)) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                run(args.stage,f'http://127.0.0.1:{server.server_port}/index.html')
            finally:
                server.shutdown()
