"""Run the loopback game server, terminal edition, or a reproducible demo."""
import argparse
import getpass
import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from game import Match, PENALTY, WORDS
from replay import MAX_BYTES, verify_record

ROOT = Path(__file__).parent


def verdict(m, result):
    names = m.view()["names"]
    reason = result["reason"]
    ruling = {"terminal":"completed a word", "proof":"challenge failed", "unsupported":"witness failed"}[reason]
    witness = " | opened witness: " + (result["proof"] or "(blank)") if "proof" in result else ""
    return f'{names[result["loser"]]} takes {PENALTY[result["score"][result["loser"]]-1]} ({ruling}){witness}'


def demo():
    m = Match("duo")
    # Honest proof, absent witness even for a real prefix, terminal, invented
    # prefix, invalid evidence, then a final honest challenge.
    script = [[("G","GHOST"), "?"],
              [("G",""), "?"],
              [(c,"") for c in "GAME"],
              [("X",""),("X",""),"?"],
              [("A","APPLE"),("B","BIRCH"),"?"]]
    while not m.finished:
        actions = script.pop(0) if script else [("G",""), "?"]
        for item in actions:
            if item == "?":
                m.play("challenge")
            else:
                m.play("letter", *item)
        if not m.finished:
            m.play("next")
    return m


def terminal(duo):
    m = Match("duo" if duo else "solo")
    print(f"GHOST DEPOSITION | {len(WORDS):,} house words. Five penalties spell GHOST.")
    print("Append a letter and privately enter a longer word starting with the fragment.")
    print("Leave the witness blank to bluff. A complete house word loses immediately.")
    print("Type ? to challenge the last sealed witness. Type /words LETTERS to look up a prefix.")
    while not m.finished:
        m.computer()
        names = m.view()["names"]
        if m.current["result"]:
            if m.finished:
                break
            print(verdict(m, m.current["result"]), "|", m.score)
            input("Enter for next round ")
            m.play("next")
            continue
        if duo and sys.stdin.isatty():
            input(f'Pass to {names[m.turn]}, then press Enter ')
        print(f'Round {len(m.rounds)} | {m.prefix or "∅"} | {names[m.turn]}')
        entry = input("Letter or ? > ").strip()
        if entry.lower().startswith("/words "):
            print(" ".join(w for w in sorted(WORDS) if w.startswith(entry[7:].upper())) or "(no entries)")
            continue
        try:
            if entry == "?":
                m.play("challenge")
            else:
                proof = getpass.getpass("Sealed witness (blank to bluff) > ") if sys.stdin.isatty() else input("Witness > ")
                m.play("letter", entry, proof)
        except ValueError as err:
            print(err)
    print(verdict(m, m.current["result"]), "|", m.score)
    print(names[1-m.current["result"]["loser"]], "wins.")
    print(json.dumps(m.view(), indent=2))


class Server(BaseHTTPRequestHandler):
    sessions = {}

    def send(self, data, mime, status=200, cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"ghost_deposition={cookie}; HttpOnly; Path=/; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, obj, status=200, cookie=None):
        self.send(json.dumps(obj).encode(), "application/json", status, cookie)

    def current(self):
        for pair in self.headers.get("Cookie", "").split(";"):
            name, _, token = pair.strip().partition("=")
            if name == "ghost_deposition" and token in self.sessions:
                return self.sessions[token]
        return None

    def new(self, mode):
        match = Match(mode)
        key = secrets.token_urlsafe(24)
        self.sessions[key] = match
        self.reply(match.view(), cookie=key)

    def do_GET(self):
        if self.path == "/state":
            m = self.current()
            if m:
                self.reply(m.view())
            else:
                self.new("solo")
        elif self.path == "/words":
            self.reply(sorted(WORDS))
        elif self.path in ("/", "/app.js", "/reader.js", "/style.css"):
            name, mime = {"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),"/reader.js":("reader.js","text/javascript"),"/style.css":("style.css","text/css")}[self.path]
            self.send((ROOT/"web"/name).read_bytes(), mime+"; charset=utf-8")
        else:
            self.reply({"error":"Entry unavailable."}, 404)

    def do_POST(self):
        try:
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                raise ValueError("Send JSON.")
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= (MAX_BYTES if self.path == "/verify" else 2048):
                raise ValueError("Invalid action size.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body,dict):
                raise ValueError("Send an action.")
            if self.path == "/verify":
                self.reply(verify_record(body))
            elif self.path == "/new":
                self.new(body.get("mode"))
            elif self.path == "/play":
                m = self.current()
                if not m:
                    self.reply({"error":"Match expired. Reload to start a new match."}, 409)
                    return
                if m.version != body.get("version"):
                    self.reply({"error":"Another move has been made. Reload to see the table."}, 409)
                    return
                m.play(body.get("action"), body.get("letter",""), body.get("proof",""))
                m.computer()
                self.reply(m.view())
            else:
                self.reply({"error":"Entry unavailable."}, 404)
        except (ValueError, TypeError, RecursionError) as err:
            self.reply({"error":str(err)}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8769)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--terminal", choices=["solo","duo"])
    choice.add_argument("--demo", action="store_true")
    choice.add_argument("--verify", type=Path, metavar="RECORD")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(demo().view(), indent=2))
    elif args.verify is not None:
        try:
            if args.verify.stat().st_size > MAX_BYTES:
                raise ValueError("The record exceeds the 8 MiB import limit.")
            record = verify_record(json.loads(args.verify.read_text(encoding="utf-8")))
            print(f"Verified {len(record['rounds'])} rounds. Penalties {record['score']}.")
        except (OSError, ValueError, RecursionError) as err:
            parser.exit(1, f"Record rejected: {err}\n")
    elif args.terminal:
        try:
            terminal(args.terminal == "duo")
        except (EOFError, KeyboardInterrupt):
            print("\nClosed.")
    else:
        print(f"Ghost Deposition · open http://127.0.0.1:{args.port}", flush=True)
        HTTPServer(("127.0.0.1", args.port), Server).serve_forever()
