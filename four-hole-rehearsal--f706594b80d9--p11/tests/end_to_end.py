"""Operate the static app and inspect geometry in its downloaded PDF with PyMuPDF."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]

def inspect_pdf(file, width, height, side, end=14, inset=10):
    mm = 72/25.4
    with fitz.open(file) as doc:
        assert len(doc)==1
        page=doc[0]
        assert abs(page.rect.width/mm-210)<.002 and abs(page.rect.height/mm-297)<.002
        lines=[(v[1]/mm,v[2]/mm) for d in page.get_drawings() for v in d['items'] if v[0]=='l']
        def has_line(a,b):
            return any((x-fitz.Point(*a)).norm()<.002 and (y-fitz.Point(*b)).norm()<.002 for x,y in lines)
        assert has_line((145,279),(195,279))
        left=(210-width)/2; top=23+(245-height)/2
        x=left+(width-inset if side=='right' else inset)
        centers=[]
        for i in range(4):
            y=top+end+i*(height-end*2)/3
            assert has_line((x-1.8,y),(x+1.8,y)) and has_line((x,y-1.8),(x,y+1.8))
            centers.append([round(x,4),round(y,4)])
        assert has_line((left,top),(left+width,top))
        assert has_line((left,top),(left,top+height))
        return {'page_mm':[round(page.rect.width/mm,3),round(page.rect.height/mm,3)],
                'scale_bar_mm':50,'registered_cross_centers_mm':centers}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--capture',action='store_true',help='refresh the shipped screenshots')
    ap.add_argument('--chromium',default='/usr/bin/chromium')
    args=ap.parse_args()
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1340,'height':940},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(base)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        page.goto(f'http://127.0.0.1:{server.server_port}/');page.evaluate('document.fonts.ready')
        if args.capture:page.screenshot(path=base/'evidence/desktop-start.png')
        getsvg=lambda:page.locator('#illustration').inner_html()
        page.locator('#advance').focus()
        for i in range(7):page.keyboard.press('Enter')
        assert page.locator('#back').get_attribute('aria-pressed')=='true'
        saved=getsvg()
        page.locator('#prev').click();page.locator('#advance').click();assert getsvg()==saved
        page.locator('#front').click();assert getsvg()!=saved
        page.locator('#back').click();assert getsvg()==saved
        if args.capture: page.screenshot(path=base/'evidence/desktop-back.png')
        for i in range(7):page.locator('#advance').click()
        assert page.locator('#instruction').inner_text()=='全书穿毕'
        if args.capture:page.screenshot(path=base/'evidence/desktop-finished.png')
        page.locator('#advance').click();assert page.locator('#prev').is_disabled()
        page.locator('#follow').uncheck();page.locator('#back').click();page.locator('#advance').click()
        assert page.locator('#back').get_attribute('aria-pressed')=='true'
        page.locator('#timeline button').nth(5).click();assert '06' in page.locator('#step-count').inner_text()
        page.locator('#a5').click();page.locator('[value=left]').check()
        page.locator('#height').fill('60');page.locator('#end').fill('40')
        assert page.locator('#download').is_disabled()
        page.locator('#end').fill('14');page.locator('#a5').click()
        assert page.locator('#download').is_enabled()
        with page.expect_download() as dl:page.locator('#download').click()
        file=Path(tmp)/'download.pdf';dl.value.save_as(file)
        assert file.read_bytes()==(base/'examples/a5-left.pdf').read_bytes()
        results={'downloaded_a5':inspect_pdf(file,148,210,'left'),'example_a6':inspect_pdf(base/'examples/a6-right.pdf',105,148,'right')}
        page.set_viewport_size({'width':390,'height':844})
        page.reload();page.evaluate('document.fonts.ready')
        page.locator('#advance').click()
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        if args.capture:page.screenshot(path=base/'evidence/mobile-next.png',full_page=True)
        page.set_viewport_size({'width':320,'height':600})
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        assert not errors,errors
        results.update({'ui':'14 steps, replay, previous/next identity, both faces, follow disabled, timeline jump, invalid settings block export, keyboard advance, A5 left PDF download and 390/320 px widths passed','browser':browser.version,'page_errors':errors})
        print(json.dumps(results,indent=2))
        browser.close()
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
