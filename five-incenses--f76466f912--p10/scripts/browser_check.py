"""Exercise normal controls using system Chromium. Run from project root."""
import argparse, base64, functools, json, pathlib, re, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from xml.etree import ElementTree
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="evidence/v1")
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]
out = root / args.out
out.mkdir(parents=True, exist_ok=True)

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
# Tap the SAME playing source into a MediaStreamDestination in addition to its regular output.
tap = (root/'scripts/audio-tap.js').read_text()
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox","--disable-dev-shm-usage"])
    desktop = browser.new_context(viewport={"width":1280,"height":820}, reduced_motion="reduce")
    desktop.add_init_script(tap)
    page=desktop.new_page()
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto(url);page.locator("#positions button").first.wait_for()
    page.screenshot(path=out/"desktop.png")
    page.click("#play");page.wait_for_timeout(130);page.click("#play")
    assert "继续" in page.locator("#play").inner_text()
    page.click("#play");page.wait_for_function("document.querySelector('#progress').textContent.includes('已听 5/5')")
    recording=page.evaluate("""() => new Promise(resolve=>{
      recorder.onstop=()=>{const reader=new FileReader();
      reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(new Blob(chunks,{type:recorder.mimeType}));};
      recorder.stop();
    })""")
    (out/"browser-playback.webm").write_bytes(base64.b64decode(recording))
    # All one group ensures a disagreement on round one (two distinct groups).
    for i in range(5):page.locator("select").nth(i).select_option("0")
    page.click("#reveal")
    assert page.locator("#compare").is_visible()
    page.click("#compare");page.wait_for_timeout(2300)
    page.screenshot(path=out/"reveal.png")
    page.click("#next")
    page.click("#mode")
    for _ in range(2):
        page.click("#play")
        page.wait_for_function("document.querySelector('#progress').textContent.includes('已听 5/5')")
        for i in range(5): page.locator("select").nth(i).select_option(str(i))
        page.click("#reveal");page.click("#next")
    page.click("#save")
    page.screenshot(path=out/"complete.png")
    with page.expect_download() as event:page.click("#export")
    event.value.save_as(out/"sample-triptych.svg")
    tree=ElementTree.parse(out/"sample-triptych.svg")
    assert len(tree.findall(".//{http://www.w3.org/2000/svg}svg"))==3
    states=page.evaluate("captureInfo")
    assert len(states)>=8 and all(x["state"]=="running" for x in states)
    exported=json.loads(tree.findtext(".//{http://www.w3.org/2000/svg}metadata"))["rounds"]
    stored=page.evaluate("JSON.parse(localStorage.getItem('fiveIncenses.gallery.v1'))")[0]["rounds"]
    assert stored==exported and [r["guess"] for r in stored]==[[0]*5,list(range(5)),list(range(5))]
    page.click("#restart")
    assert "已听 0/5" in page.locator("#progress").inner_text() and page.locator("#reveal").is_disabled()
    page.reload();page.click("#toShelf")
    assert page.locator(".shelfItem").count()==1
    page.click(".openFold");page.click(".listenOriginal")
    page.wait_for_function("document.querySelector('.readerCue').textContent==='听毕'")
    page.screenshot(path=out/"reopened-desktop.png")
    page.click(".closeReader")
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone=mobile.new_page();phone.goto(url);phone.tap("#mode");phone.tap("#positions button:nth-child(2)")
    phone.wait_for_timeout(180);assert phone.locator("#cue").inner_text()
    phone.screenshot(path=out/"mobile.png",full_page=True)
    phone.wait_for_timeout(900)
    phone.locator("select").nth(1).select_option("2")
    assert "已记 1/5" in phone.locator("#progress").inner_text()
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.tap("#rules");assert phone.locator("#help").is_visible();phone.tap("#closeHelp")
    assert not errors,errors
    result={"desktop":[1280,820],"mobile":[390,844],"browser":browser.version,"audioConnections":states,"recordedBytes":(out/"browser-playback.webm").stat().st_size,"firstRound":"pause/resume, five positions, wrong pair replay","complete":"3 rounds, stored and SVG records identical, fresh seat, reload and archived full-sequence audio","phone":"tap silent mode, position, select group, open and close help; no horizontal overflow","pageErrors":errors}
    (out/"browser-check.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False))
    browser.close()
server.shutdown()
