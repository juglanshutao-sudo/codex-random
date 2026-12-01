import tempfile
"""Offline UI checks. Run from anywhere with Python Playwright and Chromium."""
import argparse
import os
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PARSER = argparse.ArgumentParser()
PARSER.add_argument("--version", default="v3")
args = PARSER.parse_args()
version = args.version
output = Path(tempfile.mkdtemp(prefix="lantern-check-"))
print("Run artifacts:", output)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
def only_local(route):
    if route.request.url.startswith(url): route.continue_()
    else: route.abort()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--disable-dev-shm-usage","--no-sandbox"])
    desktop = browser.new_context(viewport={"width":1280,"height":850}, reduced_motion="reduce")
    desktop.route("**/*",only_local)
    page=desktop.new_page()
    errors=[]; page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url); page.locator("#hint").wait_for()
    page.screenshot(path=output/(version+"-desktop.png"))
    key="lantern-press.play.v1"
    def state(): return page.evaluate("(k)=>JSON.parse(localStorage.getItem(k))",key)
    def cell(i): return page.locator(".cell").nth(i)
    assert [b for b in state()["records"][0]["board"] if b>=0]==[2,2]
    cell(0).click(); assert cell(0).get_attribute("data-v")=="1"
    page.locator("#hint").click()
    assert "排法" in page.locator("#message").inner_text()
    page.locator("#undo").click(); assert cell(0).get_attribute("data-v")=="-1"
    cell(0).focus();page.keyboard.press("ArrowRight");page.keyboard.press("1");page.keyboard.press("Space")
    assert cell(1).get_attribute("data-v")=="1"
    page.reload();assert cell(1).get_attribute("data-v")=="1"
    page.keyboard.press("Control+z"); assert cell(1).get_attribute("data-v")=="-1"
    cell(0).click(button="right"); assert cell(0).get_attribute("data-v")=="0"
    page.locator("#undo").click()
    start=cell(10).bounding_box();end=cell(14).bounding_box(); page.locator('[data-tool="2"]').click()
    page.mouse.move(start["x"]+start["width"]/2,start["y"]+start["height"]/2);page.mouse.down()
    page.mouse.move(end["x"]+end["width"]/2,end["y"]+end["height"]/2,steps=8);page.mouse.up()
    assert state()["records"][0]["board"][10:15]==[2]*5
    page.locator("#undo").click(); assert state()["records"][0]["board"][10:15]==[-1,-1,2,-1,-1]
    page.locator("#help").click();assert page.locator("dialog").is_visible();page.keyboard.press("Escape")
    page.locator("#album").click();assert page.locator("[data-go]:disabled").count()==3;page.locator("#close").click()
    page.locator("#hint").click(); assert "种可行排法" in page.locator("#message").inner_text()
    if version=="v3":
        page.locator("#inspect").click()
        assert "全体共识" in page.locator("dialog").inner_text()
        assert len(page.locator(".proof-row.common .strip i").all())==5
        page.locator("#proof-select").select_option("4")
        assert page.locator(".proof-samples .proof-row").count()==5
        page.screenshot(path=output/(version+"-proof.png"))
        page.locator("#close").click()
        page.locator(".clues.col").first.click()
        assert page.locator("#proof-select").input_value()=="5"
        page.locator("#close").click()
    page.locator('[data-action="apply"]').click()
    for i in range(4):
        art=page.evaluate("(i)=>LanternBook[i].rows.join('')",i)
        if i==3 and version=="v3":
            page.locator("#inspect").click()
            page.locator("#proof-select").select_option("4")
            assert page.locator('[data-action="next-proof"]').is_enabled()
            rows=page.locator(".proof-samples").inner_text()
            page.locator('[data-action="next-proof"]').click()
            assert page.locator(".proof-samples").inner_text()!=rows
            page.locator("#close").click()
            page.set_viewport_size({"width":320,"height":700})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert cell(63).bounding_box()["width"]>=26
            page.screenshot(path=output/(version+"-narrow.png"))
            page.set_viewport_size({"width":1280,"height":850})
        for ink in [1,2]:
            page.locator('[data-tool="'+str(ink)+'"]').click()
            for j,ch in enumerate(art):
                if ch==str(ink) and cell(j).get_attribute("data-v")!=ch: cell(j).click()
        assert page.locator("dialog").is_visible() and state()["records"][i]["collected"]
        if i==1: page.screenshot(path=output/(version+"-reward.png"))
        if i<3: page.locator('dialog .primary').click()
    assert "四灯齐明" in page.locator("dialog").inner_text()
    page.screenshot(path=output/(version+"-ending.png"))
    page.locator('dialog .primary').click(); assert "4 / 4" in page.locator("dialog").inner_text()
    if version=="v3":
        assert page.locator(".album-preview .mini").count()==4
        page.screenshot(path=output/(version+"-collection.png"))
    page.locator('[data-go="0"]').click();page.locator('[data-action="replay"]').click();page.locator('[data-action="reset"]').click()
    assert state()["records"][0]["board"].count(-1)==23 and sum(x["collected"] for x in state()["records"])==4
    page.reload();assert state()["active"]==0 and cell(1).get_attribute("data-v")=="-1"
    if version=="v3":
        page.locator("#album").click()
        page.locator('[data-go="0"]').click()
        assert page.locator(".folio-page .mini").is_visible()
        page.locator('[data-action="resume"]').click()
        assert not page.locator("dialog").is_visible()
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    mobile.route("**/*",only_local)
    mob=mobile.new_page();mob.goto(url);mob.locator("#hint").wait_for()
    mob.screenshot(path=output/(version+"-mobile.png"))
    mob.locator('[data-tool="2"]').tap();mob.locator(".cell").nth(10).tap();assert mob.locator(".cell").nth(10).get_attribute("data-v")=="2"
    assert mob.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if version=="v3":
        restricted=browser.new_context()
        restricted.route("**/*",only_local)
        locked=restricted.new_page()
        locked.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('storage denied')}})")
        locked.goto(url); assert locked.locator("#save-state").inner_text()=="本次暂存"
        locked.locator(".cell").first.click()
        assert locked.locator(".cell").first.get_attribute("data-v")=="1"
        restricted.close()
        page.evaluate("(k)=>localStorage.setItem(k,'broken JSON')",key)
        page.reload()
        assert state()["records"][0]["board"].count(-1)==23
        print("PASS evidence inspector (all-row selector, column click, 2 candidate pages, current versus consensus), 8×8 at width 320 with cells ≥26px, collection thumbnails, resumed replay, corrupt/denied storage recovery.")
    assert not errors,errors
    print("PASS offline Chromium desktop 1280x850, mobile 390x844, real pointer stroke and grouped undo, keyboard, touch, right-click, hint and apply, reload with undo, stage locks, 4 solved stages, 4/4 ending and replay after reload.")
    browser.close()
server.shutdown()
