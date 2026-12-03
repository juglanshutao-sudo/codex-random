"""Exercise the offline product through Chromium. Run from any directory."""
import argparse
import csv
import hashlib
import io
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import shutil
import tempfile
import urllib.request
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--evidence', type=Path, help='Save screenshots, actual downloads and test results')
parser.add_argument('--official', action='store_true', help='Also test the current agency XML in memory')
args = parser.parse_args()

def run(p, dest, url):
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),
                                args=['--no-sandbox','--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width':1400,'height':1000},device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url+'/')
    page.locator('.slip').first.wait_for(timeout=8000)
    assert '7 个版次' in page.locator('#summary').inner_text()
    page.screenshot(path=dest/'desktop.png',full_page=True)
    assert 'COAST-PB' in page.locator('.callout').inner_text()
    page.locator('[data-sku="COAST-PB"]').click()
    assert 'COAST-HB' in page.locator('.callout').inner_text()
    page.locator('summary').click()
    assert '命中' in page.locator('.trace').inner_text()
    page.locator('[data-filter="ok"]').click()
    assert page.locator('.edition').count() == 2
    assert page.locator('.edition[aria-current=true]').get_attribute('data-sku') == 'FIELD-01'
    page.locator('#search').fill('absent')
    assert page.locator('#empty').is_visible()
    # Export still includes the entire manifest when zero rows are visible.
    with page.expect_download() as d:
        page.locator('#json').click()
    d.value.save_as(dest/'issues.json')
    report = json.loads((dest/'issues.json').read_text())
    assert report['summary'] == {'editions':7,'needs_review':5}
    assert report['files']['csv']['sha256'] == hashlib.sha256((base/'examples/editions.csv').read_bytes()).hexdigest()
    assert report['files']['xml']['sha256'] == hashlib.sha256((base/'examples/teaching-ranges.xml').read_bytes()).hexdigest()
    swaps = {i['expected_sku']:i['matched_skus'] for i in report['issues'] if i['code']=='other_sku'}
    assert swaps == {'COAST-HB':['COAST-PB'],'COAST-PB':['COAST-HB']}
    assert {i['code'] for i in report['issues']} == {'other_sku','registrant_unconfirmed','missing','checksum'}
    with page.expect_download() as d:
        page.locator('#print').click()
    d.value.save_as(dest/'proof.html')
    reopened=browser.new_page()
    reopened.goto(url+'/test-export/proof.html')
    assert reopened.locator('article').count() == 7
    assert 'COAST-PB' in reopened.locator('article').first.inner_text()
    assert 'DEMO-042' in reopened.locator('body').inner_text()
    reopened.emulate_media(media='print')
    assert not reopened.get_by_role('button').is_visible()
    reopened.pdf(path=dest/'proof.pdf',format='A4',prefer_css_page_size=True)
    reopened.close()
    xml = (base/'examples/teaching-ranges.xml').read_bytes()
    csv_data = (base/'examples/editions.csv').read_bytes()
    def inputs(x, c):
        page.locator('#xmlfile').set_input_files({'name':'ranges.xml','mimeType':'text/xml','buffer':x})
        page.locator('#csvfile').set_input_files({'name':'editions.csv','mimeType':'text/csv','buffer':c})
        page.locator('#submit').click()
    page.locator('#import').click()
    inputs(b'<wrong/>',csv_data)
    page.locator('#failure').get_by_text('XML',exact=False).wait_for()
    assert page.locator('#serial').text_content()=='DEMO-042'
    inputs(xml,csv_data.replace(b'COAST-PB',b'COAST-HB'))
    page.wait_for_function("document.querySelector('#failure').textContent.includes('SKU 重复')")
    inputs(xml,csv_data)
    page.locator('#importer').wait_for(state='hidden')
    assert 'editions.csv' == page.locator('#dataset').inner_text()
    # Correct the two real, independent scan cells. Re-import the revised publisher file.
    rows=list(csv.DictReader(io.StringIO(csv_data.decode())))
    for row in rows[:2]:
        row['scan_ean'] = row['registered_isbn']
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    page.locator('#import').click()
    inputs(xml,stream.getvalue().encode())
    page.locator('#importer').wait_for(state='hidden')
    assert '3 个待复核' in page.locator('#summary').inner_text()
    checks=page.evaluate("""() => {
      const s=parseSnapshot(teachingSample.xml), files=parseManifest(teachingSample.csv);
      const out={};
      const run=(a,b={})=>reconcile([{...files[0],...a},{...files[1],...b}],s)[0];
      out.otherCover=run({cover_isbn:files[1].registered_isbn}).issues.some(i=>i.field==='cover_isbn'&&i.matched_skus[0]==='COAST-PB');
      out.duplicate=run({},{registered_isbn:files[0].registered_isbn}).issues.some(i=>i.code==='duplicate_registration'&&i.matched_skus.length===2);
      out.expectedUnavailable=run({registered_isbn:""}).issues.some(i=>i.field==="cover_isbn"&&i.code==="expected_unverified");
      out.sharedAssignment=run({},{registered_isbn:files[0].registered_isbn}).issues.some(i=>i.field==="cover_isbn"&&i.code==="ambiguous_owner");
      out.unlisted=run({scan_ean:files[2].registered_isbn}).issues.some(i=>i.code==='unknown_owner');
      out.addonSeparate=run({scan_ean:files[0].registered_isbn+'53900',price_addon:'5E+04'}).issues.some(i=>i.code==='format')&&run({price_addon:'bad'}).issues.some(i=>i.code==='addon_format');
      out.displayHyphens=run({cover_isbn:'9780-123401014'}).issues.some(i=>i.code==='display_hyphens');
      out.wrongPrefix=identify('4006381333931',true).error==='prefix';
      out.csvQuotes=parseManifest('sku,title,binding,registered_isbn,cover_isbn,scan_ean\\r\\nX,"a,b""c",PB,,,')[0].title==='a,b"c';
      try{parseSnapshot(teachingSample.xml.replace('2500000-2999999','2499999-2999999'));out.overlap=false;}catch(e){out.overlap=e.message.includes('相交');}
      return out;
    }""")
    assert all(checks.values()), checks
    page.locator('#help').click();page.locator('#reset').click()
    page.locator('#guide').wait_for(state='hidden')
    page.set_viewport_size({'width':390,'height':844});page.evaluate('scrollTo(0,0)')
    page.screenshot(path=dest/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('[data-sku="SAND-02"]').click()
    assert '校验位错误' in page.locator('.badge').inner_text()
    data={'browser':browser.version,'demo_summary':report['summary'],'swap_matches':swaps,'fix_and_reimport_needs_review':3,'extra_assertions':checks,
          'screens':[{'file':'desktop.png','viewport':[1400,1000]},{'file':'mobile.png','viewport':[390,844]}],
          'print_reopened_articles':7,'page_errors':errors}
    assert not errors, errors
    if args.official:
        endpoint='https://www.isbn-international.org/export_rangemessage.xml'
        with urllib.request.urlopen(endpoint,timeout=30) as response:
            real=response.read()
        # Only input hash/header and one known specimen's result are retained.
        data['agency_check']=page.evaluate("""text=>{
          const s=parseSnapshot(text), n=identify('0-306-40615-2');
          const parts=segment(n.isbn13,s).parts;
          return {serial:s.serial,date:s.date,group_count:Object.keys(s.groups).length,specimen:parts.join('-')};
        }""",real.decode('utf-8-sig'))
        assert data['agency_check']['specimen']=='978-0-306-40615-7'
        data['agency_check'].update(url=endpoint,sha256=hashlib.sha256(real).hexdigest(),bytes=len(real))
    (dest/'v1-results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data,ensure_ascii=False,indent=2))
    browser.close()

with tempfile.TemporaryDirectory() as temporary, sync_playwright() as p:
    dest=args.evidence or Path(temporary)
    dest.mkdir(parents=True,exist_ok=True)
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            if path == '/test-export/proof.html':
                return str((dest/'proof.html').resolve())
            return super().translate_path(path)
        def log_message(self, *args):
            pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(base))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(p,dest,f'http://127.0.0.1:{server.server_port}')
        finally:
            server.shutdown()
