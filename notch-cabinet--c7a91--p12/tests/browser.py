"""Exercise the public controls in Chromium. Serve the standalone application on an ephemeral loopback port."""
from contextlib import contextmanager
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import argparse
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def site(directory):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(directory)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield 'http://127.0.0.1:'+str(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--evidence',type=Path)
    parser.add_argument('--chromium',default='/usr/bin/chromium')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp, site(ROOT) as url, sync_playwright() as pw:
        out=args.evidence or Path(temp)
        out.mkdir(parents=True,exist_ok=True)
        browser=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1360,'height':950},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        assert page.locator('#cells button').count()==64
        assert page.locator('#sheet [data-tile]').count()==6
        page.screenshot(path=out/'desktop.png',animations='disabled')
        page.locator('.inspect').scroll_into_view_if_needed()
        page.locator('#scale').select_option('1')
        assert 'identical samples' in page.locator('#witness').inner_text()
        page.locator('.inspect').screenshot(path=out/'inspector.png',animations='disabled')
        page.locator('#scale').select_option('4')
        page.locator('#rotate').uncheck()
        page.locator('#shift').uncheck()
        page.locator('#matrix [data-pair="0,2"]').first.click()
        before=page.locator('#witness').inner_text()
        assert 'Basketweave' in before and 'Herringbone' in before
        page.locator('#sheet [data-tile="tile-3"]').click()
        assert page.locator('#specimen').input_value()=='tile-3'
        cells=page.locator('#cells button')
        first=cells.first.get_attribute('aria-pressed')
        cells.first.focus()
        page.keyboard.press('ArrowRight')
        assert cells.nth(1).evaluate('(el)=>el===document.activeElement')
        cells.first.click()
        assert cells.first.get_attribute('aria-pressed')!=first
        page.locator('#undo').click()
        assert cells.first.get_attribute('aria-pressed')==first
        page.locator('#redo').click()
        assert cells.first.get_attribute('aria-pressed')!=first
        page.locator('#turn').click()
        page.locator('#invert').click()
        page.locator('#more').click()
        page.locator('#duplicate').click()
        assert page.locator('#specimen option').count()==7
        page.locator('#rename').click()
        page.locator('#dialoginput').fill('Ink & Reed')
        page.locator('#confirm').click()
        page.locator('#earlier').click()
        page.locator('#later').click()
        page.locator('#remove').click()
        page.locator('#cancel').click()
        assert page.locator('#specimen option').count()==7
        page.locator('#remove').click()
        page.locator('#confirm').click()
        assert page.locator('#specimen option').count()==6
        page.locator('#undo').click()
        assert page.locator('#specimen option:checked').inner_text()=='Ink & Reed'
        page.locator('#rename-plate').click()
        page.locator('#dialoginput').fill('Workshop & Proof')
        page.locator('#confirm').click()
        with page.expect_download() as event:
            page.locator('#save').click()
        saved=out/'demo.notch.json'
        event.value.save_as(saved)
        data=json.loads(saved.read_text())
        assert data['title']=='Workshop & Proof' and data['scale']==4 and not data['rotate'] and not data['shift']
        assert data['tiles'][3]['name']=='Ink & Reed' and data['pair']==['tile-1','tile-3']
        page.reload()
        assert page.locator('#plate-title').inner_text()==data['title']
        assert page.locator('#specimen').input_value()==data['selected']
        with page.expect_download() as event:
            page.locator('#export').click()
        svg=out/'demo-plate.svg'
        event.value.save_as(svg)
        root=ET.parse(svg).getroot()
        assert root.get('width')=='297mm' and root.get('height')=='210mm'
        assert any(el.text=='Ink & Reed' for el in root.iter()) and len(list(root.iter('{http://www.w3.org/2000/svg}pattern')))==7
        preview=browser.new_page()
        with site(out) as exports:
            preview.goto(exports+'/demo-plate.svg')
        assert preview.locator('svg pattern').count()==7
        assert preview.locator('svg [data-tile]').count()==0
        preview.close()
        # Load an actual saved file into a fresh browser context.
        reopened=browser.new_page(viewport={'width':1150,'height':800})
        reopened.goto(url)
        reopened.locator('#file').set_input_files(saved)
        reopened.wait_for_function("document.querySelector('#plate-title').textContent==='Workshop & Proof'")
        assert reopened.locator('#scale').input_value()=='4'
        assert reopened.locator('#specimen').input_value()==data['selected']
        reopened.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{"foo":42}'})
        reopened.wait_for_function("document.querySelector('#status').textContent.includes('Open failed')")
        assert reopened.locator('#plate-title').inner_text()=='Workshop & Proof'
        # The damaged import must preserve every cell, setting, and stable ID.
        with reopened.expect_download() as event:
            reopened.locator('#save').click()
        check=Path(temp)/'roundtrip.json'
        event.value.save_as(check)
        assert json.loads(check.read_text())==data
        reopened.close()
        phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        phone.goto(url)
        assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
        phone.screenshot(path=out/'mobile.png',animations='disabled')
        phone.locator('#sheet [data-tile="tile-6"]').tap()
        assert phone.locator('#specimen').input_value()=='tile-6'
        phone.locator('#cells button').nth(19).tap()
        phone.locator('.editor').screenshot(path=out/'mobile-editor.png',animations='disabled')
        assert not errors, errors
        print(json.dumps({'chromium':browser.version,'desktop':[1360,950],'mobile':[390,844],'sample_count':len(data['tiles']),'round_trip_equal':True,'native_svg_opened':True,'mobile_touch':True,'uncaught_errors':errors},indent=2))
        browser.close()

if __name__=='__main__':
    main()
