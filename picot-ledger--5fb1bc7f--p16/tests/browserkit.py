from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
@contextmanager
def session():
    scratch=Path('/tmp/picot-ledger--5fb1bc7f--p16')
    scratch.mkdir(exist_ok=True)
    os.environ['TMPDIR']=str(scratch)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            yield b,'http://127.0.0.1:'+str(server.server_port)
            b.close()
    finally:
        server.shutdown();server.server_close()
def upload(page,name,score):
    page.locator('#upload').set_input_files({'name':name,'mimeType':'text/plain','buffer':score.encode()})
    page.wait_for_function("(score)=>document.querySelector('#source').value===score",arg=score)
