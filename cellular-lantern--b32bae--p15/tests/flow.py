"""Exercise production UI. Run from the project root."""
from pathlib import Path
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
evidence=base/'evidence'
samples=base/'samples'
class SilentFiles(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SilentFiles,directory=str(base)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':940},device_scale_factor=1)
    errors=[]
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(url)
    page.wait_for_function("document.querySelector('#object').width>300")
    page.screenshot(path=evidence/'desktop.png',full_page=True)
    page.get_by_role('button',name='Spool',exact=True).click()
    page.locator('#add').click()
    page.locator('#remove').click()
    point=page.locator('#editor circle').nth(4).bounding_box()
    x,y=point['x']+point['width']/2,point['y']+point['height']/2
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+8,y+1,steps=4);page.mouse.up()
    page.locator('#height').fill('180');page.locator('#height').press('Tab')
    page.locator('#paperTab').click()
    page.locator('#name').fill('Moss spindle');page.locator('#name').press('Tab')
    page.get_by_role('button',name='Moss',exact=True).click()
    page.locator('#layers').fill('31');page.locator('#layers').press('Tab')
    assert page.locator('#layers').input_value()=='32' and 'even' in page.locator('#notice').inner_text()
    page.locator('#layers').fill('40');page.locator('#layers').press('Tab')
    page.locator('#pitch').fill('16');page.locator('#pitch').press('Tab')
    page.locator('#angle').focus();page.keyboard.press('ArrowLeft')
    assert page.locator('#angleVal').inner_text()=='359°'
    page.keyboard.press('Home');page.keyboard.press('End')
    page.locator('#object').focus();page.keyboard.press('ArrowRight')
    with page.expect_download() as info: page.locator('#save').click()
    sample=samples/'moss-spindle.plica.json'
    info.value.save_as(sample)
    d=json.loads(sample.read_text());assert d['name']=='Moss spindle' and d['layers']==40 and d['pitch']==16 and d['palette']=='Moss'
    page.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{'})
    assert 'Could not open' in page.locator('#notice').inner_text()
    page.reload();assert page.locator('#stageName').inner_text()=='Moss spindle'
    page.locator('#file').set_input_files(sample)
    assert page.locator('#stageSpec').inner_text()=='40 leaves · 16 mm pitch'
    page.locator('#packet').click()
    meta=[]
    for i in range(4):
        with page.expect_download() as info: page.locator('#pages button').nth(i).click()
        dest=samples/('sheet-'+str(i+1)+'.svg');info.value.save_as(dest);svg=ET.parse(dest).getroot()
        assert svg.get('width')=='210mm' and svg.get('height')=='297mm'
        meta.append({'sheet':i+1,'title':svg.find('{*}title').text,'bytes':dest.stat().st_size})
    page.evaluate("window.print = () => window.printInvoked = true")
    page.locator('#print').click()
    assert page.evaluate("window.printInvoked && document.querySelectorAll('.printpage').length === 4")
    page.pdf(path=samples/'moss-spindle-A4.pdf',print_background=True,prefer_css_page_size=True)
    phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone.goto(url)
    phone.wait_for_function("document.querySelector('#object').width>200")
    assert phone.evaluate('document.documentElement.scrollWidth === innerWidth')
    phone.screenshot(path=evidence/'mobile.png',full_page=True)
    phone.locator('#paperTab').tap();phone.get_by_role('button',name='Ochre',exact=True).tap()
    assert phone.locator('#stagePalette').inner_text().startswith('OCHRE')
    browser.close()
assert not errors,errors
print(json.dumps({'desktop':[1360,940],'mobile':[390,844],'restoredName':d['name'],'layers':d['layers'],'phaseChecks':'odd rejected; load parse failure recovered','exports':meta,'pageErrors':errors},indent=2))
