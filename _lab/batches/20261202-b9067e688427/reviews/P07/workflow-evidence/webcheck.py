import json, sys, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
base=Path(__file__).parent
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(srv.server_port)+'/'
def txt(page,element):return page.locator(element).inner_text()
def save(page,sel,filename):
 with page.expect_download() as d:page.locator(sel).click()
 d.value.save_as(out/filename)
def log(*items):print(*items,flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 ctx=browser.new_context(accept_downloads=True,viewport={'width':1280,'height':900})
 pg=ctx.new_page();pg.set_default_timeout(5000)
 pg.on('dialog',lambda d:d.accept())
 pg.goto(url)
 exec((base/'actions.py').read_text())
 browser.close()
