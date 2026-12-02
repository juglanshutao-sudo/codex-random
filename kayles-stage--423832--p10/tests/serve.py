from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass

@contextmanager
def site(root):
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SilentHandler,directory=str(root))) as server:
        runner=Thread(target=server.serve_forever,daemon=True)
        runner.start()
        try: yield 'http://127.0.0.1:'+str(server.server_port)+'/index.html'
        finally: server.shutdown()
