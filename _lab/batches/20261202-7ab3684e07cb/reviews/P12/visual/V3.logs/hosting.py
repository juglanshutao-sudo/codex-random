from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

@contextmanager
def session(root):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which("chromium") or None,headless=True,args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
            try: yield browser, "http://127.0.0.1:"+str(server.server_port)
            finally: browser.close()
    finally:
        server.shutdown();server.server_close();worker.join()
