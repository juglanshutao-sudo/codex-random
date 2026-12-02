from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
import threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(Path.cwd())))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for w in [320,335,360,375,390,768,1160]:
        ctx=browser.new_context(viewport={'width':w,'height':820},is_mobile=True,has_touch=True,device_scale_factor=1)
        p=ctx.new_page();p.goto(url)
        metrics=p.evaluate("""()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,inner:innerWidth,visual:visualViewport.width,rulesRight:document.querySelector('#help').getBoundingClientRect().right,body:document.body.getBoundingClientRect().width})""")
        print('Requested',w,metrics);ctx.close()
    browser.close()
server.shutdown()
