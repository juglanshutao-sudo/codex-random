"""Serve the offline workspace on a loopback port. Ctrl+C stops the server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse


def server(port):
    root = Path(__file__).resolve().parent
    handler = partial(SimpleHTTPRequestHandler,directory=str(root))
    return ThreadingHTTPServer(('127.0.0.1', port), handler)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8011)
    with server(parser.parse_args().port) as http:
        print(f'Open http://127.0.0.1:{http.server_port}/',flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
