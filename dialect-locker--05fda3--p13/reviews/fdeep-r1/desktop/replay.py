#!/usr/bin/env python3
"""Drive Chromium with visible player controls; optionally replay a saved action log."""
import argparse
import functools
import json
import itertools
import shutil
import re
import sys
import threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("project", type=Path)
ap.add_argument("evidence", type=Path)
ap.add_argument("--actions", type=Path)
ap.add_argument("--continue-live", action="store_true")
ap.add_argument("--chromium", default=shutil.which("chromium"))
args = ap.parse_args()
args.evidence.mkdir(parents=True, exist_ok=True)
if any((args.evidence / name).exists() for name in ("observations.jsonl", "actions.jsonl")):
    ap.error("choose a fresh evidence directory for each run")

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

handler = functools.partial(QuietHandler, directory=args.project)
server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
def put(path, value):
    with (args.evidence / path).open("a", encoding="utf-8") as f:
        f.write(json.dumps(value, ensure_ascii=False) + "\n")

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=args.chromium, args=["--no-sandbox"])
    context = browser.new_context(viewport={"width":1280, "height":900}, device_scale_factor=1)
    pages = {"main":context.new_page()}
    tab = pages["main"]
    tab.goto(url)
    print(browser.version, flush=True)
    put("observations.jsonl", {"date":datetime.now(timezone.utc).isoformat(), "chromium":browser.version, "viewport":[1280,900]})
    lines = args.actions.open(encoding="utf-8") if args.actions else sys.stdin
    if args.actions and args.continue_live:
        lines = itertools.chain(lines, sys.stdin)
    for raw in lines:
        cmd = json.loads(raw)
        put("actions.jsonl", cmd)
        action = cmd[0]
        try:
            if action == "text":
                result = tab.locator("body").inner_text()
            elif action == "ui":
                result = tab.locator("body").aria_snapshot()
            elif action == "click":
                name = cmd[2]
                if re.match(r"^0[1-3] ", name):
                    name = re.compile(r"^" + re.escape(name) + r"(?: 已结案)?$")
                tab.get_by_role(cmd[1], name=name, exact=isinstance(name, str)).nth(cmd[3] if len(cmd)>3 else 0).click(timeout=3000)
                result = "clicked"
            elif action == "fill":
                tab.get_by_role("textbox",name=cmd[1],exact=True).fill(cmd[2])
                result = "filled"
            elif action == "shot":
                tab.screenshot(path=args.evidence / cmd[1], animations="disabled")
                result = cmd[1]
            elif action == "scroll":
                tab.evaluate("(y)=>window.scrollTo(0,y)",cmd[1])
                tab.wait_for_timeout(200)
                result = tab.evaluate("window.scrollY")
            elif action == "new":
                pages[cmd[1]]=context.new_page()
                tab=pages[cmd[1]]
                tab.goto(url)
                result="new same-origin tab"
            elif action == "tab":
                tab=pages[cmd[1]]
                tab.bring_to_front()
                result="focused"
            elif action == "reload":
                tab.reload()
                result="reloaded"
            elif action == "quit":
                break
            else:
                raise ValueError("unknown action")
            put("observations.jsonl", {"action":cmd,"result":result})
            print(result,flush=True)
        except Exception as err:
            put("observations.jsonl", {"action":cmd,"error":str(err)})
            print(str(err),flush=True)
            if args.actions and not args.continue_live:
                raise
    browser.close()
server.shutdown()
