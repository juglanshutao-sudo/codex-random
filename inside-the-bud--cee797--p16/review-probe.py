"""Record the visible history, browser atlas, and dispatch of the same two endpoints."""
import json
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def open_server():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    return f'http://127.0.0.1:{server.server_port}/'

if __name__=='__main__':
    url=open_server()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for mask in (0,1):
            page=b.new_page(viewport={'width':390,'height':844})
            page.goto(url)
            for i in (1,2):page.locator(f'#paper [data-c="0"][data-i="{i}"]').click()
            before=page.locator('#paper').inner_html()
            if mask:page.locator('#partition input').check()
            changed=before!=page.locator('#paper').inner_html()
            page.locator('#commit').click();page.locator('#prev').click();page.locator('#next').click()
            print(json.dumps(dict(mask=mask,atlasChanged=changed,label=page.locator('#history .active').inner_text(),face=page.locator('#boardTitle').inner_text()),ensure_ascii=False))
            page.close()
