"""Regress the peer's fractional Letter project, preset selector and narrow preview."""
import json, shutil, sys
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright
project=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(project)))
Thread(target=server.serve_forever,daemon=True).start()
def measure(file,coords):
    with fitz.open(file) as doc:
        pg=doc[0];mm=25.4/72
        assert len(doc)==1 and abs(pg.rect.width*mm-279.4)<.001 and abs(pg.rect.height*mm-215.9)<.001
        xs=[];bars=[]
        for draw in pg.get_drawings():
            for op in draw['items']:
                if op[0]!='l':continue
                x,y,X,Y=[a*mm for pt in op[1:] for a in pt]
                if abs(x-X)<.001 and abs(y-60.5)<.001 and abs(Y-65.5)<.001:xs.append(round(x-16,3))
                if abs(y-101)<.001 and abs(Y-101)<.001:bars.append(round(X-x,3))
        assert sorted(xs)==coords and bars==[100.0],(xs,bars)
        print(file.name,sorted(xs),'100 mm calibration')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844})
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    def download(id,name):
        with page.expect_download() as info:page.locator('#'+id).click()
        info.value.save_as(dest/name)
    def field(id,n):
        obj=page.locator('#'+id);obj.fill(str(n));obj.press('Tab')
    page.locator('#paper').select_option('Letter');page.locator('#origin').select_option('tail')
    page.locator('[data-id="2"]').click()
    field('center',151.75);field('width',13.5);field('clear',1.25)
    download('save','before.json');download('pdf','before.pdf')
    page.locator('#preset').select_option('five')
    assert page.locator('#stats').inner_text().strip().endswith('5 孔')
    page.locator('#preset').select_option('custom')
    download('save','restored.json');download('pdf','restored.pdf')
    assert json.loads((dest/'restored.json').read_text())==json.loads((dest/'before.json').read_text()),'custom choice lost actual station model'
    assert (dest/'before.pdf').read_bytes()==(dest/'restored.pdf').read_bytes()
    measure(dest/'restored.pdf',[18,47,61,96,114,143.75,159.75,196])
    page.locator('#origin').select_option('head');download('pdf','head.pdf')
    measure(dest/'head.pdf',[14,50.25,66.25,96,114,149,163,192])
    field('length',247.4);assert page.locator('#pdf').is_enabled()
    field('length',247.401);assert page.locator('#pdf').is_disabled()
    page.locator('#preset').select_option('bands')
    assert page.locator('#drawing').evaluate('e=>e.scrollWidth===e.clientWidth')
    page.locator('#zoom').click();assert page.locator('#drawing').evaluate('e=>e.scrollWidth>e.clientWidth')
    page.locator('#drawing').evaluate('e=>e.scrollLeft=e.scrollWidth')
    page.locator('#zoom').click();assert page.locator('#drawing').evaluate('e=>e.scrollWidth===e.clientWidth')
    print('Custom restored model and PDF bytes, Letter boundary 247.400/247.401, full narrow overview plus scroll enlargement passed.')
    browser.close()
