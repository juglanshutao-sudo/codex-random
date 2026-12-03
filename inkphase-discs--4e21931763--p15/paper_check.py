"""Read the final PDF like a stationary paper disc, then transcribe into the workbook."""
import csv
import functools
import io
import math
import shutil
import threading
from http.server import ThreadingHTTPServer

import fitz
from playwright.sync_api import sync_playwright
from verify import ROOT, PLATES, EVIDENCE, QuietHandler


def actual_ink(pix, center, radius, cell, zoom):
    a=math.radians(5*cell)
    x=round(zoom*(center.x+radius*72/25.4*math.sin(a)))
    y=round(zoom*(center.y-radius*72/25.4*math.cos(a)))
    return "B" if sum(pix.pixel(x,y))<3*128 else "W"


def main(base):
    # Specifications read from the printed trial cards; no application geometry is imported.
    cards=[('opening',12,range(1,6),range(64,69)),
           ('return',52,range(10,15),range(53,58)),
           ('offbeat',44,range(2,7),range(60,65))]
    with fitz.open(PLATES/"folio.pdf") as doc, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=[
            '--no-sandbox','--disable-crashpad-for-testing','--no-zygote',
            '--single-process','--disable-gpu','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':920,'height':850})
        page.goto(base+'/index.html#e=2&r=4&p=0&d=-1')
        page.locator('#workLink').click()
        assert page.locator('#edition').input_value()=='offbeat'
        for i,(name,radius,ccw,cw) in enumerate(cards):
            pdf=doc[i]
            text=''.join(pdf.get_text().split())
            assert '遮谱读墨' in text
            # Find physical cell labels and ensure drill sits above the footer.
            trial_heading=pdf.search_for('遮谱读墨')[0]
            footer=pdf.search_for('中缝可折')[0]
            assert pdf.search_for('实量校准线')[0].y1 < footer.y0
            printed=''.join(pdf.get_textbox(fitz.Rect(0,trial_heading.y0,pdf.rect.x1,footer.y0)).split())
            for phases in (ccw,cw):
                assert all(str(k)+'□' in printed for k in phases),printed
            circle=next(p['rect'] for p in pdf.get_drawings() if p['type']=='fs' and 119 < p['rect'].width*25.4/72 < 120)
            center=(circle.tl+circle.br)/2
            zoom=3
            pix=pdf.get_pixmap(matrix=fitz.Matrix(zoom,zoom),alpha=False)
            page.select_option('#edition',name)
            page.get_by_role('button',name='核对读数').click()
            assert '已记 0/10' in page.locator('#matches').inner_text()
            changes=[0,1] if i==2 else [0]
            for offset in changes:
                values=[]
                for j,(direction,phase) in enumerate([(-1,k) for k in ccw]+[(1,k) for k in cw]):
                    val=actual_ink(pix,center,radius,-direction*phase+offset,zoom)
                    page.locator('.observed').nth(j).select_option(val)
                    values.append(val)
                page.locator('#length').fill('50.006')
                page.get_by_role('button',name='核对读数').click()
                assert ('偏移候选为 '+('0' if offset==0 else '+1')+'。') in page.locator('#diagnosis').inner_text()
                if offset==0: assert '原位相符 10 格' in page.locator('#matches').inner_text()
                print(name,'material offset',offset,'actual PDF center samples',''.join(values),page.locator('#matches').inner_text())
            if i==2:
                page.reload()
                assert [s.input_value() for s in page.locator('.observed').all()]==values
                page.get_by_role('button',name='核对读数').click()
                page.locator('#length').fill('-1')
                page.get_by_role('button',name='导出记录 CSV').click()
                assert page.locator('#length').evaluate('e=>e===document.activeElement')
                assert '大于零' in page.locator('#scale').inner_text()
                page.locator('#length').fill('49')
                assert '98.00%' in page.locator('#scale').inner_text() and '117.60 mm' in page.locator('#scale').inner_text()
                page.locator('#length').fill('50.006')
                with page.expect_download() as item:
                    page.get_by_role('button',name='导出记录 CSV').click()
                data=item.value.path().read_text()
                rows=list(csv.DictReader(io.StringIO(data)))
                assert len(rows)==10 and [r['ink_observed'] for r in rows]==values
                assert all(r['calibration_mm']=='50.006' for r in rows)
                (EVIDENCE/'v3-pdf-offset-plus1.csv').write_text(data)
                page.screenshot(path=str(EVIDENCE/'v3-workbook.png'),full_page=True)
                page.select_option('#edition','return')
                assert all(s.input_value() in ('W','B') for s in page.locator('.observed').all())
                page.set_viewport_size({'width':320,'height':568})
                assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
                for s in page.locator('.observed').all(): s.select_option('')
                page.locator('.observed').first.select_option('W')
                page.get_by_role('button',name='核对读数').click()
                assert '偏移候选为 -2、-1、0、+1' in page.locator('#diagnosis').inner_text()
                assert '已记 1/10' in page.locator('#matches').inner_text()
        print("PDF cards and nominal/shifted reads matched; sparse tie, blank, invalid ruler, 49 mm scaling, CSV reopen, refresh, edition isolation, 320px layout passed.")
        browser.close()


if __name__=='__main__':
    handler=functools.partial(QuietHandler,directory=str(ROOT))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            main('http://127.0.0.1:'+str(server.server_port))
        finally:
            server.shutdown()
