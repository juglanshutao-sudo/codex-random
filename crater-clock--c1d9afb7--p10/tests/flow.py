"""Exercise real UI and downloads. Run from any directory, with Playwright + Chromium + Pillow."""
import hashlib
import json
import os
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import sys
import tempfile
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="crater-clock-"))
out.mkdir(parents=True, exist_ok=True)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def ready(page):
    page.wait_for_function("""() => {
      const s = JSON.parse(localStorage.getItem('lithic-crater-clock-v1'));
      if (!s) return false;
      const p = s.cache[s.active];
      return document.querySelector('#print').dataset.render === [p.seed,p.age,p.azimuth,p.impacts.length].join('-');
    }""")
def download(page, button, name):
    with page.expect_download() as result:
        page.locator(button).click()
    path = out / name
    result.value.save_as(path)
    return path

server = ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url = "http://127.0.0.1:"+str(server.server_port)+"/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
    context = browser.new_context(viewport={"width":1440,"height":1000}, device_scale_factor=1)
    page = context.new_page()
    errors = []
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(url)
    ready(page)
    initial = page.locator("#print").get_attribute("data-render")
    page.get_by_role("button",name="Broad",exact=True).click()
    canvas = page.locator("#print")
    box = canvas.bounding_box()
    canvas.click(position={"x":box["width"]*.615,"y":box["height"]*.48})
    page.locator("#age").focus()
    page.keyboard.press("ArrowRight")
    page.locator("#azimuth").focus()
    page.keyboard.press("ArrowLeft")
    page.locator("h1").click()
    ready(page)
    edited = canvas.get_attribute("data-render")
    assert edited == "7319-22-305-168", edited
    page.screenshot(path=out/"desktop.png",full_page=True)
    composition = download(page,"#save","composition.json")
    saved = json.loads(composition.read_text())
    assert len(saved["impacts"]) == 168 and saved["size"] == 3
    art = download(page,"#export","print.png")
    page.locator("#exportType").select_option("height")
    height = download(page,"#export","height.png")
    assert Image.open(art).size == (1200,750)
    img = Image.open(height)
    assert img.size == (680,680) and img.getpixel((0,0))[3] == 0
    page.get_by_role("button",name="Blue Recess").click()
    ready(page)
    assert canvas.get_attribute("data-render").startswith("3821")
    page.locator("#file").set_input_files(composition)
    ready(page)
    assert canvas.get_attribute("data-render") == edited
    page.locator("#exportType").select_option("print")
    replay = download(page,"#export","reopened.png")
    assert digest(replay) == digest(art)
    replay.unlink()
    page.reload()
    ready(page)
    assert canvas.get_attribute("data-render") == edited
    canvas.focus()
    page.keyboard.press("ArrowRight"); page.keyboard.press("Enter"); ready(page)
    assert canvas.get_attribute("data-render").endswith("169")
    page.locator("#undo").click();ready(page)
    assert canvas.get_attribute("data-render") == edited
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"wrong"}'})
    page.wait_for_function("document.getElementById('status').textContent.includes('Could not open')")
    assert canvas.get_attribute("data-render") == edited
    mobile = browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    m=mobile.new_page()
    m.goto(url);ready(m)
    mc=m.locator("#print");box=mc.bounding_box()
    mc.tap(position={"x":box["width"]*.50,"y":box["height"]*.46})
    ready(m);assert mc.get_attribute("data-render").endswith("168")
    assert m.evaluate("document.documentElement.scrollWidth") == 390
    m.screenshot(path=out/"mobile.png",full_page=True)
    m.screenshot(path=out/"mobile-viewport.png")
    assert not errors, errors
    report={"engine":browser.version,"desktop":[1440,1000],"mobile":[390,844],"initial":initial,
      "afterPointerAgeLight":edited,"afterReopened":edited,"keyboardDropAndLift":True,
      "malformedFilePreservesPlate":True,"localReload":True,"touchImpact":True,"horizontalOverflow":False,
      "exportedPrintSHA256":digest(art),"reopenedPrintPixelFileIdentical":True,"heightSHA256":digest(height),"pageErrors":errors}
    (out/"flow.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
    print("Evidence",out)
    browser.close()

server.shutdown()
