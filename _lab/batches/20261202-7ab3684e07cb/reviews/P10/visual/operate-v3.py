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
    import time,hashlib,tempfile
    def dl(tab,button):
        with tab.expect_download() as file:tab.click(button)
        return file.value.suggested_filename,file.value.path().read_bytes()
    def ready(tab):
        tab.wait_for_function("document.querySelectorAll('.thumb[src]').length===3 && !document.querySelector('#download').disabled")
    ready(page);page.locator('.plate').nth(1).click();page.click('summary');page.focus('#sigmaH');page.keyboard.press('End')
    page.wait_for_function("document.querySelector('#plate').dataset.params==='1/5/5'")
    labelAfterH=page.locator('#edition').inner_text();assert '原版' not in labelAfterH and '5' in labelAfterH
    page.focus('#sigmaL');page.keyboard.press('Home');page.wait_for_function("document.querySelector('#plate').dataset.params==='1/2/5'")
    page.focus('#scale');page.keyboard.press('Home')
    for _ in range(15):page.keyboard.press('ArrowRight')
    expected=dl(page,'#download');recipe=dl(page,'#saveRecipe')
    emit(recipe=json.loads(recipe[1]),originalFixH=labelAfterH,label=page.locator('#edition').inner_text(),png=hashlib.sha256(expected[1]).hexdigest())
    assert json.loads(recipe[1])['scale']==23
    page.locator('.plate').nth(0).click();page.wait_for_function("document.querySelector('#plate').dataset.params==='0/5/2'")
    assert '原版' in page.locator('#edition').inner_text()
    other=browser.new_page(viewport={'width':320,'height':680})
    other.goto(f'http://127.0.0.1:{server.server_port}/');ready(other)
    def load(payload):other.locator('#recipeFile').set_input_files({'name':'study.json','mimeType':'application/json','buffer':payload})
    load(recipe[1]);other.wait_for_function("document.querySelector('#scale').value==='23' && !document.querySelector('#download').disabled")
    outPNG=dl(other,'#download');assert expected==outPNG
    bad=json.loads(recipe[1]);bad['scale']=131;load(json.dumps(bad).encode());other.wait_for_function("document.querySelector('#status').textContent.includes('未打开')")
    assert dl(other,'#download')==expected
    other.screenshot(path=out/'v3-reopened-custom.png',full_page=True)
    other.click('#reset');other.wait_for_function("document.querySelector('#plate').dataset.params==='1/5/2'");assert '原版' in other.locator('#edition').inner_text()
    emit(reopenedPixels=True,badRecipeAtomic=True,reset=other.locator('#edition').inner_text())
    # First collect the anonymous visible stimuli. A reviewer writes their observations
    # before the second shuffled presentation. Export checks use pixel hashes, not plate metadata.
    samples=out/'v3-stimuli';samples.mkdir(exist_ok=True)
    other.click('#startReading')
    hashes={}
    for i in range(9):
        other.wait_for_function("!document.querySelector('#blindPlate').hidden && !document.querySelector('#answerNext').disabled")
        el=other.locator('#blindPlate');key=hashlib.sha256(el.evaluate("e=>e.toDataURL()").encode()).hexdigest()
        hashes[key]=i;el.screenshot(path=samples/f'{i+1}.png');other.press('#answer','Enter')
    assert len(hashes)==9
    jsonFile=out/'v3-observations-input.json'
    if jsonFile.exists():
        inputs=json.loads(jsonFile.read_text())
        if set(inputs)!=set(hashes):inputs={}
    else:inputs={}
    (samples/'mapping.json').write_text(json.dumps(hashes,indent=2))
    emit(waiting='Enter own descriptions by stimulus hash in v3-observations-input.json')
    for attempt in range(270):
        if jsonFile.exists():
            inputs=json.loads(jsonFile.read_text())
            if set(inputs)==set(hashes):break
        time.sleep(1)
    assert set(inputs)==set(hashes)
    other.click('#closeReading');other.click('#startReading');byOrder=[]
    for i in range(9):
        other.wait_for_function("!document.querySelector('#blindPlate').hidden && !document.querySelector('#answerNext').disabled")
        assert other.locator('#observations').inner_text()==''
        key=hashlib.sha256(other.locator('#blindPlate').evaluate('e=>e.toDataURL()').encode()).hexdigest()
        response=inputs[key];byOrder.append(response);other.fill('#answer',response);other.press('#answer','Enter')
    title,raw=dl(other,'#exportReading');doc=json.loads(raw);assert len(doc['answers'])==9
    assert [r['response'] for r in doc['answers']]==byOrder and len({(r['plate'],r['width']) for r in doc['answers']})==9
    (out/'v3-record-export.json').write_bytes(raw);other.screenshot(path=out/'v3-completed-mobile.png')
    emit(allRecorded=True,widths=sorted({r['width'] for r in doc['answers']}),viewport=other.evaluate('innerWidth'),bodyWidth=other.evaluate('document.documentElement.scrollWidth'),uncaught=errs)
    browser.close()
server.shutdown()
