"""Run python tests/browser.py [screenshot-directory]. Requires Playwright and Chromium."""
import csv, json, os, shutil, sys, tempfile, threading, wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree.ElementTree import parse
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:"+str(server.server_port)+"/index.html"
monitor="""window.startedAudio=[]; const start = AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start = function(...args){
 const a=this.buffer.getChannelData(0); let energy=0;
 for(const x of a) energy+=x*x;
 window.startedAudio.push([this.buffer.length,this.buffer.sampleRate,Math.sqrt(energy/a.length),this.context.state]);
 return start.apply(this,args);
};"""
with tempfile.TemporaryDirectory(prefix="needle-phrase-check-") as temp, sync_playwright() as pw:
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else Path(temp)
    dest.mkdir(parents=True,exist_ok=True)
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1280,"height":900},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)));page.add_init_script(monitor);page.goto(url)
    page.locator("#listen").click()
    page.wait_for_function("document.querySelector('#status').textContent==='Phrase finished.'")
    page.locator("#audition").click()
    page.wait_for_function("document.querySelector('#status').textContent==='Source finished.'")
    played=page.evaluate("window.startedAudio")
    assert [a[:2] for a in played]==[[80000,32000],[32000,32000]]
    assert all(a[2]>.04 and a[3]=="running" for a in played)
    print("Web Audio started and completed phrase + source",played)
    page.locator("#preset").select_option("1")
    page.locator("#plot").focus();page.keyboard.press("ArrowRight");page.keyboard.press("ArrowUp")
    assert page.locator("#position").input_value()=="77"
    page.locator("#pads button").nth(6).click()
    page.locator("#name").fill("Counterturn étude");page.locator("#name").press("Tab")
    page.screenshot(path=dest/"desktop-v1.png",full_page=True)
    def export(id):
        with page.expect_download() as pending: page.locator("#"+id).click()
        dl=pending.value;p=Path(temp)/dl.suggested_filename;dl.save_as(p);return p
    doc=export("save");state=json.loads(doc.read_text())
    assert state["positions"][3]==77 and state["gates"][6]=="0"
    audio=export("wav")
    with wave.open(str(audio)) as w: assert w.getnframes()==80000
    assert parse(export("svg")).getroot().tag.endswith("svg")
    assert len(list(csv.DictReader(export("csv").open())))==4
    assert export("sourcewav").read_bytes()==(root/"examples/wax-syllable.wav").read_bytes()
    page.locator("#preset").select_option("0");page.locator("#file").set_input_files(doc)
    page.wait_for_function("document.querySelector('#name').value==='Counterturn étude'")
    page.reload();assert page.locator("#name").input_value()=="Counterturn étude"
    bad=Path(temp)/"bad.json";bad.write_text(json.dumps({**state,"positions":[180]*9}))
    page.locator("#file").set_input_files(bad)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Could not open')")
    assert page.locator("#name").input_value()=="Counterturn étude"
    page.locator("#bpm").fill("800");page.locator("#bpm").press("Tab")
    assert "45 to 180" in page.locator("#status").inner_text()
    page.screenshot(path=dest/"error-v1.png",full_page=True)
    page.locator("#bpm").fill("137");page.locator("#bpm").press("Tab")
    with wave.open(str(export("wav"))) as w: assert w.getnframes()==56058
    print("desktop edits, source and five exports, reimport/reload, malformed score, invalid tempo and recovery passed")
    phone=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    phone.on("pageerror",lambda e:errors.append(str(e)));phone.goto(url)
    box=phone.locator("#plot").bounding_box()
    phone.touchscreen.tap(box["x"]+box["width"]*.43,box["y"]+62)
    phone.locator("#pads button").nth(0).tap();phone.locator("#listen").tap()
    phone.wait_for_function("document.querySelector('#status').textContent==='Phrase finished.'")
    assert phone.locator("#pads button").nth(0).get_attribute("aria-pressed")=="false"
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    phone.screenshot(path=dest/"mobile-v1.png",full_page=True)
    phone.locator("#name").fill("Counterturn relay " * 3 + "0123456789")
    phone.locator("#name").press("Tab")
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    for w in (320,768,850,1280):
        phone.set_viewport_size({"width":w,"height":844})
        assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    print("long phrase name fits 320, 390, 768, 850 and 1280 px layouts")
    assert not errors, errors
    print("390px touch edit, fader, finished playback, reduced motion, zero overflow; page errors",errors)
    browser.close()
server.shutdown()
