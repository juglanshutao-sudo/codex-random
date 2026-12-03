"""Reproduce keyboard and touch selection after locating the minimum seam."""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
draft=json.loads((root/'examples'/'edited-river.json').read_text())
class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

with ThreadingHTTPServer(('127.0.0.1',0),partial(LocalFiles,directory=root)) as server, sync_playwright() as pw:
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for touch in [False,True]:
        ctx=browser.new_context(viewport={'width':390 if touch else 1320,'height':844},has_touch=touch,is_mobile=touch)
        page=ctx.new_page()
        ctx.add_init_script("localStorage.setItem('andamento-studio-v1', "+json.dumps(json.dumps(draft))+");")
        page.goto('http://127.0.0.1:'+str(server.server_port))
        def act(selector):
            el=page.locator(selector)
            el.tap() if touch else el.click()
        def title():
            return page.locator('#detailTitle').inner_text()
        def locate():
            act('#locate')
            assert '最窄缝' in title() and '第 9 行' in page.locator('#detailText').inner_text()
            assert page.locator('#split').is_disabled()
        locate()
        page.locator('#canvas').focus()
        page.keyboard.press(']')
        assert title()=='所选石片 · 第 1 行 / 第 1 片',title()
        assert '第 1 行' in page.locator('#stoneLabel').inner_text() and page.locator('#split').is_enabled()
        assert '最近石缘' not in page.locator('#status').inner_text()
        page.screenshot(path=root/'evidence'/('mobile-selection-v4.png' if touch else 'desktop-selection-v4.png'),full_page=True)
        act('[data-color="5"]')
        assert '青板岩' in page.locator('#detailText').inner_text()
        locate()
        page.locator('#canvas').focus()
        page.keyboard.press('[')
        assert title().startswith('所选石片 · 第 9 行')
        locate()
        page.locator('#canvas').scroll_into_view_if_needed()
        stone=page.locator('#tiles polygon').first
        x,y=stone.evaluate("""el=>{const box=el.getBBox(),p=new DOMPoint(box.x+box.width/2,box.y+box.height/2).matrixTransform(el.getScreenCTM());return [p.x,p.y]}""")
        (page.touchscreen.tap if touch else page.mouse.click)(x,y)
        assert title()=='所选石片 · 第 1 行 / 第 1 片'
        assert '青板岩' in page.locator('#detailText').inner_text()
        count=int(page.locator('#total').inner_text())
        act('#split')
        assert title()=='所选石片 · 第 1 行 / 第 1 片' and int(page.locator('#total').inner_text())==count+1
        locate()
        page.locator('#preset').select_option('1')
        assert page.locator('#detail').is_hidden()
        print(('mobile touch' if touch else 'desktop mouse')+': old draft min seam row 9 -> keyboard ] row 1 / [ final row, pointer row 1, color + split and new preset all match lens, tools and status')
        ctx.close()
    browser.close()
    server.shutdown()
