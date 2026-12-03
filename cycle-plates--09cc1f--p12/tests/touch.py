"""Reproduce review regressions and test precision painting through Chromium touch input."""
import base64
import io
import zipfile
from PIL import Image
import argparse
import json
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--record",action="store_true")
parser.add_argument("--undo-only",action="store_true")
args=parser.parse_args()
tmp=tempfile.TemporaryDirectory()
out = root/"evidence" if args.record else Path(tmp.name)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
def tap(page,sel):page.locator(sel).tap()
def cell(page,x,y):
    rect=page.locator("#canvas").bounding_box()
    page.touchscreen.tap(rect["x"]+(x+.5)*rect["width"]/8,rect["y"]+(y+.5)*rect["height"]/8)
def model(page):
    return json.loads(page.evaluate("localStorage.getItem('cycle-plates-v1')"))
def undo_probe(page):
    page.goto(url);tap(page,"#new")
    page.fill("#nw","8");page.fill("#nh","8");tap(page,"#confirm")
    page.locator("#palette button").nth(1).tap()
    page.evaluate("scrollTo(0,0)")
    cell(page,0,0)
    assert model(page)["pixels"][0]==1
    tap(page,"#fill")
    for _ in range(45):cell(page,0,0)
    tap(page,"#brush")
    for _ in range(45):cell(page,0,0)
    tap(page,"#undo")
    assert model(page)["pixels"][0]==0
    # A duplicated RGB still has its own identity, and can be undone.
    tap(page,"#addColor");page.evaluate("scrollTo(0,0)");cell(page,0,0)
    m=model(page)
    assert m["pixels"][0]==28 and m["palette"][28]==m["palette"][1]
    page.locator("#palette button").nth(1).tap()
    page.evaluate("scrollTo(0,0)");cell(page,0,0)
    assert model(page)["pixels"][0]==1
    tap(page,"#undo");assert model(page)["pixels"][0]==28
    tap(page,"#undo");assert model(page)["pixels"][0]==0
    return {"noOpFill":45,"noOpBrush":45,"pixelAfterSingleUndo":0,"duplicateRgbUndo":[1,28,0]}
def precision_probe(page):
    page.goto(url)
    page.evaluate("""window.touchKinds=new Set();document.addEventListener('pointerdown',e=>window.touchKinds.add(e.pointerType),true)""")
    tap(page,"#nearInk");page.locator("#quickColors button").nth(17).tap()
    picker_y=page.locator("#nearInk").bounding_box()["y"]
    tap(page,"#zoomIn")
    overview=page.locator("#mapButton").bounding_box()
    page.touchscreen.tap(overview["x"]+.7*overview["width"],overview["y"]+.36*overview["height"])
    grid=page.locator("#cells button")
    initial=int(grid.first.get_attribute("data-x"))
    tap(page,"#east")
    assert int(grid.first.get_attribute("data-x"))==initial+1
    first=grid.nth(10);x=int(first.get_attribute("data-x"));y=int(first.get_attribute("data-y"))
    target_size=first.bounding_box()
    assert min(target_size["width"],target_size["height"])>=32
    first.tap()
    tap(page,"#lensInk")
    page.screenshot(path=str(out/"touch-picker.png"))
    page.locator("#quickColors button").nth(19).tap()
    second=grid.nth(11)
    assert int(second.get_attribute("data-x"))==x+1 and int(second.get_attribute("data-y"))==y
    second.tap()
    assert "索引 19" in page.locator("#lensPoint").inner_text()
    page.screenshot(path=str(out/"touch-loupe.png"))
    tap(page,"#exitLoupe")
    with page.expect_download() as saved:tap(page,"#save")
    project=out/"touch-painted.cycle.json";saved.value.save_as(project)
    m=json.loads(project.read_text());off=y*m["width"]+x
    assert m["pixels"][off:off+2]==[17,19]
    tap(page,"#undo")
    assert model(page)["pixels"][off:off+2]!=[17,19]
    page.locator("#file").set_input_files(project)
    page.wait_for_function("document.getElementById('status').textContent.includes('工程已打开') || document.getElementById('status').textContent.includes('工程内容相同')")
    assert model(page)==m
    tap(page,"#export")
    with page.expect_download() as saved:tap(page,"#confirm")
    clip=out/"touch-frames.zip";saved.value.save_as(clip)
    with zipfile.ZipFile(clip) as z:
        assert z.testzip() is None
        sheet=Image.open(io.BytesIO(z.read("frames.png"))).convert("RGBA")
        manifest=json.loads(z.read("timing.json"))
    assert manifest["completeLoop"] and len(manifest["frames"])==48
    for f in manifest["frames"]:
        frame=f["tick"]
        palette=[bytes.fromhex(rgb[1:])+b"\xff" for rgb in m["palette"]];mapped=palette.copy()
        for b in m["bands"]:
            start,stop=b["start"],b["end"]+1
            shift=b["phase"]+frame//b["hold"]*b["dir"]*b["step"]
            mapped[start:stop]=[palette[start+(i+shift)%(stop-start)] for i in range(stop-start)]
        expected=b"".join(mapped[i] for i in m["pixels"])
        actual=sheet.crop((f["x"],f["y"],f["x"]+f["w"],f["y"]+f["h"])).tobytes()
        assert actual==expected
        data=page.locator("#frame").evaluate("""(r,t)=>{r.value=t;r.dispatchEvent(new Event('input'));return document.getElementById('canvas').toDataURL()}""",frame)
        assert Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGBA").tobytes()==expected
    page.locator("#frame").focus();page.keyboard.press("Home")
    page.evaluate("scrollTo(0,0)")
    page.screenshot(path=str(out/"touch-workspace.png"))
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    kinds=page.evaluate("Array.from(window.touchKinds)")
    assert kinds==["touch"]
    return {"viewport":[390,844],"pointerTypes":kinds,"pickerY":picker_y,
        "touchCellCssPixels":[target_size["width"],target_size["height"]],
        "adjacentCells":[[x,y,17],[x+1,y,19]],"reopened":True,"comparedFrames":48,
        "comparedPixels":m["width"]*m["height"]*48}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    opts={"viewport":{"width":390,"height":844},"is_mobile":True,"has_touch":True,"device_scale_factor":1}
    context=browser.new_context(**opts);page=context.new_page()
    report=undo_probe(page)
    report["chromium"]=browser.version
    if not args.undo_only:
        context.close();context=browser.new_context(**opts);page=context.new_page()
        report.update(precision_probe(page))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    (out/("v2-undo.json" if args.undo_only else "v3-touch.json")).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    browser.close()
server.shutdown()
