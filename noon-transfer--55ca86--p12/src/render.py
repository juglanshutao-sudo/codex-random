"""Serve the actual offline files on loopback, export the PDF, and play both cases."""
import json
import os
from pathlib import Path
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
EVID = ROOT / "evidence" / os.environ.get("NOON_EVIDENCE","v3")


def submit(page, case, a, b, arrival, expected):
    form = page.locator('#'+case+' .route-form')
    form.locator('[name=first]').select_option(a)
    form.locator('[name=second]').select_option(b)
    form.locator('[name=arrival]').fill(arrival)
    form.locator('[type=submit]').click()
    output = form.locator('output')
    assert expected in output.inner_text(), output.inner_text()
    return output


def audit_record(page,case,clock,offset,start,end=None,want="核准"):
    form=page.locator('#'+case+' .audit-form')
    form.locator('[name=clock]').select_option(clock)
    form.locator('[name=offset]').fill(str(offset))
    form.locator('[name=firstTime]').fill(start)
    if end is not None:
        form.locator('[name=last]').fill(end)
    form.locator('[type=submit]').click()
    value=form.locator('output').inner_text()
    assert want in value,value
    return value


@contextmanager
def local_demo():
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args):
            pass
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(DEMO)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main():
    from importlib.metadata import version
    EVID.mkdir(parents=True,exist_ok=True)
    import fitz
    from PIL import Image
    result = {"playwright":version("playwright"),"cases":[],"physical_print":False}
    with local_demo() as base, sync_playwright() as p:
        chromium = os.environ.get("CHROMIUM")
        if not chromium and Path("/usr/bin/chromium").is_file():
            chromium = "/usr/bin/chromium"
        browser = p.chromium.launch(executable_path=chromium,headless=True)
        page = browser.new_page(viewport={'width':1440,'height':900})
        page.goto(base+"workbook.html")
        page.evaluate('document.fonts.ready')
        result['sheet_bounds'] = page.locator('.sheet').evaluate_all("""els => els.map(e => ({
            height:e.clientHeight, footerTop:Math.round(e.querySelector('footer').getBoundingClientRect().top-e.getBoundingClientRect().top),
            bodyBottom:Math.round(e.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom-e.getBoundingClientRect().top)
        }))""")
        assert all(s['bodyBottom']<s['footerTop'] for s in result['sheet_bounds'])
        page.pdf(path=str(DEMO/'workbook.pdf'),prefer_css_page_size=True,print_background=True,tagged=True)
        page.goto(base+"index.html")
        page.evaluate('document.fonts.ready')
        page.screenshot(path=EVID/'desktop.png')
        assert page.request.get(base+"workbook.pdf").status==200
        checks=result['audit_checks']=[]
        checks.append(submit(page,'day','L13','R22','09/23 12:32','请先核对').inner_text())
        checks.append(audit_record(page,'day','sun',-8,'09/23 11:56',want='钟源'))
        checks.append(audit_record(page,'day','mean',8,'09/23 11:56',want='偏移'))
        checks.append(audit_record(page,'day','mean',-8,'09/23 11:56'))
        submit(page,'day','L13','R22','09/23 12:31','先复核')
        out=submit(page,'day','L13','R22','09/23 12:32','稳妥')
        result['cases'].append(out.inner_text())
        page.get_by_role('button',name='夜递 · 晨报纸型').click()
        checks.append(audit_record(page,'night','sun',9,'09/24 06:10','09/24 06:12',want='偏移'))
        checks.append(audit_record(page,'night','sun',10,'09/23 06:09','09/24 06:11',want='日历'))
        checks.append(audit_record(page,'night','sun',10,'09/24 06:09','09/24 06:11'))
        page.locator('#night .audit').screenshot(path=EVID/'evidence-bench.png')
        out=submit(page,'night','N5','M21','09/24 06:05','有条件')
        result['cases'].append(out.inner_text())
        page.get_by_text('展开票据校正过程',exact=True).last.click()
        page.locator('#night .route-form output').screenshot(path=EVID/'conditional.png')
        page.locator('#night [name=offset]').fill("9")
        assert not out.inner_text() and page.locator('#night .save-ticket').is_hidden()
        checks.append("Changing clock evidence revoked both signed audit and ticket")
        page.get_by_role('button',name='日班 · 铅字盒').click()
        assert '稳妥' in page.locator('#day .route-form output').inner_text()
        checks.append('The other case retains its independently signed ticket')
        touch=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        touch.goto(base+"index.html")
        touch.get_by_role('button',name='夜递 · 晨报纸型').click()
        audit_record(touch,'night','sun',10,'09/24 06:09','09/24 06:11')
        out=submit(touch,'night','N5','M23','09/24 06:05','稳妥')
        result['cases'].append(out.inner_text())
        with touch.expect_download() as event:
            touch.locator('#night .save-ticket').click()
        event.value.save_as(EVID/'night-ticket.txt')
        saved=(EVID/'night-ticket.txt').read_text()
        assert all(s in saved for s in ['09/23 23:50','09/24 00:02','09/24 06:09','09/24 06:11','3 / 3','N5 → M23'])
        touch.locator('#night .route-form').evaluate("e => e.scrollIntoView({block:'start'})")
        assert touch.evaluate("document.documentElement.scrollWidth <= innerWidth")
        touch.screenshot(path=EVID/'touch.png')
        touch.locator('#night .reset-case').click()
        assert touch.locator('#night [name=clock]').input_value()=='' and not out.inner_text()
        assert touch.locator('#night [name=first]').input_value()=='' and touch.locator('#night .save-ticket').is_hidden()
        audit_record(touch,'night','sun',10,'09/24 06:09','09/24 06:11')
        submit(touch,'night','N5','M21','09/24 06:05','有条件')
        touch.reload()
        assert touch.locator('#day').is_visible() and touch.locator('#day [name=clock]').input_value()==''
        checks.append('Downloaded certificate, reset both records, replayed alternate route, reopened fresh')
        browser.close()
    doc=fitz.open(DEMO/'workbook.pdf')
    assert len(doc)==4
    thumbs=[]
    for i, p in enumerate(doc):
        bitmap=p.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
        img=Image.frombytes('RGB',(bitmap.width,bitmap.height),bitmap.samples)
        if i==3:
            img.save(EVID/'clock.png')
        img.thumbnail((335,474))
        thumbs.append(img)
    image=Image.new('RGB',(2*355,2*494),'#dadbd1')
    for i,img in enumerate(thumbs):
        image.paste(img,(10+(i%2)*355,10+(i//2)*494))
    image.save(EVID/'sheets.png')
    from assemble import make_montage
    result["paper_geometry"]=make_montage(DEMO/"workbook.pdf",EVID/"assembled.png")
    result["pdf_pages"]=len(doc)
    result["pdf_dimensions_points"]=[list(p.rect)[2:] for p in doc]
    (EVID/'playthrough.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print(json.dumps(result["sheet_bounds"],ensure_ascii=False))
    print("4 A4 pages; timestamp correction, day ticket, night conditional/robust routes and touch flow passed.")


if __name__=='__main__':
    main()
