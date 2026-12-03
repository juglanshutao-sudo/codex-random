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
        vertical=[(a,b) for a,b in lines if abs(a.x-b.x)<.002 and abs((b.y-a.y)-50)<.002]
        assert len(vertical)==1
        printed=page.get_text()
        for phrase in ['100% 实际大小','横纵两条 50 mm 标尺','沿外框裁切','将粗边对齐书脊','横向 50 mm','纵向 50 mm']:
            assert phrase in printed, phrase
        cjk=next(font for font in page.get_fonts() if font[2]=='Type3')
        assert '/CharProcs' in doc.xref_object(cjk[0]) and '/ToUnicode' in doc.xref_object(cjk[0])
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
                'scale_bars_mm':[50,round((vertical[0][1]-vertical[0][0]).norm(),4)],'font':cjk[3],
                'printed_instructions':'Chinese wording and embedded Type 3 outlines checked','registered_cross_centers_mm':centers}

def print_transform(guide, sx, sy):
    # Render the source PDF into a new page at two independent scales. Read the
    # resulting vectors back, so calibration inputs come from transformed output.
    mm=72/25.4
    with fitz.open(guide) as source, fitz.open() as simulated:
        original=source[0].rect
        canvas=simulated.new_page(width=original.width*1.2,height=original.height*1.2)
        box=fitz.Rect(0,0,original.width*sx,original.height*sy)
        canvas.show_pdf_page(box,source,0,keep_proportion=False)
        lines=[(seg[1]/mm,seg[2]/mm) for drawing in canvas.get_drawings()
               for seg in drawing['items'] if seg[0]=='l']
        horiz=next((a,b) for a,b in lines if abs(a.x-145*sx)<.01 and abs(a.y-279*sy)<.01 and b.x-a.x>10)
        vert=next((a,b) for a,b in lines if abs(a.x-b.x)<.001 and 49<(b.y-a.y)/sy<51)
        return [round((b-a).norm(),3) for a,b in [horiz,vert]]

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
        for field,value in {'width':116.5,'height':180.5,'spine':12.5,'end':16.25,'thickness':5.5}.items():
            page.locator('#'+field).fill(str(value))
        custom=Path(tmp)/'custom.pdf'
        with page.expect_download() as dl:page.locator('#download').click()
        dl.value.save_as(custom)
        results['downloaded_custom']=inspect_pdf(custom,116.5,180.5,'left',16.25,12.5)
        if args.capture:
            (base/'examples/custom-left.pdf').write_bytes(custom.read_bytes())
            for key,source in [('a6-guide',base/'examples/a6-right.pdf'),('a5-guide',file),('custom-guide',custom)]:
                with fitz.open(source) as doc:
                    doc[0].get_pixmap(dpi=102).save(base/('evidence/'+key+'.png'))
        else:
            assert custom.read_bytes()==(base/'examples/custom-left.pdf').read_bytes()
        assert '粗边对齐书脊' in page.locator('.print-entry').inner_text()
        page.locator('.print-entry a').click()
        profile=page.locator('#printer');profile.fill('工作室试印 · A4')
        states=[]
        for sx,sy,expected in [(.96,.96,'adjust'),(.96,1.02,'unequal'),(1,1,'pass')]:
            x,y=print_transform(custom,sx,sy)
            page.locator('#measured-x').fill(str(x));page.locator('#measured-y').fill(str(y))
            assert page.locator('#cal-live').get_attribute('data-state')==expected
            states.append({'fixture_scale':[sx,sy],'measured_mm':[x,y],'result':page.locator('#cal-title').inner_text()})
            if expected=='adjust':
                assert '104.2%' in page.locator('#cal-title').inner_text()
                page.locator('#save-cal').click();page.reload()
                assert '已保存' in page.locator('#saved-status').inner_text()
                assert profile.input_value()=='工作室试印 · A4'
                if args.capture:page.locator('#calibration').screenshot(path=base/'evidence/calibration-saved.png')
                page.locator('#auto-fit').check()
                assert page.locator('#cal-live').get_attribute('data-state')=='unknown'
                assert page.locator('#printed-percent').is_disabled()
                page.locator('#auto-fit').uncheck()
            if expected=='unequal':
                assert '单个倍率无法' in page.locator('#cal-advice').inner_text()
                if args.capture:page.locator('#calibration').screenshot(path=base/'evidence/calibration-unequal.png')
        page.locator('#measured-y').fill('0')
        assert page.locator('#save-cal').is_disabled()
        results['simulated_print_vectors']=states
        page.evaluate('localStorage.clear()')
        page.set_viewport_size({'width':390,'height':844})
        page.reload();page.evaluate('document.fonts.ready')
        page.locator('#advance').click()
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        if args.capture:page.screenshot(path=base/'evidence/mobile-next.png',full_page=True)
        page.set_viewport_size({'width':320,'height':600})
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.locator('#measured-x').fill('48');page.locator('#measured-y').fill('48')
        page.locator('#save-cal').click()
        assert '已保存' in page.locator('#saved-status').inner_text()
        pos=page.locator('#save-cal').bounding_box()
        heading=page.locator('#cal-title').bounding_box()
        assert pos['y']>heading['y']
        if args.capture:page.locator('#calibration').screenshot(path=base/'evidence/mobile-calibration.png')
        assert not errors,errors
        results.update({'ui':'14 steps, replay, previous/next identity, both faces, follow disabled, timeline jump, invalid settings block export, keyboard advance, A5 left PDF download and 390/320 px widths passed','browser':browser.version,'page_errors':errors})
        print(json.dumps(results,indent=2,ensure_ascii=False))
        browser.close()
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
