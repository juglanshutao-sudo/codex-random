"""Replay V1 review inputs on a touch viewport and exercise keyboard transitions."""
import argparse
import functools
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import threading
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--before',action='store_true',help='Collect observations on the V1 checkout')
parser.add_argument('--result',type=Path)
parser.add_argument('--capture',type=Path)
args=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def points(page):
    return page.evaluate("JSON.parse(localStorage.getItem('scratch-horizon:document:1')).layers.map(l=>l.points.length)")

with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root)) as srv,sync_playwright() as pw:
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    page.goto('http://127.0.0.1:'+str(srv.server_port))
    page.evaluate('document.fonts.ready')
    board=page.locator('#canvas')
    test={'browser':browser.version,'layout_y':{'board':board.bounding_box()['y'],
          'draw':page.locator('[data-tool=draw]').bounding_box()['y']}}
    if args.capture:
        page.screenshot(path=args.capture/'mobile.png',full_page=True)
    page.locator('#preset').select_option('blank')
    def layer(i):
        if page.locator('#quickLayer').is_visible():
            page.locator('#quickLayer').select_option(str(i))
        else:
            page.locator('[data-layer="'+str(i)+'"]').tap()
    def tap(x,y):
        box=board.bounding_box()
        board.tap(position={'x':x*box['width']/1000,'y':y*box['height']/590})
    # Same anchor in another layer tests selection isolation.
    layer(0)
    page.locator('[data-tool=draw]').tap()
    tap(500,295)
    layer(2)
    tap(500,295)
    page.locator('#angle').focus()
    page.keyboard.press('End')
    page.locator('[data-view=grooves]').tap()
    page.locator('[data-tool=erase]').tap()
    tap(500,295)
    test['touch_visible_arc']=points(page)
    # The closest curve lies at y~295, so the point below it must miss.
    tap(500,365)
    test['touch_off_arc']=points(page)
    page.locator('[data-tool=sweep]').tap()
    for keyboard_key in ('Space','Enter'):
        if page.locator('#play').get_attribute('aria-label').startswith('暂停'):
            page.locator('#play').tap()
        board.focus();page.keyboard.press(keyboard_key)
        page.wait_for_timeout(360);page.keyboard.press(keyboard_key)
        angle1=page.locator('#angle').input_value()
        page.wait_for_timeout(300);angle2=page.locator('#angle').input_value()
        test[keyboard_key]={'button':page.locator('#play').get_attribute('aria-label'),'phase':[angle1,angle2]}
    if not args.before:
        assert test['layout_y']['draw'] < 520
        assert test['touch_visible_arc']==[1,0,0] and test['touch_off_arc']==[1,0,0]
        for k in ('Space','Enter'):
            assert test[k]['button']=='播放角度序列' and len(set(test[k]['phase']))==1
        # In the drawing-only view, the touched location anchors the middle of the new groove.
        page.locator('[data-tool=draw]').tap()
        tap(500,295)
        p=page.evaluate("JSON.parse(localStorage.getItem('scratch-horizon:document:1')).layers[2].points.at(-1)")
        assert abs(p[0]-500)<3 and abs(p[1]-295)<3
        test['draw_at_38_in_grooves']=p
        # Two coincident arcs in the current layer: one tap removes only one stroke.
        tap(500,295)
        page.locator('[data-tool=erase]').tap();tap(500,295)
        assert points(page)==[1,0,1]
        test['overlap_one_tap']=points(page)
        page.locator('#undo').tap()
        assert points(page)==[1,0,2]
        test['undo_overlap']=points(page)
        if args.capture:
            desktop=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
            desktop.goto('http://127.0.0.1:'+str(srv.server_port));desktop.evaluate('document.fonts.ready')
            desktop.screenshot(path=args.capture/'desktop.png',full_page=True)
    if args.result:
        args.result.write_text(json.dumps(test,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(test,ensure_ascii=False))
    browser.close()
