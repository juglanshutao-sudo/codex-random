from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def host():
    handler=partial(QuietHandler,directory=Path(__file__).resolve().parents[1])
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()
