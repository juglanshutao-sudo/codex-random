"""Launch static game on ephemeral loopback, play three campaigns and verify reload/replay."""
import argparse
import contextlib
import functools
import http.server
import pathlib
import shutil
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--shots", type=pathlib.Path)
args = parser.parse_args()
if args.shots:
    args.shots.mkdir(parents=True, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

solutions = [
    [(0,2),(3,3),(2,3),(1,3),(0,2),(-1,0),(-1,0)],
    [(3,3),(1,2),(2,3),(3,2),(0,3),(1,3),(2,1),(0,1),(-1,0)],
    [(3,3),(0,2),(1,3),(2,2),(3,3),(0,1),(1,2),(2,1),(0,1),(-1,0)],
]
with contextlib.ExitStack() as stack:
    server = stack.enter_context(http.server.ThreadingHTTPServer(("127.0.0.1",0), functools.partial(Quiet, directory=ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    stack.callback(server.shutdown)
    pw = stack.enter_context(sync_playwright())
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    stack.callback(browser.close)
    url = f"http://127.0.0.1:{server.server_port}/"
    page = browser.new_page(viewport={"width":1360,"height":920})
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    def shot(name):
        if args.shots: page.screenshot(path=args.shots/(name+".png"),full_page=True)
    page.goto(url)
    page.locator("#release").wait_for()
    assert "则缺 2 格" in page.locator("#trial").inner_text()
    page.locator("#size").select_option("1")
    assert "仍缺 1 格" in page.locator("#trial").inner_text()
    page.locator("#size").select_option("2")
    shot("desktop")
    page.locator("#rules").click()
    assert page.locator("#manual").is_visible()
    page.keyboard.press("Escape")
    for i,path in enumerate(solutions):
        for day,(g,n) in enumerate(path):
            if g==-1:
                page.locator("#hold").click()
            else:
                page.locator(f'.pin[data-g="{g}"]').click()
                page.locator("#size").select_option(str(n))
                page.locator("#release").click()
            if i==0 and day==1:
                before=page.locator("#day").inner_text()
                page.reload()
                assert page.locator("#day").inner_text()==before
                assert page.locator(".packet").count()==1
                assert "望坪 3 格 · 第 5 日到" in page.locator("#inflight").inner_text()
                shot("transit")
                page.locator("#restart").click()
                page.locator("#cancel").click()
                assert page.locator("#day").inner_text()==before
        assert '四村安度旱季' in page.locator("#play").inner_text()
        page.locator("#endReplay").click()
        assert "0 /" in page.locator("#play").inner_text()
        page.locator("#next").click()
        assert page.locator(".pin.sel").get_attribute("data-g")==str(path[0][0])
        assert "1 /" in page.locator("#play").inner_text()
        page.locator("#live").click()
        if i<2: page.locator("#continue").click()
    shot("win")
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page=mobile.new_page()
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator('.pin[data-g="3"]').tap()
    assert page.locator("#release").inner_text()=="开丁闸放水"
    badge=page.locator('.pin[data-g="1"]')
    assert badge.locator("strong").evaluate("(e)=>e.clientHeight<=20")
    assert badge.bounding_box()["x"]+badge.bounding_box()["width"]<390
    assert "第 5 日需 3 格" in page.locator("#trial").inner_text()
    shot("mobile")
    page.locator("#hold").tap()
    page.locator("#hold").tap()
    assert "柳埠缺 2 格" in page.locator("#play").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    shot("loss")
    page.locator("#endReplay").tap()
    for _ in range(2): page.locator("#next").tap()
    assert page.locator(".pin.sel").count()==0
    page.locator("#live").tap()
    assert page.locator(".pin.sel").get_attribute("data-g")=="0"
    page.locator("#retryOrder").tap()
    assert page.locator("#day").inner_text()=="第 01 日"
    page.locator("#release").tap()
    assert page.locator("#day").inner_text()=="第 02 日"
    page.locator("#journal").locator("summary").tap()
    assert "日末库余 3" in page.locator("#entries").inner_text()
    page.evaluate("localStorage.setItem('sluice-season.1', JSON.stringify({season:0,orders:[[9,2]]}))")
    page.reload()
    assert "无法读取" in page.locator("#last").inner_text()
    assert not errors, errors
    print("Chromium: 3 seasons won, persistent reload, replay, canceled restart, mobile tap, loss and corrupt save recovered.")
