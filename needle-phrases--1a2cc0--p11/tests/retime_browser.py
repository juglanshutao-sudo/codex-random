"""Operate the V3 interface and compare the exported WAV to its reusable example."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import csv, json, os, shutil, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory(prefix="needle-v3-") as tmp,sync_playwright() as pw:
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp)
    folder.mkdir(exist_ok=True,parents=True)
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1280,"height":900})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}")
    def export(id):
        with page.expect_download() as d:page.locator("#"+id).click()
        target=Path(tmp)/d.value.suggested_filename;d.value.save_as(target);return target
    page.locator("#preset").select_option("1")
    page.locator("#point").select_option("1")
    page.locator("#plot").focus();page.keyboard.press("Alt+ArrowRight")
    assert page.locator("#time").input_value()=="3"
    # A second press would cross the next point. The time must stay fixed.
    page.keyboard.press("Alt+ArrowRight")
    assert page.locator("#time").input_value()=="3"
    page.locator("#listen").click();page.wait_for_function("document.querySelector('#status').textContent==='Phrase finished.'")
    assert export("wav").read_bytes()==(root/"examples/afterbeat-hinge.wav").read_bytes()
    doc=export("save");data=json.loads(doc.read_text())
    assert data["version"]==2 and data["timing"]==[0,3,4,6,8,10,12,14,16]
    page.locator("#preset").select_option("2")
    page.locator("#file").set_input_files(doc)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Opened')")
    page.reload();assert export("wav").read_bytes()==(root/"examples/afterbeat-hinge.wav").read_bytes()
    page.locator("#point").select_option("2");page.locator("#time").select_option("5")
    rows=list(csv.DictReader(export("csv").open()))
    assert float(rows[0]["source_end_pct"])==42 and float(rows[1]["source_start_pct"])==42
    # A malformed v2 score must leave the authored retiming intact.
    broken=Path(tmp)/"invalid-retime.json";broken.write_text(json.dumps({**data,"timing":[0]*9}))
    page.locator("#file").set_input_files(broken)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Could not open')")
    assert page.locator("#time").input_value()=="5"
    page.locator("#preset").select_option("3");page.locator("#point").select_option("1")
    page.locator("#time").focus();page.screenshot(path=folder/"desktop-v3.png",full_page=True)
    phone=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,reduced_motion="reduce")
    phone.goto(f"http://127.0.0.1:{server.server_port}")
    phone.locator("#preset").select_option("1")
    phone.locator("#point").select_option("1");phone.locator("#time").select_option("3")
    phone.locator("#listen").tap();phone.wait_for_function("document.querySelector('#status').textContent==='Phrase finished.'")
    assert phone.locator("#time").input_value()=="3"
    phone.screenshot(path=folder/"mobile-v3.png",full_page=True);assert not errors
    print("Open pendulum → P2 later by 1/16 via keyboard and touch-layout select → natural playback → WAV identical to Afterbeat hinge.")
    print("Second nudge cannot cross neighbor. V2 JSON import/reload preserved WAV. Invalid timeline retained current work.")
    print("Moving P3 across beat 2 produced CSV 42% at both shared endpoints. Desktop and 390px mobile screenshots captured.")
    browser.close()
server.shutdown()
