"""Serve the standalone plate editor on loopback. Pass --port 0 for a free port."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--port',type=int,default=8170)
    port=args.parse_args().port
    root=Path(__file__).resolve().parent
    with ThreadingHTTPServer(('127.0.0.1',port),partial(SimpleHTTPRequestHandler,directory=root)) as http:
        print(f'划光湖  http://127.0.0.1:{http.server_port}/',flush=True)
        http.serve_forever()
