"""Check grapheme validation, draft preservation, actual ink in a repaired paper."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pymupdf as fitz
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
MM=72/25.4

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    observations=[]
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as play:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=play.chromium.launch(executable_path=shutil.which('chromium'))
        page=browser.new_page(viewport={'width':1100,'height':820},accept_downloads=True)
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        cases=[('zero width space','一\u200b二',False),('word joiner','一\u2060二',False),
               ('invisible operator','一\u2062二',False),('lone variation selector','\ufe0f',False),
               ('lone combining mark','\u0301',False),('blank braille','\u2800',False),
               ('bidi isolate','一\u2066二',False),('nonbreaking space','一\xa0二',False),
               ('emoji connector','👩\u200d🚀',True),('accented letter','e\u0301',True),
               ('CJK variation sequence','葛\U000e0100',True),('punctuation','。',True)]
        for label,value,valid in cases:
            page.locator('#verse0').fill(value)
            allowed=page.locator('#print').is_enabled()
            assert allowed==valid and page.locator('#svg').is_enabled()==valid
            observations.append([label,[f'U+{ord(c):04X}' for c in value],page.locator('#count0').inner_text(),allowed])
            if label=='zero width space':
                assert '第 2 格' in page.locator('#count0').inner_text()
                page.screenshot(path=out/'blocked-desktop.png')
                with page.expect_download() as event: page.locator('#save').click()
                event.value.save_as(out/'pending.json')
                assert json.loads((out/'pending.json').read_text())['texts'][0]==value
                page.reload()
                assert page.locator('#verse0').input_value()==value and page.locator('#print').is_disabled()
                page.pdf(path=out/'blocked-print.pdf',prefer_css_page_size=True)
                blocked=fitz.open(out/'blocked-print.pdf')
                assert len(blocked)==1 and '打印纸样' in blocked[0].get_text() and not any(d['type'] in ('s','fs') for d in blocked[0].get_drawings())
        page.locator('#verse0').fill('一艺二')
        page.pdf(path=out/'repaired.pdf',prefer_css_page_size=True)
        doc=fitz.open(out/'repaired.pdf')
        assert len(doc)==2
        boxes=[d['rect'] for d in doc[1].get_drawings() if abs(d['rect'].width/MM-16)<.1 and abs(d['rect'].height/MM-16)<.1]
        assert len(boxes)==9
        inks=[]
        for rect in sorted(boxes,key=lambda r:(round(r.y0),r.x0)):
            pix=doc[0].get_pixmap(clip=rect,colorspace=fitz.csGRAY)
            inks.append(sum(v<128 for v in pix.samples))
        assert all(n>0 for n in inks[:3]) and inks[3:]==[0]*6,inks
        page.set_viewport_size({'width':390,'height':844})
        page.locator('#verse0').fill('一\u200b二')
        page.locator('#verse0').scroll_into_view_if_needed()
        page.screenshot(path=out/'blocked-mobile.png')
        browser.close();server.shutdown()
    result={'cases':observations,'repaired_first_direction':'一艺二','actual_dark_pixels_by_window':inks,
            'draft_round_trip':'raw U+200B retained','blocked_print':'one explanation page, zero cut vectors'}
    (out/'character-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);run(p.parse_args().out)
