"""Exercise fresh CLI reports via loopback HTTP in Chromium; capture both viewports."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from PIL import Image
from playwright.sync_api import sync_playwright


here = Path(__file__).resolve().parent
root = here.parent


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def generate(xml, sheet, out):
    run([sys.executable, str(root / 'spreadledger.py'), str(xml),
         '--collation', str(sheet), '--out', str(out)], check=True)


def capture(page, name):
    buf = page.screenshot(animations='disabled')
    Image.open(BytesIO(buf)).convert('RGB').save(here / (name + '-v3.webp'), quality=78, method=6)


with TemporaryDirectory() as td, sync_playwright() as pw:
    folder = Path(td)
    ex = root / 'examples'
    generate(ex/'defects.xml', ex/'defects.csv', folder/'defects')
    generate(ex/'national-tribune-18981110.xml', ex/'tribune-collation.csv', folder/'tribune')
    long_id = 'Accession-' + '1234567890' * 12
    sheet = folder/'long.csv'
    sheet.write_text((ex/'defects.csv').read_text().replace('L5,', long_id+','))
    generate(ex/'defects.xml', sheet, folder/'long')
    server = ThreadingHTTPServer(('127.0.0.1',0), functools.partial(Quiet,directory=td))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),
                                 args=['--no-sandbox','--disable-dev-shm-usage'])
    print('Chromium', browser.version)
    for name, w, h, touch in [('desktop',1280,820,False),('small',390,844,True)]:
        page = browser.new_page(viewport={'width':w,'height':h},has_touch=touch)
        page.goto(base+'/defects/review.html')
        row = page.locator('details').filter(has=page.locator('summary strong',has_text='L5')).first
        summary = row.locator('summary')
        summary.tap() if touch else summary.press('Enter')
        assert 'Possible delivery 2' in summary.inner_text()
        assert 'other candidates: L6' in row.inner_text()
        row.get_by_role('link',name='Inspect delivery 2').click()
        assert page.url.endswith('#d2')
        delivery = page.locator('#d2')
        delivery.locator('summary').press('Enter')
        assert 'Unknown FILEID lost' in delivery.inner_text()
        assert 'Assigned in every optimal mapping' in delivery.inner_text()
        page.locator('nav').get_by_role('link',name='Whole-issue mappings').click()
        assert page.url.endswith('#mappings')
        options = page.locator('.witness')
        assert options.count()==2
        for i, ident in enumerate(('L5','L6')):
            option = options.nth(i)
            option.locator('summary').press('Enter')
            assert option.locator('li').all_inner_texts() == ['L1 → Delivery 1',ident+' → Delivery 2']
            assert ('L6' if i==0 else 'L5') in option.get_by_text('Unpaired sources',exact=False).last.locator('..').inner_text()
        page.locator('#mappings').evaluate("el=>el.scrollIntoView()")
        capture(page, name)
        page.goto(base+'/long/review.html')
        page.get_by_text(long_id,exact=False).first.click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.goto(base+'/tribune/review.html')
        assert page.locator('.witness').count()==1
        page.locator('.witness summary').press('Enter')
        assert page.locator('.witness li').count()==8
        page.locator('#d1 summary').press('Enter')
        assert 'printed label unrecorded' in page.locator('#d1').inner_text()
        assert '0528.tif' in page.locator('#d1').inner_text()
        print(name,w,h,'exclusive L5/L6, two joint mappings, fragment + keyboard delivery inspection, long ID width and 8-pair LOC report: PASS')
        page.close()
    browser.close()
    server.shutdown()
    server.server_close()
