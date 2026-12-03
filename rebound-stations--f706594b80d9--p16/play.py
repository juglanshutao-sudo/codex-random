#!/usr/bin/env python3
"""Launch the local map or inspect a portable score."""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from tablebase import LESSONS, exercise
from railway import HOME, computer, label, load_file, named, read_score, runs
import json


def run_data(s, run):
    return {"path": named(s.n,run.path), "relays": named(s.n,run.relays)}


def snapshot(score, cursor, request_computer=False):
    # Validate even the future of an imported score before making it playable.
    full = read_score(score)
    if type(cursor) != int or not 0 <= cursor <= len(full.record):
        raise ValueError("Invalid replay position")
    current = full if cursor == len(full.record) else read_score(dict(score,moves=score["moves"][:cursor]))
    s = current.state
    return {"size":s.n, "turn":s.side,
            "stations":{label(s.n,i):face for i,face in enumerate(s.tiles) if face},
            "routes":[run_data(s,r) for r in runs(s)] if not current.result else [],
            "result":current.result,"occurrences":current.seen[s],
            "last":run_data(s,current.record[-1]) if cursor else None,
            "suggestion":named(s.n,computer(current).path) if request_computer and not current.result else None}


class LocalMap(BaseHTTPRequestHandler):
    def deliver(self, body, mime, code=200):
        self.send_response(code)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, data, code=200):
        self.deliver(json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8",code)

    def do_GET(self):
        path = urlsplit(self.path).path
        lesson_key = path.removeprefix("/lessons/")
        if path.startswith("/lessons/") and lesson_key in LESSONS:
            return self.reply_json(exercise(lesson_key))
        names = ("opening","switchback","vacancy","junction","blocked","threefold")
        if path in {f"/examples/{name}.json" for name in names}:
            return self.reply_json(load_file(HOME/path[1:]))
        assets = {"/":("index.html","text/html; charset=utf-8"),
                  "/map.js":("map.js","text/javascript; charset=utf-8"),
                  "/map.css":("map.css","text/css; charset=utf-8")}
        if path not in assets:
            return self.reply_json({"error":"Unknown route"},404)
        fname, mime = assets[path]
        self.deliver((HOME/"assets"/fname).read_bytes(),mime)

    def do_POST(self):
        if self.path != "/board":
            return self.reply_json({"error":"Unknown route"},404)
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 2_000_000:
                raise ValueError("Score must be under 2 MB")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError("Expected a request object")
            result = snapshot(data.get("score"),data.get("cursor"),data.get("computer") is True)
        except (ValueError,TypeError,RecursionError) as exc:
            return self.reply_json({"error":str(exc)},400)
        self.reply_json(result)

    def log_message(self,*args):
        pass


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8176)
    parser.add_argument("--check",metavar="SCORE",help="validate and print all played routes")
    args = parser.parse_args()
    if args.check:
        try:
            score = load_file(args.check)
            match = read_score(score)
        except (OSError,ValueError,TypeError) as exc:
            parser.exit(1,f"Invalid score: {exc}\n")
        for i,r in enumerate(match.record,1):
            print(i," → ".join(named(match.state.n,r.path)),"| relays",",".join(named(match.state.n,r.relays)) or "—")
        print(match.result or "in progress", "| turn", match.state.side,
              "| stations", {label(match.state.n,i):t for i,t in enumerate(match.state.tiles) if t})
    else:
        with ThreadingHTTPServer(("127.0.0.1",args.port),LocalMap) as server:
            print(f"回弹车站 · http://127.0.0.1:{server.server_port}/  (Ctrl+C to close)",flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
