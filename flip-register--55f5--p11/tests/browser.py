"""Exercise the served studio. Python is an independent PNG/ZIP/timing reader."""
import argparse
import functools
import io
import json
import tempfile
import threading
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def download(page, button, path):
    with page.expect_download() as pending:
        page.locator(button).click()
    pending.value.save_as(path)

def point(board, x, y):
    r = board.bounding_box()
    return r["x"] + (x + .5) * r["width"] / 40, r["y"] + (y + .5) * r["height"] / 32

def read_project(page, path):
    download(page, "#save", path)
    return json.loads(path.read_text())

def verify_export(project, path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == {"atlas.png", "timing.json"}
        timing = json.loads(archive.read("timing.json"))
        image = Image.open(io.BytesIO(archive.read("atlas.png")))
        assert image.mode == "P" and image.info["transparency"] == 0
        palette = sum(([int(c[k:k+2],16) for k in (1,3,5)] for c in project["palette"]), [])
        assert image.getpalette()[:len(palette)] == palette
        assert image.size == (40*len(project["frames"]), 32)
        assert len(timing["frames"]) == len(project["frames"])
        assert timing["name"] == project["name"] and timing["image"] == "atlas.png" and timing["loop"]
        start = 0
        by_index = []
        for i, frame in enumerate(project["frames"]):
            entry = timing["frames"][i]
            rect = (i*40,0,(i+1)*40,32)
            assert entry == dict(index=i,x=rect[0],y=0,w=40,h=32,start_ms=start,duration_ms=frame["ms"])
            assert list(image.crop(rect).tobytes()) == frame["pixels"]
            by_index.append(entry["duration_ms"])
            start += frame["ms"]
        assert start == timing["duration_ms"]
        print(f"PASS independent PIL/zipfile decode: {image.size}, indexed transparency 0, {sum(len(f['pixels']) for f in project['frames'])} matching indices, holds {by_index}, total {start} ms.")

def run(output):
    evidence=output/"evidence"; examples=output/"examples"
    evidence.mkdir(exist_ok=True,parents=True); examples.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as w:
        scratch=Path(tmp)
        server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=ROOT))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f"http://127.0.0.1:{server.server_address[1]}/"
        browser=w.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        try:
            desktop=browser.new_context(viewport={"width":1440,"height":900},device_scale_factor=1,accept_downloads=True)
            page=desktop.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url)
            page.evaluate("document.fonts.ready")
            assert page.title().startswith("Flip Register") and page.locator(".frame").count()==6
            board=page.locator("#board")
            page.get_by_role("button",name="Honey ink").click()
            page.mouse.click(*point(board,2,29))
            page.mouse.move(*point(board,3,29));page.mouse.down()
            page.mouse.move(*point(board,7,29),steps=2);page.mouse.up()
            board.press("ArrowRight");board.press("Enter");board.press("Delete")
            page.locator("#eraser").click()
            page.mouse.click(*point(board,2,29))
            page.locator("#pencil").click()
            edited=read_project(page,scratch/"edited.json")
            row=edited["frames"][0]["pixels"][29*40:30*40]
            assert row[2:9]==[0,5,5,5,5,5,0]
            print("PASS scaled pointer drawing and drag interpolation, eraser and keyboard draw/delete.")
            page.locator(".frame").nth(1).click()
            page.locator("#onion").click()
            ghost=board.evaluate("c=>Array.from(c.getContext('2d').getImageData(3,29,1,1).data)")
            assert ghost[3]==85
            page.locator("#onion").click()
            assert board.evaluate("c=>c.getContext('2d').getImageData(3,29,1,1).data[3]")==0
            page.locator("#copy").click()
            page.locator("#hold").fill("217");page.locator("#hold").press("Enter")
            page.mouse.click(*point(board,5,30))
            copied=read_project(page,scratch/"copied.json")
            assert copied["frames"][1]["ms"]==90 and copied["frames"][2]["ms"]==217
            assert copied["frames"][1]["pixels"][30*40+5]==0 and copied["frames"][2]["pixels"][30*40+5]==5
            page.locator("#drop").click()
            page.locator("#add").click()
            page.locator("#hold").fill("373");page.locator("#hold").press("Enter")
            page.locator("#rename").click()
            page.locator("#dialog-input").fill("Ember study")
            page.locator("#dialog-ok").click()
            witness_path=examples/"ember-study.flip.json"
            witness=read_project(page,witness_path)
            assert witness["frames"][3]["ms"]==373 and set(witness["frames"][3]["pixels"])=={0}
            page.locator("#new").click()
            assert page.locator("#drop").is_disabled()
            page.locator("#file").set_input_files(witness_path)
            assert page.locator("#title").text_content()=="Ember study"
            assert read_project(page,scratch/"reopened.json")==witness
            page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"wrong"}'})
            assert "Choose" in page.locator("#status").text_content()
            assert read_project(page,scratch/"after-error.json")==witness
            bundle=examples/"ember-study-atlas.zip"
            download(page,"#export",bundle)
            verify_export(witness,bundle)
            print("PASS previous-frame ghost alpha, frame copy isolation, insert/delete, project reopen and rejected invalid file.")
            page.clock.install()
            page.clock.pause_at(page.evaluate("new Date(Date.now()+1500).toISOString()"))
            page.locator("#play").click()
            page.clock.run_for(195)
            assert page.locator("#stage-frame").text_content()=="FRAME / 02"
            page.clock.run_for(105)
            assert page.locator("#stage-frame").text_content()=="FRAME / 03"
            page.clock.run_for(100)
            assert page.locator("#stage-frame").text_content()=="FRAME / 04"
            page.clock.run_for(300)
            assert page.locator("#stage-frame").text_content()=="FRAME / 04"
            page.clock.run_for(45)
            assert page.locator("#stage-frame").text_content()=="FRAME / 05"
            page.locator("#play").click()
            print("PASS browser rAF playback reaches blank hold, stays at 700ms, advances at 745ms.")
            page.locator("#sample").click()
            page.locator(".frame").nth(2).click();page.locator(".frame").first.click()
            page.get_by_role("button",name="Tangerine ink").click()
            page.mouse.move(2,2)
            page.screenshot(path=evidence/"v1-desktop.png",animations="disabled")
            mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True)
            mp=mobile.new_page();mp.on("pageerror",lambda e:errors.append(str(e)))
            mp.goto(url);mp.evaluate("document.fonts.ready")
            mp.locator(".frame").nth(1).tap()
            mp.get_by_role("button",name="Honey ink").tap()
            mb=mp.locator("#board");x,y=point(mb,3,29)
            mp.touchscreen.tap(x,y)
            result=read_project(mp,scratch/"touch.json")
            assert result["frames"][1]["pixels"][29*40+3]==5
            assert mp.evaluate("document.documentElement.scrollWidth===innerWidth")
            mp.locator("#grid").tap()
            mp.evaluate("window.scrollTo(0,0)")
            mp.screenshot(path=evidence/"v1-mobile.png",full_page=True,animations="disabled")
            assert not errors,errors
            print("PASS operated 1440×900 desktop and 390×844 touch viewport, touch cell verified, no horizontal document overflow or page errors.")
        finally:
            browser.close();server.shutdown();server.server_close()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.out: run(args.out)
    else:
        with tempfile.TemporaryDirectory() as tmp: run(Path(tmp))
