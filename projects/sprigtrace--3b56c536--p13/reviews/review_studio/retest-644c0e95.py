from pathlib import Path
import hashlib,json,subprocess,sys,threading,xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
raw=Path("/workspace/scratch/reviews/P13/review_studio")
previous=Path("/tmp/reviewstudio-34ba124d/projects/sprigtrace--3b56c536--p13/examples")
def geometry(path):
    doc=ET.parse(path).getroot()
    segments=[dict(e.attrib) for e in doc.iter() if e.tag.endswith("polyline")]
    return doc.get("viewBox"),segments
def compile_query(*args):
    data=subprocess.check_output([sys.executable,"-B","sprigtrace.py","examples/fen-plume.sprig","-d","4",*map(str,args)])
    return json.loads(data)
for f in sorted(Path("examples").glob("*.svg")):
    geo=geometry(f)
    assert geo==geometry(previous/f.name)
    print("identical viewBox and serialized polyline attributes",f.name,len(geo[1]),hashlib.sha256(json.dumps(geo,sort_keys=True).encode()).hexdigest())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(("127.0.0.1",0), Quiet) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    print("Chromium",browser.version)
    for width,height in ((320,640),(390,844)):
        ctx=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=2,has_touch=True,is_mobile=True)
        page=ctx.new_page()
        unexpected=[]
        page.on("request",lambda req: unexpected.append(req.url) if not req.url.startswith(f"http://127.0.0.1:{server.server_port}/") else None)
        page.goto(f"http://127.0.0.1:{server.server_port}/examples/fen-plume.svg")
        page.wait_for_selector("svg[data-picker-ready]")
        svg=page.locator("svg")
        # Independently map the midpoint of the selected serialized line using artboard dimensions.
        a=geometry(Path("examples/fen-plume.svg"))[1][127]
        ax,ay,bx,by=map(float,a["points"].replace(","," ").split())
        rect=svg.bounding_box()
        tx=rect["x"]+(ax+bx)/2/800*rect["width"]
        ty=rect["y"]+(ay+by)/2/700*rect["height"]
        page.touchscreen.tap(tx,ty)
        readout=page.locator("#pick-readout")
        read=readout.text_content()
        arg,x,y=read.split()
        assert arg=="--at"
        got=compile_query(arg,x,y)
        expected=compile_query("--stroke",128)
        assert got["selection"]==expected["selection"]
        screen=page.evaluate("""()=>{let plate=document.documentElement, label=document.querySelector('#pick-readout'),stats=document.querySelector('#ink-stats'),r=label.getBoundingClientRect(),b=plate.getBoundingClientRect(),vp=visualViewport,ctm=label.getScreenCTM();return {screen:screen.width,inner:innerWidth,visual:vp.width,scale:vp.scale,touch:navigator.maxTouchPoints,width:b.width,visibleArt:b.width*vp.scale,labelLeft:r.left,labelRight:r.right,labelTop:r.top,statsBottom:stats.getBoundingClientRect().bottom,fontUser:getComputedStyle(label).fontSize,fontScreen:parseFloat(getComputedStyle(label).fontSize)*Math.hypot(ctm.a,ctm.b)*vp.scale}}""")
        assert screen["touch"]>0 and screen["inner"]==width and abs(screen["visibleArt"]-width)<1
        assert screen["fontScreen"]>=15 and screen["labelLeft"]>0 and screen["labelRight"]<width and screen["labelTop"]>screen["statsBottom"]
        assert not unexpected
        print("width",width,json.dumps(screen),"readout",read,"hit",got["hit"]["selected"],"ancestry",[(h["line"],h["column"]) for h in got["selection"]["ancestry"]])
        page.screenshot(path=raw/f"retest-644c0e95-{width}.png",scale="css")
        ctx.close()
    browser.close();server.shutdown()
