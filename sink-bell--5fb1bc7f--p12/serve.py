"""Local web score desk, with a stateless, replay-validated rules API."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from game import Invalid, ROOT, check, load_tape, read_book

STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def handler(book):
    class Handler(BaseHTTPRequestHandler):
        def output(self, code, data, mime):
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def json(self, code, obj):
            self.output(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json")

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/book":
                self.json(200, [level.row for level in book.values()])
            elif path in STATIC:
                name, mime = STATIC[path]
                self.output(200, (ROOT / "web" / name).read_bytes(), mime)
            else:
                self.json(404, {"error": "找不到该资源"})

        def do_POST(self):
            path = urlsplit(self.path).path
            if path not in ("/turns", "/load", "/hint"):
                return self.json(404, {"error": "找不到该操作"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                check(0 < size <= 8192, "请求过大或为空")
                body = json.loads(self.rfile.read(size))
                check(isinstance(body, dict), "请求格式错误")
                if path == "/load":
                    level, state = load_tape(book, body)
                else:
                    key = body.get("level")
                    check(isinstance(key, str) and key in book, "未知关卡")
                    level = book[key]
                    state = level.state(body.get("moves"))
                moves = body["moves"]
                if path == "/hint":
                    return self.json(200, level.hint(moves))
                self.json(200, dict(state=state, tape=level.pack(moves)))
            except (ValueError, TypeError, RecursionError) as err:
                self.json(400, {"error": str(err)})

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8127)
    parser.add_argument("--levels", type=Path, default=ROOT / "levels.json")
    args = parser.parse_args()
    try:
        book = read_book(args.levels)
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler(book)) as server:
            print(f"打开 http://127.0.0.1:{server.server_port}", flush=True)
            server.serve_forever()
    except (Invalid, OSError, json.JSONDecodeError) as error:
        parser.exit(1, str(error) + "\n")
    except KeyboardInterrupt:
        pass
