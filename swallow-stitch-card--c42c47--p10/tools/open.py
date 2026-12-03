"""Serve only the project directory, on loopback until Ctrl+C."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from argparse import ArgumentParser
p=ArgumentParser();p.add_argument('--port',type=int,default=0);args=p.parse_args()
root=Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(('127.0.0.1',args.port),partial(SimpleHTTPRequestHandler,directory=str(root))) as server:
    print(f'http://127.0.0.1:{server.server_port}/index.html',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
