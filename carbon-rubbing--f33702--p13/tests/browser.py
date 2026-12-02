"""Exercise the public offline workflow. Use --capture to refresh shipped evidence."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
digest = lambda page: page.locator("#paper").evaluate("""async c => {
  const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
  const h=await crypto.subtle.digest('SHA-256',data);
  return Array.from(new Uint8Array(h),x=>x.toString(16).padStart(2,'0')).join('');
}""")

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

def run(out, url):
    browser_path = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_path, args=["--no-sandbox"])
        desktop = browser.new_context(viewport={"width":1440,"height":900},device_scale_factor=1)
        p=desktop.new_page()
        errors=[]
        p.on("pageerror",lambda exc: errors.append(str(exc)))
        p.goto(url)
        p.wait_for_function("document.querySelector('#plates').children.length===3")
        assert p.locator("#count").text_content()=="34 strokes"
        sample=digest(p)
        p.screenshot(path=out/"desktop.png",full_page=True)
        with p.expect_download() as dl: p.locator("#export").click()
        dl.value.save_as(out/"sample-print.png")
        with Image.open(out/"sample-print.png") as png:
            assert png.size==(800,616)
            assert hashlib.sha256(png.convert("RGBA").crop((0,34,800,554)).tobytes()).hexdigest()==sample
        p.locator("#replay").click()
        p.wait_for_function("document.querySelector('#status').textContent.includes('Replay complete')")
        assert digest(p)==sample
        assert p.locator("#tableState").text_content()=="Worked example" and p.locator("#startBlank").is_visible()
        p.locator("#startBlank").click()
        assert not p.locator("#startBlank").is_visible()
        blank=digest(p)
        assert blank!=sample and p.locator("#count").text_content()=="0 strokes"
        p.locator("#undo").click()
        assert digest(p)==sample
        p.locator("#fresh").click()
        b=p.locator("#paper").bounding_box()
        def pos(x,y): return (b['x']+x*b['width'],b['y']+y*b['height'])
        p.mouse.move(*pos(.30,.5));p.mouse.down();p.mouse.move(*pos(.70,.5),steps=12);p.mouse.up()
        assert p.locator("#count").text_content()=="1 stroke"
        worked=digest(p)
        assert worked!=blank
        with p.expect_download() as dl: p.locator("#save").click()
        dl.value.save_as(out/"test-stroke.json")
        data=json.loads((out/"test-stroke.json").read_text())
        assert data['plate']=='valve' and len(data['strokes'])==1
        assert data['strokes'][0]['points'][0]==[300,500,650]
        p.locator("#undo").click();assert digest(p)==blank
        p.locator("#file").set_input_files(out/"test-stroke.json")
        p.wait_for_function("document.querySelector('#status').textContent.includes('Recipe loaded')")
        assert digest(p)==worked
        p.reload();p.wait_for_function("document.querySelector('#count').textContent==='1 stroke'")
        assert digest(p)==worked
        p.locator("[data-plate=frond]").click()
        assert p.locator("#count").text_content()=="0 strokes"
        p.locator("#paper").focus();p.keyboard.press("Space");p.keyboard.press("Shift+ArrowRight");p.keyboard.press("Space")
        assert p.locator("#count").text_content()=="1 stroke"
        p.locator("[data-plate=valve]").click()
        assert digest(p)==worked
        p.locator("#file").set_input_files({"name":"broken.json","mimeType":"application/json","buffer":b'{}'})
        p.wait_for_function("document.querySelector('#status').textContent.includes('Could not load')")
        assert digest(p)==worked
        p.locator("#help").click();assert p.locator("#guide").is_visible();p.keyboard.press("Escape")
        assert not p.locator("#guide").is_visible()
        p.locator("#paperRef").click();p.locator("#seedValue").fill("2631");p.locator("#seedForm button[type=submit]").click()
        assert p.locator("#paperRef").text_content()=="No. 2631" and p.locator("#count").text_content()=="0 strokes"
        p.locator("#undo").click();assert digest(p)==worked and p.locator("#paperRef").text_content()=="No. 1847"
        p.locator("#paperRef").click();p.locator("#seedValue").fill("-1");p.locator("#seedForm button[type=submit]").click()
        assert p.locator("#seedDialog").is_visible() and not p.locator("#seedValue").evaluate("el=>el.validity.valid")
        p.keyboard.press("Escape")
        assert digest(p)==worked
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
        m=mobile.new_page();m.on("pageerror",lambda exc: errors.append(str(exc)))
        m.goto(url);m.wait_for_function("document.querySelector('#plates').children.length===3")
        assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
        m.screenshot(path=out/"mobile.png",full_page=True)
        m.locator("#fresh").click()
        assert digest(m)==blank
        m.screenshot(path=out/"mobile-fresh.png",full_page=True)
        b=m.locator("#paper").bounding_box()
        cdp=mobile.new_cdp_session(m)
        def touch(kind,xx):
            pts=[] if kind=="touchEnd" else [{"x":b['x']+b['width']*xx,"y":b['y']+b['height']*.45,"id":1}]
            cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":pts})
        touch("touchStart",.25)
        for v in [.3,.4,.5,.6,.7]:touch("touchMove",v)
        touch("touchEnd",.7)
        assert m.locator("#count").text_content()=="1 stroke" and digest(m)!=blank
        m.locator("#file").set_input_files(out/"test-stroke.json")
        m.wait_for_function("document.querySelector('#status').textContent.includes('Recipe loaded')")
        assert digest(m)==worked
        assert errors==[],errors
        print(json.dumps({"browser":"Chromium "+browser.version,"desktop":"1440×900","mobile":"390×844","sampleRGBA":sample,"crossViewportRecipeRGBA":worked,"exportPixels":"matches 800×520 working area inside 800×616 captioned PNG","touch":"CDP touch contact/move/release passed","seedControl":"2631 new sheet, original recovered byte-for-byte; -1 rejected","pageErrors":errors},indent=2,ensure_ascii=False))
        browser.close()

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--capture",action="store_true");args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT)) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try: run(out,f"http://127.0.0.1:{server.server_port}/")
            finally: server.shutdown()
        if args.capture:
            for name in ["desktop.png","mobile.png","mobile-fresh.png","sample-print.png"]:
                shutil.copyfile(out/name,ROOT/"evidence"/name)
