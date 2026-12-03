"""Offline Chromium smoke run. Outputs screenshots and a JSON observation log."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHTTP,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
results={}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':850},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.goto(url)
    page.locator('#book').wait_for()
    def expect_text(sel,part):
        assert part in page.locator(sel).inner_text(),(sel,page.locator(sel).inner_text(),part)
    def turn(move):
        page.locator('#swap'+move[0]).click()
        page.locator('[data-sale="'+move[1]+'"]').click()
    page.screenshot(path=args.output/'desktop.png',full_page=True)
    page.locator('#help').click()
    expect_text('#dialog-body','截止拍')
    page.keyboard.press('Escape')
    page.keyboard.press('1')
    expect_text('#phase','预演')
    page.keyboard.press('Escape')
    expect_text('#phase','换位前')
    page.keyboard.press('h')
    expect_text('#message','最短余程 3 拍')
    turn('LB')
    page.reload()
    expect_text('#paid','01')
    page.keyboard.press('z')
    expect_text('#paid','00')
    page.keyboard.press('2');page.keyboard.press('Escape')
    page.locator('#swapL').focus()
    page.keyboard.press('Enter')
    page.keyboard.press('Tab')
    page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.dataset.sale')=='B'
    page.keyboard.press('Enter')
    expect_text('#paid','01')
    turn('LC');turn('LA')
    expect_text('#decision','本班齐单')
    page.locator('#record').click()
    code=page.locator('#code').input_value()
    assert code=='HR1/first-impression/LB/LC/LA'
    page.locator('#back').click();expect_text('#frame','02 / 03')
    page.locator('#forward').click();expect_text('#frame','本班齐单')
    page.locator('#code').fill('HR1/nope/LQ')
    page.locator('#load').click();expect_text('#code-error','无效')
    page.locator('#code').fill(code);page.locator('#load').click()
    results['intro_replay']=code
    page.locator('#next').click();expect_text('#brief','空位')
    turn('L-');turn('R-');turn('L-')
    expect_text('#decision','本班失约')
    results['miss']=page.locator('#decision').inner_text()
    assert '到期未交' in results['miss']
    page.locator('#retry').click();expect_text('#phase','换位前')
    page.locator('#reset').click();page.locator('#do-reset').click()
    expect_text('#beat','00')
    for move in ['L-','RB','LA','LC','LD']:turn(move)
    expect_text('#decision','本班齐单')
    page.locator('#next').click()
    for move in ['L-','LB','RD']:turn(move)
    page.locator('#hint').click();expect_text('#message','无完整交付路径')
    page.locator('#undo').click()
    for move in ['R-','LA','LC','LD','LE']:turn(move)
    expect_text('#decision','本班齐单')
    page.locator('#next').click()
    for move in ['L-','RB','L-','LC','RD','LE','RA','LF']:turn(move)
    expect_text('#decision','终册完成')
    results['final']=page.locator('#decision').inner_text()
    page.locator('#book').select_option('first-impression')
    page.locator('#reset').click();page.locator('#do-reset').click()
    turn('L-');turn('R-')
    expect_text('#decision','超过上限')
    results['overfire']=page.locator('#decision').inner_text()
    mobile=browser.new_page(viewport={'width':375,'height':812},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(url)
    mobile.locator('#book').select_option('slow-release')
    mobile.locator('#swapL').tap();mobile.locator('[data-sale="-"]').tap()
    mobile.locator('#swapL').tap()
    mobile.screenshot(path=args.output/'mobile.png',full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.locator('[data-sale="B"]').tap()
    assert '01' in mobile.locator('#paid').inner_text()
    results['mobile_width']=mobile.evaluate('innerWidth')
    results['mobile_touch_sale']=mobile.locator('#paid').inner_text()
    results['page_errors']=errors
    assert not errors
    results['browser']=browser.version
    browser.close()
server.shutdown()
server.server_close()
(args.output/'browser.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(results,ensure_ascii=False))
