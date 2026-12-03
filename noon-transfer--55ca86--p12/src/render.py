"""Produce the print artifact and play through four submissions, without a server."""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
EVID = ROOT / "evidence" / os.environ.get("NOON_EVIDENCE","v2")


def submit(page, case, a, b, arrival, expected):
    form = page.locator('#'+case+' form')
    form.locator('[name=first]').select_option(a)
    form.locator('[name=second]').select_option(b)
    form.locator('[name=arrival]').fill(arrival)
    form.get_by_role('button').click()
    output = form.locator('output')
    assert expected in output.inner_text(), output.inner_text()
    return output


def main():
    from importlib.metadata import version
    EVID.mkdir(parents=True,exist_ok=True)
    import fitz
    from PIL import Image, ImageOps, ImageDraw
    result = {"playwright":version("playwright"),"cases":[],"physical_print":False}
    with sync_playwright() as p:
        chromium = os.environ.get("CHROMIUM")
        if not chromium and Path("/usr/bin/chromium").is_file():
            chromium = "/usr/bin/chromium"
        browser = p.chromium.launch(executable_path=chromium,headless=True)
        page = browser.new_page(viewport={'width':1440,'height':900})
        page.set_content((DEMO/"workbook.html").read_text())
        page.evaluate('document.fonts.ready')
        result['sheet_bounds'] = page.locator('.sheet').evaluate_all("""els => els.map(e => ({
            height:e.clientHeight, footerTop:Math.round(e.querySelector('footer').getBoundingClientRect().top-e.getBoundingClientRect().top),
            bodyBottom:Math.round(e.querySelector('footer').previousElementSibling.getBoundingClientRect().bottom-e.getBoundingClientRect().top)
        }))""")
        assert all(s['bodyBottom']<s['footerTop'] for s in result['sheet_bounds'])
        page.pdf(path=str(DEMO/'workbook.pdf'),prefer_css_page_size=True,print_background=True,tagged=True)
        page.set_content((DEMO/"index.html").read_text())
        page.evaluate('document.fonts.ready')
        page.screenshot(path=EVID/'desktop.png')
        submit(page,'day','L13','R22','09/23 12:31','先复核')
        out=submit(page,'day','L13','R22','09/23 12:32','稳妥')
        result['cases'].append(out.inner_text())
        page.get_by_role('button',name='夜递 · 晨报纸型').click()
        out=submit(page,'night','N5','M21','09/24 06:05','有条件')
        result['cases'].append(out.inner_text())
        page.get_by_text('展开票据校正过程',exact=True).last.click()
        page.locator('#night output').screenshot(path=EVID/'conditional.png')
        touch=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        touch.set_content((DEMO/"index.html").read_text())
        touch.get_by_role('button',name='夜递 · 晨报纸型').click()
        out=submit(touch,'night','N5','M23','09/24 06:05','稳妥')
        result['cases'].append(out.inner_text())
        touch.locator('#night form').evaluate("e => e.scrollIntoView({block:'start'})")
        assert touch.evaluate("document.documentElement.scrollWidth <= innerWidth")
        touch.screenshot(path=EVID/'touch.png')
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
    result["pdf_pages"]=len(doc)
    result["pdf_dimensions_points"]=[list(p.rect)[2:] for p in doc]
    (EVID/'playthrough.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print(json.dumps(result["sheet_bounds"],ensure_ascii=False))
    print("4 A4 pages; timestamp correction, day ticket, night conditional/robust routes and touch flow passed.")


if __name__=='__main__':
    main()
