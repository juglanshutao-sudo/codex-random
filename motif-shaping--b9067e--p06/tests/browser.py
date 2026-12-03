"""Exercise the browser and capture a reproducible example. Run from the project root."""
import argparse
import json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
from playwright.sync_api import sync_playwright

opts = argparse.ArgumentParser()
opts.add_argument("--output", type=Path, required=True)
opts.add_argument("--chromium", default=shutil.which("chromium"))
args = opts.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    config = {"headless": True}
    if args.chromium:
        config["executable_path"] = args.chromium
    browser = pw.chromium.launch(**config)
    ctx = browser.new_context(viewport={"width": 1280, "height": 880})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.locator("#openSave").click()
    page.locator("#openSave:enabled").wait_for()
    assert "还没有" in page.locator("#notice").inner_text()
    page.locator("#target").fill("21")
    page.locator('label:has([value="k2tog"])').click()
    page.locator("#motifs").fill("1-24")
    page.locator("form button").click()
    assert "最多可做 0 次" in page.locator("#error").inner_text() and page.locator("#save").is_disabled()
    page.locator("#motifs").fill("6–9, 15–18")
    page.locator("#name").fill("双麻花腰线")
    page.locator("form button").click()
    assert "成 21" in page.locator("#checksum").inner_text()
    page.locator("#save").click()
    page.locator("#steps input").nth(0).check()
    page.locator("#steps input").nth(1).check()
    page.locator("#openSave:enabled").wait_for()
    page.reload()
    page.locator("#openSave:enabled").wait_for()
    assert "双麻花腰线" == page.locator("#sheetName").inner_text()
    assert page.locator("#steps input:checked").count() == 2
    page.locator("#target").fill("20")
    page.locator("#openSave").click()
    page.locator("#openSave:enabled").wait_for()
    assert page.locator("#target").input_value() == "21"
    page.locator("#openSave").focus()
    page.keyboard.press("Tab")
    assert page.locator("#save").evaluate("(b)=>document.activeElement===b")
    assert page.locator("#save").evaluate("(b)=>getComputedStyle(b).outlineStyle") != "none"
    page.screenshot(path=out / "desktop.png")
    with page.expect_download() as download:
        page.locator("#export").click()
    download.value.save_as(out / "row.json")
    exported = json.loads((out / "row.json").read_text())
    assert exported["anchors"] == [4, 12, 20] and exported["completedSteps"] == [1, 2]
    page.pdf(path=out / "row.pdf",format="A4",print_background=True)
    mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    phone = mobile.new_page()
    phone.on("pageerror", lambda e: errors.append(str(e)))
    phone.goto(url)
    assert not phone.locator("#settings").evaluate("(e)=>e.open")
    phone.locator("summary").tap()
    phone.locator('label:has([value="M1"])').tap()
    phone.locator("#name").fill("双麻花袖口")
    phone.locator("form button").tap()
    phone.locator("#next").tap()
    assert phone.locator("#pageNumber").inner_text().startswith("2 /")
    phone.locator("#save").tap()
    phone.locator("#steps input").nth(0).check()
    phone.locator("#openSave:enabled").wait_for()
    phone.reload()
    phone.locator("#openSave:enabled").wait_for()
    assert phone.locator("#sheetName").inner_text() == "双麻花袖口" and phone.locator("#steps input:checked").count() == 1
    phone.locator("#next").tap()
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    phone.screenshot(path=out / "mobile.png")
    # A corrupt V1 record on first open should leave a usable example.
    fresh=browser.new_context()
    fresh.add_init_script("localStorage.setItem('motif-shaping:pattern:1','bad')")
    damaged=fresh.new_page()
    damaged.goto(url)
    damaged.locator("#openSave:enabled").wait_for()
    assert "无法读取" in damaged.locator("#notice").inner_text() and damaged.locator("#sheetName").inner_text() == "双麻花衣片"
    damaged.locator("#save").click()
    damaged.locator("#openSave:enabled").wait_for()
    damaged.reload()
    damaged.locator("#openSave:enabled").wait_for()
    assert "已恢复" in damaged.locator("#notice").inner_text()
    assert not errors, errors
    print("Desktop 1280×880 and phone 390×844: generate, impossible-input recovery, focus, local save, reopen, reload, progress, export, print, page navigation, corrupt record fallback and horizontal viewport fit passed.")
    browser.close()

server.shutdown()
