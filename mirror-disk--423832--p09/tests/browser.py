"""Run from this directory's parent. Requires Python Playwright and Chromium."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--capture', choices=['v1','final'])
args=parser.parse_args()
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

@contextmanager
def serve():
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try: yield f'http://127.0.0.1:{server.server_port}/index.html'
        finally: server.shutdown()
errors=[]
def capture(page, name):
    if args.capture:
        page.screenshot(path=ROOT/'evidence'/f'{args.capture}-{name}.png', full_page=True)
with serve() as url, sync_playwright() as runner, TemporaryDirectory() as temp:
    browser=runner.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox'])
    desktop=browser.new_page(viewport={'width':1360,'height':850}, accept_downloads=True)
    desktop.on('pageerror', lambda e:errors.append(str(e)))
    desktop.goto(url)
    desktop.wait_for_function("document.getElementById('drawing').children.length>50")
    capture(desktop,'desktop')
    n0=int(desktop.locator('#count').inner_text().replace(',',''))
    desktop.get_by_role('button',name='Trace a motif').click()
    for _ in range(5): desktop.get_by_role('button',name='Next motif').click()
    assert desktop.locator('#traceWord').inner_text().count('Mirror')==2
    assert desktop.locator('#traceLayer circle').count()==3
    capture(desktop,'trace')
    desktop.get_by_role('button',name='Parent').click()
    assert desktop.locator('#traceWord').inner_text().count('Mirror')==1
    desktop.get_by_role('button',name='Parent').click()
    assert desktop.locator('#traceWord').inner_text()=='Seed'
    desktop.get_by_role('button',name='6 mirrors').click()
    desktop.locator('#depth').focus()
    desktop.keyboard.press('Home')
    assert desktop.locator('#count').inner_text()=='1'
    desktop.keyboard.press('End')
    assert desktop.locator('#count').inner_text()=='235'
    desktop.get_by_role('button', name='Indigo').click()
    desktop.get_by_label('Show mirror seams').check()
    desktop.get_by_role('button', name='Edit motif').click()
    handle=desktop.get_by_role('button',name='Head shape handle')
    handle.focus(); desktop.keyboard.press('ArrowUp')
    assert handle.evaluate("(h)=>getComputedStyle(h).strokeWidth")=='3px'
    capture(desktop,'editor')
    desktop.get_by_role('button',name='Done').click()
    assert desktop.locator('#edit').evaluate("(e)=>document.activeElement===e")
    with desktop.expect_download() as d:
        desktop.get_by_role('button',name='Export SVG').click()
    exported=Path(temp)/d.value.suggested_filename;d.value.save_as(exported)
    from xml.etree import ElementTree as ET
    tree=ET.parse(exported)
    data=json.loads(tree.find("{http://www.w3.org/2000/svg}metadata").text)
    assert data['offsets'][1][1]<0 and data['sides']==6 and data['ink']=='indigo'
    assert not tree.findall(".//*[@id='traceLayer']")
    assert len(tree.findall("{http://www.w3.org/2000/svg}path"))>200
    desktop.reload();desktop.locator('#file').set_input_files(exported)
    desktop.wait_for_function("document.getElementById('status').textContent.startsWith('Opened')")
    assert desktop.locator('#guides').is_checked()
    assert desktop.get_by_role('button',name='Indigo').get_attribute('aria-pressed')=='true'
    desktop.locator('#file').set_input_files({'name':'invalid.svg','mimeType':'image/svg+xml','buffer':b'<svg/>'})
    desktop.wait_for_function("document.getElementById('status').textContent.startsWith('Could not')")
    assert desktop.locator('#count').inner_text()=='235'
    desktop.get_by_role('button',name='Edit motif').click()
    desktop.get_by_role('button',name='Draw ink').click()
    desktop.get_by_label('Fish base').uncheck()
    block=desktop.locator('#editorSvg').bounding_box()
    x=block['x']+block['width']/2;y=block['y']+block['height']/2
    desktop.mouse.move(x-58,y+16);desktop.mouse.down()
    for dx,dy in [(-30,-25),(-10,-39),(30,8),(50,-11)]:desktop.mouse.move(x+dx,y+dy,steps=6)
    desktop.mouse.up()
    desktop.locator('#brush').select_option('tail')
    desktop.mouse.click(x+35,y+26)
    desktop.get_by_role('button',name='Done').click()
    desktop.wait_for_function("document.querySelector('#sheet-title').textContent==='Study in a disk'")
    with desktop.expect_download() as custom:
        desktop.get_by_role('button',name='Export SVG').click()
    custom_path=Path(temp)/'custom.svg';custom.value.save_as(custom_path)
    custom_data=json.loads(ET.parse(custom_path).find("{http://www.w3.org/2000/svg}metadata").text)
    assert not custom_data['fish'] and len(custom_data['strokes'])==2
    assert 10<len(custom_data['strokes'][0]['points'])<=96
    before=desktop.locator('#drawing > path').evaluate_all("(paths)=>paths.map(p=>p.getAttribute('d'))")
    desktop.reload();desktop.locator('#file').set_input_files(custom_path)
    desktop.wait_for_function("document.getElementById('status').textContent.startsWith('Opened')")
    after=desktop.locator('#drawing > path').evaluate_all("(paths)=>paths.map(p=>p.getAttribute('d'))")
    assert before==after
    desktop.get_by_role('button',name='Edit motif').click()
    desktop.get_by_role('button',name='Undo stroke').click()
    assert desktop.locator('#pointName').inner_text()=='1 / 12 strokes'
    desktop.get_by_role('button',name='Done').click()
    if args.capture=='final':
        import shutil
        shutil.copyfile(custom_path,ROOT/'demo'/'hand-drawn.svg')
        shutil.copyfile(exported,ROOT/'demo'/'indigo-shoal.svg')
    phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion='reduce')
    phone.goto(url);capture(phone,'phone')
    assert phone.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    assert phone.evaluate('document.documentElement.scrollWidth === innerWidth')
    phone.get_by_role('button',name='7 mirrors').tap()
    phone.get_by_role('button',name='Persimmon').tap()
    phone.get_by_role('button',name='Edit motif').tap()
    h=phone.get_by_role('button',name='Tail shape handle')
    box=h.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    cdp=phone.context.new_cdp_session(phone)
    for typ,xy in [('touchStart',[(x,y)]),('touchMove',[(x+15,y+18)]),('touchEnd',[])]:
        cdp.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':[{'x':a,'y':b} for a,b in xy]})
    assert float(h.get_attribute('cx'))>-77
    phone.get_by_role('button',name='Done').tap()
    assert not errors, errors
    print(json.dumps({'chromium':browser.version,'defaultVisible':n0,'sixSidedDepthFive':235,'exportBytes':exported.stat().st_size,'traceLayerTwoAndParent':True,'overlayExcludedFromPrint':True,'handDrawnStrokes':2,'customRoundTripPaths':len(after),'keyboardFocusedHandle':True,'touchDrag':True,'reopened':True,'invalidPreservesDesign':True,'phoneOverflow':False,'reducedMotion':True,'pageErrors':errors}))
    browser.close()
