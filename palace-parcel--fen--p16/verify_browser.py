"""Optional end-to-end check: Python Playwright and system Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import shutil

root = Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium") or None)
    page = browser.new_page(viewport={"width":1280,"height":900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    def room(i):
        page.locator(f'[data-room="{i}"]').focus()
        page.keyboard.press("Enter")
    def survey(i):
        page.click(f'[data-q="{i}"]')
    def seed(name):
        page.click("#custom")
        page.fill("#seed",name)
        page.press("#seed","Enter")
    def deliver(title):
        page.click("#deliver")
        assert page.inner_text("#dialog-content h2")==title
    page.click("#help"); page.keyboard.press("Escape"); assert not page.locator("dialog").is_visible()
    page.click("#notebook")
    page.select_option("#trial","9")
    assert page.locator("#forecast p").count()==2
    for i in range(9):
        page.uncheck(f'[data-hyp="{i}"]')
    assert "至少勾选" in page.inner_text("#forecast")
    page.check('[data-hyp="5"]'); assert "琴室" in page.inner_text("#forecast")
    assert "双号" in page.inner_text("#forecast")
    page.click("#back-map"); page.reload();page.click("#notebook")
    assert page.locator("[data-hyp]:checked").count()==1
    assert page.locator("#trial").input_value()=="9"
    page.click("#back-map"); assert "3 / 3" in page.inner_text("#quota")
    print("Notebook forecasts by public parity, retains marks and costs no quota.")
    room(0); page.click("#deliver"); assert "3 个地址" in page.inner_text("#status")
    for idx,(qs,target) in enumerate([([8],5),([8,5],7),([6,5],1)]):
        for q in qs:
            if idx==1 and q==qs[0]:
                page.click("#notebook"); page.select_option("#trial",str(q));page.click("#execute")
            else:
                survey(q)
        page.reload()
        assert page.locator("#answers p").count()==len(qs)
        room(target);deliver("三案结卷" if idx==2 else "投递签收")
        page.click("summary"); assert page.locator(".certificate li").count()==9
        if idx<2: page.click("#next")
    print("All 3 deliveries, campaign ending, keyboard selection, reload, nine-room certificates.")
    page.click("#close"); seed("late1"); survey(8); survey(9)
    assert page.inner_text("#dialog-content h2")=="误了邮期"
    page.click("#another"); assert page.locator("#answers p").count()==0
    page.click("#custom");page.click("#campaign");survey(8);room(0);deliver("退件回执")
    page.reload();assert page.inner_text("#dialog-content h2")=="退件回执"
    print("Ambiguity guard, seeded replays, exhausted quota, wrong dispatch and persisted ending.")
    page.click("#another");page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.click('[data-room="5"]'); survey(8); deliver("投递签收")
    assert not errors, errors
    print("390px mobile selection→survey→delivery, no horizontal overflow or page errors.")
    browser.close()
server.shutdown()
