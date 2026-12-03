"""User-facing checks for the desktop bench and the SVG actually downloaded."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from xml.etree import ElementTree as ET
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
review = root / "docs" / "reviews"
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *ignored):
        pass

class PlateServer(QuietHandler):
    def do_GET(self):
        if self.path.startswith("/download-review.svg"):
            data = self.server.sheet.read_bytes()
            self.send_response(200)
            self.send_header("Content-type", "image/svg+xml")
            self.send_header("Content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(PlateServer, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
errors = []
with tempfile.TemporaryDirectory() as temp, sync_playwright() as api:
    temp = Path(temp)
    browser = api.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.locator("#frames [aria-pressed=true]").wait_for()
    def checked():
        return [page.locator(x).inner_text() for x in ("#facet", "#cell", "#degrees", "#eyeValue")]
    def pick(selector, value):
        page.locator(selector).select_option(str(value))
    def slider(selector, value):
        page.locator(selector).fill(str(value))
    print("Start", checked())
    page.locator("#previous").click()
    print("Wrap back", checked())
    page.locator("#next").click()
    print("Wrap ahead", checked())
    for i in (8,12,16):
        pick("#count",i)
        page.locator("#frames [aria-pressed=true]").wait_for()
        slider("#eye",45)
        page.locator("#frames button").nth(i-1).click()
        print("N",i,"+45 observer last selected", checked())
        page.locator("#next").click()
        print("N",i,"+45 observer forward wrap", checked())
        slider("#eye",-45)
        page.locator("#frames button").first.click()
        print("N",i,"-45 observer first selected",checked())
    pick("#count",12)
    slider("#eye",0)
    slider("#angle",14.9)
    print("Just before seam",checked())
    slider("#angle",15)
    print("At seam",checked())
    slider("#angle",15.1)
    print("Just after seam",checked())
    slider("#angle",360-0.1)
    print("End of range",checked())
    pick("#direction",-1)
    pick("#speed",50)
    page.locator("#play").click()
    page.wait_for_timeout(190)
    page.locator("#play").click()
    paused = checked()
    page.wait_for_timeout(160)
    print("Reverse play, pause holds",paused,paused==checked())
    pick("#subject","marks")
    pick("#scene","plain")
    slider("#angle",10)
    slider("#eye",0)
    page.wait_for_timeout(150)
    page.locator(".bench").screenshot(path=review / "visual-bench.png")
    for width in (320,360,390,610,611,630,768,801,1024,1280):
        page.set_viewport_size({"width":width,"height":780})
        print("Layout",width,page.evaluate("""() => {
            const svg = document.getElementById('optics');
            const text = svg.querySelector('text');
            const ctm = text.getScreenCTM();
            const numHeight = Math.hypot(ctm.c,ctm.d)*parseFloat(text.getAttribute('font-size'));
            const s = document.getElementById('angle').getBoundingClientRect();
            const d = document.getElementById('degrees').getBoundingClientRect();
            return {pageWidth:document.documentElement.scrollWidth,numberPx:+numHeight.toFixed(1),sliderWidth:Math.round(s.width), readoutOverlap:Math.max(0,Math.round(s.right-d.left))};
        }"""))
    for n,diameter in ((8,160),(16,100)):
        pick("#count",n)
        pick("#diameter",diameter)
        page.locator("#frames [aria-pressed=true]").wait_for()
        with page.expect_download() as download:
            page.locator("#download").click()
        svg = temp / download.value.suggested_filename
        download.value.save_as(svg)
        doc=ET.parse(svg)
        print("Download",svg.name, doc.getroot().attrib, "labels:",[e.text for e in doc.iter("{http://www.w3.org/2000/svg}text") if e.text and ("core" in e.text.lower() or "band" in e.text.lower())])
        server.sheet = svg
        plate = browser.new_page(viewport={"width":1123,"height":794})
        plate.goto(base + "/download-review.svg")
        if n==8:
            plate.screenshot(path=review / "visual-plate-8x160.png")
        pdf = temp / "plate.pdf"
        plate.pdf(path=pdf,format="A4",landscape=True,scale=1, margin={s:"0" for s in ("top","left","right","bottom")})
        meta = subprocess.check_output(["pdfinfo",str(pdf)],text=True)
        print("A4 PDF",[x for x in meta.splitlines() if x.startswith(("Pages:", "Page size:"))])
        if n==8:
            import fitz
            verified=fitz.open(pdf)
            for i,p in enumerate(verified):
                for item in p.get_drawings():
                    if len(item["items"])==3:
                        seg=item["items"][1]
                        if seg[0]=="l" and abs(seg[1].y-seg[2].y)<.1 and abs(abs(seg[1].x-seg[2].x)-141.7)<2:
                            print("Calibration section in zero-margin PDF",round(abs(seg[1].x-seg[2].x)*25.4/72,3),"mm")
        plate.close()
    print("JS errors",errors)
    browser.close()
server.shutdown()
