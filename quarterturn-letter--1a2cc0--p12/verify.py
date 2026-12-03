"""Exercise the offline UI and independently read an actual Chromium print job."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import shutil
import tempfile
from pathlib import Path

import pymupdf as fitz
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
ORIGINAL=['潮退时你把船寄给我','信封里还夹着一粒盐','我把盐放回蓝色海图','明早的潮会替我回信']
MM=72/25.4

def printed(path, texts, direction):
    doc=fitz.open(path)
    assert len(doc)==2
    # Identify square vector paths by physical width, independent of program SVG.
    boxes=[]
    for page in doc:
        assert abs(page.rect.width/MM-210)<.6 and abs(page.rect.height/MM-297)<.6
        drawings=page.get_drawings()
        trim=[d['rect'] for d in drawings if abs(d['rect'].width/MM-140)<.3 and abs(d['rect'].height/MM-140)<.3]
        ruler=[d['rect'] for d in drawings if abs(d['rect'].width/MM-50)<.2 and 2<d['rect'].height/MM<3]
        assert len(trim)==1 and len(ruler)==1,(trim,ruler)
        boxes.append(trim[0])
    assert max(abs(a-b) for a,b in zip(*boxes))<.1, boxes
    base=boxes[0]
    holes=[d['rect'] for d in doc[1].get_drawings() if abs(d['rect'].width/MM-16)<.2 and abs(d['rect'].height/MM-16)<.2]
    assert len(holes)==9
    centers=[((r.x0+r.x1)/2,(r.y0+r.y1)/2) for r in holes]
    # Read selectable glyphs from page 1 where a moving page-2 aperture exposes them.
    chars=[]
    for block in doc[0].get_text('rawdict')['blocks']:
        for line in block.get('lines',[]):
            for span in line['spans']:
                for ch in span['chars']:
                    r=fitz.Rect(ch['bbox'])
                    pt=((r.x0+r.x1)/2,(r.y0+r.y1)/2)
                    if base.contains(fitz.Point(*pt)): chars.append((pt,ch['c']))
    cx=(base.x0+base.x1)/2;cy=(base.y0+base.y1)/2
    seen=[];readings=[]
    for turn in range(4):
        roworder=sorted(centers,key=lambda pt:(round((pt[1]-base.y0-20*MM)/(20*MM)),pt[0]))
        # Resolve a unique tile from the fixed paper, even where the text is short.
        indices=[];reading=''
        for x,y in roworder:
            indices.append((int((x-base.x0-10*MM)//(20*MM)),int((y-base.y0-10*MM)//(20*MM))))
            reading+=''.join(c for (px,py),c in chars if abs(px-x)<8*MM and abs(py-y)<8*MM)
        seen+=indices;readings.append(reading)
        centers=[(cx-direction*(y-cy),cy+direction*(x-cx)) for x,y in centers]
    assert len(set(seen))==36 and readings==texts,(readings,texts)
    return dict(pages=2,side_mm=round(base.width/MM,3),hole_mm=round(holes[0].width/MM,3),
                ruler_mm=round(ruler[0].width/MM,3),readings=readings,visited=len(set(seen)))

def verify(out):
    out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as play:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=play.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1320,'height':900},locale='zh-CN',accept_downloads=True)
        errors=[];page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.evaluate('document.fonts.ready')
        page.locator('#next').click()
        assert ORIGINAL[1] in page.locator('#readout').inner_text()
        page.screenshot(path=out/'desktop.png')
        # Print through browser's print compositor, with the same CSS as the UI button.
        page.evaluate("window.print=()=>{document.body.dataset.printRequested='yes'}")
        page.locator('#print').click()
        assert page.locator('body').get_attribute('data-print-requested')=='yes'
        page.pdf(path=out/'letter.pdf',prefer_css_page_size=True,print_background=True)
        original=printed(out/'letter.pdf',ORIGINAL,1)
        page.locator('#verse2').fill('海图上，盐已融化。')
        page.locator('#direction').select_option('-1')
        page.locator('[data-mode=cut]').click()
        page.locator('#grid button').nth(2).click()
        assert page.locator('#grid button[aria-pressed=true]').count()==9
        with page.expect_download() as event: page.locator('#save').click()
        event.value.save_as(out/'edited.json')
        saved=json.loads((out/'edited.json').read_text())
        page.reload()
        assert page.locator('#verse2').input_value()==saved['texts'][2]
        assert page.locator('#direction').input_value()=='-1'
        page.locator('#verse1').fill('这段话已经写得太长了啊')
        assert page.locator('#print').is_disabled() and page.locator('#verse1').get_attribute('aria-invalid')=='true'
        page.locator('#file').set_input_files(out/'edited.json')
        page.wait_for_function("document.querySelector('#message').textContent.includes('已打开')")
        assert not page.locator('#print').is_disabled()
        bad={**saved,'holes':[0]*9}
        page.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
        page.wait_for_function("document.querySelector('#message').textContent.includes('重叠')")
        assert page.locator('#verse2').input_value()==saved['texts'][2]
        page.locator('summary').click()
        with page.expect_download() as event: page.locator('#svg').click()
        event.value.save_as(out/'edited-mask.svg')
        assert (out/'edited-mask.svg').read_text().count('class="hole"')==9
        page.pdf(path=out/'edited.pdf',prefer_css_page_size=True,print_background=True)
        edited=printed(out/'edited.pdf',saved['texts'],-1)
        page.set_viewport_size({'width':390,'height':844})
        page.emulate_media(reduced_motion='reduce')
        page.locator('#next').focus();page.keyboard.press('Enter')
        page.locator('#next').scroll_into_view_if_needed()
        page.evaluate('scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.screenshot(path=out/'mobile.png',full_page=True)
        assert not errors,errors
        doc=fitz.open(out/'letter.pdf')
        for n,p in enumerate(doc):
            p.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(out/f'print-{n+1}.png')
        report={'browser':browser.version,'original':original,'edited':edited,'bad_import':'rejected; prior text intact',
                'flow':'edit, move, reverse, save, reopen, import, print, restore, keyboard rotation',
                'desktop':[1320,900],'mobile':[390,844],'page_errors':errors}
        (out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False,indent=2))
        browser.close()
        server.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=Path(tempfile.gettempdir())/'quarterturn-check')
    verify(p.parse_args().out)
