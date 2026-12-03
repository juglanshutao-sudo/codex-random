"""Recheck the reviewer's three clicks. Optional --baseline PATH runs against V1."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--baseline", type=Path)
args = parser.parse_args()
root = args.baseline or Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    page.locator("[data-key=D3]").click()
    assert "7 子" in page.locator("#preview").inner_text()
    page.locator("[data-key=C1]").click()
    enabled = page.locator("#play").is_enabled()
    preview = page.locator("#preview").inner_text()
    if enabled:
        page.locator("#play").click()
    history = page.locator("#history").inner_text()
    print(json.dumps({"clicked":["D3","C1"],"confirm_enabled":enabled,"preview":preview,
                      "history_after_confirm_attempt":history},ensure_ascii=False))
    if args.baseline:
        assert enabled and "C3 → D3" in history
    else:
        assert not enabled and not preview and history=="尚未落子"
        assert not page.locator("#pin").is_enabled()
        page.locator("[data-goal=C2]").click()
        assert "C3 → C2" in page.locator("#play").inner_text()
        page.locator("#play").click()
        assert "C3 → C2" in page.locator("#history").inner_text()
        page.locator("#undo").click()
        assert page.locator("#history").inner_text()=="尚未落子"
    browser.close()
server.server_close()
