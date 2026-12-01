"""Run with Python Playwright and Chromium. Screenshots are from live interactions."""
from pathlib import Path
import json, os, shutil, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
out = base/'evidence'
errors = []
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(base))) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as scratch:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/' 
    b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280,'height': 930}, device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_function("document.querySelector('#egg').width > 300")
    page.screenshot(path=out/'desktop.png')
    page.get_by_role('button',name='以靛青绘制').click()
    chart = page.locator('#map')
    chart.focus(); page.keyboard.press('ArrowRight');page.keyboard.press('Space')
    assert page.locator('#undo').is_enabled()
    expected = json.loads(page.evaluate("localStorage.getItem('wax-ova-draft')"))
    page.reload();page.wait_for_function("document.querySelector('#egg').width>300")
    with page.expect_download() as downloading: page.locator('#save').click()
    saved = Path(scratch)/'design.json';downloading.value.save_as(saved)
    assert json.loads(saved.read_text())==expected
    page.locator('#sample').select_option('3')
    page.locator('#file').set_input_files(saved)
    page.wait_for_function("document.querySelector('#title').textContent==='织日花冠'")
    page.locator('#derive').click()
    page.locator('#filter').select_option('new')
    assert '新增蜡' in page.locator('#metric').inner_text()
    page.locator('#next').click();page.locator('#filter').select_option('all')
    page.locator('#next').click();page.screenshot(path=out/'layers.png')
    page.locator('#next').click();page.locator('#next').click()
    assert '100.00%' in page.locator('#metric').inner_text()
    with page.expect_download() as exporting: page.locator('#export').click()
    svg=Path(scratch)/'proof.svg';exporting.value.save_as(svg)
    import xml.etree.ElementTree as E
    root=E.parse(svg).getroot()
    assert root.attrib['width']=='297mm'
    before=page.locator('#title').inner_text()
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('无法打开')")
    assert before==page.locator('#title').inner_text()
    mobile=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mp=mobile.new_page();mp.on('pageerror',lambda e:errors.append(str(e)));mp.goto(url)
    mp.wait_for_function("document.querySelector('#egg').width>300")
    mp.screenshot(path=out/'mobile.png',full_page=True)
    box=mp.locator('#egg').bounding_box()
    mp.touchscreen.tap(box['x']+box['width']*.50,box['y']+box['height']*.5)
    assert mp.locator('#undo').is_enabled()
    mp.locator('#undo').tap();assert mp.locator('#undo').is_disabled()
    mp.locator('#derive').tap();mp.get_by_role('button',name='揭蜡验色').tap()
    assert '100.00%' in mp.locator('#metric').inner_text()
    assert mp.evaluate('document.documentElement.scrollWidth===innerWidth')
    b.close()
assert not errors, errors
print('Desktop 1280 × 930 and mobile 390 × 844 passed. Input, undo, persist/reopen, import errors, masks, replay, A4 export, touch, layout.')
