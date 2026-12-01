"""Use an installed Playwright and system Chromium; no server setup or internet."""
import functools
import http.server
import json
import os
import shutil
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % server.server_port
    log = []
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width":1440,"height":900}, device_scale_factor=1)
        errors=[]
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(EVIDENCE/"desktop.png"),full_page=True)
        page.locator("#play").click()
        page.locator("#seed").fill("89123")
        page.wait_for_function("Number(document.querySelector('#frame').value) === 1")
        page.locator("#play").click()
        assert page.locator("#seed").input_value()=="89123" and page.locator("#apply").is_visible()
        assert page.locator("#playlabel").inner_text()=="Play"
        page.locator("#frame").focus()
        page.keyboard.press("End")
        assert page.locator("#counter").inner_text()=="7 of 7 events"
        page.get_by_role("button", name="Edit event 4, Downthrow fault").click()
        page.locator("#direction").select_option("-1")
        page.locator("#earlier").click()
        assert page.locator("#editnum").inner_text().lower()=="event 03 / fault"
        page.get_by_role("button",name="Done").click()
        page.locator('[data-add="deposit"]').click()
        page.locator("#material").select_option("ash")
        page.locator("#amount").focus()
        page.keyboard.press("End");page.keyboard.press("Escape")
        assert page.locator("#total").inner_text()=="8 events"
        page.locator("#seed").fill("963")
        page.locator("#apply").click()
        with page.expect_download() as download:
            page.locator("#save").click()
        recipe_path=Path(temp)/"recipe.json"
        download.value.save_as(recipe_path)
        recipe=json.loads(recipe_path.read_text())
        assert recipe["seed"]==963 and recipe["events"][2]["amount"]<0
        assert recipe["events"][-1]["material"]=="ash" and recipe["events"][-1]["amount"]==100
        page.reload()
        assert page.locator("#seed").input_value()=="963" and page.locator("#total").inner_text()=="8 events"
        page.locator("#shuffle").click()
        page.locator("#file").set_input_files(str(recipe_path))
        page.wait_for_function("Number(document.querySelector('#seed').value) === 963")
        invalid=json.loads(recipe_path.read_text())
        invalid["events"][0]["material"]=["shale"]
        before=page.locator("#print").inner_html()
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(invalid).encode()})
        page.wait_for_selector("#status.error")
        assert "Unknown material" in page.locator("#status").inner_text()
        assert page.locator("#seed").input_value()=="963" and before==page.locator("#print").inner_html()
        page.locator("#frame").focus()
        page.keyboard.press("Home");page.keyboard.press("ArrowRight")
        with page.expect_download() as download:
            page.locator("#export").click()
        vector=Path(temp)/"print.svg";download.value.save_as(vector)
        assert vector.read_text()==page.evaluate("Strata.print(JSON.parse(localStorage.getItem('strata-press-session-v1')).recipe,1)")
        # Rasterize exactly the live preview and standalone SVG at the same intrinsic dimensions.
        context=browser.new_context(viewport={"width":960,"height":502},device_scale_factor=1)
        canvas=context.new_page()
        page.add_style_tag(content="#print{position:fixed!important;left:0;top:0;width:960px!important;height:502px!important;z-index:99;box-shadow:none!important}")
        actual=Path(temp)/"preview.png";page.locator("#print > svg").screenshot(path=str(actual))
        def render_svg(source,name):
            canvas.set_content("<style>*{margin:0}svg{display:block}</style>"+source)
            f=Path(temp)/name; canvas.screenshot(path=str(f)); return Image.open(f).convert("RGB")
        assert ImageChops.difference(Image.open(actual).convert("RGB"),render_svg(vector.read_text(),"export.png")).getbbox() is None
        log.append("Chromium "+browser.version+" desktop 1440×900: seed draft retained across playback ticks, replay/pause, scrub, reverse and reorder a fault, append/edit deposit, seed, save, reload, restore JSON, array-valued material rejected; existing plate unchanged, exported scrubbed frame 1; SVG bytes exact and pixel difference zero at 960×502.")
        mobile=browser.new_context(viewport={"width":390,"height":844}, device_scale_factor=1,is_mobile=True,has_touch=True, reduced_motion="reduce")
        p=mobile.new_page();p.goto(url);p.evaluate("document.fonts.ready")
        p.screenshot(path=str(EVIDENCE/"mobile.png"),full_page=True)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        p.locator("#inspect").tap()
        p.wait_for_function("document.querySelector('#magnified').naturalWidth===960")
        p.locator("#double").tap()
        assert p.locator("#magnified").evaluate("e=>e.getBoundingClientRect().width")==1920
        p.locator("#viewscroll").evaluate("e=>{e.scrollLeft=330;e.scrollTop=190}")
        p.screenshot(path=str(EVIDENCE/"mobile-detail.png"))
        assert p.locator("#viewscroll").evaluate("e=>e.scrollLeft")>300
        p.locator("#fit").tap()
        assert p.locator("#magnified").evaluate("e=>e.width")<390
        p.locator("#viewclose").tap()
        p.get_by_role("button",name="Edit event 1, Blue shale").tap()
        assert p.locator("#earlier").is_disabled()
        p.get_by_role("button",name="Remove event").tap()
        assert p.locator("#total").inner_text()=="6 events"
        p.locator('[data-add="erosion"]').tap()
        p.locator("#position").fill("90");p.get_by_role("button",name="Done").tap()
        assert p.locator("#total").inner_text()=="7 events"
        with p.expect_download() as dl:
            p.locator("#save").tap()
        mobile_recipe=Path(temp)/"mobile.json";dl.value.save_as(mobile_recipe)
        p.locator("#shuffle").tap()
        p.locator("#file").set_input_files(str(mobile_recipe))
        p.wait_for_function("Number(document.querySelector('#seed').value)===417")
        p.reload();assert p.locator(".event-name").last.inner_text()=="Channel erosion"
        with p.expect_download() as dl:
            p.locator("#export").tap()
        mobile_svg=Path(temp)/"mobile.svg";dl.value.save_as(mobile_svg)
        assert mobile_svg.read_text()==p.evaluate("Strata.print(JSON.parse(localStorage.getItem('strata-press-session-v1')).recipe)")
        # Compare browser-rendered output at a genuine small-screen image size.
        p.add_style_tag(content="#print{position:fixed!important;left:0;top:0;width:360px!important;z-index:99;box-shadow:none!important}")
        p.wait_for_timeout(550)  # Let the native touch acknowledgement from Export fade.
        mobile_live=Path(temp)/"mobile-live.png";p.locator("#print > svg").screenshot(path=str(mobile_live))
        standalone=mobile.new_page();standalone.set_content("<meta name='viewport' content='width=device-width,initial-scale=1'><style>*{margin:0}body{background:#faf8f2}#sheet{position:fixed;left:0;top:0;width:360px;z-index:99}#sheet>svg{display:block;width:100%;height:auto}</style><div id=sheet>"+mobile_svg.read_text()+"</div>")
        mobile_export=Path(temp)/"mobile-export.png";standalone.locator("#sheet>svg").screenshot(path=str(mobile_export))
        # Height is 188.25 CSS pixels. The screenshot's last device row falls beyond the artwork.
        box=(0,0,360,188)
        mobile_diff=ImageChops.difference(Image.open(mobile_live).convert("RGB").crop(box),Image.open(mobile_export).convert("RGB").crop(box))
        assert mobile_diff.getbbox() is None,mobile_diff.getbbox()
        log.append("Mobile exported print source exact and pixel difference zero at 360px; full recipe saved, reopened and reloaded. Print detail at 200% pans and refits. Legacy recipe eight-stage SHA-256 is tested by model suite.")
        log.append("Touch Chromium 390×844, reduced motion: full-page screenshot, no horizontal overflow, first-event boundary, delete, add erosion and edit position. Zero desktop runtime errors: "+str(errors))
        assert not errors
        browser.close()
    server.shutdown()
    print("\n".join(log))
if __name__=="__main__":
    run()
