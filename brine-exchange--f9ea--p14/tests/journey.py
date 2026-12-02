"""Exercise normal browser entry points in Chromium. Requires Python Playwright."""
import argparse
import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--capture',choices=['v1','final'])
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as pw:
    browser_path = os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
    browser = pw.chromium.launch(executable_path=browser_path, args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':980})
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url); page.wait_for_selector('#buyBtn')
    page.evaluate('document.fonts.ready')
    if args.capture:page.screenshot(path=ROOT/'evidence'/f'{args.capture}-desktop.png',full_page=True)
    if args.capture=='final':
        page.click('#planBtn')
        assert '151' in page.locator('.scenario').inner_text()
        page.screenshot(path=ROOT/'evidence'/'final-planner.png')
        page.click('[data-plan="4"]')
        assert page.locator('output').inner_text()=='4'
    else:
        for _ in range(3): page.click('#plus')
    page.click('#buyBtn');page.click('#sailBtn')
    page.click('[data-deliver="0"]')
    page.click('[data-sell="1"][data-qty="1"]')
    page.click('[data-load="1"]');page.click('#plus');page.click('#buyBtn')
    page.reload()
    assert page.locator('#trade').inner_text().find('粗海盐 × 6')>=0
    page.click('#sailBtn');page.click('[data-deliver="1"]')
    page.click('[data-sell="0"][data-qty="1"]')
    page.click('#settleBtn');page.click('#finishBtn')
    assert page.locator('.endtitle').inner_text()=='通行签已签发'
    with page.expect_download() as event:page.click('#csvBtn')
    out=Path(event.value.path()).read_text(encoding='utf-8-sig')
    assert '交回季账' in out and '兑现 B 契' in out
    page.click('#closeBtn'); page.click('#fileBtn')
    with page.expect_download() as event:page.click('#exportBtn')
    ticket=json.loads(Path(event.value.path()).read_text())
    assert ticket['format']=='brine-1' and ticket['actions'][-1]==['close']
    if args.capture=='v1':(ROOT/'examples/winning-1847.json').write_text(json.dumps(ticket,indent=2,ensure_ascii=False)+'\n')
    page.set_input_files('#inputFile',{'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"brine-1","seed":1847,"actions":[["sell",0,6]]}'})
    page.locator('#fileError').get_by_text('无法读取',exact=False).wait_for()
    page.set_input_files('#inputFile',{'name':'friend.json','mimeType':'application/json','buffer':json.dumps(ticket).encode()})
    page.click('#prevBtn');page.click('#adoptBtn');page.click('#settleBtn');assert '两项目标已达成' in page.locator('.endtitle').inner_text()
    page.click('#closeBtn');page.click('#fileBtn');page.fill('#seed','2');page.click('#startBtn')
    page.click('#settleBtn');page.click('#finishBtn');assert page.locator('.endtitle').inner_text()=='本季未获签'
    mob=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    mob.goto(url);mob.wait_for_selector('#buyBtn');mob.evaluate('document.fonts.ready')
    assert mob.evaluate('document.documentElement.scrollWidth===innerWidth')
    if args.capture:mob.screenshot(path=ROOT/'evidence'/f'{args.capture}-mobile.png',full_page=True)
    mob.locator('.jump a[href="#contracts"]').tap();mob.locator('[data-load="0"]').tap();mob.locator('#buyBtn').tap()
    assert '灯塔油 × 3' in mob.locator('#trade').inner_text()
    mob.locator('.jump a[href="#sea"]').tap();mob.locator('#sailBtn').tap();mob.locator('.jump a[href="#contracts"]').tap();mob.locator('[data-deliver="0"]').tap()
    assert '已兑现' in mob.locator('.bill').first.inner_text()
    assert not errors,errors
    print(json.dumps({'seed':1847,'end_ledger':out.splitlines()[-1],'ticket_actions':len(ticket['actions']),'early_settlement':'lost','tampered_file':'rejected','mobile_delivery':'A','page_errors':errors},ensure_ascii=False))
    browser.close()
