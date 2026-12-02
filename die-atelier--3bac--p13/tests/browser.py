"""Play the game via its public controls. Run from any directory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import argparse
import os
import tempfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--evidence", type=Path, help="Save desktop, mobile and refit PNGs.")
args = parser.parse_args()
if args.evidence:
    args.evidence.mkdir(exist_ok=True, parents=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def capture(page, name):
    if args.evidence:
        page.screenshot(path=args.evidence / (name + ".png"), full_page=True, animations="disabled", timeout=60000, scale="css")

def action(p, key):
    return p.locator(f'[data-action="{key}"]').first

def finish_order(page):
    for _ in range(9):
        if page.locator(".shop, .end").count():
            return
        if action(page, "roll").count():
            action(page, "roll").click()
        elif action(page, "give").count():
            action(page, "give").click()
        else:
            action(page, "melt").click()
    assert page.locator(".shop, .end").count()

with ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as profile:
        ctx = pw.chromium.launch_persistent_context(profile, executable_path=os.getenv("CHROMIUM_PATH") or None,
                    viewport={"width":1280,"height":860}, reduced_motion="reduce", args=["--no-sandbox","--disable-dev-shm-usage"])
        p=ctx.new_page()
        errors=[]
        p.on("pageerror", lambda err: errors.append(str(err)))
        url=f"http://127.0.0.1:{server.server_port}/"
        p.goto(url);p.wait_for_selector("#tray")
        assert p.get_by_role("button", name="Run ledger", exact=True).count()==1
        capture(p,"desktop")
        p.locator("#rules").click();assert p.get_by_text("Earn the guild charter").is_visible()
        p.keyboard.press("Escape")
        action(p,"roll").focus();p.keyboard.press("Enter")
        assert p.get_by_text("Choose a cast",exact=True).is_visible()
        before=p.locator("#board").inner_text()
        p.reload();assert p.locator("#board").inner_text()==before
        capture(p,"casting")
        finish_order(p);assert p.locator(".shop").is_visible()
        p.locator('[data-action="slot"][data-i="1"]').click()
        p.locator('[data-action="pick"][data-m="bb"]').click()
        assert p.locator(".manifest tbody tr").count()==4
        assert "86.0%" in p.locator(".manifest tbody tr").nth(0).inner_text()
        assert "38.1%" in p.locator(".manifest tbody tr").nth(1).inner_text()
        capture(p,"refit")
        p.locator('[data-action="pick"][data-m="p"]').click()
        action(p,"fit").click();assert "Prism" in p.locator(".rack-grid").inner_text()
        for _ in range(4):
            finish_order(p)
            if action(p,"hold").count():
                action(p,"hold").click()
        end=p.locator(".end").inner_text();assert "5 commissions" in end
        p.locator("#log").click();p.locator("summary").click()
        document=p.locator("#file").input_value()
        p.locator("#file").fill('{"broken":');action(p,"import").click()
        assert "valid JSON" in p.locator("#dialog-error").inner_text()
        p.locator("#file").fill(document);action(p,"import").click()
        assert p.locator(".end").inner_text()==end
        action(p,"review").click(); assert "Replay 0" in p.locator("#replay-bar").inner_text()
        steps=0
        while action(p,"next").is_enabled():
            action(p,"next").click();steps+=1
        assert p.locator(".end").inner_text()==end
        action(p,"exit").click()
        assert p.locator(".end").inner_text()==end
        assert not errors,errors
        ctx.close()
        restored=pw.chromium.launch_persistent_context(profile, executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox","--disable-dev-shm-usage"])
        restored.new_page().goto(url)
        assert restored.pages[-1].locator(".end").inner_text()==end
        restored.close()
        print("Desktop seed GILD-24: first cast by keyboard, reload mid-pair, refit F2 to prism, all five commissions, JSON error and restore, full step replay:",steps,"decisions.")
        print("Closing and reopening the persistent Chromium profile preserved the ending.")
        print(end.replace("\n"," | "))
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox","--disable-dev-shm-usage"])
    ctx=browser.new_context(viewport={"width":375,"height":812},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    mobile=ctx.new_page();mobile.goto(url);action(mobile,"roll").tap()
    assert mobile.locator("body").evaluate("(e)=>document.documentElement.scrollWidth<=innerWidth")
    assert action(mobile,"give").bounding_box()["y"]<780
    capture(mobile,"mobile");action(mobile,"give").tap();finish_order(mobile)
    assert mobile.locator(".shop").is_visible()
    action(mobile,"hold").tap();mobile.reload();assert "02 / 05" in mobile.locator(".order").inner_text()
    mobile.locator("#log").tap();mobile.locator("#seed").fill("TOUCH-02");action(mobile,"seeded").tap()
    assert mobile.locator("#seed-label").inner_text()=="TOUCH-02"
    print("375×812 touchscreen: cast, allocate, close order, keep die, reload, start a different seed. No horizontal overflow.")
    browser.close();server.shutdown()
