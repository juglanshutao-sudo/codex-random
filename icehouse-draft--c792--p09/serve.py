"""Serve only the game directory, on loopback by default."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument('--port', type=int, default=8099)
args = parser.parse_args()
server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(SimpleHTTPRequestHandler, directory=Path(__file__).parent))
print(f'Icehouse Draft: http://127.0.0.1:{server.server_port}', flush=True)
server.serve_forever()
