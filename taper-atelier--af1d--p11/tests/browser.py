"""Optional end-to-end print and reopen test. See README for dependencies."""
import argparse
import json
import math
import re
import shutil
import tempfile
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--evidence", type=Path)
args = parser.parse_args()

def check_pdf(data, count):
    with fitz.open(stream=data, filetype="pdf") as doc:
        assert len(doc) == count, len(doc)
        for p in doc:
            width, height = p.rect.width * 25.4 / 72, p.rect.height * 25.4 / 72
            assert abs(width-210) < .35 and abs(height-297) < .35, (width,height)
            lines = [item for line in p.get_drawings() for item in line["items"] if item[0] == "l"]
            def lengths(dx,dy):
                return [it[1].distance_to(it[2])*25.4/72 for it in lines
                        if abs(abs(it[1].x-it[2].x)*25.4/72-dx)<.08
                        and abs(abs(it[1].y-it[2].y)*25.4/72-dy)<.08]
            assert lengths(50,0) and lengths(0,10)
        print(f"PDF {len(doc)} pages, {width:.3f} × {height:.3f} mm; scale mark {lengths(50,0)[0]:.3f} × {lengths(0,10)[0]:.3f} mm.")

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:" + str(server.server_port)
with server, tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1366, "height": 920})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url+"/index.html")
    assert page.locator("#rows tr").count() == 3
    if args.evidence:
        args.evidence.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=args.evidence/"desktop.png", full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        page.screenshot(path=args.evidence/"mobile.png",full_page=True)
        page.set_viewport_size({"width":1366,"height":920})
    page.click("#pattern")
    if args.evidence:
        page.locator("#drawing").screenshot(path=args.evidence/"cutting-sheet.png")
    page.locator("#stations").fill("0 30\n0 60")
    page.get_by_role("button", name="Develop pattern").click()
    assert page.locator("#svg").is_disabled() and "station" in page.locator("#status").inner_text().lower()
    for rejected in [",30\n20 45","0,,30\n20 45","0,30\n20,","0 2\n25 2\n105 100"]:
        page.fill("#stations",rejected)
        page.fill("#tab","20")
        page.get_by_role("button",name="Develop pattern").click()
        assert page.locator("#svg").is_disabled()
        assert "Band 1" in page.locator("#status").inner_text() or "Station" in page.locator("#status").inner_text()
    page.fill("#name","W"*36)
    page.fill("#stations","0,40\n40,40.001")
    page.fill("#tab","6")
    page.get_by_role("button",name="Develop pattern").click()
    assert not page.locator("#svg").is_disabled()
    bounds=page.locator("#drawing svg").evaluate("""s=>{
      const t=s.querySelectorAll('text'), title=t[2].getBBox(),id=t[3].getBBox();
      return [title.x+title.width,id.x];
    }""")
    assert bounds[0]+2 < bounds[1], bounds
    near_cylinder=page.locator("#drawing #outline").evaluate("""p=>{
      const path=p.cloneNode(false);path.setAttribute('d',p.getAttribute('d').split(' L ')[0]);return path.getTotalLength()
    }""")
    assert abs(near_cylinder-40*math.pi)<.001, near_cylinder
    print(f"Wide title ends at {bounds[0]:.2f} mm; band label starts at {bounds[1]:.2f} mm. Near-cylinder rim {near_cylinder:.6f} mm.")
    with fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype="pdf") as long_job:
        art=long_job[0]
        title_rect=art.search_for("W"*36)[0]
        band_rect=art.search_for("BAND 01")[0]
        assert title_rect.x1 + 5 < band_rect.x0 and band_rect.x1 < art.rect.width
        print(f"PDF wide-title clearance {(band_rect.x0-title_rect.x1)*25.4/72:.2f} mm.")
    page.select_option("#preset", "drum")
    page.fill("#name","Reopened drum")
    page.get_by_role("button", name="Develop pattern").click()
    with page.expect_download() as done:
        page.click("#save")
    saved = Path(temp)/"save.json"
    done.value.save_as(saved)
    assert json.loads(saved.read_text())["name"] == "Reopened drum"
    page.reload()
    assert page.locator("#title").inner_text() == "Reopened drum"
    page.select_option("#preset","lantern")
    page.set_input_files("#file", saved)
    page.wait_for_function("document.querySelector('#title').textContent==='Reopened drum'")
    with page.expect_download() as done:
        page.click("#svg")
    exported=Path(temp)/"drum.svg"
    done.value.save_as(exported)
    proof=browser.new_page()
    proof.route("**/test-export.svg",lambda route: route.fulfill(path=exported,content_type="image/svg+xml"))
    proof.goto(url+"/test-export.svg")
    data=proof.locator("#outline").get_attribute("d")
    nums = list(map(float,re.findall(r"-?[0-9.]+",data)))
    arc=math.hypot(nums[2]-nums[0],nums[3]-nums[1])
    assert abs(arc*3-2*math.pi*80)<.0001
    print(f"Reopened SVG upper rim {arc:.6f} mm × 3.")
    for i in [1,2,3]:
        proof.goto(url+f"/examples/bell-print/band-{i}.svg")
        # Measure native rendered SVG arcs from the actual cut path.
        cuts=proof.locator("#outline").get_attribute("d")
        upper=cuts.split(" L ")[0] if " A " in cuts.split(" L ")[0] else " L ".join(cuts.split(" L ")[:2])
        measure=proof.evaluate("""d=>{const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',d);return p.getTotalLength()}""",upper)
        expected=2*math.pi*[30,64,64][i-1]/3
        assert abs(measure-expected)<.015,(i,measure,expected)
    print("Native upper rim paths from all three A4 sheets measured within 0.015 mm.")
    page.select_option("#preset","lantern")
    # Click the actual print action. Intercept its dialog; verify the generated DOM and PDF separately.
    page.evaluate("window.print=()=>{window.didPrint=true}")
    page.click("#print")
    assert page.evaluate("window.didPrint") and page.locator("#print-pages svg").count()==9
    result=page.pdf(prefer_css_page_size=True,print_background=True)
    check_pdf(result,9)
    if args.evidence: (args.evidence/"bell-lantern.pdf").write_bytes(result)
    page.click("#gauges")
    assert page.locator("#print-pages svg").count()==3
    gauges=page.pdf(prefer_css_page_size=True,print_background=True)
    check_pdf(gauges,3)
    if args.evidence: (args.evidence/"bell-fit-gauges.pdf").write_bytes(gauges)
    with fitz.open(stream=gauges,filetype="pdf") as doc:
        vectors=doc[0].get_drawings()
        # Read the four vertical dashed glue lines directly from the PDF. Each
        # starts one net length to the right of the shared 14 mm plain end.
        measured=[]
        for drawing in vectors:
            # Chromium outlines each dashed stroke as a narrow compound fill.
            box=drawing["rect"]
            if drawing["type"]=="f" and 0<box.width<2 and box.height>10:
                measured.append((box.x0+box.x1)/2*25.4/72-14)
        assert len(measured)==4, measured
        for actual,radius in zip(measured,[30,64,64,46]):
            assert abs(actual*3-2*math.pi*radius)<.03
        print("Gauge loops from printed vector seams:", [round(v*3,3) for v in measured])
        if args.evidence: doc[0].get_pixmap(matrix=fitz.Matrix(1,1)).save(args.evidence/"fit-gauges.png")
    proof.goto(url+"/examples/drum-print/print.html")
    check_pdf(proof.pdf(prefer_css_page_size=True,print_background=True),3)
    assert not errors, errors
    browser.close()
