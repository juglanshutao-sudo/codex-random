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
    expect(page.locator("#last-note")).to_contain_text("3 同位，0 异位")
    expect(page.locator("#rounds")).to_have_text("已猜 2 / 8")
    assert page.locator("#last-note").bounding_box()["y"] < page.viewport_size["height"]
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
    page.locator("#try-branch summary").click()
    page.locator("#branch-code").fill("1799")
    page.locator("#branch-form button").click()
    expect(page.locator("#branch-result")).to_contain_text("四位数字")
    page.locator("#branch-code").fill("1344")
    page.locator("#branch-form button").click()
    rows=page.locator(".branches tbody tr")
    assert sum(int(r.locator("td").last.inner_text()) for r in rows.all())==256
    assert rows.filter(has_text="0 / 1").locator("td").last.inner_text()=="44"
    page.set_viewport_size({"width":1160,"height":1100})
    page.locator("#modal").screenshot(path=root/"evidence/rehearsal.png")
    page.set_viewport_size({"width":390,"height":844})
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
    # Native button activation must coexist with unmodified digit shortcuts.
    first=page.locator('[data-color="1"]')
    first.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#sockets .bead")).to_have_count(1)
    page.locator('[data-slot="0"]').focus()
    page.keyboard.press("Enter")
    expect(page.locator('[data-slot="0"]')).to_have_attribute("aria-pressed","true")
    page.keyboard.type("2345")
    expect(page.locator("#submit")).to_be_focused()
    first.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#rounds")).to_have_text("已猜 0 / 8")
    page.locator("#submit").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#rounds")).to_have_text("已猜 1 / 8")
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    touch=mobile.new_page()
    touch.goto(f"http://127.0.0.1:{srv.server_port}/")
    for guess in ("1122","1344"):
        for d in guess:
            touch.locator(f'[data-color="{d}"]').tap()
        touch.locator("#submit").tap()
    expect(touch.locator("#last-note")).to_contain_text("3 同位，0 异位")
    note=touch.locator("#last-note").bounding_box()
    assert 0<=note["y"] and note["y"]+note["height"]<=844
    mobile.close()
    assert not errors,errors
    browser.close()
    print("桌面/390px 完整四幕胜局、八幕败局、提示、草稿及终局重开、导出验证、坏存档、逐幕回放通过。")
    print("原生 Enter 排珠及选位、满草稿回改不耗幕、数字填满转提交焦点、390×844 触屏双次提交的近端反馈、256 项候选分支和 44 项分桶通过。")
