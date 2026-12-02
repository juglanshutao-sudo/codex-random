from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json
from PIL import Image
import numpy as np
from playwright.sync_api import sync_playwright

def sha(data):
    return hashlib.sha256(data).hexdigest()

with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root=Path(tmp)
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    context=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,accept_downloads=True)
    page=context.new_page()
    page.on("dialog", lambda d:d.accept())
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:18812")
    page.wait_for_selector("#fit:enabled")
    print("Browser",browser.version,"initial",page.locator("#model-status").inner_text())
    def deposit(button,name):
        with page.expect_download() as d:
            page.locator(button).click()
        path=root/name
        d.value.save_as(path)
        page.wait_for_selector("#fit:enabled")
        return path
    page.locator('[data-plate="tendril"]').click()
    page.wait_for_selector("#fit:enabled")
    old=deposit("#mask-export","before.png")
    page.locator('[data-view="uncertainty"]').click()
    canvas=page.locator("#canvas")
    # Find a bright interior pixel in the actual rendered uncertainty view.
    xy=canvas.evaluate("""c=>{let w=c.width,h=c.height, best=-1,point;let data=c.getContext('2d').getImageData(0,0,w,h).data; for(let y=12;y<h-12;y++){for(let x=12;x<w-12;x++){let r=data[4*(w*y+x)];if(r>best){point=[x,y,r];best=r}}}return point}""")
    print("Uncertain pixel x/y/red",xy)
    def tap_pixel(x,y):
        canvas.scroll_into_view_if_needed()
        box=canvas.bounding_box()
        w,h=canvas.evaluate("c=>[c.width,c.height]")
        page.touchscreen.tap(box["x"] + (x+.5)*box["width"]/w,box["y"]+(y+.5)*box["height"]/h)
    before=np.array(Image.open(old))
    page.locator("#paper" if before[xy[1],xy[0]] else "#pigment").click()
    tap_pixel(*xy[:2])
    print("first correction",page.locator("#model-status").inner_text(),page.locator("#stroke-count").inner_text())
    page.locator("#pigment" if before[xy[1],xy[0]] else "#paper").click()
    tap_pixel(140,110)
    page.locator("#fit").click()
    page.wait_for_function("document.querySelector('#model-status').textContent==='Model v2 · fitted'")
    after=deposit("#mask-export","after.png")
    session=deposit("#save","save.json")
    model=json.loads(session.read_text())
    active=next(p for p in model["plates"] if p["id"]==model["active"])
    yy,xx=np.indices(before.shape)
    outside=np.ones(before.shape,bool)
    for stroke in active["strokes"]:
        for x,y in stroke["points"]:
            outside &= (abs(xx-x)>stroke["radius"]+1)|(abs(yy-y)>stroke["radius"]+1)
    changed=(np.array(Image.open(after))!=before)&outside
    print("saved revision, source, labels",[model["model"]["revision"],[s["id"] for s in model["model"]["sources"]],[s["label"] for s in active["strokes"]]],"changed outside conservative brush boxes",changed.sum())
    score=deposit("#score-export","score.png")
    print("score",Image.open(score).size, Image.open(score).mode)
    page.locator("#threshold").fill("65")
    page.locator("#file-session").set_input_files(session)
    page.wait_for_function("document.querySelector('#message').textContent.includes('Restored')")
    restored=deposit("#mask-export","reloaded.png")
    print("mask sha256 after + restored",sha(after.read_bytes()),sha(restored.read_bytes()))
    assert len(active["strokes"])==2 and changed.sum()>0 and after.read_bytes()==restored.read_bytes()
    page.locator("#file-session").set_input_files({"name":"wrong.json","mimeType":"application/json","buffer":b"{}"})
    page.wait_for_selector("#message.error")
    print("invalid session",page.locator("#message").inner_text(),"preserved",page.locator("#plate-title").inner_text())
    print("page errors",errors)
    assert not errors
    browser.close()
