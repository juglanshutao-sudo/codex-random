"""Interactive end-to-end proof. Optional --capture refreshes the checked-in views."""
import argparse
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from PIL import Image
from server import Handler
from pigment import ROOT

class Quiet(Handler):
    def log_message(self,*_):
        pass

def run(capture):
    report=[]
    with ThreadingHTTPServer(("127.0.0.1",0),Quiet) as srv, tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        thread=threading.Thread(target=srv.serve_forever,daemon=True)
        thread.start()
        url=f"http://127.0.0.1:{srv.server_port}"
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
        ctx=browser.new_context(viewport={"width":1360,"height":900},device_scale_factor=1)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("dialog",lambda d:d.accept())
        page.goto(url)
        page.wait_for_selector("#fit:enabled")
        assert page.locator("#model-status").inner_text()=="Model v1 · fitted"
        if capture: page.screenshot(path=ROOT/"evidence"/"desktop.png",full_page=True)
        report.append("Loaded the checked-in museum model and annotated crop at 1360 × 900")
        page.locator('[data-view="uncertainty"]').click()
        page.locator("#inspect").click();page.wait_for_selector("#patch-panel:visible")
        xy=page.locator("#patch-coordinate").inner_text()
        assert "Pigment score" in page.locator("#patch-score").inner_text()
        if capture:page.screenshot(path=ROOT/"evidence"/"uncertainty.png",full_page=True)
        page.locator("#inspect").click()
        page.wait_for_function("old => document.querySelector('#patch-coordinate').textContent !== old",arg=xy)
        page.wait_for_selector("#mark-paper:enabled")
        page.locator("#mark-paper").click()
        assert page.locator("#stroke-count").inner_text()=="7 strokes"
        assert page.locator("#mark-paper").is_disabled()
        page.locator("#patch-close").click();page.locator("#undo").click()
        assert page.locator("#stroke-count").inner_text()=="6 strokes"
        report.append("Visited two distinct uncertain tiles, inspected the original and scores, marked a patch and undid")
        for v in ("score","uncertainty","mask","original"):
            page.locator(f"[data-view={v}]").click()
            assert page.locator(f"[data-view={v}]").get_attribute("aria-pressed")=="true"
        page.locator('[data-plate="sprig"]').click()
        page.wait_for_selector("#fit:enabled")
        cv=page.locator("#canvas")
        cv.focus();page.keyboard.press("ArrowLeft");page.keyboard.press("Space")
        assert page.locator("#stroke-count").inner_text()=="1 stroke"
        page.locator("#undo").click()
        assert page.locator("#stroke-count").inner_text()=="0 strokes"
        box=cv.bounding_box()
        x,y=box["x"]+box["width"]*.3,box["y"]+box["height"]*.35
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+8,y+5,steps=5);page.mouse.up()
        page.locator("#fit").click()
        page.wait_for_function("document.getElementById('model-status').textContent==='Model v2 · fitted'")
        assert page.locator('[data-view="overlay"]').get_attribute("aria-pressed")=="true"
        report.append("Switched plate, painted by keyboard, undid, drew by pointer, refit on two plates")
        page.locator("#threshold").fill("60")
        with page.expect_download() as d: page.locator("#save").click()
        session=Path(td)/"session.json";d.value.save_as(session)
        saved=json.loads(session.read_text())
        assert saved["threshold"]==.60 and len(saved["model"]["sources"])==2
        with page.expect_download() as d: page.locator("#mask-export").click()
        mask=Path(td)/"mask.png";d.value.save_as(mask)
        with Image.open(mask) as im: assert im.size==(288,192) and set(im.get_flattened_data())=={0,255}
        with page.expect_download() as d: page.locator("#score-export").click()
        score=Path(td)/"score.png";d.value.save_as(score)
        with Image.open(score) as im: assert im.size==(288,192) and im.mode=="I;16"
        page.locator("#threshold").fill("20")
        page.locator("#file-session").set_input_files(str(session))
        page.wait_for_function("document.getElementById('threshold').value==='60'")
        with page.expect_download() as d: page.locator("#mask-export").click()
        reloaded=Path(td)/"reloaded.png";d.value.save_as(reloaded)
        assert reloaded.read_bytes()==mask.read_bytes()
        report.append("Saved and restored model, working strokes and threshold; mask PNG bytes match; score PNG parsed at 16 bits")
        bad=Path(td)/"bad.json";bad.write_text('{"format":"bad"}')
        page.locator("#file-session").set_input_files(str(bad))
        page.wait_for_selector("#message.error")
        assert "Pigment Tutor session" in page.locator("#message").inner_text()
        assert page.locator("#plate-title").inner_text()=="Sprig proof"
        page.locator("#file-image").set_input_files(str(ROOT/"assets"/"met-68421.jpg"))
        page.wait_for_function("document.getElementById('plate-title').textContent==='met-68421.jpg'")
        assert page.locator("#dims").inner_text()=="479 × 625 px"
        report.append("Rejected malformed session without losing state and opened a local image")
        page.locator("summary").click()
        page.locator("#blank").click();page.wait_for_function("document.getElementById('model-status').textContent==='Unfitted'")
        page.locator("#fit").click();page.wait_for_selector("#message.error")
        assert "paper and pigment" in page.locator("#message").inner_text()
        page.locator("#pigment").click();page.locator("#canvas").focus();page.keyboard.press("Space")
        page.locator("#fit").click();page.wait_for_selector("#message.error")
        assert "Both paper and pigment" in page.locator("#message").inner_text()
        page.locator("#paper").click();page.locator("#canvas").focus();page.keyboard.press("Shift+ArrowLeft");page.keyboard.press("Space")
        page.locator("#mode").select_option("rgb");page.locator("#fit").click()
        page.wait_for_function("document.getElementById('model-status').textContent==='Model v1 · fitted'")
        report.append("Started blank on uploaded art, verified empty/one-class errors, then trained RGB from keyboard labels")
        no_model=page.request.get(url+"/api/sample").json();del no_model["model"]
        page.locator("#file-session").set_input_files({"name":"labels-only.json","mimeType":"application/json",
                                                     "buffer":json.dumps(no_model).encode()})
        page.wait_for_function("document.getElementById('model-status').textContent==='Unfitted'")
        assert page.locator("#stroke-count").inner_text()=="6 strokes"
        page.locator("#fit").click()
        page.wait_for_function("document.getElementById('model-status').textContent==='Model v1 · fitted'")
        report.append("Reopened labels-only JSON with model omitted and fit revision one from its six strokes")
        ctx.close()
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True)
        page=mobile.new_page()
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url);page.wait_for_selector("#fit:enabled")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if capture:page.screenshot(path=ROOT/"evidence"/"mobile.png",full_page=True)
        box=page.locator("#canvas").bounding_box()
        page.touchscreen.tap(box["x"]+box["width"]*.5,box["y"]+box["height"]*.5)
        assert page.locator("#stroke-count").inner_text()=="7 strokes"
        report.append("At 390 × 844 verified horizontal fit and added a real touch example")
        page.locator("#inspect").tap();page.wait_for_selector("#mark-pigment:enabled")
        page.locator("#mark-pigment").tap()
        assert page.locator("#stroke-count").inner_text()=="8 strokes"
        report.append("On touch, the patch inspector located a source coordinate and saved a pigment mark")
        assert not errors,errors
        browser.close();srv.shutdown()
    print(json.dumps(report,indent=2))
    if capture:(ROOT/"evidence"/"browser.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--capture",action="store_true")
    run(p.parse_args().capture)
