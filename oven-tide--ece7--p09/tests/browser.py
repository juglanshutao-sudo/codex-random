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
    wait_for_save(page)
    return page

def wait_for_save(page):
    page.locator("body:not([aria-busy=true])").wait_for()

def click_action(page, text):
    page.locator(f'[data-action="{text}"]').click()
    wait_for_save(page)

def reset(page):
    page.locator("#reset").click()
    page.get_by_role("dialog").get_by_role("button", name="重开", exact=True).click()
    wait_for_save(page)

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
    state_chip=page.locator(".ticket .job-oven")
    assert state_chip.evaluate("el => [getComputedStyle(el).color,getComputedStyle(el).backgroundColor]") == ["rgb(68, 49, 24)","rgb(232, 215, 181)"]
    page.screenshot(path=evidence / "desktop.png")
    click_action(page,"load:0")
    assert page.locator("#load").inner_text() == "2 / 2"
    page.locator("#undo").click()
    wait_for_save(page)
    assert page.locator("#time").inner_text() == "06:05"
    page.locator("#shift").select_option("1")
    wait_for_save(page)
    assert page.locator("#time").inner_text() == "07:20"
    click_action(page, "load:0")
    page.reload()
    wait_for_save(page)
    assert page.locator("#time").inner_text() == "07:25"
    page.locator("#shift").select_option("0")
    wait_for_save(page)
    assert page.locator("#time").inner_text() == "06:05"
    assert "芝麻圆包" in page.locator("#racks").inner_text()
    logs.append("keyboard help and Esc; two occupied slots; undo, cross-shift resume and page reload passed")
    exports = evidence / "exports"
    exports.mkdir(exist_ok=True)
    for demo in solutions:
        page.locator("#shift").select_option(str(demo["id"]))
        wait_for_save(page)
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
        page.locator("#records").click()
        with page.expect_download() as found:
            page.locator("#exportReplay").click()
        path = exports / found.value.suggested_filename
        found.value.save_as(path)
        record = json.loads(path.read_text())
        assert record == {"format":"oven-tide","version":1,"id":demo["id"],"actions":demo["actions"]}
        before = page.evaluate("localStorage.getItem('oven-tide.records.v1')")
        page.locator("#importReplay").set_input_files(path)
        page.get_by_text("已打开 "+path.name,exact=False).wait_for()
        assert page.locator("#position").inner_text().startswith("0 /")
        for _ in demo["actions"]:
            page.locator("#nextStep").click()
        assert f'交付 {demo["orders"]} / {demo["orders"]}' in page.locator("#replayNumbers").inner_text()
        page.locator("#backStep").click()
        page.locator("#nextStep").click()
        if demo["id"]==1:
            page.screenshot(path=evidence / "replay.png")
        assert page.evaluate("localStorage.getItem('oven-tide.records.v1')")==before
        page.locator("#closeArchive").click()
        logs.append(f'UI export/read/import {path.name}; {len(demo["actions"])} steps to matching final score; original save unchanged')
        if demo["id"]==2:
            page.screenshot(path=evidence / "win.png", full_page=True)
    page.locator("#shift").select_option("0")
    wait_for_save(page)
    reset(page)
    while page.locator("#wait").is_enabled():
        click_action(page, "wait")
    assert "未达标" in page.locator("#result").inner_text()
    assert "0 / 4" in page.locator("#result").inner_text()
    page.locator("#undo").click()
    wait_for_save(page)
    assert page.locator("#wait").is_enabled()
    logs.append("first shift all waits lost 0/4; undo reopened last turn")
    reset(page)
    play(page,["wait","wait","heat:220","wait","load:2","wait"])
    assert page.locator("#time").inner_text()=="06:30"
    paused=page.locator(".ticket .paused")
    assert "停烤 · 余 1 轮" in paused.inner_text() and "恢复 190–210°" in paused.inner_text()
    assert paused.evaluate("el => [getComputedStyle(el).color,getComputedStyle(el).backgroundColor]")==["rgb(107, 47, 31)","rgb(244, 220, 203)"]
    click_action(page,"wait")
    assert page.locator("#time").inner_text()=="06:35" and "停烤" in paused.inner_text()
    page.screenshot(path=evidence / "paused.png")
    click_action(page,"heat:200")
    click_action(page,"wait")
    assert "06:40 等待一轮 → 06:45 乡村麦包出炉交付" in page.locator("#log").inner_text()
    logs.append("220°C at 06:30 and 06:35 displayed stalled wheat loaf, 1 turn, recovery 190–210°C; 06:40 wait -> 06:45 delivery; live badge colors checked")

    page.locator("#records").click()
    before=page.evaluate("localStorage.getItem('oven-tide.records.v1')")
    for data, msg in [("{","JSON 语法"), ('{"format":"oven-tide","version":9,"id":0,"actions":[]}',"版本"),('{"id":0,"actions":["load:9"]}',"第 1 轮"),("0"*16385,"16 KiB")]:
        page.locator("#importReplay").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":data.encode()})
        page.locator("#fileFeedback").filter(has_text=msg).wait_for()
        assert page.evaluate("localStorage.getItem('oven-tide.records.v1')")==before
    page.locator("#importReplay").set_input_files(root / "examples/morning.json")
    page.get_by_text("已打开 morning.json",exact=False).wait_for()
    page.locator("#nextStep").click()
    page.locator("#branch").click()
    page.get_by_role("button",name="返回回放",exact=True).click()
    assert page.evaluate("localStorage.getItem('oven-tide.records.v1')")==before
    page.locator("#branch").click()
    page.get_by_role("button",name="确认接班",exact=True).click()
    wait_for_save(page)
    page.reload()
    wait_for_save(page)
    assert page.locator("#time").inner_text()=="06:05"
    assert "盐卷" in page.locator("#racks").inner_text()
    assert json.loads(page.evaluate("localStorage.getItem('oven-tide.records.v1')"))["paths"][1:]==json.loads(before)["paths"][1:]
    logs.append("bad JSON, oversized, illegal action and unknown version rejected without overwrite; legacy recording loaded; cancel preserved save; confirmed branching restored turn 1 after reload and preserved other shifts")
    page.evaluate("localStorage.setItem('oven-tide.records.v1','{')")
    page.reload()
    wait_for_save(page)
    assert page.locator("#time").inner_text() == "06:05"
    assert page.evaluate("localStorage.getItem('oven-tide.records.v1')") == "{"
    damaged = configure(browser.new_context())
    damaged.evaluate("localStorage.setItem('oven-tide.records.v1','{')")
    damaged.reload()
    wait_for_save(damaged)
    assert damaged.locator("#time").inner_text() == "06:00" and damaged.locator("#saveNote").inner_text()
    assert damaged.evaluate("localStorage.getItem('oven-tide.records.v1')") == "{"
    logs.append("damaged legacy mirror left intact; transaction record restored; damaged original without a transaction record opened at 06:00 with a warning")
    mobile = browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    p = configure(mobile)
    for width in [320,390,768,1280]:
        p.set_viewport_size({"width":width,"height":844})
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    p.set_viewport_size({"width":390,"height":844})
    p.locator('[data-action="load:0"]').tap()
    wait_for_save(p)
    assert p.locator("#time").inner_text()=="06:05"
    p.screenshot(path=evidence / "mobile.png", full_page=True)
    p.set_viewport_size({"width":320,"height":700})
    p.locator("#records").tap()
    p.locator("#importReplay").set_input_files(root / "examples/morning.json")
    p.get_by_text("已打开 morning.json",exact=False).wait_for()
    p.locator("#nextStep").tap()
    assert p.locator("#position").inner_text()=="1 / 12 轮"
    assert p.locator("#archive").evaluate("el => el.scrollWidth<=el.clientWidth")
    logs.append("320px touch imported a local JSON and advanced replay without dialog overflow")
    assert not errors and not external, (errors,external)
    logs.append("390px touch loaded bread; no horizontal overflow at 320/390/768/1280; zero script errors and zero external requests")
    browser.close()
server.shutdown()
print("\n".join(logs))
