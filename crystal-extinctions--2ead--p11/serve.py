"""Loopback-only HTTP workbench. Start with python serve.py."""
import argparse
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from model import contrast, indices, parse_cell, reflection, section

ROOT = Path(__file__).resolve().parent
FILES = {"/": ("web/index.html", "text/html"), "/style.css": ("web/style.css", "text/css"),
         "/ui.js": ("web/ui.js", "text/javascript"), "/example.json": ("examples/diamond.json", "application/json")}
cached_section = lru_cache(maxsize=12)(section)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, obj):
        self.send(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json")

    def do_GET(self):
        path = urlsplit(self.path).path
        if path not in FILES:
            self.send_error(404)
            return
        name, mime = FILES[path]
        self.send(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if self.path != "/compute":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 1 <= size <= 24000:
                raise ValueError("请求体应在 1 至 24000 字节之间。")
            obj = json.loads(self.rfile.read(size))
            if not isinstance(obj, dict):
                raise ValueError("需要提供 JSON 对象。")
            cell = parse_cell(obj.get("cell"))
            hkl = indices(obj.get("hkl"))
            result = {"reflection": reflection(cell, hkl), "section": cached_section(cell, hkl[2], 4)}
            if "contrast" in obj:
                settings = obj["contrast"]
                if not isinstance(settings, dict):
                    raise ValueError("对照设置应为对象。")
                result["contrast"] = contrast(cell,hkl,settings.get("site"),settings.get("weight"))
            self.json(200,result)
        except (ValueError, UnicodeError, RecursionError) as error:
            self.json(400, {"error": str(error)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8111)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
