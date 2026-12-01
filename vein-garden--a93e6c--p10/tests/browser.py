"""Exercise the real localhost UI, save/open downloads, then capture two viewports."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, hashlib, threading, xml.etree.ElementTree as ET
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def serve(directory):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=directory))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return 'http://127.0.0.1:'+str(server.server_port)

URL = serve(ROOT)+'/index.html' 
E = ROOT/'evidence'
def digest(data):
    return hashlib.sha256(data.encode()).hexdigest()

with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1280,'height':900}, accept_downloads=True)
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    page.locator('#living path').first.wait_for()
    page.screenshot(path=str(E/'desktop.png'),full_page=True)
    page.locator('#plate').focus()
    page.keyboard.press('Shift+ArrowRight')
    page.keyboard.press('ArrowUp')
    page.keyboard.press('Enter')
    assert page.locator('#events').inner_text()=='1'
    page.keyboard.press('Space')
    page.wait_for_function("Number(document.querySelector('#frame').value)>57")
    page.keyboard.press('Space')
    page.locator('#frame').focus()
    page.keyboard.press('End')
    page.locator('#sources').check()
    page.locator('#erase').click()
    box=page.locator('#plate').bounding_box()
    page.mouse.click(box['x']+.67*box['width'],box['y']+.37*box['height'])
    assert page.locator('#events').inner_text()=='2'
    page.locator('#undo').click()
    page.locator('#sources').check()
    page.locator('summary').click()
    page.locator('#reach').focus(); page.keyboard.press('ArrowRight')
    page.locator('#density').focus(); page.keyboard.press('ArrowRight')
    before=digest(page.locator('#living').inner_html())
    with page.expect_download() as d: page.locator('#save').click()
    archive=Path(tmp)/'specimen.json';d.value.save_as(archive)
    recipe=json.loads(archive.read_text())
    assert (recipe['reach'],recipe['density'],len(recipe['events']),recipe['field'])==(39,1301,1,True)
    with page.expect_download() as d: page.locator('#export').click()
    art=Path(tmp)/'specimen.svg';d.value.save_as(art)
    svg=ET.parse(art).getroot();ns='{http://www.w3.org/2000/svg}'
    assert json.loads(svg.find(ns+'metadata').text)==recipe
    assert svg.get('viewBox')=='0 0 800 560' and len(svg.findall('.//'+ns+'path'))>=20
    page.reload()
    page.locator('#file').set_input_files(str(archive))
    page.get_by_role('status').filter(has_text='已打开').wait_for()
    after=digest(page.locator('#living').inner_html());assert before==after
    page.locator('#replay').click()
    page.wait_for_function("Number(document.querySelector('#frame').value)>2 && Number(document.querySelector('#frame').value)<10")
    page.locator('#play').click()
    page.locator('#frame').focus();page.keyboard.press('End')
    assert digest(page.locator('#living').inner_html())==before
    page.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{}'})
    page.get_by_role('status').filter(has_text='无法打开').wait_for()
    assert digest(page.locator('#living').inner_html())==before
    page.locator('#form').select_option('lancea');assert page.locator('#latin').inner_text()=='Lancea'
    page.locator('#seed').fill('37');page.locator('#seed').press('Enter')
    page.locator('#guide').click();assert page.locator('dialog').is_visible();page.keyboard.press('Escape')
    # Open the exported file as a standalone graphic in the same browser.
    artpage=browser.new_page();artpage.goto(serve(tmp)+'/specimen.svg')
    assert artpage.locator('svg').get_attribute('width')=='1600'
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    mobile.goto(URL);mobile.locator('#living path').first.wait_for()
    mobile.screenshot(path=str(E/'mobile.png'),full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    mobile.locator('#plate').tap(position={'x':210,'y':105})
    assert mobile.locator('#events').inner_text()=='1'
    mobile.locator('#play').tap();mobile.wait_for_function("Number(document.querySelector('#frame').value)>55")
    mobile.locator('#play').tap()
    # Capture an editable example from actual pointer placement at the V0 target.
    page.reload()
    page.locator('#frame').focus()
    for _ in range(8):
        page.keyboard.press('ArrowLeft')
    assert page.locator('#frame').input_value()=='47'
    box=page.locator('#plate').bounding_box()
    page.mouse.click(box['x']+688/800*box['width'],box['y']+292/560*box['height'])
    page.locator('#frame').focus();page.keyboard.press('End')
    for _ in range(5):
        page.keyboard.press('ArrowLeft')
    with page.expect_download() as d:
        page.locator('#save').click()
    d.value.save_as(ROOT/'examples'/'edge-colony.json')
    with page.expect_download() as d:
        page.locator('#export').click()
    d.value.save_as(ROOT/'examples'/'edge-colony.svg')
    assert not errors
    print(json.dumps({'browser':browser.version,'desktop':[1280,900], 'mobile':[390,844],'touchEdit':True,'keyboardEdit':True,'svgPaths':len(svg.findall('.//'+ns+'path')),'recipe':recipe,'savedAndReplayedGeometrySHA256':before,'browserErrors':errors},indent=2))
    browser.close()
