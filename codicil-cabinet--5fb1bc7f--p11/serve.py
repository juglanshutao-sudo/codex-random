"""Run with python3 -B serve.py, then open the printed loopback URL."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from cases import CASES, epilogue, public_case
from engine import GameError, play

ROOT = Path(__file__).resolve().parent
INDEX = {c["id"]: c for c in CASES}
FILES = {"/": ("web/index.html", "text/html; charset=utf-8"),
         "/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
         "/style.css": ("web/style.css", "text/css; charset=utf-8"),
         **{f"/art/{key}.png": (f"assets/{key}.png", "image/png") for key in INDEX}}


class Handler(BaseHTTPRequestHandler):
    def send_content(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_content(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/cases":
            return self.send_json(200, [public_case(c) for c in CASES])
        if path not in FILES:
            return self.send_json(404, {"error": "未找到该卷页。"})
        filename, mime = FILES[path]
        self.send_content(200, (ROOT / filename).read_bytes(), mime)

    def do_POST(self):
        if self.path != "/api/read":
            return self.send_json(404, {"error": "未知入口。"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 180000:
                raise GameError("卷宗为空或超过 180 KB。")
            save = json.loads(self.rfile.read(size))
            if not isinstance(save, dict) or not isinstance(save.get("case"), str) or save["case"] not in INDEX:
                raise GameError("无法识别案号。")
            c = INDEX[save["case"]]
            st = play(c, save)
            if st["verdict"]:
                st["verdict"]["epilogue"] = epilogue(c, st["verdict"])
            self.send_json(200, st)
        except (ValueError, TypeError, UnicodeError, RecursionError) as e:
            self.send_json(400, {"error": str(e) if isinstance(e, GameError) else "卷宗数据格式错误。"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8711)
    port = parser.parse_args().port
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as http:
        print(f"遗嘱柜  http://127.0.0.1:{http.server_port}/", flush=True)
        http.serve_forever()
