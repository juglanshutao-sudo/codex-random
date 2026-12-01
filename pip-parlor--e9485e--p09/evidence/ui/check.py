"""Render real viewport captures and exercise the player workflow."""
import argparse, json, os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    args=parser.parse_args()
    if args.out: args.out.mkdir(parents=True,exist_ok=True)
    def capture(page,name):
        if args.out: page.screenshot(path=args.out/(name+'.png'))
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    http=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=http.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for form,w,h in [('desktop',1280,850),('mobile',390,844)]:
            page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{http.server_port}/index.html')
            assert page.locator('#action').inner_text()=='轮到你落骰'
            assert page.locator('.choice').count()==3
            capture(page,form+'-opening')
            page.locator('#lower [data-lane="1"]').click()
            page.wait_for_function('document.getElementById("action").textContent==="轮到你落骰"')
            assert page.locator('#ply').inner_text()=='第 3 手'
            assert '消去 2 枚（对方 −16）' in page.locator('#status').inner_text()
            if form=='mobile':
                receipt=page.locator('.mobile-receipt')
                assert receipt.is_visible() and len(receipt.locator('.receipt-row').all())==2
                assert receipt.bounding_box()['y']<h
            capture(page,form+'-played')
            print(form,'B, reply',page.locator('#status').inner_text().replace('\n',' '),flush=True)
            page.reload()
            assert page.locator('#ply').inner_text()=='第 3 手'
            page.locator('#archive').click()
            code=page.locator('#code').input_value()
            assert len(json.loads(code)['moves'])==2
            page.locator('#code').fill('{"seed": 2}'); page.locator('#import').click()
            assert '棋谱无效' in page.locator('#problem').inner_text()
            page.locator('#code').fill(code);page.locator('#import').click()
            page.locator('#replay').click()
            page.locator('#examine').click()
            assert 'B · 实战' in page.locator('tbody').inner_text()
            page.locator('#tryLane').select_option('0');page.locator('#tryFace').select_option('4')
            assert '变为 -34' in page.locator('#outcome').inner_text()
            capture(page,form+'-analysis')
            page.locator('#dialog form button').click()
            page.locator('#next').click()
            assert page.locator('#action').inner_text()=='第 1 手后'
            assert '消去对方 2 枚' in page.locator('#status').inner_text()
            page.locator('#resume').click()
            page.locator('#new').click();page.locator('#seed').fill('111');page.locator('#start').click()
            assert page.locator('#lower .die').count()==0
            while page.locator('#reviewResult').count()==0:
                page.locator('#liveControls .choice:enabled').first.click()
                page.wait_for_function("""['轮到你落骰','你赢了','电脑获胜','平局'].includes(document.getElementById("action").textContent)""")
            print(form,page.locator('#ply').inner_text(),page.locator('#action').inner_text(),page.locator('#subAction').inner_text(),flush=True)
            page.locator('#reviewResult').click()
            if form=='desktop':
                page.locator('#autoReplay').click()
                page.wait_for_function("document.getElementById('action').textContent==='第 19 手后'",timeout=23000)
            else:
                while page.locator('#next').is_enabled():page.locator('#next').click()
            assert page.locator('#next').is_disabled()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert not errors,errors
            page.close()
        browser.close()
    http.shutdown();http.server_close()
if __name__=='__main__':main()
