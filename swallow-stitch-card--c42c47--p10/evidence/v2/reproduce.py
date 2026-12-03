"""Run against a V1 copy; reports the original two observations."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
import json,argparse
from functools import partial
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('project',type=Path);args=p.parse_args()
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(args.project))) as server,sync_playwright() as pw:
 Thread(target=server.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 m=b.new_page(viewport={'width':360,'height':800},is_mobile=True,has_touch=True)
 m.goto(f'http://127.0.0.1:{server.server_port}/');m.locator('[data-card="2"]').tap()
 hole=m.locator('[data-hole="1"]')
 def dims(el):
  bb=el.bounding_box();return [round(bb[k],3) for k in ('width','height')]
 result=dict(hit=dims(hole.locator('circle').first),digit=dims(hole.locator('text')))
 m.locator('[data-card="1"]').tap()
 for n in [2,7,8,1,8,2,3,5,4,6,7,4]:m.locator(f'[data-next="{n}"]').tap()
 m.locator('#journal summary').tap();m.locator('#seek').focus();m.keyboard.press('ArrowLeft')
 result.update(cursor=m.locator('#seek').input_value(),undo_disabled=m.locator('#undo').is_disabled(),next_count=m.locator('[data-next]').count())
 print(json.dumps(result));b.close();server.shutdown()
