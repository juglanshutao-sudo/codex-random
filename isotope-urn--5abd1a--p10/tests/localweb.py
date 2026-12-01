"""Serve a project on loopback for browser checks in restricted profiles."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from contextlib import contextmanager

class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

@contextmanager
def local_site(root):
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Silent,directory=str(root))) as server:
        t=Thread(target=server.serve_forever,daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            t.join()
