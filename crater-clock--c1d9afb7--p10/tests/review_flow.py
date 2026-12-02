"""Regression for impact-order comparison and mobile controls, using Pointer and keyboard input."""
import json
import os
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="crater-clock-"))
out.mkdir(parents=True, exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def wait_plate(page, count, compared=False):
    page.wait_for_function("""([count, mode]) => {
      const canvas=document.getElementById('print');
      return canvas.dataset.render?.endsWith('-'+count) && canvas.dataset.comparing===String(mode)
    }""",arg=[count,compared])

def pixels(page):
    return page.locator("#print").evaluate("c=>c.toDataURL()")

def strike(page,x,y,touch=False):
    canvas=page.locator("#print")
    box=canvas.bounding_box()
    where={"x":box["width"]*x,"y":box["height"]*y}
    (canvas.tap if touch else canvas.click)(position=where)

def save_state(page):
    with page.expect_download() as result:
        page.locator("#save").click()
    return json.loads(result.value.path().read_text())

with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1440,"height":1000})
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    wait_plate(page,167)
    page.get_by_role("button",name="Broad",exact=True).click()
    strike(page,.550,.465);wait_plate(page,168)
    first_pixels=pixels(page)
    page.mouse.move(1,1)
    page.screenshot(path=out/"first-impact.png")
    strike(page,.585,.484);wait_plate(page,169)
    page.mouse.move(1,1)
    latest_pixels=pixels(page)
    assert latest_pixels!=first_pixels
    assert page.locator("#lastMarker").is_visible()
    page.screenshot(path=out/"desktop.png",full_page=True)
    page.locator("#compare").click();wait_plate(page,169,True)
    assert pixels(page)==first_pixels
    assert len(save_state(page)["impacts"])==169
    page.screenshot(path=out/"compare-before.png")
    page.locator("#compare").click();wait_plate(page,169)
    assert pixels(page)==latest_pixels
    page.locator("#undo").click();wait_plate(page,168)
    assert pixels(page)==first_pixels
    canvas=page.locator("#print")
    canvas.focus();page.keyboard.press("ArrowRight");page.keyboard.press("Shift+ArrowDown")
    assert page.locator("#aimTip").is_visible()
    page.keyboard.press("Enter");wait_plate(page,169)
    assert save_state(page)["impacts"][-1]["x"]>0.5
    page.locator("#keyButton").click()
    assert page.locator("#profilePath").get_attribute("d").count("L")==149
    m=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,reduced_motion="reduce")
    m.goto(url);wait_plate(m,167)
    strike(m,.502,.460,True);wait_plate(m,168)
    assert m.locator("#lastMarker span").inner_text()=="#168"
    rect=m.locator("#azimuth").bounding_box()
    art=m.locator("#print").bounding_box()
    assert rect["y"]+rect["height"]<=844 and art["y"]>=0
    assert m.evaluate("scrollY") == 0
    for frac in [.20,.78]:
        m.touchscreen.tap(rect["x"]+rect["width"]*frac,rect["y"]+rect["height"]/2)
        m.wait_for_function("document.querySelector('#print').dataset.render.split('-')[2]===document.querySelector('#azimuth').value")
        if frac<.5:
            light1=int(m.locator("#azimuth").input_value());view1=pixels(m)
        else:
            light2=int(m.locator("#azimuth").input_value());view2=pixels(m)
    assert abs(light2 - light1)>120 and view1!=view2
    assert m.evaluate("document.documentElement.scrollWidth") == 390
    m.screenshot(path=out/"mobile-viewport.png")
    m.screenshot(path=out/"mobile.png",full_page=True)
    m.locator("#keyButton").tap()
    assert "seed 7319" in m.locator("#keyMeta").inner_text()
    m.screenshot(path=out/"mobile-key.png")
    assert not errors,errors
    report={"engine":browser.version,"latestLabel":"#168","twoOverlappingCount":169,"comparePixelsEqualPrecedingPrint":True,
      "comparePreservedSavedEvents":169,"liftPixelsEqualPrecedingPrint":True,"keyboardShiftAimAndStrike":True,
      "touchAzimuths":[light1,light2],"mobileSliderBottom":round(rect["y"]+rect["height"],2),
      "mobileArtworkTop":round(art["y"],2),"mobileScrollBeforeMovingLight":0,"mobileWidth":390,
      "centreSectionSamples":150,"horizontalOverflow":False,"pageErrors":errors}
    (out/"review-flow.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
    print("Evidence",out)
    browser.close()
    server.shutdown()
