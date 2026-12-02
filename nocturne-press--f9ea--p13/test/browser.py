"""Exercise the static application, including real browser downloads and reopened print."""
import argparse, hashlib, json, os, shutil, tempfile, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--out', type=Path)
parser.add_argument('--stage', default='final')
args=parser.parse_args()
with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    dest=args.out or Path(temp)
    dest.mkdir(exist_ok=True,parents=True)
    class Serve(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            if path.startswith('/downloads/'):
                return str(dest / Path(path).name)
            return str(ROOT / Path(path).name)
        def log_message(self,*args):
            pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Serve)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':990},accept_downloads=True)
    errors=[]
    page.on('pageerror', lambda error:errors.append(str(error)))
    page.goto(base+'/index.html')
    page.wait_for_selector('#art svg')
    page.locator('[data-field="halo"]').click()
    page.locator('[data-field="drift"]').click()
    page.screenshot(path=dest/f'{args.stage}-desktop.png')
    page.locator('#inspect').click()
    page.select_option('#zoom','2')
    assert page.locator('#loupe').evaluate('e=>e.scrollWidth>e.clientWidth')
    page.keyboard.press('Escape')
    page.locator('#notes').click()
    assert page.locator('#help').is_visible()
    page.keyboard.press('Escape')
    for key,ext in [('export','svg'),('save','json')]:
        with page.expect_download() as dl: page.locator('#'+key).click()
        dl.value.save_as(dest/('sample.'+ext))
    source=(dest/'sample.svg').read_bytes()
    r=json.loads((dest/'sample.json').read_bytes())
    tree=ET.fromstring(source)
    assert tree.get('width')=='600mm' and tree.get('height')=='400mm'
    assert json.loads(tree.find('{*}metadata').text)==r
    sig=hashlib.sha256(source).hexdigest()
    print('Downloaded SVG',sig,';',r)
    page.locator('#shuffle').click()
    assert page.locator('#seed').input_value()!=r['seed']
    page.locator('#seed').fill(' ')
    assert page.locator('#export').is_disabled()
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"version":3}'})
    expect(page.locator('#status')).to_have_text('This recipe needs version 1.')
    page.locator('#file').set_input_files(dest/'sample.json')
    expect(page.locator('#seed')).to_have_value(r['seed'])
    page.reload()
    with page.expect_download() as dl:page.locator('#export').click()
    dl.value.save_as(Path(temp)/'reopened.svg')
    assert source==(Path(temp)/'reopened.svg').read_bytes()
    print('Reopened JSON, browser reload and second SVG reproduce exact download')
    page.goto(base+'/downloads/sample.svg')
    assert page.locator('svg').count()==1
    page.goto(base+'/index.html')
    page.set_content('<style>*{margin:0}img{display:block;width:1200px;height:800px}</style><img src="'+base+'/downloads/sample.svg'+'">')
    page.locator('img').evaluate('img=>img.decode()')
    page.locator('img').screenshot(path=dest/'print-proof.png')
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(base+'/index.html')
    mobile.locator('[data-field="halo"]').tap();mobile.locator('[data-ink="cyan"]').tap()
    mobile.evaluate('window.scrollTo(0,0)')
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=dest/f'{args.stage}-mobile.png',full_page=True)
    print('Mobile touch: halo / tide. No horizontal overflow. Print independently decoded at 1200 × 800.')
    assert not errors,errors
    print('Browser',browser.version)
    browser.close()
    server.shutdown()
