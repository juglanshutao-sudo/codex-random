"""Independent final UI run and measurements from PDFs of real user downloads."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from math import hypot, pi
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import hashlib
import shutil
import xml.etree.ElementTree as ET
import fitz
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
out=root/"docs"/"reviews"
class Server(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def do_GET(self):
        if self.path.startswith("/review-plate.svg"):
            data=self.server.plate.read_bytes()
            self.send_response(200);self.send_header("Content-type","image/svg+xml");self.end_headers();self.wfile.write(data)
        else:
            super().do_GET()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Server,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
with TemporaryDirectory() as temp,sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1280,"height":900},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto(base)
    find=page.locator
    val=lambda id:find("#"+id).inner_text()
    slide=lambda id,v:find("#"+id).fill(str(v))
    pick=lambda id,v:find("#"+id).select_option(str(v))
    click=lambda id:find("#"+id).click()
    read=lambda:(val("facet"),val("cell"))
    image_hash=lambda:hashlib.sha256(find("#stage").screenshot()).hexdigest()
    find("#frames [aria-pressed=true]").wait_for()
    click("play");page.wait_for_timeout(210);click("play")
    assert float(find("#angle").input_value())>0
    pick("direction",-1);pick("speed",15);slide("angle",180);click("play");page.wait_for_timeout(190);click("play")
    assert float(find("#angle").input_value())<180
    slide("angle",0)
    pick("subject","marks");pick("scene","plain")
    page.wait_for_timeout(120)
    assert "素纸" in find("#stage").get_attribute("aria-label") and "箭头" in find("#stage").get_attribute("aria-label")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=out/"visual-final-phone.png",full_page=True)
    center=image_hash()
    find("#registration summary").click()
    for n in (8,12,16):
        pick("count",n)
        find("#frames [aria-pressed=true]").wait_for()
        slide("eye",0);slide("angle",0)
        for off in (-75,-49,0,49,75):
            slide("offset",off)
            expected=(n if off==-75 else 2 if off==75 else 1)
            assert read()==("01",str(expected).zfill(2)),(n,off,read())
            if off:
                assert f"{abs(off)*360/n/100:.2f}°" in val("correction")
                assert f"{abs(off)*pi*120/n/100:.2f} mm" in val("correction")
            for az in (-45,45):
                slide("eye",az)
                find("#frames button").nth(n-1).click()
                assert int(val("cell"))==n
                click("next");assert val("cell")=="01"
                click("previous");assert int(val("cell"))==n
            slide("eye",0);slide("angle",0)
    pick("count",12);find("#frames [aria-pressed=true]").wait_for()
    slide("eye",0);slide("angle",0);slide("offset",75)
    page.set_viewport_size({"width":1280,"height":900})
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=out/"visual-final-offset.png",full_page=True)
    click("resetOffset")
    assert read()==("01","01") and find("#offset").input_value()=="0"
    page.set_viewport_size({"width":390,"height":844})
    assert image_hash()==center
    print("45 controlled combinations passed: 3 counts × 5 offsets × centred + two viewing angles; frame wrap and image reset verified.")
    for width in (320,360,390,610,611,768,800,801,1280):
        page.set_viewport_size({"width":width,"height":840})
        data=page.evaluate("""() => ({width:document.documentElement.scrollWidth,legend:parseFloat(getComputedStyle(document.querySelector('.ray-key')).fontSize),observer:+(15*document.querySelector('#optics text').getScreenCTM().a).toFixed(2)})""")
        assert data["width"]==width
        print("Width, legend and schematic eye-label CSS px:",width,data["legend"],data["observer"])
    for n,d in ((8,160),(16,100)):
        pick("count",n);pick("diameter",d)
        for control in ("download","jig"):
            with page.expect_download() as event:click(control)
            svg=Path(temp)/event.value.suggested_filename
            event.value.save_as(svg)
            doc=ET.parse(svg).getroot()
            assert (doc.get("width"),doc.get("height"))==("297mm","210mm")
            text=" ".join(doc.itertext())
            if control=="download":
                assert "粗实线裁外缘" in text and "合成圆环" in text and "反光面朝外" in text
                assert len(doc.findall('.//*[@data-rule="fold"]'))==n-1
                assert len(doc.findall('.//*[@data-rule="cut"]'))==3
                stripGroups=[g for g in doc.findall(".//{*}g") if (g.get("transform") or "").startswith("translate(10 139)")]
                nums=[int(t.text) for t in stripGroups[0].findall("{*}text") if t.text.isnumeric()]
                assert nums==[1]+list(range(n,1,-1))
            else:
                ring=doc.find('.//*[@id="registration-ring"]')
                assert float(ring.get("r"))*2==d
                normals=doc.findall('.//*[@data-guide="normal"]')
                for li in normals:
                    x1,y1,x2,y2=(float(li.get(k)) for k in ("x1","y1","x2","y2"))
                    assert abs(hypot(x2-x1,y2-y1)-d/4)<1e-6
                assert len(normals)==n and "⑤" in text
            server.plate=svg
            plate=browser.new_page(viewport={"width":1123,"height":794})
            plate.goto(base+"/review-plate.svg")
            for margin in (0,10):
                data=plate.pdf(format="A4",landscape=True,scale=1,margin={k:f"{margin}mm" for k in ("top","left","right","bottom")})
                proof=fitz.open(stream=data,filetype="pdf");pp=proof[0]
                measurements=[]
                for path in pp.get_drawings():
                    seg=path["items"]
                    if len(seg)==3 and all(s[0]=="l" for s in seg):
                        a,b=seg[1][1:3]
                        size=abs(a.x-b.x)*25.4/72
                        if 40<size<52 and abs(a.y-b.y)<.01:measurements.append(round(size,3))
                print(svg.name,"margin mm",margin,"pages",len(proof),"gauge mm",measurements)
                if margin==0:
                    assert len(proof)==1 and len(measurements)==1 and abs(measurements[0]-50)<.1
                    if n==8:pp.get_pixmap().save(str(out/f"visual-final-printed-{control}.png"))
            plate.close()
    assert not errors,errors
    print("No runtime errors.")
    browser.close()
server.shutdown()
