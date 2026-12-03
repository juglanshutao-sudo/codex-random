"""Capture the mobile discovery test on V1 (--before) or the revised UI."""
import argparse, json, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--before",action="store_true")
args=parser.parse_args()
folder=ROOT/"evidence/v2"
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
report={}
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    for width in (320,390):
        phone=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True,java_script_enabled=False)
        phone.goto(base+"objects/03.html")
        phone.evaluate("document.fonts.ready")
        result={sel:round(phone.locator(sel).bounding_box()["y"]) for sel in (".onward",".related")}
        if not args.before:
            jump=phone.locator(".jumprefs")
            box=jump.bounding_box()
            assert box["y"]+box["height"]<844 and box["height"]>=44
            result["jump_y"]=round(box["y"])
            result["jump_height"]=round(box["height"])
            assert jump.inner_text()=="互见 2 条 ↓"
            phone.screenshot(path=folder/f"mobile-{width}-03.png")
            jump.tap()
            assert phone.url.endswith("03.html#references")
            phone.locator(".related a").filter(has_text="门也穿过衣裳吗").tap()
            assert phone.locator("h1").inner_text()=="缺耳搪瓷杯"
            phone.go_back()
            assert phone.url.endswith("03.html#references")
            phone.locator(".onward").tap()
            assert phone.locator("h1").inner_text()=="红蓝两用铅笔"
            result["visited"]=["03","#references","02","back:03#references","06"]
        report[width]=result
        phone.close()
    browser.close()
server.shutdown()
path=folder/("before.json" if args.before else "after.json")
path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
print(path.name,report)
