from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
ROOT=Path('/tmp/product15-final')

def run(args,project,code=0):
    print('$',*args,flush=True)
    p=subprocess.run(args,cwd=project,text=True,capture_output=True)
    print((p.stdout+p.stderr).strip(),flush=True)
    assert p.returncode==code,(code,p.returncode)
    return p.stdout+p.stderr

def view(directory,execute):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(directory))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as p:
            with p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) as b:
                for text,width,height in [('desk',1170,820),('mobile',360,780)]:
                    context=b.new_context(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,accept_downloads=True)
                    page=context.new_page()
                    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                    page.goto(f'http://127.0.0.1:{server.server_port}/')
                    print('Viewport',text,width,height,flush=True)
                    execute(page,text)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    assert not errors,errors
                    context.close()
        server.shutdown()
