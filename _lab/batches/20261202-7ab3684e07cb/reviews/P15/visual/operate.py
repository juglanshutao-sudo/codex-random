from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json,io,wave
import numpy as np
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
def emit(**values):print(json.dumps(values,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1024,'height':768})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    import csv,base64
    def get(s):return page.locator(s).inner_text()
    def download(s):
        with page.expect_download() as dl:page.click(s)
        return dl.value.path().read_bytes()
    for k,v in dict(name='四列练习用图',width='4',height='11',span='3',origin='-4',steps='2 -1').items():page.fill('#'+k,v)
    page.click('#controls button');page.click('#symbol');assert get('#title')=='四列练习用图'
    doc=json.loads(download('#json'));csvdata=download('#csv').decode()
    rows=list(csv.DictReader(io.StringIO(csvdata)))
    totals=[0]*4
    for row in rows:
        i=int(row['column']);a,z=int(row['start_hole']),int(row['end_hole']);assert a==totals[i];totals[i]=z
    assert totals==[11]*4
    page.fill('#needle',str(len(rows)));page.press('#needle','Tab')
    emit(count=len(rows),coverage=totals,last=get('#readout'),shape=get('#shape'))
    page.set_viewport_size({'width':320,'height':568});page.screenshot(path=out/'mobile-custom.png',full_page=True)
    raw=download('#svg');(out/'custom-export.svg').write_bytes(raw)
    exported=browser.new_page(viewport={'width':560,'height':680})
    exported.route('**/review-export.svg',lambda route:route.fulfill(body=raw,content_type='image/svg+xml'))
    exported.goto(f'http://127.0.0.1:{server.server_port}/review-export.svg')
    boxes=exported.evaluate("""()=>{const s=document.documentElement;const vb=s.viewBox.baseVal;
    return {width:vb.width, clipped:[...s.querySelectorAll('text')].map(t=>({s:t.textContent,right:t.getBBox().x+t.getBBox().width})).filter(t=>t.right>vb.width+.01)} }""")
    emit(exportedBounds=boxes)
    exported.goto(f'http://127.0.0.1:{server.server_port}/')
    exported.set_content(f'<img src="http://127.0.0.1:{server.server_port}/review-export.svg" width="245">')
    exported.locator('img').screenshot(path=out/'download-opened.png')
    page.select_option('#preset','1')
    page.locator('#file').set_input_files({'name':'custom.json','mimeType':'application/json','buffer':json.dumps(doc,ensure_ascii=False).encode()})
    page.wait_for_function("document.querySelector('#title').textContent==='四列练习用图'")
    assert download('#csv').decode()==csvdata;emit(roundtrip=True,pageErrors=errs)
    browser.close()
server.shutdown()
