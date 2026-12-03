"""Run from any directory with Python Playwright and a Chromium installation."""
import argparse
import json
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def command(page, text):
    page.locator("#cmd").fill(text)
    page.locator("#cmd").press("Enter")
    assert not page.locator("#message").inner_text().startswith("!"), text


def check_layout(browser, url, width, output):
    page = browser.new_page(viewport={"width": width, "height": 850})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.select_option("#scene", "hold")
    for cmd in ["auto fifo", "rewind 14 fifo", "wait", "finish fifo", "compare"]:
        command(page, cmd)
    assert page.locator("#tools [data-auto]:visible").count() == 0
    assert page.locator(".reader").count() == 6
    assert "分歧 #14" in page.locator("#cut").inner_text()
    for job, old, new, delta in [("J3", "23", "24", "+1"), ("J5", "26", "18", "-8"), ("J6", "18", "19", "+1")]:
        card = page.locator('[data-request="' + job + '"]')
        assert card.locator("tbody tr").nth(1).locator("td").all_text_contents() == [old, new]
        assert "完成差 " + delta + " 拍" in card.locator(".delta").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    columns = page.locator(".reader").first.locator("tbody tr").first.locator("td")
    left, right = columns.nth(0).bounding_box(), columns.nth(1).bounding_box()
    assert left["x"] + left["width"] <= right["x"] + 1
    assert abs(left["y"] - right["y"]) < 1
    if output:
        output.mkdir(parents=True, exist_ok=True)
        page.locator("#comparison").screenshot(path=output / f"comparison-{width}.png")
    assert not errors, errors
    page.close()
    print(f"PASS {width}px: six reader cards, aligned original/revision, no horizontal overflow")


def check_portability(browser, url, folder):
    page = browser.new_page(viewport={"width": 390, "height": 850})
    page.goto(url)
    page.select_option("#scene", "hold")
    command(page, "auto fifo")
    command(page, "rewind 14 fifo")
    page.locator("details summary").click()

    def download(name):
        target = folder / name
        with page.expect_download() as result:
            page.locator("#save").click()
        result.value.save_as(target)
        return target

    def upload(path):
        page.locator("#source").set_input_files(path)
        page.wait_for_function("name => document.querySelector('#message').textContent === '已打开 '+name", arg=path.name)

    def cli(path, commands, success=True):
        result = subprocess.run(["node", str(ROOT / "cli.js"), "--replay", str(path)],
                                text=True, input=commands, capture_output=True)
        assert (result.returncode == 0) == success, result.stderr
        return result.stdout + result.stderr

    pending = download("pending.json")
    page.reload()
    if page.locator("details").get_attribute("open") is None:
        page.locator("details summary").click()
    upload(pending)
    assert "等待改判 #14" in page.locator("#board").inner_text()
    assert "unload D2" not in page.locator("#options").inner_text()
    assert "请选择不同" in cli(pending, "unload D2\nquit\n")
    live = folder / "mid-from-cli.json"
    cli(pending, f"wait\nsave {live}\nquit\n")
    upload(live)
    assert page.locator("#clock").inner_text() == "t=12"
    assert not page.locator("#tools [data-compare]").is_visible()
    command(page, "finish fifo")
    command(page, "compare")
    expected = page.locator("#readers").inner_text()
    finished = download("finished-from-browser.json")
    page.reload()
    if page.locator("details").get_attribute("open") is None:
        page.locator("details summary").click()
    upload(finished)
    page.locator("#tools [data-compare]").click()
    assert page.locator("#readers").inner_text() == expected
    assert "分歧 #14" in page.locator("#cut").inner_text()
    final_cli = cli(finished, "compare\nquit\n")
    assert "J5  23→15  26→18" in final_cli and "J6  17→18  18→19" in final_cli
    corrupt = folder / "bad-time.json"
    record = json.loads(finished.read_text())
    record["branch"]["originalActions"][0]["t"] = 1
    corrupt.write_text(json.dumps(record))
    assert "timestamp" in cli(corrupt, "", success=False)
    page.locator("#source").set_input_files(corrupt)
    page.wait_for_function("document.querySelector('#message').textContent.startsWith('!')")
    assert page.locator("#readers").inner_text() == expected
    command(page, "compare")
    upload(ROOT / "examples" / "original.json")
    assert page.locator("#clock").inner_text() == "t=26"
    assert not page.locator("#tools [data-compare]").is_visible()
    page.close()
    print("PASS browser download/reload before revision, CLI-to-browser mid-shift, completed browser-to-CLI, corrupt input recovery, V1 import")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--chromium", default="/usr/bin/chromium")
    args.add_argument("--screens", type=Path)
    options = args.parse_args()
    handler = partial(QuietFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=options.chromium)
            url = f"http://127.0.0.1:{server.server_port}/"
            for width in [320, 390, 1280]:
                check_layout(browser, url, width, options.screens)
            with tempfile.TemporaryDirectory() as directory:
                check_portability(browser, url, Path(directory))
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
