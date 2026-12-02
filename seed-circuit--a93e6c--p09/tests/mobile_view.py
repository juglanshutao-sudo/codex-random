"""Exercise the reviewer's small-screen order -> board sequence from visible controls."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from pathlib import Path
import json, sys
root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',4109),partial(Handler,directory=root)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':360,'height':640},is_mobile=True,has_touch=True,reduced_motion='reduce')
    p.goto('http://127.0.0.1:4109/')
    p.locator('[data-pit="5"]').tap();p.locator('#act').tap();p.locator('#jump').tap()
    p.locator('[data-slot="0"]').tap()
    p.wait_for_function("document.querySelector('#round').textContent==='02'")
    read=p.evaluate("""() => {
      const box=css=>{const r=document.querySelector(css).getBoundingClientRect();return [r.top,r.bottom]};
      return {scrollY, viewport:innerHeight, selected:box('.pit.sel'), confirm:box('#act'), focus:document.activeElement.className}
    }""")
    print(json.dumps(read,indent=2))
    if '--expect-visible' in sys.argv:
        assert all(0<=x<=640 for key in ['selected','confirm'] for x in read[key])
        p.screenshot(path=root/'evidence/mobile-return-v3.png')
    b.close()
