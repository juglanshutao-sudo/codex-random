"""Exercise the public controls in headless Chromium and inspect actual downloads."""
import functools
import http.server
import io
import json
import os
from pathlib import Path
import shutil
import threading
import zipfile
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    result = {}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--disable-dev-shm-usage"])
            result["browser"] = browser.version
            context=browser.new_context(viewport={"width":1320,"height":860}, reduced_motion="reduce",accept_downloads=True)
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda exc: errors.append(str(exc)))
            page.goto(url)
            page.get_by_role("button", name="Play motion").wait_for()
            phase=page.locator("#phase")
            assert phase.input_value()=="38"
            page.wait_for_timeout(300)
            assert phase.input_value()=="38"
            page.get_by_role("button",name="Play motion").click()
            page.wait_for_function("document.querySelector('#phase').value > 41")
            page.get_by_role("button",name="Pause motion").click()
            stable=phase.input_value()
            page.wait_for_timeout(300)
            assert phase.input_value()==stable
            result["pause_and_reduced_motion"]=True

            page.locator("#reset").click()
            art=page.locator("#art")
            box=art.bounding_box()
            x,y=box["x"]+box["width"]*.5,box["y"]+box["height"]*.5
            page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+60,y,steps=5);page.mouse.up()
            v=int(phase.input_value());assert v>38
            art.press("ArrowRight");assert int(phase.input_value())==v+1
            page.locator("#angle").press("ArrowRight")
            page.locator("#density").press("ArrowRight")
            page.locator("#travel").press("ArrowLeft")
            assert page.locator("#density").input_value()=="24"
            page.get_by_role("button",name="Plate A",exact=True).click()
            assert not art.locator("#b-relay").is_visible()
            page.get_by_role("button",name="Plate B",exact=True).click()
            assert not art.locator("#a-relay").is_visible() and art.locator("#b-relay").is_visible()
            page.get_by_role("button",name="Composite",exact=True).click()
            result["direct_drag_keyboard_sliders_and_plate_isolation"]=True
            page.locator("#save").click()
            page.locator("#proof-name").fill("Relay / field proof")
            page.locator("#save-form button.solid").click()
            assert page.locator("#count").inner_text()=="1"
            saved=page.evaluate("JSON.parse(localStorage.getItem('moire-folio-proofs-v1'))[0].recipe")
            page.get_by_role("button", name="PLATE 03 Soft collision").click()
            assert art.locator("#b-eddy").count()==1
            page.reload()
            page.locator("#archive").click()
            page.get_by_role("button", name="Relay / field proof").click()
            assert art.locator("#b-relay").count()==1
            assert abs(int(phase.input_value())-saved["phase"])<=0.5
            assert page.locator("#angle").input_value()==str(saved["angle"])
            page.wait_for_timeout(3600)
            page.screenshot(path=EV/"desktop.png", full_page=True)
            with page.expect_download() as download: page.locator("#export").click()
            export=ROOT/"examples"
            export.mkdir(exist_ok=True)
            filename=export/"lunar-relay.zip"
            download.value.save_as(filename)
            with zipfile.ZipFile(filename) as z:
                assert z.testzip() is None
                assert sorted(z.namelist())==["plate-a.svg","plate-b.svg","recipe.json"]
                recipe=json.loads(z.read("recipe.json"))
                assert recipe["recipe"]==saved
                xml=[ET.fromstring(z.read(f"plate-{c}.svg")) for c in "ab"]
                for plate,letter in zip(xml,"ab"):
                    assert [plate.get(k) for k in ("width","height","viewBox")]==["180mm","110mm","0 0 900 550"]
                    group=plate.find("{*}g")
                    live=art.locator(f"#{letter}-relay")
                    assert group.get("transform")==live.get_attribute("transform")
                    assert group.find("{*}path").get("d")==live.locator("path").get_attribute("d")
                assert xml[0].find("{*}path").attrib==xml[1].find("{*}path").attrib
                assert xml[0].find("{*}g").get("transform")!=xml[1].find("{*}g").get("transform")
                result["export"]={"filename":filename.name,"size":filename.stat().st_size,"crc":True,"path_data_and_transforms_equal_live":True,"same_registration":True,"recipe":saved}
            result["local_reopen"]=True
            mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
            mp=mobile.new_page();mp.goto(url)
            mp.get_by_role("button",name="PLATE 02 Tidal hinge").tap()
            mp.locator("#angle").press("ArrowLeft")
            mp.locator("#phase").press("ArrowRight")
            mp.locator("#art").tap()
            mp.evaluate("scrollTo(0,0)")
            assert mp.locator("#study-title").inner_text()=="Tidal hinge"
            assert mp.evaluate("document.documentElement.scrollWidth===innerWidth")
            mp.screenshot(path=EV/"mobile.png",full_page=True)
            result["mobile_touch_no_overflow"]=True
            assert not errors, errors
            result["page_errors"]=errors
            browser.close()
    finally:
        server.shutdown()
    (EV/"workflow.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
