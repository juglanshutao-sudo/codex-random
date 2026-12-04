"""Replay the same keyboard sequence on the audited app or the W2 candidate."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

PROJECT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def export_bytes(page, path):
    with page.expect_download() as download:
        page.locator("#export").click()
    download.value.save_as(path)
    return path.read_bytes()


def import_replay(page, file):
    with page.expect_file_chooser() as chooser:
        page.locator("#import").click()
    chooser.value.set_files(file)
    expect(page.locator("#modal")).to_be_visible()


def turn_and_focus(page):
    return [page.locator("#modal .analysis-box strong").inner_text(),
            page.evaluate("document.activeElement.id || document.activeElement.tagName")]


def escape(page):
    page.keyboard.press("Escape")
    expect(page.locator("#modal")).not_to_be_visible()
    return page.evaluate("document.activeElement.id || document.activeElement.tagName")


def drive(page, root, url, temp, baseline):
    page.goto(url)
    page.locator("#new").click()
    page.locator("#new-seed").fill("42")
    page.locator("#start").click()
    page.keyboard.type("1122")
    page.keyboard.press("Enter")
    page.keyboard.type("56")
    save = "localStorage.getItem('wick-theatre/1')"
    original = page.evaluate(save)
    state = json.loads(original)
    assert state["log"]["seed"] == 42 and len(state["log"]["turns"]) == 1
    assert state["draft"] == ["5", "6", "", ""]
    before = export_bytes(page, temp / "before.json")
    assert json.loads(before) == state["log"]

    fixture = root / "fixtures/opening-night.json"
    import_replay(page, fixture)
    expect(page.locator("#prev")).to_be_disabled()
    page.locator("#next").focus()
    expect(page.locator("#next")).to_be_focused()
    trace = [turn_and_focus(page)]
    for _ in range(8):
        page.keyboard.press("Enter")
        trace.append(turn_and_focus(page))

    returned_from_import = escape(page)
    page.locator("#replay").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#modal .analysis-box")).to_contain_text("第 1 幕")
    returned_from_local = escape(page)

    empty = json.loads(fixture.read_text())
    empty["turns"] = []
    import_replay(page, {"name": "empty.json", "mimeType": "application/json",
                         "buffer": json.dumps(empty).encode()})
    expect(page.locator("#prev")).to_be_disabled()
    expect(page.locator("#next")).to_be_disabled()
    empty_focus = turn_and_focus(page)[1]
    returned_from_empty = escape(page)

    after = export_bytes(page, temp / "after.json")
    assert page.evaluate(save) == original and before == after
    page.reload()
    expect(page.locator("#seed")).to_have_text("#42")
    expect(page.locator("#rounds")).to_contain_text("1 / 8")
    assert page.locator("#sockets .bead").all_text_contents() == ["5", "6"]
    assert page.evaluate(save) == original

    result = dict(trace=trace, escape_to=[returned_from_import, returned_from_local,
                                         returned_from_empty], empty_focus=empty_focus,
                  seed=42, turns=1, draft="56", storage_unchanged=True,
                  export_sha256=hashlib.sha256(after).hexdigest())
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if baseline:
        assert trace[:3] == [["开场", "next"], ["第 1 幕", "BODY"], ["第 1 幕", "BODY"]]
    else:
        expected = [[f"第 {step} 幕" if step else "开场", focus]
                    for step, focus in [(0, "next"), (1, "next"), (2, "next"), (3, "next"),
                                        (4, "prev"), (3, "prev"), (2, "prev"), (1, "prev"),
                                        (0, "next")]]
        assert trace == expected and empty_focus == "close"
        assert result["escape_to"] == ["import", "replay", "import"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=PROJECT)
    parser.add_argument("--expect-baseline", action="store_true")
    args = parser.parse_args()
    root = args.site.resolve()
    assert (root / "index.html").is_file()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"))
            print("Chromium", browser.version, flush=True)
            page = browser.new_page(viewport={"width": 1320, "height": 850}, accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            drive(page, root, f"http://127.0.0.1:{server.server_port}/", Path(tmp), args.expect_baseline)
            assert not errors, errors
            browser.close()


if __name__ == "__main__":
    main()
