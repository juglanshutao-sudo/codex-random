"""python tests/mobile_errors.py [--baseline] [screen-directory], using static local files."""
from pathlib import Path
import os, shutil, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

baseline = "--baseline" in sys.argv
root = Path(__file__).resolve().parents[1]
folder = next((Path(arg) for arg in sys.argv[1:] if not arg.startswith("--")), None)
if folder: folder.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    p=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,reduced_motion="reduce")
    p.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    for field,bad,good,expected in [("bpm","181","173","45 to 180"),("position","101","76.5","100 percent")]:
        entry=p.locator("#"+field)
        entry.tap();entry.fill(bad);entry.press("Tab")
        tip=p.locator("#status" if baseline else "#"+field+"-error")
        assert expected in tip.inner_text()
        gap=tip.bounding_box()["y"]-entry.bounding_box()["y"]-entry.bounding_box()["height"]
        print(f"{field}: gap from input bottom {gap:.0f}px, tip top {tip.bounding_box()['y']:.0f}px, viewport 844px")
        if field=="bpm" and folder:p.screenshot(path=folder/("mobile-bpm-v1-observed.png" if baseline else "mobile-bpm-v2.png"))
        if not baseline:
            assert entry.get_attribute("aria-invalid")=="true" and tip.get_attribute("id") in entry.get_attribute("aria-describedby").split()
            assert gap<=14 and tip.bounding_box()["y"]+tip.bounding_box()["height"]<=844
        entry.fill(good);entry.press("Tab")
        if not baseline: assert not tip.is_visible() and entry.get_attribute("aria-invalid")!="true"
    p.locator("#listen").tap()
    p.wait_for_function("document.querySelector('#status').textContent==='Phrase finished.'")
    assert "1.387 s" in p.locator("#length").inner_text()
    print("corrected 173 BPM; completed playback; source position 76.5%")
    browser.close()
server.shutdown()
