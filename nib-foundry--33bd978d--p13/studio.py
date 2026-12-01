"""Serve the editor on loopback; all artwork stays in the browser unless exported."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from foundry import artwork, fmt, path_data, proof, silhouette

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("web/index.html", "text/html"),
          "/studio.js": ("web/studio.js", "text/javascript"),
          "/studio.css": ("web/studio.css", "text/css"),
          "/folio.json": ("examples/folio.json", "application/json")}


class Handler(BaseHTTPRequestHandler):
    def answer(self, status, kind, data):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        resource = ASSETS.get(urlsplit(self.path).path)
        if not resource:
            self.send_error(404)
            return
        filename, kind = resource
        self.answer(200, kind, (ROOT/filename).read_bytes())

    def do_POST(self):
        if self.path not in ("/outline", "/artwork", "/proof"):
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 300_000:
                raise ValueError("Document exceeds request limit")
            doc = json.loads(self.rfile.read(length))
            geom = silhouette(doc)
            if self.path == "/outline":
                result = json.dumps({"path":path_data(geom), "area":round(geom.GetArea(), 1)})
                kind = "application/json"
            else:
                kind = "image/svg+xml"
                result = (artwork if self.path == "/artwork" else proof)(doc, geom)
            self.answer(200, kind, result.encode())
        except (ValueError, RecursionError, OverflowError) as exc:
            self.answer(400, "text/plain", str(exc).encode())


def serve(port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Nib Foundry · http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
