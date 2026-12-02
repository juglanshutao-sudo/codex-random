"""Replay the original bridgecut/1 downloads in a real browser."""
import argparse
from contextlib import contextmanager
from functools import partial
import gzip
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[1]
KEY = "bridgecut.sheet.v1"
HASHES = {
    2944: "0c74c1eeb4a57b3f0e2bf9d66428df8719ebe3db3c046c32500856f9694cb289",
    3000: "9f2098b6c37751b16ffd2f627c9dd56bc4379f3bfa53fe91c1d287216532225c",
    3001: "733017c16d654568f7aa11ed7cff7acffbf06990416f42f42e5153618753d35c",
    3008: "536d15e1f642d261b23061979a267ad4dcb443930492e0a97f2540f68a48778a",
    3399: "4f4c77bc82b40221ef6c4811bc75dc70679b1f17c1153e70d10aaa8c98edab1b",
}
SVG_SHA = "afcb38a5ef885f63b87ca4050ed37a9000cec252cbc6343e0cd281fb8cfa2fcb"


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def snapshot(source, count):
    return dict(source, bridges=source["bridges"][:count])


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def site(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def open_file(page, payload, accepted=True):
    page.locator("#notice").evaluate("el => el.textContent = ''")
    page.locator("#designfile").set_input_files({
        "name": "dense.bridgecut.json", "mimeType": "application/json", "buffer": payload,
    })
    expect(page.locator("#notice")).to_contain_text("已重开" if accepted else "无法打开", timeout=30000)
    return page.locator("#notice").inner_text()


def download(page, button):
    with page.expect_download() as pending:
        page.locator(button).click(timeout=60000)
    return pending.value.path().read_bytes()


def count(page):
    return int(page.locator("#bridgeCount").inner_text())


def stored(page):
    return page.evaluate("key => localStorage.getItem(key)", KEY)


def replay(page, source, baseline):
    counts = {}
    for n, expected_hash in HASHES.items():
        document = snapshot(source, n)
        payload = encode(document)
        assert sha(payload) == expected_hash
        page.locator("#presets").select_option("blank")
        accept = not baseline or n <= 3000
        notice = open_file(page, payload, accept)
        assert count(page) == (n if accept else 0)
        counts[n] = {"sha256": expected_hash, "notice": notice, "reopened": accept}
        if accept:
            assert json.loads(download(page, "#save")) == document
            assert json.loads(stored(page)) == document
            page.reload()
            assert count(page) == n and json.loads(download(page, "#save")) == document
            counts[n]["islands"] = int(page.locator("#count").inner_text())
            if n == 3399:
                exported = sha(download(page, "#export"))
                assert exported == SVG_SHA
                counts[n]["svg_sha256"] = exported

    rejected = {}
    if not baseline:
        for label, change in (("endpoint", {"b": {"x": 216, "y": 0}}), ("width", {"width": 6.5})):
            invalid = snapshot(source, 3399)
            invalid["bridges"][-1] = dict(invalid["bridges"][-1], **change)
            rejected[label] = open_file(page, encode(invalid), accepted=False)
            assert "桥位或宽度无效" in rejected[label]
            assert count(page) == 3399 and stored(page).encode() == encode(source)
            assert download(page, "#save") == encode(source)
    open_file(page, encode(snapshot(source, 3000)))
    page.locator("#apply").click()
    assert json.loads(stored(page)) == snapshot(source, 3001)
    page.locator("#apply").click()
    assert count(page) == 3002
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.locator("#undo").click()
    undo = count(page)
    if baseline:
        assert undo == 3002 and errors
    else:
        assert undo == 3001 and json.loads(download(page, "#save")) == snapshot(source, 3001)
        page.locator("#redo").click()
        assert count(page) == 3002 and not errors

    open_file(page, encode(snapshot(source, 2944)))
    page.locator("#all").click()
    assert json.loads(stored(page)) == snapshot(source, 3008)
    page.reload()
    after_reload = {"bridges": count(page), "design": page.locator("#name").inner_text()}
    assert after_reload["bridges"] == (0 if baseline else 3008)
    if not baseline:
        recorded = json.loads(download(page, "#save"))
        assert recorded == snapshot(source, 3008)
        # Continue the recovered draft through the last seven ordinary 64-bridge batches.
        clicks = 0
        while page.locator("#all").is_enabled():
            page.locator("#all").click()
            clicks += 1
            assert clicks <= 7
        assert json.loads(download(page, "#save")) == source
        assert sha(download(page, "#export")) == SVG_SHA
    return {"checkpoints": counts, "undo_from_3002": undo, "undo_errors": errors,
            "reload_after_generating_3008": after_reload, "invalid_large_file_controls": rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=PROJECT, help="source or unpacked offline ZIP")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    source = json.loads(gzip.decompress((PROJECT / "checks/fixtures/v3-checker.bridgecut.json.gz").read_bytes()))
    with site(args.site) as url, sync_playwright() as api:
        browser = api.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
                                      args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page()
        page.goto(url)
        result = replay(page, source, args.baseline)
        print(json.dumps({"chromium": browser.version, "baseline": args.baseline, **result},
                         ensure_ascii=False, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
