"""Reproduce the reviewer's 375×667 decision, then verify both branch outcomes."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--output',required=True,type=Path)
parser.add_argument('--baseline',action='store_true')
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHTTP,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':375,'height':667},device_scale_factor=1,is_mobile=True,has_touch=True)
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    def tap(sel):
        page.locator(sel).tap()
    for move in ['LB','L-']:
        tap('#swap'+move[0]);tap('[data-sale="'+move[1]+'"]')
    tap('#swapL')
    text=page.locator('#decision').inner_text()
    assert ('本拍截止' in text) != args.baseline
    report={'preview':text,'decision':page.locator('#decision').bounding_box(),'docket':page.locator('#orders').bounding_box()}
    if not args.baseline:
        due=page.locator('.due-note')
        assert due.inner_text()=='本拍截止 · 朱砂壶'
        assert '本拍截止' in page.locator('[data-sale="C"]').inner_text()
        assert '截止' not in page.locator('[data-sale="A"]').inner_text()
        b=due.bounding_box()
        assert 0<=b['y']<b['y']+b['height']<=667
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        report['due_in_viewport']=b
    tag='before' if args.baseline else 'after'
    page.screenshot(path=args.output/(tag+'-mobile.png'))
    tap('[data-sale="A"]')
    report['unsafe']=page.locator('#decision').inner_text()
    assert '到期未交：朱砂壶' in report['unsafe']
    tap('#retry')
    tap('#swapL');tap('[data-sale="C"]')
    report['on_time']=page.locator('#decision').inner_text()
    assert '第一步' in report['on_time']
    tap('#swapR');tap('[data-sale="A"]')
    assert '本班齐单' in page.locator('#decision').inner_text()
    report['finish']=page.locator('#decision').inner_text()
    browser.close()
server.shutdown()
server.server_close()
(args.output/(tag+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
