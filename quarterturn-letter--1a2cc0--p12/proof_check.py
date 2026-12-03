"""Read the author proof from the actual one-page PDF and compare with the cut sheet."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import numpy as np
import pymupdf as fitz
from playwright.sync_api import sync_playwright
from verify import MM, ORIGINAL, ROOT, printed

def inspect_pdf(path, manuscript):
    doc=fitz.open(path)
    assert len(doc)==1
    page=doc[0]
    assert '四向作者校样' in page.get_text()
    drawings=page.get_drawings()
    unit=59*MM/146
    def squares(size):
        return [d['rect'] for d in drawings if abs(d['rect'].width/unit-size)<.2 and abs(d['rect'].height/unit-size)<.2]
    panels=sorted(squares(145),key=lambda r:(round(r.y0),r.x0))
    windows=squares(18)
    assert len(panels)==4 and len(windows)==36
    chars=[]
    for block in page.get_text('rawdict')['blocks']:
        for line in block.get('lines',[]):
            for span in line['spans']:
                for ch in span['chars']:
                    r=fitz.Rect(ch['bbox']);center=(r.tl+r.br)/2
                    chars.append((center,ch['c'],span['size']))
    mask=np.zeros((6,6),dtype=bool)
    mask.flat[manuscript['holes']]=True
    seen=set();readings=[];sequences=[]
    for idx,panel in enumerate(panels):
        records=[]
        for aperture in windows:
            center=(aperture.tl+aperture.br)/2
            if not panel.contains(center):continue
            col=round(((center.x-panel.x0)/unit-22.5)/20)
            row=round(((center.y-panel.y0)/unit-22.5)/20)
            large=''.join(v for point,v,size in chars if size>9 and aperture.contains(point))
            label=''.join(v for point,v,size in chars if size<=9 and aperture.contains(point))
            records.append((row,col,large,label))
        records.sort()
        assert [r[3] for r in records]==list('123456789'),records
        coords=[(r,c) for r,c,_,_ in records]
        assert coords==list(zip(*np.nonzero(mask))),coords
        seen.update(coords)
        reading=''.join(letter for r,c,letter,num in records)
        assert reading==manuscript['texts'][idx],(reading,manuscript['texts'][idx])
        coords=' '.join(chr(65+r)+str(c+1) for r,c,_,_ in records)
        assert coords in page.get_text(),coords
        readings.append(reading);sequences.append(coords)
        mask=np.rot90(mask,k=-manuscript['direction'])
    assert len(seen)==36
    return {'pages':1,'distinct_positions':len(seen),'readings':readings,'printed_coordinate_rows':sequences}

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as play:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=play.chromium.launch(executable_path=shutil.which('chromium'))
        page=browser.new_page(viewport={'width':1320,'height':940},accept_downloads=True)
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.locator('[data-mode=proof]').click()
        page.screenshot(path=out/'desktop.png')
        assert page.locator('#proofcards .proofline').all_text_contents()==ORIGINAL
        page.locator('[data-proof-turn="2"]').click()
        assert ORIGINAL[2] in page.locator('#readout').inner_text()
        page.locator('#direction').select_option('-1')
        page.locator('#verse0').fill('潮退。')
        page.locator('[data-mode=cut]').click()
        page.locator('#grid button').nth(2).click()
        page.locator('[data-mode=proof]').click()
        page.locator('#printproof').focus()
        page.set_viewport_size({'width':390,'height':844})
        page.evaluate('scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.screenshot(path=out/'mobile.png',full_page=True)
        with page.expect_download() as event: page.locator('#save').click()
        event.value.save_as(out/'proof-manuscript.json')
        draft=json.loads((out/'proof-manuscript.json').read_text())
        page.evaluate("window.print=()=>document.body.dataset.invoked='yes'")
        page.locator('#printproof').click()
        assert page.locator('body').get_attribute('data-print-mode')=='proof'
        assert page.locator('body').get_attribute('data-invoked')=='yes'
        page.pdf(path=out/'four-turn-proof.pdf',prefer_css_page_size=True,print_background=True)
        result=inspect_pdf(out/'four-turn-proof.pdf',draft)
        page.locator('#print').click()
        page.pdf(path=out/'matching-letter.pdf',prefer_css_page_size=True,print_background=True)
        result['matching_production']=printed(out/'matching-letter.pdf',draft['texts'],-1)
        page.locator('#verse0').fill('一\u200b二')
        page.locator('[data-mode=proof]').click()
        assert page.locator('#printproof').is_disabled()
        doc=fitz.open(out/'four-turn-proof.pdf')
        doc[0].get_pixmap(matrix=fitz.Matrix(1.05,1.05)).save(out/'printed-proof.png')
        result['v2_vs_v3']={'simultaneous_orientations':[1,4],'individually_numbered_openings':[0,36],
                            'printed_row_column_addresses':[0,36],'matching_draft':True}
        (out/'proof-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(result,ensure_ascii=False));browser.close();server.shutdown()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args().out)
