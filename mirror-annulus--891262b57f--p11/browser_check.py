"""Operate the offline studio in Chromium, export a signed work, and inspect the printed vectors."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import json
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--out', default='/tmp/mirror-post-browser-check')
args = parser.parse_args()
out = Path(args.out).resolve()
out.mkdir(parents=True, exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

def download(page, trigger, name):
    with page.expect_download() as waiting:
        page.locator(trigger).click()
    waiting.value.save_as(out/name)
    return out/name

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    desktop=browser.new_page(viewport={'width':1280,'height':960},device_scale_factor=1)
    errors=[]
    desktop.on('pageerror',lambda e:errors.append(str(e)))
    desktop.goto(url)
    desktop.locator('#stats').wait_for()
    desktop.evaluate('document.fonts.ready')
    base=desktop.locator('#stats').inner_text()
    desktop.get_by_role('button',name='朱砂').click()
    desktop.locator('#brush').select_option('1')
    box=desktop.locator('#draw').bounding_box()
    def point(x,y):
        return box['x']+(x+.5)*box['width']/60, box['y']+(y+.5)*box['height']/40
    desktop.mouse.move(*point(6,10));desktop.mouse.down()
    for x,y in [(8,8),(10,10),(12,8)]:
        desktop.mouse.move(*point(x,y),steps=4)
    desktop.mouse.up()
    desktop.wait_for_function("document.getElementById('stats').textContent.includes('可印墨格')")
    desktop.get_by_role('button',name='撤销',exact=True).click()
    assert desktop.locator('#stats').inner_text()==base
    desktop.get_by_role('button',name='重做',exact=True).click()
    modified=desktop.locator('#stats').inner_text()
    assert modified!=base
    desktop.locator('#signature').fill('海岸工作室 / Tide Post');desktop.locator('#signature').press('Tab')
    desktop.locator('#title').fill('海岸邮印 / Coast mail');desktop.locator('#title').press('Tab')
    desktop.locator('#diameter').fill('0')
    assert desktop.locator('#export').is_disabled()
    desktop.locator('#diameter').fill('44')
    assert desktop.locator('#export').is_enabled()
    artwork=download(desktop,'#export','coast-mail.svg')
    project=download(desktop,'#save','coast-mail.json')
    raw=json.loads(project.read_text())
    assert raw['signature']=='海岸工作室 / Tide Post'
    assert raw['pixels'][10*60+6]==2
    svg=ET.parse(artwork).getroot()
    ns={'s':'http://www.w3.org/2000/svg'}
    assert (svg.attrib['width'],svg.attrib['height'])==('210mm','297mm')
    scale=svg.find('.//s:line[@id="scale-50mm"]',ns)
    assert float(scale.get('x2'))-float(scale.get('x1'))==50
    desktop.pdf(path=str(out/'coast-mail.pdf'),print_background=True,prefer_css_page_size=True)
    pages=PdfReader(out/'coast-mail.pdf').pages
    assert len(pages)==1
    mm=[float(pages[0].mediabox.width)*25.4/72,float(pages[0].mediabox.height)*25.4/72]
    assert abs(mm[0]-210)<.3 and abs(mm[1]-297)<.3
    desktop.locator('#sample').select_option('blank')
    assert '0 / 0' in desktop.locator('#stats').inner_text()
    desktop.locator('#open').set_input_files(str(project))
    desktop.wait_for_function("document.getElementById('signature').value.includes('Tide')")
    desktop.locator('#open').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"version":39}'})
    desktop.wait_for_function("document.getElementById('message').textContent.includes('失败')")
    assert desktop.locator('#signature').input_value()==raw['signature']
    desktop.reload()
    assert desktop.locator('#signature').input_value()==raw['signature']
    desktop.evaluate('window.scrollTo(0,0)')
    desktop.screenshot(path=str(out/'desktop.png'))
    desktop.locator('#proofTab').click()
    assert desktop.locator('#proof').is_visible()
    desktop.locator('#sample').select_option('calibration')
    # Sample actual exported/rasterized SVG at independently inspected target centers.
    calibration=download(desktop,'#export','registration.svg')
    test_source=calibration.read_text()
    raster=desktop.evaluate("""async svg=>{
      const img=new Image(); const uri=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
      img.src=uri; await img.decode(); const c=document.createElement('canvas'); c.width=2100;c.height=2970;
      const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(img,0,0,2100,2970);URL.revokeObjectURL(uri);
      const d=Plate.sample('calibration'), mesh=Optics.mesh(d.geometry);
      const result={checked:0,ink:0,mismatches:0,registeredCenters:[]};
      mesh.forEach((q,k)=>{
        if(q.status!=='ok') return;
        const [x,y]=Optics.trace(...Optics.plane(k%60+.5,Math.floor(k/60)+.5,d.geometry),d.geometry).p;
        const actual=ctx.getImageData(Math.floor((105+x)*10),Math.floor((109-y)*10),1,1).data;
        const nearest=Plate.colors.map(h=>[1,3,5].reduce((s,i,j)=>s+(actual[j]-parseInt(h.slice(i,i+2),16))**2,0));
        const observed=nearest.indexOf(Math.min(...nearest)); result.checked++;if(d.pixels[k]) result.ink++;
        if(observed!==d.pixels[k])result.mismatches++;
      });
      for(const j of [6,20,34]) for(const i of [7,30,53]) {
        const p=Optics.trace(...Optics.plane(i-.5,j-.5,d.geometry),d.geometry).p;
        const seen=ctx.getImageData(Math.floor((105+p[0])*10),Math.floor((109-p[1])*10),1,1).data;
        result.registeredCenters.push([i,j,...seen.slice(0,3)]);
      }return result;
    }""",test_source)
    assert raster['mismatches']==0, raster
    assert all(x[2:]==[223,183,84] for x in raster['registeredCenters'])
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mobile.goto(url);mobile.evaluate('document.fonts.ready')
    mobile.locator('#sample').select_option('calibration')
    mobile.get_by_role('button',name='青碧').tap()
    mobile.locator('#draw').tap(position={'x':65,'y':67})
    mobile.locator('#proofTab').tap()
    assert mobile.locator('#proof').is_visible()
    assert mobile.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
    mobile.evaluate('scrollTo(0,0)')
    mobile.screenshot(path=str(out/'mobile.png'),full_page=True)
    assert not errors, errors
    summary={'chromium':browser.version,'desktop':[1280,960],'mobile':[390,844],'before':base,'after':modified,'pdfPageMM':mm,'fileSHA256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (artwork,project,out/'coast-mail.pdf')},'svgPixelCheck':raster,'pageErrors':errors,'physicalPrint':'not tested'}
    (out/'browser.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False))
    browser.close()
