"""Independent-review regression for three real downloads, source inspection and mobile layout."""
import argparse

import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def verify(out):
    requests=[]
    class Handler(SimpleHTTPRequestHandler):
        def log_request(self, code='-', size='-'):
            requests.append([self.path,int(code)])
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=ROOT)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            p=b.new_page(viewport={'width':1440,'height':940})
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
            p.goto(url,wait_until='networkidle')
            assert p.request.get(url+p.locator('link[rel=icon]').get_attribute('href')).status==200
            def opened(page,data):
                page.locator('#file').set_input_files({'name':'input.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
                page.wait_for_function("document.querySelector('#status').textContent.startsWith('Opened')")
            def saved(page,sel):
                with page.expect_download() as d: page.locator(sel).click()
                return json.loads(d.value.path().read_text())
            opened(p,{'format':'reverse-rule-pair','version':1,'rule':90,'anchor':0,'pair':['0101011','1010010']})
            p.locator('#probeTime').fill('-6');p.locator('#probeTime').press('Tab')
            p.locator('#cell').fill('3');p.locator('#cell').press('Tab')
            p.locator('#fork').click()
            p.locator('#rule').fill('30');p.locator('#rule').press('Tab')
            matrix={}
            for view in ['source','plate','difference']:
                p.locator('#compare').select_option(view)
                expected=['0101101','1011000' if view=='source' else '1010000']
                rule=90 if view=='source' else 30
                assert p.locator('#rule').input_value()==str(rule)
                assert p.locator('#rule').is_disabled()==(view=='source')
                assert all(v==(view=='source') for v in p.locator('.truth button').evaluate_all('(buttons)=>buttons.map(b=>b.disabled)'))
                p.locator('#edit').click()
                actual=[''.join(group.locator('button').evaluate_all("(bs)=>bs.map(b=>b.getAttribute('aria-pressed')==='true'?'1':'0')")) for group in p.locator('.seedrow').all()]
                assert actual==expected
                assert p.locator('.seedrow button').first.is_disabled()==(view=='source')
                p.locator('#close').click()
                downloaded=saved(p,'#pair')
                assert downloaded['pair']==expected and downloaded['rule']==rule
                fresh=b.new_page();fresh.goto(url);opened(fresh,downloaded)
                assert saved(fresh,'#pair')==downloaded
                fresh.close()
                matrix[view]={'rule':rule,'rows':expected,'action':p.locator('#pairLabel').inner_text(),'reopened':True}
            mobile=[]
            for w in [320,390]:
                p.set_viewport_size({'width':w,'height':844})
                y=[p.locator('#'+i).bounding_box()['y'] for i in ['reverse','origin']]
                assert y[0]==y[1] and p.evaluate('document.documentElement.scrollWidth===innerWidth')
                mobile.append({'width':w,'rewindY':y[0],'originY':y[1]})
            b.close()
        server.shutdown()
    assert not errors and all(s==200 for _,s in requests)
    result={'subjects':matrix,'mobileTransport':mobile,'http':sorted(set((a,b) for a,b in requests)),'errors':errors}
    out.mkdir(parents=True,exist_ok=True)
    (out/'v2-browser.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=ROOT/'evidence')
    verify(parser.parse_args().out)
