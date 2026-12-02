"""Exercise the offline entry point including input, pointer, export and actual PDF geometry."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
import argparse
import json
import math
import re
from datetime import datetime
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
out = parser.parse_args().out.resolve()
out.mkdir(parents=True,exist_ok=True)
log = {"events": {}}
class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

host=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietServer,directory=ROOT))
Thread(target=host.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{host.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
    errors = []
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(url)
    page.wait_for_selector("#lst:not(:empty)")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=out/"desktop.png")
    event=log["events"]
    event["default"] = page.locator("#hemi").inner_text()+" / "+page.locator("#count").inner_text()
    start=page.locator("#utc").input_value()
    page.locator("#wheel").focus()
    page.keyboard.press("ArrowRight")
    after=page.locator("#utc").input_value()
    assert (datetime.fromisoformat(after)-datetime.fromisoformat(start)).total_seconds()==600
    event["keyboardUTC"]=[start,after]
    page.select_option("#station","cape")
    page.select_option("#target","Acrux")
    page.click("#transit")
    residual=page.evaluate("Sky.angleHours(state.lst-state.stars.find(s=>s.name===state.target).ra)*3600")
    assert abs(residual)<.51
    event["southTransit"]={"utc":page.locator("#utc").input_value(),"hourAngleSeconds":residual,"altitude":page.locator("#alt").inner_text()}
    rect=page.locator("#wheel").bounding_box()
    x,y=rect["x"]+rect["width"]/2,rect["y"]+rect["height"]/2
    r=rect["width"]*.35
    before=page.locator("#utc").input_value()
    page.mouse.move(x,y-r);page.mouse.down()
    for t in range(1,11):
        a=math.pi*t/20
        page.mouse.move(x+r*math.sin(a),y-r*math.cos(a))
    page.mouse.up()
    dragged=page.locator("#utc").input_value()
    elapsed=(datetime.fromisoformat(dragged)-datetime.fromisoformat(before)).total_seconds()
    assert abs(elapsed-21600/1.00273790935)<1
    event["southQuarterDragSeconds"]=elapsed
    page.fill("#lat","0")
    assert page.locator("#save").is_disabled() and page.locator("#error").is_visible()
    event["badLatitude"]=page.locator("#error").inner_text()
    page.select_option("#station","tokyo")
    page.fill("#lon","181")
    assert page.locator("#print").is_disabled()
    event["badLongitude"]=page.locator("#error").inner_text()
    page.select_option("#station","cape")
    page.fill("#utc","2026-04-15T22:00")
    page.click("#transit")
    page.screenshot(path=out/"cape-transit.png")
    with page.expect_download() as download:
        page.click("#save")
    download.value.save_as(out/"cape-print.html")
    with page.expect_popup() as popup:
        page.click("#print")
    popup.value.wait_for_load_state()
    assert popup.value.locator("svg").count()==2
    popup.value.close()
    export=browser.new_page()
    export.set_content((out/"cape-print.html").read_text())
    pivots=export.locator("g[data-pivot]").evaluate_all("(groups)=>groups.map(g=>[g.dataset.pivot,g.dataset.unitMm])")
    assert pivots==[["105,137","0.295"]]*2
    export.pdf(path=out/"cape-print.pdf",prefer_css_page_size=True,print_background=True)
    pdf=fitz.open(out/"cape-print.pdf")
    assert len(pdf)==2
    measurements=[]
    for p in pdf:
        # Use actual PDF vector strokes, not source metadata, to find registration marks.
        target=(105*72/25.4,137*72/25.4)
        crosses=[];bars=[]
        for path in p.get_drawings():
            for item in path["items"]:
                if item[0]!="l": continue
                a,b=item[1],item[2]
                mx,my=(a.x+b.x)/2,(a.y+b.y)/2
                if abs(mx-target[0])<1 and abs(my-target[1])<1 and abs(math.dist(a,b)-2.95*72/25.4)<.2:
                    crosses.append((mx,my))
                if abs(my-268.5*72/25.4)<1 and abs(math.dist(a,b)-50*72/25.4)<1:
                    bars.append(math.dist(a,b)*25.4/72)
        assert len(crosses)>=2 and len(bars)==1,(crosses,bars)
        measurements.append({"widthMm":p.rect.width*25.4/72,"heightMm":p.rect.height*25.4/72,"pivotMm":[v*25.4/72 for v in crosses[0]],"calibrationBarMm":bars[0]})
    offset=math.dist(measurements[0]["pivotMm"],measurements[1]["pivotMm"])
    assert offset<.02 and all(abs(m["calibrationBarMm"]-50)<.1 for m in measurements)
    event["pdf"]={"pages":measurements,"pivotOffsetMm":offset}
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(url)
    mobile.evaluate("document.fonts.ready")
    assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
    mobile.screenshot(path=out/"mobile.png")
    mobile.locator("#station").scroll_into_view_if_needed()
    mobile.select_option("#station","sydney")
    mobile.select_option("#target","Canopus")
    mobile.tap("#transit")
    mobile.locator(".controls").scroll_into_view_if_needed()
    mobile.screenshot(path=out/"mobile-controls.png")
    event["mobileTouchTransit"]=mobile.locator("#alt").inner_text()
    assert not errors,errors
    log["browser"]=browser.version
    browser.close()
host.shutdown()
(out/"browser.json").write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(log,ensure_ascii=False,indent=2))
