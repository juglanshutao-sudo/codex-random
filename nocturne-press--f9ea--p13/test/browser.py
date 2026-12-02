"""Exercise the static application, including real browser downloads and reopened print."""
import argparse, hashlib, json, os, shutil, tempfile, threading
from PIL import Image, ImageChops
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
    # Rebuild one recipe from the exported artwork's metadata.
    # Change the state again first so a no-op cannot satisfy the check.
    page.locator('#shuffle').click()
    page.locator('#file').set_input_files(dest/'sample.svg')
    expect(page.locator('#seed')).to_have_value(r['seed'])
    page.locator('#file').set_input_files({'name':'stranger.svg','mimeType':'image/svg+xml','buffer':b'<svg xmlns="http://www.w3.org/2000/svg"/>'})
    expect(page.locator('#status')).to_have_text('This SVG has no Nocturne recipe.')
    # Use an integer pixel origin and exactly the same physical proof size.
    page.add_style_tag(content='#art{position:fixed;inset:0 auto auto 0;z-index:99;width:1200px;height:800px}')
    page.locator('#art').screenshot(path=Path(temp)/'live.png')
    page.goto(base+'/downloads/sample.svg')
    assert page.locator('svg').count()==1
    page.goto(base+'/index.html')
    page.set_content('<style>*{margin:0}img{display:block;width:1200px;height:800px}</style><img src="'+base+'/downloads/sample.svg'+'">')
    page.locator('img').evaluate('img=>img.decode()')
    page.locator('img').screenshot(path=dest/'print-proof.png')
    a=Image.open(Path(temp)/'live.png').convert('RGB')
    b=Image.open(dest/'print-proof.png').convert('RGB')
    assert a.size==b.size==(1200,800) and ImageChops.difference(a,b).getbbox() is None
    print('SVG metadata restores the live edition; standalone SVG decode exactly matches all 960,000 RGB pixels of its preview.')
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(base+'/index.html')
    mobile.locator('[data-field="halo"]').tap();mobile.locator('[data-ink="cyan"]').tap()
    mobile.evaluate('window.scrollTo(0,0)')
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=dest/f'{args.stage}-mobile.png',full_page=True)
    mobile.locator('#inspect').tap()
    assert mobile.locator('#inspect').bounding_box()['height']>=44
    mobile.select_option('#zoom','4')
    mobile.locator('#loupe').evaluate('e=>e.scrollTo(350,160)')
    assert mobile.locator('#loupe').evaluate('e=>e.scrollLeft>200 && e.scrollTop>100')
    mobile.select_option('#find-figure','2')
    expect(mobile.locator('#location')).to_contain_text('Hook')
    assert mobile.locator('#loupe').evaluate('e=>e.scrollLeft>400')
    mobile.evaluate('document.activeElement.blur()')
    mobile.wait_for_timeout(400)
    mobile.screenshot(path=dest/f'{args.stage}-mobile-detail.png')
    mobile.select_option('#find-figure','')
    expect(mobile.locator('#zoom')).to_have_value('1')
    mobile.locator('#inspection .dismiss').tap()
    mobile.locator('#figures').focus()
    mobile.locator('#figures').press('Home')
    mobile.locator('#inspect').tap()
    assert mobile.locator('#find-figure').is_disabled()
    print('Named figure lookup centers on Hook; whole-plate reset and the zero-figure state verified.')
    print('Mobile touch: halo / tide; 44px inspection target, 4× detail and scrolling in both axes. No horizontal page overflow. Print independently decoded at 1200 × 800.')
    assert not errors,errors
    print('Browser',browser.version)
    browser.close()
    server.shutdown()
