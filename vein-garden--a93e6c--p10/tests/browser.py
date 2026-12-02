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
E = ROOT/'evidence'/'v3'
E.mkdir(exist_ok=True)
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
    assert page.locator('#addedCount').inner_text()=='119' and page.locator('#absentCount').inner_text()=='45'
    overview=digest(page.locator('#comparison').inner_html())
    with page.expect_download() as d: page.locator('#save').click()
    paired=E/'paired-impression.json';d.value.save_as(paired)
    with page.expect_download() as d: page.locator('#export').click()
    paired_svg=E/'paired-impression.svg';d.value.save_as(paired_svg)
    ns='{http://www.w3.org/2000/svg}'
    tree=ET.parse(paired_svg).getroot()
    assert json.loads(tree.find(ns+'metadata').text)==json.loads(paired.read_text())
    assert tree.find(".//*[@id='added-edges']").get('d').count('M')==119
    assert tree.find(".//*[@id='absent-edges']").get('d').count('M')==45
    plated=browser.new_page();plated.goto(serve(E)+'/paired-impression.svg')
    assert plated.locator('svg use').count()>=2
    plated.close()
    page.locator('#replay').click()
    page.wait_for_function("Number(document.querySelector('#frame').value)>2")
    page.locator('#play').click()
    assert page.locator('#addedCount').inner_text()=='0'
    page.locator('#frame').focus()
    page.keyboard.press('End')
    for _ in range(21): page.keyboard.press('ArrowLeft')
    assert page.locator('#frame').input_value()=='75'
    assert digest(page.locator('#comparison').inner_html())==overview
    page.locator('#plain').click();assert not page.locator('#legend').is_visible()
    assert page.locator('#comparison path').count()==0
    page.locator('#diff').click()
    # A touch in the detail lens must be translated back into the specimen.
    box=page.locator('#plate').bounding_box()
    page.mouse.click(box['x']+122*box['width']/800,box['y']+157*box['height']/560)
    assert page.locator('#events').inner_text()=='2'
    with page.expect_download() as d: page.locator('#save').click()
    lensarchive=Path(tmp)/'lens.json';d.value.save_as(lensarchive)
    lens_event=json.loads(lensarchive.read_text())['events'][-1]
    assert (lens_event['x'],lens_event['y'])==(680,292)
    page.locator('#undo').click()
    assert digest(page.locator('#comparison').inner_html())==overview, (page.locator('#events').inner_text(),page.locator('#frame').input_value(),page.locator('#addedCount').inner_text(),page.locator('#absentCount').inner_text(),page.locator('#comparison text').all_text_contents())
    # Freeze before/after as two actual specimens at the exact same simulation frame.
    page.locator('#plain').click()
    page.locator('#plate').screenshot(path=str(E/'treated-frame75.png'))
    page.locator('#undo').click()
    assert page.locator('#events').inner_text()=='0' and page.locator('#frame').input_value()=='75'
    page.locator('#plate').screenshot(path=str(E/'wild-frame75.png'))
    page.locator('#file').set_input_files(str(paired))
    page.wait_for_function("document.querySelector('#legend').hidden===false && document.querySelector('#addedCount').textContent==='119'")
    assert digest(page.locator('#comparison').inner_html())==overview
    # Real V1 archive lacks 'view' and must recover the plain print.
    plain={'format':'vein-garden/1','seed':1847,'form':'lobata','density':1300,'reach':38,'frame':55,'field':False,'events':[]}
    def upload(p,value):
        p.locator('#file').set_input_files({'name':'recipe.json','mimeType':'application/json','buffer':json.dumps(value).encode()})
    upload(page,plain)
    page.wait_for_function("document.querySelector('#frame').value==='55'")
    assert not page.locator('#legend').is_visible()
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
    # Regression: reject an array form and preserve even the recipe returned by a new download.
    before_fields=page.locator('#bed').inner_html()
    upload(page,{**recipe,'form':['undula']})
    page.wait_for_function("document.querySelector('#status').textContent.includes('生长参数无效')")
    assert digest(page.locator('#living').inner_html())==before and page.locator('#bed').inner_html()==before_fields
    with page.expect_download() as d: page.locator('#save').click()
    intact=Path(tmp)/'intact.json';d.value.save_as(intact)
    assert json.loads(intact.read_text())==recipe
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
    assert mobile.locator('#events').inner_text()=='2'
    mobile.locator('#play').tap();mobile.wait_for_function("Number(document.querySelector('#frame').value)>75")
    mobile.locator('#play').tap()
    mobile.locator('summary').tap()
    mobile.locator('#reach').scroll_into_view_if_needed()
    mobile.locator('#reach').focus();mobile.keyboard.press('ArrowRight')
    mobile.evaluate("window.scrollTo(0,document.body.scrollHeight)")
    mobile.wait_for_function("window.scrollY>250")
    stage=mobile.locator('#plate').bounding_box();save_box=mobile.locator('#save').bounding_box()
    assert stage['y']>=-1 and stage['y']+stage['height']<save_box['y']<844
    mobile.screenshot(path=str(E/'mobile-controls.png'))
    # Zoom and print details remain accessible on a narrow 320px screen.
    mobile.set_viewport_size({'width':320,'height':568})
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    mobile.evaluate("window.scrollTo(0,document.body.scrollHeight)")
    narrow_plate=mobile.locator('#plate').bounding_box();narrow_save=mobile.locator('#save').bounding_box()
    assert narrow_plate['y']>=-1 and narrow_plate['y']+narrow_plate['height']<narrow_save['y']<568
    # Capture an editable example from actual pointer placement at the V0 target.
    page.reload()
    upload(page,plain)
    page.wait_for_function("document.querySelector('#frame').value==='55'")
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
    d.value.save_as(Path(tmp)/'edge-colony.json')
    with page.expect_download() as d:
        page.locator('#export').click()
    d.value.save_as(Path(tmp)/'edge-colony.svg')
    assert not errors
    print(json.dumps({'browser':browser.version,'desktop':[1280,900], 'mobile':[390,844],'touchEdit':True,'keyboardEdit':True,'svgPaths':len(svg.findall('.//'+ns+'path')),'recipe':recipe,'savedAndReplayedGeometrySHA256':before,'pairedPrintSHA256':overview,'loupeEvent':lens_event,'malformedFormOriginalIntact':True,'mobilePlateAtArchive':stage,'320pxNoOverflow':True,'browserErrors':errors},indent=2))
    browser.close()
