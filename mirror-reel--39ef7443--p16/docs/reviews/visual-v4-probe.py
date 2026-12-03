"""Remeasure calibration paths in Chromium's printed PDFs of native V4 downloads."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import hashlib
import shutil
import subprocess

import fitz
from playwright.sync_api import sync_playwright

revision="915c68c81067f20da9d2b28c9718dbabb48de779"
root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def gauge_mm(page):
    lengths=[]
    for drawing in page.get_drawings():
        geom=drawing["items"]
        if len(geom)==3 and all(i[0]=="l" for i in geom):
            a,b=geom[1][1:3]
            physical=abs(a.x-b.x)*25.4/72
            if 40<physical<52 and abs(a.y-b.y)<.01:
                lengths.append(round(physical,3))
    assert len(lengths)==1,lengths
    return lengths[0]

with TemporaryDirectory() as work,sync_playwright() as api:
    work=Path(work)
    for file in ("index.html","style.css","studio.js","optics.js","drawing.js"):
        frozen=subprocess.check_output(["git","show",revision+":./"+file],cwd=root)
        (work/file).write_bytes(frozen)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=work))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(accept_downloads=True)
    page.goto(base)
    assert "无页边距" in page.locator("#assembly").inner_text()
    page.locator("#subject").select_option("marks")
    print("Source",revision,"Chromium",browser.version)
    for count,size in ((8,160),(16,100)):
        page.locator("#count").select_option(str(count))
        page.locator("#diameter").select_option(str(size))
        for control in ("download","jig"):
            with page.expect_download() as dl:
                page.locator("#"+control).click()
            target=work/dl.value.suggested_filename
            dl.value.save_as(target)
            print("Download",target.name,"SHA256",hashlib.sha256(target.read_bytes()).hexdigest())
            display=browser.new_page()
            display.goto(base+"/"+target.name)
            for margin in (0,10):
                pdf=display.pdf(format="A4",landscape=True,scale=1,margin={side:f"{margin}mm" for side in ("top","right","bottom","left")})
                doc=fitz.open(stream=pdf,filetype="pdf")
                assert len(doc)==1
                gauge=gauge_mm(doc[0])
                assert abs(gauge-50)<.1,gauge
                print(f"  margins={margin}mm  pages={len(doc)}  gauge={gauge:.3f}mm")
            display.close()
    browser.close()
    server.shutdown()
