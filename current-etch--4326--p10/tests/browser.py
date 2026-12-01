"""Exercise the tool through its public controls and verify parsed SVG geometry."""
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import hashlib
import xml.etree.ElementTree as ET
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'
def svg_data(path):
    root = ET.parse(path).getroot()
    params = json.loads(root.find(SVG+'metadata').text)
    paths = root.findall('.//'+SVG+'polyline')
    assert all(len(line.attrib['points'].split()) >= 8 for line in paths)
    assert (root.attrib['width'],root.attrib['height']) == ('240mm','170mm')
    return params, [line.attrib for line in paths]

with sync_playwright() as pw, TemporaryDirectory() as tmp:
    server=ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':850},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.goto(url)
    page.get_by_role('button',name='下一版').click()
    page.get_by_role('button',name='上一版').click()
    assert page.locator('#seed').input_value()=='0042'
    page.screenshot(path=str(ROOT/'evidence/desktop.png'))
    with page.expect_download() as event: page.locator('#save').click()
    first=Path(tmp)/'first.svg'
    event.value.save_as(first)
    assert svg_data(first)==svg_data(ROOT/'fixtures/plate-42.svg')
    page.locator('[data-field=gyre]').click()
    page.locator('[data-ink=indigo]').click()
    page.locator('#spacing').focus()
    page.keyboard.press('ArrowRight')
    page.locator('#seed').fill('3917');page.locator('#seed').press('Enter')
    def markup():return page.locator('#print').inner_html()
    edited=markup();page.reload()
    assert markup()==edited
    # A separate malformed record and invalid form both leave the current plate intact.
    page.locator('#file').set_input_files({'name':'corrupt.svg','mimeType':'image/svg+xml','buffer':b'<svg/>'})
    page.wait_for_function("document.querySelector('#feedback').textContent.includes('无法打开')")
    assert markup()==edited
    page.locator('#seed').fill('abc');page.locator('#seed').press('Enter')
    assert not page.locator('#seed').evaluate('el=>el.checkValidity()') and markup()==edited
    page.locator('#file').set_input_files(str(first))
    page.wait_for_function("document.querySelector('#seed').value==='0042'")
    assert page.locator('[data-field=confluence]').get_attribute('aria-pressed')=='true'
    with page.expect_download() as event: page.locator('#save').click()
    restored=Path(tmp)/'restored.svg';event.value.save_as(restored)
    assert first.read_bytes()==restored.read_bytes()
    page.close()
    phone=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    phone.goto(url)
    phone.locator('[data-field=shear]').tap()
    phone.locator('[data-ink=indigo]').tap()
    phone.locator('#seed').fill('105');phone.locator('#seedForm button[type=submit]').tap()
    assert phone.locator('#seed').input_value()=='0105'
    phone.evaluate('scrollTo(0,0)')
    assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
    phone.screenshot(path=str(ROOT/'evidence/mobile.png'),full_page=True)
    assert not errors,errors
    print(json.dumps({'chromium':browser.version,'desktop':[1366,850],'mobile':[390,844],'inkPaths':len(svg_data(first)[1]),'exportBytes':first.stat().st_size,'reimportByteIdentical':True,'sha256':hashlib.sha256(first.read_bytes()).hexdigest()},indent=2))
    browser.close()
    server.shutdown()
