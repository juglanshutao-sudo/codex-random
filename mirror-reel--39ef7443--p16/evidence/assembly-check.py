"""Run ordinary browser controls, parse downloaded SVGs and measure their printed A4 PDFs."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from math import cos, hypot, pi
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import shutil
import fitz
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence"
namespace = {"s": "http://www.w3.org/2000/svg"}

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/proof.svg":
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.end_headers()
            self.wfile.write(self.server.proof)
            return
        super().do_GET()

def test_print(page, svg, category, n, diameter):
    doc = ET.fromstring(svg)
    assert (doc.get("width"), doc.get("height")) == ("297mm", "210mm")
    if category == "jig":
        ring = doc.find(".//*[@id='registration-ring']")
        assert abs(float(ring.get("r")) * 2 - diameter) < .001
        vertices = doc.find(".//*[@id='registration-core']").get("points").split()
        assert len(vertices) == n
        for pair in vertices:
            x, y = map(float, pair.split(","))
            assert abs(hypot(x - 98, y - 107) * cos(pi / n) - diameter / 4) < .001
        for mark in ("normal", "band-centre", "mirror-centre"):
            assert len(doc.findall(f".//*[@data-guide='{mark}']")) == n
    else:
        for rule, total in (("cell", n-2), ("cut", 3), ("fold", n-1), ("join", 3)):
            assert len(doc.findall(f".//*[@data-rule='{rule}']")) == total
        assert "右端粘舌搭在第 1 格背面" in "".join(doc.itertext())
    server.proof = svg
    page.goto(base + "/proof.svg")
    # All detached-sheet text must have a painted bounding box on the paper.
    bounds = page.evaluate("""() => Array.from(document.querySelectorAll('text')).map(e=>{
      const b=e.getBBox(), m=e.getCTM(), root=e.ownerSVGElement.getCTM().inverse();
      return [[b.x,b.y],[b.x+b.width,b.y+b.height]].map(([x,y])=>
        new DOMPoint(x,y).matrixTransform(m).matrixTransform(root)).map(p=>[p.x,p.y]);})""")
    assert all(0 <= x <= 297.1 and 0 <= y <= 210.1 for box in bounds for x, y in box)
    pdf = page.pdf(format="A4", landscape=True, scale=1, margin={x:"0" for x in ("left","right","top","bottom")})
    with fitz.open(stream=pdf, filetype="pdf") as printable:
        assert len(printable) == 1
        first = printable[0]
        w, h = first.rect.width*25.4/72, first.rect.height*25.4/72
        assert abs(w-297)<.7 and abs(h-210)<.7
        lengths = []
        for drawing in first.get_drawings():
            segments = drawing["items"]
            if len(segments) == 3 and all(i[0]=="l" for i in segments):
                a,b=segments[1][1:3]; distance=abs(a.x-b.x)*25.4/72
                if abs(a.y-b.y)<.05 and abs(distance-50)<.1:
                    lengths.append(distance)
        assert len(lengths)==1, lengths
        print(f"{n} × {diameter} mm {category}: one {w:.2f} × {h:.2f} mm page, calibration {lengths[0]:.3f} mm, labels within paper.")
        first.get_pixmap(matrix=fitz.Matrix(1,1)).save(evidence/f"proof-{category}-{n}x{diameter}.png")

server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
errors=[]
with TemporaryDirectory() as directory,sync_playwright() as engine:
    browser=engine.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1280,"height":900},accept_downloads=True)
    page.on("pageerror",lambda error:errors.append(str(error)))
    print_page=browser.new_page()
    page.goto(base)
    page.wait_for_function("scenery && cells.length===12")
    page.locator("#subject").select_option("marks")
    page.locator("#scene").select_option("plain")
    page.wait_for_function("document.querySelector('#stage').getAttribute('aria-label').includes('素纸景片中，镜面呈现向右的方向校准箭头')")
    page.locator("#registration summary").click()
    page.locator("#angle").fill("0")
    page.locator("#offset").fill("60")
    assert page.locator("#facet").inner_text()=="01" and page.locator("#cell").inner_text()=="02"
    assert "顺时针移动 18.85 mm" in page.locator("#correction").inner_text()
    page.locator("#eye").fill("35")
    page.locator("#frames button").nth(10).click()
    assert page.locator("#cell").inner_text()=="11"
    page.screenshot(path=evidence/"registration-demo.png", full_page=True)
    page.locator("#resetOffset").click()
    assert "已对齐" in page.locator("#correction").inner_text()
    page.locator("#eye").fill("0")
    page.locator("#angle").fill("0")
    assert page.locator("#facet").inner_text()==page.locator("#cell").inner_text()=="01"
    for n,diameter in [(8,160),(16,100)]:
        page.locator("#count").select_option(str(n))
        page.locator("#diameter").select_option(str(diameter))
        page.wait_for_function(f"cells.length==={n}")
        page.locator("#frames button").last.click()
        page.locator("#next").click()
        assert page.locator("#cell").inner_text()=="01"
        for button,category in (("download","strip"),("jig","jig")):
            with page.expect_download() as pending: page.locator("#"+button).click()
            target=Path(directory)/pending.value.suggested_filename
            pending.value.save_as(target)
            test_print(print_page,target.read_bytes(),category,n,diameter)
    for width in (320,390,610,611,768,1024,1280):
        page.set_viewport_size({"width":width,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        assert float(page.locator(".ray-key").evaluate("e=>getComputedStyle(e).fontSize.replace('px','')"))>=12
    assert not errors,errors
    browser.close()
server.shutdown()
print("PASS mixed observer, live direction, printed orientation, clocking correction, seam, small-screen labels and 4 actual downloads.")
