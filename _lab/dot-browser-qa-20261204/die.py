import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

KEY = "die-atelier/run-v1"
STATUS_OK = "Autosaves after each decision"
STATUS_FAIL = "Local saving unavailable"
REGRESSION = """({key, mode}) => {
  const {getItem, setItem} = Storage.prototype;
  window.storageProbe = {reads: 0, attempts: 0, writes: 0};
  if (mode === 'corrupt' && getItem.call(localStorage, key) === null) {
    setItem.call(localStorage, key, '{corrupt-save');
  }
  Storage.prototype.getItem = function(k) {
    if (this === localStorage && k === key) {
      window.storageProbe.reads++;
      if (mode === 'denied') throw new DOMException('Fixture denied read', 'SecurityError');
    }
    return getItem.call(this, k);
  };
  Storage.prototype.setItem = function(k, v) {
    if (this === localStorage && k === key) {
      window.storageProbe.attempts++;
      if (mode === 'denied') throw new DOMException('Fixture denied write', 'SecurityError');
      window.storageProbe.writes++;
    }
    return setItem.call(this, k, v);
  };
}"""

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def drive(browser, url, mode, expected):
    context = browser.new_context()
    try:
        page = context.new_page()
        # Page test harness only. No change to shipped files, no third-party origins.
        page.add_init_script(script=f"({REGRESSION})({json.dumps(dict(mode=mode, key=KEY))})")
        status = page.locator("#save-status")
        page.goto(url)
        expect(page.locator("#seed-label")).to_have_text("GILD-24")
        start = page.evaluate("window.storageProbe")
        first = status.inner_text()
        startup_notice = page.locator("#notice").inner_text()
        assert start["reads"] == 1 and start["attempts"] == 0, start
        if mode == "denied" and expected == "candidate":
            expect(status).to_contain_text(STATUS_FAIL)
            assert STATUS_OK not in first, first
        else:
            expect(status).to_have_text(STATUS_OK)
        if mode == "corrupt":
            assert "restor" in startup_notice.lower() or "unread" in startup_notice.lower(), startup_notice
        page.get_by_role("button", name="Roll the die twice").click()
        expect(page.get_by_role("heading", name="Choose a cast")).to_be_visible()
        expect(page.locator("#tray")).to_have_attribute("aria-label", "Cast A Brass, Cast B Glass")
        after = page.evaluate("window.storageProbe")
        expected_writes = int(mode != "denied")
        assert after["attempts"] == 1 and after["writes"] == expected_writes, after
        if mode == "denied":
            expect(status).to_contain_text(STATUS_FAIL)
        else:
            expect(status).to_have_text(STATUS_OK)
        page.get_by_role("button", name="Run ledger").click()
        page.get_by_text("Transfer run file", exact=True).click()
        exp = page.get_by_label("Run JSON").input_value()
        assert json.loads(exp) == {"version": 1, "seed": "GILD-24", "events": [["roll"]]}
        if mode != "denied":
            assert page.evaluate("k => localStorage.getItem(k)", KEY) == exp
        page.get_by_role("button", name="Review decisions").click()
        expect(page.locator("#replay-bar")).to_contain_text("Replay 0 / 1")
        page.get_by_role("button", name="Next").click()
        expect(page.locator("#replay-bar")).to_contain_text("Replay 1 / 1")
        page.get_by_role("button", name="Return to live run").click()
        expect(page.get_by_role("heading", name="Choose a cast")).to_be_visible()
        assert page.evaluate("window.storageProbe.attempts") == 1
        if mode != "denied":
            page.reload()
            expect(page.get_by_role("heading", name="Choose a cast")).to_be_visible()
            expect(status).to_have_text(STATUS_OK)
            assert page.evaluate("k => localStorage.getItem(k)", KEY) == exp
            assert page.evaluate("window.storageProbe.attempts") == 0
        print(json.dumps(dict(revision=expected, engine=browser.version, mode=mode,
            first_paint=first, startup_notice=startup_notice, storage_attempts=after,
            export_and_read_only_replay="PASS",
            reload="PASS" if mode != "denied" else "not expected when storage denied"), ensure_ascii=False))
    finally:
        context.close()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--expect", choices=["baseline", "candidate"], required=True)
    opt = parser.parse_args()
    assert (opt.site / "index.html").is_file()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=opt.site))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for mode in ("denied", "corrupt", "normal"):
                drive(browser, f"http://127.0.0.1:{server.server_port}/", mode, opt.expect)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
