"""Exercise the installed browser through ordinary controls; writes evidence to --out."""
import argparse
import hashlib
import importlib.metadata
import io
import json
import math
import os
import shutil
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def log_message(self, *args):
        pass

def check(out):
    server = ThreadingHTTPServer(('127.0.0.1',0), QuietHandler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    out.mkdir(parents=True, exist_ok=True)
    evidence = {}
    with sync_playwright() as p, server:
        executable = os.environ.get('CHROMIUM') or shutil.which('chromium')
        browser = p.chromium.launch(executable_path=executable, args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        url='http://127.0.0.1:'+str(server.server_port)
        page.goto(url)
        page.wait_for_function("document.querySelectorAll('.plate').length === 4")
        page.screenshot(path=out/'desktop.png', full_page=True)
        sample_pixels=page.locator('#sheet').evaluate("e=>e.toDataURL()")
        def click(id): page.locator('#'+id).click()
        def set_slider(id,value):
            page.locator('#'+id).fill(str(value))
        def confirmation():
            page.locator('dialog[open] button[value=ok]').click()
        def file_action(id):
            with page.expect_download() as download:
                click(id)
            return download.value.path().read_bytes()
        def pngs():
            result=[]
            for i in range(4):
                page.locator('.plate').nth(i).click()
                result.append(file_action('export'))
            return result
        click('fresh');confirmation()
        empty=Image.open(io.BytesIO(file_action('export')))
        assert empty.size==(960,560) and empty.getchannel('A').getbbox() is None
        page.locator('#title').fill('四级试压');page.locator('#title').press('Tab')
        page.locator('summary').click();set_slider('drift',0)
        def draw(level,y):
            set_slider('pressure',level)
            box=page.locator('#sheet').bounding_box()
            page.mouse.move(box['x']+box['width']*.18, box['y']+box['height']*y)
            page.mouse.down()
            page.mouse.move(box['x']+box['width']*.82,box['y']+box['height']*y,steps=32)
            page.mouse.up()
        for value,y in [(10,.2),(36,.4),(60,.6),(100,.8)]:draw(value,y)
        saved=file_action('save')
        doc=json.loads(saved);assert len(doc['strokes'])==4
        assert [s['points'][0][2] for s in doc['strokes']]==[.1,.36,.6,1]
        (out/'pressure-ladder.carbon.json').write_bytes(saved)
        originals=pngs()
        matrix=[]
        for layer,blob in enumerate(originals):
            img=Image.open(io.BytesIO(blob)).getchannel('A')
            values=[int(ImageStat.Stat(img.crop((0,round(560*y)-9,960,round(560*y)+9))).sum[0]) for y in [.2,.4,.6,.8]]
            matrix.append(values)
            assert [v>0 for v in values]==[i>=layer for i in range(4)]
            (out/f'pressure-layer-{layer+1}.png').write_bytes(blob)
        # Independent, observable oracle: total deposited alpha decreases per copy.
        assert all(sum(a)>sum(b) for a,b in zip(matrix,matrix[1:]))
        set_slider('drift',6)
        moved=pngs()
        # Find the best horizontal/vertical integer translation of the last pressure band.
        # The sheet moves by fractional Y, so rasterized alpha mass itself can change.
        def best_x(original, moved):
            band=(140,425,835,470)
            a=Image.open(io.BytesIO(original)).getchannel('A').crop(band)
            b=Image.open(io.BytesIO(moved)).getchannel('A').crop(band)
            def residual(pair):
                dx,dy=pair
                diff=ImageChops.difference(ImageChops.offset(a,dx,dy),b)
                return ImageStat.Stat(diff).sum2[0]
            dx,dy=min(((dx,dy) for dx in range(23) for dy in range(-4,5)),key=residual)
            return dx
        shifts=[best_x(a,b) for a,b in zip(originals,moved)]
        assert shifts==[0,6,12,18],shifts
        set_slider('drift',0)
        click('play');click('play');assert '继续' in page.locator('#play').inner_text()
        page.locator('.plate').nth(1).click();click('play')
        page.wait_for_selector('#end',state='hidden',timeout=12000)
        assert pngs()==originals
        click('undo');assert page.locator('#count').inner_text()=='3 笔'
        click('redo');assert pngs()==originals
        page.reload();assert page.locator('#sheetname').inner_text()=='第三联'
        assert pngs()==originals
        click('fresh');confirmation()
        page.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"format":"bad"}'})
        page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
        assert page.locator('#count').inner_text()=='0 笔'
        page.locator('#file').set_input_files({'name':'saved.json','mimeType':'application/json','buffer':saved})
        assert pngs()==originals
        page.screenshot(path=out/'deep-copy.png',full_page=True)
        # Keyboard stroke starts in the middle of the pile: upper sheets are unaffected.
        page.locator('#origin').select_option('2')
        page.locator('#sheet').focus();page.keyboard.press('Space');page.keyboard.press('Shift+ArrowRight');page.keyboard.press('Space')
        added=pngs();assert added[:2]==originals[:2] and added[2]!=originals[2]
        click('demo');confirmation()
        page.wait_for_function("document.querySelector('#count').textContent==='75 笔' && document.querySelector('#title').value==='潮褶'")
        assert page.locator('#sheet').evaluate("e=>e.toDataURL()")==sample_pixels
        page.locator('.plate').nth(2).click()
        lower=page.locator('#sheet').evaluate("e=>e.toDataURL()")
        png_before=file_action('export')
        click('compare')
        set_slider('split',100)
        assert page.locator('#sheet').evaluate("e=>e.toDataURL()")==sample_pixels
        set_slider('split',0)
        assert page.locator('#sheet').evaluate("e=>e.toDataURL()")==lower
        set_slider('split',43)
        page.screenshot(path=out/'compare.png',full_page=True)
        assert file_action('export')==png_before
        click('compare')
        mobile=browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
        m=mobile.new_page();m.goto(url);m.wait_for_selector('.plate')
        m.screenshot(path=out/'mobile.png',full_page=True)
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        m.locator('#fresh').tap();m.locator('dialog button[value=ok]').tap()
        m.locator('#pressure').fill('83')
        box=m.locator('#sheet').bounding_box();x=box['x']+box['width']/3;y=box['y']+box['height']/2
        cdp=mobile.new_cdp_session(m)
        for state,delta in [('touchStart',0),('touchMove',30),('touchMove',50),('touchEnd',50)]:
            pts=[] if state=='touchEnd' else [{'x':x+delta,'y':y,'force':.5,'id':0}]
            cdp.send('Input.dispatchTouchEvent',{'type':state,'touchPoints':pts})
        with m.expect_download() as down:m.locator('#save').tap()
        touch=json.loads(down.value.path().read_bytes())['strokes'][0]['points']
        assert len(touch)>=2 and all(p[2]==.83 for p in touch),touch
        spacing=max(math.dist(a[:2],b[:2]) for a,b in zip(touch,touch[1:]))
        assert spacing<=4.002,spacing
        page.locator('#sheet').scroll_into_view_if_needed()
        box=page.locator('#sheet').bounding_box();pcdp=page.context.new_cdp_session(page)
        for state,dx,force in [('mousePressed',0,.23),('mouseMoved',22,.75),('mouseMoved',44,.5),('mouseReleased',44,0)]:
            pcdp.send('Input.dispatchMouseEvent',{'type':state,'x':box['x']+40+dx,'y':box['y']+40,
                'pointerType':'pen','button':'left','buttons':0 if state=='mouseReleased' else 1,'force':force})
        pen=[p[2] for p in json.loads(file_action('save'))['strokes'][-1]['points']]
        assert min(pen)<.25 and max(pen)>.74 and .5 in pen,pen
        evidence={'engine':browser.version,'playwright':importlib.metadata.version('playwright'),
                  'pillow':importlib.metadata.version('Pillow'),'dimensions':[960,560],
                  'pressure_bands':[.1,.36,.6,1],'alpha_mass_by_layer_and_pressure':matrix,
                  'measured_horizontal_shift_px':shifts,'touch_pressure_samples':touch, 'maximum_touch_sample_spacing_px':round(spacing,3),
                  'pen_pressure_samples':pen,'png_sha256':[hashlib.sha256(b).hexdigest() for b in originals],
                  'byte_identical_after':['complete replay','undo/redo','reload','JSON reopen'],
                  'checked':['empty export','bad import','four selective layer deposits','keyboard middle layer','demo restore','mobile overflow','comparison wipe endpoints and uncontaminated PNG'],
                  'browser_errors':errors}
        assert not errors,errors
        browser.close()
    (out/'browser-results.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(evidence,ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path(tempfile.gettempdir())/'carbon-echo-evidence')
    check(parser.parse_args().out)
