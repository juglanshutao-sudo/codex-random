"""Drive the game over loopback HTTP; Chromium path may be set with CHROMIUM."""
import json
import os
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as srv, tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    Thread(target=srv.serve_forever, daemon=True).start()
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1320, "height": 850}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{srv.server_port}/")
    expect(page.locator("#remaining")).to_have_text("1,296")
    for s in "1122":
        page.locator(f'[data-color="{s}"]').click()
    page.locator("#submit").click()
    expect(page.locator("#remaining")).to_have_text("256")
    page.keyboard.type("1344")
    page.locator("#submit").click()
    expect(page.locator("#remaining")).to_have_text("9")
    page.keyboard.type("133")
    page.reload()
    expect(page.locator("#sockets .bead")).to_have_count(3)
    page.keyboard.type("4")
    page.screenshot(path=root/"evidence/desktop.png", full_page=True)
    page.set_viewport_size({"width":390, "height":844})
    page.screenshot(path=root/"evidence/mobile.png", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.locator('[data-slot="0"]').click()
    page.locator("#erase").click()
    expect(page.locator("#submit")).to_be_disabled()
    page.locator('[data-color="1"]').click()
    page.locator("#submit").click()
    expect(page.locator("#remaining")).to_have_text("1")
    page.locator("#hint").click()
    page.locator("#adopt").click()
    page.locator("#submit").click()
    expect(page.locator("#draft-title")).to_contain_text("猜中了")
    page.locator("#replay").click()
    page.locator("#prev").click()
    expect(page.locator(".analysis-box")).to_contain_text("第 3 幕")
    page.locator("#close").click()
    with page.expect_download() as dl:
        page.locator("#export").click()
    output=Path(td)/"replay.json"
    dl.value.save_as(output)
    assert json.loads(output.read_text()) == json.loads((root/"fixtures/opening-night.json").read_text())
    page.locator("#file").set_input_files(output)
    expect(page.locator(".analysis-box")).to_contain_text("开场")
    page.locator("#next").click()
    expect(page.locator(".analysis-box")).to_contain_text("256")
    page.locator("#close").click()
    broken=json.loads(output.read_text())
    broken["turns"][0]["remaining"] += 1
    page.locator("#file").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":json.dumps(broken).encode()})
    expect(page.locator("#notice")).to_contain_text("第 1 幕")
    expect(page.locator("#draft-title")).to_contain_text("猜中了")
    page.locator("#new").click()
    page.locator("#new-seed").fill("4294967296")
    page.locator("#start").click()
    expect(page.locator("#dialog-error")).to_contain_text("请输入")
    page.locator("#new-seed").fill("0")
    page.locator("#start").click()
    for i in range(8):
        page.keyboard.type("2222")
        page.locator("#submit").click()
    expect(page.locator("#draft-title")).to_contain_text("八幕已尽")
    page.reload()
    expect(page.locator("#draft-title")).to_contain_text("八幕已尽")
    page.evaluate("localStorage.setItem('wick-theatre/1','{')")
    page.reload()
    expect(page.locator("#notice")).to_contain_text("无法核验")
    assert not errors,errors
    browser.close()
    print("桌面/390px 完整四幕胜局、八幕败局、提示、草稿与终局重开、导出回读、逐幕回放、篡改/坏存档恢复、种子边界通过。")
