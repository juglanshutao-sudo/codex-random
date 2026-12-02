"""Play a seeded game; inspect modal, export, replay, and resume at three UI sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(Path.cwd()))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for width,height,seed in [(1280,810,556),(360,740,593),(390,844,223)]:
        phone=width<500
        page=browser.new_page(viewport={"width":width,"height":height},has_touch=phone,is_mobile=phone)
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        def push(selector):
            getattr(page.locator(selector),"tap" if phone else "click")()
        push("#newOpen")
        page.locator("#seed").fill(str(seed))
        page.locator("#opponent").select_option("bot")
        push("#setup button")
        push('[data-point="0"]')
        push("#recordOpen")
        page.wait_for_timeout(1200)
        assert page.locator("#history li").count()==1
        with page.expect_download() as out: push("#export")
        book=json.loads(Path(out.value.path()).read_text())
        assert len(book["actions"])==1 and book["seed"]==seed
        push("#watch")
        assert page.locator("#frame").inner_text()=="Step 0 / 1"
        push("#next")
        assert page.locator("#frame").inner_text()=="Step 1 / 1"
        page.wait_for_timeout(750)
        assert page.locator(".node.cinder").count()==0
        push("#exitReview")
        page.wait_for_function("document.querySelectorAll('.node.cinder').length===1")
        push("#recordOpen")
        assert page.locator("#history li").count()==2
        push('[aria-label="Close move record"]')
        page.reload()
        assert page.locator(".node.ivory").count()==page.locator(".node.cinder").count()==1
        assert not errors
        print(width,height,seed,"modal/export/replay length 1; bot resumed exactly once; reloaded 1+1 stones")
        page.close()
    browser.close()
    server.shutdown()
