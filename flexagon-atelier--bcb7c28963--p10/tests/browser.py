"""Run in project root. Exports through the real UI into evidence/."""
import json
import functools
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent.parent
out=base/'evidence'
out.mkdir(exist_ok=True)
server=ThreadingHTTPServer(('127.0.0.1',0), functools.partial(SimpleHTTPRequestHandler,directory=str(base)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':940},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url)
    page.locator('#artboard [data-slot]').first.wait_for()
    page.screenshot(path=out/'desktop.png',full_page=True)
    before=page.locator('#artboard').inner_html()
    page.locator('[data-face="1"]').click()
    page.locator('[data-slot="4"]').focus()
    page.keyboard.press('Enter')
    assert page.locator('#toolIndex').inner_text()=='B / 05'
    page.locator('[data-motif="3"]').click()
    page.locator('[data-ink="2"]').click()
    page.locator('#rotate').click()
    page.locator('#mark').fill('R5')
    page.locator('#project').fill('回读样张')
    page.locator('#ids').check()
    with page.expect_download() as d:
        page.locator('#save').click()
    d.value.save_as(out/'roundtrip.fold.json')
    sample=json.loads((out/'roundtrip.fold.json').read_text())
    assert sample['faces'][1][4]=={'motif':3,'ink':2,'turn':1,'mark':'R5'}
    assert sample['name']=='回读样张'
    with page.expect_download() as d:
        page.locator('#download').click()
    d.value.save_as(out/'print-A4.svg')
    page.reload()
    assert page.locator('#project').input_value()=='回读样张'
    page.locator('[data-face="1"]').click()
    page.locator('[data-slot="4"]').focus()
    page.keyboard.press('Enter')
    assert page.locator('#mark').input_value()=='R5'
    page.locator('#mark').fill('temporary')
    page.locator('#file').set_input_files(out/'roundtrip.fold.json')
    page.wait_for_function("document.getElementById('notice').textContent.includes('已打开工程')")
    with page.expect_download() as d:
        page.locator('#save').click()
    assert json.load(open(d.value.path()))==sample
    page.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"version":8}'})
    assert '当前图样已保留' in page.locator('#notice').inner_text()
    assert page.locator('#project').input_value()=='回读样张'
    page.locator('#flexMode').click()
    seen=[]
    for _ in range(4):
        seen.append(page.locator('#currentFace').inner_text())
        page.locator('#pinch').click()
    assert seen==['FACE A','FACE C','FACE B','FACE A']
    page.locator('#flip').click()
    page.screenshot(path=out/'flex.png',full_page=True)
    phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone.goto(url)
    phone.locator('#artboard [data-slot]').first.wait_for()
    assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
    phone.screenshot(path=out/'mobile.png',full_page=True)
    phone.locator('[data-face="2"]').tap()
    assert phone.locator('#toolIndex').inner_text()=='C / 01'
    sheet=browser.new_page(viewport={'width':1123,'height':794},device_scale_factor=1)
    sheet.goto(url+'evidence/print-A4.svg')
    assert sheet.locator('svg').first.get_attribute('width')=='297mm'
    assert sheet.locator('svg').first.get_attribute('height')=='210mm'
    assert sheet.get_by_text('GLUE',exact=True).count()==2
    sheet.screenshot(path=out/'print-preview.png')
    sheet.pdf(path=out/'print-A4.pdf',width='297mm',height='210mm',margin={k:'0' for k in ('top','bottom','left','right')},print_background=True)
    assert not errors,errors
    print('Desktop edit, all three states, flip, reload, JSON import/export, invalid import, mobile touch, printable SVG + PDF verified.')
    browser.close()
server.shutdown()
