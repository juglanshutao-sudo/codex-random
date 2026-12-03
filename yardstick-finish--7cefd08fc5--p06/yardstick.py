"""CLI and loopback-only browser workbench. No third-party runtime requirements."""
import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from scoring import SCHEMAS, PRECISIONS, score, as_csv, as_text

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "examples/dusk"


def sources(folder):
    return {key: (folder / f"{key}.csv").read_text(encoding="utf-8-sig") for key in SCHEMAS}


COPY_FORMAT = "yardstick-race/1"


def unpack_copy(payload):
    if not isinstance(payload, dict) or payload.get("format") != COPY_FORMAT:
        raise ValueError("Expected a yardstick-race/1 race copy.")
    sheets = payload.get("sheets")
    if not isinstance(sheets, dict) or not all(isinstance(sheets.get(k), str) for k in SCHEMAS):
        raise ValueError("Race copy needs three CSV sheets.")
    decisions = payload.get("rulings", [])
    if not isinstance(decisions, list):
        raise ValueError("Rulings must be an ordered list.")
    return score(sheets, payload["mode"], payload["precision"], payload["course_laps"], decisions)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, media, data):
        if not isinstance(data, bytes):
            data = data.encode()
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        assets = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
                  "/app.js": ("app.js", "text/javascript")}
        if path == "/demo":
            return self.send(200, "application/json", json.dumps(sources(DEMO)))
        if path in assets:
            name, mime = assets[path]
            return self.send(200, mime + "; charset=utf-8", (ROOT / "web" / name).read_bytes())
        self.send_error(404)

    def do_POST(self):
        if self.path != "/score":
            return self.send_error(404)
        try:
            count = int(self.headers.get("Content-Length", 0))
            if not 0 < count <= 4_000_000:
                raise ValueError("Expected a JSON request under 4 MB.")
            payload = json.loads(self.rfile.read(count))
            result = unpack_copy(payload)
            self.send(200, "application/json", json.dumps(
                dict(result=result, csv=as_csv(result), text=as_text(result))))
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            self.send(400, "application/json", json.dumps({"error": str(exc)}))


def main():
    parser = argparse.ArgumentParser(description="Reconcile one club handicap race.")
    subs = parser.add_subparsers(dest="command", required=True)
    web = subs.add_parser("serve")
    web.add_argument("--port", type=int, default=8765)
    run = subs.add_parser("score")
    run.add_argument("folder", type=Path)
    run.add_argument("--mode", choices=["ordinary", "average"], required=True)
    run.add_argument("--precision", choices=PRECISIONS, required=True)
    run.add_argument("--course-laps", type=int)
    run.add_argument("--format", choices=["csv", "text", "json"], default="text")
    replay = subs.add_parser("replay", help="score a saved browser race copy with its announced policy")
    replay.add_argument("copy", type=Path)
    replay.add_argument("--format", choices=["csv", "text", "json"], default="text")
    args = parser.parse_args()
    if args.command == "serve":
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as httpd:
            print(f"Open http://127.0.0.1:{httpd.server_port}", flush=True)
            httpd.serve_forever()
    elif args.command == "score" and args.mode == "ordinary" and args.course_laps is None:
        parser.error("ordinary mode requires the announced --course-laps")
    else:
        try:
            if args.command == "replay":
                result = unpack_copy(json.loads(args.copy.read_text(encoding="utf-8-sig")))
            else:
                result = score(sources(args.folder), args.mode, args.precision,
                               args.course_laps if args.course_laps is not None else 3)
            out = {"text": as_text, "csv": as_csv, "json": lambda r: json.dumps(r, indent=2)}
            sys.stdout.write(out[args.format](result))
        except (ValueError, OSError, KeyError, TypeError) as exc:
            parser.exit(2, f"Input error: {exc}\n")


if __name__ == "__main__":
    main()
