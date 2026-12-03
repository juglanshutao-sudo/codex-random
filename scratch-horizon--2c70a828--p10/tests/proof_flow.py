"""Exercise artistic and synthetic optical proofs through the normal browser UI."""
import argparse
import functools
import hashlib
import io
import json
import math
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--record',action='store_true',help='Write V3 screenshots, example exports and measured data')
args=p.parse_args()

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):
        pass

def click_download(page,button):
    with page.expect_download() as done:
        page.locator(button).click()
    return done.value.path().read_bytes()

def get_save(page):
    return json.loads(click_download(page,'#saveBtn'))

def load_document(page,scene):
    page.locator('#file').set_input_files({'name':'study.json','mimeType':'application/json',
       'buffer':json.dumps(scene,ensure_ascii=False).encode()})
    page.wait_for_function("document.querySelector('#status').textContent.includes('已载入')")

def sha(data):
    return hashlib.sha256(data).hexdigest()

with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)+'/'
    chrome=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    win=chrome.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    win.goto(base);win.evaluate('document.fonts.ready')
    win.locator('#preset').select_option('moonpass')
    win.locator('[data-go="2"]').click()
    art=get_save(win)
    if args.record:
        win.screenshot(path=root/'evidence/v3/desktop.png',full_page=True)
        (root/'examples/moonpass.json').write_text(json.dumps(art,ensure_ascii=False,separators=(',',':'))+'\n')
    win.locator('#proofOpen').click()
    assert win.locator('#proofFrames figure').count()==3
    assert win.locator('#proofFrames figcaption').all_text_contents()==['起点   −34°','中间   0°','终点   +34°']
    assert win.locator('#proofRows tr').count()==3
    png=click_download(win,'#proofPNG')
    coupon=click_download(win,'#proofCoupon')
    win.locator('.material summary').click()
    if args.record:
        win.screenshot(path=root/'evidence/v3/desktop-proof.png',full_page=True)
        (root/'examples/moonpass-phases.png').write_bytes(png)
        (root/'examples/moonpass-coupon.svg').write_bytes(coupon)
    win.keyboard.press('Escape')
    assert not win.locator('#proofDialog').is_visible() and art==get_save(win)
    img=Image.open(io.BytesIO(png));assert img.size==(1920,650)
    crops=[img.crop((x,105,x+600,459)).tobytes() for x in [42,660,1278]]
    assert len({sha(crop) for crop in crops})==3
    ns={'s':'http://www.w3.org/2000/svg'}
    svg=ET.fromstring(coupon);assert [svg.get(k) for k in ('width','height')]==['180mm','64mm']
    groups=svg.findall(".//s:g[@id='arcs']/s:g",ns)
    radii=[l['radius'] for l in art['layers']]
    assert len(groups)==3
    for i,g in enumerate(groups):
        paths=g.findall('s:path',ns);assert len(paths)==5
        assert all(abs(float(path.get('d').split()[4])-radii[i]/4)<1e-6 for path in paths)
    scale=svg.find(".//s:path[@id='scale-20mm']",ns)
    assert scale is not None and 'h 20' in scale.get('d')
    phone=chrome.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone.goto(base);phone.locator('#preset').select_option('moonpass');phone.evaluate('window.scrollTo(0,0)')
    phone.locator('#quickLayer').select_option('2');phone.locator('[data-tool=draw]').tap()
    phone.locator('#canvas').tap(position={'x':180,'y':170})
    if args.record:
        phone.screenshot(path=root/'evidence/v3/mobile.png',full_page=True)
    phone.locator('#proofOpen').tap()
    assert phone.evaluate("document.querySelector('#proofDialog').scrollWidth===document.querySelector('#proofDialog').clientWidth")
    if args.record:
        phone.screenshot(path=root/'evidence/v3/mobile-proof.png')
    # A symmetric 3x3 cluster at each depth lets a pixel centroid independently
    # measure translation on the *downloaded* PNG. Reverse phase order to test sign.
    sample={'format':art['format'],'title':'三层定位靶','angle':7,'view':'grooves','sequence':[32,-32],
            'layers':[{'radius':r,'points':[[500+2*dx,y+2*dy,1.8] for dx in (-1,0,1) for dy in (-1,0,1)]}
                      for r,y in zip([31,91,152],[130,285,430])]}
    load_document(win,sample);win.locator('#proofOpen').click()
    target=Image.open(io.BytesIO(click_download(win,'#proofPNG'))).convert('RGB')
    metrics=[]
    for l,y0 in zip(sample['layers'],[130,285,430]):
        positions=[]
        for i,a in enumerate([32,0,-32]):
            sy=y0+l['radius']*(1-math.cos(math.radians(a)))
            ox=42+618*i
            xs=[]
            # Search the centre half of the whole plate within a row band.
            # Threshold selects the bright cluster without using predicted x.
            for y in range(int(105+.6*sy)-6,int(105+.6*sy)+7):
                for x in range(ox+150,ox+450):
                    if max(target.getpixel((x,y)))>116:
                        xs.append((x+.5-ox)/.6)
            assert xs,'No exported highlight in search band'
            positions.append(sum(xs)/len(xs))
        expected=l['radius']*(math.sin(math.radians(-32))-math.sin(math.radians(32)))
        observed=positions[-1]-positions[0]
        assert abs(observed-expected)<1.6
        metrics.append({'radius_u':l['radius'],'peak_x_u':positions,'measured_span_u':observed,'model_span_u':expected})
    body=win.locator('#proofRows').all_text_contents()[0]
    assert '−' in body
    win.locator('#proofClose').click()
    sample['sequence']=[4,4]
    load_document(win,sample);win.locator('#proofOpen').click()
    duplicate=Image.open(io.BytesIO(click_download(win,'#proofPNG')))
    equal=[sha(duplicate.crop((x,105,x+600,459)).tobytes()) for x in [42,660,1278]]
    assert len(set(equal))==1
    result={'browser':chrome.version,'artwork':art['title'],'layer_counts':[len(l['points']) for l in art['layers']],
            'phase_sequence':art['sequence'],'art_png_dimensions':list(img.size),'art_png_sha256':sha(png),
            'frame_rgb_sha256':[sha(crop) for crop in crops],'coupon_size_mm':[180,64],
            'coupon_radii_mm':[r/4 for r in radii],'coupon_paths':[5,5,5],'model_target_test':metrics,
            'same_angle_same_pixels':True,'main_state_preserved':True}
    if args.record:
        (root/'evidence/v3/proof.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    chrome.close()
