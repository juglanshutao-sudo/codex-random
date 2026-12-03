"""Exercise production DOM, file downloads and touch input. Paths are project-relative."""
import argparse
import hashlib
import io
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server=ThreadingHTTPServer(("127.0.0.1", 3710),partial(QuietFiles,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
URL="http://127.0.0.1:3710/index.html"
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=ROOT / "evidence" / "current")
args = parser.parse_args()
OUT = args.output.resolve()
OUT.mkdir(parents=True, exist_ok=True)

def ready(page):
    page.wait_for_function("document.querySelector('#art').dataset.ready === 'true'", timeout=30000)

def image_hash(page):
    return page.locator("#art").evaluate("c => c.toDataURL()")

def download(page, button):
    with page.expect_download(timeout=60000) as pending:
        page.locator(button).click()
    return Path(pending.value.path()).read_bytes()

def summary_png(data):
    image = Image.open(io.BytesIO(data))
    assert image.size == (1350, 900)
    return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()

def place(page,rx,ry):
    b = page.locator("#art").bounding_box()
    return (b["x"]+rx*b["width"], b["y"]+ry*b["height"])

with sync_playwright() as p:
    executable = os.environ.get("CHROMIUM", "/usr/bin/chromium")
    browser = p.chromium.launch(executable_path=executable, args=["--no-sandbox"])
    desktop=browser.new_context(viewport={"width":1360,"height":960},device_scale_factor=1,accept_downloads=True)
    page=desktop.new_page()
    errors=[]
    page.on("pageerror", lambda error:errors.append(str(error)))
    page.goto(URL)
    ready(page)
    assert page.locator("#stepCount").inner_text()=="24 / 24"
    page.locator("#file").set_input_files(ROOT/"evidence"/"tide.ink.json")
    ready(page)
    assert page.locator("#stepCount").inner_text()=="24 / 24"
    sample=download(page,"#save")
    sample_png=download(page,"#print")
    (OUT/"tide.ink.json").write_bytes(sample)
    (OUT/"tide.png").write_bytes(sample_png)
    page.get_by_role("button",name="朱砂",exact=True).click()
    page.mouse.click(*place(page,.57,.42));ready(page)
    page.locator("#comb").click()
    page.mouse.move(*place(page,.55,.5));page.mouse.down();page.mouse.move(*place(page,.62,.64),steps=4)
    page.screenshot(path=OUT/"desktop.png")
    page.mouse.up();ready(page)
    page.locator("#title").fill("工序复验")
    page.locator("#title").press("Enter")
    assert page.locator("#title").evaluate("el => document.activeElement!==el")
    ready(page)
    finished=image_hash(page)
    exported=download(page,"#save")
    assert len(json.loads(exported)["steps"])==26
    a=summary_png(download(page,"#print"))
    page.reload();ready(page)
    assert image_hash(page)==finished and page.locator("#title").input_value()=="工序复验"
    page.locator("#blank").click();ready(page)
    assert page.locator("#stepCount").inner_text()=="0 / 0"
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"not json"})
    assert "打开失败" in page.locator("#status").inner_text()
    assert page.locator("#stepCount").inner_text()=="0 / 0"
    # Unsupported parameters must leave the current plate untouched too.
    bad=json.loads(exported);bad["steps"][-1]["teeth"]=0
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(bad).encode()})
    assert "参数无效" in page.locator("#status").inner_text()
    page.locator("#file").set_input_files({"name":"sheet.json","mimeType":"application/json","buffer":exported})
    ready(page)
    assert image_hash(page)==finished
    b=summary_png(download(page,"#print"))
    assert a==b
    page.locator("#edit").click();page.locator("#editPitch").fill("111");page.locator("#editPitch").press("Enter");ready(page)
    assert not page.locator("#inspect").is_visible()
    assert json.loads(download(page,"#save"))["steps"][-1]["pitch"]==111
    page.locator("#edit").click();page.locator("#editPitch").fill("99");page.keyboard.press("Escape")
    assert json.loads(download(page,"#save"))["steps"][-1]["pitch"]==111
    assert image_hash(page)!=finished
    page.locator("#undo").click();ready(page);assert image_hash(page)==finished
    page.locator("#redo").click();ready(page);assert image_hash(page)!=finished
    page.locator("#edit").click();page.locator("#earlier").click();ready(page)
    assert page.locator("#stepCount").inner_text()=="25 / 26"
    assert "第 25 / 26 步" in page.locator("#position").inner_text()
    assert "全部 26 步" in page.locator("#saveScope").inner_text() and "当前第 25 步" in page.locator("#printScope").inner_text()
    page.screenshot(path=OUT/"history.png",full_page=True)
    page.locator("#edit").click();page.locator("#remove").click();ready(page)
    assert page.locator("#stepCount").inner_text()=="24 / 25"
    page.locator("#end").click()
    page.locator("#comb").click();page.locator("#art").focus()
    page.keyboard.press("Enter");page.keyboard.press("Shift+ArrowRight");page.keyboard.press("Enter");ready(page)
    assert page.locator("#stepCount").inner_text()=="26 / 26"
    mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True)
    phone=mobile.new_page();phone.goto(URL);ready(phone)
    phone.get_by_role("button",name="赭金",exact=True).tap()
    phone.touchscreen.tap(*place(phone,.33,.42));ready(phone)
    assert phone.locator("#stepCount").inner_text()=="25 / 25"
    phone.locator("#comb").tap()
    start=place(phone,.22,.35);end=place(phone,.43,.53)
    cdp=mobile.new_cdp_session(phone)
    def touch(kind,points):cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":[{"x":x,"y":y} for x,y in points]})
    touch("touchStart",[start]);touch("touchMove",[end]);touch("touchEnd",[]);ready(phone)
    assert phone.locator("#stepCount").inner_text()=="26 / 26"
    phone.locator("#drop").tap();phone.wait_for_function("document.querySelector('#drop').getAttribute('aria-pressed') === 'true'");phone.evaluate("window.scrollTo(0,0)")
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.screenshot(path=OUT/"mobile.png",full_page=True)
    assert not errors,errors
    result={"chromium":browser.version,"desktop":[1360,960],"phone":[390,844],"originalSampleSteps":24,"editedReopenedSteps":26,"reopenedPngDimensions":[1350,900],"reopenedPngRgbaSHA256":a,"beforeAfterPngEqual":a==b,"originalSampleRgbaSHA256":summary_png(sample_png),"frozenV1RecipeOpened":True,"editEnterAppliedAndEscapeCancelled":True,"firstTapAfterTouchDrag":True,"historyLabelsMatch":True,"desktopPageErrors":errors,"phoneTouchDropAndComb":True,"invalidJsonAndInvalidTeethRejected":True}
    (OUT/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    browser.close()
