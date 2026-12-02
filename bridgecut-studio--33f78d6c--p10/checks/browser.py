"""Run the complete local HTTP workflow. Requires Playwright, Chromium, Pillow and SciPy."""
import base64
import io
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence'/'current'
EVIDENCE.mkdir(parents=True,exist_ok=True)
def raster(data):
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(data.split(',')[1]))).convert('RGB'))
def save_click(page,selector,path):
    with page.expect_download() as waiting:
        page.locator(selector).click()
    waiting.value.save_as(path)
def cells(page):
    return raster(page.locator('#art').evaluate("c=>c.toDataURL()"))
def location(page,x,y):
    b=page.locator('#art').bounding_box()
    return {'x':b['width']*x/216,'y':b['height']*y/144}
def count(page):
    return int(page.locator('#count').inner_text())
def click_cell(page,points):
    for point in points:page.locator('#art').click(position=location(page,*point))
def validate_export(page,path):
    root=ET.parse(path).getroot()
    assert root.attrib['width']=='108mm' and root.attrib['height']=='72mm'
    path_data=root.find('{http://www.w3.org/2000/svg}path').attrib['d']
    assert path_data.count('M')==path_data.count('Z')
    uri='data:image/svg+xml,'+quote(path.read_text())
    draw=page.evaluate("""async (uri)=>{
      const img=new Image(); img.src=uri; await img.decode(); const c=document.createElement('canvas');
      c.width=216;c.height=144;const x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,216,144);
      x.drawImage(img,0,0,216,144); return c.toDataURL();}""",uri)
    cut=raster(draw)[:,:,0]<128
    proof=cells(page)[:,:,0]<200
    difference=int(np.count_nonzero(proof!=cut))
    components=int(label(~cut)[1])
    assert difference==0 and components==1,(difference,components)
    return dict(svgClosedContours=path_data.count('Z'),openingPixels=int(cut.sum()),mismatchedCells=difference,paperComponents=components)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',31710),partial(QuietHandler,directory=str(ROOT))) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as td:
    Thread(target=server.serve_forever,daemon=True).start()
    tmp=Path(td)
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1376,'height':900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    url='http://127.0.0.1:31710/'
    page.goto(url);page.evaluate('document.fonts.ready');page.screenshot(path=EVIDENCE/'desktop.png',full_page=True)
    initial=count(page); assert initial==int(label(cells(page)[:,:,0]!=41)[1])-1
    assert page.locator('#export').is_disabled() and initial>1
    page.locator('#zoom').click();assert page.locator('#panbar').is_visible()
    page.screenshot(path=EVIDENCE/'desktop-detail.png',full_page=True)
    page.locator('#apply').click()
    assert count(page)<initial and page.locator('#target').is_visible()
    page.locator('#undo').click();page.locator('#zoom').click()
    points=page.locator('#overlay circle').evaluate_all("es=>es.map(e=>[+e.getAttribute('cx'),+e.getAttribute('cy')])")
    page.locator('[data-tool=bridge]').click();click_cell(page,points); assert count(page)<initial
    page.locator('#width').fill('4');assert '4.0' in page.locator('#bridges').inner_text()
    page.locator('#move').click();click_cell(page,points);assert page.locator('#bridgeCount').inner_text()=='1'
    page.locator('#remove').click();assert count(page)==initial
    page.locator('#undo').click();assert count(page)<initial
    page.locator('#redo').click();assert count(page)==initial
    page.locator('#apply').click();after_one=count(page);assert after_one<initial
    next_points=page.locator('#overlay circle').evaluate_all("es=>es.map(e=>[+e.getAttribute('cx'),+e.getAttribute('cy')])")
    assert next_points!=points and page.locator('#target').is_visible()
    page.locator('#all').click();assert count(page)==0
    page.locator('#print').click();page.screenshot(path=EVIDENCE/'print.png',full_page=True)
    assert page.locator('#printKey').is_visible() and page.locator('#cutKey').is_hidden() and page.locator('#target').is_hidden()
    save_click(page,'#export',EVIDENCE/'night-moth.svg')
    save_click(page,'#save',EVIDENCE/'night-moth.bridgecut.json')
    original=cells(page);moth=validate_export(page,EVIDENCE/'night-moth.svg')
    saved=json.loads((EVIDENCE/'night-moth.bridgecut.json').read_text())
    page.reload();assert count(page)==0;assert page.locator('#bridgeCount').inner_text()==str(len(saved['bridges']))
    page.locator('#presets').select_option('blank');assert page.locator('#export').is_disabled()
    page.locator('[data-tool=cut]').click();click_cell(page,[(108,72)])
    assert page.locator('#export').is_enabled()
    page.locator('#art').focus();page.keyboard.press('ArrowRight');page.keyboard.press('Space')
    page.locator('[data-tool=paper]').click();click_cell(page,[(108,72)])
    page.locator('#designfile').set_input_files(EVIDENCE/'night-moth.bridgecut.json')
    page.wait_for_function("document.querySelector('#name').textContent==='夜航蛾'")
    page.locator('#print').click();assert np.array_equal(cells(page),original)
    broken=tmp/'bad.json';broken.write_text('{broken')
    page.locator('#designfile').set_input_files(broken);page.wait_for_function("document.querySelector('#notice').textContent.includes('JSON')")
    assert np.array_equal(cells(page),original)
    page.locator('#imagefile').set_input_files(ROOT/'examples'/'double-window.pbm')
    page.locator('#confirmImport').click();imported=count(page);assert imported>=2
    page.locator('#all').click();assert count(page)==0
    page.locator('#print').click();save_click(page,'#export',tmp/'windows.svg')
    window_result=validate_export(page,tmp/'windows.svg')
    for preset in ['kettle','rose']:
        page.locator('#presets').select_option(preset);assert count(page)>0
        page.locator('#all').click();assert count(page)==0
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(url);mobile.evaluate('document.fonts.ready')
    mobile.screenshot(path=EVIDENCE/'mobile.png',full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    touch_points=mobile.locator('#overlay circle').evaluate_all("es=>es.map(e=>[+e.getAttribute('cx'),+e.getAttribute('cy')])")
    assert mobile.locator('#target').bounding_box()['width']>=28
    assert mobile.locator('#detailArt').is_visible()
    mobile.locator('#apply').tap()
    advanced=mobile.locator('#overlay circle').evaluate_all("es=>es.map(e=>[+e.getAttribute('cx'),+e.getAttribute('cy')])")
    assert advanced!=touch_points
    mobile.locator('#undo').tap()
    mobile.locator('#zoom').tap()
    assert mobile.locator('#panbar').is_visible()
    rect=mobile.locator('#art').bounding_box()
    sheet=mobile.locator('.sheet').bounding_box()
    assert abs(rect['width']/sheet['width']-3)<.001
    scale_before=mobile.locator('.measure').inner_text()
    mobile.locator('#panRight').tap()
    assert mobile.locator('.measure').inner_text()!=scale_before
    mobile.locator('#panLeft').tap()
    assert mobile.locator('.measure').inner_text()==scale_before
    mobile.screenshot(path=EVIDENCE/'mobile-detail.png',full_page=True)
    mobile.locator('[data-tool=bridge]').tap()
    mobile.locator('.sheet').scroll_into_view_if_needed()
    for x,y in touch_points:
        rect=mobile.locator('#art').bounding_box()
        mobile.touchscreen.tap(rect['x']+x*rect['width']/216,rect['y']+y*rect['height']/144)
    assert count(mobile)<initial
    # User-selected endpoints edited in the zoomed sheet must persist in document coordinates.
    save_click(mobile,'#save',tmp/'mobile-bridge.json')
    mobile_bridge=json.loads((tmp/'mobile-bridge.json').read_text())['bridges'][-1]
    assert [[mobile_bridge[k]['x']+.5,mobile_bridge[k]['y']+.5] for k in ['a','b']]==touch_points
    mobile.locator('#zoom').tap()
    assert mobile.locator('#panbar').is_hidden()
    assert mobile.locator('.measure span').first.inner_text()=='0'
    assert count(mobile)<initial
    mobile.locator('#help').tap();assert mobile.locator('dialog').is_visible();mobile.locator('#close').tap()
    assert not errors,errors
    result={'browser':browser.version,'desktop':[1376,900],'mobile':[390,844],'mothInitialIslands':initial,
        'suggestedEndpointsBefore':points,'suggestedEndpointsAfter':next_points,'mobileRingPixels':28,'zoomFactor':3,'zoomPanAndReturn':True,'zoomTouchSavedEndpoints':mobile_bridge,'printLegendVerified':True,'afterOne':after_one,'mothBridges':len(saved['bridges']),'mothExport':moth,'importedWindowIslands':imported,
        'windowExport':window_result,'mobilePointerBridge':True,'draftReloadAndPortableReopen':True,'badImportPreservesArt':True,'pageErrors':errors}
    (EVIDENCE/'browser.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));browser.close()
