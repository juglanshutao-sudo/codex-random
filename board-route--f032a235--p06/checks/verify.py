"""Rebuild both books, use Chromium offline, inspect printed pages; python checks/verify.py OUTPUT."""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)

def cli(*args,ok=True):
    res=subprocess.run([sys.executable,str(ROOT/'board_route.py'),*map(str,args)],capture_output=True,text=True)
    assert (res.returncode==0)==ok,(res.stdout,res.stderr)
    return res.stdout.strip() if ok else res.stderr.strip()

def table(file):
    with file.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f,delimiter='\t'))

with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    up=tmp/'up'; day=tmp/'day'
    print(cli('build',ROOT/'examples/upstream/links.obz',up))
    print(cli('build',ROOT/'examples/daybook.obz',day))
    assert table(up/'audit.tsv')==[]
    assert 'p1 (2,2) colors → p3 (2,1) green' in cli('find',up/'index.tsv','gREEn')
    assert cli('find',day/'index.tsv','水').splitlines()==['p1 (1,1) 饮食 → p2 (2,2) 水','p1 (1,1) 饮食 → p2 (1,1) 饮品 → p4 (2,2) 水','2 条路径']
    audit=table(day/'audit.tsv')
    assert {(n['type'],n['board_id'],n['row'],n['column']) for n in audit}=={
        ('missing_image','food','2','1'),('missing_link','play','2','1'),('unnamed','play','2','3'),('unreachable','unused','0','0'),
        ('cycle','drinks','1','1'),('cycle','food','1','3'),('cycle','play','1','3')}
    with zipfile.ZipFile(ROOT/'examples/upstream/links.obz') as z:
        single=json.loads(z.read('boards/simple2.obf'))
    single_path=tmp/'test.obf'; single_path.write_text(json.dumps(single))
    assert '1 张可达板' in cli('build',single_path,tmp/'one')
    single['grid']['rows']=99; single_path.write_text(json.dumps(single))
    assert '行列应在' in cli('build',single_path,tmp/'bad',ok=False)
    assert not (tmp/'bad').exists()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1100,'height':780},offline=True)
        page=ctx.new_page()
        external=[]
        page.on('request',lambda req:external.append(req.url) if req.url.startswith(('http:','https:')) and req.resource_type!='document' else None)
        for source,count,cells in [(up,3,12),(day,4,22)]:
            url='http://localhost/books/'+source.name
            page.route(url,lambda route:route.fulfill(content_type='text/html; charset=utf-8',body=(source/'book.html').read_bytes()))
            page.goto(url); page.wait_for_selector('.sheet.active')
            assert page.locator('.sheet').count()==count and page.locator('.cell').count()==cells
            for href in page.locator('.cell.link').evaluate_all('(els)=>els.map(el=>el.hash)'):
                assert page.locator(href).count()==1
            assert page.locator('img').evaluate_all('(els)=>els.every(e=>e.complete && e.naturalWidth>0)')
            pdf=OUT/('daybook.pdf' if source==day else 'upstream.pdf')
            page.pdf(path=str(pdf),print_background=True,prefer_css_page_size=True)
            with fitz.open(pdf) as doc:
                assert len(doc)==count
                names=['Simple Board','Simple Board 2','Simple Board 3'] if source==up else ['日常沟通','饮食','活动','饮品']
                for i,p in enumerate(doc):
                    txt=p.get_text().replace(' ','')
                    assert names[i].replace(' ','') in txt,(names[i],txt)
                    assert '打印全册' not in txt
                if source==day: doc[0].get_pixmap(matrix=fitz.Matrix(.95,.95)).save(OUT/'paper.png')
        page.screenshot(path=OUT/'desktop.png')
        page.locator('#key-1-1-1').focus();page.keyboard.press('Enter')
        page.wait_for_selector('#page-2.active')
        page.locator('#find').fill('水');assert page.locator('.results li:visible').count()==2
        page.screenshot(path=OUT/'search.png')
        page.locator('.results li:visible a').nth(1).focus();page.keyboard.press('Enter')
        page.wait_for_function("document.activeElement.id==='key-4-2-2'")
        page.locator('#find').fill('香蕉');assert '未找到' in page.locator('[role=status]').inner_text()
        page.keyboard.press('Escape');assert not page.locator('.results').is_visible()
        page.locator('#boards').select_option('page-1')
        page.set_viewport_size({'width':390,'height':780});page.wait_for_selector('#page-1.active')
        page.locator('body').click(position={'x':1,'y':1});page.evaluate('window.scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=OUT/'mobile.png')
        assert external==[],external
        print('Chromium',browser.version,'offline: 7 boards, 34 slots, PDF pagination, images, keyboard, empty search, 390px layout OK')
        browser.close()
