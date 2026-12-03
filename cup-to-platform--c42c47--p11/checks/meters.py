"""Read the exact initial-review samples in the actual browser."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright
import json
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
    b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    out=[]
    for width in [1280,375]:
        page=b.new_page(viewport={'width':width,'height':812})
        page.goto('http://127.0.0.1:%d'%server.server_port)
        page.evaluate('tick=371;render()')
        readout=page.locator('#amp').inner_text()
        description=page.locator('#wave').get_attribute('aria-label')
        assert '15.3% · 超限' in readout and '7.1%' in description
        page.locator('#clear').click()
        page.locator('#strip button').first.focus();page.keyboard.press('3')
        page.locator('#step').click()
        reverse=page.locator('#targets li').nth(1).inner_text()
        assert all(term in reverse for term in ['速率','1.67 m/s','后退 · 超限']) and '-1.67' not in reverse
        out.append(dict(width=width,crossing=readout,graph=description,reverse=reverse))
        page.close()
    b.close()
print(json.dumps(out,ensure_ascii=False,indent=2))
