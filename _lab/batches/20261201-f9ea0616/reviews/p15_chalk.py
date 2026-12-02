"""Independent signed-offset/stock oracle and print-to-PDF metrology of downloaded SVG."""
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import fitz
from playwright.sync_api import expect, sync_playwright

# None selects the browser installed by Playwright.
chromium = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")


ROOT=Path(__file__).resolve().parents[4]/'curtain-match--f9ea--p15'
base=json.loads((ROOT/'examples/studio.json').read_text())
# Expected conflicts computed from basic interval overlap and half-repeat arithmetic.
cases=[
    ([0,6120,2880,9000], []),
    ([0,6120.0025,2880,9000], [('join',1,2,.0025),('join',2,3,-.0025)]),
    ([0,6480,2880,9000], [('join',1,2,360),('join',2,3,360),('overlap',2,4,80)]),
    ([720,6840,3600,9720], [('overrun',4,320)]),
    ([1,6121,2881,9001], [('heading',1,1)]),
    ([0,0,0,0], [('join',1,2,360),('join',2,3,360),('join',3,4,360)]+
        [('overlap',p,q,2600) for p in range(1,5) for q in range(p+1,5)])]
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for starts, expected in cases:
        file=d/'case.json'
        file.write_text(json.dumps(base|{'chalkStarts':starts}))
        proc=subprocess.run(['node',str(ROOT/'cut.js'),str(file)],capture_output=True,text=True)
        assert proc.returncode==(2 if expected else 0)
        q=json.loads(proc.stdout)['chalkCheck']; assert q['ok']==(not expected)
        actual=[]
        for v in q['violations']:
            if v['kind'] in ('join','overlap'):
                actual.append((v['kind'],v['from'],v['to'],v.get('difference',v.get('amount'))))
            else:
                actual.append((v['kind'],v['panel'],v.get('difference',v.get('amount'))))
        assert sorted(expected)==sorted(actual),(starts,expected,actual)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chromium,args=['--no-sandbox'])
        pg=browser.new_page(viewport={'width':390,'height':844})
        def serve(route):
            name=Path(urlsplit(route.request.url).path).name or 'index.html'
            path=(d if name in ('actual.svg','print.html') else ROOT)/name
            if path.is_file():route.fulfill(path=path,content_type=mimetypes.guess_type(path)[0])
            else:route.fulfill(status=404)
        pg.route('http://localhost:4173/**',serve); pg.goto('http://localhost:4173/')
        pg.locator('#audit').check(); assert 'verified' in pg.locator('#markStatus').inner_text()
        pg.locator('#marks').fill('0 6120.0025 2880 9000')
        issues=pg.locator('#markIssues').inner_text()
        assert '+0.0025 mm' in issues and '-0.0025 mm' in issues
        pg.locator('#marks').fill('0 6180 2880 9000')
        with pg.expect_download() as dl:pg.locator('#save').click()
        saved=d/'saved.json';dl.value.save_as(saved)
        assert json.loads(saved.read_text())['chalkStarts']==[0,6180,2880,9000]
        pg.select_option('#example','manila'); pg.locator('#file').set_input_files(saved)
        expect(pg.locator('#marks')).to_have_value('0 6180 2880 9000')
        expect(pg.locator('#audit')).to_be_checked()
        expect(pg.locator('#markIssues')).to_contain_text('+60 mm')
        expect(pg.locator('#markIssues')).to_contain_text('-60 mm')
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        pdf=d/'mobile-job.pdf';pg.pdf(path=pdf,print_background=True,prefer_css_page_size=True)
        with fitz.open(pdf) as doc: lines=' '.join(p.get_text() for p in doc)
        assert 'Chalk marks conflict' in lines and '+60 mm' in lines and 'Bottom fold' in lines
        with pg.expect_download() as dl: pg.locator('#saveMarks').click()
        proof=d/'actual.svg';dl.value.save_as(proof)
        root=ET.parse(proof).getroot()
        assert sum(e.get('stroke')=='#b13220' for e in root.iter())==2
        pg.locator('#resetMarks').click();assert 'verified' in pg.locator('#markStatus').inner_text()
        # No page fit: place the downloaded SVG at intrinsic dimensions and print at 100%.
        (d/'print.html').write_text('<style>@page{size:A4;margin:0}body{margin:0}</style><img src="actual.svg">')
        pg.goto('http://localhost:4173/print.html')
        pg.pdf(path=d/'scale.pdf',print_background=True,prefer_css_page_size=True,scale=1)
        with fitz.open(d/'scale.pdf') as doc:
            ruler=[path for path in doc[0].get_drawings() if path['color'] and
                   all(abs(v-k/255)<.005 for v,k in zip(path['color'],(55,74,61)))]
            assert len(ruler)==1,len(ruler)
            width_mm=ruler[0]['rect'].width*25.4/72
            assert abs(width_mm-25)<.04,width_mm
        print(f'PASS {len(cases)} independent chalk counterexamples, edited/saved/reopened on 390px, two red seams in checked SVG, read fresh ticket PDF; 1000 mm ruler physically spans {width_mm:.5f} PDF mm at 100%.')
