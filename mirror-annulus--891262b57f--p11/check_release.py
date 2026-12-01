"""Public release regressions. Operate via localhost and never overwrite frozen V1."""
import argparse, copy, hashlib, json, os, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--out', default='/tmp/p11-release-check')
parser.add_argument('--precision-only', action='store_true')
args=parser.parse_args()
out=Path(args.out);out.mkdir(parents=True, exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
def save(page,selector,name):
    with page.expect_download() as wait: page.locator(selector).click()
    path=out/name;wait.value.save_as(path);return path

def upload(page,record):
    page.locator('#open').set_input_files({'name':'editable.json','mimeType':'application/json','buffer':json.dumps(record).encode()})
    page.wait_for_function("document.getElementById('message').textContent.includes('已打开')")

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':920})
    page.goto(f'http://127.0.0.1:{server.server_port}')
    base=json.loads((ROOT/'evidence/v1/coast-mail.json').read_text())
    edited=copy.deepcopy(base)
    edited['geometry'].update(radius=22.0275,height=52.005,distance=230.015,eye=170.05)
    upload(page,edited)
    state=page.evaluate("""()=>({eye:document.getElementById('eye').value,stepMismatch:document.getElementById('eye').validity.stepMismatch,saveDisabled:document.getElementById('save').disabled,exportDisabled:document.getElementById('export').disabled})""")
    print(state,flush=True)
    assert state=={'eye':'170.05','stepMismatch':False,'saveDisabled':False,'exportDisabled':False}
    reopened=json.loads(save(page,'#save','fractional.json').read_text())
    assert reopened==edited
    assert '170.05 mm' in save(page,'#export','fractional.svg').read_text()
    page.reload()
    assert page.locator('#eye').input_value()=='170.05' and page.locator('#export').is_enabled()
    bad=copy.deepcopy(edited);bad['geometry']['eye']=330.05
    page.locator('#open').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
    page.wait_for_function("document.getElementById('message').textContent.includes('失败')")
    assert page.locator('#eye').input_value()=='170.05' and page.locator('#save').is_enabled()
    (out/'precision.json').write_text(json.dumps({'geometry':reopened['geometry'],'state':state,'persisted':True,'outOfBoundsKeptPrior':True},indent=2)+'\n')
    upload(page,edited)
    page.locator('#detail').select_option('ink')
    region=page.locator('#paper svg').get_attribute('viewBox')
    assert region!='0 0 210 297'
    page.locator('#board').screenshot(path=str(out/'ink-detail.png'))
    page.locator('#detail').select_option('legend')
    assert page.locator('#paper svg').get_attribute('viewBox')=='9 247 192 47'
    assert '170.05 mm' in page.locator('#legendText').inner_text()
    assert page.locator('#printplate svg').get_attribute('viewBox')=='0 0 210 297'
    page.locator('#board').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'inspection.png'))
    page.locator('.mast a').click()
    page.locator('summary').click()
    page.screenshot(path=str(out/'print-setup.png'))
    if args.precision_only: raise SystemExit
    from PIL import Image
    from compare_views import expected
    upload(page,base)
    nominal_svg=save(page,'#export','signed-print.svg')
    known=(ROOT/'evidence/v1/coast-mail.svg').read_bytes()
    assert nominal_svg.read_bytes()==known
    page.locator('#proofTab').click()
    views=[]
    def check_view(shift):
        target=page.locator('#sideEye')
        current=int(target.input_value())
        for _ in range(abs(shift-current)):
            target.press('ArrowRight' if shift>current else 'ArrowLeft')
        assert target.input_value()==str(shift)
        png=save(page,'#saveProof',f'eye-{shift:+d}mm.png')
        with Image.open(png) as im:
            actual=['#%02x%02x%02x'%im.getpixel((x*10+5,y*10+5))[:3] for y in range(40) for x in range(60)]
        reference=expected(nominal_svg,base['geometry'],shift)
        disagreements=sum(a!=b for a,b in zip(actual,reference))
        labels=['#fffdf6','#193f44','#ec593c','#dfb754','#608e83']
        changed=sum(a!=labels[b] for a,b in zip(actual,base['pixels']))
        readout=page.locator('#eyeReadout').inner_text()
        assert f'异色 {changed} / 2400' in readout
        assert disagreements<=4,(shift,disagreements)
        assert changed==0 if shift==0 else changed>20
        views.append({'offsetMM':shift,'nominalDifferences':changed,'comparedGridCenters':2400,'independentProjectedQuadDifferences':disagreements,'readout':readout})
    for shift in [0,-30,10,30]:check_view(shift)
    assert save(page,'#export','after-displacement.svg').read_bytes()==known
    page.locator('#proofTab').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'operated-proof.png'))
    page.locator('#centerEye').click()
    assert page.locator('#sideEye').input_value()=='0' and '异色 0' in page.locator('#eyeReadout').inner_text()
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    mobile.goto(f'http://127.0.0.1:{server.server_port}')
    upload(mobile,base)
    mobile.locator('#proofTab').tap()
    mobile.locator('#sideEye').tap(position={'x':50,'y':10})
    assert int(mobile.locator('#sideEye').input_value())<0
    mobile.locator('#eyeTools').scroll_into_view_if_needed()
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=str(out/'mobile-proof.png'))
    summary={'chromium':browser.version,'signedPlateSHA256':hashlib.sha256(known).hexdigest(),'criticalFractionalImport':state,'fixedPlateUnchanged':True,'mobileOffsetMM':int(mobile.locator('#sideEye').input_value()),'views':views}
    (out/'views.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False))
