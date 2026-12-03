"""Exercise the workbench through real controls; optional output directory for screenshots."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import os
import sys
import threading
from playwright.sync_api import sync_playwright
from browser import Handler,ROOT

def check(w,url,out,mobile):
    browser=w.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390 if mobile else 1280,"height":844},
        has_touch=mobile,is_mobile=mobile,reduced_motion="reduce" if mobile else "no-preference")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    def button(loc):
        node=page.locator(loc)
        if mobile:node.tap()
        else:
            node.focus()
            page.keyboard.press("Enter")
    def key(k):
        if mobile:button("#nextbeat" if k=="ArrowRight" else "#prevbeat")
        else:page.keyboard.press(k)
    def add(ch):
        button(f'button[aria-label^="Queue card {ch},"]')
    def choose(ch):
        button(f'button[aria-label^="Try card {ch},"]')
    def stage(i, seq):
        button("#choose");button(f'[data-route="{i}"]')
        for ch in seq:add(ch)
    def image(name):
        if out:page.screenshot(path=out/name)
    button("#inspect")
    assert page.locator("#nextbeat").is_disabled() and page.locator("#trial").inner_text()=="Empty"
    choose("A");button("#restore")
    assert page.locator("#trial").inner_text()=="Empty"
    assert page.evaluate("document.activeElement.getAttribute('aria-label')").startswith("Try card A,")
    button("#close")
    stage(3,"BE");button("#inspect");assert page.locator("#prevbeat").is_disabled()
    key("ArrowRight");assert page.locator("#branch-title").inner_text()=="Branch after B"
    key("ArrowRight");assert "3/16" in page.locator("#beat-index").inner_text()
    assert page.locator("#blue-load").inner_text().endswith("Parcel")
    picture=page.locator("#bench-hands").inner_html()
    assert page.locator("#options button").count()==0
    key("ArrowRight");assert "15/16" in page.locator("#beat-index").inner_text()
    assert "11 → 00" in page.locator("#beat-title").inner_text()
    assert page.locator("#red-load").inner_text().endswith("Parcel")
    image("v3-mobile-exchange.png" if mobile else "v3-desktop-exchange.png")
    key("ArrowLeft");assert page.locator("#bench-hands").inner_html()==picture
    assert page.locator("#blue-load").inner_text().endswith("Parcel")
    key("ArrowLeft");choose("A")
    assert page.locator("#trial").inner_text()=="B › A"
    button("#restore")
    assert page.locator("#trial").inner_text()=="B › E"
    assert page.locator("#adopt").is_disabled()
    choose("A");page.keyboard.press("Escape")
    assert page.locator("#queue").inner_text().split()==["B","›","E"]
    stage(2,"CE");button("#inspect")
    while "CARD E" not in page.locator("#beat-index").inner_text():key("ArrowRight")
    assert page.locator("#beat-title").inner_text()=="Exchange at stop 00"
    assert "Letter → 00" in page.locator("#next-stops").inner_text()
    key("ArrowRight");assert "Letter stamped at 00" in page.locator("#beat-detail").inner_text()
    assert "Letter → 05" in page.locator("#next-stops").inner_text()
    key("ArrowLeft");assert "Letter → 00" in page.locator("#next-stops").inner_text()
    button("#close")
    stage(0,"AB");button("#inspect")
    choose("B");assert page.locator("#options button").count()==0
    key("ArrowRight")
    assert page.locator("#branch-title").inner_text()=="Branch after B"
    assert page.locator('button[aria-label^="Try card B,"]').count()==0
    image("v3-mobile-branch.png" if mobile else "v3-desktop-branch.png")
    choose("A")
    assert page.locator("#branch-title").inner_text()=="Dispatch complete"
    assert page.locator("#nextbeat").is_disabled()
    assert page.locator("#bestcount").inner_text()=="0 / 5 ROUTES DELIVERED"
    button("#adopt");page.reload()
    assert page.locator("#queue").inner_text().split()==["B","›","A"]
    assert page.locator("#bestcount").inner_text()=="0 / 5 ROUTES DELIVERED"
    button("#run")
    page.wait_for_function("document.querySelector('#status').textContent==='Both items delivered'")
    assert "1 / 5" in page.locator("#bestcount").inner_text()
    assert not errors,errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print(("touch 390px / reduced" if mobile else "keyboard 1280px / normal")+": BE reversible dial + holders; CE coincident exchange/stamp; restore and discard; replace AB with BA; adopt, reload, run for credit: PASS")
    browser.close()

def main():
    out=Path(sys.argv[1]) if len(sys.argv)>1 else None
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as w:
        for mobile in (False,True):check(w,f"http://127.0.0.1:{server.server_port}",out,mobile)
    server.shutdown()

if __name__=="__main__":
    main()
