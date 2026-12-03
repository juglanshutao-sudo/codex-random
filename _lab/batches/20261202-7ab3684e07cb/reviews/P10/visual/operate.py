"""Run with the frozen project path as argv[1]. Artifacts are beside this script."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import hashlib, io, json, sys, threading
from PIL import Image
from playwright.sync_api import sync_playwright

out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
threading.Thread(target=server.serve_forever,daemon=True).start()
def emit(**vals):print(json.dumps(vals,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1024,'height':768});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function("document.querySelectorAll('.thumb[src]').length===3")
    def download():
        with page.expect_download() as dl:page.click('#download')
        item=dl.value;raw=item.path().read_bytes();return item.suggested_filename,Image.open(io.BytesIO(raw)).size,hashlib.sha256(raw).hexdigest()
    def info():return page.locator('#dimensions').inner_text()
    for i in (2,0,1):
        page.locator('.plate').nth(i).click();page.wait_for_function(f"document.querySelector('#plate').dataset.params==='{i}/5/2'")
        full=download();page.locator('#scale').focus();page.keyboard.press('End')
        big=info();page.keyboard.press('Home');small=info();tiny=download()
        assert full==tiny and full[1]==(640,480);emit(plate=i+1,near=big,far=small,export=full)
        page.locator('#plate').screenshot(path=out/f'far-{i+1}.png')
    page.click('summary');page.focus('#sigmaH');page.keyboard.press('End');page.wait_for_function("document.querySelector('#plate').dataset.params==='1/5/5'")
    changed=download()
    assert changed[2]!=full[2]
    emit(customFile=changed,caption=page.locator('.mountfoot').inner_text(),parameter=page.locator('#highN').inner_text())
    page.click('#near');page.screenshot(path=out/'edited-proof.png',full_page=True)
    page.click('#reset');page.wait_for_function("document.querySelector('#plate').dataset.params==='1/5/2'")
    assert full==download();page.set_viewport_size({'width':320,'height':568});page.locator('.plate').nth(0).click()
    page.wait_for_function("document.querySelector('#plate').dataset.params==='0/5/2'")
    page.click('#far');page.screenshot(path=out/'mobile-far.png',full_page=True)
    emit(mobileFar=info(),documentWidth=page.evaluate('document.documentElement.scrollWidth'),viewport=page.evaluate('innerWidth'))
    page.focus('#scale');page.keyboard.press('ArrowRight');emit(mobileStep=info(),scale=page.locator('#scale').input_value(),pageErrors=errors)
    assert not errors;browser.close()
server.shutdown()
