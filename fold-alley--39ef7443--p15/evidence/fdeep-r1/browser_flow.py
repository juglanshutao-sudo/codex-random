"""Build the two-bay case by hand controls and reopen the download in a second Chromium."""
import argparse
import functools
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
DESIGN = json.loads((HERE / "input.json").read_text())
STORAGE = "fold-alley.project.v1"


class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def form_field(page, key):
    return page.locator(f'#edit [name="{key}"]')


def edit(page, values):
    for key, value in values.items():
        if key == "type":
            form_field(page, key).select_option(value)
        elif key != "id":
            form_field(page, key).fill(str(value))


def apply(page):
    page.locator("#apply").click()
    expect(page.locator("#message")).to_have_text("Building updated.")


def capture_state(page):
    return json.loads(page.evaluate("key => localStorage.getItem(key)", STORAGE))


def ui_state(page):
    """Observe fields, not the app's model. Select each building with a real click."""
    observed = []
    for row in page.locator("#rows button").all():
        row.click()
        fields = {key: form_field(page, key).input_value() for key in ("name", "type", "x", "w", "h", "d")}
        for key in ("x", "w", "h", "d"):
            fields[key] = int(fields[key])
        observed.append(dict(id=row.get_attribute("data-select"), **fields))
    return dict(title=page.locator("#title").inner_text(), angle=int(page.locator("#angle").input_value()), buildings=observed)


def downloads(page, folder):
    folder.mkdir()
    names = {}
    for kind, name in (("save", "street.fold.json"), ("pdf", "sheet.pdf"), ("svg", "sheet.svg")):
        if kind != "save":
            page.locator("#export").click()
        with page.expect_download() as event:
            page.locator("#" + kind).click()
        item = event.value
        assert item.failure() is None
        path = folder / name
        item.save_as(path)
        names[name] = dict(filename=item.suggested_filename, bytes=path.stat().st_size, sha256=digest(path))
    return names


def reject(page, key, attempted, valid, reason, output, picture=None):
    committed = capture_state(page)
    emitted = []
    def received(item):
        emitted.append(item.suggested_filename)
    page.on("download", received)
    form_field(page, key).fill(str(attempted))
    page.locator("#apply").click()
    status = page.locator("#message")
    expect(status).to_contain_text(reason)
    message = status.inner_text()
    if picture:
        page.screenshot(path=output / picture, full_page=True)
    page.locator("#export").click()
    expect(page.locator("#dialog")).not_to_be_visible()
    expect(status).to_have_text(message)
    page.locator("#save").click()
    expect(status).to_have_text(message)
    assert capture_state(page) == committed
    form_field(page, key).fill(str(valid))
    apply(page)
    assert not emitted, emitted
    page.remove_listener("download", received)
    return dict(field=key, input=attempted, restored=valid, message=message, blocked_export=True,
                persisted_state_unchanged=True, downloads_during_rejection=emitted)


def run(root, out):
    out.mkdir(parents=True, exist_ok=False)
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHTTP, directory=str(root)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"
    errors = []
    result = dict(runtime_sha256={n: digest(root / n) for n in
                  ("index.html", "core.js", "studio.js", "studio.css", "model.js", "section.js")})
    try:
        with sync_playwright() as pw:
            def fresh():
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
                page = browser.new_page(viewport=dict(width=1320, height=950), accept_downloads=True)
                page.on("pageerror", lambda error: errors.append(str(error)))
                response = page.goto(url)
                assert response.status == 200
                expect(page.locator("#title")).to_have_text("Mercer Lane")
                expect(page.locator("#rows button")).to_have_count(5)
                assert page.evaluate("key => localStorage.getItem(key)", STORAGE) is None
                return browser, page

            browser, page = fresh()
            result["browser_version"] = browser.version
            # There is no New command. Start with a blank sheet using only visible controls.
            for _ in range(5):
                page.locator("#remove").click()
                page.locator("#confirmRemove").click()
            expect(page.locator("#rows button")).to_have_count(0)
            page.locator("#rename").click()
            page.locator("#newTitle").fill(DESIGN["title"])
            page.locator("#confirmName").click()
            page.screenshot(path=out / "01-empty.png", full_page=True)
            first, second = DESIGN["buildings"]
            for item in (dict(first, w=52, h=62), second):
                page.locator("#add").click()
                edit(page, item)
                apply(page)
            page.locator('#rows [data-select="bay1"]').click()
            edit(page, {"w":53, "h":63})
            apply(page)
            checks = [
                reject(page, "x", 7, 8, "8 mm margin", out),
                reject(page, "h", 64, 63, "97 mm or less", out, "02-closure-rejected.png"),
            ]
            page.locator('#rows [data-select="bay2"]').click()
            checks.extend([
                reject(page, "x", 60, 64, "3 mm of paper", out),
                reject(page, "x", 63, 64, "3 mm of paper", out, "03-bridge-rejected.png"),
            ])
            # The right edge limit on a 43 mm bay is 246+43=289, followed by 8 mm margin.
            edit(page, {"x":246}); apply(page)
            checks.append(reject(page, "x", 247, 246, "8 mm margin", out))
            edit(page, {"x":64}); apply(page)
            page.locator("#angle").fill(str(DESIGN["angle"]))
            page.screenshot(path=out / "04-new-street.png", full_page=True)
            result["rejections"] = checks
            result["before_ui"] = ui_state(page)
            result["before"] = downloads(page, out / "before")
            assert json.loads((out / "before/street.fold.json").read_text()) == DESIGN
            assert capture_state(page) == DESIGN
            browser.close()

            browser, page = fresh()
            result["clean_reopen"] = dict(new_browser_process=True, same_http_origin=True, startup_title="Mercer Lane",
                                         startup_count=5, startup_storage=None)
            with page.expect_file_chooser() as chooser:
                page.locator("#open").click()
            chooser.value.set_files(out / "before/street.fold.json")
            expect(page.locator("#title")).to_have_text(DESIGN["title"])
            result["reopened_ui"] = ui_state(page)
            expected_ui = {k:DESIGN[k] for k in ("title","angle","buildings")}
            assert result["before_ui"] == result["reopened_ui"] == expected_ui
            page.locator("#sheetTab").click()
            expect(page.locator('#stage [data-kind="cut"]')).to_have_count(4)
            page.screenshot(path=out / "05-reopened-sheet.png", full_page=True)
            result["reopened"] = downloads(page, out / "reopened")
            assert result["before"] == result["reopened"]
            assert capture_state(page) == DESIGN
            browser.close()
            assert not errors, errors
            result["uncaught_page_errors"] = errors
            result["all_downloads_byte_identical"] = True
            save_json(out / "browser.json", result)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for raw downloads and screenshots")
    parser.add_argument("--app", type=Path, default=HERE.parents[1], help="app directory to serve")
    args = parser.parse_args()
    run(args.app.resolve(), args.output.resolve())
