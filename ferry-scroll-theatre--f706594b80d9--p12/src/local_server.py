"""Serve just this project on a disposable localhost port for browser checks."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

@contextmanager
def serving(root: Path):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietFiles, directory=root)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()
