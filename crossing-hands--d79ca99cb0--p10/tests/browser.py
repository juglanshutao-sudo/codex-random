"""Run with Python Playwright + Chromium. Pass an evidence directory for screenshots."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def shot(page, name):
    if OUT:
        OUT.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=OUT/(name+'.png'), full_page=True)

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
        desktop=browser.new_context(viewport={"width":1366,"height":900},reduced_motion="reduce")
        page=desktop.new_page()
        errors=[]
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.goto(url)
        assert page.locator("#run").is_disabled()
        shot(page,"v1-desktop")
        def queue(ch):
            page.get_by_role("button",name="Queue card "+ch+",").click()
        def run_to(status):
            page.locator("#run").click()
            page.wait_for_function("(s)=>document.querySelector('#status').textContent===s",arg=status)
        def enter(selector):
            page.locator(selector).focus()
            page.keyboard.press("Enter")
        enter("#rules")
        assert page.locator("dialog").is_visible()
        page.keyboard.press("Escape")
        assert not page.locator("dialog").is_visible()
        queue("A")
        assert page.get_by_role("button",name="Queue card A,").is_disabled()
        page.reload()
        assert page.locator("#queue").inner_text()=="A"
        run_to("Route unfinished")
        assert page.locator("#log li").count()==1
        page.locator("#run").click()
        enter("#undo")
        enter("#deck button:nth-child(2)")
        enter("#deck button:nth-child(1)")
        page.locator("#run").click()
        page.locator("#run").click()
        assert "Paused" in page.locator("#status").inner_text()
        page.locator("#action2").click()
        assert page.locator("#status").inner_text()=="At the depot"
        run_to("Both items delivered")
        assert "1 exchange" in page.locator("#log li").first.inner_text()
        assert page.locator("#slips .done").count()==2
        shot(page,"v1-delivered")
        page.locator("#action2").click()
        page.wait_for_function("document.querySelector('#status').textContent==='Both items delivered'")
        page.locator("#undo").click()
        page.locator("#undo").click()
        page.reload()
        assert page.locator("#queue").inner_text()=="B"
        page.locator("#choose").click()
        page.locator("#best").click()
        page.wait_for_function("document.querySelector('#status').textContent==='Both items delivered'")
        page.reload()
        assert page.locator("#queue").inner_text()=="B"
        print("desktop: real keyboard, instructions, failed dispatch, undo, restored draft, stop/edit, delivery, deterministic replay, independently saved best: PASS")
        for level_id,plan in enumerate(["BA","ACB","CEFB","BEFCA","BGCEDA"]):
            page.locator("#choose").click()
            page.locator(f'[data-route="{level_id}"]').click()
            while page.locator("#undo").is_enabled():
                page.locator("#undo").click()
            for ch in plan:queue(ch)
            run_to("Both items delivered")
        assert "5 / 5" in page.locator("#bestcount").inner_text()
        print("all five routes solved through the visible browser controls: PASS")
        page.evaluate("localStorage.setItem('circular-post/v1','{broken')")
        page.reload()
        assert "could not be read" in page.locator("#storemsg").inner_text()
        page.evaluate("localStorage.setItem('circular-post/v1',JSON.stringify({version:1,level:88,drafts:{0:[0,0]},best:{0:[0]}}))")
        page.reload()
        assert page.locator("#run").is_disabled() and "0 / 5" in page.locator("#bestcount").inner_text()
        denied=browser.new_page()
        denied.add_init_script("Storage.prototype.setItem=()=>{throw new Error('unavailable')}")
        denied.goto(url);denied.locator(".card").first.click()
        assert "unavailable" in denied.locator("#storemsg").inner_text()
        print("malformed JSON, invalid deck indexes, forged completion, denied storage: PASS")
        mobile=browser.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,device_scale_factor=1)
        m=mobile.new_page();m.goto(url);shot(m,"v1-mobile")
        m.locator(".card").nth(1).tap();m.locator(".card").nth(0).tap();m.locator("#run").tap()
        m.wait_for_timeout(600);m.locator("#run").tap()
        assert "Paused" in m.locator("#status").inner_text()
        shot(m,"v1-touch-pause")
        m.locator("#run").tap()
        m.wait_for_function("document.querySelector('#status').textContent==='Both items delivered'")
        assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert m.locator("#run").inner_text().startswith("Next route")
        m.locator("#run").tap()
        assert m.locator("#routename").inner_text()=="Overnight express"
        assert not errors,errors
        print("390×844 touch: queue, normal-motion pause/resume, complete delivery, advance, no horizontal overflow: PASS")
        browser.close()
    server.shutdown()

if __name__=="__main__":
    main()
