"""Generate a browser PDF and verify a renamed Chinese title is physically drawn on every sheet."""
import argparse, json, shutil
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--url',default='http://127.0.0.1:8811')
parser.add_argument('--out',required=True,type=Path)
opts=parser.parse_args();opts.out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page();page.goto(opts.url);page.get_by_role('heading',name='朱砂八瓣').wait_for()
    for name in ['朱砂八瓣','湖蓝与金·三号']:
        if name!='朱砂八瓣':
            page.locator('#rename').click();page.locator('#newName').fill(name);page.locator('#naming button[value=ok]').click()
            page.get_by_role('heading',name=name).wait_for()
        with page.expect_download() as d:page.locator('#pdf').click()
        path=opts.out/('sample.pdf' if name=='朱砂八瓣' else 'renamed.pdf')
        d.value.save_as(path)
        doc=fitz.open(path);unit=72/25.4
        # Footer crop only contains the name, so text extraction alone cannot satisfy this check.
        clip=fitz.Rect(76*unit,281*unit,194*unit,290*unit)
        ink=[]
        for sheet in doc:
            assert name in sheet.get_text(),(name,sheet.number,sheet.get_text()[-100:])
            pix=sheet.get_pixmap(matrix=fitz.Matrix(2,2),clip=clip,colorspace=fitz.csGRAY)
            dark=sum(v<120 for v in pix.samples);assert dark>90,(name,sheet.number,dark)
            ink.append(dark)
        pix.save(opts.out/('sample-footer.png' if name=='朱砂八瓣' else 'renamed-footer.png'))
        print(json.dumps({'title':name,'pages':len(doc),'minInkPixels':min(ink),'maxInkPixels':max(ink),'searchablePages':len(doc)},ensure_ascii=False))
    browser.close()
