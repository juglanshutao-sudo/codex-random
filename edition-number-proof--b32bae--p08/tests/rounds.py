"""Chromium checks for round-trip source cells and publisher revision handoff."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright
from revision_checks import check_revision

base = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=['before', 'v2', 'v3'])
parser.add_argument('--evidence', type=Path)
args = parser.parse_args()
sample = (base/'examples/editions.csv').read_text(encoding='utf-8')
padded = '  978-0-12-340101-4  '
def csv_bytes(rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()
def sha(content):
    return hashlib.sha256(content).hexdigest()
def upload(page, selector, name, content):
    page.locator(selector).set_input_files({'name':name,'mimeType':'text/csv','buffer':content})
def export(page, selector, target):
    with page.expect_download() as d:
        page.locator(selector).click()
    d.value.save_as(target)
def inspect(stage, dest, url, browser):
    page=browser.new_page(viewport={'width':390,'height':844})
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url); page.locator('.slip').first.wait_for()
    rows=list(csv.DictReader(io.StringIO(sample)))
    rows[0]['cover_isbn']=padded
    rows[0]['price_addon']=' 53900 '
    rows[1]['title']=' 海岸线手记 '
    raw=csv_bytes(rows)
    page.locator('#import').click()
    page.locator('#xmlfile').set_input_files(base/'examples/teaching-ranges.xml')
    upload(page,'#csvfile','first-pass.csv',raw)
    page.locator('#submit').click()
    page.locator('#importer').wait_for(state='hidden')
    export(page,'#json',dest/'first-pass.json')
    export(page,'#print',dest/'first-pass.html')
    data=json.loads((dest/'first-pass.json').read_text())
    reopen=browser.new_page()
    reopen.goto(url+'export/first-pass.html')
    saved=data['editions'][0]
    result={'stage':stage,'browser':browser.version,'input_repr':repr(padded),
            'json_repr':repr(saved['cover_isbn']),'json_raw_preserved':saved['cover_isbn']==padded,
            'html_raw_preserved':padded in reopen.locator('article').first.text_content(),
            'isbn13':saved['numbers']['cover_isbn']['isbn13'],
            'normalized_owner':saved['numbers']['cover_isbn']['matched_skus'],
            'input_hash_matches':data['files']['csv']['sha256']==sha(raw),
            'revision_action_available':page.locator('#revision-open').count()>0}
    reopen.close()
    if stage=='before':
        assert not result['json_raw_preserved'] and not result['html_raw_preserved']
    else:
        assert result['json_raw_preserved'] and result['html_raw_preserved']
        assert saved['raw']['price_addon']==' 53900 ' and data['editions'][1]['raw']['title']==' 海岸线手记 '
        assert saved['numbers']['cover_isbn']['isbn13']=='9780123401014' and saved['numbers']['cover_isbn']['matched_skus']==['COAST-HB']
        assert saved['issues']==[i for i in saved['issues'] if i['code']=='other_sku'] and len(saved['issues'])==1
        assert page.locator('.original[data-field="cover_isbn"]').text_content()==padded
        assert '前 2、后 2' in page.locator('.check').nth(1).inner_text()
        page.locator('#next-edition').click()
        assert page.locator('.detail-title .meta').inner_text()=='COAST-PB'
        page.locator('#next-edition').click()
        assert page.locator('.detail-title .meta').inner_text()=='FIELD-01'
        assert '相符' in page.locator('.edition[aria-current=true]').inner_text()
        page.locator('#prev-edition').click()
        page.locator('#prev-edition').click()
        assert page.locator('#prev-edition').is_disabled()
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        page.screenshot(path=dest/'mobile.png',full_page=True)
        page.set_viewport_size({'width':1400,'height':1000})
        page.screenshot(path=dest/'desktop.png',full_page=True)
        result['mobile_steps']=['COAST-HB','COAST-PB','FIELD-01','COAST-PB','COAST-HB']
    if stage=='v3':
        result.update(check_revision(page,browser,dest,url,rows,raw,base/'examples/editions-revised.csv'))
    result['page_errors']=errors
    assert not errors
    (dest/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as driver:
    dest=args.evidence or Path(tmp)
    dest.mkdir(parents=True,exist_ok=True)
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self,path):
            if path.startswith('/export/') and Path(path).name in {'first-pass.html','handoff.html'}:
                return str((dest/Path(path).name).resolve())
            return super().translate_path(path)
        def log_message(self,*args):
            pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(base))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            browser=driver.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            inspect(args.stage,dest,f'http://127.0.0.1:{server.server_port}/',browser)
            browser.close()
        finally:
            server.shutdown()

