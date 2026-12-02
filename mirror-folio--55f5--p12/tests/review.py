"""Regression tests for the independently reported seed and import failures."""
import functools
import http.server
import json
import pathlib
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page()
        page.goto(f'http://127.0.0.1:{server.server_port}')
        page.get_by_label('Edition seed').fill('4294967295')
        page.get_by_label('Edition seed').press('Enter')
        downloads = []
        page.on('download', lambda d: downloads.append(d.suggested_filename))
        page.get_by_label('Edition seed').fill('4294967296')
        page.get_by_label('Edition seed').press('Enter')
        page.locator('#export').evaluate('(b)=>b.click()')
        page.locator('#save').evaluate('(b)=>b.click()')
        page.wait_for_timeout(150)
        blocked = page.locator('#export').is_disabled() and page.locator('#save').is_disabled() and not downloads
        page.get_by_role('button',name='Triangle',exact=True).click()
        kept_invalid = page.get_by_label('Edition seed').input_value() == '4294967296' and page.locator('#save').is_disabled()
        page.get_by_label('Edition seed').fill('12345678910')
        long_draft_rejected = page.get_by_label('Edition seed').input_value()=='12345678910' and page.locator('#save').is_disabled()
        page.get_by_label('Edition seed').fill('7')
        page.get_by_label('Edition seed').press('Enter')
        before = page.locator('#plate').inner_html()
        start = json.loads(page.locator('#mirror-folio-recipe').text_content())
        cases = [
            ('geometry',['triangle']),('ink',['garnet']),
            ('geometry',{}),('ink',{'name':'garnet'}),('seed','7'),('angle',[1]),
            ('depth',True),('seed',-1),('seed',4294967296),
            ('angle',180),('depth',97)
        ]
        rejected = []
        for key,bad in cases:
            obj = json.loads(json.dumps(start))
            obj['settings'][key] = bad
            name = key + '-' + json.dumps(bad,sort_keys=True)
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(obj).encode()})
            page.wait_for_function("document.querySelector('#file').value === ''")
            if page.locator('#plate').inner_html() == before and 'outside the supported range' in page.locator('#status').text_content():
                rejected.append(name)
        # Independently exercise a legitimate response after the rejected inputs.
        with page.expect_download() as output:
            page.get_by_role('button',name='Save settings').click()
        file = pathlib.Path(tmp)/'corrected.json'
        output.value.save_as(file)
        corrected = json.loads(file.read_text())
        report = {'stale_downloads_blocked':blocked,'invalid_draft_survived_geometry_edit':kept_invalid,'long_input_rejected_without_truncation':long_draft_rejected,
                  'rejected_import_count':len(rejected),'input_cases':len(cases),'corrected_seed':corrected['settings']['seed']}
        print(json.dumps(report),flush=True)
        assert blocked and kept_invalid and long_draft_rejected and len(cases)==len(rejected) and corrected['settings']['seed']==7
        (ROOT/'evidence/v2-retest.json').write_text(json.dumps(report,indent=2)+'\n')
        browser.close()
        server.shutdown()


if __name__=='__main__':
    run()
