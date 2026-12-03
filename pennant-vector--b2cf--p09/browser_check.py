"""Recreate UI evidence using only the playable page and ordinary input."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True, type=Path)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:" + str(server.server_port) + "/"
log = {}
digits = {(x,y):str(5+x-3*y) for y in range(-1,2) for x in range(-1,2)}
def choose(page,a):
    page.get_by_role("button",name=f"加速度 {a[0]},{a[1]}",exact=True).click()
    page.locator("#drive").click()
def snap(page,name):
    page.screenshot(path=args.out/(name+".png"),animations="disabled")
def race(page,course):
    actions=json.loads((root/"demo"/(course+".json")).read_text())["actions"]
    for a in actions:
        choose(page,a)
    assert "完赛" in page.locator("#condition").inner_text()
    return actions
try:
    with sync_playwright() as pw, TemporaryDirectory() as temp:
        chrome=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        desktop=chrome.new_context(viewport={"width":1360,"height":900},accept_downloads=True)
        page=desktop.new_page()
        errs=[]
        page.on("pageerror",lambda e:errs.append(str(e)))
        page.goto(url)
        page.locator("#guide").click()
        assert page.locator("#rules").is_visible()
        page.keyboard.press("Escape")
        page.get_by_role("button",name="加速度 1,-1",exact=True).click()
        page.keyboard.press("Enter")
        assert page.locator("#clock").inner_text()=="01"
        page.reload()
        assert page.locator("#clock").inner_text()=="01"
        snap(page,"desktop")
        page.locator("#restart").click()
        race(page,"larch")
        assert page.locator("#pb").inner_text()=="06"
        with page.expect_download() as event:
            page.locator("#export").click()
        archive=Path(temp)/"run.json"
        event.value.save_as(archive)
        assert json.loads(archive.read_text())["actions"]==json.loads((root/"demo/larch.json").read_text())["actions"]
        page.locator("#drive").click()
        path=json.loads((root/"demo/split.json").read_text())["actions"]
        for a in path[:3]:choose(page,a)
        assert "Y" in page.locator("#lock").inner_text()
        assert page.get_by_role("button",name="加速度 -1,1",exact=True).is_disabled()
        snap(page,"flags")
        for a in path[3:]:choose(page,a)
        page.locator("#drive").click()
        race(page,"hook")
        snap(page,"finish")
        page.locator("#watch").click()
        for _ in range(5):page.locator("#drive").click()
        assert page.locator("#clock").inner_text()=="05"
        snap(page,"replay")
        page.locator("#restart").click()
        assert page.locator("#clock").inner_text()=="04"
        page.locator("#watch").click()
        assert "3 / 3" in page.locator("#saved").inner_text()
        page.locator("#file").set_input_files(archive)
        assert page.locator("h1").inner_text()=="落叶松谷"
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"pennant/1","course":"larch","actions":[[9,9]]}'})
        assert "读入失败" in page.locator("#message").inner_text()
        assert page.locator("#clock").inner_text()=="00"
        assert "退出外部回放" in page.locator("#watch").inner_text()
        page.locator("#watch").click()
        assert page.locator("#clock").inner_text()=="14"
        page.locator("#courses button").nth(0).click()
        page.locator("#restart").click()
        for _ in range(4):
            if "退赛" in page.locator("#condition").inner_text():break
            choose(page,[-1,0])
        assert "退赛" in page.locator("#condition").inner_text()
        snap(page,"crash")
        log["desktop"]=["1360x900","keyboard submit", "reload restored", "all 3 gold", "Y lock applied", "download/import round trip", "malformed input preserves race", "crash", "replay forward/back"]
        mobile=chrome.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        p=mobile.new_page();p.on("pageerror",lambda e:errs.append(str(e)));p.goto(url)
        p.locator("#courses button").nth(2).tap()
        p.locator("#hint").tap()
        assert "最短余程" in p.locator("#message").inner_text()
        a=p.get_by_role("button",name="加速度 1,-1",exact=True);a.tap()
        p.locator("#drive").tap()
        assert p.locator("#clock").inner_text()=="01"
        p.reload()
        assert p.locator("#clock").inner_text()=="01"
        assert p.evaluate("document.documentElement.scrollWidth===innerWidth")
        saved_before=p.evaluate("localStorage.getItem('pennant-rally/1')")
        p.locator("#file").set_input_files(root/"demo/larch.json")
        assert p.evaluate("localStorage.getItem('pennant-rally/1')")==saved_before
        assert "0 / 3" in p.locator("#saved").inner_text()
        p.locator("#watch").click()
        assert p.locator("#clock").inner_text()=="01"
        p.locator("#file").set_input_files(root/"demo/hook.json")
        p.once("dialog",lambda d:d.dismiss())
        p.locator("#restore").click()
        assert p.evaluate("localStorage.getItem('pennant-rally/1')")==saved_before
        p.once("dialog",lambda d:d.accept())
        p.locator("#restore").click()
        assert p.locator("#clock").inner_text()=="14" and "0 / 3" in p.locator("#saved").inner_text()
        p.locator("#restart").click()
        log_actions=json.loads((root/"demo/hook.json").read_text())["actions"]
        for a in log_actions[:5]: choose(p,a)
        p.get_by_role("button",name="加速度 -1,0",exact=True).click()
        p.locator("#compare").click()
        assert "最快 9 拍" in p.locator("#message").inner_text() and "最快 10 拍" in p.locator("#message").inner_text()
        snap(p,"brake")
        snap(p,"mobile")
        log["mobile"]=["390x844","touch steering and submit","current-state navigator", "reload restored", "no horizontal overflow"]
        log["browser"]=chrome.version
        log["consoleErrors"]=errs
        assert not errs
        chrome.close()
finally:
    server.shutdown()
(args.out/"browser.json").write_text(json.dumps(log,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(log,ensure_ascii=False))
