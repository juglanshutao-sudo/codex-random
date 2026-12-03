"""Run from any directory. Chromium and Python Playwright are test-only dependencies."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import json
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get("BEDDING_EVIDENCE", ROOT/"evidence"))
OUT.mkdir(exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
URL=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),
                         args=["--no-sandbox","--disable-dev-shm-usage"])
    print("Chromium", b.version)
    ctx=b.new_context(viewport={"width":1360,"height":900},reduced_motion="reduce")
    p=ctx.new_page()
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(URL)
    p.screenshot(path=OUT/"v1-desktop.png")
    p.get_by_role('button',name="Field guide").click()
    assert p.locator('#guide').is_visible()
    p.keyboard.press('Escape')
    p.locator('#cells button').nth(15).focus()
    p.keyboard.press('ArrowLeft'); p.keyboard.press('ArrowRight'); p.keyboard.press('Enter')
    assert p.locator('#budget').inner_text()=='6'
    assert '5 fossil traces' in p.locator('#last').inner_text()
    p.reload()
    assert p.locator('#budget').inner_text()=='6'
    assert p.locator('#cells button').nth(14).get_attribute('aria-label')=='C3, Trilobite'
    p.locator('#cells button').nth(15).focus();p.keyboard.press('3');p.keyboard.press('ArrowUp')
    assert 'Trilobite + Ammonite' in p.locator('#forecast').inner_text()
    p.screenshot(path=OUT/"v1-risk.png")
    p.keyboard.press('ArrowDown');p.keyboard.press('Enter')
    assert 'lifted Fern frond' in p.locator('#last').inner_text()
    p.locator('#cells button').nth(8).click();p.keyboard.press('2');p.keyboard.press('Enter')
    assert p.locator('#end-title').inner_text()=='Collection complete.'
    assert '3 intact, 0 fractured' in p.locator('#summary').inner_text()
    p.reload();assert p.locator('#end-title').inner_text()=='Collection complete.'
    p.screenshot(path=OUT/"v1-complete.png")
    print("desktop: keyboard aim/probe/cut, two-fossil risk preview, 3/3 after two cuts, reload midgame and after victory")
    p.locator('#retry').click();p.locator('#change').click();p.locator('#shuffle').click()
    assert p.locator('#seed-input').input_value().startswith('BED-')
    p.locator('#seed-input').fill('NEW-PLATE');p.locator('#seed-form .commit').click()
    assert p.locator('#seed-tag').inner_text()=='NEW-PLATE'
    p.evaluate("localStorage.setItem('fieldwork.bedding-plane.v1','garbage')")
    p.reload(); assert 'unreadable' in p.locator('#saved').inner_text()
    assert p.locator('#budget').inner_text()=='7'
    print("archive: code entry, random code, and corrupted journal fallback confirmed")
    p.locator('#change').click()
    p.locator('#seed-input').fill('CORE-24')
    p.locator('#seed-form .commit').click()
    p.locator('#cells button').nth(14).click()
    p.locator('#act').click()
    p.locator('[data-tool=vertical]').click()
    p.locator('#act').click()
    assert p.locator('#budget').inner_text()=='4'
    p.reload()
    assert p.locator('#budget').inner_text()=='4' and p.locator('#act').is_enabled()
    assert 'lifted' not in p.locator('#forecast').inner_text().lower()
    p.locator('#act').click()
    assert int(p.locator('#budget').inner_text()) < 4
    print('CORE-24: C3 probe and C/D cut replayed; remaining four shifts reopen with a legal action')
    touch=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    m=touch.new_page();m.on("pageerror",lambda e:errors.append(str(e)));m.goto(URL)
    assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
    m.screenshot(path=OUT/"v1-mobile.png")
    m.locator('[data-tool=horizontal]').tap();m.locator('#cells button').nth(8).tap()
    m.locator('#act').tap()
    assert '1 intact, 2 fractured' in m.locator('#summary').inner_text()
    m.screenshot(path=OUT/"v1-fracture-mobile.png",full_page=True)
    m.reload();assert m.locator('#end-title').inner_text()=='Survey closed.'
    m.locator('#retry').tap()
    for i in range(36):
        if m.locator('#end').is_visible():break
        m.locator('#cells button').nth(i).tap()
        if m.locator('#act').is_enabled():m.locator('#act').tap()
    assert '3 left in rock' in m.locator('#summary').inner_text()
    assert m.locator('#budget').inner_text()=='1'
    print("390×844 touch: chose direction, aimed and cut; 1 lifted/2 fractured; reload, retry and exhaustion at 1 shift")
    print("JavaScript errors",json.dumps(errors));assert not errors
    b.close()

server.shutdown()
