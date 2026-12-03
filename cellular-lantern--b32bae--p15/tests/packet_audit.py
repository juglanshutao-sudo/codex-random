"""Validate visible text and physical vectors from a real Chromium print."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright

BASE=Path(__file__).resolve().parents[1]
MM=25.4/72
def clean(s):
    return ''.join(s.split())
def run(dest, allow_clipped):
    class Files(SimpleHTTPRequestHandler):
        def log_message(self,*_): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Files,directory=str(BASE))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#paperTab').tap()
        for field,val in [('name','W'*60),('layers','56'),('pitch','10')]:
            page.locator('#'+field).fill(val);page.locator('#'+field).press('Tab')
        page.locator('#profileTab').tap()
        page.locator('#height').fill('200');page.locator('#height').press('Tab')
        page.locator('#radius').fill('85');page.locator('#radius').press('Tab')
        page.locator('#profilePane').scroll_into_view_if_needed()
        page.screenshot(path=dest/'mobile-profile.png')
        page.locator('#packet').tap()
        page.screenshot(path=dest/'mobile-packet.png')
        page.evaluate("window.print=()=>window.didPrint=true")
        page.locator('#print').tap()
        assert page.evaluate("window.didPrint === true")
        expected=page.locator('.printpage').evaluate_all("(pages)=>pages.map(p=>Array.from(p.querySelectorAll('text'),t=>t.textContent))")
        page.pdf(path=dest/'max-name.pdf',prefer_css_page_size=True,print_background=True)
        browser.close()
    results=[]
    with fitz.open(dest/'max-name.pdf') as doc:
        assert len(doc)==len(expected)
        for i,page in enumerate(doc):
            strings=page.get_text(sort=False)
            spans=[s for b in page.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
            missing=[s for s in expected[i] if clean(s) not in clean(strings)]
            all_bounds=[(s['bbox'],s['text']) for s in spans]
            oob=[s for (l,t,r,b),s in all_bounds if min(l,t)<0 or r>page.rect.width or b>page.rect.height]
            art=page.get_drawings()
            ruler=next(a['rect'] for a in art if a['type']=='s' and a['rect'].y0*MM>270)
            assert abs(ruler.width*MM-10)<.02
            dims=None
            if i<4:
                shape=next(a['rect'] for a in art if a['type']=='s' and a['rect'].height*MM>150)
                dims=[round(shape.width*MM,3),round(shape.height*MM,3)]
                assert abs(dims[0]-85)<.02 and abs(dims[1]-200)<.04
            if i==0:
                crop=fitz.Rect(0,27/MM,page.rect.width,43/MM)
                page.get_pixmap(matrix=fitz.Matrix(1.6,1.6),clip=crop).save(dest/'printed-name.png')
            lens=[len(run) for run in __import__('re').findall(r'W+',strings) if len(run)>3]
            result={'page':i+1,'expectedTexts':len(expected[i]),'missingTexts':missing,'outside':oob,
                    'nameCharacters':sum(lens),'rulerMM':round(ruler.width*MM,4),'profileMM':dims}
            if i==4:
                square=next(a['rect'] for a in art if a['type']=='s' and abs(a['rect'].width*MM-50)<.02)
                assert abs(square.height*MM-50)<.02
                checks=[a for a in art if a['type']=='s' and abs(a['rect'].width*MM-2.7)<.02]
                assert len(checks)==56
                import re
                joins=re.findall(r'(\d+) to (\d+)\s*/\s*([AB])\s*/\s*page ([23])',strings)
                independent=[(str(k),str(k%56+1),'A' if k%2 else 'B','2' if k%2 else '3') for k in range(1,57)]
                assert joins==independent,(joins,independent)
                result.update(squareMM=[round(square.width*MM,4),round(square.height*MM,4)],joins=len(joins))
                page.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(dest/'assembly-sheet.png')
            results.append(result)
            if not allow_clipped:
                assert not missing and not oob and sum(lens)==60,result
    (dest/'audit.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('--record-baseline',action='store_true')
    opts=ap.parse_args()
    opts.output.mkdir(parents=True,exist_ok=True)
    run(opts.output,opts.record_baseline)
