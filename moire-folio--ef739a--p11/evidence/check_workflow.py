"""Exercise the public controls in headless Chromium and inspect actual downloads."""
import hashlib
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
            name=page.locator("#proof-name")
            name.fill("   ")
            page.locator("#save-form button.solid").click()
            assert page.locator("#name-error").is_visible()
            assert not name.evaluate("(e) => e.checkValidity()")
            assert "visible character" in name.evaluate("(e) => e.validationMessage")
            assert page.locator("#count").inner_text()=="0"
            name.fill("Relay / field proof")
            assert name.evaluate("(e) => e.checkValidity()")
            result["whitespace_name_rejected_then_corrected"]=True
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
            mp.locator("#zoom").tap()
            assert mp.locator("#art svg").get_attribute("viewBox")=="225 137.5 450 275"
            mp.screenshot(path=EV/"mobile-detail.png",full_page=True)
            mp.locator("#zoom").tap()
            assert mp.locator("#art svg").get_attribute("viewBox")=="0 0 900 550"
            result["mobile_detail_doubles_scale"]=True
            other=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--disable-dev-shm-usage"])
            reader=other.new_page(reduced_motion="reduce",accept_downloads=True,viewport={"width":800,"height":780})
            reader.goto(url)
            reader.on("pageerror",lambda exc: errors.append(str(exc)))
            assert reader.locator("#count").inner_text()=="0"
            reader.locator("#archive").click()
            baseline=reader.locator("#art").inner_html()
            chooser=reader.locator("#import-file")
            broken_zip=filename.read_bytes()[:-9]
            damaged=bytearray(filename.read_bytes())
            offset=damaged.find(b'moire-folio/1')
            assert offset>0
            damaged[offset]^=1
            invalid_files=[
                ("syntax.json",b'{',"could not be read"),
                ("version.json",json.dumps({**recipe,"format":"future/2"}).encode(),"version 1"),
                ("settings.json",json.dumps({**recipe,"recipe":{**saved,"density":24.5}}).encode(),"invalid plate setting"),
                ("bounds.json",json.dumps({**recipe,"recipe":{**saved,"phase":400}}).encode(),"invalid plate setting"),
                ("paper.json",json.dumps({**recipe,"width_mm":0}).encode(),"paper differs"),
                ("partial.zip",broken_zip,"ZIP is incomplete"),
                ("altered.zip",bytes(damaged),"original Moiré Folio ZIP"),
            ]
            for raw_name,content,expect in invalid_files:
                chooser.set_input_files({"name":raw_name,"mimeType":"application/octet-stream","buffer":content})
                reader.wait_for_function("(s)=>document.querySelector('#import-error').textContent.includes(s)",arg=expect)
                assert reader.locator("#archive-dialog").is_visible()
                assert reader.locator("#art").inner_html()==baseline
            result["invalid_imports_preserved_art"]=[i[0] for i in invalid_files]
            checks=[]
            def import_and_export(file_input,expected,expected_hashes):
                chooser.set_input_files(file_input)
                reader.locator("#archive-dialog").wait_for(state="hidden")
                assert reader.get_by_role("button",name="Play motion").is_visible()
                assert reader.locator("#count").inner_text()=="0"
                with reader.expect_download() as reopened: reader.locator("#export").click()
                with zipfile.ZipFile(reopened.value.path()) as archive:
                    assert archive.testzip() is None
                    assert json.loads(archive.read("recipe.json"))==expected
                    hashes={a:hashlib.sha256(archive.read(a)).hexdigest() for a in expected_hashes}
                    assert hashes==expected_hashes
                return {"phase":expected["recipe"]["phase"],"sha256":hashes}
            with zipfile.ZipFile(filename) as z:
                hashes={a:hashlib.sha256(z.read(a)).hexdigest() for a in ("plate-a.svg","plate-b.svg")}
            checks.append(import_and_export(filename,recipe,hashes))
            assert not saved["phase"].is_integer()
            reader.locator("#archive").click()
            v1=json.loads((EV/"v1-compatibility.json").read_text())
            legacy=v1["from_v1_export"]
            checks.append(import_and_export({"name":"recipe.json","mimeType":"application/json","buffer":json.dumps(legacy).encode()},legacy,v1["svg_sha256"]))
            reader.locator("#angle").press("ArrowRight")
            assert reader.locator("#angle").input_value()==str(legacy["recipe"]["angle"]+1)
            result["separate_browser_process_import_zip_and_legacy_JSON"]=checks
            other.close()
            assert not errors, errors
            result["page_errors"]=errors
            browser.close()
    finally:
        server.shutdown()
    (EV/"workflow.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
