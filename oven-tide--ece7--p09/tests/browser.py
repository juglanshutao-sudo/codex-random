"""Run with Python 3 + Playwright and Chromium. A temporary server binds to loopback only."""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence"
solutions = [json.loads(x) for x in (evidence / "v0.ndjson").read_text().splitlines()]
logs = []
errors = []
external = []

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
origin = "http://127.0.0.1:" + str(server.server_port) + "/"

def configure(ctx):
    def guard(route):
        if not route.request.url.startswith(origin):
            external.append(route.request.url)
            route.abort()
        else:
            route.continue_()
    ctx.route("**/*", guard)
    page = ctx.new_page()
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(origin)
    return page

def click_action(page, text):
    page.locator(f'[data-action="{text}"]').click()

def reset(page):
    page.locator("#reset").click()
    page.get_by_role("dialog").get_by_role("button", name="重开", exact=True).click()

def play(page, seq):
    for action in seq:
        click_action(page, action)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox", "--disable-dev-shm-usage"])
    logs.append("Chromium " + browser.version + "; loopback-only HTTP entry; external requests blocked")
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    page = configure(ctx)
    assert page.title().startswith("炉班")
    page.get_by_role("button", name="玩法",exact=True).focus()
    page.keyboard.press("Enter")
    assert page.get_by_role("dialog").is_visible()
    page.keyboard.press("Escape")
    assert not page.get_by_role("dialog").is_visible()
    click_action(page,"load:1")
    assert page.locator("#load").inner_text() == "1 / 2"
    page.screenshot(path=evidence / "desktop.png")
    click_action(page,"load:0")
    assert page.locator("#load").inner_text() == "2 / 2"
    page.locator("#undo").click()
    assert page.locator("#time").inner_text() == "06:05"
    page.locator("#shift").select_option("1")
    assert page.locator("#time").inner_text() == "07:20"
    click_action(page, "load:0")
    page.reload()
    assert page.locator("#time").inner_text() == "07:25"
    page.locator("#shift").select_option("0")
    assert page.locator("#time").inner_text() == "06:05"
    assert "芝麻圆包" in page.locator("#racks").inner_text()
    logs.append("keyboard help and Esc; two occupied slots; undo, cross-shift resume and page reload passed")
    for demo in solutions:
        page.locator("#shift").select_option(str(demo["id"]))
        if page.locator("#reset").is_enabled():
            reset(page)
        play(page, demo["actions"])
        result = page.locator("#result").inner_text()
        assert "全单交付" in result
        assert f'{demo["orders"]} / {demo["orders"]}' in result
        page.locator("#seeLog").click()
        assert page.locator(".history li").count() == len(demo["actions"])
        page.get_by_role("button", name="返回", exact=True).click()
        logs.append(f'{demo["name"]}: UI delivered {demo["orders"]}/{demo["orders"]}, history {len(demo["actions"])} entries')
        if demo["id"]==2:
            page.screenshot(path=evidence / "win.png", full_page=True)
    page.locator("#shift").select_option("0")
    reset(page)
    while page.locator("#wait").is_enabled():
        click_action(page, "wait")
    assert "未达标" in page.locator("#result").inner_text()
    assert "0 / 4" in page.locator("#result").inner_text()
    page.locator("#undo").click()
    assert page.locator("#wait").is_enabled()
    logs.append("first shift all waits lost 0/4; undo reopened last turn")
    page.evaluate("localStorage.setItem('oven-tide.records.v1','{')")
    page.reload()
    assert page.locator("#time").inner_text() == "06:00" and page.locator("#saveNote").inner_text()
    logs.append("malformed save recovered to 06:00 with visible notice")
    mobile = browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    p = configure(mobile)
    p.screenshot(path=evidence / "mobile.png", full_page=True)
    for width in [320,390,768,1280]:
        p.set_viewport_size({"width":width,"height":844})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    p.set_viewport_size({"width":390,"height":844})
    p.locator('[data-action="load:0"]').tap()
    assert p.locator("#time").inner_text()=="06:05"
    assert not errors and not external, (errors,external)
    logs.append("390px touch loaded bread; no horizontal overflow at 320/390/768/1280; zero script errors and zero external requests")
    browser.close()
server.shutdown()
print("\n".join(logs))
