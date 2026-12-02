"""Local playable Kalah board. Run python table.py and open its loopback URL."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from court import FORMAT, describe, verdict
from kalah import Position, analyses, sow

ASSETS = Path(__file__).resolve().parent / "table"


def position_view(body):
    if not isinstance(body, dict) or body.get("format") != FORMAT:
        raise ValueError("棋谱格式无法识别")
    pos = Position.opening(body.get("seeds"))
    moves = body.get("moves")
    if not isinstance(moves, list) or len(moves) > 12000:
        raise ValueError("棋谱步数超出范围")
    log = []
    sides = []
    for pit in moves:
        step = sow(pos, pit)
        sides.append(pos.seat)
        log.append(describe(pos.seat, pit, step))
        pos = step.position
    choice = None
    if body.get("analyse") is True and not pos.done:
        lines, _ = analyses(pos, 4)
        choice = lines[0].pit
    return dict(board=pos.board, seat=pos.seat, ended=pos.done, legal=[] if pos.done else pos.legal(),
                log=log, sides=sides, choice=choice, outcome=verdict(pos) if pos.done else None)


class BoardHandler(BaseHTTPRequestHandler):
    def respond(self, code, content_type, payload):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        assets = {"/": ("index.html", "text/html"), "/board.css": ("board.css", "text/css"),
                  "/board.js": ("board.js", "text/javascript")}
        if self.path not in assets:
            return self.send_error(404)
        filename, kind = assets[self.path]
        self.respond(200, kind + "; charset=utf-8", (ASSETS / filename).read_bytes())

    def do_POST(self):
        if self.path != "/position":
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 1 <= n <= 131072:
                raise ValueError("请导入小于 128 KiB 的棋谱")
            result = position_view(json.loads(self.rfile.read(n)))
        except (ValueError, UnicodeError) as exc:
            self.respond(400, "text/plain; charset=utf-8", str(exc).encode())
            return
        self.respond(200, "application/json", json.dumps(result, ensure_ascii=False).encode())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=7350)
    port = cli.parse_args().port
    with ThreadingHTTPServer(("127.0.0.1", port), BoardHandler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
