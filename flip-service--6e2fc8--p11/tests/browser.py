"""Drive actual Chromium on the static app; save screenshots and a real exported ticket."""
from pathlib import Path
import json, os
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import expect, sync_playwright
ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args): pass

@contextmanager
def serve():
    with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT)) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try: yield f"http://127.0.0.1:{server.server_port}/"
        finally: server.shutdown()
def run():
    with serve() as url, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),
            args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1220,"height":830},device_scale_factor=1)
        errors=[]
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(url)
        page.locator(".dish-row").first.wait_for()
        page.screenshot(path=ROOT/"evidence/desktop.png", full_page=True)
        page.locator("#rules").click()
        assert page.locator("dialog").is_visible()
        page.keyboard.press("Escape")
        for _ in range(5): page.keyboard.press("1")
        expect(page.locator("#state-title")).to_have_text("超出翻盘限额")
        page.locator("#retry").click()
        page.locator("#hint").click()
        assert "顶部 1 层" in page.locator("#tip").inner_text()
        page.keyboard.press("1")
        expect(page.locator("#history")).to_have_text("1")
        page.reload()
        expect(page.locator("#history")).to_have_text("1")
        page.keyboard.press("u")
        page.locator("#replay").click()
        for _ in range(3): page.locator("#next").click()
        assert [b.inner_text() for b in page.locator(".diagram b").all()]==["1↑","2↑","3↑","4↑"]
        page.locator("#leave").click()
        expect(page.locator("#history")).to_have_text("等待第一翻")
        for k in (1,2,3):page.locator(".dish-row").nth(k-1).click()
        expect(page.locator("#state-title")).to_have_text("本单已出餐")
        with page.expect_download() as download:page.locator("#export").click()
        path=ROOT/"evidence/served-ticket.json"
        download.value.save_as(path)
        proof=json.loads(path.read_text())
        assert proof["final"]==[1,2,3,4] and proof["result"]=="served"
        for n in range(2,9):
            page.locator("#advance").click()
            expect(page.locator("#number")).to_have_text(f"N° {n:03}")
            while not page.locator("#advance").is_visible():
                page.locator("#hint").click()
                depth=int(page.locator("#tip").inner_text().split("顶部 ")[1].split(" 层")[0])
                history = page.locator("#history")
                before = history.inner_text()
                page.keyboard.press(str(depth))
                expect(history).not_to_have_text(before)
        # A returning V3 player has a legacy save and no V4 checkpoint yet.
        page.close()
        page=browser.new_page(viewport={"width":1220,"height":830},device_scale_factor=1)
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("localStorage.setItem('flip-service.diner.v1',JSON.stringify({number:4,moves:[5,5]}))")
        page.reload()
        page.locator("#review").click()
        assert "原样翻回" in page.locator("#diagnosis").inner_text()
        assert "多花了 2 翻" in page.locator("#diagnosis").inner_text()
        page.locator("#back-step").click()
        assert [b.get_attribute("data-depth") for b in page.locator(".alt").all()]==["4","5"]
        page.locator('.alt[data-depth="5"]').click()
        assert page.locator('.alt[data-depth="5"]').get_attribute("aria-pressed")=="true"
        assert "这一步在一条最短路上" in page.locator("#diagnosis").inner_text()
        page.screenshot(path=ROOT/"evidence/strategy-review.png",full_page=True)
        page.locator("#end-review").click()
        expect(page.locator("#history")).to_have_text("5 → 5")
        with page.expect_download() as download:page.locator("#export").click()
        download.value.save_as(ROOT/"evidence/detour-ticket.json")
        phone=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion="reduce")
        phone.goto(url)
        phone.locator(".dish-row").first.wait_for()
        phone.screenshot(path=ROOT/"evidence/mobile.png",full_page=True)
        phone.locator(".dish-row").nth(1).tap()
        expect(phone.locator("#history")).to_have_text("2")
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for width in (320,390):
            small=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,reduced_motion="reduce")
            small.goto(url)
            small.evaluate("localStorage.setItem('flip-service.diner.v1',JSON.stringify({number:7,moves:[]}))")
            small.reload()
            assert small.locator(".dish-row").count()==6
            small.locator(".dish-row").nth(5).tap()
            small.locator("#undo").tap()
            small.locator(".dish-row").nth(2).tap()
            expect(small.locator("#history")).to_have_text("3")
            assert all(r["height"]>=44 and r["width"]>=44 for r in small.locator(".depth").evaluate_all(
                "els=>els.map(e=>({height:e.offsetHeight,width:e.offsetWidth}))"))
            assert small.locator(".hero-side strong").evaluate("e=>e.scrollHeight < 30")
            assert small.evaluate("document.documentElement.scrollWidth <= innerWidth")
            small.screenshot(path=ROOT/f"evidence/mobile-{width}-rush.png",full_page=True)
            small.close()
        assert not errors,errors
        print("Chromium",browser.version,"desktop 1220×830 / touch 390×844")
        print("Passed: rules, exhaustion, retry, hint, save+reload, undo, optimal replay isolation, pointer/keyboard solve, JSON download, seven-ticket shift and overtime, touch and horizontal overflow. Six-plate 320/390 CSS-pixel touch targets ≥44×44 and one-line Chinese title. Tied optimal moves, inverse detour diagnosis, branch preview isolation and strategy export.")
        browser.close()
if __name__=="__main__":run()
