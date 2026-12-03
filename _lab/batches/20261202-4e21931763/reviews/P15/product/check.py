"""Run against an unpacked frozen project directory; no import of project code."""
from pathlib import Path
from tempfile import TemporaryDirectory
from math import radians, sin, cos
from urllib.parse import urlparse
import sys
import fitz
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
mm=25.4/72
with TemporaryDirectory() as temp, sync_playwright() as pl:
    browser=pl.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-crashpad-for-testing","--disable-gpu","--disable-dev-shm-usage","--no-zygote","--single-process"])
    page=browser.new_page(viewport={"width":390,"height":844},has_touch=True)
    page.goto(url)
    with page.expect_download() as dl:
        page.get_by_role("link",name="下载 A4 折页").click()
    out=Path(temp)/"from-reader.pdf";dl.value.save_as(out)
    pdf=fitz.open(out);assert len(pdf)==3
    angles={}
    for e,pg in enumerate(pdf):
        drawings=pg.get_drawings()
        cut=next(d for d in drawings if d['type']=='fs' and 119<d['rect'].width*mm<120)
        r=cut['rect']; cx=(r.x0+r.x1)/2;cy=(r.y0+r.y1)/2
        assert abs((r.width+cut['width'])*mm-120)<.15
        ruler=next(d['rect'] for d in drawings if d['type']=='f' and 49.8<d['rect'].width*mm<50.2 and d['rect'].height*mm<1)
        frames=sorted((d['rect'] for d in drawings if d['type']=='s' and d['rect'].x0>420 and 44<d['rect'].width*mm<50),key=lambda v:(v.y0,v.x0))
        assert len(frames)==12
        z=5;px=pg.get_pixmap(matrix=fitz.Matrix(z,z))
        def black(x,y):return max(px.pixel(int(x*z),int(y*z)))<128
        for n,radius in enumerate([12,20,28,36,44,52]):
            for j,direction in enumerate([-1,1]):
                bar=frames[2*n+j]
                seq=[]
                for k in range(72):
                    a=radians(-direction*k*5)
                    observed=black(cx+radius/mm*sin(a),cy-radius/mm*cos(a))
                    x=bar.x0+.4+(bar.width-.8)*(k+.5)/72
                    assert black(x,(bar.y0+bar.y1)/2)==observed,(e,n,direction,k)
                    seq.append(observed)
                angles[e,n,direction]=seq
        print(f"PDF page {e+1}: {pg.rect.width*mm:.3f} x {pg.rect.height*mm:.3f} mm, disc {(r.width+cut['width'])*mm:.3f} mm, ruler {ruler.width*mm:.3f} mm; 864 disc-to-strip centre samples agree")
    for e in range(3):
        page.locator(f"[data-e='{e}']").tap()
        with page.expect_download() as dl:page.locator("#svgLink").click()
        file=Path(temp)/dl.value.suggested_filename; dl.value.save_as(file)
        with fitz.open('svg',file.read_bytes()) as doc:assert abs(doc[0].rect.width*mm-120)<.05
        for n in [0,3,5]:
            page.locator(f"[data-r='{n}']").tap()
            for d in [-1,1]:
                page.locator(f"[data-dir='{d}']").tap()
                for k in [0,1,34,35,36,37,70,71]:
                    page.locator('#scrubber').fill(str(k))
                    assert page.locator('#phase').inner_text().endswith('黑' if angles[e,n,d][k] else '白')
                    assert page.locator('#oppositeInk').inner_text()==('黑' if angles[e,n,-d][k] else '白')
    print("144 mobile angle/direction cases and their opposite verified against the downloaded PDF; three SVG downloads reopened.")
    old=page.url;page.reload()
    assert page.url==old and '355°' in page.locator('#phase').inner_text()
    page.get_by_role('button',name='下一格').tap()
    assert '00 格' in page.locator('#phase').inner_text();page.get_by_role('button',name='上一格').tap()
    assert '71 格' in page.locator('#phase').inner_text()
    page.goto(url+'#e=2&r=-1&p=800&d=no')
    assert page.locator('#title').inner_text()=='错拍' and '环 3' in page.locator('#ringInfo').inner_text() and '00 格' in page.locator('#phase').inner_text()
    print("71 -> 0 -> 71 round trip, copied fragment reload and invalid-field defaults passed. Chromium "+browser.version)
    browser.close()
