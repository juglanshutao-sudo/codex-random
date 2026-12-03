"""Serve this project only, on an available loopback port."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server:
    print(f"http://127.0.0.1:{server.server_port}/index.html",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
