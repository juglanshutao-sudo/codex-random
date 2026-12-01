"""Exercise the tool through its public controls and verify parsed SVG geometry."""
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import os
import shutil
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
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome'),args=['--no-sandbox'])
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
    # JavaScript coerces arrays to property keys. Import must check actual scalar
    # types before membership, and leave every caller-visible state intact on error.
    def persisted():
        return page.evaluate("localStorage.getItem('current-etch.v1')")
    saved_before=persisted()
    def rejects_without_changes(data):
        page.locator('#file').set_input_files({'name':'corrupt.svg','mimeType':'image/svg+xml','buffer':data})
        page.wait_for_function("document.querySelector('#file').files.length===0")
        assert '无法打开' in page.locator('#feedback').inner_text()
        assert markup()==edited and persisted()==saved_before
        assert page.locator('[data-field][aria-pressed=true]').get_attribute('data-field')=='gyre'
        assert page.locator('[data-ink][aria-pressed=true]').get_attribute('data-ink')=='indigo'

    rejects_without_changes(b'<svg/>')
    rejects_without_changes(b'<svg')
    for key,value in [('field',['shear']),('ink',['pine'])]:
        root=ET.parse(first).getroot()
        meta=root.find(SVG+'metadata')
        params=json.loads(meta.text)
        params[key]=value
        meta.text=json.dumps(params)
        rejects_without_changes(ET.tostring(root,encoding='utf-8'))
    page.reload()
    assert markup()==edited and persisted()==saved_before
    page.locator('#seed').fill('abc');page.locator('#seed').press('Enter')
    assert not page.locator('#seed').evaluate('el=>el.checkValidity()') and markup()==edited
    page.locator('#file').set_input_files(str(first))
    page.wait_for_function("document.querySelector('#seed').value==='0042'")
    assert page.locator('[data-field=confluence]').get_attribute('aria-pressed')=='true'
    with page.expect_download() as event: page.locator('#save').click()
    restored=Path(tmp)/'restored.svg';event.value.save_as(restored)
    assert first.read_bytes()==restored.read_bytes()
    with page.expect_download() as event: page.locator('#plot').click()
    pens=Path(tmp)/'pens.svg';event.value.save_as(pens)
    pen=ET.parse(pens).getroot()
    assert pen.attrib['width']=='240mm'
    layers=pen.findall(SVG+'g')
    assert [g.attrib['{http://www.inkscape.org/namespaces/inkscape}label'] for g in layers]==['1 Key','2 Accent']
    assert [len(g.findall(SVG+'polyline')) for g in layers]==[93,50]
    assert pen.find(SVG+'rect') is None and pen.find(SVG+'text') is None
    page.locator('#next').click()
    page.locator('#file').set_input_files(str(pens))
    page.wait_for_function("document.querySelector('#seed').value==='0042'")
    with page.expect_download() as event: page.locator('#save').click()
    back=Path(tmp)/'back.svg';event.value.save_as(back)
    assert back.read_bytes()==first.read_bytes()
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
    print(json.dumps({'chromium':browser.version,'desktop':[1366,850],'mobile':[390,844],'invalidImportRetainsPreviewSelectionStorage':['missingMetadata','malformedXML','arrayField','arrayInk'],'inkPaths':len(svg_data(first)[1]),'penLayerStrokes':[93,50],'penFileReplayByteIdentical':True,'exportBytes':first.stat().st_size,'reimportByteIdentical':True,'sha256':hashlib.sha256(first.read_bytes()).hexdigest()},indent=2))
    browser.close()
    server.shutdown()
