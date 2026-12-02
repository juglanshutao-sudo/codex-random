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
    assert '第 01 页 第 2 行第 2 列 colors → 第 03 页 第 2 行第 1 列 green' in cli('find',up/'index.tsv','gREEn')
    assert cli('find',day/'index.tsv','水').splitlines()==['第 01 页 第 1 行第 1 列 饮食 → 第 02 页 第 2 行第 2 列 水','第 01 页 第 1 行第 1 列 饮食 → 第 02 页 第 1 行第 1 列 饮品 → 第 04 页 第 2 行第 2 列 水','2 条路径']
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
    assert '公园（目标页缺失）' in cli('find',day/'index.tsv','公园')
    test_board = dict(format='open-board-0.1',id='regression',name='Clinic',
                      grid={'rows':1,'columns':3,'order':[[1,2,3]]},
                      buttons=[dict(id=1,label='Doctor',image_id='truncated'),
                               dict(id=2,label='@@OPTIONS@@',image_id='ok'),dict(id=3,label='@@WORDS@@')],
                      images=[dict(id='truncated',data='data:image/gif;base64,R0lGODlh'),
                              dict(id='ok',data='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==')])
    single_path.write_text(json.dumps(test_board))
    special=tmp/'special'
    cli('build',single_path,special)
    assert [(r['type'],r['row'],r['column']) for r in table(special/'audit.tsv')]==[('missing_image','1','1')]
    assert [r['label'] for r in table(special/'index.tsv')]==['Doctor','@@OPTIONS@@','@@WORDS@@']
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
                if source==day:
                    for idx in (0,1,3):
                        name='paper.png' if idx==0 else f'paper-{idx+1}.png'
                        doc[idx].get_pixmap(matrix=fitz.Matrix(.95,.95)).save(OUT/name)
                    # Compare glyph positions on paper for an asymmetric coordinate.
                    boxes = {k:doc[1].search_for(k)[0] for k in ('饮品','苹果','首页','再来一些','水')}
                    assert boxes['饮品'].x0 < boxes['苹果'].x0 < boxes['首页'].x0
                    assert boxes['饮品'].y0 < boxes['再来一些'].y0
                    assert max(boxes[k].y1 for k in ('饮品','苹果','首页')) < min(boxes[k].y0 for k in ('再来一些','水'))
        page.locator('#find').fill('公园')
        assert '公园（目标页缺失）' in page.locator('.results li:visible').inner_text()
        page.locator('#find').fill('')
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
        page.set_content((special/'book.html').read_text())
        assert page.locator('.cell strong').all_inner_texts()==['Doctor','@@OPTIONS@@','@@WORDS@@']
        assert page.locator('img').count()==1 and page.locator('img').evaluate('el=>el.complete && el.naturalWidth===1')
        with fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype='pdf') as doc:
            assert all(doc[0].search_for(word) for word in ('Doctor','@@OPTIONS@@','@@WORDS@@'))
        page.set_content((day/'word-index.html').read_text())
        assert page.locator('article').count()==17
        assert page.locator('article h2').all_inner_texts().count('水')==2
        assert '目标页缺失' in page.locator('article',has=page.get_by_role('heading',name='公园',exact=True)).inner_text()
        idx_pdf=OUT/'word-index.pdf'
        page.pdf(path=str(idx_pdf),prefer_css_page_size=True)
        with fitz.open(idx_pdf) as doc:
            assert len(doc)>1
            pages=[''.join(p.get_text().split()) for p in doc]
            for w in table(day/'index.tsv'):
                assert any(''.join(w['route'].split()) in text for text in pages), w
            doc[0].get_pixmap(matrix=fitz.Matrix(.95,.95)).save(OUT/'word-index.png')
            print(f'Printed vocabulary index: {len(doc)} A4 portrait pages; all 17 routes complete on a single page each.')
        print('Broken link marked in both searches; truncated GIF audited, valid GIF decoded; literal template labels preserved in PDF.')
        assert external==[],external
        print('Chromium',browser.version,'offline: 7 boards, 34 slots, PDF pagination, images, keyboard, empty search, 390px layout OK')
        browser.close()
