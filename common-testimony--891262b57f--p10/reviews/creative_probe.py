"""Independent release-candidate probe; run from this project's directory."""
import json, os, shutil, sys, tempfile, threading
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def session():
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=Path.cwd()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        p = browser.new_page(accept_downloads=True)
        p.goto(url)
        p.set_default_timeout(6000)
        try:
            yield p, Path(work), url, browser
        finally:
            browser.close()
            server.shutdown()

def save(p, button, destination):
    with p.expect_download() as download:
        p.click(button)
    download.value.save_as(destination)

def upload(p, selector, data):
    p.locator(selector).set_input_files({'name':'material.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
if '--baseline' in sys.argv:
    with session() as (p,d,_,__):
        p.set_viewport_size({'width':360,'height':740})
        e=p.locator('#word-0');box=e.bounding_box()
        print('baseline W/H',box['width'],box['height'],'role exchange controls',p.locator('#exchange').count())
        assert box['width']<55 and not p.locator('#exchange').count()
    raise SystemExit

with session() as (a, d, url, browser):
    b=browser.new_page(accept_downloads=True);b.goto(url)
    for p in (a,b):p.click('#exchange summary')
    save(a,'#blank',d/'mother.json')
    for p in (a,b):
        p.locator('#file').set_input_files(d/'mother.json')
        p.wait_for_function("document.querySelector('#message').textContent.includes('重开')")
    for i in [0,9,14]:a.click(f'#word-{i}')
    b.click('#vb')
    for i in [4,9,14]:b.click(f'#word-{i}')
    save(a,'#sendrole',d/'a.json');save(b,'#sendrole',d/'b.json')
    incoming=json.loads((d/'b.json').read_text())
    assert incoming['positions']==[4,9,14]
    def marks(p,name):
        save(p,'#save',d/name);return json.loads((d/name).read_text())['marks']
    for case,invalid in [('own side',{**incoming,'side':0}),('source title',{**incoming,'mother':{**incoming['mother'],'title':'Other'}}),('duplicate',{**incoming,'positions':[4,4]})]:
        upload(a,'#rolefile',invalid)
        a.wait_for_function("s=>document.querySelector('#exchangeinfo').textContent.includes(s)",arg={'own side':'当前角色','source title':'作品标题','duplicate':'重复'}[case])
        assert marks(a,'reject.json')==[[0,9,14],[]]
        print(case,a.inner_text('#exchangeinfo'))
    for target,path,action in [(a,'b.json','#dismissmerge'),(a,'b.json','#applymerge'),(b,'a.json','#applymerge')]:
        target.locator('#rolefile').set_input_files(d/path)
        target.locator('#mergebox').wait_for(state='visible')
        target.click(action)
        if action=='#dismissmerge':assert marks(a,'cancel.json')==[[0,9,14],[]]
    assert marks(a,'one.json')==marks(b,'two.json')==[[0,9,14],[4,9,14]]
    a.click('#undo');assert marks(a,'undo.json')==[[0,9,14],[]]
    a.click('#redo');a.reload();a.click('#vc')
    print('merged indices',marks(a,'done.json'),'readings',a.locator('#readings p').all_text_contents())
    assert a.locator('.both').count()==2
    a.pdf(path=d/'exchange.pdf',prefer_css_page_size=True)
    windows=a.locator('#plates svg').evaluate_all("els=>els.map(el=>[...el.querySelectorAll('rect')].map(q=>q.getAttribute('x')+','+q.getAttribute('y')))")
    assert len(set(windows[1])&set(windows[2]))==2 and len(windows[1])==len(windows[2])==3
    print('mask windows',windows)
    a.set_viewport_size({'width':360,'height':740});a.click('#va')
    box=a.locator('#word-0').bounding_box();print('360px cell',box['width'],box['height'])
