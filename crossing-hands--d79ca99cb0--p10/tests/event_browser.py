"""Regression on the reviewer's BE and CE examples in both motion modes."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import os
import sys
import threading
from playwright.sync_api import sync_playwright
from browser import Handler, ROOT

def run(page,url,level,cards):
    page.goto(url)
    page.locator("#choose").click()
    page.locator(f'[data-route="{level}"]').click()
    for ch in cards:
        page.get_by_role("button",name=f"Queue card {ch},").click()
    page.locator("#run").click()
    page.wait_for_function("document.querySelector('#status').textContent==='Route unfinished'")
    return page.locator("#log details").last

def main():
    out=Path(sys.argv[1]) if len(sys.argv)>1 else None
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
        for reduced in (False,True):
            page=browser.new_page(viewport={"width":390 if reduced else 1280,"height":844},
                reduced_motion="reduce" if reduced else "no-preference",has_touch=reduced)
            url=f"http://127.0.0.1:{server.server_port}"
            details=run(page,url,3,"BE")
            assert details.locator(".time").all_text_contents()==["t = 3/16","t = 15/16","t = 1"]
            assert "05 → 06 (1/2 of the way)" in details.inner_text()
            assert "11 → 00 (1/2 of the way)" in details.inner_text()
            assert "Blue · parcel / Red · letter" in details.inner_text()
            assert "Blue · letter / Red · parcel" in details.inner_text()
            assert details.locator("summary").is_visible()
            details.locator("summary").click()
            assert not details.locator(".eventlist").is_visible()
            details.locator("summary").focus()
            page.keyboard.press("Enter")
            assert details.locator(".eventlist").is_visible()
            if out:
                page.locator("#logwrap").screenshot(path=out/("v2-mobile-record.png" if reduced else "v2-desktop-record.png"))
            details=run(page,url,2,"CE")
            assert details.locator(".time").all_text_contents()==["t = 1","t = 1"]
            assert "Exchange at stop 00" in details.locator(".entry").nth(0).inner_text()
            assert "Letter stamped at 00 by blue" in details.locator(".entry").nth(1).inner_text()
            print(("reduced motion 390px" if reduced else "normal motion 1280px")+": BE 3/16 & 15/16 owners + seam, CE t=1 exchange then stamp, keyboard disclosure: PASS")
            page.close()
        browser.close()
    server.shutdown()
if __name__=="__main__":
    main()
