"""End-to-end reading, touch, saving and paper slip via an actual browser."""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import product
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--evidence', type=Path, required=True)
output = parser.parse_args().evidence
output.mkdir(parents=True, exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT.parent))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
witness_terms = [['新缝的扣眼', '顶上那个红活结'], ['班表上多了个月牙', '碗上车']]
people = ['桂姨','梁青','小谷']
routes, slips, errors = [], set(), []
proofs=[['系红线的半张船票', '带铜窝印的戏衣衬布'],['月牙印的红结行李签','带两个孔的垫碗纸']]
morning_words=[[['赶得上','敲窗'],['响不响','竹篮']],[['严丝合缝','送错楼'],['鞋带','提绳']]]
paper_sample=tempfile.TemporaryDirectory()
paired={}
with sync_playwright() as p:
    binary = os.environ.get('CHROMIUM') or shutil.which('chromium')
    browser = p.chromium.launch(executable_path=binary, args=['--no-sandbox'])
    for r, route in enumerate(product(range(2), repeat=4)):
        phone = r % 2 == 1
        ctx = browser.new_context(viewport={'width':390 if phone else 1280,'height':844}, has_touch=phone)
        page = ctx.new_page()
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(url)
        def act(name):
            b = page.locator(f'[data-act="{name}"]')
            b.tap() if phone else b.click()
            page.wait_for_function('!moving')
        if r < 2:
            # JPEG extension reflects the actual encoded screenshot.
            page.screenshot(path=output / ('door-'+('mobile' if phone else 'desktop')+'.jpg'),quality=78)
        if not phone:
            page.keyboard.press('Tab')
            assert page.locator(':focus').get_attribute('data-act') == 'begin'
            page.keyboard.press('Enter')
            page.wait_for_function('!moving')
        else: act('begin')
        for i,d in enumerate(route[:3]):
            assert page.locator('.objectCard').is_visible()
            assert page.locator('.choices').count() == 0
            if i: assert witness_terms[i-1][route[i-1]] in page.locator('.witness').inner_text()
            act('flip')
            if r < 2 and i==1:
                page.reload()
                assert page.locator('.plate').inner_text()=='背面'
                assert page.locator('.choices button').count()==2
                page.screenshot(path=output / ('visit-'+('mobile' if phone else 'desktop')+'.jpg'),quality=78,full_page=True)
            act('flip')
            assert page.locator('.plate').inner_text()=='正面'
            act('choose'+str(d))
            act('ledger')
            assert page.locator('#ledger').is_visible()
            assert ('妈妈' if d else people[i]) in page.locator('.entry').nth(i).inner_text()
            page.keyboard.press('Escape')
            act('next')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert '两个袋口' in page.locator('main').inner_text()
        expected=proofs[route[0]][route[1]]
        summary=page.locator('.keepsake summary')
        assert expected in summary.inner_text()
        summary.click()
        assert page.locator('.keepsake p').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if r in (4,5):
            page.screenshot(path=output / ('returned-'+('mobile' if phone else 'desktop')+'.jpg'),quality=78,full_page=True)
        act('choose'+str(route[3]))
        page.reload()
        body = page.locator('.receipt').inner_text()
        assert ('新屋的信' if route[3]==0 else '抽屉的信') in body
        assert page.locator('tbody tr').count()==3
        for i, d in enumerate(route[:3]):
            assert page.locator('tbody tr').nth(i).locator('td').nth(1).inner_text()==('妈妈' if d else people[i])
        assert expected in page.locator('.postscript h2').inner_text()
        assert morning_words[route[0]][route[1]][route[3]] in page.locator('.postscript p').inner_text()
        if r in (4,5,13):
            paired[r]=dict(route=list(route),artifact=expected,epilogue=page.locator('.postscript p').inner_text())
            (output / f'mixed-{r:02}.txt').write_text(body)
        slips.add(body)
        if r==1:
            page.screenshot(path=output / 'receipt-mobile.jpg',quality=78,full_page=True)
        if r in (0,15):
            (output / f'route-{r:02}.txt').write_text(body)
        pdf = output / 'printed-receipt.pdf' if r==5 else Path(paper_sample.name) / 'variant.pdf'
        page.pdf(path=pdf,prefer_css_page_size=True,display_header_footer=False)
        paper = subprocess.check_output(['pdftotext','-layout',pdf,'-']).decode()
        norm=lambda t: ''.join(t.split())
        for line in body.splitlines():
            assert norm(line) in norm(paper), line
        assert '打印这张收据' not in paper and paper.count('\f')==1
        act('restart');act('cancel')
        assert page.locator('.receipt').inner_text()==body
        act('restart');act('reset')
        assert page.locator('[data-act="begin"]').is_visible()
        routes.append(dict(choices=list(route),device='touch' if phone else 'desktop',receipt=body.split('\n')[2]))
        ctx.close()
    # Corrupt/legacy records recover; write-denied environment can finish.
    ctx=browser.new_context()
    page=ctx.new_page()
    page.goto(url)
    for raw in ('{bad',json.dumps({'version':9}),json.dumps({'version':1,'stage':'visit','path':[17],'seen':False,'back':False,'ending':None})):
        page.evaluate("(raw)=>localStorage.setItem('qingpu-drawer.1369.v1',raw)",raw)
        page.reload()
        assert page.locator('[data-act="begin"]').is_visible()
    page.evaluate("() => {Storage.prototype.setItem=function(){throw Error('denied')}}")
    page.locator('[data-act="begin"]').click()
    for _ in range(3):
        for a in ('flip','choose0','next'):page.locator(f'[data-act="{a}"]').click()
    page.locator('[data-act="choose1"]').click()
    page.locator('.receipt').wait_for()
    assert '仅本次' in page.locator('#save').inner_text() and page.locator('.receipt').is_visible()
    print(browser.version)
    browser.close()
server.shutdown()
assert len(slips)==16 and not errors
assert paired[5]['route'][1:]==paired[13]['route'][1:] and paired[5]['artifact']!=paired[13]['artifact']
assert paired[4]['route'][:3]==paired[5]['route'][:3] and paired[4]['epilogue']!=paired[5]['epilogue']
(output/'paired.json').write_text(json.dumps(paired,ensure_ascii=False,indent=2)+'\n')
paper_sample.cleanup()
result=dict(routes=routes,printed_variants=16, distinct_receipts=len(slips),print_pages=1,print_all_visible_lines_matched=True,errors=errors)
(output/'readthrough.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('16/16 distinct UI routes, touch/keyboard, save reload, 3 invalid records, write-denied completion, one-page print verified')
