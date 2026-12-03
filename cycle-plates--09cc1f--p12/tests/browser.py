"""Desktop Chromium with Playwright and Pillow. --record refreshes the bundled artifacts."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
import argparse, base64, io, json, math, shutil, tempfile, zipfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--record",action="store_true")
args = parser.parse_args()
scratch = tempfile.TemporaryDirectory()
out = ROOT/"evidence" if args.record else Path(scratch.name)
out.mkdir(exist_ok=True)
samples = ROOT/"samples" if args.record else out/"samples"
samples.mkdir(exist_ok=True)
def download(page, selector, target):
    with page.expect_download() as event: page.locator(selector).click()
    event.value.save_as(str(target))
    return target
def save(page, target):
    return json.loads(download(page,"#save",target).read_text())
def field(page, id, val):
    page.locator("#"+id).fill(str(val))
def confirm(page):
    page.locator("#confirm").click()
    assert not page.locator("#dialog").is_visible(), page.locator("#error").inner_text()
def add_band(page,start,end,hold,direction,phase):
    page.locator("#addBand").click()
    for id,value in [("bs",start),("be",end),("bh",hold),("bp",phase)]: field(page,id,value)
    page.select_option("#bd",str(direction))
    confirm(page)
def frame_rgb(model,t):
    colors=[bytes.fromhex(c[1:])+bytes([255]) for c in model["palette"]]
    remap=colors.copy()
    for b in model["bands"]:
        lo, hi = b["start"],b["end"]
        n=hi-lo+1
        for j in range(n):
            pos=(j+b["phase"]+b["dir"]*(t//b["hold"])*b["step"])%n
            remap[lo+j]=colors[lo+pos]
    return b"".join(remap[p] for p in model["pixels"])
def verify_export(page,dest,model,start=0,count=None):
    page.locator("#export").click()
    if count is not None:
        assert page.locator("#mode").input_value()=="clip" and "超过" in page.locator("#fields").inner_text()
        field(page,"start",start); field(page,"count",count)
    download(page,"#confirm",dest)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        im=Image.open(io.BytesIO(z.read("frames.png"))).convert("RGBA")
        m=json.loads(z.read("timing.json"))
    assert m["completeLoop"]==(count is None) and m["start"]==start
    periods=[]
    for b in model["bands"]:
        n=b["end"]-b["start"]+1
        periods.append(1 if b["step"]%n==0 else b["hold"]*n//math.gcd(n,b["step"]))
    assert m["period"]==math.lcm(*periods) and m["count"]==(count or m["period"])
    for i,f in enumerate(m["frames"]):
        assert f["tick"]==start+i and f["durationMs"]==model["frameMs"]
        got=im.crop((f["x"],f["y"],f["x"]+f["w"],f["y"]+f["h"])).tobytes()
        assert got==frame_rgb(model,f["tick"])
        data=page.locator("#frame").evaluate("""(r,t)=>{r.value=t;r.dispatchEvent(new Event('input'));return document.getElementById('canvas').toDataURL();}""",f["tick"])
        preview=Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGBA")
        assert preview.tobytes()==got
    return len(m["frames"])
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1366,"height":940},reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html"); page.locator("#film button").first.wait_for()
    page.screenshot(path=str(out/"desktop.png"),full_page=True)
    coast=save(page,samples/"coast.cycle.json")
    assert coast["title"]=="落照岬灯"
    coast_n=verify_export(page,samples/"coast-frames.zip",coast)
    page.locator("#new").click();page.select_option("#scene","arcade");confirm(page)
    night=save(page,samples/"night.cycle.json")
    night_n=verify_export(page,samples/"night-frames.zip",night)
    page.locator("#play").click()
    page.wait_for_function("document.getElementById('frame').value!=='47'")
    page.wait_for_timeout(250);page.locator("#play").click()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(out/"mobile.png"),full_page=True)
    page.locator("#bands button").first.click();page.screenshot(path=str(out/"mobile-band.png"));page.locator("#cancel").click()
    page.set_viewport_size({"width":1280,"height":800})
    page.locator("#new").click();field(page,"name","三带手绘");field(page,"nw",16);field(page,"nh",12);confirm(page)
    for b in [(1,3,1,1,0),(4,7,2,-1,1),(8,12,3,1,2)]:add_band(page,*b)
    r=page.locator("#canvas").bounding_box()
    def pos(x,y):return (r["x"]+(x+.5)/16*r["width"],r["y"]+(y+.5)/12*r["height"])
    for i,y in [(1,3),(4,5),(8,7)]:
        page.locator("#palette button").nth(i).click()
        page.mouse.move(*pos(2,y));page.mouse.down();page.mouse.move(*pos(12,y),steps=5);page.mouse.up()
    original=save(page,out/"drawn.cycle.json")
    for y,idx in [(3,1),(5,4),(7,8)]:assert original["pixels"][y*16+2:y*16+13]==[idx]*11
    page.locator("#fill").click();page.mouse.click(*pos(0,0));page.locator("#undo").click()
    assert save(page,out/"drawn.cycle.json")==original
    page.locator("#addColor").click();page.locator("#brush").click();page.mouse.click(*pos(14,10))
    dup=save(page,out/"drawn.cycle.json")
    assert dup["pixels"][10*16+14]==28 and dup["palette"][28]==dup["palette"][8]
    page.locator("#pick").click();page.mouse.click(*pos(3,7));assert page.locator("#toolstatus").inner_text().endswith("08")
    page.locator("#file").set_input_files(out/"drawn.cycle.json")
    page.wait_for_function("document.getElementById('status').textContent.includes('工程已打开')")
    assert save(page,out/"drawn.cycle.json")==dup
    page.reload();assert save(page,out/"drawn.cycle.json")==dup
    page.locator("#bands button").nth(1).click();field(page,"bh",3);confirm(page)
    updated=save(page,out/"drawn.cycle.json");small=verify_export(page,out/"drawn-frames.zip",updated)
    page.locator("#bands button").nth(0).click();field(page,"be",5);page.locator("#confirm").click()
    assert "同一索引" in page.locator("#error").inner_text()
    page.locator("#cancel").click()
    page.locator("#bands button").nth(0).click();field(page,"bh",23);confirm(page)
    longmodel=save(page,out/"long.cycle.json");clipped=verify_export(page,out/"clip.zip",longmodel,19,7)
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{}'})
    page.wait_for_function("document.getElementById('status').textContent.includes('无法打开')")
    assert save(page,out/"long.cycle.json")==longmodel and not errors, errors
    print(f"Chromium {browser.version}: original scenes {coast_n}+{night_n} frames; hand-painted {small} full + {clipped} partial. All PNG frames match independently computed RGBA and actual browser preview. Reopened; duplicate index retained; overlap and invalid import rejected. 390px overflow 0.")
    browser.close()
