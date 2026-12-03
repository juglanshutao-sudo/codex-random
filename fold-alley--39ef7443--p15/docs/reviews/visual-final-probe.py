"""Operate a frozen Fold Alley in mobile Chromium, check exports using independent geometry."""
from csv import DictReader
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from math import cos, hypot, pi, sin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import shutil
import subprocess
import xml.etree.ElementTree as ET

import fitz
from playwright.sync_api import sync_playwright

rev="7e56f4c70a5267043093b4889d71b612b90ee5ab"
root=Path(__file__).resolve().parents[2]
review=root/"docs"/"reviews"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def section_check(path,h,d):
    with path.open() as f:rows=list(DictReader(f))
    assert len(rows)==181
    max_error=0
    for a,row in enumerate(rows):
        assert int(row["opening_deg"])==a
        # A circle of radius H about the fixed foot fixes ridge height on the upper semicircle.
        # The law of cosines gives squared distance spine->ridge, fixing the signed spine coordinate.
        theta=a*pi/180
        distance_squared=d*d+h*h+2*d*h*cos(theta)
        y=(distance_squared+d*d-h*h)/(2*d)
        z=sqrt(max(0,h*h-(y-d)**2))
        if a in [0,180]:z=0.0
        reference={"ridge_y_mm":y,"ridge_z_mm":z,"back_y_mm":y-d,"back_z_mm":z,
                   "foot_y_mm":d,"foot_z_mm":0,"top_length_mm":d,"facade_length_mm":h,
                   "rear_extent_mm":min(y-d,d),"front_extent_mm":max(y,d),
                   "valley_deg":180-a,"mountain_deg":a-180}
        max_error=max(max_error,max(abs(float(row[k])-v) for k,v in reference.items()))
    assert max_error<=0.000051,max_error
    return max_error

with TemporaryDirectory() as work,sync_playwright() as api:
    work=Path(work)
    for file in ("index.html","studio.css","studio.js","core.js","model.js","section.js"):
        (work/file).write_bytes(subprocess.check_output(["git","show",rev+":./"+file],cwd=root))
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=work))
    Thread(target=server.serve_forever,daemon=True).start()
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":320,"height":810},accept_downloads=True,has_touch=True,is_mobile=True)
    errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(f"http://127.0.0.1:{server.server_port}")
    find=page.locator
    click=lambda id:find("#"+id).tap()
    def download(id):
        with page.expect_download() as e:click(id)
        target=work/e.value.suggested_filename
        e.value.save_as(target)
        return target
    click("rename");find("#newTitle").fill("W"*64);click("confirmName")
    titleHeight=find("#title").bounding_box()["height"]
    print("Revision",rev,"Chromium",browser.version)
    print("64-character title at 320px: height",titleHeight,"px; document width",page.evaluate("document.documentElement.scrollWidth"),"; workbench top",find(".modelbar").bounding_box()["y"])
    assert titleHeight<60 and page.evaluate("document.documentElement.scrollWidth")==320
    note=find("#selectionReadout")
    print("Folded phone dimensions:",note.inner_text(),note.evaluate("e=>getComputedStyle(e).fontSize"))
    assert "68 mm" in note.inner_text() and "19 mm" in note.inner_text()
    page.screenshot(path=review/"visual-final-title.png",full_page=False)
    click("rename");street="南岸纸街 · Lantern Lane";find("#newTitle").fill(street);click("confirmName")
    click("sectionTab")
    for building,h,d,angle in (("atelier",68,19,61),("glass",47,33,118)):
        find(f'.row[data-select="{building}"]').tap()
        find("#angle").fill(str(angle))
        selected=find("#sectionName").inner_text()
        assert selected==find(f'.row[data-select="{building}"] .rowname').inner_text()
        sheet=download("saveSection");csv=download("saveSweep")
        err=section_check(csv,h,d)
        doc=ET.parse(sheet).getroot()
        print("Selected",selected,"at",angle,"°; measured sweep over 181 degrees max abs difference:",f"{err:.8f} mm; SVG",doc.get("width"),doc.get("height"))
        assert doc.get("width")=="256mm" and doc.get("height")=="190mm" and "0 0 256 190"==doc.get("viewBox")
        markers={e.get("data-point"):e for e in doc.findall(".//{*}circle") if e.get("data-point")}
        p=lambda name: (float(markers[name].get("cx")),float(markers[name].get("cy")))
        a,b,c,o=p("Foot hinge"),p("Back hinge"),p("Ridge"),p("Spine")
        rigid=lambda p,q: hypot(p[0]-q[0],p[1]-q[1])
        assert abs(rigid(a,c)-h)<.0001 and abs(rigid(b,c)-d)<.0001
        assert abs(o[1]-c[1]-h*sin(angle*pi/180))<.0001
        assert abs(c[0]-o[0]-(d+h*cos(angle*pi/180)))<.0001
        print("Vector marker positions",f"ridge offset {c[0]-o[0]:.4f} mm, rise {o[1]-c[1]:.4f} mm, top {rigid(b,c):.4f} mm, face {rigid(a,c):.4f} mm")
    page.set_viewport_size({"width":390,"height":844})
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=review/"visual-final-section.png",full_page=True)
    for w in [320,360,390,480,720,721,950,1280]:
        page.set_viewport_size({"width":w,"height":812})
        assert page.evaluate("document.documentElement.scrollWidth")==w
        assert find("#saveSection").is_visible() and find("#saveSweep").is_visible()
    click("sheetTab");assert find("#angle").is_disabled()
    click("export");svg=download("svg")
    cut=ET.parse(svg).getroot()
    assert cut.get("width")=="297mm" and cut.get("height")=="210mm"
    assert cut.find("{*}title").text==street
    kinds={p.get("data-kind") for p in cut.findall(".//{*}polyline")}
    assert all("sample-"+kind in kinds for kind in ("cut","valley","mountain","ink"))
    click("export");pdf=download("pdf");doc=fitz.open(pdf);p=doc[0]
    assert len(doc)==1 and doc.metadata["title"]==street
    assert abs(p.rect.width*25.4/72-297)<.001 and abs(p.rect.height*25.4/72-210)<.001
    txt=p.get_text()
    for fragment in ("Printed face up","Close with print inside","Side cut","Valley fold","Mountain fold","Ink only","Print at 100%"):
        assert fragment in txt,fragment
    p.get_pixmap(colorspace=fitz.csGRAY).save(str(review/"visual-final-print-gray.png"))
    gauge=[]
    for path in p.get_drawings():
        im=path["items"]
        if len(im)==1 and im[0][0]=="l":
            a,b=im[0][1:3]
            width=abs(a.x-b.x)*25.4/72
            if abs(width-50)<.001 and abs(a.y-b.y)<.001:gauge.append(round(width,3))
    assert gauge and p.get_images()
    print("Printed PDF",len(doc),"page,",round(p.rect.width*25.4/72,3),"×",round(p.rect.height*25.4/72,3),"mm; gauge",gauge,"mm. Non-Latin title rendered as image; document title:",doc.metadata["title"])
    click("modelTab");click("sectionTab")
    find('[name=h]').fill("90");click("saveSection")
    assert "97 mm" in find("#message").inner_text()
    find('[name=h]').fill("44");click("apply")
    assert section_check(download("saveSweep"),44,33)<.000051
    print("Invalid active edit blocked section export; corrected height changed the sweep.")
    print("No document overflow across eight widths, 320–1280 CSS px. JS errors:",errors)
    assert not errors
    browser.close();server.shutdown()
