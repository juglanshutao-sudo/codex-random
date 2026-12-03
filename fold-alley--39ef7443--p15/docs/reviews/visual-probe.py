"""Independent real-browser and native-download tests, without calling editor internals."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from tempfile import TemporaryDirectory
import json
import shutil
import xml.etree.ElementTree as ET
import fitz
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
out = root / "docs" / "reviews"
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
with TemporaryDirectory() as tmp,sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1280,"height":820},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}")
    find=page.locator
    n=lambda name:find('[name="'+name+'"]')
    click=lambda id:find("#"+id).click()
    def save(id):
        with page.expect_download() as download:
            click(id)
        target=Path(tmp)/download.value.suggested_filename
        download.value.save_as(target)
        return target
    for angle in (0,37,90,145,180):
        find("#angle").fill(str(angle))
        assert find("#degree").inner_text()==str(angle)+"°"
        if angle==0:find("#stage").screenshot(path=out/"visual-closed.png")
    click("sheetTab")
    assert find("#angle").is_disabled()
    click("modelTab")
    click("add")
    assert find(".row").count()==6
    n("name").fill("Ellis Books")
    n("x").fill("20")
    click("apply")
    print("Overlap",find("#message").inner_text())
    assert "3 mm" in find("#message").inner_text()
    click("export")
    assert not find("dialog").is_visible()
    n("x").fill("263")
    n("w").fill("26")
    n("h").fill("80")
    n("d").fill("18")
    click("apply")
    assert "97" in find("#message").inner_text()
    n("h").fill("79")
    click("apply")
    assert "Building updated" in find("#message").inner_text()
    click("rename")
    find("#newTitle").fill("The Lantern Passage")
    click("confirmName")
    saved=save("save")
    state=json.loads(saved.read_text())
    assert state["title"]=="The Lantern Passage" and len(state["buildings"])==6
    click("remove");click("confirmRemove")
    assert find(".row").count()==5
    with page.expect_file_chooser() as fc:
        click("open")
    fc.value.set_files(saved)
    assert find(".row").count()==6
    bad=Path(tmp)/"invalid.json"
    bad.write_text('{"version": 1}')
    with page.expect_file_chooser() as fc:
        click("open")
    fc.value.set_files(bad)
    find("#message").get_by_text("Could not open project.",exact=False).wait_for()
    assert find(".row").count()==6 and find("#title").inner_text()==state["title"]
    for printer in ("svg","pdf"):
        click("export");file=save(printer)
        if printer=="svg":
            doc=ET.parse(file)
            assert doc.getroot().get("width")=="297mm" and doc.getroot().get("height")=="210mm"
            lines=doc.findall(".//{*}polyline")
            cuts=[l for l in lines if l.get("data-kind")=="cut"]
            assert len(cuts)==12
            print("SVG last bay side cuts",[(p.get("points")) for p in cuts if p.get("data-id")==state["buildings"][-1]["id"]])
        else:
            paper=fitz.open(file);assert len(paper)==1
            pdf=paper[0]
            print("PDF size mm",*[round(x*25.4/72,3) for x in (pdf.rect.width,pdf.rect.height)])
            drawings=pdf.get_drawings()
            a,b=drawings[-3]["items"][0][1:3]
            print("Physical gauge mm",round(abs(a.x-b.x)*25.4/72,4))
            assert abs(abs(a.x-b.x)*25.4/72-50)<.001
            pdf.get_pixmap().save(str(out/"visual-print-edited.png"))
            print("Printed text",repr(pdf.get_text().replace("\n"," ")))
    page.reload()
    assert find("#title").inner_text()==state["title"]
    for width in [320,390,720,721,950,951,1280]:
        page.set_viewport_size({"width":width,"height":812})
        print("Viewport",width,"document",page.evaluate("document.documentElement.scrollWidth"),"height callout px",round(page.evaluate("(() => {const e=document.querySelector('#stage svg text:last-of-type');return e.getScreenCTM().a*Number(e.getAttribute('font-size'));})()"),1))
    page.set_viewport_size({"width":320,"height":812})
    click("rename");find("#newTitle").fill("W"*64);click("confirmName")
    print("Long title viewport 320, document width",page.evaluate("document.documentElement.scrollWidth"))
    page.screenshot(path=out/"visual-long-name.png",full_page=True)
    print("Runtime errors",errors)
    assert not errors
    browser.close()
server.shutdown()
