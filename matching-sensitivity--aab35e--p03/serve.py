"""Loopback-only demo. Requests use exactly the CLI algorithm."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from cases import nested, shift
from structure import graph_for, KINDS
from cohorts import costs, example, pair
from matching import Graph

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        target = urlsplit(self.path)
        if target.path == "/api":
            args = parse_qs(target.query)
            try:
                name = args.get("family", ["shift"])[0]
                k = int(args.get("added", [5])[0])
                if not 0 <= k <= 30:
                    raise ValueError("新增资格数须为 0–30")
                if name == "shift":
                    g = shift(k)
                elif name in KINDS:
                    g = graph_for(name)
                elif name in ("cohort-before","cohort-after"):
                    g = example(name == "cohort-after")
                elif name == "spare":
                    g = Graph.from_json(json.loads((ROOT/"examples/spare.json").read_text()))
                else:
                    g = nested(6,6,name,41,k)
                report = g.report()
                if name.startswith("cohort-"):
                    report["cohort"] = pair(costs(example(False)),costs(example(True)))
                data = json.dumps(report,ensure_ascii=False).encode()
            except ValueError as exc:
                self.send_error(400,"Invalid settings",explain=str(exc))
                return
            mime = "application/json"
        elif target.path in ("/","/app.js","/style.css"):
            name,mime = {"/":("index.html","text/html"),"/app.js":("app.js","application/javascript"),
                         "/style.css":("style.css","text/css")}[target.path]
            data = (ROOT/"web"/name).read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8353)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
